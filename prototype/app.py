"""Dashboard Streamlit lokal untuk DSS Mobilitas Jatinangor."""

from __future__ import annotations

from pathlib import Path
import sys
from typing import Any

import numpy as np
import pydeck as pdk
import streamlit as st

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from prototype.dashboard import (
    CRITERION_RULE_LABELS,
    CUSTOM_RULE_DEFAULTS,
    CUSTOM_RULE_LABELS,
    MAX_CRITERIA,
    SAATY_LABEL_TO_VALUE,
    SAATY_SCALE_LABELS,
    CustomCriterionSpec,
    build_active_criteria_context,
    build_ahp_matrix_rows,
    build_comparison_chart_rows,
    build_criteria_reference_rows,
    build_custom_criterion_spec,
    build_dashboard_snapshot,
    build_editor_rows,
    extract_matrix_from_rows,
    format_ranking_rows,
    format_top_banner,
    format_weight_rows,
    load_reference_data,
    load_spatial_reference_data,
    remove_custom_criterion,
    resolve_scenario_note,
    resolve_scenarios,
    saaty_value_to_label,
    update_custom_criterion_pairwise,
)
from prototype.data import ALTERNATIVE_IDS
from prototype.spatial import (
    VALID_TRANSPORT_MODES,
    SpatialRecommendation,
    build_node_inspection,
)

_RULE_KIND_CHOICES: tuple[str, ...] = ("range_1_5", "positive", "range_0_100")
_DIRECTION_LABELS: dict[str, str] = {
    "benefit": "Benefit (semakin tinggi semakin baik)",
    "cost": "Cost (semakin rendah semakin baik)",
}


def _ensure_session_state(default_scenario: str) -> None:
    if "editor_version" not in st.session_state:
        st.session_state["editor_version"] = 0
    if "scenario_id" not in st.session_state:
        st.session_state["scenario_id"] = default_scenario
    if "custom_criteria" not in st.session_state:
        st.session_state["custom_criteria"] = []
    if "next_custom_index" not in st.session_state:
        st.session_state["next_custom_index"] = 8
    if "saved_columns" not in st.session_state:
        st.session_state["saved_columns"] = None
    if "custom_form_errors" not in st.session_state:
        st.session_state["custom_form_errors"] = []
    if "map_preview_mode" not in st.session_state:
        st.session_state["map_preview_mode"] = "AUTO"
    if "map_mode_filter" not in st.session_state:
        st.session_state["map_mode_filter"] = "ALL"
    if "selected_map_node" not in st.session_state:
        st.session_state["selected_map_node"] = None
    if "last_pydeck_node" not in st.session_state:
        st.session_state["last_pydeck_node"] = None


def _bump_editor_version() -> None:
    current_version = int(st.session_state.get("editor_version", 0))
    st.session_state.pop(f"performance_editor_{current_version}", None)
    st.session_state["editor_version"] = current_version + 1


def _reset_dashboard_state() -> None:
    _bump_editor_version()
    st.session_state["scenario_id"] = "S0"
    st.session_state["custom_criteria"] = []
    st.session_state["next_custom_index"] = 8
    st.session_state["saved_columns"] = None
    st.session_state["custom_form_errors"] = []
    st.session_state["map_preview_mode"] = "AUTO"
    st.session_state["map_mode_filter"] = "ALL"
    st.session_state["selected_map_node"] = None
    st.session_state["last_pydeck_node"] = None
    st.session_state.pop("inspect_node_radio", None)


def _snapshot_columns_from_matrix(
    matrix: np.ndarray,
    criteria_ids: tuple[str, ...],
) -> dict[str, list[float]]:
    return {
        cid: [float(matrix[row_idx, col_idx]) for row_idx in range(len(ALTERNATIVE_IDS))]
        for col_idx, cid in enumerate(criteria_ids)
    }


def _build_seed_matrix(
    default_matrix: np.ndarray,
    criteria_ids: tuple[str, ...],
) -> np.ndarray:
    saved = st.session_state.get("saved_columns")
    if not isinstance(saved, dict):
        return default_matrix
    seeded = np.array(default_matrix, dtype=float, copy=True)
    for col_idx, cid in enumerate(criteria_ids):
        col_vals = saved.get(cid)
        if col_vals is not None and len(col_vals) == len(ALTERNATIVE_IDS):
            for row_idx, val in enumerate(col_vals):
                seeded[row_idx, col_idx] = float(val)
    return seeded


