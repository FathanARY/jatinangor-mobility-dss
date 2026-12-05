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

from prototype.dashboard import (
    LABEL_ATURAN_KRITERIA,
    LABEL_SKOR_KONDISI_SIMPUL,
    MODE_PETA,
    NILAI_BAWAAN_ATURAN_KUSTOM,
    LABEL_ATURAN_KUSTOM,
    JUMLAH_MAKSIMUM_KRITERIA,
    NILAI_PER_LABEL_SAATY,
    LABEL_SKALA_SAATY,
    HasilPeringkat,
    KriteriaAktif,
    KriteriaTambahan,
    PetaPerSimpul,
    RingkasanDasbor,
    susun_kriteria_aktif,
    susun_baris_matriks_ahp,
    susun_baris_editor_kondisi_simpul,
    susun_baris_grafik_pembanding,
    susun_baris_acuan_kriteria,
    buat_kriteria_tambahan,
    susun_ringkasan_dasbor,
    susun_baris_editor,
    ambil_kondisi_simpul_dari_baris,
    ambil_matriks_dari_baris,
    format_baris_peringkat,
    format_ringkasan_pemenang,
    format_baris_bobot,
    impor_profil_json,
    muat_data_acuan,
    muat_data_acuan_peta,
    muat_profil_dasbor_lokal,
    hapus_kriteria_tambahan,
    ambil_catatan_skenario,
    ambil_skenario,
    cari_label_saaty,
    perbandingan_berubah,
    profil_lokal_tersedia,
    perbarui_perbandingan_kriteria_tambahan,
    perbarui_sel_perbandingan,
    salin_kondisi_simpul,
    siapkan_ekspor_profil,
    simpan_profil_dasbor_lokal,
)
from prototype.data import (
    ID_ALTERNATIF,
    ID_KRITERIA,
    reset_kondisi_simpul,
    validasi_kondisi_simpul,
)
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
    kondisi_bawaan = reset_kondisi_simpul()
    return {
        "scenario_id": skenario_bawaan,
        "custom_criteria": [],
        "next_custom_index": 8,
        "saved_columns": None,
        "custom_form_errors": [],
        "base_pairwise": None,
        "node_conditions": salin_kondisi_simpul(kondisi_bawaan),
        "node_conditions_base": salin_kondisi_simpul(kondisi_bawaan),
        "node_editor_open": False,
        "profile_name": "",
        "profile_feedback": None,
        "map_view_mode": "Koridor",
        "map_preview_mode": "AUTO",
        "map_mode_filter": "ALL",
        "selected_map_node": None,
        "last_pydeck_node": None,
    }


def _siapkan_sesi(skenario_bawaan: str) -> None:
    st.session_state.setdefault("editor_version", 0)
    st.session_state.setdefault("node_editor_version", 0)
    st.session_state.setdefault("pairwise_editor_version", 0)
    st.session_state.setdefault("profile_upload_version", 0)
    for kunci, nilai in _nilai_awal_sesi(skenario_bawaan).items():
        st.session_state.setdefault(kunci, nilai)


def _ganti_versi_editor() -> None:
    versi_editor = int(st.session_state.get("editor_version", 0))
    st.session_state.pop(f"performance_editor_{versi_editor}", None)
    st.session_state["editor_version"] = versi_editor + 1


def _ganti_versi_editor_simpul() -> None:
    versi_simpul = int(st.session_state.get("node_editor_version", 0))
    st.session_state.pop(f"node_conditions_editor_{versi_simpul}", None)
    st.session_state["node_editor_version"] = versi_simpul + 1


def _ganti_versi_pairwise() -> None:
    versi_pw = int(st.session_state.get("pairwise_editor_version", 0))
    st.session_state["pairwise_editor_version"] = versi_pw + 1


