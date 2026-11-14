"""Dashboard Streamlit lokal untuk DSS Mobilitas Jatinangor (Peran 4)."""

from __future__ import annotations

from pathlib import Path
import sys

import streamlit as st

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from prototype.dashboard import (
    CRITERION_RULE_LABELS,
    SCENARIO_FOCUS_NOTES,
    build_comparison_chart_rows,
    build_criteria_reference_rows,
    build_dashboard_snapshot,
    build_editor_rows,
    extract_matrix_from_rows,
    format_ranking_rows,
    format_top_banner,
    format_weight_rows,
    load_reference_data,
    resolve_scenarios,
)


def _ensure_session_state(default_scenario: str) -> None:
    if "editor_version" not in st.session_state:
        st.session_state["editor_version"] = 0
    if "scenario_id" not in st.session_state:
        st.session_state["scenario_id"] = default_scenario


def _reset_dashboard_state() -> None:
    current_version = int(st.session_state.get("editor_version", 0))
    st.session_state.pop(f"performance_editor_{current_version}", None)
    st.session_state["editor_version"] = current_version + 1
    st.session_state["scenario_id"] = "S0"


def _build_editor_column_config(criteria: list[dict[str, str]]) -> dict[str, object]:
    column_config: dict[str, object] = {
        "Alternatif": st.column_config.TextColumn(
            "Alternatif",
            disabled=True,
            width="small",
        ),
        "Paket": st.column_config.TextColumn(
            "Paket Intervensi",
            disabled=True,
            width="medium",
        ),
    }
    for criterion in criteria:
        cid = criterion["criterion"]
        rule = CRITERION_RULE_LABELS.get(cid, "-")
        column_config[cid] = st.column_config.NumberColumn(
            f"{cid} · {criterion['name']}",
            help=f"Satuan: {criterion['unit']} | Arah: {criterion['direction']} | Aturan: {rule}",
        )
    return column_config


def render_dashboard() -> None:
    """Render seluruh antarmuka DSS Mobilitas Jatinangor."""
    st.set_page_config(page_title="DSS Mobilitas Jatinangor", layout="wide")
    st.title("DSS Mobilitas Jatinangor")
    st.caption(
        "Dashboard lokal untuk membandingkan lima paket intervensi mobilitas (A1–A5) "
        "pada tujuh kriteria (C1–C7). Matriks kinerja default bersifat sintetis dari "
        "Tabel IV Paper UTS; hasil merupakan ilustrasi sensitivitas model, bukan "
        "rekomendasi kebijakan atau bukti lapangan."
    )

    alternatives, criteria, benefit_mask, paper_matrix = load_reference_data()
    scenario_ids, scenario_labels, _ = resolve_scenarios()
    _ensure_session_state(scenario_ids[0])

    # 1. Input matriks kinerja 5 x 7
    st.header("Input Matriks Kinerja")
    info_col, action_col = st.columns([4, 1])
    with info_col:
        st.caption(
            "Hanya 35 sel nilai kinerja (C1–C7 untuk A1–A5) yang dapat diubah. "
            "Kode alternatif, nama paket, dan jumlah baris terkunci. A0 adalah "
            "status quo konseptual dan tidak memiliki baris kinerja pada matriks."
        )
    with action_col:
        st.button(
            "Reset ke data paper & S0",
            key="reset_button",
            on_click=_reset_dashboard_state,
            width="stretch",
        )

    editor_key = f"performance_editor_{st.session_state['editor_version']}"
    base_rows = build_editor_rows(paper_matrix, alternatives)
    edited_rows = st.data_editor(
        base_rows,
        key=editor_key,
        hide_index=True,
        num_rows="fixed",
        disabled=["Alternatif", "Paket"],
        column_config=_build_editor_column_config(criteria),
        width="stretch",
    )

    current_matrix = extract_matrix_from_rows(edited_rows)
    snapshot = build_dashboard_snapshot(
        current_matrix,
        st.session_state["scenario_id"],
        benefit_mask,
        paper_matrix=paper_matrix,
    )

    if snapshot.is_modified:
        st.warning("Status data: Simulasi hasil edit (berbeda dari data asli paper Tabel IV).")
    else:
        st.success("Status data: Data asli paper (Tabel IV).")

    with st.expander("Kamus kriteria (C1–C7) dan paket intervensi (A0, A1–A5)"):
        st.dataframe(
            build_criteria_reference_rows(criteria),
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
                "Paket": "Status quo (konseptual)",
                "Deskripsi": "Kondisi eksisting sebagai pembanding konseptual; tidak memiliki baris kinerja.",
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
    st.caption(SCENARIO_FOCUS_NOTES.get(snapshot.scenario_id, ""))

    cr_col, scen_col, sum_col = st.columns(3)
    cr_col.metric(
        "CR dasar AHP",
        f"{snapshot.baseline_cr:.4f} (aproksimasi)",
        help=f"Nilai CR aproksimasi 8 desimal: {snapshot.baseline_cr:.8f} (konsisten < 0.10, RI = 1.32).",
    )
    scen_col.metric("Skenario aktif", snapshot.scenario_labels[snapshot.scenario_id])
    sum_col.metric("Total bobot aktif", f"{float(snapshot.active_weights.sum()):.4f}")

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
        format_weight_rows(criteria, snapshot.baseline_weights, snapshot.active_weights),
        hide_index=True,
        width="stretch",
    )

    # 3. Hasil peringkat dan grafik pembanding
    st.header("Hasil")
    if snapshot.validation_errors:
        error_lines = "\n".join(f"- {err}" for err in snapshot.validation_errors)
        st.error(f"Input matriks kinerja tidak valid:\n{error_lines}")
        st.info(
            "Tabel peringkat TOPSIS/SAW dan grafik perbandingan disembunyikan "
            "sampai seluruh sel kinerja valid."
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


if __name__ == "__main__":
    render_dashboard()
