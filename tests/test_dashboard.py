from __future__ import annotations

import ast
from pathlib import Path
import sys
from types import SimpleNamespace

import numpy as np

import prototype.dashboard as modul_dasbor
from prototype.dashboard import (
    HasilPeringkat,
    _normalkan_hasil_metode,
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
from prototype.data import ID_ALTERNATIF, reset_kinerja, validasi_kinerja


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
