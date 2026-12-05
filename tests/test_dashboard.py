from __future__ import annotations

import ast
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

import numpy as np
import pytest

import prototype.dashboard as modul_dasbor
from prototype.dashboard import (
    HasilPeringkat,
    _normalkan_hasil_metode,
    ambil_kondisi_simpul_dari_baris,
    buat_kriteria_tambahan,
    impor_profil_json,
    kondisi_simpul_berubah,
    muat_profil_dasbor_lokal,
    perbandingan_berubah,
    perbarui_sel_perbandingan,
    siapkan_ekspor_profil,
    simpan_profil_dasbor_lokal,
    susun_baris_grafik_pembanding,
    susun_baris_editor_kondisi_simpul,
    susun_kriteria_aktif,
    susun_ringkasan_dasbor,
    susun_baris_editor,
    ambil_matriks_dari_baris,
    format_baris_peringkat,
    format_ringkasan_pemenang,
    format_baris_bobot,
    matriks_berubah,
    muat_acuan_peringkat,
    muat_data_acuan,
    muat_data_acuan_peta,
    ambil_catatan_skenario,
)
from prototype.ahp import muat_matriks_perbandingan
from prototype.data import (
    DIREKTORI_DATA,
    ID_ALTERNATIF,
    ID_KRITERIA,
    ID_SIMPUL,
    muat_kondisi_simpul,
    reset_kinerja,
    validasi_kinerja,
    validasi_kondisi_simpul,
)


def test_modul_tanpa_impor_streamlit() -> None:
    assert "streamlit" not in sys.modules

    sumber = Path(__file__).resolve().parents[1] / "prototype" / "dashboard.py"
    pohon_sintaks = ast.parse(sumber.read_text(encoding="utf-8"))
    modul_terimpor: set[str] = set()
    for simpul in ast.walk(pohon_sintaks):
        if isinstance(simpul, ast.Import):
            modul_terimpor.update(alias.name.split(".")[0] for alias in simpul.names)
        elif isinstance(simpul, ast.ImportFrom) and simpul.module:
            modul_terimpor.add(simpul.module.split(".")[0])

    assert "streamlit" not in modul_terimpor
    assert "pydeck" not in modul_terimpor


def test_baris_editor_kembali_ke_matriks() -> None:
    alternatif, _, _, matriks_paper = muat_data_acuan()
    baris = susun_baris_editor(matriks_paper, alternatif)

    assert len(baris) == 5
    assert [entri_baris["Alternatif"] for entri_baris in baris] == list(ID_ALTERNATIF)

    matriks_hasil = ambil_matriks_dari_baris(baris)
    assert matriks_hasil.shape == (5, 7)
    assert matriks_hasil.dtype == float
    assert np.array_equal(matriks_hasil, matriks_paper)


def test_baris_editor_kondisi_mengikuti_urutan_simpul() -> None:
    simpul, _ = muat_data_acuan_peta()
    kondisi = {"N5": {"congestion_score": 4.5, "pedestrian_conflict_score": 2.0}}
    baris = susun_baris_editor_kondisi_simpul(simpul, kondisi)

    assert [entri["node_id"] for entri in baris] == [f"N{nomor}" for nomor in range(1, 13)]
    assert list(baris[0]) == [
        "node_id", "name", "congestion_score", "pedestrian_conflict_score",
        "dropoff_disorder_score", "feeder_gap_score", "implementation_complexity",
    ]
    assert baris[0]["congestion_score"] is None
    assert baris[4]["name"] == simpul[4]["name"]
    assert baris[4]["congestion_score"] == 4.5
    assert baris[4]["pedestrian_conflict_score"] == 2.0
    assert baris[4]["implementation_complexity"] is None


def test_ringkasan_memakai_perbandingan_dasar_yang_disunting() -> None:
    _, kriteria, penanda_manfaat, matriks_paper = muat_data_acuan()
    perbandingan_paper = muat_matriks_perbandingan()
    perbandingan_edit = perbandingan_paper.copy()
    perbandingan_edit[0, 1] = 7.0
    perbandingan_edit[1, 0] = 1.0 / 7.0
    konteks = susun_kriteria_aktif(kriteria, matriks_paper, perbandingan_dasar=perbandingan_edit)
    dasar = susun_ringkasan_dasbor(matriks_paper, "S1", penanda_manfaat)
    edit = susun_ringkasan_dasbor(
        matriks_paper,
        "S1",
        penanda_manfaat,
        matriks_perbandingan=konteks.matriks_perbandingan,
    )

    assert np.array_equal(edit.perbandingan_ahp, perbandingan_edit)
    assert edit.perbandingan_ahp[1, 3] == 0.333
    assert not np.allclose(edit.bobot_aktif, dasar.bobot_aktif)
    assert edit.cr_dasar != dasar.cr_dasar
    assert not np.allclose(edit.topsis.skor, dasar.topsis.skor)
    assert not np.allclose(edit.saw.skor, dasar.saw.skor)
    assert np.array_equal(muat_matriks_perbandingan(), perbandingan_paper)


