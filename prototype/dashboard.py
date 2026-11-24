"""Logika tampilan dan adapter integrasi murni Python untuk dashboard DSS.

Modul ini milik Peran 4 (Dashboard & integrasi). Seluruh fungsi bersifat murni
tanpa mengimpor Streamlit maupun PyDeck dan tanpa state global mutabel.
Perhitungan tetap berjalan pada presisi float penuh; pembulatan 4 desimal hanya
dilakukan pada fungsi pemformatan tampilan.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
import importlib
from pathlib import Path
from types import ModuleType
from typing import Any, Mapping, Sequence

import numpy as np

from prototype.ahp import (
    MAX_CRITERIA,
    RI_7,
    build_extended_pairwise_matrix,
    calculate_ahp,
    calculate_ahp_dynamic,
    get_random_index,
    load_pairwise_matrix,
)
from prototype.data import (
    ALTERNATIVE_IDS,
    CRITERIA_IDS,
    CUSTOM_RULE_DEFAULTS,
    CUSTOM_RULE_LABELS,
    benefit_mask_from_criteria,
    load_alternatives,
    load_benefit_mask,
    load_criteria,
    load_performance,
    reset_performance,
    rule_spec_for_kind,
    validate_custom_criterion_definition,
    validate_performance,
)
from prototype.spatial import (
    SpatialRecommendation,
    build_spatial_recommendation,
    load_corridor_nodes,
    load_corridor_transfers,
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

SAATY_SCALE_OPTIONS: tuple[tuple[str, float], ...] = (
    ("1/9 · Mutlak lebih rendah", 1.0 / 9.0),
    ("1/7 · Sangat lebih rendah", 1.0 / 7.0),
    ("1/5 · Lebih rendah", 1.0 / 5.0),
    ("1/3 · Sedikit lebih rendah", 1.0 / 3.0),
    ("1/2 · Sedikit di bawah", 1.0 / 2.0),
    ("1 · Sama penting", 1.0),
    ("2 · Sedikit di atas", 2.0),
    ("3 · Sedikit lebih penting", 3.0),
    ("5 · Lebih penting", 5.0),
    ("7 · Sangat lebih penting", 7.0),
    ("9 · Mutlak lebih penting", 9.0),
)
SAATY_SCALE_LABELS: tuple[str, ...] = tuple(label for label, _ in SAATY_SCALE_OPTIONS)
SAATY_LABEL_TO_VALUE: dict[str, float] = {label: val for label, val in SAATY_SCALE_OPTIONS}


def saaty_value_to_label(value: float) -> str:
    """Cari label skala Saaty terdekat untuk nilai numerik perbandingan AHP."""
    best_label = "1 · Sama penting"
    best_diff = float("inf")
    for label, candidate in SAATY_SCALE_OPTIONS:
        diff = abs(float(value) - candidate)
        if diff < best_diff:
            best_diff = diff
            best_label = label
    return best_label


@dataclass(frozen=True)
class CustomCriterionSpec:
    """Definisi immutable satu kriteria tambahan (C8–C15) beserta perbandingan AHP-nya."""

    criterion: str
    name: str
    unit: str
    direction: str
    rule_kind: str
    initial_values: tuple[float, ...]
    pairwise_vs_prior: dict[str, float]

    def to_criterion_dict(self) -> dict[str, str]:
        return {
            "criterion": self.criterion,
            "name": self.name,
            "unit": self.unit,
            "direction": self.direction,
            "rule_kind": self.rule_kind,
        }


@dataclass(frozen=True)
class ActiveCriteriaContext:
    """Gabungan kriteria baku (C1–C7) dan kriteria tambahan (C8+) yang siap dihitung."""

    criteria: list[dict[str, str]]
    criteria_ids: tuple[str, ...]
    benefit_mask: np.ndarray
    default_matrix: np.ndarray
    pairwise_matrix: np.ndarray
    custom_rules: dict[str, tuple[str, float | None, float | None]]
    custom_rule_labels: dict[str, str]
    require_positive_columns: tuple[str, ...]
    custom_count: int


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
    """Ringkasan lengkap state perhitungan, validasi, dan rekomendasi spasial dashboard."""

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
    criteria_ids: tuple[str, ...] = CRITERIA_IDS
    custom_criteria_count: int = 0
    ahp_ri: float = RI_7
    ahp_pairwise: np.ndarray | None = None
    cr_inconsistent: bool = False
    spatial: SpatialRecommendation | None = None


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
    """Muat label tampilan alternatif, kamus kriteria, mask arah, dan matriks paper."""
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


def load_spatial_reference_data() -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    """Muat titik simpul dan alur perpindahan konseptual koridor Jatinangor."""
    nodes = load_corridor_nodes()
    transfers = load_corridor_transfers(
        valid_node_ids=[str(node["node_id"]) for node in nodes]
    )
    return nodes, transfers


def build_custom_criterion_spec(
    *,
    criterion_id: str,
    name: str,
    unit: str,
    direction: str,
    rule_kind: str,
    initial_values: Sequence[float],
    pairwise_vs_prior: Mapping[str, float],
    prior_criteria_ids: Sequence[str],
) -> tuple[CustomCriterionSpec | None, list[str]]:
    """Validasi dan bangun ``CustomCriterionSpec`` baru untuk ditambahkan ke sesi."""
    errors = validate_custom_criterion_definition(
        name=name,
        unit=unit,
        direction=direction,
        rule_kind=rule_kind,
    )

    cid = str(criterion_id).strip()
    if not cid or cid in CRITERIA_IDS or cid in prior_criteria_ids:
        errors.append(f"ID kriteria '{cid}' tidak valid atau sudah digunakan.")
    if len(prior_criteria_ids) + 1 > MAX_CRITERIA:
        errors.append(
            f"Jumlah maksimum kriteria aktif adalah {MAX_CRITERIA} (C1–C{MAX_CRITERIA})."
        )

    values_tuple: tuple[float, ...] = ()
    if len(initial_values) != len(ALTERNATIVE_IDS):
        errors.append(
            f"Nilai awal kriteria harus berisi {len(ALTERNATIVE_IDS)} angka (A1–A5)."
        )
    else:
        parsed_vals: list[float] = []
        for alt_id, raw_val in zip(ALTERNATIVE_IDS, initial_values):
            try:
                val = float(raw_val)
            except (TypeError, ValueError):
                errors.append(f"{alt_id}, {cid} harus berupa angka hingga.")
                continue
            if not np.isfinite(val):
                errors.append(f"{alt_id}, {cid} harus berupa angka hingga.")
                continue
            parsed_vals.append(val)
        if len(parsed_vals) == len(ALTERNATIVE_IDS) and not errors:
            rule_spec = rule_spec_for_kind(rule_kind)
            require_pos = (cid,) if rule_kind == "range_0_100" else ()
            col_errors = validate_performance(
                np.array(parsed_vals, dtype=float).reshape(len(ALTERNATIVE_IDS), 1),
                alternative_ids=ALTERNATIVE_IDS,
                criteria_ids=(cid,),
                custom_rules={cid: rule_spec},
                require_positive_columns=require_pos,
            )
            errors.extend(col_errors)
            values_tuple = tuple(parsed_vals)

    cleaned_pairwise: dict[str, float] = {}
    for prior_id in prior_criteria_ids:
        raw_ratio = pairwise_vs_prior.get(prior_id, 1.0)
        try:
            ratio = float(raw_ratio)
        except (TypeError, ValueError):
            errors.append(
                f"Perbandingan AHP {cid} terhadap {prior_id} harus berupa bilangan positif."
            )
            continue
        if not np.isfinite(ratio) or ratio <= 0.0:
            errors.append(
                f"Perbandingan AHP {cid} terhadap {prior_id} harus lebih besar dari 0."
            )
            continue
        cleaned_pairwise[prior_id] = ratio

    if errors:
        return None, errors

    spec = CustomCriterionSpec(
        criterion=cid,
        name=str(name).strip(),
        unit=str(unit).strip(),
        direction=str(direction).strip().lower(),
        rule_kind=rule_kind,
        initial_values=values_tuple,
        pairwise_vs_prior=cleaned_pairwise,
    )
    return spec, []


def update_custom_criterion_pairwise(
    custom_criteria: Sequence[CustomCriterionSpec],
    target_criterion_id: str,
    updated_pairwise: Mapping[str, float],
) -> list[CustomCriterionSpec]:
    """Perbarui rasio perbandingan AHP satu kriteria kustom tanpa mutasi in-place."""
    updated_list: list[CustomCriterionSpec] = []
    for spec in custom_criteria:
        if spec.criterion != target_criterion_id:
            updated_list.append(spec)
            continue
        merged = dict(spec.pairwise_vs_prior)
        for prior_id, raw_ratio in updated_pairwise.items():
            ratio = float(raw_ratio)
            if not np.isfinite(ratio) or ratio <= 0.0:
                raise ValueError(
                    f"Rasio perbandingan AHP {target_criterion_id} terhadap {prior_id} "
                    "harus positif hingga."
                )
            merged[prior_id] = ratio
        updated_list.append(
            CustomCriterionSpec(
                criterion=spec.criterion,
                name=spec.name,
                unit=spec.unit,
                direction=spec.direction,
                rule_kind=spec.rule_kind,
                initial_values=spec.initial_values,
                pairwise_vs_prior=merged,
            )
        )
    return updated_list


def remove_custom_criterion(
    custom_criteria: Sequence[CustomCriterionSpec],
    target_criterion_id: str,
) -> list[CustomCriterionSpec]:
    """Hapus satu kriteria kustom dan bersihkan referensinya dari kriteria sesudahnya."""
    remaining: list[CustomCriterionSpec] = []
    for spec in custom_criteria:
        if spec.criterion == target_criterion_id:
            continue
        cleaned_pairwise = {
            prior_id: ratio
            for prior_id, ratio in spec.pairwise_vs_prior.items()
            if prior_id != target_criterion_id
        }
        remaining.append(
            CustomCriterionSpec(
                criterion=spec.criterion,
                name=spec.name,
                unit=spec.unit,
                direction=spec.direction,
                rule_kind=spec.rule_kind,
                initial_values=spec.initial_values,
                pairwise_vs_prior=cleaned_pairwise,
            )
        )
    return remaining


def build_active_criteria_context(
    base_criteria: Sequence[Mapping[str, str]],
    paper_matrix: np.ndarray,
    custom_criteria: Sequence[CustomCriterionSpec] = (),
    *,
    base_pairwise: np.ndarray | None = None,
) -> ActiveCriteriaContext:
    """Satukan 7 kriteria baku dengan kriteria tambahan menjadi konteks perhitungan utuh."""
    pairwise_7 = (
        load_pairwise_matrix()
        if base_pairwise is None
        else np.array(base_pairwise, dtype=float, copy=True)
    )
    criteria_list = [dict(item) for item in base_criteria]

    if not custom_criteria:
        benefit_mask = benefit_mask_from_criteria(criteria_list)
        return ActiveCriteriaContext(
            criteria=criteria_list,
            criteria_ids=CRITERIA_IDS,
            benefit_mask=benefit_mask,
            default_matrix=np.array(paper_matrix, dtype=float, copy=True),
            pairwise_matrix=pairwise_7,
            custom_rules={},
            custom_rule_labels={},
            require_positive_columns=(),
            custom_count=0,
        )

    custom_rules: dict[str, tuple[str, float | None, float | None]] = {}
    custom_rule_labels: dict[str, str] = {}
    require_pos: list[str] = []
    comparisons: list[list[float]] = []
    extra_columns: list[np.ndarray] = []

    running_ids: list[str] = list(CRITERIA_IDS)
    for spec in custom_criteria:
        criteria_list.append(spec.to_criterion_dict())
        custom_rules[spec.criterion] = rule_spec_for_kind(spec.rule_kind)
        custom_rule_labels[spec.criterion] = CUSTOM_RULE_LABELS[spec.rule_kind]
        if spec.rule_kind == "range_0_100":
            require_pos.append(spec.criterion)
        row_ratios = [
            float(spec.pairwise_vs_prior.get(prior_id, 1.0)) for prior_id in running_ids
        ]
        comparisons.append(row_ratios)
        extra_columns.append(np.array(spec.initial_values, dtype=float).reshape(-1, 1))
        running_ids.append(spec.criterion)

    extended_pairwise = build_extended_pairwise_matrix(pairwise_7, comparisons)
    extended_matrix = np.hstack([np.array(paper_matrix, dtype=float, copy=True), *extra_columns])
    benefit_mask = benefit_mask_from_criteria(criteria_list, allow_dynamic=True)

    return ActiveCriteriaContext(
        criteria=criteria_list,
        criteria_ids=tuple(running_ids),
        benefit_mask=benefit_mask,
        default_matrix=extended_matrix,
        pairwise_matrix=extended_pairwise,
        custom_rules=custom_rules,
        custom_rule_labels=custom_rule_labels,
        require_positive_columns=tuple(require_pos),
        custom_count=len(custom_criteria),
    )


def build_editor_rows(
    matrix: np.ndarray,
    alternatives: Sequence[Mapping[str, str]],
    criteria_ids: Sequence[str] = CRITERIA_IDS,
) -> list[dict[str, Any]]:
    """Bangun daftar baris untuk ``st.data_editor`` sesuai urutan A1–A5 dan C1–Cn."""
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
    """Konversi baris hasil ``st.data_editor`` kembali menjadi array ``(5, n)`` float.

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
    *,
    criteria_ids: Sequence[str] | None = None,
) -> str:
    """Ambil catatan fokus kriteria skenario dari ``prototype.scenarios`` atau fallback UI."""
    mod = scenarios_module if scenarios_module is not None else _try_import("prototype.scenarios")
    if mod is not None and hasattr(mod, "scenario_note"):
        if criteria_ids is not None and tuple(criteria_ids) != CRITERIA_IDS:
            try:
                return str(mod.scenario_note(scenario_id, criteria_ids=criteria_ids))
            except TypeError:
                pass
        return str(mod.scenario_note(scenario_id))
    return SCENARIO_FOCUS_NOTES.get(scenario_id, "")


