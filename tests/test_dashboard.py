from __future__ import annotations

import ast
from pathlib import Path
import sys
from types import SimpleNamespace

import numpy as np

import prototype.dashboard as dashboard_module
from prototype.dashboard import (
    MethodRanking,
    _normalize_method_output,
    build_comparison_chart_rows,
    build_dashboard_snapshot,
    build_editor_rows,
    extract_matrix_from_rows,
    format_ranking_rows,
    format_top_banner,
    format_weight_rows,
    is_matrix_modified,
    load_fixture_rankings,
    load_reference_data,
    resolve_scenario_note,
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


def test_snapshot_stub_mode_for_s0_and_s1(monkeypatch) -> None:
    # Mode stub = modul opsional (scenarios, ranking) belum ada. Disimulasikan
    # agar tes tidak bergantung pada ada/tidaknya file di repo.
    monkeypatch.setattr(dashboard_module, "_try_import", lambda module_name: None)
    _, _, benefit_mask, paper_matrix = load_reference_data()

    snap_s0 = build_dashboard_snapshot(
        paper_matrix,
        "S0",
        benefit_mask,
        paper_matrix=paper_matrix,
    )
    assert f"{snap_s0.baseline_cr:.8f}" == "0.00586460"
    assert snap_s0.scenarios_available is False
    assert snap_s0.weights_is_stub is False
    assert snap_s0.ranking_is_stub is True
    assert snap_s0.validation_errors == []
    assert snap_s0.topsis is not None
    assert snap_s0.topsis.top_ids == ("A5",)
    assert f"{snap_s0.topsis.scores[4]:.4f}" == "0.8665"
    assert snap_s0.saw is not None
    assert f"{snap_s0.saw.scores[4]:.4f}" == "0.9639"

    snap_s1 = build_dashboard_snapshot(
        paper_matrix,
        "S1",
        benefit_mask,
        paper_matrix=paper_matrix,
    )
    assert snap_s1.weights_is_stub is True
    assert snap_s1.ranking_is_stub is True
    assert snap_s1.topsis is not None
    assert snap_s1.topsis.top_ids == ("A2",)
    assert f"{snap_s1.topsis.scores[1]:.4f}" == "0.6138"
    assert snap_s1.saw is None


def test_snapshot_uses_real_scenarios_module_when_present() -> None:
    from prototype import scenarios

    _, _, benefit_mask, paper_matrix = load_reference_data()
    snap = build_dashboard_snapshot(
        paper_matrix,
        "S1",
        benefit_mask,
        paper_matrix=paper_matrix,
    )

    assert snap.scenarios_available is True
    assert snap.weights_is_stub is False
    assert snap.scenario_ids == scenarios.SCENARIO_IDS
    assert snap.scenario_labels == scenarios.SCENARIO_LABELS
    assert np.array_equal(
        snap.active_weights,
        scenarios.active_weights("S1", snap.baseline_weights),
    )
    assert abs(float(snap.active_weights.sum()) - 1.0) < 1e-12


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


def test_real_contract_integration_and_displayed_matrix_isolation() -> None:
    alternatives, criteria, benefit_mask, paper_matrix = load_reference_data()
    edited = paper_matrix.copy()
    edited[4, 5] = 1.0

    recorded_calls: list[tuple[np.ndarray, np.ndarray]] = []

    def fake_active_weights(scenario_id: str, baseline: np.ndarray) -> np.ndarray:
        if scenario_id == "S0":
            return baseline
        return np.array([0.1, 0.1, 0.1, 0.1, 0.1, 0.45, 0.05], dtype=float)

    def fake_evaluate(
        matrix: np.ndarray,
        weights: np.ndarray,
        mask: np.ndarray,
    ) -> dict[str, dict[str, object]]:
        assert mask.dtype == bool
        recorded_calls.append((matrix.copy(), weights.copy()))
        if float(weights[5]) > 0.2:
            return {
                "TOPSIS": {
                    "scores": np.array([0.41234, 0.51234, 0.31234, 0.40001, 0.98766]),
                    "ranks": np.array([3, 2, 5, 4, 1]),
                },
                "SAW": {
                    "scores": {aid: 0.5 + 0.1 * idx for idx, aid in enumerate(ALTERNATIVE_IDS)},
                    "ranks": {aid: 5 - idx for idx, aid in enumerate(ALTERNATIVE_IDS)},
                },
            }
        return {
            "TOPSIS": {
                "scores": np.array([0.23141, 0.59112, 0.25321, 0.45851, 0.91114]),
                "ranks": np.array([5, 2, 4, 3, 1]),
            },
            "SAW": {
                "scores": np.array([0.57521, 0.67121, 0.57391, 0.61911, 0.97001]),
                "ranks": np.array([4, 2, 5, 3, 1]),
            },
        }

    fake_scenarios = SimpleNamespace(
        SCENARIO_IDS=("S0", "S1", "S2", "S3"),
        SCENARIO_LABELS={
            "S0": "S0 · Dasar",
            "S1": "S1 · Biaya",
            "S2": "S2 · Kelancaran arus",
            "S3": "S3 · Pejalan kaki",
        },
        active_weights=fake_active_weights,
    )
    fake_ranking = SimpleNamespace(evaluate=fake_evaluate)

    snap = build_dashboard_snapshot(
        edited,
        "S1",
        benefit_mask,
        paper_matrix=paper_matrix,
        scenarios_module=fake_scenarios,
        ranking_module=fake_ranking,
    )

    assert snap.scenarios_available is True
    assert snap.weights_is_stub is False
    assert snap.ranking_is_stub is False
    assert snap.is_modified is True
    # Baik S1 maupun S0 untuk grafik dihitung pada matriks yang sedang tampil (edited)
    assert len(recorded_calls) == 2
    assert np.array_equal(recorded_calls[0][0], edited)
    assert np.array_equal(recorded_calls[1][0], edited)

    # Presisi penuh terjaga pada snapshot, 4 desimal hanya pada pemformatan
    assert snap.topsis is not None
    assert snap.topsis.scores[4] == 0.98766
    weight_rows = format_weight_rows(criteria, snap.baseline_weights, snap.active_weights)
    assert weight_rows[5]["Bobot Aktif"] == "0.4500"
    ranking_rows = format_ranking_rows(
        snap.topsis, alternatives, score_label="Skor TOPSIS"
    )
    assert ranking_rows[0]["Alternatif"] == "A5"
    assert ranking_rows[0]["Skor TOPSIS"] == "0.9877"

    assert snap.s0_topsis is not None
    chart_rows, chart_series = build_comparison_chart_rows(
        snap.s0_topsis, snap.topsis, "S1", snap.scenario_labels
    )
    assert chart_series == ["S0 · Dasar", "S1 · Biaya"]
    assert chart_rows[4]["S0 · Dasar"] == 0.9111
    assert chart_rows[4]["S1 · Biaya"] == 0.9877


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


def test_normalize_method_output_handles_rank_scores_nested_mapping() -> None:
    from prototype.ranking import rank_scores

    scores = np.array([0.2, 0.9, 0.4, 0.7, 0.1], dtype=float)
    ranked = rank_scores(scores)

    from_split = _normalize_method_output("TOPSIS", {"scores": scores, "ranks": ranked})
    assert np.array_equal(from_split.scores, scores)
    assert from_split.ranks.tolist() == [4, 1, 3, 2, 5]
    assert from_split.top_ids == ("A2",)

    from_direct = _normalize_method_output("TOPSIS", ranked)
    assert np.array_equal(from_direct.scores, scores)
    assert from_direct.ranks.tolist() == [4, 1, 3, 2, 5]
    assert from_direct.top_ids == ("A2",)


def test_resolve_scenario_note_uses_real_module_and_fallback(monkeypatch) -> None:
    from prototype import scenarios

    assert resolve_scenario_note("S1") == scenarios.scenario_note("S1")

    monkeypatch.setattr(dashboard_module, "_try_import", lambda _name: None)
    assert resolve_scenario_note("S1") == dashboard_module.SCENARIO_FOCUS_NOTES["S1"]


def test_snapshot_live_matches_expected_rankings_fixture() -> None:
    _, _, benefit_mask, paper_matrix = load_reference_data()
    expected = load_fixture_rankings()

    for scenario_id in ("S0", "S1", "S2", "S3"):
        snap = build_dashboard_snapshot(
            paper_matrix,
            scenario_id,
            benefit_mask,
            paper_matrix=paper_matrix,
        )
        assert snap.scenarios_available is True
        assert snap.weights_is_stub is False
        assert snap.ranking_is_stub is False
        assert snap.validation_errors == []
        assert snap.topsis is not None
        assert snap.saw is not None

        expected_topsis = expected[("TOPSIS", scenario_id)]
        assert snap.topsis.ranks.tolist() == expected_topsis.ranks.tolist()
        for idx in range(len(ALTERNATIVE_IDS)):
            assert f"{snap.topsis.scores[idx]:.4f}" == f"{expected_topsis.scores[idx]:.4f}"

        if ("SAW", scenario_id) in expected:
            expected_saw = expected[("SAW", scenario_id)]
            assert snap.saw.ranks.tolist() == expected_saw.ranks.tolist()
            for idx in range(len(ALTERNATIVE_IDS)):
                assert f"{snap.saw.scores[idx]:.4f}" == f"{expected_saw.scores[idx]:.4f}"


def test_snapshot_live_s1_a5_c6_sensitivity_and_chart_matrix_isolation() -> None:
    _, _, benefit_mask, paper_matrix = load_reference_data()
    edited = paper_matrix.copy()
    edited[4, 5] = 1.0

    snap_paper_s0 = build_dashboard_snapshot(
        paper_matrix, "S0", benefit_mask, paper_matrix=paper_matrix
    )
    snap_edited_s1 = build_dashboard_snapshot(
        edited, "S1", benefit_mask, paper_matrix=paper_matrix
    )

    assert snap_edited_s1.is_modified is True
    assert snap_edited_s1.topsis is not None
    assert snap_edited_s1.s0_topsis is not None
    assert snap_edited_s1.topsis.top_ids == ("A5",)
    assert f"{snap_edited_s1.topsis.scores[4]:.4f}" == "1.0000"
    assert snap_paper_s0.topsis is not None
    assert snap_edited_s1.s0_topsis.scores[4] != snap_paper_s0.topsis.scores[4]

    chart_rows, chart_series = build_comparison_chart_rows(
        snap_edited_s1.s0_topsis,
        snap_edited_s1.topsis,
        "S1",
        snap_edited_s1.scenario_labels,
    )
    assert chart_series == ["S0 · Dasar", "S1 · Biaya"]
    assert chart_rows[4]["S0 · Dasar"] == round(float(snap_edited_s1.s0_topsis.scores[4]), 4)
    assert chart_rows[4]["S1 · Biaya"] == 1.0


def test_snapshot_live_identical_rows_produce_tied_rank_one() -> None:
    alternatives, _, benefit_mask, paper_matrix = load_reference_data()
    identical = np.tile(paper_matrix[0], (5, 1))

    snap = build_dashboard_snapshot(
        identical,
        "S0",
        benefit_mask,
        paper_matrix=paper_matrix,
    )
    assert snap.validation_errors == []
    assert snap.topsis is not None
    assert snap.saw is not None
    assert snap.topsis.top_ids == ALTERNATIVE_IDS
    assert snap.saw.top_ids == ALTERNATIVE_IDS

    is_tie, banner = format_top_banner(snap.topsis, alternatives)
    assert is_tie is True
    assert "Peringkat 1 bersama (seri)" in banner
    assert "0.5000" in banner

    rows = format_ranking_rows(snap.topsis, alternatives, score_label="Skor TOPSIS")
    assert all(row["Status"] == "Peringkat 1 (seri)" for row in rows)