def test_sel_kosong_menjadi_nan() -> None:
    alternatif, _, _, matriks_paper = muat_data_acuan()
    baris = susun_baris_editor(matriks_paper, alternatif)
    baris[1]["C4"] = None
    baris[3]["C2"] = ""

    matriks_hasil = ambil_matriks_dari_baris(baris)
    kesalahan = validasi_kinerja(matriks_hasil)

    assert "A2, C4 harus berupa angka hingga." in kesalahan
    assert "A4, C2 harus berupa angka hingga." in kesalahan


def test_deteksi_edit_dan_reset_matriks() -> None:
    matriks_paper = reset_kinerja()
    assert matriks_berubah(matriks_paper, matriks_dasar=matriks_paper) is False

    matriks_edit = matriks_paper.copy()
    matriks_edit[4, 5] = 1.0
    assert matriks_berubah(matriks_edit, matriks_dasar=matriks_paper) is True

    matriks_tidak_valid = matriks_paper.copy()
    matriks_tidak_valid[0, 0] = np.nan
    assert matriks_berubah(matriks_tidak_valid, matriks_dasar=matriks_paper) is True

    assert matriks_berubah(reset_kinerja(), matriks_dasar=matriks_paper) is False


def test_ringkasan_cadangan_s0_dan_s1(monkeypatch) -> None:


    monkeypatch.setattr(modul_dasbor, "_coba_impor", lambda nama_modul: None)
    _, _, penanda_manfaat, matriks_paper = muat_data_acuan()

    ringkasan_s0 = susun_ringkasan_dasbor(
        matriks_paper,
        "S0",
        penanda_manfaat,
        matriks_paper=matriks_paper,
    )
    assert f"{ringkasan_s0.cr_dasar:.8f}" == "0.00586460"
    assert ringkasan_s0.skenario_tersedia is False
    assert ringkasan_s0.bobot_cadangan is False
    assert ringkasan_s0.peringkat_cadangan is True
    assert ringkasan_s0.kesalahan_validasi == []
    assert ringkasan_s0.topsis is not None
    assert ringkasan_s0.topsis.id_pemenang == ("A5",)
    assert f"{ringkasan_s0.topsis.skor[4]:.4f}" == "0.8665"
    assert ringkasan_s0.saw is not None
    assert f"{ringkasan_s0.saw.skor[4]:.4f}" == "0.9639"

    ringkasan_s1 = susun_ringkasan_dasbor(
        matriks_paper,
        "S1",
        penanda_manfaat,
        matriks_paper=matriks_paper,
    )
    assert ringkasan_s1.bobot_cadangan is True
    assert ringkasan_s1.peringkat_cadangan is True
    assert ringkasan_s1.topsis is not None
    assert ringkasan_s1.topsis.id_pemenang == ("A2",)
    assert f"{ringkasan_s1.topsis.skor[1]:.4f}" == "0.6138"
    assert ringkasan_s1.saw is None


def test_ringkasan_memakai_modul_skenario_asli() -> None:
    from prototype import scenarios as skenario

    _, _, penanda_manfaat, matriks_paper = muat_data_acuan()
    ringkasan = susun_ringkasan_dasbor(
        matriks_paper,
        "S1",
        penanda_manfaat,
        matriks_paper=matriks_paper,
    )

    assert ringkasan.skenario_tersedia is True
    assert ringkasan.bobot_cadangan is False
    assert ringkasan.id_daftar_skenario == skenario.ID_SKENARIO
    assert ringkasan.label_skenario == skenario.LABEL_SKENARIO
    assert np.array_equal(
        ringkasan.bobot_aktif,
        skenario.bobot_aktif("S1", ringkasan.bobot_dasar),
    )
    assert abs(float(ringkasan.bobot_aktif.sum()) - 1.0) < 1e-12


def test_matriks_tidak_valid_menyembunyikan_hasil() -> None:
    _, _, penanda_manfaat, matriks_paper = muat_data_acuan()
    matriks_tidak_valid = matriks_paper.copy()
    matriks_tidak_valid[1, 3] = 7.0
    matriks_tidak_valid[2, 2] = -5.0

    ringkasan = susun_ringkasan_dasbor(
        matriks_tidak_valid,
        "S1",
        penanda_manfaat,
        matriks_paper=matriks_paper,
    )

    assert ringkasan.matriks_diubah is True
    assert "A2, C4 harus di antara 1 dan 5 (diterima 7)." in ringkasan.kesalahan_validasi
    assert "A3, C3 harus di antara 0 dan 100 (diterima -5)." in ringkasan.kesalahan_validasi
    assert ringkasan.topsis is None
    assert ringkasan.saw is None
    assert ringkasan.topsis_s0 is None


