from __future__ import annotations

import numpy as np
import pytest

from prototype import ahp, data, ranking, scenarios
from prototype.dashboard import (
    build_active_criteria_context,
    build_ahp_matrix_rows,
    build_custom_criterion_spec,
    build_dashboard_snapshot,
    load_reference_data,
    remove_custom_criterion,
    update_custom_criterion_pairwise,
)


def test_extended_ahp_preserves_paper_submatrix_and_reciprocals() -> None:
    base_7 = ahp.load_pairwise_matrix()
    # C8 dibandingkan terhadap C1..C7; C9 dibandingkan terhadap C1..C8
    c8_ratios = [1.0, 2.0, 1.0, 0.5, 2.0, 3.0, 3.0]
    c9_ratios = [0.5, 1.0, 0.5, 1.0 / 3.0, 1.0, 2.0, 2.0, 0.5]

    ext_8 = ahp.build_extended_pairwise_matrix(base_7, [c8_ratios])
    assert ext_8.shape == (8, 8)
    assert np.array_equal(ext_8[:7, :7], base_7)
    assert ext_8[1, 3] == 0.333
    assert ext_8[7, 7] == 1.0
    np.testing.assert_allclose(ext_8[7, :7] * ext_8[:7, 7], np.ones(7), atol=1e-15)

    res_8 = ahp.calculate_ahp_dynamic(ext_8, (*ahp.CRITERIA_IDS, "C8"))
    assert res_8.weights.shape == (8,)
    assert res_8.weights.sum() == pytest.approx(1.0, abs=1e-12)
    assert ahp.get_random_index(8) == 1.41
    assert res_8.cr < 0.10

    ext_9 = ahp.build_extended_pairwise_matrix(base_7, [c8_ratios, c9_ratios])
    assert ext_9.shape == (9, 9)
    res_9 = ahp.calculate_ahp_dynamic(ext_9, (*ahp.CRITERIA_IDS, "C8", "C9"))
    assert res_9.weights.shape == (9,)
    assert res_9.weights.sum() == pytest.approx(1.0, abs=1e-12)
    assert ahp.get_random_index(9) == 1.45


def test_extended_ahp_detects_inconsistent_pairwise_matrix() -> None:
    base_7 = ahp.load_pairwise_matrix()
    # C8 jauh lebih penting dari C4 (padahal C4 paling penting) sekaligus jauh lebih rendah dari C6 (terendah)
    inconsistent_c8 = [1.0, 1.0, 1.0, 9.0, 1.0, 1.0 / 9.0, 1.0]
    ext_8 = ahp.build_extended_pairwise_matrix(base_7, [inconsistent_c8])
    res = ahp.calculate_ahp_dynamic(ext_8, (*ahp.CRITERIA_IDS, "C8"))
    assert res.cr >= 0.10


def test_extended_scenarios_preserve_fixed_weights_and_scale_custom_criteria() -> None:
    base_7 = ahp.load_pairwise_matrix()
    ext_9 = ahp.build_extended_pairwise_matrix(
        base_7,
        [
            [1.0] * 7,
            [2.0] * 8,
        ],
    )
    ids_9 = (*ahp.CRITERIA_IDS, "C8", "C9")
    baseline_9 = ahp.calculate_ahp_dynamic(ext_9, ids_9).weights

    for sid in ("S0", "S1", "S2", "S3"):
        w = scenarios.active_weights(sid, baseline_9, criteria_ids=ids_9)
        assert w.shape == (9,)
        assert w.sum() == pytest.approx(1.0, abs=1e-12)
        if sid == "S0":
            assert np.array_equal(w, baseline_9)
        else:
            fixed = scenarios.FIXED_WEIGHTS[sid]
            for cid, fixed_val in fixed.items():
                idx = ids_9.index(cid)
                assert w[idx] == pytest.approx(fixed_val, abs=1e-15)
            rest_idx = [i for i, cid in enumerate(ids_9) if cid not in fixed]
            assert w[rest_idx].sum() == pytest.approx(
                scenarios.REMAINING_TOTAL[sid], abs=1e-12
            )
            np.testing.assert_allclose(
                w[rest_idx] / w[rest_idx].sum(),
                baseline_9[rest_idx] / baseline_9[rest_idx].sum(),
                atol=1e-12,
            )

    note_s1 = scenarios.scenario_note("S1", criteria_ids=ids_9)
    assert "C8" in note_s1 and "C9" in note_s1 and "0,70" in note_s1


def test_custom_criterion_definition_rejects_cost_with_zero_to_100() -> None:
    spec, errors = build_custom_criterion_spec(
        criterion_id="C8",
        name="Emisi karbon",
        unit="indeks 0–100",
        direction="cost",
        rule_kind="range_0_100",
        initial_values=[10.0, 20.0, 30.0, 40.0, 50.0],
        pairwise_vs_prior={cid: 1.0 for cid in data.CRITERIA_IDS},
        prior_criteria_ids=data.CRITERIA_IDS,
    )
    assert spec is None
    assert any("cost" in err.lower() and "0–100" in err for err in errors)