def _ganti_versi_unggah_profil() -> None:
    versi_unggah = int(st.session_state.get("profile_upload_version", 0))
    st.session_state.pop(f"profile_uploader_{versi_unggah}", None)
    st.session_state.pop(f"profile_name_input_{versi_unggah}", None)
    st.session_state["profile_upload_version"] = versi_unggah + 1


def _terapkan_keadaan_profil(keadaan: dict[str, Any], pesan_sukses: str) -> None:
    _ganti_versi_editor()
    _ganti_versi_editor_simpul()
    _ganti_versi_pairwise()
    _ganti_versi_unggah_profil()
    kondisi_muat = salin_kondisi_simpul(keadaan["node_conditions"])
    st.session_state["scenario_id"] = keadaan["scenario_id"]
    st.session_state["custom_criteria"] = list(keadaan["custom_criteria"])
    st.session_state["next_custom_index"] = int(keadaan["next_custom_index"])
    st.session_state["saved_columns"] = keadaan["saved_columns"]
    st.session_state["custom_form_errors"] = []
    st.session_state["base_pairwise"] = keadaan["base_pairwise"]
    st.session_state["node_conditions"] = salin_kondisi_simpul(kondisi_muat)
    st.session_state["node_conditions_base"] = salin_kondisi_simpul(kondisi_muat)
    st.session_state["profile_name"] = str(keadaan.get("profile_name", ""))
    st.session_state["profile_feedback"] = ("success", pesan_sukses)
    st.session_state.pop("base_pairwise_pair", None)
    st.rerun()


def _reset_dasbor() -> None:
    _ganti_versi_editor()
    _ganti_versi_editor_simpul()
    _ganti_versi_pairwise()
    _ganti_versi_unggah_profil()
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


def _buat_peta_pydeck_per_simpul(peta_titik: PetaPerSimpul) -> pdk.Deck:
    lapisan_simpul = pdk.Layer(
        "ScatterplotLayer",
        id="corridor_nodes",
        data=peta_titik.data_simpul,
        get_position="position",
        get_fill_color="color",
        get_line_color=[15, 23, 42, 225],
        get_radius="radius",
        stroked=True,
        line_width_min_pixels=2,
        radius_min_pixels=7,
        radius_max_pixels=18,
        pickable=True,
        auto_highlight=True,
    )
    lapisan_label = pdk.Layer(
        "TextLayer",
        id="corridor_labels",
        data=peta_titik.data_simpul,
        get_position="position",
        get_text="map_label",
        get_size=11,
        get_color=[15, 23, 42, 245],
        get_background_color=[255, 255, 255, 225],
        background=True,
        background_padding=[3, 2, 3, 2],
        get_pixel_offset=[0, -18],
        get_text_anchor="'middle'",
        get_alignment_baseline="'bottom'",
        pickable=False,
    )
    tampilan_awal = pdk.ViewState(
        latitude=peta_titik.lintang_pusat,
        longitude=peta_titik.bujur_pusat,
        zoom=peta_titik.perbesaran_awal,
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
            "maxWidth": "360px",
            "borderRadius": "8px",
            "padding": "10px",
        },
    }
    return pdk.Deck(
        layers=[lapisan_simpul, lapisan_label],
        initial_view_state=tampilan_awal,
        map_provider="carto",
        map_style=pdk.map_styles.ROAD,
        tooltip=keterangan,
    )


def _sinkronkan_klik_peta(peristiwa_peta: Any) -> None:
    simpul_diklik = _ambil_simpul_terpilih(peristiwa_peta)
    if simpul_diklik is not None and simpul_diklik != st.session_state.get("last_pydeck_node"):
        st.session_state["last_pydeck_node"] = simpul_diklik
        st.session_state["selected_map_node"] = simpul_diklik
        st.session_state["inspect_node_radio"] = simpul_diklik
    elif simpul_diklik is None:
        st.session_state["last_pydeck_node"] = None


