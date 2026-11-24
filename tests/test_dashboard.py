from __future__ import annotations

import ast
from pathlib import Path
import sys

import numpy as np

from prototype import scenarios
from prototype.dashboard import (
    MethodRanking,
    build_comparison_chart_rows,
    build_dashboard_snapshot,
    build_editor_rows,
    extract_matrix_from_rows,
    format_ranking_rows,
    format_top_banner,
    format_weight_rows,
    is_matrix_modified,
    load_reference_data,
)
from prototype.data import ALTERNATIVE_IDS, reset_performance, validate_performance


def test_module_does_not_import_streamlit() -> None:
    assert "streamlit" not in sys.modules

    source = Path(__file__).resolve().parents[1] / "prototype" / "dashboard.py"
    tree = ast.parse(source.read_text(encoding="utf-8"))
    imported_modules: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported_modules.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported_modules.add(node.module.split(".")[0])

    assert "streamlit" not in imported_modules


def test_build_and_extract_editor_rows_round_trip() -> None:
    alternatives, _, _, paper_matrix = load_reference_data()
    rows = build_editor_rows(paper_matrix, alternatives)

    assert len(rows) == 5
    assert [row["Alternatif"] for row in rows] == list(ALTERNATIVE_IDS)

    extracted = extract_matrix_from_rows(rows)
    assert extracted.shape == (5, 7)
    assert extracted.dtype == float
    assert np.array_equal(extracted, paper_matrix)


def test_extract_matrix_maps_empty_cells_to_nan_for_cell_validation() -> None:
    alternatives, _, _, paper_matrix = load_reference_data()
    rows = build_editor_rows(paper_matrix, alternatives)
    rows[1]["C4"] = None
    rows[3]["C2"] = ""

    extracted = extract_matrix_from_rows(rows)
    errors = validate_performance(extracted)

    assert "A2, C4 harus berupa angka hingga." in errors
    assert "A4, C2 harus berupa angka hingga." in errors


def test_is_matrix_modified_detects_edits_and_reset() -> None:
    paper = reset_performance()
    assert is_matrix_modified(paper, baseline_matrix=paper) is False

    edited = paper.copy()
    edited[4, 5] = 1.0
    assert is_matrix_modified(edited, baseline_matrix=paper) is True

    invalid = paper.copy()
    invalid[0, 0] = np.nan
    assert is_matrix_modified(invalid, baseline_matrix=paper) is True

    assert is_matrix_modified(reset_performance(), baseline_matrix=paper) is False


def test_snapshot_s0_and_s1_live_matches_paper_rankings() -> None:
    _, _, benefit_mask, paper_matrix = load_reference_data()

    snap_s0 = build_dashboard_snapshot(
        paper_matrix,
        "S0",
        benefit_mask,
        paper_matrix=paper_matrix,
    )
    assert f"{snap_s0.baseline_cr:.8f}" == "0.00586460"
    assert snap_s0.validation_errors == []
    assert snap_s0.is_modified is False
    assert snap_s0.topsis is not None
    assert snap_s0.topsis.top_ids == ("A5",)
    assert f"{snap_s0.topsis.scores[4]:.4f}" == "0.8665"
    assert snap_s0.saw is not None
    assert snap_s0.saw.top_ids == ("A5",)
    assert f"{snap_s0.saw.scores[4]:.4f}" == "0.9639"

    snap_s1 = build_dashboard_snapshot(
        paper_matrix,
        "S1",
        benefit_mask,
        paper_matrix=paper_matrix,
    )
    assert snap_s1.scenario_ids == scenarios.SCENARIO_IDS
    assert snap_s1.scenario_labels == scenarios.SCENARIO_LABELS
    assert np.array_equal(
        snap_s1.active_weights,
        scenarios.active_weights("S1", snap_s1.baseline_weights),
    )
    assert abs(float(snap_s1.active_weights.sum()) - 1.0) < 1e-12
    assert snap_s1.topsis is not None
    assert snap_s1.topsis.top_ids == ("A2",)
    assert f"{snap_s1.topsis.scores[1]:.4f}" == "0.6138"
    assert snap_s1.saw is not None


