"""Regresi terhadap skor dan peringkat resmi dari *Paper UTS* (Tabel V–VI).

Fixture ``tests/fixtures/expected_rankings.csv`` berisi 20 skor TOPSIS
(S0–S3) dan 5 skor SAW (S0). Tes di file ini memastikan fixture itu utuh dan
konsisten dengan dirinya sendiri, lalu mencocokkan keluaran mesin peringkat
terhadapnya.
"""

from __future__ import annotations

import csv
from pathlib import Path
from types import ModuleType

import numpy as np
import pytest

from prototype.ahp import calculate_ahp
from prototype.data import ALTERNATIVE_IDS, load_benefit_mask, load_performance

FIXTURE_CSV: Path = Path(__file__).resolve().parent / "fixtures" / "expected_rankings.csv"
SCENARIO_IDS: tuple[str, ...] = ("S0", "S1", "S2", "S3")


def _load_fixture() -> list[dict[str, object]]:
    with FIXTURE_CSV.open(encoding="utf-8", newline="") as handle:
        return [
            {
                "method": row["method"].strip(),
                "scenario": row["scenario"].strip(),
                "alternative": row["alternative"].strip(),
                "score": float(row["score"]),
                "rank": int(row["rank"]),
            }
            for row in csv.DictReader(handle)
        ]


FIXTURE_ROWS: list[dict[str, object]] = _load_fixture()


def _group(method: str, scenario: str) -> dict[str, dict[str, object]]:
    return {
        str(row["alternative"]): row
        for row in FIXTURE_ROWS
        if row["method"] == method and row["scenario"] == scenario
    }


def _fixture_groups() -> list[tuple[str, str]]:
    return sorted({(str(r["method"]), str(r["scenario"])) for r in FIXTURE_ROWS})


# --- Integritas fixture -------------------------------------------------------


def test_fixture_has_twenty_topsis_and_five_saw_rows() -> None:
    methods = [row["method"] for row in FIXTURE_ROWS]
    assert len(FIXTURE_ROWS) == 25
    assert methods.count("TOPSIS") == 20
    assert methods.count("SAW") == 5


def test_fixture_covers_every_alternative_once_per_group() -> None:
    assert _fixture_groups() == [
        ("SAW", "S0"),
        ("TOPSIS", "S0"),
        ("TOPSIS", "S1"),
        ("TOPSIS", "S2"),
        ("TOPSIS", "S3"),
    ]
    for method, scenario in _fixture_groups():
        alternatives = [
            row["alternative"]
            for row in FIXTURE_ROWS
            if row["method"] == method and row["scenario"] == scenario
        ]
        assert sorted(alternatives) == list(ALTERNATIVE_IDS), (method, scenario)


@pytest.mark.parametrize(("method", "scenario"), _fixture_groups())
def test_fixture_ranks_follow_descending_scores(method: str, scenario: str) -> None:
    group = _group(method, scenario)
    scores = sorted((float(r["score"]) for r in group.values()), reverse=True)
    for row in group.values():
        # Competition ranking: peringkat = 1 + jumlah skor yang lebih besar.
        expected_rank = 1 + sum(1 for s in scores if s > float(row["score"]))
        assert row["rank"] == expected_rank, row


def test_fixture_scores_are_within_unit_interval() -> None:
    for row in FIXTURE_ROWS:
        assert 0.0 <= float(row["score"]) <= 1.0, row


# --- Regresi mesin peringkat --------------------------------------------------
#
# Kontrak mengikuti implementasi modul Role 2 & Role 3 di main:
#   scenarios.active_weights(scenario_id, baseline) -> np.ndarray (7,)
#   ranking.topsis_scores / saw_scores(matrix, weights, benefit_mask) -> (5,)
#   ranking.rank_scores(scores) -> dict[str, dict[str, float | int]]


def _active_weights(scenario: str) -> np.ndarray:
    baseline = calculate_ahp().weights
    if scenario == "S0":
        return baseline
    scenarios = pytest.importorskip(
        "prototype.scenarios", reason="prototype/scenarios.py (Role 2) belum ada"
    )
    return np.asarray(scenarios.active_weights(scenario, baseline), dtype=float)


def _ranking_module() -> ModuleType:
    return pytest.importorskip(
        "prototype.ranking", reason="prototype/ranking.py (Role 3) belum ada"
    )


def _evaluate(
    method: str, scenario: str, matrix: np.ndarray | None = None
) -> tuple[np.ndarray, np.ndarray]:
    ranking = _ranking_module()
    weights = _active_weights(scenario)
    perf = load_performance() if matrix is None else matrix
    score_fn = ranking.topsis_scores if method == "TOPSIS" else ranking.saw_scores
    scores = np.asarray(score_fn(perf, weights, load_benefit_mask()), dtype=float)
    ranked = ranking.rank_scores(scores)
    ranks = np.array([int(ranked[aid]["rank"]) for aid in ALTERNATIVE_IDS], dtype=int)
    return scores, ranks


@pytest.mark.parametrize(
    "row",
    FIXTURE_ROWS,
    ids=[f"{r['method']}-{r['scenario']}-{r['alternative']}" for r in FIXTURE_ROWS],
)
def test_engine_matches_paper_fixture(row: dict[str, object]) -> None:
    scores, ranks = _evaluate(str(row["method"]), str(row["scenario"]))
    idx = ALTERNATIVE_IDS.index(str(row["alternative"]))
    # Cocok pada 4 desimal; jangan longgarkan toleransi ini (AGENTS.md §5).
    assert round(float(scores[idx]), 4) == pytest.approx(float(row["score"]), abs=1e-9)
    assert int(ranks[idx]) == row["rank"]


# --- Target penerimaan (AGENTS.md §7) -----------------------------------------


def _top(scores: np.ndarray, ranks: np.ndarray) -> tuple[str, float]:
    idx = int(np.argmin(ranks))
    assert int(ranks[idx]) == 1
    return ALTERNATIVE_IDS[idx], round(float(scores[idx]), 4)


def test_acceptance_s0_topsis_puts_a5_first() -> None:
    assert _top(*_evaluate("TOPSIS", "S0")) == ("A5", 0.8665)


def test_acceptance_s1_topsis_puts_a2_first() -> None:
    assert _top(*_evaluate("TOPSIS", "S1")) == ("A2", 0.6138)


def test_acceptance_s1_edit_a5_c6_to_one_puts_a5_first_at_one() -> None:
    matrix = load_performance()
    a5, c6 = ALTERNATIVE_IDS.index("A5"), 5
    assert matrix[a5, c6] == 5
    matrix[a5, c6] = 1.0

    scores, ranks = _evaluate("TOPSIS", "S1", matrix)

    assert _top(scores, ranks) == ("A5", 1.0)
    # Edit tidak boleh bocor ke matriks default.
    assert load_performance()[a5, c6] == 5


def test_acceptance_a1_and_a3_swap_between_topsis_and_saw() -> None:
    # Bukan bug (docs/work-plan.md, Orang 3): TOPSIS menaruh A3 di atas A1,
    # SAW sebaliknya. Tes ini menjaga penjelasan demo tetap benar.
    _, topsis_ranks = _evaluate("TOPSIS", "S0")
    _, saw_ranks = _evaluate("SAW", "S0")
    a1, a3 = ALTERNATIVE_IDS.index("A1"), ALTERNATIVE_IDS.index("A3")
    assert (topsis_ranks[a3], topsis_ranks[a1]) == (4, 5)
    assert (saw_ranks[a1], saw_ranks[a3]) == (4, 5)