def _build_editor_column_config(
    criteria: list[dict[str, str]],
    custom_rule_labels: dict[str, str],
) -> dict[str, object]:
    merged_rules = dict(CRITERION_RULE_LABELS)
    merged_rules.update(custom_rule_labels)

    column_config: dict[str, object] = {
        "Alternatif": st.column_config.TextColumn(
            "Alternatif",
            disabled=True,
            width="small",
        ),
        "Paket": st.column_config.TextColumn(
            "Pilihan perbaikan",
            disabled=True,
            width="medium",
        ),
    }
    for criterion in criteria:
        cid = criterion["criterion"]
        rule = merged_rules.get(cid, "-")
        column_config[cid] = st.column_config.NumberColumn(
            f"{cid} · {criterion['name']}",
            help=f"Satuan: {criterion['unit']} | Arah: {criterion['direction']} | Aturan: {rule}",
        )
    return column_config


def _render_custom_criteria_panel(
    active_criteria: list[dict[str, str]],
    active_criteria_ids: tuple[str, ...],
    current_matrix: np.ndarray,
    alternatives: list[dict[str, str]],
) -> None:
    custom_list: list[CustomCriterionSpec] = list(st.session_state["custom_criteria"])
    count_label = f" ({len(custom_list)} aktif)" if custom_list else ""

    with st.expander(
        f"Tambah / Kelola Kriteria Kustom — AHP Diperluas{count_label}",
        expanded=bool(st.session_state.get("custom_form_errors")),
    ):
        st.caption(
            "Kriteria C1–C7 tetap mengacu Paper UTS. Anda dapat menambahkan hingga "
            f"{MAX_CRITERIA - 7} kriteria tambahan (maksimal total {MAX_CRITERIA} kriteria) "
            "beserta perbandingan berpasangan skala Saaty terhadap kriteria yang ada; "
            "bobot AHP dan CR aproksimasi (RI Saaty) dihitung ulang secara otomatis."
        )

        if st.session_state.get("custom_form_errors"):
            err_lines = "\n".join(
                f"- {err}" for err in st.session_state["custom_form_errors"]
            )
            st.error(f"Kriteria kustom belum dapat ditambahkan:\n{err_lines}")

        can_add_more = len(active_criteria_ids) < MAX_CRITERIA
        next_cid = f"C{int(st.session_state['next_custom_index'])}"

        if not can_add_more:
            st.info(
                f"Batas maksimum {MAX_CRITERIA} kriteria telah tercapai. Hapus salah "
                "satu kriteria tambahan jika ingin menambah kriteria lain."
            )
        else:
            with st.form("add_custom_criterion_form", clear_on_submit=False):
                st.markdown(f"**Tambah Kriteria Baru (`{next_cid}`)**")
                meta_col1, meta_col2 = st.columns(2)
                with meta_col1:
                    new_name = st.text_input(
                        "Nama kriteria",
                        placeholder="Contoh: Emisi karbon relatif",
                        key="new_criterion_name",
                    )
                    new_direction = st.radio(
                        "Arah kriteria",
                        options=("benefit", "cost"),
                        format_func=lambda d: _DIRECTION_LABELS[d],
                        horizontal=True,
                        key="new_criterion_direction",
                    )
                with meta_col2:
                    new_unit = st.text_input(
                        "Satuan",
                        value="skor 1–5",
                        placeholder="Contoh: skor 1–5, indeks 0–100, g/km",
                        key="new_criterion_unit",
                    )
                    new_rule_kind = st.radio(
                        "Aturan rentang nilai kinerja",
                        options=_RULE_KIND_CHOICES,
                        format_func=lambda rk: CUSTOM_RULE_LABELS[rk],
                        horizontal=True,
                        key="new_criterion_rule_kind",
                    )

                st.markdown(
                    "**Nilai kinerja awal per alternatif (`A1–A5`)** "
                    "*(tetap dapat diedit langsung di tabel matriks setelah ditambahkan)*"
                )
                default_val = CUSTOM_RULE_DEFAULTS.get(new_rule_kind, 3.0)
                val_cols = st.columns(len(ALTERNATIVE_IDS))
                initial_vals: list[float] = []
                for idx, (col, alt) in enumerate(zip(val_cols, alternatives)):
                    with col:
                        initial_vals.append(
                            float(
                                st.number_input(
                                    f"{alt['alternative']}",
                                    value=float(default_val),
                                    step=0.5,
                                    help=alt["name"],
                                    key=f"new_criterion_val_{next_cid}_{idx}",
                                )
                            )
                        )

                st.markdown(
                    f"**Perbandingan Berpasangan AHP (`{next_cid}` dibanding kriteria yang ada)**"
                )
                st.caption(
                    f"Pilih seberapa penting `{next_cid}` relatif terhadap tiap kriteria "
                    "sebelumnya (nilai resiprokal matriks AHP terisi otomatis)."
                )
                pairwise_inputs: dict[str, float] = {}
                pair_cols = st.columns(2)
                for idx, existing in enumerate(active_criteria):
                    prior_id = existing["criterion"]
                    with pair_cols[idx % 2]:
                        selected_label = st.select_slider(
                            f"{next_cid} vs {prior_id} · {existing['name']}",
                            options=SAATY_SCALE_LABELS,
                            value="1 · Sama penting",
                            key=f"new_criterion_pair_{next_cid}_{prior_id}",
                        )
                        pairwise_inputs[prior_id] = SAATY_LABEL_TO_VALUE[selected_label]

                submitted = st.form_submit_button(
                    f"Tambahkan {next_cid} ke model",
                    type="primary",
                )

            if submitted:
                spec, form_errors = build_custom_criterion_spec(
                    criterion_id=next_cid,
                    name=new_name,
                    unit=new_unit,
                    direction=new_direction,
                    rule_kind=new_rule_kind,
                    initial_values=initial_vals,
                    pairwise_vs_prior=pairwise_inputs,
                    prior_criteria_ids=active_criteria_ids,
                )
                if form_errors or spec is None:
                    st.session_state["custom_form_errors"] = form_errors
                    st.rerun()
                else:
                    saved = _snapshot_columns_from_matrix(
                        current_matrix, active_criteria_ids
                    )
                    saved[spec.criterion] = list(spec.initial_values)
                    st.session_state["saved_columns"] = saved
                    st.session_state["custom_criteria"] = [*custom_list, spec]
                    st.session_state["next_custom_index"] = (
                        int(st.session_state["next_custom_index"]) + 1
                    )
                    st.session_state["custom_form_errors"] = []
                    _bump_editor_version()
                    st.rerun()

        if custom_list:
            st.divider()
            st.markdown("**Kriteria Tambahan Aktif**")
            criteria_name_map = {item["criterion"]: item["name"] for item in active_criteria}
            prior_ids_accum: list[str] = [
                item["criterion"]
                for item in active_criteria
                if item["criterion"] not in {s.criterion for s in custom_list}
            ]
            for spec in custom_list:
                row_col1, row_col2 = st.columns([4, 1])
                with row_col1:
                    st.markdown(
                        f"- **{spec.criterion} · {spec.name}** "
                        f"(`{spec.direction}`, satuan: `{spec.unit}`, "
                        f"aturan: `{CUSTOM_RULE_LABELS[spec.rule_kind]}`)"
                    )
                with row_col2:
                    if st.button(
                        f"Hapus {spec.criterion}",
                        key=f"remove_criterion_{spec.criterion}",
                        width="stretch",
                    ):
                        saved = _snapshot_columns_from_matrix(
                            current_matrix, active_criteria_ids
                        )
                        saved.pop(spec.criterion, None)
                        st.session_state["saved_columns"] = saved
                        st.session_state["custom_criteria"] = remove_custom_criterion(
                            custom_list, spec.criterion
                        )
                        st.session_state["custom_form_errors"] = []
                        _bump_editor_version()
                        st.rerun()

                with st.form(f"edit_ahp_form_{spec.criterion}"):
                    st.caption(
                        f"Ubah perbandingan AHP untuk {spec.criterion} terhadap kriteria sebelumnya:"
                    )
                    edit_cols = st.columns(2)
                    edited_pairs: dict[str, float] = {}
                    for idx, prior_id in enumerate(prior_ids_accum):
                        current_val = spec.pairwise_vs_prior.get(prior_id, 1.0)
                        with edit_cols[idx % 2]:
                            chosen = st.select_slider(
                                f"{spec.criterion} vs {prior_id} · {criteria_name_map.get(prior_id, prior_id)}",
                                options=SAATY_SCALE_LABELS,
                                value=saaty_value_to_label(current_val),
                                key=f"edit_pair_{spec.criterion}_{prior_id}",
                            )
                            edited_pairs[prior_id] = SAATY_LABEL_TO_VALUE[chosen]
                    if st.form_submit_button(f"Perbarui bobot AHP {spec.criterion}"):
                        st.session_state["custom_criteria"] = (
                            update_custom_criterion_pairwise(
                                custom_list, spec.criterion, edited_pairs
                            )
                        )
                        st.rerun()

                prior_ids_accum.append(spec.criterion)