def _tampilkan_inspeksi_simpul(
    *,
    peta: RekomendasiSpasial,
    rekomendasi_per_simpul: list[dict[str, Any]] | None,
    skor_topsis: np.ndarray,
    peringkat_topsis: np.ndarray,
    alternatif: list[dict[str, str]],
    simpul_koridor: list[dict[str, Any]],
    alur_koridor: list[dict[str, str]],
    simpul_bawaan_utama: str,
) -> None:
    label_simpul = {
        str(simpul["node_id"]): str(simpul["short_label"]) for simpul in simpul_koridor
    }
    id_simpul = list(label_simpul)
    if st.session_state.get("inspect_node_radio") not in id_simpul:
        simpul_bawaan = st.session_state.get("selected_map_node")
        if simpul_bawaan not in id_simpul:
            simpul_bawaan = simpul_bawaan_utama if simpul_bawaan_utama in id_simpul else id_simpul[0]
        st.session_state["inspect_node_radio"] = simpul_bawaan

    rekomendasi_per_id = {
        str(entri["node_id"]): entri for entri in (rekomendasi_per_simpul or ())
    }
    nama_per_paket = {paket["alternative"]: paket["name"] for paket in alternatif}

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
        entri_titik = rekomendasi_per_id.get(id_simpul_terpilih)
        if entri_titik is not None:
            kode_paket = str(entri_titik["kode_paket"])
            st.caption(
                f"Mode Per Titik — Prioritas #{int(entri_titik['peringkat_urgensi'])} "
                f"(urgensi {float(entri_titik['skor_urgensi']):.2f}/100) · "
                f"Paket rekomendasi: {kode_paket} ({nama_per_paket.get(kode_paket, kode_paket)}) · "
                f"Alasan: {entri_titik['alasan']}"
            )
        st.dataframe(
            detail["package_rows"],
            hide_index=True,
            width="stretch",
        )


