"""Model data spasial konseptual koridor Jatinangor (Python murni).

Modul ini memuat titik simpul dan alur perpindahan konseptual di koridor
pendidikan tinggi Jatinangor serta menerjemahkan peringkat TOPSIS aktif menjadi
struktur data siap-tampil untuk peta interaktif. Modul ini tidak mengimpor
Streamlit maupun PyDeck dan tidak menyimpan state global yang dapat berubah.

Catatan etika data: koordinat merujuk lokasi publik landmark koridor Jatinangor
(WGS-84), sedangkan pemetaan titik intervensi dan alur perpindahan bersifat
ilustrasi konseptual sensitivitas model, bukan hasil survei lalu lintas lapangan.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
import math
from pathlib import Path
from typing import Any, Mapping, Sequence

from prototype.data import ALTERNATIVE_IDS, DATA_DIR

DEFAULT_CORRIDOR_NODES_CSV: Path = DATA_DIR / "corridor_nodes.csv"
DEFAULT_CORRIDOR_TRANSFERS_CSV: Path = DATA_DIR / "corridor_transfers.csv"

JATINANGOR_LAT_BOUNDS: tuple[float, float] = (-6.96, -6.90)
JATINANGOR_LON_BOUNDS: tuple[float, float] = (107.73, 107.80)
VALID_TRANSPORT_MODES: tuple[str, ...] = ("Bus", "Angkot", "Shuttle Bus")

ALTERNATIVE_NODE_COLORS: dict[str, tuple[int, int, int, int]] = {
    "A1": (37, 99, 235, 225),   # biru
    "A2": (16, 185, 129, 225),  # hijau zamrud
    "A3": (245, 158, 11, 225),  # kuning-amber
    "A4": (139, 92, 246, 225),  # ungu-indigo
    "A5": (14, 165, 233, 230),  # biru-toska terpadu
}
ALTERNATIVE_ARC_SOURCE_COLORS: dict[str, tuple[int, int, int, int]] = {
    "A1": (59, 130, 246, 210),
    "A2": (16, 185, 129, 210),
    "A3": (245, 158, 11, 210),
    "A4": (139, 92, 246, 210),
    "A5": (6, 182, 212, 215),
}
ALTERNATIVE_ARC_TARGET_COLORS: dict[str, tuple[int, int, int, int]] = {
    "A1": (29, 78, 216, 235),
    "A2": (5, 150, 105, 235),
    "A3": (217, 119, 6, 235),
    "A4": (109, 40, 217, 235),
    "A5": (16, 185, 129, 235),
}
INACTIVE_NODE_COLOR: tuple[int, int, int, int] = (148, 163, 184, 150)
TIE_NODE_COLOR: tuple[int, int, int, int] = (234, 179, 8, 230)


@dataclass(frozen=True)
class SpatialRecommendation:
    """Ringkasan spasial titik & alur rekomendasi perpindahan koridor Jatinangor."""

    recommended_alternatives: tuple[str, ...]
    displayed_alternatives: tuple[str, ...]
    is_preview: bool
    is_top_tie: bool
    headline: str
    node_records: list[dict[str, Any]]
    transfer_records: list[dict[str, Any]]
    priority_table_rows: list[dict[str, Any]]
    active_node_ids: tuple[str, ...]
    center_lat: float
    center_lon: float
    default_zoom: float
    mode_filter: str = "ALL"
    total_visible_nodes: int = 0


def _node_matches_mode(modes_text: str, mode_filter: str | None) -> bool:
    if mode_filter is None or mode_filter == "ALL":
        return True
    tokens = [part.strip().lower() for part in modes_text.replace("&", ",").split(",")]
    return mode_filter.strip().lower() in tokens


def _read_csv_rows(path: Path, required_columns: Sequence[str]) -> list[dict[str, str]]:
    if not path.is_file():
        raise FileNotFoundError(f"Berkas spasial tidak ditemukan: {path}")

    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        fieldnames = reader.fieldnames or []
        missing = [col for col in required_columns if col not in fieldnames]
        if missing:
            raise ValueError(
                f"Kolom wajib tidak ditemukan pada {path.name}: {', '.join(missing)}."
            )
        rows = [dict(row) for row in reader]

    if not rows:
        raise ValueError(f"Berkas {path.name} tidak berisi baris data.")
    return rows


def load_corridor_nodes(
    csv_path: Path | str = DEFAULT_CORRIDOR_NODES_CSV,
) -> list[dict[str, Any]]:
    """Muat daftar titik pemberhentian aktual koridor Jatinangor dalam urutan CSV."""
    path = Path(csv_path)
    required = (
        "node_id",
        "short_label",
        "name",
        "modes",
        "zone",
        "latitude",
        "longitude",
        "corridor_role",
        "description",
    )
    rows = _read_csv_rows(path, required)

    seen_ids: set[str] = set()
    nodes: list[dict[str, Any]] = []
    for row_idx, row in enumerate(rows, start=2):
        node_id = (row.get("node_id") or "").strip()
        if not node_id:
            raise ValueError(f"node_id kosong pada baris {row_idx} berkas {path.name}.")
        if node_id in seen_ids:
            raise ValueError(f"node_id duplikat pada {path.name}: '{node_id}'.")
        seen_ids.add(node_id)

        try:
            lat = float((row.get("latitude") or "").strip())
            lon = float((row.get("longitude") or "").strip())
        except ValueError as exc:
            raise ValueError(
                f"Koordinat tidak valid untuk titik '{node_id}' pada {path.name}."
            ) from exc

        if not (math.isfinite(lat) and math.isfinite(lon)):
            raise ValueError(
                f"Koordinat titik '{node_id}' harus berupa angka hingga (finite)."
            )
        if not (JATINANGOR_LAT_BOUNDS[0] <= lat <= JATINANGOR_LAT_BOUNDS[1]) or not (
            JATINANGOR_LON_BOUNDS[0] <= lon <= JATINANGOR_LON_BOUNDS[1]
        ):
            raise ValueError(
                f"Koordinat titik '{node_id}' ({lat}, {lon}) berada di luar rentang "
                "koridor Jatinangor."
            )

        node = {
            "node_id": node_id,
            "short_label": (row.get("short_label") or "").strip(),
            "name": (row.get("name") or "").strip(),
            "modes": (row.get("modes") or "").strip(),
            "zone": (row.get("zone") or "").strip(),
            "latitude": lat,
            "longitude": lon,
            "corridor_role": (row.get("corridor_role") or "").strip(),
            "description": (row.get("description") or "").strip(),
        }
        for field in ("short_label", "name", "modes", "zone", "corridor_role", "description"):
            if not node[field]:
                raise ValueError(
                    f"Kolom '{field}' kosong untuk titik '{node_id}' pada {path.name}."
                )
        nodes.append(node)

    return nodes


def load_corridor_transfers(
    csv_path: Path | str = DEFAULT_CORRIDOR_TRANSFERS_CSV,
    *,
    valid_node_ids: Sequence[str] | None = None,
) -> list[dict[str, str]]:
    """Muat pemetaan alur perpindahan rekomendasi per paket alternatif (A1–A5)."""
    path = Path(csv_path)
    required = (
        "alternative",
        "transfer_id",
        "from_node",
        "to_node",
        "transfer_type",
        "phase",
        "action_summary",
    )
    rows = _read_csv_rows(path, required)

    allowed_nodes = set(valid_node_ids) if valid_node_ids is not None else None
    seen_transfers: set[str] = set()
    transfers: list[dict[str, str]] = []

    for row_idx, row in enumerate(rows, start=2):
        entry = {col: (row.get(col) or "").strip() for col in required}
        for col in required:
            if not entry[col]:
                raise ValueError(
                    f"Kolom '{col}' kosong pada baris {row_idx} berkas {path.name}."
                )
        if entry["alternative"] not in ALTERNATIVE_IDS:
            raise ValueError(
                f"Alternatif tidak dikenal '{entry['alternative']}' pada baris {row_idx} {path.name}."
            )
        if entry["transfer_id"] in seen_transfers:
            raise ValueError(
                f"transfer_id duplikat pada {path.name}: '{entry['transfer_id']}'."
            )
        seen_transfers.add(entry["transfer_id"])

        if entry["from_node"] == entry["to_node"]:
            raise ValueError(
                f"Alur '{entry['transfer_id']}' tidak boleh memiliki titik asal dan tujuan yang sama."
            )
        if allowed_nodes is not None:
            for endpoint in (entry["from_node"], entry["to_node"]):
                if endpoint not in allowed_nodes:
                    raise ValueError(
                        f"Titik '{endpoint}' pada alur '{entry['transfer_id']}' tidak "
                        "terdaftar di corridor_nodes.csv."
                    )
        transfers.append(entry)

    covered = {item["alternative"] for item in transfers}
    missing_alts = [aid for aid in ALTERNATIVE_IDS if aid not in covered]
    if missing_alts:
        raise ValueError(
            f"Alternatif berikut belum memiliki pemetaan perpindahan pada {path.name}: "
            f"{', '.join(missing_alts)}."
        )

    return transfers


def _pick_node_color(
    is_active: bool,
    displayed_alternatives: tuple[str, ...],
) -> list[int]:
    if not is_active:
        return list(INACTIVE_NODE_COLOR)
    if len(displayed_alternatives) > 1:
        return list(TIE_NODE_COLOR)
    return list(ALTERNATIVE_NODE_COLORS.get(displayed_alternatives[0], (14, 165, 233, 230)))


def build_spatial_recommendation(
    top_ids: Sequence[str],
    scores_by_alternative: Mapping[str, float],
    ranks_by_alternative: Mapping[str, int],
    alternatives: Sequence[Mapping[str, str]],
    nodes: Sequence[Mapping[str, Any]],
    transfers: Sequence[Mapping[str, str]],
    *,
    preview_alternative_id: str | None = None,
    mode_filter: str | None = None,
) -> SpatialRecommendation:
    """Bangun data peta titik rekomendasi & alur perpindahan dari hasil peringkat TOPSIS."""
    recommended = tuple(str(aid) for aid in top_ids)
    if not recommended:
        raise ValueError("Daftar alternatif peringkat 1 (top_ids) tidak boleh kosong.")
    for aid in recommended:
        if aid not in ALTERNATIVE_IDS:
            raise ValueError(f"Alternatif pemenang tidak dikenal: {aid!r}.")

    if preview_alternative_id is not None and preview_alternative_id not in ALTERNATIVE_IDS:
        raise ValueError(f"Alternatif pratinjau tidak dikenal: {preview_alternative_id!r}.")

    normalized_mode = "ALL" if not mode_filter or mode_filter == "ALL" else str(mode_filter).strip()
    if normalized_mode != "ALL" and normalized_mode not in VALID_TRANSPORT_MODES:
        raise ValueError(
            f"Filter moda tidak dikenal: {normalized_mode!r}. "
            f"Pilihan: ALL, {', '.join(VALID_TRANSPORT_MODES)}."
        )

    is_preview = preview_alternative_id is not None and (
        len(recommended) != 1 or preview_alternative_id != recommended[0]
    )
    displayed = (preview_alternative_id,) if preview_alternative_id is not None else recommended
    is_top_tie = len(recommended) > 1

    alt_names = {alt["alternative"]: alt["name"] for alt in alternatives}
    visible_nodes = [
        node for node in nodes if _node_matches_mode(str(node.get("modes", "")), normalized_mode)
    ]
    visible_node_ids = {str(node["node_id"]) for node in visible_nodes}
    nodes_by_id = {str(node["node_id"]): node for node in nodes}

    active_transfers = [
        t
        for t in transfers
        if t["alternative"] in displayed
        and (
            normalized_mode == "ALL"
            or t["from_node"] in visible_node_ids
            or t["to_node"] in visible_node_ids
        )
    ]

    node_connections: dict[str, int] = {str(n["node_id"]): 0 for n in visible_nodes}
    node_actions: dict[str, list[str]] = {str(n["node_id"]): [] for n in visible_nodes}
    node_types: dict[str, list[str]] = {str(n["node_id"]): [] for n in visible_nodes}
    node_phases: dict[str, list[str]] = {str(n["node_id"]): [] for n in visible_nodes}

    transfer_records: list[dict[str, Any]] = []
    for transfer in active_transfers:
        aid = transfer["alternative"]
        src_id = transfer["from_node"]
        dst_id = transfer["to_node"]
        src = nodes_by_id[src_id]
        dst = nodes_by_id[dst_id]

        for endpoint_id in (src_id, dst_id):
            if endpoint_id not in node_connections:
                continue
            node_connections[endpoint_id] += 1
            if transfer["action_summary"] not in node_actions[endpoint_id]:
                node_actions[endpoint_id].append(transfer["action_summary"])
            if transfer["transfer_type"] not in node_types[endpoint_id]:
                node_types[endpoint_id].append(transfer["transfer_type"])
            if transfer["phase"] not in node_phases[endpoint_id]:
                node_phases[endpoint_id].append(transfer["phase"])

        score_val = float(scores_by_alternative[aid])
        rank_val = int(ranks_by_alternative[aid])
        transfer_records.append(
            {
                "transfer_id": transfer["transfer_id"],
                "alternative": aid,
                "package_name": alt_names.get(aid, aid),
                "from_node": src_id,
                "to_node": dst_id,
                "from_name": src["name"],
                "to_name": dst["name"],
                "source_position": [float(src["longitude"]), float(src["latitude"])],
                "target_position": [float(dst["longitude"]), float(dst["latitude"])],
                "source_color": list(
                    ALTERNATIVE_ARC_SOURCE_COLORS.get(aid, (6, 182, 212, 215))
                ),
                "target_color": list(
                    ALTERNATIVE_ARC_TARGET_COLORS.get(aid, (16, 185, 129, 235))
                ),
                "transfer_type": transfer["transfer_type"],
                "phase": transfer["phase"],
                "action_summary": transfer["action_summary"],
                "topsis_score": f"{score_val:.4f}",
                "rank": rank_val,
                "tooltip_title": f"{src['short_label']} -> {dst['short_label']}",
                "tooltip_body": (
                    f"{aid} · {alt_names.get(aid, aid)} (Peringkat {rank_val}, "
                    f"TOPSIS {score_val:.4f})\n"
                    f"Jenis: {transfer['transfer_type']} ({transfer['phase']})\n"
                    f"Aksi: {transfer['action_summary']}"
                ),
            }
        )

    active_node_ids = tuple(
        str(n["node_id"]) for n in visible_nodes if node_connections[str(n["node_id"])] > 0
    )

    displayed_summary = ", ".join(
        f"{aid} · {alt_names.get(aid, aid)} (TOPSIS {float(scores_by_alternative[aid]):.4f})"
        for aid in displayed
    )
    mode_suffix = f" [Filter moda: {normalized_mode}]" if normalized_mode != "ALL" else ""
    if is_preview:
        rec_summary = ", ".join(recommended)
        headline = (
            f"Pratinjau spasial {displayed_summary}{mode_suffix} — "
            f"Rekomendasi utama hasil perhitungan saat ini: {rec_summary}."
        )
    elif is_top_tie:
        headline = (
            f"Titik rekomendasi gabungan (peringkat 1 seri): {displayed_summary}{mode_suffix}."
        )
    else:
        headline = (
            f"Titik rekomendasi utama (Peringkat 1 TOPSIS): {displayed_summary}{mode_suffix}."
        )

    node_records: list[dict[str, Any]] = []
    priority_rows: list[dict[str, Any]] = []
    for node in visible_nodes:
        nid = str(node["node_id"])
        conn_count = node_connections[nid]
        is_active = conn_count > 0
        status = (
            "Titik Rekomendasi Utama"
            if is_active and not is_preview
            else ("Titik Paket Pratinjau" if is_active else "Titik Konteks Koridor")
        )
        color = _pick_node_color(is_active, displayed)
        # Radius disesuaikan skala arteri Jatinangor agar halte berdekatan (IPDN A/B, Lintas/Bhisa) tidak tumpang tindih.
        radius = (20 + min(conn_count, 4) * 4) if is_active else 14
        primary_action = (
            " | ".join(node_actions[nid][:2])
            if node_actions[nid]
            else "Tidak termasuk fokus langsung paket yang ditampilkan."
        )
        transfer_types_text = ", ".join(node_types[nid]) if node_types[nid] else "-"
        phase_text = ", ".join(sorted(set(node_phases[nid]))) if node_phases[nid] else "-"
        modes_text = str(node.get("modes", "-"))

        node_records.append(
            {
                "node_id": nid,
                "short_label": node["short_label"],
                "name": node["name"],
                "modes": modes_text,
                "zone": node["zone"],
                "latitude": float(node["latitude"]),
                "longitude": float(node["longitude"]),
                "position": [float(node["longitude"]), float(node["latitude"])],
                "corridor_role": node["corridor_role"],
                "description": node["description"],
                "is_active": is_active,
                "status": status,
                "connections": conn_count,
                "radius": radius,
                "color": color,
                "transfer_types": transfer_types_text,
                "phase": phase_text,
                "action_summary": primary_action,
                "tooltip_title": f"{node['short_label']} — {status}",
                "tooltip_body": (
                    f"{node['name']} ({node['zone']})\n"
                    f"Moda: {modes_text} | Peran: {node['corridor_role']}\n"
                    f"Koordinat: {float(node['latitude']):.6f}, {float(node['longitude']):.6f}\n"
                    f"Jenis perpindahan: {transfer_types_text}\n"
                    f"Aksi: {primary_action}"
                ),
            }
        )

        if is_active:
            priority_rows.append(
                {
                    "Titik": nid,
                    "Lokasi Simpul": node["name"],
                    "Moda": modes_text,
                    "Zona": node["zone"],
                    "Alur Terhubung": conn_count,
                    "Tahap": phase_text,
                    "Jenis Perpindahan": transfer_types_text,
                }
            )

    priority_rows.sort(key=lambda item: (-int(item["Alur Terhubung"]), str(item["Titik"])))

    coord_source = visible_nodes if visible_nodes else list(nodes)
    lats = [float(n["latitude"]) for n in coord_source]
    lons = [float(n["longitude"]) for n in coord_source]
    center_lat = sum(lats) / len(lats)
    center_lon = sum(lons) / len(lons)

    return SpatialRecommendation(
        recommended_alternatives=recommended,
        displayed_alternatives=displayed,
        is_preview=is_preview,
        is_top_tie=is_top_tie,
        headline=headline,
        node_records=node_records,
        transfer_records=transfer_records,
        priority_table_rows=priority_rows,
        active_node_ids=active_node_ids,
        center_lat=center_lat,
        center_lon=center_lon,
        default_zoom=15.0 if normalized_mode == "ALL" else 15.2,
        mode_filter=normalized_mode,
        total_visible_nodes=len(visible_nodes),
    )


def build_node_inspection(
    node_id: str,
    nodes: Sequence[Mapping[str, Any]],
    transfers: Sequence[Mapping[str, str]],
    alternatives: Sequence[Mapping[str, str]],
    scores_by_alternative: Mapping[str, float],
    ranks_by_alternative: Mapping[str, int],
    displayed_alternatives: Sequence[str],
) -> dict[str, Any]:
    """Bangun detail simpul terpilih beserta seluruh paket yang menyentuh simpul tersebut."""
    nodes_by_id = {str(node["node_id"]): node for node in nodes}
    if node_id not in nodes_by_id:
        raise ValueError(f"Titik simpul tidak dikenal: {node_id!r}.")

    node = nodes_by_id[node_id]
    alt_names = {alt["alternative"]: alt["name"] for alt in alternatives}

    related_by_alt: dict[str, list[dict[str, str]]] = {}
    for transfer in transfers:
        if transfer["from_node"] == node_id or transfer["to_node"] == node_id:
            related_by_alt.setdefault(transfer["alternative"], []).append(dict(transfer))

    package_rows: list[dict[str, Any]] = []
    for aid in ALTERNATIVE_IDS:
        if aid not in related_by_alt:
            continue
        segs = related_by_alt[aid]
        routes = ", ".join(
            f"{seg['from_node']}->{seg['to_node']} ({seg['transfer_type']})"
            for seg in segs
        )
        package_rows.append(
            {
                "Alternatif": aid,
                "Paket": alt_names.get(aid, aid),
                "Peringkat TOPSIS": int(ranks_by_alternative[aid]),
                "Skor TOPSIS": f"{float(scores_by_alternative[aid]):.4f}",
                "Status Peta": "Aktif" if aid in displayed_alternatives else "Tidak aktif",
                "Alur Perpindahan di Titik Ini": routes,
            }
        )
    package_rows.sort(key=lambda row: (int(row["Peringkat TOPSIS"]), str(row["Alternatif"])))

    return {
        "node_id": node_id,
        "name": node["name"],
        "modes": str(node.get("modes", "-")),
        "zone": node["zone"],
        "latitude": float(node["latitude"]),
        "longitude": float(node["longitude"]),
        "corridor_role": node["corridor_role"],
        "description": node["description"],
        "is_active": any(aid in related_by_alt for aid in displayed_alternatives),
        "package_rows": package_rows,
    }


__all__ = [
    "ALTERNATIVE_ARC_SOURCE_COLORS",
    "ALTERNATIVE_ARC_TARGET_COLORS",
    "ALTERNATIVE_NODE_COLORS",
    "DEFAULT_CORRIDOR_NODES_CSV",
    "DEFAULT_CORRIDOR_TRANSFERS_CSV",
    "INACTIVE_NODE_COLOR",
    "JATINANGOR_LAT_BOUNDS",
    "JATINANGOR_LON_BOUNDS",
    "SpatialRecommendation",
    "TIE_NODE_COLOR",
    "VALID_TRANSPORT_MODES",
    "build_node_inspection",
    "build_spatial_recommendation",
    "load_corridor_nodes",
    "load_corridor_transfers",
]
