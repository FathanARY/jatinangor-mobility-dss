from __future__ import annotations

from itertools import combinations
from pathlib import Path
import sys
from typing import Any

import numpy as np
import pydeck as pdk
import streamlit as st

AKAR_REPO = Path(__file__).resolve().parents[1]
if str(AKAR_REPO) not in sys.path:
    sys.path.insert(0, str(AKAR_REPO))

from prototype import ahp
from prototype.dashboard import (
    LABEL_ATURAN_KRITERIA,
    LABEL_SKOR_KONDISI_SIMPUL,
    NILAI_BAWAAN_ATURAN_KUSTOM,
    LABEL_ATURAN_KUSTOM,
    JUMLAH_MAKSIMUM_KRITERIA,
    NILAI_PER_LABEL_SAATY,
    LABEL_SKALA_SAATY,
    HasilPeringkat,
    KriteriaAktif,
    KriteriaTambahan,
    RingkasanDasbor,
    susun_kriteria_aktif,
    susun_baris_matriks_ahp,
    susun_baris_editor_kondisi_simpul,
    susun_baris_grafik_pembanding,
    susun_baris_acuan_kriteria,
    buat_kriteria_tambahan,
    susun_ringkasan_dasbor,
    susun_baris_editor,
    ambil_matriks_dari_baris,
    format_baris_peringkat,
    format_ringkasan_pemenang,
    format_baris_bobot,
    muat_data_acuan,
    muat_data_acuan_peta,
    hapus_kriteria_tambahan,
    ambil_catatan_skenario,
    ambil_skenario,
    cari_label_saaty,
    perbarui_perbandingan_kriteria_tambahan,
)
from prototype.data import ID_ALTERNATIF, ID_KRITERIA
from prototype.spatial import (
    MODA_TRANSPORTASI,
    RekomendasiSpasial,
    buat_detail_simpul,
)

_PILIHAN_ATURAN: tuple[str, ...] = ("range_1_5", "positive", "range_0_100")
_LABEL_ARAH: dict[str, str] = {
    "benefit": "Benefit (semakin tinggi semakin baik)",
    "cost": "Cost (semakin rendah semakin baik)",
}


def _nilai_awal_sesi(skenario_bawaan: str) -> dict[str, Any]:
    return {
        "scenario_id": skenario_bawaan,
        "custom_criteria": [],
        "next_custom_index": 8,
        "saved_columns": None,
        "custom_form_errors": [],
        "base_pairwise": None,
        "node_conditions": {},
        "map_view_mode": "Koridor",
        "map_preview_mode": "AUTO",
        "map_mode_filter": "ALL",
        "selected_map_node": None,
        "last_pydeck_node": None,
    }


def _siapkan_sesi(skenario_bawaan: str) -> None:
    st.session_state.setdefault("editor_version", 0)
    for kunci, nilai in _nilai_awal_sesi(skenario_bawaan).items():
        st.session_state.setdefault(kunci, nilai)


def _ganti_versi_editor() -> None:
    versi_editor = int(st.session_state.get("editor_version", 0))
    st.session_state.pop(f"performance_editor_{versi_editor}", None)
    st.session_state["editor_version"] = versi_editor + 1


def _reset_dasbor() -> None:
    _ganti_versi_editor()
    st.session_state.update(_nilai_awal_sesi("S0"))
    st.session_state.pop("base_pairwise_pair", None)
    st.session_state.pop("inspect_node_radio", None)


def _salin_kolom_matriks(
    matriks: np.ndarray,
    id_kriteria: tuple[str, ...],
) -> dict[str, list[float]]:
    return {
        kode: matriks[:, indeks].astype(float).tolist()
        for indeks, kode in enumerate(id_kriteria)
    }


def _susun_matriks_editor(
    matriks_bawaan: np.ndarray,
    id_kriteria: tuple[str, ...],
) -> np.ndarray:
    kolom_tersimpan = st.session_state.get("saved_columns")
    if not isinstance(kolom_tersimpan, dict):
        return matriks_bawaan
    matriks_editor = np.array(matriks_bawaan, dtype=float, copy=True)
    for indeks_kolom, id_aktif in enumerate(id_kriteria):
        nilai_kolom = kolom_tersimpan.get(id_aktif)
        if nilai_kolom is not None and len(nilai_kolom) == len(ID_ALTERNATIF):
            matriks_editor[:, indeks_kolom] = nilai_kolom
    return matriks_editor


