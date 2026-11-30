import numpy as np
import pytest

from prototype.ranking import urutkan_skor, skor_saw, skor_topsis


@pytest.fixture
def matriks():
    return np.array(
        [
            [10, 20, 30, 2, 40, 3, 2],
            [20, 15, 50, 4, 20, 2, 4],
            [15, 30, 40, 3, 60, 4, 3],
            [25, 10, 20, 5, 80, 1, 5],
            [30, 25, 70, 2, 50, 5, 4],
        ],
        dtype=float,
    )


@pytest.fixture
def bobot():
    return np.full(7, 1.0 / 7.0)


@pytest.fixture
def penanda_manfaat():
    return np.array([False, False, True, False, True, False, True], dtype=bool)


def test_topsis_menghasilkan_lima_skor_hingga(matriks, bobot, penanda_manfaat):
    skor = skor_topsis(matriks, bobot, penanda_manfaat)

    assert skor.shape == (5,)
    assert np.isfinite(skor).all()
    assert np.all((skor >= 0.0) & (skor <= 1.0))


def test_saw_sesuai_normalisasi_tertimbang_manfaat_dan_biaya(matriks, bobot, penanda_manfaat):
    skor = skor_saw(matriks, bobot, penanda_manfaat)
    ternormalisasi = np.empty_like(matriks)

    for indeks_kolom in range(7):
        kolom = matriks[:, indeks_kolom]
        if penanda_manfaat[indeks_kolom]:
            ternormalisasi[:, indeks_kolom] = kolom / kolom.max()
        else:
            ternormalisasi[:, indeks_kolom] = kolom.min() / kolom

    acuan = ternormalisasi @ bobot
    np.testing.assert_allclose(skor, acuan, rtol=0.0, atol=1e-14)


def test_topsis_memberi_skor_netral_untuk_baris_identik(bobot, penanda_manfaat):
    matriks_identik = np.tile([10, 20, 30, 2, 40, 3, 2], (5, 1))

    skor = skor_topsis(matriks_identik, bobot, penanda_manfaat)

    np.testing.assert_array_equal(skor, np.full(5, 0.5))


def test_peringkat_memakai_aturan_kompetisi_dan_toleransi():
    skor = [0.9, 0.9 - 0.5e-12, 0.8, 0.7, 0.6]

    hasil = urutkan_skor(skor)

    assert [hasil[f"A{nomor}"]["rank"] for nomor in range(1, 6)] == [1, 1, 3, 4, 5]
    assert hasil["A1"]["score"] == 0.9


def test_peringkat_menurun_dengan_urutan_id_tetap():
    hasil = urutkan_skor([0.2, 0.9, 0.4, 0.7, 0.1])

    assert list(hasil) == ["A1", "A2", "A3", "A4", "A5"]
    assert [hasil[f"A{nomor}"]["rank"] for nomor in range(1, 6)] == [4, 1, 3, 2, 5]


def test_skor_di_luar_toleransi_memiliki_peringkat_berbeda():
    hasil = urutkan_skor([0.9, 0.9 - 1.1e-12, 0.8, 0.7, 0.6])

    assert hasil["A1"]["rank"] == 1
    assert hasil["A2"]["rank"] == 2


def test_fungsi_skor_tidak_mengubah_masukan(matriks, bobot, penanda_manfaat):
    matriks_asli = matriks.copy()
    bobot_asli = bobot.copy()
    penanda_asli = penanda_manfaat.copy()

    skor_topsis(matriks, bobot, penanda_manfaat)
    skor_saw(matriks, bobot, penanda_manfaat)

    np.testing.assert_array_equal(matriks, matriks_asli)
    np.testing.assert_array_equal(bobot, bobot_asli)
    np.testing.assert_array_equal(penanda_manfaat, penanda_asli)


@pytest.mark.parametrize(
    "matriks_salah",
    [np.ones((5, 6)), np.ones((4, 7)), np.full((5, 7), np.nan)],
)
def test_topsis_menolak_bentuk_atau_nilai_matriks_salah(matriks_salah, bobot, penanda_manfaat):
    with pytest.raises(ValueError):
        skor_topsis(matriks_salah, bobot, penanda_manfaat)


def test_saw_menolak_nol_pada_kriteria_biaya(matriks, bobot, penanda_manfaat):
    matriks_tidak_valid = matriks.copy()
    matriks_tidak_valid[0, 0] = 0.0

    with pytest.raises(ValueError, match="C1 cost"):
        skor_saw(matriks_tidak_valid, bobot, penanda_manfaat)


def test_saw_menolak_kriteria_manfaat_tanpa_maksimum_positif(matriks, bobot, penanda_manfaat):
    matriks_tidak_valid = matriks.copy()
    matriks_tidak_valid[:, 2] = 0.0

    with pytest.raises(ValueError, match="C3 benefit"):
        skor_saw(matriks_tidak_valid, bobot, penanda_manfaat)
