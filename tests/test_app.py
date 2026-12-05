
from collections.abc import Callable
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
import pytest

from prototype.data import ID_KRITERIA, muat_kinerja

AKAR_REPO = Path(__file__).resolve().parents[1]


def _buka_dasbor():
    from streamlit.testing.v1 import AppTest

    jalur_aplikasi = AKAR_REPO / "prototype" / "app.py"
    return AppTest.from_file(str(jalur_aplikasi), default_timeout=15).run()



def _ubah_sel(dasbor, perubahan: dict[int, dict[str, float | None]]) -> None:
    versi = dasbor.session_state["editor_version"]
    dasbor.session_state[f"performance_editor_{versi}"] = {
        "edited_rows": perubahan,
        "added_rows": [],
        "deleted_rows": [],
    }
    dasbor.run()


def _jalankan_terisolasi(alur: Callable[[], None]) -> None:
    hasil = subprocess.run(
        [
            sys.executable,
            "-c",
            "from runpy import run_path\nfrom sys import argv\nrun_path(argv[1])[argv[2]]()",
            __file__,
            alur.__name__,
        ],
        cwd=AKAR_REPO,
        capture_output=True,
        text=True,
    )
    assert hasil.returncode == 0, (
        f"Subproses AppTest gagal (kode {hasil.returncode}).\n"
        f"STDOUT:\n{hasil.stdout}\nSTDERR:\n{hasil.stderr}"
    )


def alur_cadangan_validasi_dan_reset() -> None:
    import prototype.dashboard as modul_dasbor

    modul_dasbor._coba_impor = lambda _nama_modul: None

    dasbor = _buka_dasbor()
    assert not dasbor.exception, f"Exception awal: {dasbor.exception}"
    assert [judul.value for judul in dasbor.title] == ["DSS Mobilitas Jatinangor"]
    assert len(dasbor.data_editor) == 1
    assert dasbor.data_editor[0].editing_mode == "fixed"
    assert dasbor.data_editor[0].value.shape == (5, 9)
    assert dasbor.selectbox[0].value == "S0"
    assert dasbor.selectbox[0].options == [
        "S0 · Dasar",
        "S1 · Biaya",
        "S2 · Kelancaran arus",
        "S3 · Pejalan kaki",
    ]
    assert ("CR dasar AHP", "0.0059 (aproksimasi)") in [(metrik.label, metrik.value) for metrik in dasbor.metric]
    assert any("Data asli paper" in pesan.value for pesan in dasbor.success)
    assert any("0.8665" in pesan.value for pesan in dasbor.info)
    assert any("0.9639" in pesan.value for pesan in dasbor.info)
    assert len(dasbor.get("vega_lite_chart")) == 1
    assert len(dasbor.get("deck_gl_json_chart")) == 1
    assert len(dasbor.dataframe) == 9

    dasbor.selectbox[0].set_value("S1").run()
    assert not dasbor.exception
    assert dasbor.selectbox[0].value == "S1"
    assert any("0.6138" in pesan.value for pesan in dasbor.info)
    assert len(dasbor.get("vega_lite_chart")) == 1
    assert len(dasbor.get("deck_gl_json_chart")) == 1

    _ubah_sel(dasbor, {1: {"C4": 7.0}})
    assert not dasbor.exception
    assert len(dasbor.error) == 1
    assert "A2, C4" in dasbor.error[0].value
    assert any("Simulasi hasil edit" in pesan.value for pesan in dasbor.warning)
    assert len(dasbor.get("vega_lite_chart")) == 0
    assert len(dasbor.get("deck_gl_json_chart")) == 0
    assert len(dasbor.dataframe) == 5

    _ubah_sel(dasbor, {0: {"C1": None}})
    assert not dasbor.exception
    assert len(dasbor.error) == 1
    assert "A1, C1" in dasbor.error[0].value
    assert len(dasbor.get("vega_lite_chart")) == 0
    assert len(dasbor.get("deck_gl_json_chart")) == 0
    assert len(dasbor.dataframe) == 5

    _ubah_sel(dasbor, {4: {"C6": 1.0}})
    assert not dasbor.exception
    assert len(dasbor.error) == 0
    assert any("Simulasi hasil edit" in pesan.value for pesan in dasbor.warning)
    assert len(dasbor.get("vega_lite_chart")) == 1
    assert len(dasbor.get("deck_gl_json_chart")) == 1
    assert len(dasbor.dataframe) == 8

    dasbor.button(key="reset_button").click().run()
    assert not dasbor.exception
    assert dasbor.selectbox[0].value == "S0"
    assert any("Data asli paper" in pesan.value for pesan in dasbor.success)
    assert len(dasbor.error) == 0
    assert len(dasbor.get("vega_lite_chart")) == 1
    assert len(dasbor.get("deck_gl_json_chart")) == 1
    assert len(dasbor.dataframe) == 9
    tabel_editor = dasbor.data_editor[0].value
    matriks_paper = muat_kinerja()
    matriks_uji = tabel_editor[list(ID_KRITERIA)].to_numpy(dtype=float)
    assert np.array_equal(matriks_uji, matriks_paper)


