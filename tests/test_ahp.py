from __future__ import annotations

import ast
import sys
from pathlib import Path

import numpy as np
import pytest

from prototype.ahp import (
    ID_KRITERIA,
    CSV_PERBANDINGAN_BAWAAN,
    RI_7,
    HasilAHP,
    hitung_ahp,
    hitung_konsistensi,
    hitung_bobot,
    kalkulasi_ahp,
    ambil_ahp_dasar,
    muat_matriks_perbandingan,
    normalisasi_kolom_perbandingan,
)


def test_muat_ahp_menjaga_urutan_dan_0333() -> None:
    matriks = muat_matriks_perbandingan(CSV_PERBANDINGAN_BAWAAN)

    assert matriks.shape == (7, 7)
    assert matriks.dtype == float
    assert np.array_equal(np.diag(matriks), np.ones(7))

    assert matriks[1, 3] == 0.333
    assert matriks[1, 3] != 1.0 / 3.0
    assert matriks[4, 3] == 0.333
    assert matriks[5, 0] == 0.333
    assert matriks[5, 2] == 0.333
    assert matriks[6, 0] == 0.333
    assert matriks[6, 2] == 0.333

    assert matriks[0, 3] == 0.5
    assert matriks[3, 0] == 2.0
    assert matriks[3, 5] == 4.0


def test_jumlah_tiap_kolom_ahp_setelah_normalisasi_adalah_satu() -> None:
    matriks = muat_matriks_perbandingan()
    ternormalisasi = normalisasi_kolom_perbandingan(matriks)

    assert ternormalisasi.shape == (7, 7)
    assert np.allclose(ternormalisasi.sum(axis=0), np.ones(7), atol=1e-12)


def test_bobot_dasar_sesuai_paper() -> None:
    hasil = hitung_ahp()
    bobot_langsung = hitung_bobot(muat_matriks_perbandingan())

    assert np.array_equal(hasil.bobot, bobot_langsung)
    assert [round(float(bobot_kriteria), 4) for bobot_kriteria in hasil.bobot] == [
        0.1837,
        0.1045,
        0.1837,
        0.3031,
        0.1045,
        0.0602,
        0.0602,
    ]
    assert abs(float(hasil.bobot.sum()) - 1.0) <= 1e-12
    assert hasil.bobot[0] == pytest.approx(hasil.bobot[2], abs=1e-12)
    assert hasil.bobot[1] == pytest.approx(hasil.bobot[4], abs=1e-12)
    assert hasil.bobot[5] == pytest.approx(hasil.bobot[6], abs=1e-12)


def test_rasio_konsistensi_dasar_sesuai_acuan() -> None:
    matriks = muat_matriks_perbandingan()
    hasil = hitung_ahp(matriks)
    lambda_maksimum, ci, cr = hitung_konsistensi(matriks, hasil.bobot, ri=RI_7)

    assert f"{hasil.cr:.8f}" == "0.00586460"
    assert f"{hasil.cr:.4f}" == "0.0059"
    assert hasil.lambda_max == pytest.approx(7.046447650146744, abs=1e-12)
    assert hasil.ci == pytest.approx(0.007741275024457354, abs=1e-12)
    assert lambda_maksimum == hasil.lambda_max
    assert ci == hasil.ci
    assert cr == hasil.cr
    assert hasil.cr < 0.1


def test_hasil_ahp_bisa_diurai_dan_memiliki_atribut() -> None:
    matriks = muat_matriks_perbandingan()
    hasil = hitung_ahp()

    assert isinstance(hasil, HasilAHP)
    assert isinstance(hasil, tuple)

    bobot, cr = hasil
    assert np.array_equal(bobot, hasil.bobot)
    assert cr == hasil.cr == hasil.rasio_konsistensi
    assert hasil.ci == hasil.indeks_konsistensi
    assert hasil.kriteria == ID_KRITERIA
    assert list(hasil.bobot_per_kriteria.keys()) == list(ID_KRITERIA)
    assert sum(hasil.bobot_per_kriteria.values()) == pytest.approx(1.0, abs=1e-12)

    assert hitung_ahp(CSV_PERBANDINGAN_BAWAAN) == hasil
    assert hitung_ahp(str(CSV_PERBANDINGAN_BAWAAN)) == hasil
    assert hitung_ahp(matriks) == hasil
    assert hitung_ahp(matriks.tolist()) == hasil
    assert kalkulasi_ahp() == hasil
    assert ambil_ahp_dasar() == hasil
    assert hasil == (bobot, cr)


def test_ahp_menolak_masukan_tidak_valid(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        normalisasi_kolom_perbandingan(np.ones((6, 6)))

    with pytest.raises(ValueError):
        normalisasi_kolom_perbandingan(np.ones(7))

    matriks_nan = np.ones((7, 7))
    matriks_nan[0, 0] = np.nan
    with pytest.raises(ValueError):
        hitung_bobot(matriks_nan)

    with pytest.raises(ValueError):
        normalisasi_kolom_perbandingan(np.zeros((7, 7)))

    matriks = muat_matriks_perbandingan()
    with pytest.raises(ValueError):
        hitung_konsistensi(matriks, bobot=[0.1, 0.2, 0.3])

    with pytest.raises(ValueError):
        hitung_konsistensi(matriks, bobot=[0.0, 0.2, 0.2, 0.2, 0.2, 0.1, 0.1])

    with pytest.raises(ValueError):
        hitung_konsistensi(matriks, ri=0.0)

    with pytest.raises(ValueError):
        hitung_konsistensi(matriks, ri=-1.32)

    csv_tidak_valid = tmp_path / "bad_ahp.csv"
    csv_tidak_valid.write_text("criterion,C1,C2\nC1,1,2\n", encoding="utf-8")
    with pytest.raises(ValueError):
        muat_matriks_perbandingan(csv_tidak_valid)


def test_modul_tidak_mengimpor_streamlit() -> None:
    assert "streamlit" not in sys.modules

    kode_ahp = Path(__file__).resolve().parents[1] / "prototype" / "ahp.py"
    pohon_sintaks = ast.parse(kode_ahp.read_text(encoding="utf-8"))
    modul_diimpor: set[str] = set()
    for simpul in ast.walk(pohon_sintaks):
        if isinstance(simpul, ast.Import):
            modul_diimpor.update(alias_impor.name.split(".")[0] for alias_impor in simpul.names)
        elif isinstance(simpul, ast.ImportFrom) and simpul.module:
            modul_diimpor.add(simpul.module.split(".")[0])

    assert "streamlit" not in modul_diimpor


def test_muat_matriks_perbandingan_terima_utf8_bom(tmp_path: Path) -> None:
    csv_bom = tmp_path / "ahp_pairwise_bom.csv"
    csv_bom.write_text(
        CSV_PERBANDINGAN_BAWAAN.read_text(encoding="utf-8"),
        encoding="utf-8-sig",
    )

    matriks_dimuat = muat_matriks_perbandingan(csv_bom)
    assert np.array_equal(matriks_dimuat, muat_matriks_perbandingan(CSV_PERBANDINGAN_BAWAAN))