def _extract_selected_node_from_pydeck(event: Any) -> str | None:
    if event is None or not hasattr(event, "selection"):
        return None
    selection = event.selection
    objects = getattr(selection, "objects", None)
    if not isinstance(objects, dict):
        return None
    node_hits = objects.get("corridor_nodes")
    if isinstance(node_hits, list) and node_hits:
        first = node_hits[0]
        if isinstance(first, dict) and first.get("node_id"):
            return str(first["node_id"])
    transfer_hits = objects.get("corridor_transfers")
    if isinstance(transfer_hits, list) and transfer_hits:
        first = transfer_hits[0]
        if isinstance(first, dict) and first.get("from_node"):
            return str(first["from_node"])
    return None


def _build_pydeck_map(spatial: SpatialRecommendation) -> pdk.Deck:
    arc_layer = pdk.Layer(
        "ArcLayer",
        id="corridor_transfers",
        data=spatial.transfer_records,
        get_source_position="source_position",
        get_target_position="target_position",
        get_source_color="source_color",
        get_target_color="target_color",
        get_width=5,
        get_height=0.22,
        pickable=True,
        auto_highlight=True,
    )
    node_layer = pdk.Layer(
        "ScatterplotLayer",
        id="corridor_nodes",
        data=spatial.node_records,
        get_position="position",
        get_fill_color="color",
        get_line_color=[15, 23, 42, 225],
        get_radius="radius",
        stroked=True,
        line_width_min_pixels=2,
        radius_min_pixels=6,
        radius_max_pixels=16,
        pickable=True,
        auto_highlight=True,
    )
    label_layer = pdk.Layer(
        "TextLayer",
        id="corridor_labels",
        data=spatial.node_records,
        get_position="position",
        get_text="short_label",
        get_size=11,
        get_color=[15, 23, 42, 245],
        get_background_color=[255, 255, 255, 220],
        background=True,
        background_padding=[3, 2, 3, 2],
        get_pixel_offset=[0, -16],
        get_text_anchor="'middle'",
        get_alignment_baseline="'bottom'",
        pickable=False,
    )

    view_state = pdk.ViewState(
        latitude=spatial.center_lat,
        longitude=spatial.center_lon,
        zoom=spatial.default_zoom,
        pitch=28,
        bearing=0,
    )
    tooltip = {
        "html": (
            "<b>{tooltip_title}</b>"
            "<div style='white-space:pre-line;margin-top:4px;'>{tooltip_body}</div>"
        ),
        "style": {
            "backgroundColor": "#0f172a",
            "color": "#f8fafc",
            "fontSize": "12px",
            "maxWidth": "340px",
            "borderRadius": "8px",
            "padding": "10px",
        },
    }
    return pdk.Deck(
        layers=[arc_layer, node_layer, label_layer],
        initial_view_state=view_state,
        map_provider="carto",
        map_style=pdk.map_styles.ROAD,
        tooltip=tooltip,
    )