def alur_integrasi_dengan_peringkat_seri() -> None:
    from types import ModuleType

    modul_skenario = ModuleType("prototype.scenarios")
    modul_skenario.ID_SKENARIO = ("S0", "S1", "S2", "S3")
    modul_skenario.LABEL_SKENARIO = {
        "S0": "S0 · Dasar",
        "S1": "S1 · Biaya",
        "S2": "S2 · Kelancaran arus",
        "S3": "S3 · Pejalan kaki",
    }

    def bobot_aktif(id_skenario, bobot_dasar):
        if id_skenario == "S0":
            return bobot_dasar
        return np.array([0.1, 0.1, 0.1, 0.1, 0.1, 0.45, 0.05], dtype=float)

    modul_skenario.bobot_aktif = bobot_aktif

    modul_peringkat = ModuleType("prototype.ranking")

    def evaluasi_peringkat(matriks, bobot, _penanda_manfaat):
        if float(matriks[4, 5]) == 1.0 and float(bobot[5]) > 0.2:
            return {
                "TOPSIS": {
                    "scores": np.array([0.95, 0.60, 0.40, 0.30, 0.95]),
                    "ranks": np.array([1, 3, 4, 5, 1]),
                },
                "SAW": {
                    "scores": np.array([0.80, 0.70, 0.60, 0.50, 0.99]),
                    "ranks": np.array([2, 3, 4, 5, 1]),
                },
            }
        return {
            "TOPSIS": {
                "scores": np.array([0.2314, 0.5911, 0.2532, 0.4585, 0.8665]),
                "ranks": np.array([5, 2, 4, 3, 1]),
            },
            "SAW": {
                "scores": np.array([0.5752, 0.6712, 0.5739, 0.6191, 0.9639]),
                "ranks": np.array([4, 2, 5, 3, 1]),
            },
        }

    modul_peringkat.evaluate = evaluasi_peringkat

    sys.modules["prototype.scenarios"] = modul_skenario
    sys.modules["prototype.ranking"] = modul_peringkat

    dasbor = _buka_dasbor()
    assert not dasbor.exception
    assert not any("Stub" in pesan.value for pesan in dasbor.warning)
    assert not any("belum tersedia" in pesan.value for pesan in dasbor.info)
    assert len(dasbor.get("vega_lite_chart")) == 1
    assert len(dasbor.get("deck_gl_json_chart")) == 1
    assert len(dasbor.dataframe) == 9

    dasbor.selectbox[0].set_value("S1").run()
    _ubah_sel(dasbor, {4: {"C6": 1.0}})
    assert not dasbor.exception
    assert any("Peringkat 1 bersama (seri)" in pesan.value for pesan in dasbor.success)
    assert any("A1" in pesan.value and "A5" in pesan.value for pesan in dasbor.success)
    assert any("peringkat 1 seri" in pesan.value.lower() for pesan in dasbor.success)
    assert len(dasbor.get("vega_lite_chart")) == 1
    assert len(dasbor.get("deck_gl_json_chart")) == 1
    assert len(dasbor.dataframe) == 9