def test_integrasi_kontrak_memakai_matriks_tampil() -> None:
    alternatif, kriteria, penanda_manfaat, matriks_paper = muat_data_acuan()
    matriks_edit = matriks_paper.copy()
    matriks_edit[4, 5] = 1.0

    panggilan_tercatat: list[tuple[np.ndarray, np.ndarray]] = []

    def bobot_aktif_simulasi(id_skenario: str, bobot_dasar: np.ndarray) -> np.ndarray:
        if id_skenario == "S0":
            return bobot_dasar
        return np.array([0.1, 0.1, 0.1, 0.1, 0.1, 0.45, 0.05], dtype=float)

    def evaluasi_simulasi(
        matriks: np.ndarray,
        bobot: np.ndarray,
        penanda_manfaat: np.ndarray,
    ) -> dict[str, dict[str, object]]:
        assert penanda_manfaat.dtype == bool
        panggilan_tercatat.append((matriks.copy(), bobot.copy()))
        if float(bobot[5]) > 0.2:
            return {
                "TOPSIS": {
                    "scores": np.array([0.41234, 0.51234, 0.31234, 0.40001, 0.98766]),
                    "ranks": np.array([3, 2, 5, 4, 1]),
                },
                "SAW": {
                    "scores": {id_paket: 0.5 + 0.1 * indeks for indeks, id_paket in enumerate(ID_ALTERNATIF)},
                    "ranks": {id_paket: 5 - indeks for indeks, id_paket in enumerate(ID_ALTERNATIF)},
                },
            }
        return {
            "TOPSIS": {
                "scores": np.array([0.23141, 0.59112, 0.25321, 0.45851, 0.91114]),
                "ranks": np.array([5, 2, 4, 3, 1]),
            },
            "SAW": {
                "scores": np.array([0.57521, 0.67121, 0.57391, 0.61911, 0.97001]),
                "ranks": np.array([4, 2, 5, 3, 1]),
            },
        }

    modul_skenario_simulasi = SimpleNamespace(
        SCENARIO_IDS=("S0", "S1", "S2", "S3"),
        SCENARIO_LABELS={
            "S0": "S0 · Dasar",
            "S1": "S1 · Biaya",
            "S2": "S2 · Kelancaran arus",
            "S3": "S3 · Pejalan kaki",
        },
        active_weights=bobot_aktif_simulasi,
    )
    modul_peringkat_simulasi = SimpleNamespace(evaluate=evaluasi_simulasi)

    ringkasan = susun_ringkasan_dasbor(
        matriks_edit,
        "S1",
        penanda_manfaat,
        matriks_paper=matriks_paper,
        modul_skenario=modul_skenario_simulasi,
        modul_peringkat=modul_peringkat_simulasi,
    )

    assert ringkasan.skenario_tersedia is True
    assert ringkasan.bobot_cadangan is False
    assert ringkasan.peringkat_cadangan is False
    assert ringkasan.matriks_diubah is True

    assert len(panggilan_tercatat) == 2
    assert np.array_equal(panggilan_tercatat[0][0], matriks_edit)
    assert np.array_equal(panggilan_tercatat[1][0], matriks_edit)


    assert ringkasan.topsis is not None
    assert ringkasan.topsis.skor[4] == 0.98766
    baris_bobot = format_baris_bobot(kriteria, ringkasan.bobot_dasar, ringkasan.bobot_aktif)
    assert baris_bobot[5]["Bobot Aktif"] == "0.4500"
    baris_peringkat = format_baris_peringkat(
        ringkasan.topsis, alternatif, label_skor="Skor TOPSIS"
    )
    assert baris_peringkat[0]["Alternatif"] == "A5"
    assert baris_peringkat[0]["Skor TOPSIS"] == "0.9877"

    assert ringkasan.topsis_s0 is not None
    baris_grafik, seri_grafik = susun_baris_grafik_pembanding(
        ringkasan.topsis_s0, ringkasan.topsis, "S1", ringkasan.label_skenario
    )
    assert seri_grafik == ["S0 · Dasar", "S1 · Biaya"]
    assert baris_grafik[4]["S0 · Dasar"] == 0.9111
    assert baris_grafik[4]["S1 · Biaya"] == 0.9877


def test_ringkasan_dan_tabel_peringkat_pertama_seri() -> None:
    alternatif, _, _, _ = muat_data_acuan()
    hasil_seri = HasilPeringkat(
        metode="TOPSIS",
        skor=np.array([0.85004, 0.70, 0.60, 0.50, 0.85004]),
        peringkat=np.array([1, 2, 3, 4, 1]),
        id_pemenang=("A1", "A5"),
    )

    seri, ringkasan = format_ringkasan_pemenang(hasil_seri, alternatif)
    assert seri is True
    assert "seri" in ringkasan.lower()
    assert "A1" in ringkasan and "A5" in ringkasan
    assert "0.8500" in ringkasan

    baris = format_baris_peringkat(hasil_seri, alternatif, label_skor="Skor TOPSIS")
    assert baris[0]["Alternatif"] == "A1"
    assert baris[0]["Status"] == "Peringkat 1 (seri)"
    assert baris[1]["Alternatif"] == "A5"
    assert baris[1]["Status"] == "Peringkat 1 (seri)"


def test_grafik_s0_memuat_satu_seri() -> None:
    s0 = HasilPeringkat(
        metode="TOPSIS",
        skor=np.array([0.2314, 0.5911, 0.2532, 0.4585, 0.8665]),
        peringkat=np.array([5, 2, 4, 3, 1]),
        id_pemenang=("A5",),
    )
    baris, seri_grafik = susun_baris_grafik_pembanding(
        s0, s0, "S0", {"S0": "S0 · Dasar", "S1": "S1 · Biaya"}
    )
    assert seri_grafik == ["S0 · Dasar"]
    assert len(baris) == 5
    assert list(baris[0].keys()) == ["Alternatif", "S0 · Dasar"]