def _coerce_weights_vector(
    raw_weights: Any,
    criteria_ids: Sequence[str] = CRITERIA_IDS,
) -> np.ndarray:
    """Normalkan vektor atau dict bobot menjadi ``np.ndarray`` float shape ``(n,)``."""
    if isinstance(raw_weights, Mapping):
        return np.array([float(raw_weights[cid]) for cid in criteria_ids], dtype=float)
    return np.asarray(raw_weights, dtype=float)


def resolve_weights(
    scenario_id: str,
    baseline_weights: np.ndarray,
    scenarios_module: ModuleType | None = None,
    *,
    criteria_ids: Sequence[str] = CRITERIA_IDS,
) -> tuple[np.ndarray, np.ndarray, bool, bool]:
    """Kembalikan ``(bobot_s0, bobot_aktif, scenarios_tersedia, memakai_stub)``."""
    mod = scenarios_module if scenarios_module is not None else _try_import("prototype.scenarios")
    base_arr = np.array(baseline_weights, dtype=float, copy=True)
    ids = tuple(criteria_ids)
    is_extended = ids != CRITERIA_IDS

    if mod is not None and hasattr(mod, "active_weights"):
        if is_extended:
            s0_w = _coerce_weights_vector(
                mod.active_weights("S0", base_arr, criteria_ids=ids), ids
            )
            active_w = _coerce_weights_vector(
                mod.active_weights(scenario_id, base_arr, criteria_ids=ids), ids
            )
        else:
            s0_w = _coerce_weights_vector(mod.active_weights("S0", base_arr), ids)
            active_w = _coerce_weights_vector(mod.active_weights(scenario_id, base_arr), ids)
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
    criteria_ids: Sequence[str] = CRITERIA_IDS,
    ranking_module: ModuleType | None = None,
    fixture_path: Path | str = DEFAULT_FIXTURE_CSV,
) -> tuple[MethodRanking | None, MethodRanking | None, bool]:
    """Hitung TOPSIS dan SAW melalui ``prototype.ranking`` atau fallback fixture stub."""
    mod = ranking_module if ranking_module is not None else _try_import("prototype.ranking")
    ids = tuple(criteria_ids)
    is_extended = ids != CRITERIA_IDS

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
            if is_extended:
                try:
                    s_scores = mod.saw_scores(matrix, weights, benefit_mask, criteria_ids=ids)
                except TypeError:
                    s_scores = mod.saw_scores(matrix, weights, benefit_mask)
            else:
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
    criteria_ids: Sequence[str] = CRITERIA_IDS,
    custom_rules: Mapping[str, tuple[str, float | None, float | None]] | None = None,
    require_positive_columns: Sequence[str] = (),
    pairwise_matrix: np.ndarray | None = None,
    custom_criteria_count: int = 0,
    alternatives: Sequence[Mapping[str, str]] | None = None,
    corridor_nodes: Sequence[Mapping[str, Any]] | None = None,
    corridor_transfers: Sequence[Mapping[str, str]] | None = None,
    preview_alternative_id: str | None = None,
    mode_filter: str | None = None,
    scenarios_module: ModuleType | None = None,
    ranking_module: ModuleType | None = None,
    fixture_path: Path | str = DEFAULT_FIXTURE_CSV,
) -> DashboardSnapshot:
    """Bangun snapshot lengkap input, validasi, bobot, hasil peringkat, dan peta spasial."""
    scenario_ids, scenario_labels, scenarios_available = resolve_scenarios(
        scenarios_module=scenarios_module
    )
    selected_id = scenario_id if scenario_id in scenario_ids else scenario_ids[0]
    ids = tuple(criteria_ids)
    is_extended = custom_criteria_count > 0 or ids != CRITERIA_IDS or pairwise_matrix is not None

    if is_extended:
        active_pairwise = (
            load_pairwise_matrix()
            if pairwise_matrix is None
            else np.array(pairwise_matrix, dtype=float, copy=True)
        )
        ahp_result = calculate_ahp_dynamic(active_pairwise, ids)
        ahp_ri = get_random_index(len(ids))
    else:
        active_pairwise = load_pairwise_matrix()
        ahp_result = calculate_ahp()
        ahp_ri = RI_7

    s0_weights, active_weights, _, weights_is_stub = resolve_weights(
        selected_id,
        ahp_result.weights,
        scenarios_module=scenarios_module,
        criteria_ids=ids,
    )

    errors = validate_performance(
        matrix,
        criteria_ids=ids,
        custom_rules=custom_rules,
        require_positive_columns=require_positive_columns,
    )
    modified = (
        custom_criteria_count > 0
        or is_matrix_modified(matrix, baseline_matrix=paper_matrix)
    )
    cr_inconsistent = bool(ahp_result.cr >= 0.10)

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
            criteria_ids=ids,
            custom_criteria_count=custom_criteria_count,
            ahp_ri=ahp_ri,
            ahp_pairwise=active_pairwise,
            cr_inconsistent=cr_inconsistent,
            spatial=None,
        )

    topsis, saw, ranking_is_stub = compute_rankings(
        matrix,
        active_weights,
        benefit_mask,
        selected_id,
        criteria_ids=ids,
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
            criteria_ids=ids,
            ranking_module=ranking_module,
            fixture_path=fixture_path,
        )

    spatial: SpatialRecommendation | None = None
    if topsis is not None:
        alt_list = list(alternatives) if alternatives is not None else load_alternatives()
        if corridor_nodes is not None and corridor_transfers is not None:
            nodes_data = list(corridor_nodes)
            transfers_data = list(corridor_transfers)
        else:
            nodes_data, transfers_data = load_spatial_reference_data()
        scores_map = {
            aid: float(topsis.scores[idx]) for idx, aid in enumerate(ALTERNATIVE_IDS)
        }
        ranks_map = {
            aid: int(topsis.ranks[idx]) for idx, aid in enumerate(ALTERNATIVE_IDS)
        }
        spatial = build_spatial_recommendation(
            topsis.top_ids,
            scores_map,
            ranks_map,
            alt_list,
            nodes_data,
            transfers_data,
            preview_alternative_id=preview_alternative_id,
            mode_filter=mode_filter,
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
        criteria_ids=ids,
        custom_criteria_count=custom_criteria_count,
        ahp_ri=ahp_ri,
        ahp_pairwise=active_pairwise,
        cr_inconsistent=cr_inconsistent,
        spatial=spatial,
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


def build_ahp_matrix_rows(
    pairwise_matrix: np.ndarray,
    criteria_ids: Sequence[str],
) -> list[dict[str, str]]:
    """Format matriks perbandingan berpasangan AHP n x n untuk tampilan transparansi UI."""
    values = np.asarray(pairwise_matrix, dtype=float)
    rows: list[dict[str, str]] = []
    for i, row_id in enumerate(criteria_ids):
        entry: dict[str, str] = {"Kriteria": str(row_id)}
        for j, col_id in enumerate(criteria_ids):
            entry[str(col_id)] = f"{float(values[i, j]):.4f}"
        rows.append(entry)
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
    *,
    custom_rule_labels: Mapping[str, str] | None = None,
) -> list[dict[str, str]]:
    """Siapkan tabel referensi kamus kriteria C1–Cn beserta aturan validasinya."""
    merged_labels = dict(CRITERION_RULE_LABELS)
    if custom_rule_labels:
        merged_labels.update(custom_rule_labels)
    return [
        {
            "Kriteria": item["criterion"],
            "Nama": item["name"],
            "Satuan": item["unit"],
            "Arah": item["direction"],
            "Rentang / Aturan Input": merged_labels.get(item["criterion"], "-"),
        }
        for item in criteria
    ]


__all__ = [
    "ActiveCriteriaContext",
    "CRITERION_RULE_LABELS",
    "CUSTOM_RULE_DEFAULTS",
    "CUSTOM_RULE_LABELS",
    "CustomCriterionSpec",
    "DEFAULT_FIXTURE_CSV",
    "DashboardSnapshot",
    "FALLBACK_SCENARIO_IDS",
    "FALLBACK_SCENARIO_LABELS",
    "MAX_CRITERIA",
    "MethodRanking",
    "SAATY_LABEL_TO_VALUE",
    "SAATY_SCALE_LABELS",
    "SAATY_SCALE_OPTIONS",
    "SCENARIO_FOCUS_NOTES",
    "build_active_criteria_context",
    "build_ahp_matrix_rows",
    "build_comparison_chart_rows",
    "build_criteria_reference_rows",
    "build_custom_criterion_spec",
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
    "load_spatial_reference_data",
    "remove_custom_criterion",
    "resolve_scenario_note",
    "resolve_scenarios",
    "resolve_weights",
    "saaty_value_to_label",
    "update_custom_criterion_pairwise",
]