def _tampilkan_peta(
    ringkasan: RingkasanDasbor,
    alternatif: list[dict[str, str]],
    simpul_koridor: list[dict[str, Any]],
    alur_koridor: list[dict[str, str]],
) -> None:
    peta = ringkasan.peta
    topsis = ringkasan.topsis
    if peta is None or topsis is None:
        return

    st.subheader("Peta Titik Rekomendasi Perpindahan — Koridor Jatinangor")
    st.caption(
        "Peta ini menampilkan 12 titik pemberhentian aktual Bus (Trans Metro Pasundan), "
        "Angkot, dan Shuttle Bus (Arnes, Lintas, Bhisa) di sepanjang jalan arteri "
        "koridor pendidikan tinggi Jatinangor (IPDN–IKOPIN–ITB–Griya–Jatos–Unpad–Gerlam Unpad). "
        "Koordinat titik mengacu lokasi pemberhentian aktual, sedangkan pemetaan paket "
        "intervensi (A1–A5), skor kondisi 12 titik, dan alur perpindahan merupakan ilustrasi "
        "konseptual sensitivitas model, bukan hasil survei lalu lintas lapangan."
    )

    nama_per_paket = {paket["alternative"]: paket["name"] for paket in alternatif}
    mode_peta = st.radio(
        "Mode peta",
        options=MODE_PETA,
        format_func=lambda mode: f"Mode {mode}",
        key="map_view_mode",
        horizontal=True,
        help=(
            "Mode Koridor menampilkan paket pemenang koridor beserta alur perpindahan. "
            "Mode Per Titik menampilkan prioritas urgensi #1–#12 dan rekomendasi paket tiap titik."
        ),
    )

    if mode_peta == "Koridor":
        pilihan_pratinjau = ("AUTO", *ID_ALTERNATIF)
        st.radio(
            "Tampilan paket pada peta",
            options=pilihan_pratinjau,
            format_func=lambda pilihan: (
                "Otomatis · Rekomendasi peringkat 1"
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
        _sinkronkan_klik_peta(peristiwa_peta)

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

        simpul_awal = peta.id_simpul_aktif[0] if peta.id_simpul_aktif else str(simpul_koridor[0]["node_id"])
        _tampilkan_inspeksi_simpul(
            peta=peta,
            rekomendasi_per_simpul=ringkasan.rekomendasi_per_simpul,
            skor_topsis=topsis.skor,
            peringkat_topsis=topsis.peringkat,
            alternatif=alternatif,
            simpul_koridor=simpul_koridor,
            alur_koridor=alur_koridor,
            simpul_bawaan_utama=simpul_awal,
        )
        return

    st.radio(
        "Filter moda transportasi",
        options=("ALL", *MODA_TRANSPORTASI),
        format_func=lambda moda: "Semua moda (Bus, Angkot, Shuttle Bus)" if moda == "ALL" else moda,
        horizontal=True,
        key="map_mode_filter",
    )

    if ringkasan.kesalahan_kondisi_simpul:
        daftar_kesalahan = "\n".join(
            f"- {pesan}" for pesan in ringkasan.kesalahan_kondisi_simpul
        )
        st.error(f"Input kondisi 12 titik tidak valid:\n{daftar_kesalahan}")
        st.info(
            "Peta Mode Per Titik dan tabel prioritas #1–#12 disembunyikan sampai seluruh "
            "skor kondisi titik N1–N12 valid (1–5)."
        )
        return

    peta_titik = ringkasan.peta_per_simpul
    if peta_titik is None:
        return

    if peta_titik.peringkat_pertama_seri:
        st.success(peta_titik.judul)
    else:
        st.info(peta_titik.judul)

    kolom_teratas, kolom_tinggi, kolom_tampil = st.columns(3)
    label_teratas = (
        f"{', '.join(peta_titik.id_simpul_teratas)} ({peta_titik.skor_teratas:.2f})"
        if peta_titik.id_simpul_teratas
        else "-"
    )
    kolom_teratas.metric("Prioritas tertinggi", label_teratas)
    kolom_tinggi.metric(
        "Titik urgensi tinggi (>= 75)",
        f"{peta_titik.jumlah_urgensi_tinggi} / {peta_titik.jumlah_simpul_tampil} simpul",
    )
    kolom_tampil.metric(
        "Titik ditampilkan",
        f"{peta_titik.jumlah_simpul_tampil} / {len(simpul_koridor)} simpul",
    )

    peta_pydeck_titik = _buat_peta_pydeck_per_simpul(peta_titik)
    peristiwa_peta = st.pydeck_chart(
        peta_pydeck_titik,
        key="node_priority_map",
        height=470,
        selection_mode="single-object",
        on_select="rerun",
    )
    _sinkronkan_klik_peta(peristiwa_peta)

    st.caption(
        "Legenda urgensi: merah = tinggi (>= 75), jingga = sedang (50–74.99), "
        "abu-abu = rendah (< 50). Arahkan kursor atau klik titik di peta untuk melihat "
        "paket rekomendasi dan alasannya."
    )

    st.markdown("**Tabel Prioritas Urgensi & Rekomendasi Paket Per Titik (#1–#12)**")
    st.dataframe(
        peta_titik.baris_prioritas,
        hide_index=True,
        width="stretch",
    )

    simpul_awal = (
        peta_titik.id_simpul_teratas[0]
        if peta_titik.id_simpul_teratas
        else str(simpul_koridor[0]["node_id"])
    )
    _tampilkan_inspeksi_simpul(
        peta=peta,
        rekomendasi_per_simpul=ringkasan.rekomendasi_per_simpul,
        skor_topsis=topsis.skor,
        peringkat_topsis=topsis.peringkat,
        alternatif=alternatif,
        simpul_koridor=simpul_koridor,
        alur_koridor=alur_koridor,
        simpul_bawaan_utama=simpul_awal,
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


def _tampilkan_panel_profil(
    *,
    id_skenario: str,
    matriks_tampil: np.ndarray,
    kriteria_tambahan: list[KriteriaTambahan],
    perbandingan_dasar: np.ndarray,
    kondisi_simpul: dict[str, dict[str, float]],
) -> None:
    umpan_balik = st.session_state.get("profile_feedback")
    with st.expander("Profil simulasi", expanded=umpan_balik is not None):
        st.caption(
            "Simpan, unduh, atau unggah profil simulasi (.json) berisi matriks kinerja, "
            "perbandingan AHP C1–C7, kriteria tambahan C8+, skenario aktif, dan kondisi 12 titik. "
            "Berkas acuan data/*.csv Paper UTS tidak pernah ditimpa."
        )
        if umpan_balik is not None:
            jenis_pesan, isi_pesan = umpan_balik
            if jenis_pesan == "success":
                st.success(isi_pesan)
            else:
                st.error(isi_pesan)
            st.session_state["profile_feedback"] = None

        nama_profil = st.text_input(
            "Nama profil (opsional)",
            value=str(st.session_state.get("profile_name", "")),
            placeholder="Contoh: Simulasi S1 koridor Jatinangor",
            key=f"profile_name_input_{st.session_state['profile_upload_version']}",
        )
        st.session_state["profile_name"] = nama_profil

        data_profil, teks_json, kesalahan_ekspor = siapkan_ekspor_profil(
            id_skenario=id_skenario,
            matriks=matriks_tampil,
            kriteria_tambahan=kriteria_tambahan,
            perbandingan_dasar=perbandingan_dasar,
            kondisi_simpul=kondisi_simpul,
            nama=nama_profil,
        )
        ekspor_siap = data_profil is not None and teks_json is not None
        if kesalahan_ekspor:
            st.warning(
                "Simpan dan unduh profil dinonaktifkan sementara sampai seluruh input valid."
            )

        profil_lokal_ada = profil_lokal_tersedia()
        kolom_simpan, kolom_muat, kolom_unduh = st.columns(3)
        if kolom_simpan.button(
            "Simpan Profil Lokal",
            key="save_local_profile_button",
            width="stretch",
            disabled=not ekspor_siap,
        ):
            assert data_profil is not None
            try:
                jalur_simpan = simpan_profil_dasbor_lokal(data_profil)
            except (OSError, ValueError) as kesalahan:
                st.session_state["profile_feedback"] = (
                    "error",
                    f"Gagal menyimpan profil lokal: {kesalahan}",
                )
            else:
                tampilan_jalur = (
                    jalur_simpan.relative_to(AKAR_REPO).as_posix()
                    if jalur_simpan.is_relative_to(AKAR_REPO)
                    else str(jalur_simpan)
                )
                st.session_state["profile_feedback"] = (
                    "success",
                    f"Profil lokal tersimpan di {tampilan_jalur}.",
                )
            st.rerun()

        if kolom_muat.button(
            "Muat Profil Lokal",
            key="load_local_profile_button",
            width="stretch",
            disabled=not profil_lokal_ada,
        ):
            keadaan, kesalahan_muat = muat_profil_dasbor_lokal()
            if kesalahan_muat or keadaan is None:
                st.session_state["profile_feedback"] = (
                    "error",
                    "Gagal memuat profil lokal: " + " ".join(kesalahan_muat),
                )
                st.rerun()
            else:
                _terapkan_keadaan_profil(
                    keadaan,
                    "Profil lokal berhasil dimuat ke dashboard.",
                )

        kolom_unduh.download_button(
            "Unduh .json",
            data=(teks_json or "").encode("utf-8"),
            file_name="profil-dss-jatinangor.json",
            mime="application/json",
            key="download_profile_button",
            width="stretch",
            disabled=not ekspor_siap,
        )

        berkas_unggah = st.file_uploader(
            "Unggah .json",
            type="json",
            key=f"profile_uploader_{st.session_state['profile_upload_version']}",
        )
        if berkas_unggah is not None:
            keadaan, kesalahan_impor = impor_profil_json(berkas_unggah.getvalue())
            if kesalahan_impor or keadaan is None:
                _ganti_versi_unggah_profil()
                st.session_state["profile_feedback"] = (
                    "error",
                    "Profil .json tidak valid: " + " ".join(kesalahan_impor),
                )
                st.rerun()
            else:
                _terapkan_keadaan_profil(
                    keadaan,
                    f"Profil '{berkas_unggah.name}' berhasil diimpor.",
                )


def _tampilkan_editor_kondisi_simpul(
    simpul_koridor: list[dict[str, Any]],
) -> dict[str, dict[str, float]]:
    kondisi_sekarang = st.session_state["node_conditions"]
    ada_kesalahan_awal = bool(validasi_kondisi_simpul(kondisi_sekarang))
    with st.expander(
        "Kondisi 12 Titik (N1–N12)",
        expanded=ada_kesalahan_awal,
        on_change="rerun",
    ) as panel:
        if not panel.open:
            if st.session_state.get("node_editor_open"):
                st.session_state["node_conditions_base"] = salin_kondisi_simpul(kondisi_sekarang)
                _ganti_versi_editor_simpul()
                st.session_state["node_editor_open"] = False
            return kondisi_sekarang

        st.session_state["node_editor_open"] = True
        st.caption(
            "Ubah skor masalah 1–5 (boleh pecahan) untuk setiap titik N1–N12. "
            "Perubahan otomatis memperbarui prioritas #1–#12 dan rekomendasi paket pada Mode Per Titik."
        )
        baris_awal = susun_baris_editor_kondisi_simpul(
            simpul_koridor,
            st.session_state["node_conditions_base"],
        )
        konfigurasi: dict[str, object] = {
            "node_id": st.column_config.TextColumn("ID titik", disabled=True, width="small"),
            "name": st.column_config.TextColumn("Nama titik", disabled=True, width="medium"),
        }
        for kolom, label in LABEL_SKOR_KONDISI_SIMPUL:
            konfigurasi[kolom] = st.column_config.NumberColumn(
                label,
                step=0.1,
                help="Skor 1–5 (boleh pecahan).",
            )
        kunci_editor = f"node_conditions_editor_{st.session_state['node_editor_version']}"
        baris_editor = st.data_editor(
            baris_awal,
            key=kunci_editor,
            column_config=konfigurasi,
            hide_index=True,
            num_rows="fixed",
            disabled=["node_id", "name"],
            width="stretch",
        )
        kondisi_terkini = ambil_kondisi_simpul_dari_baris(baris_editor)
        st.session_state["node_conditions"] = kondisi_terkini
        kesalahan_kondisi = validasi_kondisi_simpul(kondisi_terkini)
        if kesalahan_kondisi:
            daftar_kesalahan = "\n".join(f"- {pesan}" for pesan in kesalahan_kondisi)
            st.error(f"Input kondisi 12 titik tidak valid:\n{daftar_kesalahan}")
        return kondisi_terkini


def _tampilkan_editor_pairwise(
    matriks_perbandingan: np.ndarray,
    kriteria_dasar: list[dict[str, str]],
) -> None:
    jumlah_kriteria = len(ID_KRITERIA)
    perbandingan_dasar = matriks_perbandingan[:jumlah_kriteria, :jumlah_kriteria]
    nama_per_id = {entri["criterion"]: entri["name"] for entri in kriteria_dasar}
    with st.expander("Edit Pairwise AHP C1–C7"):
        st.caption(
            "Ubah rasio perbandingan berpasangan antar kriteria C1–C7. "
            "Sel kebalikan (1/nilai), bobot semua kriteria, CR aproksimasi, peringkat, dan peta "
            "dihitung ulang otomatis tanpa mengubah berkas ahp_pairwise.csv."
        )
        kolom_pasangan, kolom_rasio, kolom_pulihkan = st.columns([2, 1, 1])
        baris, kolom = kolom_pasangan.selectbox(
            "Pasangan kriteria",
            options=tuple(combinations(range(jumlah_kriteria), 2)),
            format_func=lambda pasangan: f"{ID_KRITERIA[pasangan[0]]} terhadap {ID_KRITERIA[pasangan[1]]}",
            key="base_pairwise_pair",
        )
        id_baris = ID_KRITERIA[baris]
        id_kolom = ID_KRITERIA[kolom]
        nilai_awal = float(perbandingan_dasar[baris, kolom])
        nilai = kolom_rasio.number_input(
            "Rasio kepentingan",
            min_value=0.0,
            value=nilai_awal,
            step=0.001,
            format="%.6f",
            help="Rasio positif. Mengubah nilai juga memperbarui sel kebalikannya.",
            key=f"base_pairwise_value_{st.session_state['pairwise_editor_version']}_{baris}_{kolom}",
        )
        if kolom_pulihkan.button(
            "Pulihkan pairwise",
            key="reset_pairwise_button",
            width="stretch",
            disabled=not perbandingan_berubah(perbandingan_dasar),
        ):
            st.session_state["base_pairwise"] = None
            _ganti_versi_pairwise()
            st.rerun()

        st.caption(
            f"{id_baris} ({nama_per_id.get(id_baris, id_baris)}) vs "
            f"{id_kolom} ({nama_per_id.get(id_kolom, id_kolom)}) · "
            f"Resiprokal otomatis ({id_kolom} terhadap {id_baris}): "
            f"{float(perbandingan_dasar[kolom, baris]):.6f}"
        )
        if nilai == nilai_awal:
            return
        if nilai is None:
            st.error("Isi rasio kepentingan untuk pasangan ini.")
            return
        try:
            perbandingan_baru = perbarui_sel_perbandingan(perbandingan_dasar, baris, kolom, nilai)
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
            ringkasan,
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
    slot_status = st.empty()

    _tampilkan_panel_kriteria_tambahan(
        konteks_kriteria.kriteria,
        konteks_kriteria.id_kriteria,
        matriks_tampil,
        alternatif,
    )
    kondisi_simpul_tampil = _tampilkan_editor_kondisi_simpul(simpul_koridor)
    _tampilkan_panel_profil(
        id_skenario=st.session_state["scenario_id"],
        matriks_tampil=matriks_tampil,
        kriteria_tambahan=kriteria_tambahan,
        perbandingan_dasar=konteks_kriteria.matriks_perbandingan[: len(ID_KRITERIA), : len(ID_KRITERIA)],
        kondisi_simpul=kondisi_simpul_tampil,
    )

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
        kondisi_simpul=kondisi_simpul_tampil,
        id_pratinjau_alternatif=paket_pratinjau,
        filter_moda=filter_moda,
    )

    with slot_status.container():
        if konteks_kriteria.jumlah_tambahan > 0:
            st.warning(
                f"Status data: Simulasi kriteria kustom (7 kriteria paper + "
                f"{konteks_kriteria.jumlah_tambahan} kriteria tambahan)."
            )
        elif (
            ringkasan.matriks_diubah
            or ringkasan.perbandingan_diubah
            or ringkasan.kondisi_simpul_diubah
        ):
            st.warning(
                "Status data: Simulasi hasil edit (berbeda dari data asli paper Tabel IV / acuan awal)."
            )
        else:
            st.success("Status data: Data asli paper (Tabel IV).")

    _tampilkan_acuan(konteks_kriteria, alternatif)
    _tampilkan_skenario(ringkasan, konteks_kriteria.kriteria)
    _tampilkan_editor_pairwise(konteks_kriteria.matriks_perbandingan, kriteria_dasar)
    _tampilkan_hasil(ringkasan, alternatif, simpul_koridor, alur_koridor)


if __name__ == "__main__":
    tampilkan_dasbor()