def alur_integrasi_lengkap() -> None:
    dasbor = _buka_dasbor()
    assert not dasbor.exception, f"Exception awal: {dasbor.exception}"
    assert not any("Stub" in pesan.value for pesan in dasbor.warning)
    assert not any("belum tersedia" in pesan.value for pesan in dasbor.info)
    assert dasbor.selectbox[0].value == "S0"
    assert ("CR dasar AHP", "0.0059 (aproksimasi)") in [(metrik.label, metrik.value) for metrik in dasbor.metric]
    assert ("Total bobot aktif", "1.0000") in [(metrik.label, metrik.value) for metrik in dasbor.metric]
    assert ("Titik rekomendasi aktif", "12 / 12 simpul") in [(metrik.label, metrik.value) for metrik in dasbor.metric]
    assert any("Data asli paper" in pesan.value for pesan in dasbor.success)
    label_a5 = "Gabungan empat paket (A1–A4)"
    tabel_editor = dasbor.data_editor[0].value.set_index("Alternatif")
    assert tabel_editor.loc["A5", "Paket"] == label_a5
    assert any(label_a5 in pesan.value and "0.8665" in pesan.value for pesan in dasbor.info)
    assert any(label_a5 in pesan.value and "0.9639" in pesan.value for pesan in dasbor.info)
    assert len(dasbor.get("vega_lite_chart")) == 1
    assert len(dasbor.get("deck_gl_json_chart")) == 1
    spesifikasi_peta = json.loads(dasbor.get("deck_gl_json_chart")[0].proto.json)
    jenis_lapisan_peta = [lapisan["@@type"] for lapisan in spesifikasi_peta["layers"]]
    assert jenis_lapisan_peta == ["ScatterplotLayer", "TextLayer"]
    assert all(metrik.label != "Alur perpindahan aktif" for metrik in dasbor.metric)
    assert len(dasbor.dataframe) == 9

    opsi_peta_awal = dasbor.radio(key="map_preview_mode").options
    dasbor.selectbox[0].set_value("S1").run()
    assert not dasbor.exception
    assert dasbor.radio(key="map_preview_mode").options == opsi_peta_awal
    assert any(
        "Trotoar dan tempat menyeberang" in pesan.value and "0.6138" in pesan.value
        for pesan in dasbor.info
    )
    assert ("Titik rekomendasi aktif", "8 / 12 simpul") in [(metrik.label, metrik.value) for metrik in dasbor.metric]
    assert ("Paket ditampilkan", "A2") in [(metrik.label, metrik.value) for metrik in dasbor.metric]
    assert len(dasbor.dataframe) == 9

    dasbor.selectbox[0].set_value("S2").run()
    assert not dasbor.exception
    assert any("A5" in pesan.value and "0.8939" in pesan.value for pesan in dasbor.info)

    dasbor.selectbox[0].set_value("S3").run()
    assert not dasbor.exception
    assert any("A5" in pesan.value and "0.8976" in pesan.value for pesan in dasbor.info)

    dasbor.selectbox[0].set_value("S0").run()
    assert not dasbor.exception
    assert any("A5" in pesan.value and "0.8665" in pesan.value for pesan in dasbor.info)

    dasbor.selectbox[0].set_value("S1").run()
    _ubah_sel(dasbor, {1: {"C4": 7.0}})
    assert not dasbor.exception
    assert len(dasbor.error) == 1
    assert "A2, C4" in dasbor.error[0].value
    assert len(dasbor.get("vega_lite_chart")) == 0
    assert len(dasbor.get("deck_gl_json_chart")) == 0
    assert len(dasbor.dataframe) == 5

    _ubah_sel(dasbor, {0: {"C1": None}})
    assert not dasbor.exception
    assert len(dasbor.error) == 1
    assert "A1, C1" in dasbor.error[0].value
    assert len(dasbor.get("vega_lite_chart")) == 0
    assert len(dasbor.get("deck_gl_json_chart")) == 0
    assert len(dasbor.dataframe) == 5

    _ubah_sel(dasbor, {indeks_baris: {"C3": 0.0} for indeks_baris in range(5)})
    assert not dasbor.exception
    assert len(dasbor.error) == 1
    assert "C3" in dasbor.error[0].value
    assert len(dasbor.get("vega_lite_chart")) == 0
    assert len(dasbor.get("deck_gl_json_chart")) == 0
    assert len(dasbor.dataframe) == 5

    _ubah_sel(dasbor, {4: {"C6": 1.0}})
    assert not dasbor.exception
    assert len(dasbor.error) == 0
    assert any("Simulasi hasil edit" in pesan.value for pesan in dasbor.warning)
    assert any("A5" in pesan.value and "1.0000" in pesan.value for pesan in dasbor.info)
    assert ("Titik rekomendasi aktif", "12 / 12 simpul") in [(metrik.label, metrik.value) for metrik in dasbor.metric]
    assert len(dasbor.get("vega_lite_chart")) == 1
    assert len(dasbor.get("deck_gl_json_chart")) == 1
    assert len(dasbor.dataframe) == 9

    matriks_paper = muat_kinerja()
    baris_a1 = {f"C{indeks_kolom + 1}": float(matriks_paper[0, indeks_kolom]) for indeks_kolom in range(7)}
    _ubah_sel(dasbor, {indeks_baris: dict(baris_a1) for indeks_baris in range(1, 5)})
    assert not dasbor.exception
    assert len(dasbor.error) == 0
    assert any("Peringkat 1 bersama (seri)" in pesan.value and "0.5000" in pesan.value for pesan in dasbor.success)
    assert any("Peringkat 1 bersama (seri)" in pesan.value and "1.0000" in pesan.value for pesan in dasbor.success)

    dasbor.button(key="reset_button").click().run()
    assert not dasbor.exception
    assert dasbor.selectbox[0].value == "S0"
    assert any("Data asli paper" in pesan.value for pesan in dasbor.success)
    assert len(dasbor.error) == 0
    assert any("A5" in pesan.value and "0.8665" in pesan.value for pesan in dasbor.info)
    assert any("A5" in pesan.value and "0.9639" in pesan.value for pesan in dasbor.info)
    assert len(dasbor.get("vega_lite_chart")) == 1
    assert len(dasbor.get("deck_gl_json_chart")) == 1
    assert len(dasbor.dataframe) == 9
    tabel_editor = dasbor.data_editor[0].value
    matriks_uji = tabel_editor[list(ID_KRITERIA)].to_numpy(dtype=float)
    assert np.array_equal(matriks_uji, matriks_paper)


