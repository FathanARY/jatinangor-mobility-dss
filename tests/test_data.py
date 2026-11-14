from __future__ import annotations

import ast
import sys
from pathlib import Path

import numpy as np
import pytest

from prototype.data import (
    ALTERNATIVE_IDS,
    CRITERIA_IDS,
    DEFAULT_PERFORMANCE_CSV,
    benefit_mask_from_criteria,
    load_alternatives,
    load_benefit_mask,
    load_criteria,
    load_performance,
)

PAPER_PERFORMANCE = np.array(
    [
        [68.5, 185.0, 52.0, 3.2, 65.0, 2.0, 4.0],
        [78.0, 210.0, 88.0, 1.8, 45.0, 3.0, 4.0],
        [52.4, 120.0, 48.0, 3.5, 50.0, 3.0, 3.0],
        [62.0, 160.0, 60.0, 2.4, 85.0, 4.0, 2.0],
        [44.8, 95.0, 92.0, 1.2, 90.0, 5.0, 5.0],
    ]
)


def test_constants_keep_paper_order() -> None:
    assert ALTERNATIVE_IDS == ("A1", "A2", "A3", "A4", "A5")
    assert CRITERIA_IDS == ("C1", "C2", "C3", "C4", "C5", "C6", "C7")


def test_load_performance_returns_paper_matrix() -> None:
    matrix = load_performance()

    assert isinstance(matrix, np.ndarray)
    assert matrix.shape == (5, 7)
    assert matrix.dtype == float
    assert np.array_equal(matrix, PAPER_PERFORMANCE)


def test_load_performance_rejects_out_of_order_rows(tmp_path: Path) -> None:
    shuffled = tmp_path / "performance.csv"
    shuffled.write_text(
        "alternative,C1,C2,C3,C4,C5,C6,C7\n"
        "A5,44.8,95.0,92.0,1.2,90.0,5.0,5.0\n"
        "A2,78.0,210.0,88.0,1.8,45.0,3.0,4.0\n"
        "A1,68.5,185.0,52.0,3.2,65.0,2.0,4.0\n"
        "A3,52.4,120.0,48.0,3.5,50.0,3.0,3.0\n"
        "A4,62.0,160.0,60.0,2.4,85.0,4.0,2.0\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="A1-A5"):
        load_performance(shuffled)


def test_load_criteria_exposes_names_units_and_directions() -> None:
    criteria = load_criteria()

    assert [item["criterion"] for item in criteria] == list(CRITERIA_IDS)
    assert criteria[0]["name"] == "Rata-rata tundaan"
    assert criteria[0]["unit"] == "detik/kendaraan"
    assert criteria[2]["unit"] == "indeks 0–100"
    assert criteria[3]["direction"] == "cost"
    assert criteria[6]["direction"] == "benefit"


def test_benefit_mask_is_derived_from_criteria_csv() -> None:
    mask = load_benefit_mask()

    assert mask.dtype == bool
    assert mask.shape == (7,)
    # C1, C2, C4, C6 = cost; C3, C5, C7 = benefit
    assert mask.tolist() == [False, False, True, False, True, False, True]


def test_benefit_mask_follows_changed_direction(tmp_path: Path) -> None:
    changed = tmp_path / "criteria.csv"
    rows = [
        "criterion,name,unit,direction",
        "C1,Rata-rata tundaan,detik/kendaraan,benefit",
        "C2,Antrean maksimum,meter,cost",
        "C3,Kelayakan berjalan kaki,indeks 0–100,cost",
        "C4,Risiko konflik penyeberangan,skor 1–5,cost",
        "C5,Akses dan keterandalan feeder,indeks 0–100,benefit",
        "C6,Beban biaya CAPEX–OPEX,skor 1–5,cost",
        "C7,Keselarasan antar-lembaga,skor 1–5,benefit",
    ]
    changed.write_text("\n".join(rows) + "\n", encoding="utf-8")

    mask = load_benefit_mask(changed)

    assert mask.tolist() == [True, False, False, False, True, False, True]


def test_load_alternatives_describes_five_packages() -> None:
    alternatives = load_alternatives()

    assert [item["alternative"] for item in alternatives] == list(ALTERNATIVE_IDS)
    assert alternatives[1]["name"] == "Trotoar dan penyeberangan inklusif"
    assert alternatives[4]["name"] == "Paket terpadu"
    assert all(item["description"] for item in alternatives)


def test_loaders_reject_malformed_csv(tmp_path: Path) -> None:
    missing_column = tmp_path / "criteria.csv"
    missing_column.write_text(
        "criterion,name,unit\nC1,Rata-rata tundaan,detik/kendaraan\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="direction"):
        load_criteria(missing_column)

    unknown_direction = tmp_path / "bad_direction.csv"
    unknown_direction.write_text(
        "criterion,name,unit,direction\n"
        "C1,Rata-rata tundaan,detik/kendaraan,tinggi\n"
        "C2,Antrean maksimum,meter,cost\n"
        "C3,Kelayakan berjalan kaki,indeks 0-100,benefit\n"
        "C4,Risiko konflik penyeberangan,skor 1-5,cost\n"
        "C5,Akses dan keterandalan feeder,indeks 0-100,benefit\n"
        "C6,Beban biaya CAPEX-OPEX,skor 1-5,cost\n"
        "C7,Keselarasan antar-lembaga,skor 1-5,benefit\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="benefit"):
        load_criteria(unknown_direction)

    empty = tmp_path / "empty.csv"
    empty.write_text("criterion,name,unit,direction\n", encoding="utf-8")
    with pytest.raises(ValueError, match="tidak berisi"):
        load_criteria(empty)

    with pytest.raises(FileNotFoundError):
        load_criteria(tmp_path / "does-not-exist.csv")

    partial_performance = tmp_path / "performance.csv"
    partial_performance.write_text(
        "alternative,C1,C2,C3,C4,C5,C6,C7\nA1,68.5,185.0,52.0,3.2,65.0,2.0,4.0\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="A1-A5"):
        load_performance(partial_performance)


def test_module_does_not_import_streamlit() -> None:
    assert "streamlit" not in sys.modules

    data_source = Path(__file__).resolve().parents[1] / "prototype" / "data.py"
    tree = ast.parse(data_source.read_text(encoding="utf-8"))
    imported_modules: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported_modules.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported_modules.add(node.module.split(".")[0])

    assert "streamlit" not in imported_modules


def test_benefit_mask_helper_rejects_wrong_length() -> None:
    with pytest.raises(ValueError, match="7"):
        benefit_mask_from_criteria([{"criterion": "C1", "direction": "cost"}])