def test_normalisasi_hasil_peringkat_berbentuk_kamus() -> None:
    from prototype.ranking import urutkan_skor

    skor = np.array([0.2, 0.9, 0.4, 0.7, 0.1], dtype=float)
    peringkat_per_id = urutkan_skor(skor)

    hasil_terpisah = _normalkan_hasil_metode("TOPSIS", {"scores": skor, "ranks": peringkat_per_id})
    assert np.array_equal(hasil_terpisah.skor, skor)
    assert hasil_terpisah.peringkat.tolist() == [4, 1, 3, 2, 5]
    assert hasil_terpisah.id_pemenang == ("A2",)

    hasil_langsung = _normalkan_hasil_metode("TOPSIS", peringkat_per_id)
    assert np.array_equal(hasil_langsung.skor, skor)
    assert hasil_langsung.peringkat.tolist() == [4, 1, 3, 2, 5]
    assert hasil_langsung.id_pemenang == ("A2",)


def test_catatan_skenario_asli_dan_cadangan(monkeypatch) -> None:
    from prototype import scenarios as skenario

    assert ambil_catatan_skenario("S1") == skenario.catatan_skenario("S1")

    monkeypatch.setattr(modul_dasbor, "_coba_impor", lambda _nama: None)
    assert ambil_catatan_skenario("S1") == modul_dasbor.CATATAN_FOKUS_SKENARIO["S1"]


def test_ringkasan_cocok_dengan_data_acuan() -> None:
    _, _, penanda_manfaat, matriks_paper = muat_data_acuan()
    acuan = muat_acuan_peringkat()

    for id_skenario in ("S0", "S1", "S2", "S3"):
        ringkasan = susun_ringkasan_dasbor(
            matriks_paper,
            id_skenario,
            penanda_manfaat,
            matriks_paper=matriks_paper,
        )
        assert ringkasan.skenario_tersedia is True
        assert ringkasan.bobot_cadangan is False
        assert ringkasan.peringkat_cadangan is False
        assert ringkasan.kesalahan_validasi == []
        assert ringkasan.topsis is not None
        assert ringkasan.saw is not None

        acuan_topsis = acuan[("TOPSIS", id_skenario)]
        assert ringkasan.topsis.peringkat.tolist() == acuan_topsis.peringkat.tolist()
        for indeks in range(len(ID_ALTERNATIF)):
            assert f"{ringkasan.topsis.skor[indeks]:.4f}" == f"{acuan_topsis.skor[indeks]:.4f}"

        if ("SAW", id_skenario) in acuan:
            acuan_saw = acuan[("SAW", id_skenario)]
            assert ringkasan.saw.peringkat.tolist() == acuan_saw.peringkat.tolist()
            for indeks in range(len(ID_ALTERNATIF)):
                assert f"{ringkasan.saw.skor[indeks]:.4f}" == f"{acuan_saw.skor[indeks]:.4f}"


def test_ringkasan_sensitivitas_edit_c6_a5_di_s1() -> None:
    _, _, penanda_manfaat, matriks_paper = muat_data_acuan()
    matriks_edit = matriks_paper.copy()
    matriks_edit[4, 5] = 1.0

    ringkasan_paper_s0 = susun_ringkasan_dasbor(
        matriks_paper, "S0", penanda_manfaat, matriks_paper=matriks_paper
    )
    ringkasan_edit_s1 = susun_ringkasan_dasbor(
        matriks_edit, "S1", penanda_manfaat, matriks_paper=matriks_paper
    )

    assert ringkasan_edit_s1.matriks_diubah is True
    assert ringkasan_edit_s1.topsis is not None
    assert ringkasan_edit_s1.topsis_s0 is not None
    assert ringkasan_edit_s1.topsis.id_pemenang == ("A5",)
    assert f"{ringkasan_edit_s1.topsis.skor[4]:.4f}" == "1.0000"
    assert ringkasan_paper_s0.topsis is not None
    assert ringkasan_edit_s1.topsis_s0.skor[4] != ringkasan_paper_s0.topsis.skor[4]

    baris_grafik, seri_grafik = susun_baris_grafik_pembanding(
        ringkasan_edit_s1.topsis_s0,
        ringkasan_edit_s1.topsis,
        "S1",
        ringkasan_edit_s1.label_skenario,
    )
    assert seri_grafik == ["S0 · Dasar", "S1 · Biaya"]
    assert baris_grafik[4]["S0 · Dasar"] == round(float(ringkasan_edit_s1.topsis_s0.skor[4]), 4)
    assert baris_grafik[4]["S1 · Biaya"] == 1.0