def alur_kriteria_tambahan_dan_peta() -> None:
    dasbor = _buka_dasbor()
    assert not dasbor.exception
    assert dasbor.data_editor[0].value.shape == (5, 9)

    dasbor.text_input(key="new_criterion_name").set_value("Emisi relatif")
    dasbor.text_input(key="new_criterion_unit").set_value("indeks 0–100")
    dasbor.radio(key="new_criterion_direction").set_value("cost")
    dasbor.radio(key="new_criterion_rule_kind").set_value("range_0_100")
    dasbor.button[1].click().run()
    assert not dasbor.exception
    assert any("cost" in kesalahan.value.lower() and "0–100" in kesalahan.value for kesalahan in dasbor.error)
    assert dasbor.data_editor[0].value.shape == (5, 9)

    dasbor.text_input(key="new_criterion_name").set_value("Kapasitas parkir komunal")
    dasbor.text_input(key="new_criterion_unit").set_value("skor 1–5")
    dasbor.radio(key="new_criterion_direction").set_value("benefit")
    dasbor.radio(key="new_criterion_rule_kind").set_value("range_1_5")
    daftar_nilai = [1.0, 1.0, 1.0, 5.0, 1.0]
    for indeks, nilai in enumerate(daftar_nilai):
        dasbor.number_input(key=f"new_criterion_val_C8_{indeks}").set_value(nilai)
    for kode in ID_KRITERIA:
        dasbor.select_slider(key=f"new_criterion_pair_C8_{kode}").set_value("9 · Mutlak lebih penting")
    dasbor.button[1].click().run()
    assert not dasbor.exception, f"Exception setelah tambah C8: {dasbor.exception}"
    assert len(dasbor.error) == 0
    assert dasbor.data_editor[0].value.shape == (5, 10)
    assert "C8" in list(dasbor.data_editor[0].value.columns)
    assert any(metrik.label == "CR AHP (8 kriteria)" for metrik in dasbor.metric)
    assert ("Total bobot aktif", "1.0000") in [(metrik.label, metrik.value) for metrik in dasbor.metric]
    assert ("Paket ditampilkan", "A4") in [(metrik.label, metrik.value) for metrik in dasbor.metric]
    assert ("Titik rekomendasi aktif", "9 / 12 simpul") in [(metrik.label, metrik.value) for metrik in dasbor.metric]
    assert len(dasbor.get("deck_gl_json_chart")) == 1

    dasbor.radio(key="map_mode_filter").set_value("Shuttle Bus").run()
    assert not dasbor.exception
    assert ("Titik rekomendasi aktif", "3 / 3 simpul") in [(metrik.label, metrik.value) for metrik in dasbor.metric]

    _ubah_sel(dasbor, {1: {"C8": 7.0}})
    assert not dasbor.exception
    assert any("A2, C8" in kesalahan.value for kesalahan in dasbor.error)
    assert len(dasbor.get("vega_lite_chart")) == 0
    assert len(dasbor.get("deck_gl_json_chart")) == 0

    dasbor.button(key="reset_button").click().run()
    assert not dasbor.exception
    assert dasbor.data_editor[0].value.shape == (5, 9)
    assert "C8" not in list(dasbor.data_editor[0].value.columns)
    assert ("CR dasar AHP", "0.0059 (aproksimasi)") in [(metrik.label, metrik.value) for metrik in dasbor.metric]
    assert ("Paket ditampilkan", "A5") in [(metrik.label, metrik.value) for metrik in dasbor.metric]
    assert ("Titik rekomendasi aktif", "12 / 12 simpul") in [(metrik.label, metrik.value) for metrik in dasbor.metric]
    matriks_paper = muat_kinerja()
    matriks_uji = dasbor.data_editor[0].value[list(ID_KRITERIA)].to_numpy(dtype=float)
    assert np.array_equal(matriks_uji, matriks_paper)


