"""Logika tampilan dan adapter integrasi murni Python untuk dashboard DSS.

Modul ini milik Peran 4 (Dashboard & integrasi). Seluruh fungsi bersifat murni
tanpa mengimpor Streamlit dan tanpa state global mutabel. Perhitungan tetap
berjalan pada presisi float penuh; pembulatan 4 desimal hanya dilakukan pada
fungsi pemformatan tampilan.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
import importlib
from pathlib import Path
from types import ModuleType
from typing import Any, Mapping, Sequence

import numpy as np

from prototype.ahp import calculate_ahp
from prototype.data import (
    ALTERNATIVE_IDS,
    CRITERIA_IDS,
    load_alternatives,
    load_benefit_mask,
    load_criteria,
    load_performance,
    reset_performance,
    validate_performance,
)

FALLBACK_SCENARIO_IDS: tuple[str, ...] = ("S0", "S1", "S2", "S3")
FALLBACK_SCENARIO_LABELS: dict[str, str] = {
    "S0": "S0 · Dasar",
    "S1": "S1 · Biaya",
    "S2": "S2 · Kelancaran arus",
    "S3": "S3 · Pejalan kaki",
}
SCENARIO_FOCUS_NOTES: dict[str, str] = {
    "S0": "Semua 7 bobot kriteria mengikuti hasil dasar AHP.",
    "S1": "Menekankan bobot biaya C6 = 0.2500 dan C7 = 0.0500 (sisa C1–C5 diskalakan ke 0.7000).",
    "S2": "Menekankan kelancaran arus C1 = 0.4000 (sisa 6 kriteria diskalakan ke 0.6000).",
    "S3": "Menekankan pejalan kaki C3 = 0.3000 dan C4 = 0.3000 (sisa 5 kriteria diskalakan ke 0.4000).",
}
DEFAULT_FIXTURE_CSV: Path = (
    Path(__file__).resolve().parents[1] / "tests" / "fixtures" / "expected_rankings.csv"
)

CRITERION_RULE_LABELS: dict[str, str] = {
    "C1": "> 0",
    "C2": "> 0",
    "C3": "0–100 (minimal satu > 0)",
    "C4": "1–5 (boleh pecahan)",
    "C5": "0–100 (minimal satu > 0)",
    "C6": "1–5 (boleh pecahan)",
    "C7": "1–5 (boleh pecahan)",
}


@dataclass(frozen=True)
class MethodRanking:
    """Skor dan peringkat untuk satu metode perankingan (TOPSIS atau SAW)."""

    method: str
    scores: np.ndarray
    ranks: np.ndarray
    top_ids: tuple[str, ...]

    @property
    def is_top_tie(self) -> bool:
        """Bernilai True jika terdapat lebih dari satu alternatif di peringkat 1."""
        return len(self.top_ids) > 1


@dataclass(frozen=True)
class DashboardSnapshot:
    """Ringkasan lengkap state perhitungan dan status validasi dashboard."""

    scenario_ids: tuple[str, ...]
    scenario_labels: dict[str, str]
    scenario_id: str
    baseline_weights: np.ndarray
    baseline_cr: float
    active_weights: np.ndarray
    scenarios_available: bool
    weights_is_stub: bool
    ranking_is_stub: bool
    is_modified: bool
    validation_errors: list[str]
    topsis: MethodRanking | None
    saw: MethodRanking | None
    s0_topsis: MethodRanking | None


def _try_import(module_name: str) -> ModuleType | None:
    """Muat modul opsional tanpa gagal bila belum tersedia di repositori."""
    try:
        return importlib.import_module(module_name)
    except ModuleNotFoundError as exc:
        if exc.name == module_name:
            return None
        raise


def load_reference_data() -> tuple[
    list[dict[str, str]],
    list[dict[str, str]],
    np.ndarray,
    np.ndarray,
]:
    """Muat label tampilan, kamus kriteria, mask arah, dan matriks paper."""
    paket_ui = {
        "A1": (
            "Tempat antar-jemput",
            "Menata tempat naik-turun penumpang, jalur kendaraan antar-jemput, dan parkir.",
        ),
        "A2": (
            "Trotoar dan tempat menyeberang",
            "Membuat trotoar yang nyambung, jalur landai, jalur pemandu, peneduh, "
            "dan penyeberangan dengan lampu agar bisa dipakai lebih banyak orang.",
        ),
        "A3": (
            "Atur lampu dan arus lalu lintas",
            "Menyelaraskan lampu lalu lintas dan mengatur arah kendaraan "
            "di titik tempat arus saling berpotongan.",
        ),
        "A4": (
            "Angkutan kampus dan parkir bersama",
            "Menghubungkan angkutan kampus dengan tempat parkir bersama "
            "atau tempat pindah kendaraan.",
        ),
        "A5": (
            "Gabungan empat paket (A1–A4)",
            "Menjalankan A1–A4 secara bertahap: menata tempat antar-jemput, "
            "memperbaiki trotoar dan tempat menyeberang, mengatur lalu lintas, "
            "serta menghubungkan angkutan kampus dengan parkir bersama.",
        ),
    }
    alternatives = []
    for alternative in load_alternatives():
        name, description = paket_ui[alternative["alternative"]]
        alternatives.append({**alternative, "name": name, "description": description})
    criteria = load_criteria()
    benefit_mask = load_benefit_mask()
    paper_matrix = load_performance()
    return alternatives, criteria, benefit_mask, paper_matrix


def build_editor_rows(
    matrix: np.ndarray,
    alternatives: Sequence[Mapping[str, str]],
    criteria_ids: Sequence[str] = CRITERIA_IDS,
) -> list[dict[str, Any]]:
    """Bangun daftar baris untuk ``st.data_editor`` sesuai urutan A1–A5 dan C1–C7."""
    values = np.asarray(matrix, dtype=float)
    rows: list[dict[str, Any]] = []
    for row_idx, alt in enumerate(alternatives):
        row: dict[str, Any] = {
            "Alternatif": alt["alternative"],
            "Paket": alt["name"],
        }
        for col_idx, criterion_id in enumerate(criteria_ids):
            row[criterion_id] = float(values[row_idx, col_idx])
        rows.append(row)
    return rows


def extract_matrix_from_rows(
    rows: Sequence[Mapping[str, Any]],
    *,
    alternative_ids: Sequence[str] = ALTERNATIVE_IDS,
    criteria_ids: Sequence[str] = CRITERIA_IDS,
) -> np.ndarray:
    """Konversi baris hasil ``st.data_editor`` kembali menjadi array ``(5, 7)`` float.

    Sel kosong (``None`` atau string kosong) dan nilai non-numerik dikonversi ke
    ``np.nan`` agar :func:`prototype.data.validate_performance` dapat melaporkan
    sel yang bermasalah secara spesifik.
    """
    rows_by_id: dict[str, Mapping[str, Any]] = {}
    ordered_rows: list[Mapping[str, Any]] = []
    for row in rows:
        ordered_rows.append(row)
        alt_id = str(row.get("Alternatif", "")).strip()
        if alt_id:
            rows_by_id[alt_id] = row

    matrix = np.empty((len(alternative_ids), len(criteria_ids)), dtype=float)
    use_lookup = len(rows_by_id) == len(alternative_ids) and all(
        alt_id in rows_by_id for alt_id in alternative_ids
    )

    for row_idx, alt_id in enumerate(alternative_ids):
        if use_lookup:
            row = rows_by_id[alt_id]
        elif row_idx < len(ordered_rows):
            row = ordered_rows[row_idx]
        else:
            matrix[row_idx, :] = np.nan
            continue

        for col_idx, criterion_id in enumerate(criteria_ids):
            raw = row.get(criterion_id)
            if raw is None or isinstance(raw, bool):
                matrix[row_idx, col_idx] = np.nan
                continue
            if isinstance(raw, str) and raw.strip() == "":
                matrix[row_idx, col_idx] = np.nan
                continue
            try:
                matrix[row_idx, col_idx] = float(raw)
            except (TypeError, ValueError):
                matrix[row_idx, col_idx] = np.nan
    return matrix


def is_matrix_modified(
    matrix: np.ndarray,
    baseline_matrix: np.ndarray | None = None,
) -> bool:
    """Kembalikan ``True`` jika matriks saat ini berbeda dari data asli paper."""
    reference = reset_performance() if baseline_matrix is None else baseline_matrix
    current = np.asarray(matrix, dtype=float)
    if current.shape != reference.shape:
        return True
    if not np.all(np.isfinite(current)):
        return True
    return not bool(np.array_equal(current, reference))


def resolve_scenarios(
    scenarios_module: ModuleType | None = None,
) -> tuple[tuple[str, ...], dict[str, str], bool]:
    """Ambil ID dan label skenario dari ``prototype.scenarios`` atau fallback UI."""
    mod = scenarios_module if scenarios_module is not None else _try_import("prototype.scenarios")
    if mod is None:
        return FALLBACK_SCENARIO_IDS, dict(FALLBACK_SCENARIO_LABELS), False

    raw_ids = getattr(mod, "SCENARIO_IDS", FALLBACK_SCENARIO_IDS)
    raw_labels = getattr(mod, "SCENARIO_LABELS", FALLBACK_SCENARIO_LABELS)
    scenario_ids = tuple(str(sid) for sid in raw_ids)
    scenario_labels = {sid: str(raw_labels.get(sid, sid)) for sid in scenario_ids}
    return scenario_ids, scenario_labels, True


def resolve_scenario_note(
    scenario_id: str,
    scenarios_module: ModuleType | None = None,
) -> str:
    """Ambil catatan fokus kriteria skenario dari ``prototype.scenarios`` atau fallback UI."""
    mod = scenarios_module if scenarios_module is not None else _try_import("prototype.scenarios")
    if mod is not None and hasattr(mod, "scenario_note"):
        return str(mod.scenario_note(scenario_id))
    return SCENARIO_FOCUS_NOTES.get(scenario_id, "")


def _coerce_weights_vector(
    raw_weights: Any,
    criteria_ids: Sequence[str] = CRITERIA_IDS,
) -> np.ndarray:
    """Normalkan vektor atau dict bobot menjadi ``np.ndarray`` float shape ``(7,)``."""
    if isinstance(raw_weights, Mapping):
        return np.array([float(raw_weights[cid]) for cid in criteria_ids], dtype=float)
    return np.asarray(raw_weights, dtype=float)


def resolve_weights(
    scenario_id: str,
    baseline_weights: np.ndarray,
    scenarios_module: ModuleType | None = None,
) -> tuple[np.ndarray, np.ndarray, bool, bool]:
    """Kembalikan ``(bobot_s0, bobot_aktif, scenarios_tersedia, memakai_stub)``."""
    mod = scenarios_module if scenarios_module is not None else _try_import("prototype.scenarios")
    base_arr = np.array(baseline_weights, dtype=float, copy=True)

    if mod is not None and hasattr(mod, "active_weights"):
        s0_w = _coerce_weights_vector(mod.active_weights("S0", base_arr))
        active_w = _coerce_weights_vector(mod.active_weights(scenario_id, base_arr))
        return s0_w, active_w, True, False

    # Stub resmi per docs/work-plan.md O4-3: pakai bobot S0 dari ahp.py.
    return base_arr, base_arr.copy(), False, scenario_id != "S0"


def load_fixture_rankings(
    fixture_path: Path | str = DEFAULT_FIXTURE_CSV,
) -> dict[tuple[str, str], MethodRanking]:
    """Muat skor dan peringkat acuan dari fixture CSV sebagai data stub sementara."""
    grouped: dict[tuple[str, str], dict[str, tuple[float, int]]] = {}
    path = Path(fixture_path)
    with path.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            key = (row["method"].strip().upper(), row["scenario"].strip())
            grouped.setdefault(key, {})[row["alternative"].strip()] = (
                float(row["score"]),
                int(row["rank"]),
            )

    results: dict[tuple[str, str], MethodRanking] = {}
    for (method, scenario_id), by_alt in grouped.items():
        scores = np.array([by_alt[aid][0] for aid in ALTERNATIVE_IDS], dtype=float)
        ranks = np.array([by_alt[aid][1] for aid in ALTERNATIVE_IDS], dtype=int)
        top_ids = tuple(
            aid for aid, rank in zip(ALTERNATIVE_IDS, ranks) if int(rank) == 1
        )
        results[(method, scenario_id)] = MethodRanking(
            method=method,
            scores=scores,
            ranks=ranks,
            top_ids=top_ids,
        )
    return results


def _extract_entry_value(entry: Any, field: str) -> Any:
    """Ambil nilai skalar dari entri langsung atau dict hasil ``rank_scores``."""
    if isinstance(entry, Mapping):
        return entry[field]
    return entry


def _normalize_method_output(
    method: str,
    payload: Any,
    alternative_ids: Sequence[str] = ALTERNATIVE_IDS,
) -> MethodRanking:
    """Konversi keluaran metode perankingan (array atau dict per alternatif) ke ``MethodRanking``."""
    if (
        isinstance(payload, Mapping)
        and "scores" not in payload
        and "ranks" not in payload
        and all(aid in payload for aid in alternative_ids)
    ):
        raw_scores: Any = payload
        raw_ranks: Any = payload
    else:
        raw_scores = payload["scores"] if isinstance(payload, Mapping) else payload.scores
        raw_ranks = payload["ranks"] if isinstance(payload, Mapping) else payload.ranks

    if isinstance(raw_scores, Mapping):
        scores = np.array(
            [float(_extract_entry_value(raw_scores[aid], "score")) for aid in alternative_ids],
            dtype=float,
        )
    else:
        scores = np.asarray(raw_scores, dtype=float)

    if isinstance(raw_ranks, Mapping):
        ranks = np.array(
            [int(_extract_entry_value(raw_ranks[aid], "rank")) for aid in alternative_ids],
            dtype=int,
        )
    else:
        ranks = np.asarray(raw_ranks, dtype=int)

    top_ids = tuple(
        aid for aid, rank in zip(alternative_ids, ranks) if int(rank) == 1
    )
    return MethodRanking(method=method, scores=scores, ranks=ranks, top_ids=top_ids)


def compute_rankings(
    matrix: np.ndarray,
    weights: np.ndarray,
    benefit_mask: np.ndarray,
    scenario_id: str,
    *,
    ranking_module: ModuleType | None = None,
    fixture_path: Path | str = DEFAULT_FIXTURE_CSV,
) -> tuple[MethodRanking | None, MethodRanking | None, bool]:
    """Hitung TOPSIS dan SAW melalui ``prototype.ranking`` atau fallback fixture stub."""
    mod = ranking_module if ranking_module is not None else _try_import("prototype.ranking")
    if mod is not None:
        if hasattr(mod, "evaluate"):
            evaluated = mod.evaluate(matrix, weights, benefit_mask)
            topsis_payload = evaluated.get("TOPSIS") or evaluated.get("topsis")
            saw_payload = evaluated.get("SAW") or evaluated.get("saw")
            topsis = (
                _normalize_method_output("TOPSIS", topsis_payload)
                if topsis_payload is not None
                else None
            )
            saw = (
                _normalize_method_output("SAW", saw_payload)
                if saw_payload is not None
                else None
            )
            return topsis, saw, False

        if (
            hasattr(mod, "topsis_scores")
            and hasattr(mod, "saw_scores")
            and hasattr(mod, "rank_scores")
        ):
            t_scores = mod.topsis_scores(matrix, weights, benefit_mask)
            t_ranks = mod.rank_scores(t_scores)
            s_scores = mod.saw_scores(matrix, weights, benefit_mask)
            s_ranks = mod.rank_scores(s_scores)
            topsis = _normalize_method_output(
                "TOPSIS", {"scores": t_scores, "ranks": t_ranks}
            )
            saw = _normalize_method_output(
                "SAW", {"scores": s_scores, "ranks": s_ranks}
            )
            return topsis, saw, False

    fixture = load_fixture_rankings(fixture_path)
    return fixture.get(("TOPSIS", scenario_id)), fixture.get(("SAW", scenario_id)), True


def build_dashboard_snapshot(
    matrix: np.ndarray,
    scenario_id: str,
    benefit_mask: np.ndarray,
    *,
    paper_matrix: np.ndarray | None = None,
    scenarios_module: ModuleType | None = None,
    ranking_module: ModuleType | None = None,
    fixture_path: Path | str = DEFAULT_FIXTURE_CSV,
) -> DashboardSnapshot:
    """Bangun snapshot lengkap input, validasi, bobot, dan hasil dashboard."""
    scenario_ids, scenario_labels, scenarios_available = resolve_scenarios(
        scenarios_module=scenarios_module
    )
    selected_id = scenario_id if scenario_id in scenario_ids else scenario_ids[0]

    ahp_result = calculate_ahp()
    s0_weights, active_weights, _, weights_is_stub = resolve_weights(
        selected_id,
        ahp_result.weights,
        scenarios_module=scenarios_module,
    )

    errors = validate_performance(matrix)
    modified = is_matrix_modified(matrix, baseline_matrix=paper_matrix)
    if errors:
        ranking_mod = (
            ranking_module
            if ranking_module is not None
            else _try_import("prototype.ranking")
        )
        return DashboardSnapshot(
            scenario_ids=scenario_ids,
            scenario_labels=scenario_labels,
            scenario_id=selected_id,
            baseline_weights=ahp_result.weights,
            baseline_cr=ahp_result.cr,
            active_weights=active_weights,
            scenarios_available=scenarios_available,
            weights_is_stub=weights_is_stub,
            ranking_is_stub=ranking_mod is None,
            is_modified=modified,
            validation_errors=errors,
            topsis=None,
            saw=None,
            s0_topsis=None,
        )

    topsis, saw, ranking_is_stub = compute_rankings(
        matrix,
        active_weights,
        benefit_mask,
        selected_id,
        ranking_module=ranking_module,
        fixture_path=fixture_path,
    )
    if selected_id == "S0":
        s0_topsis = topsis
    else:
        s0_topsis, _, _ = compute_rankings(
            matrix,
            s0_weights,
            benefit_mask,
            "S0",
            ranking_module=ranking_module,
            fixture_path=fixture_path,
        )

    return DashboardSnapshot(
        scenario_ids=scenario_ids,
        scenario_labels=scenario_labels,
        scenario_id=selected_id,
        baseline_weights=ahp_result.weights,
        baseline_cr=ahp_result.cr,
        active_weights=active_weights,
        scenarios_available=scenarios_available,
        weights_is_stub=weights_is_stub,
        ranking_is_stub=ranking_is_stub,
        is_modified=modified,
        validation_errors=[],
        topsis=topsis,
        saw=saw,
        s0_topsis=s0_topsis,
    )


def format_weight_rows(
    criteria: Sequence[Mapping[str, str]],
    s0_weights: np.ndarray,
    active_weights: np.ndarray,
) -> list[dict[str, str]]:
    """Format tabel bobot kriteria S0 dan skenario aktif ke 4 desimal."""
    rows: list[dict[str, str]] = []
    for idx, criterion in enumerate(criteria):
        w_base = float(s0_weights[idx])
        w_active = float(active_weights[idx])
        delta = w_active - w_base
        rows.append(
            {
                "Kriteria": criterion["criterion"],
                "Nama": criterion["name"],
                "Arah": criterion["direction"],
                "Bobot S0": f"{w_base:.4f}",
                "Bobot Aktif": f"{w_active:.4f}",
                "Selisih": f"{delta:+.4f}",
            }
        )
    return rows


def format_ranking_rows(
    ranking: MethodRanking,
    alternatives: Sequence[Mapping[str, str]],
    *,
    score_label: str,
) -> list[dict[str, Any]]:
    """Format tabel peringkat dengan skor 4 desimal dan penanda status seri."""
    rank_counts: dict[int, int] = {}
    for rank in ranking.ranks:
        rank_int = int(rank)
        rank_counts[rank_int] = rank_counts.get(rank_int, 0) + 1

    indexed = [
        (int(ranking.ranks[idx]), idx, alt)
        for idx, alt in enumerate(alternatives)
    ]
    indexed.sort(key=lambda item: (item[0], item[1]))

    rows: list[dict[str, Any]] = []
    for rank_int, idx, alt in indexed:
        is_tied = rank_counts[rank_int] > 1
        if rank_int == 1 and is_tied:
            status = "Peringkat 1 (seri)"
        elif rank_int == 1:
            status = "Peringkat 1"
        elif is_tied:
            status = f"Seri peringkat {rank_int}"
        else:
            status = "-"

        rows.append(
            {
                "Peringkat": rank_int,
                "Status": status,
                "Alternatif": alt["alternative"],
                "Paket": alt["name"],
                score_label: f"{float(ranking.scores[idx]):.4f}",
            }
        )
    return rows


def format_top_banner(
    ranking: MethodRanking,
    alternatives: Sequence[Mapping[str, str]],
) -> tuple[bool, str]:
    """Buat ringkasan pemenang atau peringkat pertama seri untuk ditampilkan di UI."""
    names_by_id = {alt["alternative"]: alt["name"] for alt in alternatives}
    top_indices = [
        idx for idx, rank in enumerate(ranking.ranks) if int(rank) == 1
    ]
    if not top_indices:
        return False, f"Tidak ada peringkat 1 terdeteksi untuk {ranking.method}."

    top_score = float(ranking.scores[top_indices[0]])
    if len(top_indices) > 1:
        labels = ", ".join(
            f"{ALTERNATIVE_IDS[idx]} ({names_by_id[ALTERNATIVE_IDS[idx]]})"
            for idx in top_indices
        )
        return (
            True,
            f"Peringkat 1 bersama (seri) pada {ranking.method}: {labels} — "
            f"skor {top_score:.4f}.",
        )

    winner_idx = top_indices[0]
    winner_id = ALTERNATIVE_IDS[winner_idx]
    return (
        False,
        f"Peringkat 1 {ranking.method}: {winner_id} · {names_by_id[winner_id]} "
        f"(skor {top_score:.4f}).",
    )


def build_comparison_chart_rows(
    s0_topsis: MethodRanking,
    active_topsis: MethodRanking,
    scenario_id: str,
    scenario_labels: Mapping[str, str],
) -> tuple[list[dict[str, Any]], list[str]]:
    """Siapkan data grafik batang TOPSIS S0 vs skenario aktif (dibulatkan 4 desimal untuk tampilan)."""
    s0_label = scenario_labels.get("S0", "S0 · Dasar")
    active_label = scenario_labels.get(scenario_id, scenario_id)

    rows: list[dict[str, Any]] = []
    for idx, alt_id in enumerate(ALTERNATIVE_IDS):
        entry: dict[str, Any] = {
            "Alternatif": alt_id,
            s0_label: round(float(s0_topsis.scores[idx]), 4),
        }
        if scenario_id != "S0":
            entry[active_label] = round(float(active_topsis.scores[idx]), 4)
        rows.append(entry)

    y_columns = [s0_label] if scenario_id == "S0" else [s0_label, active_label]
    return rows, y_columns


def build_criteria_reference_rows(
    criteria: Sequence[Mapping[str, str]],
) -> list[dict[str, str]]:
    """Siapkan tabel referensi kamus kriteria C1–C7 beserta aturan validasinya."""
    return [
        {
            "Kriteria": item["criterion"],
            "Nama": item["name"],
            "Satuan": item["unit"],
            "Arah": item["direction"],
            "Rentang / Aturan Input": CRITERION_RULE_LABELS.get(
                item["criterion"], "-"
            ),
        }
        for item in criteria
    ]


__all__ = [
    "CRITERION_RULE_LABELS",
    "DEFAULT_FIXTURE_CSV",
    "DashboardSnapshot",
    "FALLBACK_SCENARIO_IDS",
    "FALLBACK_SCENARIO_LABELS",
    "MethodRanking",
    "SCENARIO_FOCUS_NOTES",
    "build_comparison_chart_rows",
    "build_criteria_reference_rows",
    "build_dashboard_snapshot",
    "build_editor_rows",
    "compute_rankings",
    "extract_matrix_from_rows",
    "format_ranking_rows",
    "format_top_banner",
    "format_weight_rows",
    "is_matrix_modified",
    "load_fixture_rankings",
    "load_reference_data",
    "resolve_scenario_note",
    "resolve_scenarios",
    "resolve_weights",
]
