import csv
from pathlib import Path

import numpy as np
import pandas as pd

from prototype.ahp import calculate_ahp
from prototype.ranking import rank_scores, saw_scores, topsis_scores
from prototype.scenarios import SCENARIO_IDS, active_weights


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
FIXTURE_PATH = ROOT / "tests" / "fixtures" / "expected_rankings.csv"


def load_project_inputs():
    performance = pd.read_csv(DATA_DIR / "performance.csv")
    criteria = pd.read_csv(DATA_DIR / "criteria.csv")

    alternative_ids = [f"A{i}" for i in range(1, 6)]
    criterion_ids = [f"C{i}" for i in range(1, 8)]

    performance = performance.set_index("alternative").loc[alternative_ids]
    criteria = criteria.set_index("criterion").loc[criterion_ids]

    matrix = performance[criterion_ids].to_numpy(dtype=float)
    benefit_mask = criteria["direction"].eq("benefit").to_numpy(dtype=bool)

    ahp_result = calculate_ahp(DATA_DIR / "ahp_pairwise.csv")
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