def _arahkan_profil_lokal_ke(folder: Path) -> Path:
    import prototype.dashboard as modul_dasbor

    jalur_profil = folder / "profil_uji.json"
    modul_dasbor.JALUR_PROFIL_LOKAL_BAWAAN = jalur_profil
    return jalur_profil


def _sidik_csv_data() -> dict[str, str]:
    import hashlib

    sidik = {}
    for berkas in sorted((AKAR_REPO / "data").glob("*.csv")):
        sidik[berkas.name] = hashlib.sha256(berkas.read_bytes()).hexdigest()
    return sidik


def _daftar_metrik(dasbor) -> list[tuple[str, str]]:
    return [(metrik.label, metrik.value) for metrik in dasbor.metric]


def _nilai_metrik(dasbor, label: str) -> str:
    for label_metrik, nilai in _daftar_metrik(dasbor):
        if label_metrik == label:
            return nilai
    raise AssertionError(f"Metrik '{label}' tidak ditemukan: {_daftar_metrik(dasbor)}")


def _ubah_pairwise(dasbor, baris: int, kolom: int, nilai: float) -> None:
    dasbor.selectbox(key="base_pairwise_pair").set_value((baris, kolom)).run()
    versi = dasbor.session_state["pairwise_editor_version"]
    dasbor.number_input(key=f"base_pairwise_value_{versi}_{baris}_{kolom}").set_value(nilai).run()


