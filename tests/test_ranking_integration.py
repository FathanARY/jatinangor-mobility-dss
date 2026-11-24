import csv
from pathlib import Path

from prototype.ahp import calculate_ahp
from prototype.data import load_benefit_mask, load_performance
from prototype.ranking import rank_scores, saw_scores, topsis_scores
from prototype.scenarios import active_weights

ROOT = Path(__file__).resolve().parents[1]
FIXTURE_PATH = ROOT / "tests" / "fixtures" / "expected_rankings.csv"


def load_project_inputs():
    matrix = load_performance()
    benefit_mask = load_benefit_mask()
    ahp_result = calculate_ahp()
    return matrix, benefit_mask, ahp_result.weights


def test_all_fixture_scores_and_ranks_match():
    matrix, benefit_mask, baseline_weights = load_project_inputs()

    with FIXTURE_PATH.open(encoding="utf-8", newline="") as handle:
        fixture_rows = list(csv.DictReader(handle))

    assert len(fixture_rows) == 25

    for row in fixture_rows:
        method = row["method"]
        scenario = row["scenario"]
        alternative = row["alternative"]
        expected_score = float(row["score"])
        expected_rank = int(row["rank"])

        weights = active_weights(scenario, baseline_weights)

        if method == "TOPSIS":
            scores = topsis_scores(matrix, weights, benefit_mask)
        elif method == "SAW":
            assert scenario == "S0"
            scores = saw_scores(matrix, weights, benefit_mask)
        else:
            raise AssertionError(f"Metode tidak dikenal: {method}")

        result = rank_scores(scores)[alternative]

        # Fixture menyimpan skor hingga empat angka desimal.
        assert round(result["score"], 4) == round(expected_score, 4)
        assert result["rank"] == expected_rank


def test_s1_a5_c6_sensitivity_case():
    matrix, benefit_mask, baseline_weights = load_project_inputs()
    changed_matrix = matrix.copy()

    # Kasus sensitivitas yang ditetapkan pada rencana kerja Role 3.
    changed_matrix[4, 5] = 1.0

    weights = active_weights("S1", baseline_weights)
    result = rank_scores(topsis_scores(changed_matrix, weights, benefit_mask))

    assert result["A5"]["score"] == 1.0
    assert result["A5"]["rank"] == 1
