from __future__ import annotations

import ast
from pathlib import Path
import sys

import pytest

from prototype.dashboard import build_dashboard_snapshot, load_reference_data
from prototype.data import ALTERNATIVE_IDS
from prototype.spatial import (
    DEFAULT_CORRIDOR_NODES_CSV,
    DEFAULT_CORRIDOR_TRANSFERS_CSV,
    JATINANGOR_LAT_BOUNDS,
    JATINANGOR_LON_BOUNDS,
    build_node_inspection,
    build_spatial_recommendation,
    load_corridor_nodes,
    load_corridor_transfers,
)


def test_spatial_module_does_not_import_streamlit_or_pydeck() -> None:
    assert "streamlit" not in sys.modules
    assert "pydeck" not in sys.modules

    source = Path(__file__).resolve().parents[1] / "prototype" / "spatial.py"
    tree = ast.parse(source.read_text(encoding="utf-8"))
    imported: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module.split(".")[0])

    assert "streamlit" not in imported
    assert "pydeck" not in imported


def test_load_corridor_nodes_and_transfers_integrity() -> None:
    nodes = load_corridor_nodes(DEFAULT_CORRIDOR_NODES_CSV)
    assert len(nodes) == 12
    node_ids = [n["node_id"] for n in nodes]
    assert node_ids == [f"N{i}" for i in range(1, 13)]
    assert all("cileunyi" not in n["name"].lower() for n in nodes)

    by_id = {n["node_id"]: n for n in nodes}
    # Verifikasi koordinat aktual arteri Jatinangor dari pengguna
    assert by_id["N1"]["latitude"] == pytest.approx(-6.935724173901752, abs=1e-9)
    assert by_id["N1"]["longitude"] == pytest.approx(107.76452678126309, abs=1e-9)
    assert by_id["N7"]["latitude"] == pytest.approx(-6.9339719167831735, abs=1e-9)
    assert by_id["N8"]["latitude"] == pytest.approx(-6.932294917232023, abs=1e-9)
    assert by_id["N9"]["name"] == "Arnes Shuttle Jatinangor"
    assert by_id["N10"]["name"] == "Lintas Shuttle Jatinangor"
    assert by_id["N10"]["latitude"] == pytest.approx(-6.932818373280189, abs=1e-9)
    assert by_id["N11"]["name"] == "Bhisa Shuttle Jatinangor"
    assert by_id["N11"]["latitude"] == pytest.approx(-6.932584302094137, abs=1e-9)

    for node in nodes:
        assert JATINANGOR_LAT_BOUNDS[0] <= node["latitude"] <= JATINANGOR_LAT_BOUNDS[1]
        assert JATINANGOR_LON_BOUNDS[0] <= node["longitude"] <= JATINANGOR_LON_BOUNDS[1]
        assert node["modes"]

    transfers = load_corridor_transfers(
        DEFAULT_CORRIDOR_TRANSFERS_CSV,
        valid_node_ids=node_ids,
    )
    covered_alts = {t["alternative"] for t in transfers}
    assert covered_alts == set(ALTERNATIVE_IDS)
    for t in transfers:
        assert t["from_node"] in node_ids
        assert t["to_node"] in node_ids
        assert t["from_node"] != t["to_node"]