def _tambah_kriteria_c8(dasbor) -> None:
    dasbor.text_input(key="new_criterion_name").set_value("Kapasitas parkir komunal")
    dasbor.text_input(key="new_criterion_unit").set_value("skor 1–5")
    dasbor.radio(key="new_criterion_direction").set_value("benefit")
    dasbor.radio(key="new_criterion_rule_kind").set_value("range_1_5")
    daftar_nilai = [1.0, 1.0, 1.0, 5.0, 1.0]
    for indeks, nilai in enumerate(daftar_nilai):
        dasbor.number_input(key=f"new_criterion_val_C8_{indeks}").set_value(nilai)
    for kode in ID_KRITERIA:
        dasbor.select_slider(key=f"new_criterion_pair_C8_{kode}").set_value("9 · Mutlak lebih penting")
    dasbor.button[1].click().run()


def _ubah_kondisi_simpul(dasbor, kode_simpul: str, nilai_baru: float) -> None:
    from copy import deepcopy

    kondisi = deepcopy(dict(dasbor.session_state["node_conditions"]))
    for kolom in kondisi[kode_simpul]:
        kondisi[kode_simpul][kolom] = nilai_baru
    dasbor.session_state["node_conditions"] = kondisi
    dasbor.run()


def _tabel_prioritas_titik(dasbor):
    for tabel in dasbor.dataframe:
        if "Skor Urgensi" in tabel.value.columns:
            return tabel.value.reset_index(drop=True)
    raise AssertionError("Tabel prioritas per titik tidak tampil.")


def _baris_titik(tabel, kode_simpul: str) -> dict[str, str]:
    baris = tabel[tabel["Titik"] == kode_simpul]
    assert len(baris) == 1
    return baris.iloc[0].to_dict()


def _nomor_prioritas(teks_prioritas: str) -> int:
    return int(str(teks_prioritas).lstrip("#"))


def _unggah_profil(dasbor, nama_berkas: str, isi: bytes) -> None:
    dasbor.get("file_uploader")[0].upload(nama_berkas, isi, "application/json").run()


def _pastikan_kondisi_paper(dasbor) -> None:
    from prototype.data import reset_kondisi_simpul

    assert not dasbor.exception
    assert dasbor.session_state["scenario_id"] == "S0"
    assert dasbor.session_state["base_pairwise"] is None
    assert dasbor.data_editor[0].value.shape == (5, 9)
    assert "C8" not in list(dasbor.data_editor[0].value.columns)
    assert _nilai_metrik(dasbor, "CR dasar AHP") == "0.0059 (aproksimasi)"
    assert any("A5" in pesan.value and "0.8665" in pesan.value for pesan in dasbor.info)
    assert dict(dasbor.session_state["node_conditions"]) == reset_kondisi_simpul()
    matriks_uji = dasbor.data_editor[0].value[list(ID_KRITERIA)].to_numpy(dtype=float)
    assert np.array_equal(matriks_uji, muat_kinerja())


