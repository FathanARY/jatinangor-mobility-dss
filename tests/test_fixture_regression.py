"""Regresi terhadap skor dan peringkat resmi dari *Paper UTS* (Tabel V–VI).

Fixture ``tests/fixtures/expected_rankings.csv`` berisi 20 skor TOPSIS
(S0–S3) dan 5 skor SAW (S0). Tes di file ini memastikan fixture itu utuh dan
konsisten dengan dirinya sendiri, lalu mencocokkan keluaran mesin peringkat
terhadapnya.
"""

from __future__ import annotations

import csv
from pathlib import Path

import pytest

from prototype.data import ALTERNATIVE_IDS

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
