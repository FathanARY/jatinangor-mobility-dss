import numpy as np
import pytest

from prototype import ahp, scenarios

BOBOT_DASAR_TAMPIL = [0.1837, 0.1045, 0.1837, 0.3031, 0.1045, 0.0602, 0.0602]


@pytest.fixture(scope="module")
def bobot_dasar():
    return np.asarray(ahp.hitung_ahp().bobot, dtype=float)


def test_konstanta_skenario_sesuai_acuan():
    assert scenarios.ID_SKENARIO == ("S0", "S1", "S2", "S3")
    assert scenarios.LABEL_SKENARIO["S0"] == "S0 · Dasar"
    assert set(scenarios.LABEL_SKENARIO) == set(scenarios.ID_SKENARIO)


def test_s0_sesuai_bobot_dasar(bobot_dasar):
    bobot = scenarios.bobot_aktif("S0", bobot_dasar)
    assert np.round(bobot, 4).tolist() == BOBOT_DASAR_TAMPIL


@pytest.mark.parametrize("id_skenario", scenarios.ID_SKENARIO)
def test_jumlah_bobot_adalah_satu(bobot_dasar, id_skenario):
    bobot = scenarios.bobot_aktif(id_skenario, bobot_dasar)
    assert bobot.shape == (7,)
    assert bobot.sum() == pytest.approx(1.0, abs=1e-12)


@pytest.mark.parametrize("id_skenario", ["S1", "S2", "S3"])
def test_bobot_tetap_tepat_dan_sisa_proporsional(bobot_dasar, id_skenario):
    bobot = scenarios.bobot_aktif(id_skenario, bobot_dasar)
    tetap = scenarios.BOBOT_TETAP[id_skenario]
    indeks_per_kriteria = {kriteria: indeks for indeks, kriteria in enumerate(scenarios.ID_KRITERIA)}
    for kriteria, nilai in tetap.items():
        assert bobot[indeks_per_kriteria[kriteria]] == pytest.approx(nilai, abs=1e-15)
    sisa = [indeks for kriteria, indeks in indeks_per_kriteria.items() if kriteria not in tetap]
    assert bobot[sisa].sum() == pytest.approx(scenarios.TOTAL_SISA[id_skenario], abs=1e-12)
    assert bobot[sisa] / bobot[sisa].sum() == pytest.approx(bobot_dasar[sisa] / bobot_dasar[sisa].sum(), abs=1e-12)


def test_bobot_c1_sampai_c5_di_s1_berjumlah_070(bobot_dasar):
    assert scenarios.bobot_aktif("S1", bobot_dasar)[:5].sum() == pytest.approx(0.70, abs=1e-12)


def test_pergantian_skenario_tidak_mengubah_bobot_dasar(bobot_dasar):
    bentuk_asli = bobot_dasar.copy()
    sebelum = {skenario: scenarios.bobot_aktif(skenario, bobot_dasar) for skenario in scenarios.ID_SKENARIO}
    for skenario in ("S1", "S2", "S3", "S0", "S1"):
        scenarios.bobot_aktif(skenario, bobot_dasar)
    sesudah = {skenario: scenarios.bobot_aktif(skenario, bobot_dasar) for skenario in scenarios.ID_SKENARIO}
    for skenario in scenarios.ID_SKENARIO:
        assert np.array_equal(sebelum[skenario], sesudah[skenario])
    assert np.array_equal(bobot_dasar, bentuk_asli)
    assert np.array_equal(sebelum["S0"], bobot_dasar)


def test_s0_mengembalikan_salinan(bobot_dasar):
    bobot = scenarios.bobot_aktif("S0", bobot_dasar)
    bobot[0] = 99
    assert bobot_dasar[0] != 99


def test_skenario_menolak_id_dan_bobot_tidak_valid(bobot_dasar):
    with pytest.raises(ValueError):
        scenarios.bobot_aktif("S9", bobot_dasar)
    with pytest.raises(ValueError):
        scenarios.bobot_aktif("S1", np.ones(6))
    with pytest.raises(ValueError):
        scenarios.bobot_aktif("S1", np.array([np.nan] + [0.1] * 6))


def test_teks_tampilan_skenario():
    assert scenarios.format_cr(0.00586460) == "CR 0,0059 (aproksimasi)"
    assert "C6 = 0,25" in scenarios.catatan_skenario("S1")
    assert "0,70" in scenarios.catatan_skenario("S1")
    assert "tidak ada" in scenarios.catatan_skenario("S0")
