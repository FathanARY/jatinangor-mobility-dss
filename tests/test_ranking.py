import numpy as np
import pytest

from prototype.ranking import rank_scores, saw_scores, topsis_scores


@pytest.fixture

def matrix():
    return np.array(
        [
            [10, 20, 30, 2, 40, 3, 2],
            [20, 15, 50, 4, 20, 2, 4],
            [15, 30, 40, 3, 60, 4, 3],
            [25, 10, 20, 5, 80, 1, 5],
            [30, 25, 70, 2, 50, 5, 4],
        ],
        dtype=float,
    )


@pytest.fixture

def weights():
    return np.full(7, 1.0 / 7.0)


@pytest.fixture

def benefit_mask():
    # Contoh arah dari proyek: C1, C2, C4, C6=cost; lainnya=benefit.
    return np.array([False, False, True, False, True, False, True], dtype=bool)


def test_topsis_returns_five_finite_scores(matrix, weights, benefit_mask):
    scores = topsis_scores(matrix, weights, benefit_mask)

    assert scores.shape == (5,)
    assert np.isfinite(scores).all()
    assert np.all((scores >= 0.0) & (scores <= 1.0))


def test_saw_matches_weighted_benefit_cost_normalization(matrix, weights, benefit_mask):
    scores = saw_scores(matrix, weights, benefit_mask)
    normalized = np.empty_like(matrix)

    for column_index in range(7):
        column = matrix[:, column_index]
        if benefit_mask[column_index]:
            normalized[:, column_index] = column / column.max()
        else:
            normalized[:, column_index] = column.min() / column

    expected = normalized @ weights
    np.testing.assert_allclose(scores, expected, rtol=0.0, atol=1e-14)


def test_topsis_identical_rows_receive_neutral_score(weights, benefit_mask):
    identical_matrix = np.tile([10, 20, 30, 2, 40, 3, 2], (5, 1))

    scores = topsis_scores(identical_matrix, weights, benefit_mask)

    np.testing.assert_array_equal(scores, np.full(5, 0.5))


def test_rank_scores_uses_competition_ranking_and_tolerance():
    scores = [0.9, 0.9 - 0.5e-12, 0.8, 0.7, 0.6]

    result = rank_scores(scores)

    assert [result[f"A{i}"]["rank"] for i in range(1, 6)] == [1, 1, 3, 4, 5]
    assert result["A1"]["score"] == 0.9


def test_rank_scores_sorts_descending_without_changing_id_order():
    result = rank_scores([0.2, 0.9, 0.4, 0.7, 0.1])

    assert list(result) == ["A1", "A2", "A3", "A4", "A5"]
    assert [result[f"A{i}"]["rank"] for i in range(1, 6)] == [4, 1, 3, 2, 5]


def test_rank_scores_values_outside_tolerance_get_separate_ranks():
    result = rank_scores([0.9, 0.9 - 1.1e-12, 0.8, 0.7, 0.6])

    assert result["A1"]["rank"] == 1
    assert result["A2"]["rank"] == 2


def test_scoring_functions_do_not_modify_inputs(matrix, weights, benefit_mask):
    original_matrix = matrix.copy()
    original_weights = weights.copy()
    original_mask = benefit_mask.copy()

    topsis_scores(matrix, weights, benefit_mask)
    saw_scores(matrix, weights, benefit_mask)

    np.testing.assert_array_equal(matrix, original_matrix)
    np.testing.assert_array_equal(weights, original_weights)
    np.testing.assert_array_equal(benefit_mask, original_mask)


@pytest.mark.parametrize(
    "bad_matrix",
    [np.ones((5, 6)), np.ones((4, 7)), np.full((5, 7), np.nan)],
)
def test_topsis_rejects_invalid_matrix_shape_or_values(bad_matrix, weights, benefit_mask):
    with pytest.raises(ValueError):
        topsis_scores(bad_matrix, weights, benefit_mask)


def test_saw_rejects_zero_cost_value(matrix, weights, benefit_mask):
    invalid_matrix = matrix.copy()
    invalid_matrix[0, 0] = 0.0

    with pytest.raises(ValueError, match="C1 cost"):
        saw_scores(invalid_matrix, weights, benefit_mask)


def test_saw_rejects_benefit_column_without_positive_maximum(matrix, weights, benefit_mask):
    invalid_matrix = matrix.copy()
    invalid_matrix[:, 2] = 0.0

    with pytest.raises(ValueError, match="C3 benefit"):
        saw_scores(invalid_matrix, weights, benefit_mask)
