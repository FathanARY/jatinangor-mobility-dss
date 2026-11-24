from __future__ import annotations

import ast
import sys
from pathlib import Path

import numpy as np
import pytest

from prototype.ahp import (
    CRITERIA_IDS,
    DEFAULT_PAIRWISE_CSV,
    RI_7,
    AHPResult,
    calculate_ahp,
    calculate_consistency,
    calculate_weights,
    compute_ahp,
    get_baseline_ahp,
    load_pairwise_matrix,
    normalize_pairwise_columns,
)


def test_load_pairwise_matrix_preserves_order_and_0333() -> None:
    matrix = load_pairwise_matrix(DEFAULT_PAIRWISE_CSV)

    assert matrix.shape == (7, 7)
    assert matrix.dtype == float
    assert np.array_equal(np.diag(matrix), np.ones(7))

    # Pastikan 0.333 dipertahankan apa adanya (bukan 1/3)
    assert matrix[1, 3] == 0.333
    assert matrix[1, 3] != 1.0 / 3.0
    assert matrix[4, 3] == 0.333
    assert matrix[5, 0] == 0.333
    assert matrix[5, 2] == 0.333
    assert matrix[6, 0] == 0.333
    assert matrix[6, 2] == 0.333

    # Pastikan urutan baris/kolom C1-C7 terjaga
    assert matrix[0, 3] == 0.5
    assert matrix[3, 0] == 2.0
    assert matrix[3, 5] == 4.0


def test_normalize_pairwise_columns_sums_to_one() -> None:
    matrix = load_pairwise_matrix()
    normalized = normalize_pairwise_columns(matrix)

    assert normalized.shape == (7, 7)
    assert np.allclose(normalized.sum(axis=0), np.ones(7), atol=1e-12)


def test_baseline_weights_match_paper_reference() -> None:
    res = calculate_ahp()
    direct_weights = calculate_weights(load_pairwise_matrix())

    assert np.array_equal(res.weights, direct_weights)
    assert [round(float(w), 4) for w in res.weights] == [
        0.1837,
        0.1045,
        0.1837,
        0.3031,
        0.1045,
        0.0602,
        0.0602,
    ]
    assert abs(float(res.weights.sum()) - 1.0) <= 1e-12
    assert res.weights[0] == pytest.approx(res.weights[2], abs=1e-12)
    assert res.weights[1] == pytest.approx(res.weights[4], abs=1e-12)
    assert res.weights[5] == pytest.approx(res.weights[6], abs=1e-12)


def test_baseline_consistency_ratio_matches_reference() -> None:
    matrix = load_pairwise_matrix()
    res = calculate_ahp(matrix)
    lmax, ci, cr = calculate_consistency(matrix, res.weights, ri=RI_7)

    assert f"{res.cr:.8f}" == "0.00586460"
    assert f"{res.cr:.4f}" == "0.0059"
    assert res.lambda_max == pytest.approx(7.046447650146744, abs=1e-12)
    assert res.ci == pytest.approx(0.007741275024457354, abs=1e-12)
    assert lmax == res.lambda_max
    assert ci == res.ci
    assert cr == res.cr
    assert res.cr < 0.1


def test_ahp_result_unpacking_and_attributes() -> None:
    matrix = load_pairwise_matrix()
    res = calculate_ahp()

    assert isinstance(res, AHPResult)
    assert isinstance(res, tuple)

    weights, cr = res
    assert np.array_equal(weights, res.weights)
    assert cr == res.cr == res.consistency_ratio
    assert res.ci == res.consistency_index
    assert res.criteria == CRITERIA_IDS
    assert list(res.weights_by_criterion.keys()) == list(CRITERIA_IDS)
    assert sum(res.weights_by_criterion.values()) == pytest.approx(1.0, abs=1e-12)

    assert calculate_ahp(DEFAULT_PAIRWISE_CSV) == res
    assert calculate_ahp(str(DEFAULT_PAIRWISE_CSV)) == res
    assert calculate_ahp(matrix) == res
    assert calculate_ahp(matrix.tolist()) == res
    assert compute_ahp() == res
    assert get_baseline_ahp() == res
    assert res == (weights, cr)


def test_invalid_inputs_raise_value_error(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        normalize_pairwise_columns(np.ones((6, 6)))

    with pytest.raises(ValueError):
        normalize_pairwise_columns(np.ones(7))

    bad_nan = np.ones((7, 7))
    bad_nan[0, 0] = np.nan
    with pytest.raises(ValueError):
        calculate_weights(bad_nan)

    with pytest.raises(ValueError):
        normalize_pairwise_columns(np.zeros((7, 7)))

    matrix = load_pairwise_matrix()
    with pytest.raises(ValueError):
        calculate_consistency(matrix, weights=[0.1, 0.2, 0.3])

    with pytest.raises(ValueError):
        calculate_consistency(matrix, weights=[0.0, 0.2, 0.2, 0.2, 0.2, 0.1, 0.1])

    with pytest.raises(ValueError):
        calculate_consistency(matrix, ri=0.0)

    with pytest.raises(ValueError):
        calculate_consistency(matrix, ri=-1.32)

    bad_csv = tmp_path / "bad_ahp.csv"
    bad_csv.write_text("criterion,C1,C2\nC1,1,2\n", encoding="utf-8")
    with pytest.raises(ValueError):
        load_pairwise_matrix(bad_csv)


def test_module_does_not_import_streamlit() -> None:
    assert "streamlit" not in sys.modules

    ahp_source = Path(__file__).resolve().parents[1] / "prototype" / "ahp.py"
    tree = ast.parse(ahp_source.read_text(encoding="utf-8"))
    imported_modules: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported_modules.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported_modules.add(node.module.split(".")[0])

    assert "streamlit" not in imported_modules


def test_load_pairwise_matrix_accepts_utf8_with_bom(tmp_path: Path) -> None:
    bom_csv = tmp_path / "ahp_pairwise_bom.csv"
    bom_csv.write_text(
        DEFAULT_PAIRWISE_CSV.read_text(encoding="utf-8"),
        encoding="utf-8-sig",
    )

    loaded = load_pairwise_matrix(bom_csv)
    assert np.array_equal(loaded, load_pairwise_matrix(DEFAULT_PAIRWISE_CSV))