def _render_spatial_section(
    spatial: SpatialRecommendation,
    topsis_scores: np.ndarray,
    topsis_ranks: np.ndarray,
    alternatives: list[dict[str, str]],
    corridor_nodes: list[dict[str, Any]],
    corridor_transfers: list[dict[str, str]],
) -> None:
    st.subheader("Peta Titik Rekomendasi Perpindahan — Koridor Jatinangor")
    st.caption(
        "Peta ini menampilkan 12 titik pemberhentian aktual Bus (Trans Metro Pasundan), "
        "Angkot, dan Shuttle Bus (Arnes, Lintas, Bhisa) di sepanjang jalan arteri "
        "koridor pendidikan tinggi Jatinangor (IPDN–IKOPIN–ITB–Griya–Jatos–Unpad–Gerlam Unpad). "
        "Koordinat titik mengacu lokasi pemberhentian aktual, sedangkan pemetaan paket "
        "intervensi (A1–A5) dan alur perpindahan merupakan ilustrasi konseptual "
        "sensitivitas model, bukan hasil survei lalu lintas lapangan."
    )

    alt_names = {alt["alternative"]: alt["name"] for alt in alternatives}
    preview_options = ("AUTO", *ALTERNATIVE_IDS)
    st.radio(
        "Tampilan paket pada peta",
        options=preview_options,
        format_func=lambda opt: (
            f"Otomatis · Rekomendasi Peringkat 1 ({', '.join(spatial.recommended_alternatives)})"
            if opt == "AUTO"
            else f"Pratinjau {opt} · {alt_names[opt]}"
        ),
        horizontal=True,
        key="map_preview_mode",
    )
    st.radio(
        "Filter moda transportasi",
        options=("ALL", *VALID_TRANSPORT_MODES),
        format_func=lambda m: "Semua moda (Bus, Angkot, Shuttle Bus)" if m == "ALL" else m,
        horizontal=True,
        key="map_mode_filter",
    )

    if spatial.is_preview:
        st.warning(spatial.headline)
    elif spatial.is_top_tie:
        st.success(spatial.headline)
    else:
        st.info(spatial.headline)

    stat1, stat2, stat3 = st.columns(3)
    stat1.metric(
        "Titik rekomendasi aktif",
        f"{len(spatial.active_node_ids)} / {spatial.total_visible_nodes} simpul",
    )
    stat2.metric(
        "Alur perpindahan aktif",
        f"{len(spatial.transfer_records)} segmen",
    )
    stat3.metric(
        "Paket ditampilkan",
        ", ".join(spatial.displayed_alternatives),
    )

    deck = _build_pydeck_map(spatial)
    map_event = st.pydeck_chart(
        deck,
        key="corridor_map",
        height=470,
        selection_mode="single-object",
        on_select="rerun",
    )
    clicked_node = _extract_selected_node_from_pydeck(map_event)
    if clicked_node is not None and clicked_node != st.session_state.get("last_pydeck_node"):
        st.session_state["last_pydeck_node"] = clicked_node
        st.session_state["selected_map_node"] = clicked_node
        st.session_state["inspect_node_radio"] = clicked_node
    elif clicked_node is None:
        st.session_state["last_pydeck_node"] = None

    st.caption(
        "Legenda: lingkaran berwarna & busur berarah = titik dan alur perpindahan paket "
        "yang ditampilkan; lingkaran abu-abu = titik konteks koridor non-prioritas. "
        "Arahkan kursor atau klik titik di peta untuk melihat detail simpul."
    )

    st.markdown("**Daftar Titik Prioritas & Alur Perpindahan Aktif**")
    st.dataframe(
        spatial.priority_table_rows,
        hide_index=True,
        width="stretch",
    )

    node_ids = [str(n["node_id"]) for n in corridor_nodes]
    node_labels = {str(n["node_id"]): str(n["short_label"]) for n in corridor_nodes}
    default_node = (
        st.session_state["selected_map_node"]
        if st.session_state.get("selected_map_node") in node_ids
        else (spatial.active_node_ids[0] if spatial.active_node_ids else node_ids[0])
    )
    if st.session_state.get("inspect_node_radio") not in node_ids:
        st.session_state["inspect_node_radio"] = default_node
    with st.expander("Inspeksi Detail Titik Simpul Koridor"):
        selected_nid = st.radio(
            "Pilih titik simpul untuk melihat aksi & keterkaitan antar paket",
            options=node_ids,
            format_func=lambda nid: node_labels[nid],
            horizontal=True,
            key="inspect_node_radio",
        )
        scores_map = {
            aid: float(topsis_scores[idx]) for idx, aid in enumerate(ALTERNATIVE_IDS)
        }
        ranks_map = {
            aid: int(topsis_ranks[idx]) for idx, aid in enumerate(ALTERNATIVE_IDS)
        }
        detail = build_node_inspection(
            selected_nid,
            corridor_nodes,
            corridor_transfers,
            alternatives,
            scores_map,
            ranks_map,
            spatial.displayed_alternatives,
        )
        st.markdown(
            f"**{detail['node_id']} · {detail['name']}** — *{detail['zone']}*  \n"
            f"Moda: `{detail['modes']}` | Peran koridor: `{detail['corridor_role']}` | "
            f"Koordinat aktual: `{detail['latitude']:.6f}, {detail['longitude']:.6f}`  \n"
            f"{detail['description']}"
        )
        st.dataframe(
            detail["package_rows"],
            hide_index=True,
            width="stretch",
        )