def test_baris_identik_seri_di_peringkat_pertama() -> None:
    alternatif, _, penanda_manfaat, matriks_paper = muat_data_acuan()
    matriks_identik = np.tile(matriks_paper[0], (5, 1))

    ringkasan = susun_ringkasan_dasbor(
        matriks_identik,
        "S0",
        penanda_manfaat,
        matriks_paper=matriks_paper,
    )
    assert ringkasan.kesalahan_validasi == []
    assert ringkasan.topsis is not None
    assert ringkasan.saw is not None
    assert ringkasan.topsis.id_pemenang == ID_ALTERNATIF
    assert ringkasan.saw.id_pemenang == ID_ALTERNATIF

    seri, teks_pemenang = format_ringkasan_pemenang(ringkasan.topsis, alternatif)
    assert seri is True
    assert "Peringkat 1 bersama (seri)" in teks_pemenang
    assert "0.5000" in teks_pemenang

    baris = format_baris_peringkat(ringkasan.topsis, alternatif, label_skor="Skor TOPSIS")
    assert all(entri_baris["Status"] == "Peringkat 1 (seri)" for entri_baris in baris)


def test_baris_editor_kondisi_kembali_ke_kamus_dan_validasi() -> None:
    simpul, _ = muat_data_acuan_peta()
    kondisi_awal = muat_kondisi_simpul()
    baris = susun_baris_editor_kondisi_simpul(simpul, kondisi_awal)
    kondisi_hasil = ambil_kondisi_simpul_dari_baris(baris)

    assert kondisi_hasil == kondisi_awal
    assert kondisi_simpul_berubah(kondisi_hasil, kondisi_dasar=kondisi_awal) is False

    baris[4]["congestion_score"] = 5.0
    kondisi_edit = ambil_kondisi_simpul_dari_baris(baris)
    assert kondisi_edit["N5"]["congestion_score"] == 5.0
    assert kondisi_simpul_berubah(kondisi_edit, kondisi_dasar=kondisi_awal) is True

    baris[4]["congestion_score"] = None
    baris[0]["feeder_gap_score"] = ""
    kondisi_kosong = ambil_kondisi_simpul_dari_baris(baris)
    kesalahan = validasi_kondisi_simpul(kondisi_kosong)
    assert any("N5, congestion_score" in pesan for pesan in kesalahan)
    assert any("N1, feeder_gap_score" in pesan for pesan in kesalahan)


def test_ringkasan_menghasilkan_peta_per_simpul_dan_filter_moda() -> None:
    alternatif, _, penanda_manfaat, matriks_paper = muat_data_acuan()
    simpul, alur = muat_data_acuan_peta()
    kondisi = muat_kondisi_simpul()

    ringkasan_dasar = susun_ringkasan_dasbor(
        matriks_paper,
        "S0",
        penanda_manfaat,
        matriks_paper=matriks_paper,
        alternatif=alternatif,
        simpul_koridor=simpul,
        alur_koridor=alur,
        kondisi_simpul=kondisi,
    )
    assert ringkasan_dasar.kesalahan_kondisi_simpul == []
    assert ringkasan_dasar.kondisi_simpul_diubah is False
    assert ringkasan_dasar.rekomendasi_per_simpul is not None
    assert len(ringkasan_dasar.rekomendasi_per_simpul) == 12
    assert ringkasan_dasar.peta_per_simpul is not None
    assert ringkasan_dasar.peta_per_simpul.jumlah_simpul_tampil == 12
    assert len(ringkasan_dasar.peta_per_simpul.baris_prioritas) == 12
    assert ringkasan_dasar.peta_per_simpul.baris_prioritas[0]["Prioritas"] == "#1"

    kondisi_ekstrem = {kode: dict(nilai) for kode, nilai in kondisi.items()}
    kondisi_ekstrem["N5"] = {
        "congestion_score": 5.0,
        "pedestrian_conflict_score": 5.0,
        "dropoff_disorder_score": 5.0,
        "feeder_gap_score": 5.0,
        "implementation_complexity": 2.0,
    }
    ringkasan_edit = susun_ringkasan_dasbor(
        matriks_paper,
        "S0",
        penanda_manfaat,
        matriks_paper=matriks_paper,
        alternatif=alternatif,
        simpul_koridor=simpul,
        alur_koridor=alur,
        kondisi_simpul=kondisi_ekstrem,
    )
    assert ringkasan_edit.kondisi_simpul_diubah is True
    assert ringkasan_edit.peta_per_simpul is not None
    baris_pertama = ringkasan_edit.peta_per_simpul.baris_prioritas[0]
    assert baris_pertama["Prioritas"] == "#1"
    assert baris_pertama["Titik"] == "N5"
    assert baris_pertama["Skor Urgensi"] == "100.00"
    assert baris_pertama["Tingkat"] == "Tinggi"
    assert baris_pertama["Paket Rekomendasi"].startswith("A5 ·")

    ringkasan_shuttle = susun_ringkasan_dasbor(
        matriks_paper,
        "S0",
        penanda_manfaat,
        matriks_paper=matriks_paper,
        alternatif=alternatif,
        simpul_koridor=simpul,
        alur_koridor=alur,
        kondisi_simpul=kondisi,
        filter_moda="Shuttle Bus",
    )
    assert ringkasan_shuttle.peta_per_simpul is not None
    assert ringkasan_shuttle.peta_per_simpul.jumlah_simpul_tampil == 3
    assert {entri["Titik"] for entri in ringkasan_shuttle.peta_per_simpul.baris_prioritas} == {
        "N9",
        "N10",
        "N11",
    }