def test_spatial_loaders_reject_invalid_coordinates_and_unknown_nodes(
    tmp_path: Path,
) -> None:
    bad_nodes = tmp_path / "bad_nodes.csv"
    bad_nodes.write_text(
        "node_id,short_label,name,modes,zone,latitude,longitude,corridor_role,description\n"
        "N1,N1,Luar Jatinangor,Bus,Zona,-6.2000,106.8000,Role,Desc\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="di luar rentang"):
        load_corridor_nodes(bad_nodes)

    bad_transfers = tmp_path / "bad_transfers.csv"
    bad_transfers.write_text(
        "alternative,transfer_id,from_node,to_node,transfer_type,phase,action_summary\n"
        "A1,T1,N1,N99,Drop-off,Fase 1,Test\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="N99"):
        load_corridor_transfers(bad_transfers, valid_node_ids=("N1", "N2"))


def test_spatial_recommendation_shifts_between_s0_s1_and_edited_s1() -> None:
    alternatives, _, benefit_mask, paper_matrix = load_reference_data()
    nodes = load_corridor_nodes()
    transfers = load_corridor_transfers(valid_node_ids=[n["node_id"] for n in nodes])

    # S0 baseline: pemenang A5 (paket terpadu -> seluruh 12 titik aktif)
    snap_s0 = build_dashboard_snapshot(
        paper_matrix,
        "S0",
        benefit_mask,
        paper_matrix=paper_matrix,
        alternatives=alternatives,
        corridor_nodes=nodes,
        corridor_transfers=transfers,
    )
    assert snap_s0.spatial is not None
    assert snap_s0.spatial.recommended_alternatives == ("A5",)
    assert snap_s0.spatial.displayed_alternatives == ("A5",)
    assert snap_s0.spatial.is_preview is False
    assert snap_s0.spatial.is_top_tie is False
    assert snap_s0.spatial.active_node_ids == tuple(f"N{i}" for i in range(1, 13))
    assert snap_s0.spatial.total_visible_nodes == 12
    assert len(snap_s0.spatial.transfer_records) == 11

    # S1 biaya: pemenang A2 (trotoar & penyeberangan -> 8 titik utama pedestrian)
    snap_s1 = build_dashboard_snapshot(
        paper_matrix,
        "S1",
        benefit_mask,
        paper_matrix=paper_matrix,
        alternatives=alternatives,
        corridor_nodes=nodes,
        corridor_transfers=transfers,
    )
    assert snap_s1.spatial is not None
    assert snap_s1.spatial.recommended_alternatives == ("A2",)
    assert snap_s1.spatial.active_node_ids == (
        "N2",
        "N3",
        "N4",
        "N5",
        "N6",
        "N7",
        "N8",
        "N12",
    )
    assert len(snap_s1.spatial.transfer_records) == 7
    inactive_ids = [
        rec["node_id"] for rec in snap_s1.spatial.node_records if not rec["is_active"]
    ]
    assert inactive_ids == ["N1", "N9", "N10", "N11"]

    # S1 dengan A5/C6 diubah 5 -> 1: pemenang kembali A5 (skor 1.0000 -> seluruh 12 titik)
    edited = paper_matrix.copy()
    edited[4, 5] = 1.0
    snap_s1_edited = build_dashboard_snapshot(
        edited,
        "S1",
        benefit_mask,
        paper_matrix=paper_matrix,
        alternatives=alternatives,
        corridor_nodes=nodes,
        corridor_transfers=transfers,
    )
    assert snap_s1_edited.spatial is not None
    assert snap_s1_edited.spatial.recommended_alternatives == ("A5",)
    assert len(snap_s1_edited.spatial.active_node_ids) == 12


def test_spatial_mode_filtering_isolates_bus_angkot_and_shuttle_bus() -> None:
    alternatives, _, benefit_mask, paper_matrix = load_reference_data()
    nodes = load_corridor_nodes()
    transfers = load_corridor_transfers(valid_node_ids=[n["node_id"] for n in nodes])

    snap_bus = build_dashboard_snapshot(
        paper_matrix,
        "S0",
        benefit_mask,
        paper_matrix=paper_matrix,
        alternatives=alternatives,
        corridor_nodes=nodes,
        corridor_transfers=transfers,
        mode_filter="Bus",
    )
    assert snap_bus.spatial is not None
    assert [r["node_id"] for r in snap_bus.spatial.node_records] == [
        "N2",
        "N3",
        "N5",
        "N7",
        "N8",
    ]
    assert snap_bus.spatial.total_visible_nodes == 5

    snap_shuttle = build_dashboard_snapshot(
        paper_matrix,
        "S0",
        benefit_mask,
        paper_matrix=paper_matrix,
        alternatives=alternatives,
        corridor_nodes=nodes,
        corridor_transfers=transfers,
        mode_filter="Shuttle Bus",
    )
    assert snap_shuttle.spatial is not None
    assert [r["node_id"] for r in snap_shuttle.spatial.node_records] == [
        "N9",
        "N10",
        "N11",
    ]
    assert snap_shuttle.spatial.total_visible_nodes == 3

    snap_angkot = build_dashboard_snapshot(
        paper_matrix,
        "S0",
        benefit_mask,
        paper_matrix=paper_matrix,
        alternatives=alternatives,
        corridor_nodes=nodes,
        corridor_transfers=transfers,
        mode_filter="Angkot",
    )
    assert snap_angkot.spatial is not None
    assert [r["node_id"] for r in snap_angkot.spatial.node_records] == [
        "N1",
        "N2",
        "N4",
        "N5",
        "N6",
        "N7",
        "N8",
        "N12",
    ]
    assert snap_angkot.spatial.total_visible_nodes == 8


def test_spatial_recommendation_handles_preview_and_tied_rank_one() -> None:
    alternatives, _, _, _ = load_reference_data()
    nodes = load_corridor_nodes()
    transfers = load_corridor_transfers(valid_node_ids=[n["node_id"] for n in nodes])
    scores = {"A1": 0.85, "A2": 0.60, "A3": 0.50, "A4": 0.70, "A5": 0.85}
    ranks = {"A1": 1, "A2": 4, "A3": 5, "A4": 3, "A5": 1}

    tied = build_spatial_recommendation(
        ("A1", "A5"),
        scores,
        ranks,
        alternatives,
        nodes,
        transfers,
    )
    assert tied.is_top_tie is True
    assert tied.is_preview is False
    assert "seri" in tied.headline.lower()
    assert tied.displayed_alternatives == ("A1", "A5")
    assert len(tied.transfer_records) == 17  # 6 segmen A1 + 11 segmen A5

    preview = build_spatial_recommendation(
        ("A5",),
        {"A1": 0.23, "A2": 0.59, "A3": 0.25, "A4": 0.45, "A5": 0.8665},
        {"A1": 5, "A2": 2, "A3": 4, "A4": 3, "A5": 1},
        alternatives,
        nodes,
        transfers,
        preview_alternative_id="A4",
    )
    assert preview.is_preview is True
    assert preview.recommended_alternatives == ("A5",)
    assert preview.displayed_alternatives == ("A4",)
    assert preview.active_node_ids == (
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


def test_build_node_inspection_lists_related_packages_ordered_by_rank() -> None:
    alternatives, _, _, _ = load_reference_data()
    nodes = load_corridor_nodes()
    transfers = load_corridor_transfers(valid_node_ids=[n["node_id"] for n in nodes])
    scores = {"A1": 0.2314, "A2": 0.5911, "A3": 0.2532, "A4": 0.4585, "A5": 0.8665}
    ranks = {"A1": 5, "A2": 2, "A3": 4, "A4": 3, "A5": 1}

    detail = build_node_inspection("N8", nodes, transfers, alternatives, scores, ranks, ("A5",))
    assert detail["node_id"] == "N8"
    assert detail["modes"] == "Bus & Angkot"
    assert detail["is_active"] is True
    assert [row["Alternatif"] for row in detail["package_rows"]] == [
        "A5",
        "A2",
        "A4",
        "A3",
        "A1",
    ]


def test_spatial_recommendation_hidden_when_input_invalid() -> None:
    _, _, benefit_mask, paper_matrix = load_reference_data()
    invalid = paper_matrix.copy()
    invalid[1, 3] = 9.0
    snap = build_dashboard_snapshot(
        invalid,
        "S0",
        benefit_mask,
        paper_matrix=paper_matrix,
    )
    assert snap.validation_errors
    assert snap.spatial is None
