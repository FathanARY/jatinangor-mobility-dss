"""Adapter integrasi murni Python untuk dashboard DSS Mobilitas Jatinangor.

Seluruh fungsi di modul ini bersifat murni (tanpa impor Streamlit dan tanpa
state global mutabel). Perhitungan berjalan pada presisi float penuh;
pembulatan 4 desimal hanya dilakukan pada fungsi pemformatan tampilan.
"""

from __future__ import annotations

from dataclasses import dataclass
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
from prototype.ranking import rank_scores, saw_scores, topsis_scores
from prototype.scenarios import SCENARIO_IDS, SCENARIO_LABELS, active_weights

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
    is_modified: bool
    validation_errors: list[str]
    topsis: MethodRanking | None
    saw: MethodRanking | None
    s0_topsis: MethodRanking | None


def load_reference_data() -> tuple[
    list[dict[str, str]],
    list[dict[str, str]],
    np.ndarray,
    np.ndarray,
]:
    """Muat daftar alternatif, kamus kriteria, mask arah, dan matriks paper."""
    return (
        load_alternatives(),
        load_criteria(),
        load_benefit_mask(),
        load_performance(),
    )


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
    rows_by_id = {
        str(row.get("Alternatif", "")).strip(): row
        for row in rows
        if str(row.get("Alternatif", "")).strip()
    }
    ordered_rows = list(rows)
    use_lookup = len(rows_by_id) == len(alternative_ids) and all(
        alt_id in rows_by_id for alt_id in alternative_ids
    )

    matrix = np.empty((len(alternative_ids), len(criteria_ids)), dtype=float)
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
            elif isinstance(raw, str) and raw.strip() == "":
                matrix[row_idx, col_idx] = np.nan
            else:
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
    if current.shape != reference.shape or not np.all(np.isfinite(current)):
        return True
    return not bool(np.array_equal(current, reference))


def _build_method_ranking(method: str, scores: np.ndarray) -> MethodRanking:
    """Konversi skor numerik dan hasil ``rank_scores`` menjadi ``MethodRanking``."""
    ranked = rank_scores(scores)
    ranks = np.array([int(ranked[aid]["rank"]) for aid in ALTERNATIVE_IDS], dtype=int)
    top_ids = tuple(aid for aid, rank in zip(ALTERNATIVE_IDS, ranks) if int(rank) == 1)
    return MethodRanking(method=method, scores=scores, ranks=ranks, top_ids=top_ids)


def compute_rankings(
    matrix: np.ndarray,
    weights: np.ndarray,
    benefit_mask: np.ndarray,
) -> tuple[MethodRanking, MethodRanking]:
    """Hitung skor dan peringkat TOPSIS serta SAW dari matriks, bobot, dan arah."""
    topsis = _build_method_ranking("TOPSIS", topsis_scores(matrix, weights, benefit_mask))
    saw = _build_method_ranking("SAW", saw_scores(matrix, weights, benefit_mask))
    return topsis, saw


def build_dashboard_snapshot(
    matrix: np.ndarray,
    scenario_id: str,
    benefit_mask: np.ndarray,
    *,
    paper_matrix: np.ndarray | None = None,
) -> DashboardSnapshot:
    """Bangun snapshot lengkap input, validasi, bobot, dan hasil dashboard."""
    selected_id = scenario_id if scenario_id in SCENARIO_IDS else SCENARIO_IDS[0]

    ahp_result = calculate_ahp()
    s0_weights = active_weights("S0", ahp_result.weights)
    current_weights = active_weights(selected_id, ahp_result.weights)

    errors = validate_performance(matrix)
    modified = is_matrix_modified(matrix, baseline_matrix=paper_matrix)
    if errors:
        return DashboardSnapshot(
            scenario_ids=SCENARIO_IDS,
            scenario_labels=SCENARIO_LABELS,
            scenario_id=selected_id,
            baseline_weights=ahp_result.weights,
            baseline_cr=ahp_result.cr,
            active_weights=current_weights,
            is_modified=modified,
            validation_errors=errors,
            topsis=None,
            saw=None,
            s0_topsis=None,
        )

    topsis, saw = compute_rankings(matrix, current_weights, benefit_mask)
    if selected_id == "S0":
        s0_topsis = topsis
    else:
        # Hitung S0 pada matriks yang sama (yang tampil di editor) agar efek bobot terisolasi.
        s0_topsis = _build_method_ranking(
            "TOPSIS",
            topsis_scores(matrix, s0_weights, benefit_mask),
        )

    return DashboardSnapshot(
        scenario_ids=SCENARIO_IDS,
        scenario_labels=SCENARIO_LABELS,
        scenario_id=selected_id,
        baseline_weights=ahp_result.weights,
        baseline_cr=ahp_result.cr,
        active_weights=current_weights,
        is_modified=modified,
        validation_errors=[],
        topsis=topsis,
        saw=saw,
        s0_topsis=s0_topsis,
    )


def format_weight_rows(
    criteria: Sequence[Mapping[str, str]],
    s0_weights: np.ndarray,
    active_weights_vec: np.ndarray,
) -> list[dict[str, str]]:
    """Format tabel bobot kriteria S0 dan skenario aktif ke 4 desimal."""
    rows: list[dict[str, str]] = []
    for idx, criterion in enumerate(criteria):
        w_base = float(s0_weights[idx])
        w_active = float(active_weights_vec[idx])
        rows.append(
            {
                "Kriteria": criterion["criterion"],
                "Nama": criterion["name"],
                "Arah": criterion["direction"],
                "Bobot S0": f"{w_base:.4f}",
                "Bobot Aktif": f"{w_active:.4f}",
                "Selisih": f"{w_active - w_base:+.4f}",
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

    indexed = sorted(
        ((int(ranking.ranks[idx]), idx, alt) for idx, alt in enumerate(alternatives)),
        key=lambda item: (item[0], item[1]),
    )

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
    top_indices = [idx for idx, rank in enumerate(ranking.ranks) if int(rank) == 1]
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

    winner_id = ALTERNATIVE_IDS[top_indices[0]]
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
    """Siapkan data grafik batang TOPSIS S0 vs skenario aktif (4 desimal untuk tampilan)."""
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
    "DashboardSnapshot",
    "MethodRanking",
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
    "load_reference_data",
]