def test_kondisi_simpul_atau_matriks_tidak_valid_menyembunyikan_peta_per_simpul() -> None:
    alternatif, _, penanda_manfaat, matriks_paper = muat_data_acuan()
    simpul, alur = muat_data_acuan_peta()
    kondisi_buruk = muat_kondisi_simpul()
    kondisi_buruk["N5"]["congestion_score"] = 7.0

    ringkasan_kondisi_buruk = susun_ringkasan_dasbor(
        matriks_paper,
        "S0",
        penanda_manfaat,
        matriks_paper=matriks_paper,
        alternatif=alternatif,
        simpul_koridor=simpul,
        alur_koridor=alur,
        kondisi_simpul=kondisi_buruk,
    )
    assert any("N5, congestion_score" in pesan for pesan in ringkasan_kondisi_buruk.kesalahan_kondisi_simpul)
    assert ringkasan_kondisi_buruk.rekomendasi_per_simpul is None
    assert ringkasan_kondisi_buruk.peta_per_simpul is None
    assert ringkasan_kondisi_buruk.topsis is not None
    assert ringkasan_kondisi_buruk.peta is not None

    matriks_buruk = matriks_paper.copy()
    matriks_buruk[0, 0] = -1.0
    ringkasan_matriks_buruk = susun_ringkasan_dasbor(
        matriks_buruk,
        "S0",
        penanda_manfaat,
        matriks_paper=matriks_paper,
        alternatif=alternatif,
        simpul_koridor=simpul,
        alur_koridor=alur,
    )
    assert ringkasan_matriks_buruk.topsis is None
    assert ringkasan_matriks_buruk.peta is None
    assert ringkasan_matriks_buruk.rekomendasi_per_simpul is None
    assert ringkasan_matriks_buruk.peta_per_simpul is None


def test_edit_pairwise_c1_c7_kompatibel_dengan_c8_dan_skenario() -> None:
    alternatif, kriteria, _, matriks_paper = muat_data_acuan()
    perbandingan_asli = muat_matriks_perbandingan()
    perbandingan_edit = perbarui_sel_perbandingan(perbandingan_asli, "C1", "C2", 7.0)
    assert perbandingan_berubah(perbandingan_edit) is True
    assert perbandingan_berubah(perbandingan_asli) is False

    kriteria_c8, kesalahan = buat_kriteria_tambahan(
        id_kriteria="C8",
        nama="Kenyamanan halte",
        satuan="skor 1–5",
        arah="benefit",
        jenis_aturan="range_1_5",
        nilai_awal=[2.0, 4.0, 3.0, 3.5, 4.5],
        rasio_terhadap_kriteria_sebelumnya={kode: 1.0 for kode in ID_KRITERIA},
        id_kriteria_sebelumnya=ID_KRITERIA,
    )
    assert kesalahan == []
    assert kriteria_c8 is not None

    konteks_dasar = susun_kriteria_aktif(kriteria, matriks_paper, [kriteria_c8])
    konteks_edit = susun_kriteria_aktif(
        kriteria,
        matriks_paper,
        [kriteria_c8],
        perbandingan_dasar=perbandingan_edit,
    )
    ringkasan_dasar = susun_ringkasan_dasbor(
        konteks_dasar.matriks_bawaan,
        "S1",
        konteks_dasar.penanda_manfaat,
        matriks_paper=matriks_paper,
        id_kriteria=konteks_dasar.id_kriteria,
        aturan_tambahan=konteks_dasar.aturan_tambahan,
        kolom_wajib_positif=konteks_dasar.kolom_wajib_positif,
        matriks_perbandingan=konteks_dasar.matriks_perbandingan,
        jumlah_kriteria_tambahan=1,
        alternatif=alternatif,
    )
    ringkasan_edit = susun_ringkasan_dasbor(
        konteks_edit.matriks_bawaan,
        "S1",
        konteks_edit.penanda_manfaat,
        matriks_paper=matriks_paper,
        id_kriteria=konteks_edit.id_kriteria,
        aturan_tambahan=konteks_edit.aturan_tambahan,
        kolom_wajib_positif=konteks_edit.kolom_wajib_positif,
        matriks_perbandingan=konteks_edit.matriks_perbandingan,
        jumlah_kriteria_tambahan=1,
        alternatif=alternatif,
    )

    assert ringkasan_edit.perbandingan_diubah is True
    assert ringkasan_edit.perbandingan_ahp is not None
    assert ringkasan_edit.perbandingan_ahp[0, 1] == 7.0
    assert ringkasan_edit.perbandingan_ahp[1, 0] == pytest.approx(1.0 / 7.0, abs=1e-15)
    assert ringkasan_edit.perbandingan_ahp[1, 3] == 0.333
    assert ringkasan_edit.bobot_aktif.sum() == pytest.approx(1.0, abs=1e-12)
    assert ringkasan_edit.cr_dasar != ringkasan_dasar.cr_dasar
    assert ringkasan_edit.topsis is not None and ringkasan_dasar.topsis is not None
    assert not np.allclose(ringkasan_edit.topsis.skor, ringkasan_dasar.topsis.skor)
    assert ringkasan_edit.peta_per_simpul is not None
    assert np.array_equal(muat_matriks_perbandingan(), perbandingan_asli)