def test_invalid_matrix_hides_results_and_preserves_errors() -> None:
    _, _, benefit_mask, paper_matrix = load_reference_data()
    invalid = paper_matrix.copy()
    invalid[1, 3] = 7.0
    invalid[2, 2] = -5.0

    snap = build_dashboard_snapshot(
        invalid,
        "S1",
        benefit_mask,
        paper_matrix=paper_matrix,
    )

    assert snap.is_modified is True
    assert "A2, C4 harus di antara 1 dan 5 (diterima 7)." in snap.validation_errors
    assert "A3, C3 harus di antara 0 dan 100 (diterima -5)." in snap.validation_errors
    assert snap.topsis is None
    assert snap.saw is None
    assert snap.s0_topsis is None


def test_snapshot_s1_edit_a5_c6_to_1_and_displayed_matrix_isolation() -> None:
    alternatives, criteria, benefit_mask, paper_matrix = load_reference_data()
    edited = paper_matrix.copy()
    edited[4, 5] = 1.0

    snap = build_dashboard_snapshot(
        edited,
        "S1",
        benefit_mask,
        paper_matrix=paper_matrix,
    )

    assert snap.is_modified is True
    assert snap.validation_errors == []
    assert snap.topsis is not None
    assert snap.topsis.top_ids == ("A5",)
    assert f"{snap.topsis.scores[4]:.4f}" == "1.0000"

    # s0_topsis untuk grafik dihitung pada matriks yang sedang tampil (edited),
    # bukan matriks asli paper (di matriks paper A5 S0 = 0.8665, di edited = 1.0000).
    assert snap.s0_topsis is not None
    assert f"{snap.s0_topsis.scores[4]:.4f}" == "1.0000"

    # Presisi penuh terjaga pada snapshot, 4 desimal hanya pada pemformatan
    assert snap.active_weights[5] == 0.25
    weight_rows = format_weight_rows(criteria, snap.baseline_weights, snap.active_weights)
    assert weight_rows[5]["Bobot Aktif"] == "0.2500"
    ranking_rows = format_ranking_rows(
        snap.topsis, alternatives, score_label="Skor TOPSIS"
    )
    assert ranking_rows[0]["Alternatif"] == "A5"
    assert ranking_rows[0]["Skor TOPSIS"] == "1.0000"

    chart_rows, chart_series = build_comparison_chart_rows(
        snap.s0_topsis, snap.topsis, "S1", snap.scenario_labels
    )
    assert chart_series == ["S0 · Dasar", "S1 · Biaya"]
    assert chart_rows[4]["S0 · Dasar"] == 1.0
    assert chart_rows[4]["S1 · Biaya"] == 1.0


def test_tied_rank_one_banner_and_table_markers() -> None:
    alternatives, _, _, _ = load_reference_data()
    tied = MethodRanking(
        method="TOPSIS",
        scores=np.array([0.85004, 0.70, 0.60, 0.50, 0.85004]),
        ranks=np.array([1, 2, 3, 4, 1]),
        top_ids=("A1", "A5"),
    )

    is_tie, banner = format_top_banner(tied, alternatives)
    assert is_tie is True
    assert "seri" in banner.lower()
    assert "A1" in banner and "A5" in banner
    assert "0.8500" in banner

    rows = format_ranking_rows(tied, alternatives, score_label="Skor TOPSIS")
    assert rows[0]["Alternatif"] == "A1"
    assert rows[0]["Status"] == "Peringkat 1 (seri)"
    assert rows[1]["Alternatif"] == "A5"
    assert rows[1]["Status"] == "Peringkat 1 (seri)"


def test_comparison_chart_rows_for_s0_only_includes_s0_series() -> None:
    s0 = MethodRanking(
        method="TOPSIS",
        scores=np.array([0.2314, 0.5911, 0.2532, 0.4585, 0.8665]),
        ranks=np.array([5, 2, 4, 3, 1]),
        top_ids=("A5",),
    )
    rows, series = build_comparison_chart_rows(
        s0, s0, "S0", {"S0": "S0 · Dasar", "S1": "S1 · Biaya"}
    )
    assert series == ["S0 · Dasar"]
    assert len(rows) == 5
    assert list(rows[0].keys()) == ["Alternatif", "S0 · Dasar"]