def render_dashboard() -> None:
    """Render seluruh antarmuka DSS Mobilitas Jatinangor."""
    st.set_page_config(page_title="DSS Mobilitas Jatinangor", layout="wide")
    st.title("DSS Mobilitas Jatinangor")
    st.caption(
        "Dashboard lokal untuk membandingkan lima pilihan perbaikan transportasi (A1–A5) "
        "di koridor pendidikan tinggi Jatinangor pada tujuh kriteria baku (C1–C7) "
        "serta kriteria tambahan opsional (AHP diperluas). Matriks kinerja default "
        "bersifat sintetis dari Tabel IV Paper UTS; hasil merupakan ilustrasi "
        "sensitivitas model, bukan rekomendasi kebijakan atau bukti lapangan."
    )

    alternatives, base_criteria, _, paper_matrix = load_reference_data()
    corridor_nodes, corridor_transfers = load_spatial_reference_data()
    scenario_ids, scenario_labels, _ = resolve_scenarios()
    _ensure_session_state(scenario_ids[0])

    custom_list: list[CustomCriterionSpec] = list(st.session_state["custom_criteria"])
    active_ctx = build_active_criteria_context(
        base_criteria,
        paper_matrix,
        custom_list,
    )

    # 1. Input matriks kinerja 5 x n
    st.header("Input Matriks Kinerja")
    info_col, action_col = st.columns([4, 1])
    total_cells = len(ALTERNATIVE_IDS) * len(active_ctx.criteria_ids)
    with info_col:
        if active_ctx.custom_count == 0:
            st.caption(
                "Hanya 35 sel nilai kinerja (C1–C7 untuk A1–A5) yang dapat diubah pada "
                "mode standar. Gunakan panel kriteria kustom di bawah untuk menambah "
                "kriteria baru (C8+). A0 menggambarkan kondisi sekarang dan tidak memiliki "
                "nilai kinerja di tabel ini."
            )
        else:
            st.caption(
                f"Mode dinamis aktif: {len(active_ctx.criteria_ids)} kriteria "
                f"(C1–C7 + {active_ctx.custom_count} kriteria tambahan, {total_cells} sel "
                "kinerja dapat diubah). Klik Reset untuk kembali ke matriks paper 5×7 & S0."
            )
    with action_col:
        st.button(
            "Reset ke data paper & S0",
            key="reset_button",
            on_click=_reset_dashboard_state,
            width="stretch",
        )

    editor_key = f"performance_editor_{st.session_state['editor_version']}"
    seed_matrix = _build_seed_matrix(active_ctx.default_matrix, active_ctx.criteria_ids)
    base_rows = build_editor_rows(seed_matrix, alternatives, active_ctx.criteria_ids)
    edited_rows = st.data_editor(
        base_rows,
        key=editor_key,
        hide_index=True,
        num_rows="fixed",
        disabled=["Alternatif", "Paket"],
        column_config=_build_editor_column_config(
            active_ctx.criteria, active_ctx.custom_rule_labels
        ),
        width="stretch",
    )

    current_matrix = extract_matrix_from_rows(
        edited_rows, criteria_ids=active_ctx.criteria_ids
    )

    preview_mode = st.session_state.get("map_preview_mode", "AUTO")
    preview_alt = None if preview_mode == "AUTO" else str(preview_mode)
    mode_filter = str(st.session_state.get("map_mode_filter", "ALL"))

    snapshot = build_dashboard_snapshot(
        current_matrix,
        st.session_state["scenario_id"],
        active_ctx.benefit_mask,
        paper_matrix=paper_matrix,
        criteria_ids=active_ctx.criteria_ids,
        custom_rules=active_ctx.custom_rules,
        require_positive_columns=active_ctx.require_positive_columns,
        pairwise_matrix=(
            active_ctx.pairwise_matrix if active_ctx.custom_count > 0 else None
        ),
        custom_criteria_count=active_ctx.custom_count,
        alternatives=alternatives,
        corridor_nodes=corridor_nodes,
        corridor_transfers=corridor_transfers,
        preview_alternative_id=preview_alt,
        mode_filter=mode_filter,
    )

    if active_ctx.custom_count > 0:
        st.warning(
            f"Status data: Simulasi kriteria kustom (7 kriteria paper + "
            f"{active_ctx.custom_count} kriteria tambahan)."
        )
    elif snapshot.is_modified:
        st.warning("Status data: Simulasi hasil edit (berbeda dari data asli paper Tabel IV).")
    else:
        st.success("Status data: Data asli paper (Tabel IV).")

    _render_custom_criteria_panel(
        active_ctx.criteria,
        active_ctx.criteria_ids,
        current_matrix,
        alternatives,
    )

    with st.expander(
        f"Arti kriteria ({active_ctx.criteria_ids[0]}–{active_ctx.criteria_ids[-1]}) "
        "dan pilihan perbaikan (A0–A5)"
    ):
        st.dataframe(
            build_criteria_reference_rows(
                active_ctx.criteria,
                custom_rule_labels=active_ctx.custom_rule_labels,
            ),
            hide_index=True,
            width="stretch",
        )
        alt_rows = [
            {
                "Alternatif": alt["alternative"],
                "Paket": alt["name"],
                "Deskripsi": alt["description"],
            }
            for alt in alternatives
        ]
        alt_rows.insert(
            0,
            {
                "Alternatif": "A0",
                "Paket": "Kondisi sekarang",
                "Deskripsi": "Gambaran kondisi saat ini. Belum ada nilai kinerja untuk ikut diperingkat.",
            },
        )
        st.dataframe(alt_rows, hide_index=True, width="stretch")

    # 2. Skenario dan bobot AHP
    st.header("Skenario & Bobot Kriteria")
    st.selectbox(
        "Pilih skenario",
        options=snapshot.scenario_ids,
        format_func=lambda sid: snapshot.scenario_labels[sid],
        key="scenario_id",
    )
    st.caption(
        resolve_scenario_note(
            snapshot.scenario_id,
            criteria_ids=snapshot.criteria_ids,
        )
    )

    cr_label = (
        "CR dasar AHP"
        if snapshot.custom_criteria_count == 0
        else f"CR AHP ({len(snapshot.criteria_ids)} kriteria)"
    )
    cr_col, scen_col, sum_col = st.columns(3)
    cr_col.metric(
        cr_label,
        f"{snapshot.baseline_cr:.4f} (aproksimasi)",
        help=(
            f"Nilai CR aproksimasi 8 desimal: {snapshot.baseline_cr:.8f} "
            f"(konsisten < 0.10, n = {len(snapshot.criteria_ids)}, RI = {snapshot.ahp_ri:.2f})."
        ),
    )
    scen_col.metric("Skenario aktif", snapshot.scenario_labels[snapshot.scenario_id])
    sum_col.metric("Total bobot aktif", f"{float(snapshot.active_weights.sum()):.4f}")

    if snapshot.cr_inconsistent:
        st.warning(
            f"Perhatian konsistensi AHP: CR aproksimasi = {snapshot.baseline_cr:.4f} "
            "(>= 0.10). Perbandingan berpasangan kriteria tambahan belum konsisten; "
            "sesuaikan rasio perbandingan pada panel kriteria kustom agar CR < 0.10."
        )

    if not snapshot.scenarios_available:
        if snapshot.weights_is_stub:
            st.warning(
                "Modul prototype/scenarios.py (Peran 2) belum tersedia. Bobot skenario "
                "ini sementara memakai stub bobot dasar S0 dari prototype/ahp.py."
            )
        else:
            st.info(
                "Modul prototype/scenarios.py (Peran 2) belum tersedia. Skenario S0 "
                "memakai bobot asli prototype/ahp.py; preset S1–S3 memakai stub S0 "
                "sampai scenarios.py digabungkan."
            )

    st.dataframe(
        format_weight_rows(
            active_ctx.criteria, snapshot.baseline_weights, snapshot.active_weights
        ),
        hide_index=True,
        width="stretch",
    )

    if snapshot.ahp_pairwise is not None:
        with st.expander(
            f"Lihat matriks perbandingan berpasangan AHP aktif "
            f"({len(snapshot.criteria_ids)}×{len(snapshot.criteria_ids)})"
        ):
            st.dataframe(
                build_ahp_matrix_rows(snapshot.ahp_pairwise, snapshot.criteria_ids),
                hide_index=True,
                width="stretch",
            )

    # 3. Hasil peringkat, grafik pembanding, dan peta rekomendasi spasial
    st.header("Hasil")
    if snapshot.validation_errors:
        error_lines = "\n".join(f"- {err}" for err in snapshot.validation_errors)
        st.error(f"Input matriks kinerja tidak valid:\n{error_lines}")
        st.info(
            "Tabel peringkat TOPSIS/SAW, grafik perbandingan, dan peta rekomendasi "
            "disembunyikan sampai seluruh sel kinerja valid."
        )
        return

    if snapshot.ranking_is_stub:
        st.warning(
            "Mode Pratinjau (Stub): modul prototype/ranking.py (Peran 3) belum tersedia. "
            "Skor dan peringkat sementara menampilkan data acuan fixture "
            "(tests/fixtures/expected_rankings.csv) dan tidak menghitung ulang perubahan sel "
            "sampai ranking.py digabungkan."
        )

    col_topsis, col_saw = st.columns(2)
    with col_topsis:
        st.subheader("TOPSIS (Metode Utama)")
        if snapshot.topsis is not None:
            is_tie, banner_text = format_top_banner(snapshot.topsis, alternatives)
            if is_tie:
                st.success(banner_text)
            else:
                st.info(banner_text)
            st.dataframe(
                format_ranking_rows(
                    snapshot.topsis,
                    alternatives,
                    score_label="Skor TOPSIS",
                ),
                hide_index=True,
                width="stretch",
            )

    with col_saw:
        st.subheader("SAW (Pembanding Antarmetode)")
        if snapshot.saw is not None:
            is_tie, banner_text = format_top_banner(snapshot.saw, alternatives)
            if is_tie:
                st.success(banner_text)
            else:
                st.info(banner_text)
            st.dataframe(
                format_ranking_rows(
                    snapshot.saw,
                    alternatives,
                    score_label="Skor SAW",
                ),
                hide_index=True,
                width="stretch",
            )
        else:
            st.info(
                f"Skor SAW untuk {snapshot.scenario_labels[snapshot.scenario_id]} belum "
                "tersedia pada fixture acuan (hanya memuat SAW S0). Perhitungan SAW "
                "untuk semua skenario aktif otomatis setelah prototype/ranking.py terhubung."
            )

    st.subheader("Perbandingan Skor TOPSIS: S0 vs Skenario Aktif")
    st.caption(
        "Kedua seri dihitung menggunakan matriks kinerja yang sedang tampil di editor "
        "sehingga pengaruh perubahan bobot terisolasi pada matriks yang sama."
    )
    if snapshot.s0_topsis is not None and snapshot.topsis is not None:
        chart_rows, chart_series = build_comparison_chart_rows(
            snapshot.s0_topsis,
            snapshot.topsis,
            snapshot.scenario_id,
            snapshot.scenario_labels,
        )
        st.bar_chart(
            chart_rows,
            x="Alternatif",
            y=chart_series,
            y_label="Skor TOPSIS",
            stack=False,
        )
        if snapshot.scenario_id == "S0":
            st.caption(
                "Skenario aktif saat ini adalah S0 · Dasar. Pilih S1–S3 untuk melihat "
                "perbandingan langsung terhadap S0."
            )

    if snapshot.spatial is not None and snapshot.topsis is not None:
        st.divider()
        _render_spatial_section(
            snapshot.spatial,
            snapshot.topsis.scores,
            snapshot.topsis.ranks,
            alternatives,
            corridor_nodes,
            corridor_transfers,
        )


if __name__ == "__main__":
    render_dashboard()