def test_dynamic_validation_reports_offending_custom_cell_and_zero_benefit_column() -> None:
    paper = data.load_performance()
    ids_8 = (*data.CRITERIA_IDS, "C8")

    # C8 aturan 1-5: sel A2, C8 = 6.5 harus ditolak
    mat_1_5 = np.hstack([paper, np.array([[3.0], [6.5], [2.0], [4.0], [5.0]])])
    errors = data.validate_performance(
        mat_1_5,
        criteria_ids=ids_8,
        custom_rules={"C8": data.rule_spec_for_kind("range_1_5")},
    )
    assert errors == ["A2, C8 harus di antara 1 dan 5 (diterima 6.5)."]

    # C8 benefit 0-100 seluruhnya nol harus ditolak untuk penyebut SAW
    mat_zero = np.hstack([paper, np.zeros((5, 1))])
    errors_zero = data.validate_performance(
        mat_zero,
        criteria_ids=ids_8,
        custom_rules={"C8": data.rule_spec_for_kind("range_0_100")},
        require_positive_columns=("C8",),
    )
    assert errors_zero == ["C8 harus memiliki minimal satu nilai positif."]


def test_ranking_supports_5x8_matrix_and_matches_manual_formulas() -> None:
    paper = data.load_performance()
    extra_col = np.array([[4.0], [2.0], [3.0], [5.0], [1.0]], dtype=float)
    mat_8 = np.hstack([paper, extra_col])
    mask_8 = np.append(data.load_benefit_mask(), True)  # C8 = benefit
    weights_8 = np.full(8, 1.0 / 8.0, dtype=float)

    topsis_actual = ranking.topsis_scores(mat_8, weights_8, mask_8)
    saw_actual = ranking.saw_scores(
        mat_8, weights_8, mask_8, criteria_ids=(*data.CRITERIA_IDS, "C8")
    )

    # Referensi manual TOPSIS 5x8
    norm_t = mat_8 / np.linalg.norm(mat_8, axis=0)
    weighted_t = norm_t * weights_8
    ideal_pos = np.where(mask_8, weighted_t.max(axis=0), weighted_t.min(axis=0))
    ideal_neg = np.where(mask_8, weighted_t.min(axis=0), weighted_t.max(axis=0))
    d_pos = np.linalg.norm(weighted_t - ideal_pos, axis=1)
    d_neg = np.linalg.norm(weighted_t - ideal_neg, axis=1)
    topsis_expected = d_neg / (d_pos + d_neg)

    # Referensi manual SAW 5x8
    norm_s = np.empty_like(mat_8)
    for col_idx in range(8):
        col = mat_8[:, col_idx]
        norm_s[:, col_idx] = col / col.max() if mask_8[col_idx] else col.min() / col
    saw_expected = norm_s @ weights_8

    np.testing.assert_allclose(topsis_actual, topsis_expected, rtol=0.0, atol=1e-14)
    np.testing.assert_allclose(saw_actual, saw_expected, rtol=0.0, atol=1e-14)


def test_dashboard_snapshot_with_custom_criterion_can_shift_winner_and_map() -> None:
    alternatives, base_criteria, _, paper_matrix = load_reference_data()

    # Tambah C8 dengan bobot sangat tinggi (9x lebih penting) yang mengunggulkan A4
    spec_c8, errs = build_custom_criterion_spec(
        criterion_id="C8",
        name="Kapasitas integrasi parkir komunal",
        unit="skor 1–5",
        direction="benefit",
        rule_kind="range_1_5",
        initial_values=[1.0, 1.0, 1.0, 5.0, 1.0],
        pairwise_vs_prior={cid: 9.0 for cid in data.CRITERIA_IDS},
        prior_criteria_ids=data.CRITERIA_IDS,
    )
    assert errs == [] and spec_c8 is not None

    ctx = build_active_criteria_context(base_criteria, paper_matrix, [spec_c8])
    assert ctx.criteria_ids == (*data.CRITERIA_IDS, "C8")
    assert ctx.default_matrix.shape == (5, 8)
    assert ctx.pairwise_matrix.shape == (8, 8)
    assert len(build_ahp_matrix_rows(ctx.pairwise_matrix, ctx.criteria_ids)) == 8

    snap = build_dashboard_snapshot(
        ctx.default_matrix,
        "S0",
        ctx.benefit_mask,
        paper_matrix=paper_matrix,
        criteria_ids=ctx.criteria_ids,
        custom_rules=ctx.custom_rules,
        require_positive_columns=ctx.require_positive_columns,
        pairwise_matrix=ctx.pairwise_matrix,
        custom_criteria_count=ctx.custom_count,
        alternatives=alternatives,
    )
    assert snap.validation_errors == []
    assert snap.is_modified is True
    assert snap.ahp_ri == 1.41
    assert snap.active_weights.shape == (8,)
    assert snap.active_weights.sum() == pytest.approx(1.0, abs=1e-12)
    assert snap.active_weights[7] > 0.40  # bobot C8 mendominasi
    assert snap.topsis is not None
    assert snap.topsis.top_ids == ("A4",)
    assert snap.spatial is not None
    assert snap.spatial.recommended_alternatives == ("A4",)
    assert snap.spatial.active_node_ids == (
        "N2",
        "N3",
        "N5",
        "N7",
        "N8",
        "N9",
        "N10",
        "N11",
        "N12",
    )

    # Uji pembaruan perbandingan AHP dan penghapusan kriteria kustom
    updated_list = update_custom_criterion_pairwise([spec_c8], "C8", {"C1": 0.5})
    assert updated_list[0].pairwise_vs_prior["C1"] == 0.5
    after_remove = remove_custom_criterion(updated_list, "C8")
    assert after_remove == []