def alur_ekstensi_lengkap() -> None:
    from tempfile import TemporaryDirectory

    from prototype import ahp
    from prototype.profiles import validasi_data_profil

    sidik_awal = _sidik_csv_data()
    with TemporaryDirectory() as folder_sementara:
        jalur_profil = _arahkan_profil_lokal_ke(Path(folder_sementara))
        dasbor = _buka_dasbor()
        _pastikan_kondisi_paper(dasbor)

        _ubah_pairwise(dasbor, 0, 3, 0.0)
        assert not dasbor.exception
        assert any("positif" in kesalahan.value for kesalahan in dasbor.error)
        assert dasbor.session_state["base_pairwise"] is None

        _ubah_pairwise(dasbor, 0, 3, 2.0)
        assert not dasbor.exception
        perbandingan = dasbor.session_state["base_pairwise"]
        assert perbandingan[0, 3] == 2.0
        assert perbandingan[3, 0] == 0.5
        hasil_ahp = ahp.hitung_ahp(perbandingan)
        assert _nilai_metrik(dasbor, "CR dasar AHP") == f"{hasil_ahp.cr:.4f} (aproksimasi)"
        assert _nilai_metrik(dasbor, "CR dasar AHP") != "0.0059 (aproksimasi)"
        assert _nilai_metrik(dasbor, "Total bobot aktif") == "1.0000"

        _tambah_kriteria_c8(dasbor)
        assert not dasbor.exception
        assert len(dasbor.error) == 0
        assert dasbor.data_editor[0].value.shape == (5, 10)
        assert dasbor.session_state["base_pairwise"][0, 3] == 2.0
        assert any(metrik.label == "CR AHP (8 kriteria)" for metrik in dasbor.metric)

        dasbor.selectbox(key="scenario_id").set_value("S1").run()
        assert not dasbor.exception
        assert _nilai_metrik(dasbor, "Skenario aktif") == "S1 · Biaya"
        assert _nilai_metrik(dasbor, "Total bobot aktif") == "1.0000"

        dasbor.radio(key="map_view_mode").set_value("Per Titik").run()
        assert not dasbor.exception
        tabel_awal = _tabel_prioritas_titik(dasbor)
        assert sorted(tabel_awal["Titik"]) == sorted(f"N{nomor}" for nomor in range(1, 13))
        n5_awal = _baris_titik(tabel_awal, "N5")

        _ubah_kondisi_simpul(dasbor, "N5", 1.0)
        assert not dasbor.exception
        assert len(dasbor.error) == 0
        n5_baru = _baris_titik(_tabel_prioritas_titik(dasbor), "N5")
        assert _nomor_prioritas(n5_baru["Prioritas"]) > _nomor_prioritas(n5_awal["Prioritas"])
        assert float(n5_baru["Skor Urgensi"]) < float(n5_awal["Skor Urgensi"])

        tabel_sebelum_reset = _tabel_prioritas_titik(dasbor)
        info_sebelum_reset = [pesan.value for pesan in dasbor.info]
        dasbor.button(key="save_local_profile_button").click().run()
        assert not dasbor.exception
        assert any("Profil lokal tersimpan" in pesan.value for pesan in dasbor.success)
        isi_profil = jalur_profil.read_bytes()
        data_profil = json.loads(isi_profil.decode("utf-8"))
        assert validasi_data_profil(data_profil) == []
        assert data_profil["scenario_id"] == "S1"
        assert len(data_profil["matrix"]) == 5
        assert all(len(baris) == 8 for baris in data_profil["matrix"])
        assert len(data_profil["custom_criteria"]) == 1
        assert data_profil["base_pairwise"][0][3] == 2.0
        assert set(data_profil["node_conditions"]["N5"].values()) == {1.0}

        dasbor.button(key="reset_button").click().run()
        _pastikan_kondisi_paper(dasbor)

        _unggah_profil(dasbor, "profil-uji.json", isi_profil)
        assert not dasbor.exception
        assert any("berhasil diimpor" in pesan.value for pesan in dasbor.success)
        assert dasbor.session_state["scenario_id"] == "S1"
        assert dasbor.data_editor[0].value.shape == (5, 10)
        assert dasbor.session_state["base_pairwise"][0, 3] == 2.0
        assert set(dasbor.session_state["node_conditions"]["N5"].values()) == {1.0}

        dasbor.radio(key="map_view_mode").set_value("Per Titik").run()
        assert not dasbor.exception
        assert _tabel_prioritas_titik(dasbor).equals(tabel_sebelum_reset)
        assert [pesan.value for pesan in dasbor.info] == info_sebelum_reset

        dasbor.button(key="reset_button").click().run()
        _pastikan_kondisi_paper(dasbor)
    assert _sidik_csv_data() == sidik_awal