def test_round_trip_profil_json_dan_simpan_lokal_memulihkan_semua_state(
    tmp_path: Path,
) -> None:
    alternatif, kriteria, _, matriks_paper = muat_data_acuan()
    simpul, alur = muat_data_acuan_peta()

    kriteria_c8, kesalahan_c8 = buat_kriteria_tambahan(
        id_kriteria="C8",
        nama="Kualitas naungan",
        satuan="skor 1–5",
        arah="benefit",
        jenis_aturan="range_1_5",
        nilai_awal=[2.0, 4.0, 2.5, 3.0, 4.5],
        rasio_terhadap_kriteria_sebelumnya={kode: 2.0 for kode in ID_KRITERIA},
        id_kriteria_sebelumnya=ID_KRITERIA,
    )
    assert kesalahan_c8 == [] and kriteria_c8 is not None

    perbandingan_edit = perbarui_sel_perbandingan(muat_matriks_perbandingan(), "C1", "C4", 5.0)
    konteks_awal = susun_kriteria_aktif(
        kriteria,
        matriks_paper,
        [kriteria_c8],
        perbandingan_dasar=perbandingan_edit,
    )
    matriks_edit = konteks_awal.matriks_bawaan.copy()
    matriks_edit[4, 5] = 1.25
    matriks_edit[1, 7] = 4.75

    kondisi_edit = muat_kondisi_simpul()
    kondisi_edit["N5"]["congestion_score"] = 5.0
    kondisi_edit["N5"]["pedestrian_conflict_score"] = 2.0
    kondisi_edit["N5"]["dropoff_disorder_score"] = 3.0
    kondisi_edit["N5"]["feeder_gap_score"] = 2.0
    kondisi_edit["N5"]["implementation_complexity"] = 2.0

    data_profil, teks_json, kesalahan_ekspor = siapkan_ekspor_profil(
        id_skenario="S1",
        matriks=matriks_edit,
        kriteria_tambahan=[kriteria_c8],
        perbandingan_dasar=perbandingan_edit,
        kondisi_simpul=kondisi_edit,
        nama="Uji Profil Lengkap",
    )
    assert kesalahan_ekspor == []
    assert data_profil is not None and teks_json is not None

    jalur_lokal = tmp_path / "profil_uji.json"
    assert simpan_profil_dasbor_lokal(data_profil, jalur_lokal) == jalur_lokal.resolve()

    keadaan_json, kesalahan_json = impor_profil_json(teks_json.encode("utf-8"))
    keadaan_lokal, kesalahan_lokal = muat_profil_dasbor_lokal(jalur_lokal)
    assert kesalahan_json == [] and keadaan_json is not None
    assert kesalahan_lokal == [] and keadaan_lokal is not None

    for keadaan in (keadaan_json, keadaan_lokal):
        assert keadaan["scenario_id"] == "S1"
        assert keadaan["profile_name"] == "Uji Profil Lengkap"
        assert keadaan["next_custom_index"] == 9
        assert len(keadaan["custom_criteria"]) == 1
        assert keadaan["custom_criteria"][0].id_kriteria == "C8"
        assert keadaan["base_pairwise"] is not None
        assert np.array_equal(keadaan["base_pairwise"], perbandingan_edit)
        assert keadaan["node_conditions"] == kondisi_edit

        konteks_pulih = susun_kriteria_aktif(
            kriteria,
            matriks_paper,
            keadaan["custom_criteria"],
            perbandingan_dasar=keadaan["base_pairwise"],
        )
        matriks_pulih = np.column_stack(
            [keadaan["saved_columns"][kode] for kode in konteks_pulih.id_kriteria]
        )
        assert np.array_equal(matriks_pulih, matriks_edit)

        ringkasan_awal = susun_ringkasan_dasbor(
            matriks_edit,
            "S1",
            konteks_awal.penanda_manfaat,
            matriks_paper=matriks_paper,
            id_kriteria=konteks_awal.id_kriteria,
            aturan_tambahan=konteks_awal.aturan_tambahan,
            kolom_wajib_positif=konteks_awal.kolom_wajib_positif,
            matriks_perbandingan=konteks_awal.matriks_perbandingan,
            jumlah_kriteria_tambahan=1,
            alternatif=alternatif,
            simpul_koridor=simpul,
            alur_koridor=alur,
            kondisi_simpul=kondisi_edit,
        )
        ringkasan_pulih = susun_ringkasan_dasbor(
            matriks_pulih,
            keadaan["scenario_id"],
            konteks_pulih.penanda_manfaat,
            matriks_paper=matriks_paper,
            id_kriteria=konteks_pulih.id_kriteria,
            aturan_tambahan=konteks_pulih.aturan_tambahan,
            kolom_wajib_positif=konteks_pulih.kolom_wajib_positif,
            matriks_perbandingan=konteks_pulih.matriks_perbandingan,
            jumlah_kriteria_tambahan=konteks_pulih.jumlah_tambahan,
            alternatif=alternatif,
            simpul_koridor=simpul,
            alur_koridor=alur,
            kondisi_simpul=keadaan["node_conditions"],
        )
        assert np.allclose(ringkasan_pulih.bobot_aktif, ringkasan_awal.bobot_aktif)
        assert ringkasan_pulih.cr_dasar == pytest.approx(ringkasan_awal.cr_dasar)
        assert ringkasan_pulih.topsis is not None and ringkasan_awal.topsis is not None
        assert np.allclose(ringkasan_pulih.topsis.skor, ringkasan_awal.topsis.skor)
        assert ringkasan_pulih.rekomendasi_per_simpul == ringkasan_awal.rekomendasi_per_simpul

    with pytest.raises(ValueError, match="data/"):
        simpan_profil_dasbor_lokal(data_profil, DIREKTORI_DATA / "bahaya.json")
    with pytest.raises(ValueError, match=".json"):
        simpan_profil_dasbor_lokal(data_profil, tmp_path / "bukan_json.csv")

    matriks_salah = matriks_paper.copy()
    matriks_salah[0, 0] = 0.0
    profil_gagal, teks_gagal, kesalahan_gagal = siapkan_ekspor_profil(
        id_skenario="S0",
        matriks=matriks_salah,
        kondisi_simpul=muat_kondisi_simpul(),
    )
    assert profil_gagal is None and teks_gagal is None and kesalahan_gagal

    impor_gagal, kesalahan_impor = impor_profil_json("{rusak")
    assert impor_gagal is None and kesalahan_impor