def _atur_kolom_editor(
    kriteria: list[dict[str, str]],
    label_aturan_tambahan: dict[str, str],
) -> dict[str, object]:
    label_aturan = {**LABEL_ATURAN_KRITERIA, **label_aturan_tambahan}

    pengaturan_kolom: dict[str, object] = {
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
    for butir in kriteria:
        kode = butir["criterion"]
        aturan = label_aturan.get(kode, "-")
        pengaturan_kolom[kode] = st.column_config.NumberColumn(
            f"{kode} · {butir['name']}",
            help=f"Satuan: {butir['unit']} | Arah: {butir['direction']} | Aturan: {aturan}",
        )
    return pengaturan_kolom


def _tampilkan_panel_kriteria_tambahan(
    kriteria_aktif: list[dict[str, str]],
    id_kriteria_aktif: tuple[str, ...],
    matriks_tampil: np.ndarray,
    alternatif: list[dict[str, str]],
) -> None:
    kriteria_tambahan: list[KriteriaTambahan] = list(st.session_state["custom_criteria"])
    label_jumlah = f" ({len(kriteria_tambahan)} aktif)" if kriteria_tambahan else ""

    with st.expander(
        f"Tambah / Kelola Kriteria Kustom — AHP Diperluas{label_jumlah}",
        expanded=bool(st.session_state.get("custom_form_errors")),
    ):
        st.caption(
            "Acuan awal C1–C7 mengikuti Paper UTS. Anda dapat menambahkan hingga "
            f"{JUMLAH_MAKSIMUM_KRITERIA - 7} kriteria tambahan (maksimal total {JUMLAH_MAKSIMUM_KRITERIA} kriteria) "
            "beserta perbandingan berpasangan skala Saaty terhadap kriteria yang ada; "
            "bobot AHP dan CR aproksimasi (RI Saaty) dihitung ulang secara otomatis."
        )

        if st.session_state.get("custom_form_errors"):
            daftar_kesalahan = "\n".join(
                f"- {kesalahan}" for kesalahan in st.session_state["custom_form_errors"]
            )
            st.error(f"Kriteria kustom belum dapat ditambahkan:\n{daftar_kesalahan}")

        bisa_menambah = len(id_kriteria_aktif) < JUMLAH_MAKSIMUM_KRITERIA
        id_baru = f"C{int(st.session_state['next_custom_index'])}"

        if not bisa_menambah:
            st.info(
                f"Batas maksimum {JUMLAH_MAKSIMUM_KRITERIA} kriteria telah tercapai. Hapus salah "
                "satu kriteria tambahan jika ingin menambah kriteria lain."
            )
        else:
            with st.form("add_custom_criterion_form", clear_on_submit=False):
                st.markdown(f"**Tambah Kriteria Baru (`{id_baru}`)**")
                kolom_nama_dan_arah, kolom_satuan_dan_aturan = st.columns(2)
                with kolom_nama_dan_arah:
                    nama_baru = st.text_input(
                        "Nama kriteria",
                        placeholder="Contoh: Emisi karbon relatif",
                        key="new_criterion_name",
                    )
                    arah_baru = st.radio(
                        "Arah kriteria",
                        options=("benefit", "cost"),
                        format_func=lambda arah: _LABEL_ARAH[arah],
                        horizontal=True,
                        key="new_criterion_direction",
                    )
                with kolom_satuan_dan_aturan:
                    satuan_baru = st.text_input(
                        "Satuan",
                        value="skor 1–5",
                        placeholder="Contoh: skor 1–5, indeks 0–100, g/km",
                        key="new_criterion_unit",
                    )
                    jenis_aturan_baru = st.radio(
                        "Aturan rentang nilai kinerja",
                        options=_PILIHAN_ATURAN,
                        format_func=lambda aturan: LABEL_ATURAN_KUSTOM[aturan],
                        horizontal=True,
                        key="new_criterion_rule_kind",
                    )

                st.markdown(
                    "**Nilai kinerja awal per alternatif (`A1–A5`)** "
                    "*(tetap dapat diedit langsung di tabel matriks setelah ditambahkan)*"
                )
                nilai_bawaan = NILAI_BAWAAN_ATURAN_KUSTOM.get(jenis_aturan_baru, 3.0)
                kolom_nilai = st.columns(len(ID_ALTERNATIF))
                nilai_awal: list[float] = []
                for indeks, (kolom, paket) in enumerate(zip(kolom_nilai, alternatif)):
                    with kolom:
                        nilai_awal.append(
                            float(
                                st.number_input(
                                    f"{paket['alternative']}",
                                    value=float(nilai_bawaan),
                                    step=0.5,
                                    help=paket["name"],
                                    key=f"new_criterion_val_{id_baru}_{indeks}",
                                )
                            )
                        )

                st.markdown(
                    f"**Perbandingan Berpasangan AHP (`{id_baru}` dibanding kriteria yang ada)**"
                )
                st.caption(
                    f"Pilih seberapa penting `{id_baru}` relatif terhadap tiap kriteria "
                    "sebelumnya (nilai resiprokal matriks AHP terisi otomatis)."
                )
                rasio_baru: dict[str, float] = {}
                kolom_perbandingan = st.columns(2)
                for indeks, kriteria_lama in enumerate(kriteria_aktif):
                    id_sebelumnya = kriteria_lama["criterion"]
                    with kolom_perbandingan[indeks % 2]:
                        label_terpilih = st.select_slider(
                            f"{id_baru} vs {id_sebelumnya} · {kriteria_lama['name']}",
                            options=LABEL_SKALA_SAATY,
                            value="1 · Sama penting",
                            key=f"new_criterion_pair_{id_baru}_{id_sebelumnya}",
                        )
                        rasio_baru[id_sebelumnya] = NILAI_PER_LABEL_SAATY[label_terpilih]

                formulir_dikirim = st.form_submit_button(
                    f"Tambahkan {id_baru} ke model",
                    type="primary",
                )

            if formulir_dikirim:
                kriteria_baru, kesalahan_formulir = buat_kriteria_tambahan(
                    id_kriteria=id_baru,
                    nama=nama_baru,
                    satuan=satuan_baru,
                    arah=arah_baru,
                    jenis_aturan=jenis_aturan_baru,
                    nilai_awal=nilai_awal,
                    rasio_terhadap_kriteria_sebelumnya=rasio_baru,
                    id_kriteria_sebelumnya=id_kriteria_aktif,
                )
                if kesalahan_formulir or kriteria_baru is None:
                    st.session_state["custom_form_errors"] = kesalahan_formulir
                    st.rerun()
                else:
                    kolom_tersimpan = _salin_kolom_matriks(
                        matriks_tampil, id_kriteria_aktif
                    )
                    kolom_tersimpan[kriteria_baru.id_kriteria] = list(kriteria_baru.nilai_awal)
                    st.session_state["saved_columns"] = kolom_tersimpan
                    st.session_state["custom_criteria"] = [*kriteria_tambahan, kriteria_baru]
                    st.session_state["next_custom_index"] = (
                        int(st.session_state["next_custom_index"]) + 1
                    )
                    st.session_state["custom_form_errors"] = []
                    _ganti_versi_editor()
                    st.rerun()

        if kriteria_tambahan:
            _kelola_kriteria_tambahan(
                kriteria_tambahan, kriteria_aktif, id_kriteria_aktif, matriks_tampil
            )


def _kelola_kriteria_tambahan(
    kriteria_tambahan: list[KriteriaTambahan],
    kriteria_aktif: list[dict[str, str]],
    id_kriteria_aktif: tuple[str, ...],
    matriks_tampil: np.ndarray,
) -> None:
    st.divider()
    st.markdown("**Kriteria Tambahan Aktif**")
    nama_per_kriteria = {butir["criterion"]: butir["name"] for butir in kriteria_aktif}
    id_kriteria_tambahan = {butir.id_kriteria for butir in kriteria_tambahan}
    daftar_id_sebelumnya: list[str] = [
        butir["criterion"]
        for butir in kriteria_aktif
        if butir["criterion"] not in id_kriteria_tambahan
    ]
    for kriteria_baru in kriteria_tambahan:
        kolom_detail, kolom_hapus = st.columns([4, 1])
        with kolom_detail:
            st.markdown(
                f"- **{kriteria_baru.id_kriteria} · {kriteria_baru.nama}** "
                f"(`{kriteria_baru.arah}`, satuan: `{kriteria_baru.satuan}`, "
                f"aturan: `{LABEL_ATURAN_KUSTOM[kriteria_baru.jenis_aturan]}`)"
            )
        with kolom_hapus:
            if st.button(
                f"Hapus {kriteria_baru.id_kriteria}",
                key=f"remove_criterion_{kriteria_baru.id_kriteria}",
                width="stretch",
            ):
                kolom_tersimpan = _salin_kolom_matriks(
                    matriks_tampil, id_kriteria_aktif
                )
                kolom_tersimpan.pop(kriteria_baru.id_kriteria, None)
                st.session_state["saved_columns"] = kolom_tersimpan
                st.session_state["custom_criteria"] = hapus_kriteria_tambahan(
                    kriteria_tambahan, kriteria_baru.id_kriteria
                )
                st.session_state["custom_form_errors"] = []
                _ganti_versi_editor()
                st.rerun()

        with st.form(f"edit_ahp_form_{kriteria_baru.id_kriteria}"):
            st.caption(
                f"Ubah perbandingan AHP untuk {kriteria_baru.id_kriteria} terhadap kriteria sebelumnya:"
            )
            kolom_ubah = st.columns(2)
            rasio_diubah: dict[str, float] = {}
            for indeks, id_sebelumnya in enumerate(daftar_id_sebelumnya):
                nilai_sekarang = kriteria_baru.rasio_terhadap_kriteria_sebelumnya.get(id_sebelumnya, 1.0)
                with kolom_ubah[indeks % 2]:
                    pilihan = st.select_slider(
                        f"{kriteria_baru.id_kriteria} vs {id_sebelumnya} · {nama_per_kriteria.get(id_sebelumnya, id_sebelumnya)}",
                        options=LABEL_SKALA_SAATY,
                        value=cari_label_saaty(nilai_sekarang),
                        key=f"edit_pair_{kriteria_baru.id_kriteria}_{id_sebelumnya}",
                    )
                    rasio_diubah[id_sebelumnya] = NILAI_PER_LABEL_SAATY[pilihan]
            if st.form_submit_button(f"Perbarui bobot AHP {kriteria_baru.id_kriteria}"):
                st.session_state["custom_criteria"] = (
                    perbarui_perbandingan_kriteria_tambahan(
                        kriteria_tambahan, kriteria_baru.id_kriteria, rasio_diubah
                    )
                )
                st.rerun()

        daftar_id_sebelumnya.append(kriteria_baru.id_kriteria)


def _ambil_simpul_terpilih(peristiwa: Any) -> str | None:
    pilihan = getattr(peristiwa, "selection", None)
    objek = getattr(pilihan, "objects", None)
    if not isinstance(objek, dict):
        return None
    for lapisan, kunci in (("corridor_nodes", "node_id"), ("corridor_transfers", "from_node")):
        terpilih = objek.get(lapisan)
        if isinstance(terpilih, list) and terpilih:
            pilihan_pertama = terpilih[0]
            if isinstance(pilihan_pertama, dict) and pilihan_pertama.get(kunci):
                return str(pilihan_pertama[kunci])
    return None


def _buat_peta_pydeck(peta: RekomendasiSpasial) -> pdk.Deck:
    lapisan_alur = pdk.Layer(
        "ArcLayer",
        id="corridor_transfers",
        data=peta.data_alur,
        get_source_position="source_position",
        get_target_position="target_position",
        get_source_color="source_color",
        get_target_color="target_color",
        get_width=5,
        get_height=0.22,
        pickable=True,
        auto_highlight=True,
    )
    lapisan_simpul = pdk.Layer(
        "ScatterplotLayer",
        id="corridor_nodes",
        data=peta.data_simpul,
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
    lapisan_label = pdk.Layer(
        "TextLayer",
        id="corridor_labels",
        data=peta.data_simpul,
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

    tampilan_awal = pdk.ViewState(
        latitude=peta.lintang_pusat,
        longitude=peta.bujur_pusat,
        zoom=peta.perbesaran_awal,
        pitch=28,
        bearing=0,
    )
    keterangan = {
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
        layers=[lapisan_alur, lapisan_simpul, lapisan_label],
        initial_view_state=tampilan_awal,
        map_provider="carto",
        map_style=pdk.map_styles.ROAD,
        tooltip=keterangan,
    )


def _tampilkan_peta(
    peta: RekomendasiSpasial,
    skor_topsis: np.ndarray,
    peringkat_topsis: np.ndarray,
    alternatif: list[dict[str, str]],
    simpul_koridor: list[dict[str, Any]],
    alur_koridor: list[dict[str, str]],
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

    nama_per_paket = {paket["alternative"]: paket["name"] for paket in alternatif}
    st.radio(
        "Mode peta",
        options=("Koridor", "Per Titik"),
        format_func=lambda mode: f"Mode {mode}",
        key="map_view_mode",
        horizontal=True,
        disabled=True,
        help="Mode Per Titik aktif setelah mesin rekomendasi terintegrasi.",
    )
    pilihan_pratinjau = ("AUTO", *ID_ALTERNATIF)
    st.radio(
        "Tampilan paket pada peta",
        options=pilihan_pratinjau,
        format_func=lambda pilihan: (
            f"Otomatis · Rekomendasi Peringkat 1 ({', '.join(peta.alternatif_rekomendasi)})"
            if pilihan == "AUTO"
            else f"Pratinjau {pilihan} · {nama_per_paket[pilihan]}"
        ),
        horizontal=True,
        key="map_preview_mode",
    )
    st.radio(
        "Filter moda transportasi",
        options=("ALL", *MODA_TRANSPORTASI),
        format_func=lambda moda: "Semua moda (Bus, Angkot, Shuttle Bus)" if moda == "ALL" else moda,
        horizontal=True,
        key="map_mode_filter",
    )

    if peta.sedang_pratinjau:
        st.warning(peta.judul)
    elif peta.peringkat_pertama_seri:
        st.success(peta.judul)
    else:
        st.info(peta.judul)

    kolom_simpul, kolom_alur, kolom_paket = st.columns(3)
    kolom_simpul.metric(
        "Titik rekomendasi aktif",
        f"{len(peta.id_simpul_aktif)} / {peta.jumlah_simpul_tampil} simpul",
    )
    kolom_alur.metric(
        "Alur perpindahan aktif",
        f"{len(peta.data_alur)} segmen",
    )
    kolom_paket.metric(
        "Paket ditampilkan",
        ", ".join(peta.alternatif_tampil),
    )

    peta_pydeck = _buat_peta_pydeck(peta)
    peristiwa_peta = st.pydeck_chart(
        peta_pydeck,
        key="corridor_map",
        height=470,
        selection_mode="single-object",
        on_select="rerun",
    )
    simpul_diklik = _ambil_simpul_terpilih(peristiwa_peta)
    if simpul_diklik is not None and simpul_diklik != st.session_state.get("last_pydeck_node"):
        st.session_state["last_pydeck_node"] = simpul_diklik
        st.session_state["selected_map_node"] = simpul_diklik
        st.session_state["inspect_node_radio"] = simpul_diklik
    elif simpul_diklik is None:
        st.session_state["last_pydeck_node"] = None

    st.caption(
        "Legenda: lingkaran berwarna & busur berarah = titik dan alur perpindahan paket "
        "yang ditampilkan; lingkaran abu-abu = titik konteks koridor non-prioritas. "
        "Arahkan kursor atau klik titik di peta untuk melihat detail simpul."
    )

    st.markdown("**Daftar Titik Prioritas & Alur Perpindahan Aktif**")
    st.dataframe(
        peta.baris_prioritas,
        hide_index=True,
        width="stretch",
    )

    label_simpul = {
        str(simpul["node_id"]): str(simpul["short_label"]) for simpul in simpul_koridor
    }
    id_simpul = list(label_simpul)
    if st.session_state.get("inspect_node_radio") not in id_simpul:
        simpul_bawaan = st.session_state.get("selected_map_node")
        if simpul_bawaan not in id_simpul:
            simpul_bawaan = peta.id_simpul_aktif[0] if peta.id_simpul_aktif else id_simpul[0]
        st.session_state["inspect_node_radio"] = simpul_bawaan
    with st.expander("Inspeksi Detail Titik Simpul Koridor"):
        id_simpul_terpilih = st.radio(
            "Pilih titik simpul untuk melihat aksi & keterkaitan antar paket",
            options=id_simpul,
            format_func=lambda kode: label_simpul[kode],
            horizontal=True,
            key="inspect_node_radio",
        )
        skor_per_paket = {
            id_paket: float(skor_topsis[indeks]) for indeks, id_paket in enumerate(ID_ALTERNATIF)
        }
        peringkat_per_paket = {
            id_paket: int(peringkat_topsis[indeks]) for indeks, id_paket in enumerate(ID_ALTERNATIF)
        }
        detail = buat_detail_simpul(
            id_simpul_terpilih,
            simpul_koridor,
            alur_koridor,
            alternatif,
            skor_per_paket,
            peringkat_per_paket,
            peta.alternatif_tampil,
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


def _tampilkan_editor(
    konteks_kriteria: KriteriaAktif,
    alternatif: list[dict[str, str]],
) -> np.ndarray:
    st.header("Input Matriks Kinerja")
    kolom_info, kolom_tindakan = st.columns([4, 1])
    jumlah_sel = len(ID_ALTERNATIF) * len(konteks_kriteria.id_kriteria)
    with kolom_info:
        if konteks_kriteria.jumlah_tambahan == 0:
            st.caption(
                "Hanya 35 sel nilai kinerja (C1–C7 untuk A1–A5) yang dapat diubah pada "
                "mode standar. Gunakan panel kriteria kustom di bawah untuk menambah "
                "kriteria baru (C8+). A0 menggambarkan kondisi sekarang dan tidak memiliki "
                "nilai kinerja di tabel ini."
            )
        else:
            st.caption(
                f"Mode dinamis aktif: {len(konteks_kriteria.id_kriteria)} kriteria "
                f"(C1–C7 + {konteks_kriteria.jumlah_tambahan} kriteria tambahan, {jumlah_sel} sel "
                "kinerja dapat diubah). Klik Reset untuk kembali ke matriks paper 5×7 & S0."
            )
    with kolom_tindakan:
        st.button(
            "Reset ke data paper & S0",
            key="reset_button",
            on_click=_reset_dasbor,
            width="stretch",
        )

    kunci_editor = f"performance_editor_{st.session_state['editor_version']}"
    matriks_editor = _susun_matriks_editor(konteks_kriteria.matriks_bawaan, konteks_kriteria.id_kriteria)
    baris_awal = susun_baris_editor(matriks_editor, alternatif, konteks_kriteria.id_kriteria)
    baris_editor = st.data_editor(
        baris_awal,
        key=kunci_editor,
        hide_index=True,
        num_rows="fixed",
        disabled=["Alternatif", "Paket"],
        column_config=_atur_kolom_editor(
            konteks_kriteria.kriteria, konteks_kriteria.label_aturan_tambahan
        ),
        width="stretch",
    )

    return ambil_matriks_dari_baris(
        baris_editor, id_kriteria=konteks_kriteria.id_kriteria
    )


def _tampilkan_acuan(
    konteks_kriteria: KriteriaAktif,
    alternatif: list[dict[str, str]],
) -> None:
    with st.expander(
        f"Arti kriteria ({konteks_kriteria.id_kriteria[0]}–{konteks_kriteria.id_kriteria[-1]}) "
        "dan pilihan perbaikan (A0–A5)"
    ):
        st.dataframe(
            susun_baris_acuan_kriteria(
                konteks_kriteria.kriteria,
                label_aturan_tambahan=konteks_kriteria.label_aturan_tambahan,
            ),
            hide_index=True,
            width="stretch",
        )
        baris_paket = [
            {
                "Alternatif": paket["alternative"],
                "Paket": paket["name"],
                "Deskripsi": paket["description"],
            }
            for paket in alternatif
        ]
        baris_paket.insert(
            0,
            {
                "Alternatif": "A0",
                "Paket": "Kondisi sekarang",
                "Deskripsi": "Gambaran kondisi saat ini. Belum ada nilai kinerja untuk ikut diperingkat.",
            },
        )
        st.dataframe(baris_paket, hide_index=True, width="stretch")


def _tampilkan_panel_profil() -> None:
    with st.expander("Profil simulasi"):
        st.caption("Kontrol profil aktif setelah modul simpan dan muat terintegrasi.")
        kolom_simpan, kolom_unduh = st.columns(2)
        kolom_simpan.button("Simpan Profil Lokal", width="stretch", disabled=True)
        kolom_unduh.download_button(
            "Unduh .json",
            data=b"",
            file_name="profil-dss.json",
            mime="application/json",
            width="stretch",
            disabled=True,
        )
        st.file_uploader("Unggah .json", type="json", disabled=True)


def _tampilkan_editor_kondisi_simpul(simpul_koridor: list[dict[str, Any]]) -> None:
    with st.expander("Kondisi 12 Titik (N1–N12)", on_change="rerun") as panel:
        if not panel.open:
            return

        st.caption("Kolom skor 1–5 dapat diedit setelah data kondisi titik terintegrasi.")
        baris = susun_baris_editor_kondisi_simpul(
            simpul_koridor,
            st.session_state["node_conditions"],
        )
        konfigurasi = {"node_id": "ID titik", "name": "Nama titik"}
        for kolom, label in LABEL_SKOR_KONDISI_SIMPUL:
            konfigurasi[kolom] = st.column_config.NumberColumn(label, min_value=1, max_value=5)
        st.data_editor(
            baris,
            column_config=konfigurasi,
            hide_index=True,
            num_rows="fixed",
            width="stretch",
            disabled=True,
        )


def _tampilkan_editor_pairwise(matriks_perbandingan: np.ndarray) -> None:
    jumlah_kriteria = len(ID_KRITERIA)
    perbandingan_dasar = matriks_perbandingan[:jumlah_kriteria, :jumlah_kriteria]
    perbarui_sel = getattr(ahp, "perbarui_sel_perbandingan", None)
    with st.expander("Edit Pairwise AHP C1–C7"):
        if perbarui_sel is None:
            st.caption("Pengeditan aktif setelah modul AHP terintegrasi.")
        kolom_pasangan, kolom_rasio = st.columns([2, 1])
        baris, kolom = kolom_pasangan.selectbox(
            "Pasangan kriteria",
            options=tuple(combinations(range(jumlah_kriteria), 2)),
            format_func=lambda pasangan: f"{ID_KRITERIA[pasangan[0]]} terhadap {ID_KRITERIA[pasangan[1]]}",
            key="base_pairwise_pair",
        )
        nilai_awal = float(perbandingan_dasar[baris, kolom])
        nilai = kolom_rasio.number_input(
            "Rasio kepentingan",
            min_value=0.0,
            value=nilai_awal,
            step=0.001,
            format="%.6f",
            help="Rasio positif. Mengubah nilai juga memperbarui sel kebalikannya.",
            key=f"base_pairwise_value_{st.session_state['editor_version']}_{baris}_{kolom}",
            disabled=perbarui_sel is None,
        )
        if perbarui_sel is None or nilai == nilai_awal:
            return
        if nilai is None:
            st.error("Isi rasio kepentingan untuk pasangan ini.")
            return
        try:
            perbandingan_baru = perbarui_sel(perbandingan_dasar, baris, kolom, nilai)
        except ValueError as kesalahan:
            st.error(str(kesalahan))
        else:
            st.session_state["base_pairwise"] = perbandingan_baru
            st.rerun()


def _tampilkan_skenario(
    ringkasan: RingkasanDasbor,
    kriteria: list[dict[str, str]],
) -> None:
    st.header("Skenario & Bobot Kriteria")
    st.selectbox(
        "Pilih skenario",
        options=ringkasan.id_daftar_skenario,
        format_func=lambda kode: ringkasan.label_skenario[kode],
        key="scenario_id",
    )
    st.caption(
        ambil_catatan_skenario(
            ringkasan.id_skenario,
            id_kriteria=ringkasan.id_kriteria,
        )
    )

    label_cr = (
        "CR dasar AHP"
        if ringkasan.jumlah_kriteria_tambahan == 0
        else f"CR AHP ({len(ringkasan.id_kriteria)} kriteria)"
    )
    kolom_cr, kolom_skenario, kolom_total = st.columns(3)
    kolom_cr.metric(
        label_cr,
        f"{ringkasan.cr_dasar:.4f} (aproksimasi)",
        help=(
            f"Nilai CR aproksimasi 8 desimal: {ringkasan.cr_dasar:.8f} "
            f"(konsisten < 0.10, n = {len(ringkasan.id_kriteria)}, RI = {ringkasan.ri_ahp:.2f})."
        ),
    )
    kolom_skenario.metric("Skenario aktif", ringkasan.label_skenario[ringkasan.id_skenario])
    kolom_total.metric("Total bobot aktif", f"{float(ringkasan.bobot_aktif.sum()):.4f}")

    if ringkasan.cr_tidak_konsisten:
        st.warning(
            f"Perhatian konsistensi AHP: CR aproksimasi = {ringkasan.cr_dasar:.4f} "
            "(>= 0.10). Sesuaikan rasio perbandingan berpasangan agar CR < 0.10."
        )

    if not ringkasan.skenario_tersedia:
        if ringkasan.bobot_cadangan:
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
        format_baris_bobot(
            kriteria, ringkasan.bobot_dasar, ringkasan.bobot_aktif
        ),
        hide_index=True,
        width="stretch",
    )

    if ringkasan.perbandingan_ahp is not None:
        with st.expander(
            f"Lihat matriks perbandingan berpasangan AHP aktif "
            f"({len(ringkasan.id_kriteria)}×{len(ringkasan.id_kriteria)})"
        ):
            st.dataframe(
                susun_baris_matriks_ahp(ringkasan.perbandingan_ahp, ringkasan.id_kriteria),
                hide_index=True,
                width="stretch",
            )


def _tampilkan_peringkat(
    hasil: HasilPeringkat, alternatif: list[dict[str, str]], label_skor: str
) -> None:
    seri, pesan_pemenang = format_ringkasan_pemenang(hasil, alternatif)
    if seri:
        st.success(pesan_pemenang)
    else:
        st.info(pesan_pemenang)
    st.dataframe(
        format_baris_peringkat(hasil, alternatif, label_skor=label_skor),
        hide_index=True,
        width="stretch",
    )


def _tampilkan_hasil(
    ringkasan: RingkasanDasbor,
    alternatif: list[dict[str, str]],
    simpul_koridor: list[dict[str, Any]],
    alur_koridor: list[dict[str, str]],
) -> None:
    st.header("Hasil")
    if ringkasan.kesalahan_validasi:
        daftar_kesalahan = "\n".join(f"- {kesalahan}" for kesalahan in ringkasan.kesalahan_validasi)
        st.error(f"Input matriks kinerja tidak valid:\n{daftar_kesalahan}")
        st.info(
            "Tabel peringkat TOPSIS/SAW, grafik perbandingan, dan peta rekomendasi "
            "disembunyikan sampai seluruh sel kinerja valid."
        )
        return

    if ringkasan.peringkat_cadangan:
        st.warning(
            "Mode Pratinjau (Stub): modul prototype/ranking.py (Peran 3) belum tersedia. "
            "Skor dan peringkat sementara menampilkan data acuan fixture "
            "(tests/fixtures/expected_rankings.csv) dan tidak menghitung ulang perubahan sel "
            "sampai ranking.py digabungkan."
        )

    kolom_topsis, kolom_saw = st.columns(2)
    with kolom_topsis:
        st.subheader("TOPSIS (Metode Utama)")
        if ringkasan.topsis is not None:
            _tampilkan_peringkat(ringkasan.topsis, alternatif, "Skor TOPSIS")

    with kolom_saw:
        st.subheader("SAW (Pembanding Antarmetode)")
        if ringkasan.saw is not None:
            _tampilkan_peringkat(ringkasan.saw, alternatif, "Skor SAW")
        else:
            st.info(
                f"Skor SAW untuk {ringkasan.label_skenario[ringkasan.id_skenario]} belum "
                "tersedia pada fixture acuan (hanya memuat SAW S0). Perhitungan SAW "
                "untuk semua skenario aktif otomatis setelah prototype/ranking.py terhubung."
            )

    st.subheader("Perbandingan Skor TOPSIS: S0 vs Skenario Aktif")
    st.caption(
        "Kedua seri dihitung menggunakan matriks kinerja yang sedang tampil di editor "
        "sehingga pengaruh perubahan bobot terisolasi pada matriks yang sama."
    )
    if ringkasan.topsis_s0 is not None and ringkasan.topsis is not None:
        baris_grafik, seri_grafik = susun_baris_grafik_pembanding(
            ringkasan.topsis_s0,
            ringkasan.topsis,
            ringkasan.id_skenario,
            ringkasan.label_skenario,
        )
        st.bar_chart(
            baris_grafik,
            x="Alternatif",
            y=seri_grafik,
            y_label="Skor TOPSIS",
            stack=False,
        )
        if ringkasan.id_skenario == "S0":
            st.caption(
                "Skenario aktif saat ini adalah S0 · Dasar. Pilih S1–S3 untuk melihat "
                "perbandingan langsung terhadap S0."
            )

    if ringkasan.peta is not None and ringkasan.topsis is not None:
        st.divider()
        _tampilkan_peta(
            ringkasan.peta,
            ringkasan.topsis.skor,
            ringkasan.topsis.peringkat,
            alternatif,
            simpul_koridor,
            alur_koridor,
        )


def tampilkan_dasbor() -> None:
    st.set_page_config(page_title="DSS Mobilitas Jatinangor", layout="wide")
    st.title("DSS Mobilitas Jatinangor")
    st.caption(
        "Dashboard lokal untuk membandingkan lima pilihan perbaikan transportasi (A1–A5) "
        "di koridor pendidikan tinggi Jatinangor pada tujuh kriteria baku (C1–C7) "
        "serta kriteria tambahan opsional (AHP diperluas). Matriks kinerja default "
        "bersifat sintetis dari Tabel IV Paper UTS; hasil merupakan ilustrasi "
        "sensitivitas model, bukan rekomendasi kebijakan atau bukti lapangan."
    )

    alternatif, kriteria_dasar, _, matriks_paper = muat_data_acuan()
    simpul_koridor, alur_koridor = muat_data_acuan_peta()
    id_daftar_skenario, _, _ = ambil_skenario()
    _siapkan_sesi(id_daftar_skenario[0])

    kriteria_tambahan: list[KriteriaTambahan] = list(st.session_state["custom_criteria"])
    perbandingan_dasar = st.session_state["base_pairwise"]
    konteks_kriteria = susun_kriteria_aktif(
        kriteria_dasar,
        matriks_paper,
        kriteria_tambahan,
        perbandingan_dasar=perbandingan_dasar,
    )
    matriks_tampil = _tampilkan_editor(konteks_kriteria, alternatif)

    mode_pratinjau = st.session_state.get("map_preview_mode", "AUTO")
    paket_pratinjau = None if mode_pratinjau == "AUTO" else str(mode_pratinjau)
    filter_moda = str(st.session_state.get("map_mode_filter", "ALL"))

    ringkasan = susun_ringkasan_dasbor(
        matriks_tampil,
        st.session_state["scenario_id"],
        konteks_kriteria.penanda_manfaat,
        matriks_paper=matriks_paper,
        id_kriteria=konteks_kriteria.id_kriteria,
        aturan_tambahan=konteks_kriteria.aturan_tambahan,
        kolom_wajib_positif=konteks_kriteria.kolom_wajib_positif,
        matriks_perbandingan=(
            konteks_kriteria.matriks_perbandingan
            if konteks_kriteria.jumlah_tambahan > 0 or perbandingan_dasar is not None
            else None
        ),
        jumlah_kriteria_tambahan=konteks_kriteria.jumlah_tambahan,
        alternatif=alternatif,
        simpul_koridor=simpul_koridor,
        alur_koridor=alur_koridor,
        id_pratinjau_alternatif=paket_pratinjau,
        filter_moda=filter_moda,
    )

    if konteks_kriteria.jumlah_tambahan > 0:
        st.warning(
            f"Status data: Simulasi kriteria kustom (7 kriteria paper + "
            f"{konteks_kriteria.jumlah_tambahan} kriteria tambahan)."
        )
    elif ringkasan.matriks_diubah:
        st.warning("Status data: Simulasi hasil edit (berbeda dari data asli paper Tabel IV).")
    else:
        st.success("Status data: Data asli paper (Tabel IV).")

    _tampilkan_panel_kriteria_tambahan(
        konteks_kriteria.kriteria,
        konteks_kriteria.id_kriteria,
        matriks_tampil,
        alternatif,
    )
    _tampilkan_panel_profil()
    _tampilkan_editor_kondisi_simpul(simpul_koridor)

    _tampilkan_acuan(konteks_kriteria, alternatif)
    _tampilkan_skenario(ringkasan, konteks_kriteria.kriteria)
    _tampilkan_editor_pairwise(konteks_kriteria.matriks_perbandingan)
    _tampilkan_hasil(ringkasan, alternatif, simpul_koridor, alur_koridor)


if __name__ == "__main__":
    tampilkan_dasbor()