def alur_impor_profil_rusak() -> None:
    from tempfile import TemporaryDirectory

    with TemporaryDirectory() as folder_sementara:
        jalur_profil = _arahkan_profil_lokal_ke(Path(folder_sementara))
        dasbor = _buka_dasbor()
        dasbor.button(key="save_local_profile_button").click().run()
        assert not dasbor.exception
        profil_sah = json.loads(jalur_profil.read_text(encoding="utf-8"))

        profil_tanpa_matriks = dict(profil_sah)
        profil_tanpa_matriks.pop("matrix")
        profil_skenario_salah = dict(profil_sah)
        profil_skenario_salah["scenario_id"] = "S9"
        daftar_kasus = [
            ("rusak.json", b"{bukan json"),
            ("tanpa-matriks.json", json.dumps(profil_tanpa_matriks).encode("utf-8")),
            ("skenario-salah.json", json.dumps(profil_skenario_salah).encode("utf-8")),
        ]
        for nama_berkas, isi in daftar_kasus:
            _unggah_profil(dasbor, nama_berkas, isi)
            assert not dasbor.exception, f"Exception untuk {nama_berkas}: {dasbor.exception}"
            assert any("Profil .json tidak valid" in kesalahan.value for kesalahan in dasbor.error), nama_berkas
            _pastikan_kondisi_paper(dasbor)


def alur_simpan_dan_muat_profil_lokal() -> None:
    from tempfile import TemporaryDirectory

    with TemporaryDirectory() as folder_sementara:
        jalur_profil = _arahkan_profil_lokal_ke(Path(folder_sementara))
        dasbor = _buka_dasbor()
        assert dasbor.button(key="load_local_profile_button").disabled

        dasbor.selectbox(key="scenario_id").set_value("S1").run()
        _ubah_sel(dasbor, {4: {"C6": 1.0}})
        assert not dasbor.exception
        assert any("A5" in pesan.value and "1.0000" in pesan.value for pesan in dasbor.info)

        dasbor.button(key="save_local_profile_button").click().run()
        assert not dasbor.exception
        assert jalur_profil.exists()
        assert any(str(jalur_profil.resolve()) in pesan.value for pesan in dasbor.success)
        assert not dasbor.button(key="load_local_profile_button").disabled

        dasbor.button(key="reset_button").click().run()
        _pastikan_kondisi_paper(dasbor)

        dasbor.button(key="load_local_profile_button").click().run()
        assert not dasbor.exception
        assert any("Profil lokal berhasil dimuat" in pesan.value for pesan in dasbor.success)
        assert dasbor.session_state["scenario_id"] == "S1"
        assert dasbor.data_editor[0].value.loc[4, "C6"] == 1.0
        assert any("A5" in pesan.value and "1.0000" in pesan.value for pesan in dasbor.info)


def alur_pulihkan_pairwise_dan_peringatan_cr() -> None:
    from prototype import ahp

    dasbor = _buka_dasbor()
    assert dasbor.button(key="reset_pairwise_button").disabled

    _ubah_pairwise(dasbor, 0, 3, 9.0)
    assert not dasbor.exception
    hasil_ahp = ahp.hitung_ahp(dasbor.session_state["base_pairwise"])
    assert hasil_ahp.cr >= 0.10
    assert _nilai_metrik(dasbor, "CR dasar AHP") == f"{hasil_ahp.cr:.4f} (aproksimasi)"
    assert any("CR aproksimasi" in peringatan.value for peringatan in dasbor.warning)
    assert len(dasbor.get("vega_lite_chart")) == 1
    assert not dasbor.button(key="reset_pairwise_button").disabled

    dasbor.button(key="reset_pairwise_button").click().run()
    assert not dasbor.exception
    assert dasbor.session_state["base_pairwise"] is None
    assert _nilai_metrik(dasbor, "CR dasar AHP") == "0.0059 (aproksimasi)"
    assert not any("CR aproksimasi" in peringatan.value for peringatan in dasbor.warning)
    assert any("A5" in pesan.value and "0.8665" in pesan.value for pesan in dasbor.info)


@pytest.mark.parametrize(
    "alur",
    [
        alur_cadangan_validasi_dan_reset,
        alur_integrasi_dengan_peringkat_seri,
        alur_integrasi_lengkap,
        alur_kriteria_tambahan_dan_peta,
        alur_ekstensi_lengkap,
        alur_impor_profil_rusak,
        alur_simpan_dan_muat_profil_lokal,
        alur_pulihkan_pairwise_dan_peringatan_cr,
    ],
)
def test_alur_dasbor(alur: Callable[[], None]) -> None:
    _jalankan_terisolasi(alur)