def _skrip_uji_ui_ekstensi() -> str:
    return """
from pathlib import Path
import tempfile
import numpy as np
from streamlit.testing.v1 import AppTest
import prototype.dashboard as modul_dasbor

with tempfile.TemporaryDirectory() as direktori_sementara:
    jalur_uji = Path(direktori_sementara) / "profil_uji.json"
    modul_dasbor.JALUR_PROFIL_LOKAL_BAWAAN = jalur_uji
    app = AppTest.from_file("prototype/app.py", default_timeout=15).run()
    assert not app.exception, f"Exception awal: {app.exception}"
    assert app.radio(key="map_view_mode").value == "Koridor"

    app.selectbox(key="scenario_id").set_value("S1").run()
    assert not app.exception

    versi_pw = app.session_state["pairwise_editor_version"]
    app.number_input(key=f"base_pairwise_value_{versi_pw}_0_1").set_value(7.0).run()
    assert not app.exception
    assert app.session_state["base_pairwise"] is not None
    assert float(app.session_state["base_pairwise"][0, 1]) == 7.0
    assert abs(float(app.session_state["base_pairwise"][1, 0]) - (1.0 / 7.0)) < 1e-12
    assert ("CR dasar AHP", "0.0059 (aproksimasi)") not in [(m.label, m.value) for m in app.metric]

    kondisi_baru = {k: dict(v) for k, v in app.session_state["node_conditions"].items()}
    kondisi_baru["N5"] = {
        "congestion_score": 5.0,
        "pedestrian_conflict_score": 5.0,
        "dropoff_disorder_score": 5.0,
        "feeder_gap_score": 5.0,
        "implementation_complexity": 2.0,
    }
    app.session_state["node_conditions"] = kondisi_baru
    app.session_state["node_conditions_base"] = kondisi_baru
    app.radio(key="map_view_mode").set_value("Per Titik").run()
    assert not app.exception
    assert any("Prioritas #1" in pesan.value and "N5" in pesan.value for pesan in app.info)
    assert len(app.get("deck_gl_json_chart")) == 1

    app.button(key="save_local_profile_button").click().run()
    assert not app.exception
    assert jalur_uji.is_file()

    app.button(key="reset_button").click().run()
    assert not app.exception
    assert app.selectbox(key="scenario_id").value == "S0"
    assert app.session_state["base_pairwise"] is None
    assert app.radio(key="map_view_mode").value == "Koridor"
    assert ("CR dasar AHP", "0.0059 (aproksimasi)") in [(m.label, m.value) for m in app.metric]
    assert app.session_state["node_conditions"]["N5"]["congestion_score"] == 4.6

    app.button(key="load_local_profile_button").click().run()
    assert not app.exception
    assert app.selectbox(key="scenario_id").value == "S1"
    assert app.session_state["base_pairwise"] is not None
    assert float(app.session_state["base_pairwise"][0, 1]) == 7.0
    assert app.session_state["node_conditions"]["N5"]["congestion_score"] == 5.0
"""


def test_alur_ui_ekstensi_pairwise_mode_peta_profil_dan_reset() -> None:
    akar_repo = Path(__file__).resolve().parents[1]
    hasil = subprocess.run(
        [sys.executable, "-c", _skrip_uji_ui_ekstensi()],
        cwd=akar_repo,
        capture_output=True,
        text=True,
    )
    assert hasil.returncode == 0, (
        f"Uji UI ekstensi gagal (kode {hasil.returncode}).\n"
        f"STDOUT:\n{hasil.stdout}\nSTDERR:\n{hasil.stderr}"
    )
