from __future__ import annotations

import numpy as np
import pytest

from prototype import ahp, data, ranking, scenarios
from prototype.dashboard import (
    buat_kriteria_tambahan,
    hapus_kriteria_tambahan,
    muat_data_acuan,
    perbarui_perbandingan_kriteria_tambahan,
    susun_baris_matriks_ahp,
    susun_kriteria_aktif,
    susun_ringkasan_dasbor,
)


def test_ahp_diperluas_mempertahankan_submatriks_paper_dan_nilai_kebalikan() -> None:
    matriks_dasar = ahp.muat_matriks_perbandingan()
    rasio_c8 = [1.0, 2.0, 1.0, 0.5, 2.0, 3.0, 3.0]
    rasio_c9 = [0.5, 1.0, 0.5, 1.0 / 3.0, 1.0, 2.0, 2.0, 0.5]

    matriks_8 = ahp.perluas_matriks_perbandingan(matriks_dasar, [rasio_c8])
    assert matriks_8.shape == (8, 8)
    assert np.array_equal(matriks_8[:7, :7], matriks_dasar)
    assert matriks_8[1, 3] == 0.333
    assert matriks_8[7, 7] == 1.0
    np.testing.assert_allclose(matriks_8[7, :7] * matriks_8[:7, 7], np.ones(7), atol=1e-15)

    hasil_8 = ahp.hitung_ahp_dinamis(matriks_8, (*ahp.ID_KRITERIA, "C8"))
    assert hasil_8.bobot.shape == (8,)
    assert hasil_8.bobot.sum() == pytest.approx(1.0, abs=1e-12)
    assert ahp.ambil_indeks_acak(8) == 1.41
    assert hasil_8.cr < 0.10

    matriks_9 = ahp.perluas_matriks_perbandingan(matriks_dasar, [rasio_c8, rasio_c9])
    assert matriks_9.shape == (9, 9)
    hasil_9 = ahp.hitung_ahp_dinamis(matriks_9, (*ahp.ID_KRITERIA, "C8", "C9"))
    assert hasil_9.bobot.shape == (9,)
    assert hasil_9.bobot.sum() == pytest.approx(1.0, abs=1e-12)
    assert ahp.ambil_indeks_acak(9) == 1.45


def test_ahp_diperluas_mendeteksi_matriks_tidak_konsisten() -> None:
    matriks_dasar = ahp.muat_matriks_perbandingan()
    rasio_c8_tidak_konsisten = [1.0, 1.0, 1.0, 9.0, 1.0, 1.0 / 9.0, 1.0]
    matriks_8 = ahp.perluas_matriks_perbandingan(matriks_dasar, [rasio_c8_tidak_konsisten])
    hasil = ahp.hitung_ahp_dinamis(matriks_8, (*ahp.ID_KRITERIA, "C8"))
    assert hasil.cr >= 0.10


def test_skenario_menjaga_bobot_tetap_dan_menskala_kriteria_tambahan() -> None:
    matriks_dasar = ahp.muat_matriks_perbandingan()
    matriks_9 = ahp.perluas_matriks_perbandingan(
        matriks_dasar,
        [
            [1.0] * 7,
            [2.0] * 8,
        ],
    )
    id_kriteria_9 = (*ahp.ID_KRITERIA, "C8", "C9")
    bobot_dasar_9 = ahp.hitung_ahp_dinamis(matriks_9, id_kriteria_9).bobot

    for id_skenario in ("S0", "S1", "S2", "S3"):
        bobot = scenarios.bobot_aktif(id_skenario, bobot_dasar_9, id_kriteria=id_kriteria_9)
        assert bobot.shape == (9,)
        assert bobot.sum() == pytest.approx(1.0, abs=1e-12)
        if id_skenario == "S0":
            assert np.array_equal(bobot, bobot_dasar_9)
        else:
            tetap = scenarios.BOBOT_TETAP[id_skenario]
            for id_kriteria, nilai_tetap in tetap.items():
                indeks = id_kriteria_9.index(id_kriteria)
                assert bobot[indeks] == pytest.approx(nilai_tetap, abs=1e-15)
            indeks_sisa = [
                indeks
                for indeks, id_kriteria in enumerate(id_kriteria_9)
                if id_kriteria not in tetap
            ]
            assert bobot[indeks_sisa].sum() == pytest.approx(
                scenarios.TOTAL_SISA[id_skenario], abs=1e-12
            )
            np.testing.assert_allclose(
                bobot[indeks_sisa] / bobot[indeks_sisa].sum(),
                bobot_dasar_9[indeks_sisa] / bobot_dasar_9[indeks_sisa].sum(),
                atol=1e-12,
            )

    catatan_s1 = scenarios.catatan_skenario("S1", id_kriteria=id_kriteria_9)
    assert "C8" in catatan_s1 and "C9" in catatan_s1 and "0,70" in catatan_s1


def test_perbarui_sel_pada_matriks_9_kriteria_cocok_dengan_skenario() -> None:
    matriks_dasar = ahp.muat_matriks_perbandingan()
    matriks_9 = ahp.perluas_matriks_perbandingan(matriks_dasar, [[1.0] * 7, [2.0] * 8])
    id_kriteria_9 = (*ahp.ID_KRITERIA, "C8", "C9")
    hasil_sebelum = ahp.hitung_ahp_dinamis(matriks_9, id_kriteria_9)

    matriks_diubah = ahp.perbarui_sel_perbandingan(matriks_9, "C8", "C4", 3.0)

    assert matriks_diubah.shape == (9, 9)
    assert matriks_diubah[7, 3] == 3.0
    assert matriks_diubah[3, 7] == pytest.approx(1.0 / 3.0, abs=1e-15)
    assert np.array_equal(matriks_diubah[:7, :7], matriks_dasar)
    assert np.array_equal(np.diag(matriks_diubah), np.ones(9))
    assert matriks_9[7, 3] == 1.0

    hasil = ahp.hitung_ahp_dinamis(matriks_diubah, id_kriteria_9)
    assert hasil.bobot.sum() == pytest.approx(1.0, abs=1e-12)
    assert not np.array_equal(hasil.bobot, hasil_sebelum.bobot)
    assert hasil.cr != hasil_sebelum.cr

    for id_skenario in scenarios.ID_SKENARIO:
        bobot = scenarios.bobot_aktif(id_skenario, hasil.bobot, id_kriteria=id_kriteria_9)
        assert bobot.shape == (9,)
        assert bobot.sum() == pytest.approx(1.0, abs=1e-12)


def test_perbarui_sel_pada_batas_15_kriteria_cocok_dengan_skenario() -> None:
    matriks_dasar = ahp.muat_matriks_perbandingan()
    matriks_15 = ahp.perluas_matriks_perbandingan(
        matriks_dasar, [[1.0] * ukuran for ukuran in range(7, 15)]
    )
    id_kriteria_15 = tuple(f"C{nomor}" for nomor in range(1, 16))

    matriks_diubah = ahp.perbarui_sel_perbandingan(matriks_15, "C15", "C1", 2.0)
    hasil = ahp.hitung_ahp_dinamis(matriks_diubah, id_kriteria_15)

    assert matriks_diubah.shape == (15, 15)
    assert matriks_diubah[14, 0] == 2.0
    assert matriks_diubah[0, 14] == 0.5
    assert hasil.bobot.shape == (15,)
    assert hasil.bobot.sum() == pytest.approx(1.0, abs=1e-12)
    assert ahp.ambil_indeks_acak(15) == 1.59

    for id_skenario in ("S1", "S2", "S3"):
        bobot = scenarios.bobot_aktif(id_skenario, hasil.bobot, id_kriteria=id_kriteria_15)
        assert bobot.sum() == pytest.approx(1.0, abs=1e-12)
        for id_kriteria, nilai_tetap in scenarios.BOBOT_TETAP[id_skenario].items():
            assert bobot[id_kriteria_15.index(id_kriteria)] == pytest.approx(nilai_tetap, abs=1e-15)


def test_kriteria_tambahan_menolak_biaya_dengan_rentang_nol_sampai_100() -> None:
    spesifikasi, pesan_kesalahan = buat_kriteria_tambahan(
        id_kriteria="C8",
        nama="Emisi karbon",
        satuan="indeks 0–100",
        arah="cost",
        jenis_aturan="range_0_100",
        nilai_awal=[10.0, 20.0, 30.0, 40.0, 50.0],
        rasio_terhadap_kriteria_sebelumnya={id_kriteria: 1.0 for id_kriteria in data.ID_KRITERIA},
        id_kriteria_sebelumnya=data.ID_KRITERIA,
    )
    assert spesifikasi is None
    assert any("cost" in pesan.lower() and "0–100" in pesan for pesan in pesan_kesalahan)


def test_validasi_melaporkan_sel_tambahan_salah_dan_kolom_manfaat_nol() -> None:
    matriks_paper = data.muat_kinerja()
    id_kriteria_8 = (*data.ID_KRITERIA, "C8")

    matriks_1_5 = np.hstack([matriks_paper, np.array([[3.0], [6.5], [2.0], [4.0], [5.0]])])
    pesan_kesalahan = data.validasi_kinerja(
        matriks_1_5,
        id_kriteria=id_kriteria_8,
        aturan_kustom={"C8": data.ambil_spesifikasi_aturan("range_1_5")},
    )
    assert pesan_kesalahan == ["A2, C8 harus di antara 1 dan 5 (diterima 6.5)."]

    matriks_nol = np.hstack([matriks_paper, np.zeros((5, 1))])
    pesan_nilai_nol = data.validasi_kinerja(
        matriks_nol,
        id_kriteria=id_kriteria_8,
        aturan_kustom={"C8": data.ambil_spesifikasi_aturan("range_0_100")},
        kolom_wajib_positif=("C8",),
    )
    assert pesan_nilai_nol == ["C8 harus memiliki minimal satu nilai positif."]


def test_peringkat_5x8_sesuai_perhitungan_manual() -> None:
    matriks_paper = data.muat_kinerja()
    kolom_tambahan = np.array([[4.0], [2.0], [3.0], [5.0], [1.0]], dtype=float)
    matriks_8 = np.hstack([matriks_paper, kolom_tambahan])
    penanda_8 = np.append(data.muat_penanda_manfaat(), True)
    bobot_8 = np.full(8, 1.0 / 8.0, dtype=float)

    skor_topsis = ranking.skor_topsis(matriks_8, bobot_8, penanda_8)
    skor_saw = ranking.skor_saw(
        matriks_8, bobot_8, penanda_8, id_kriteria=(*data.ID_KRITERIA, "C8")
    )

    topsis_ternormalisasi = matriks_8 / np.linalg.norm(matriks_8, axis=0)
    topsis_tertimbang = topsis_ternormalisasi * bobot_8
    ideal_positif = np.where(penanda_8, topsis_tertimbang.max(axis=0), topsis_tertimbang.min(axis=0))
    ideal_negatif = np.where(penanda_8, topsis_tertimbang.min(axis=0), topsis_tertimbang.max(axis=0))
    jarak_positif = np.linalg.norm(topsis_tertimbang - ideal_positif, axis=1)
    jarak_negatif = np.linalg.norm(topsis_tertimbang - ideal_negatif, axis=1)
    acuan_topsis = jarak_negatif / (jarak_positif + jarak_negatif)

    saw_ternormalisasi = np.empty_like(matriks_8)
    for indeks_kolom in range(8):
        kolom = matriks_8[:, indeks_kolom]
        if penanda_8[indeks_kolom]:
            saw_ternormalisasi[:, indeks_kolom] = kolom / kolom.max()
        else:
            saw_ternormalisasi[:, indeks_kolom] = kolom.min() / kolom
    acuan_saw = saw_ternormalisasi @ bobot_8

    np.testing.assert_allclose(skor_topsis, acuan_topsis, rtol=0.0, atol=1e-14)
    np.testing.assert_allclose(skor_saw, acuan_saw, rtol=0.0, atol=1e-14)


def test_kriteria_tambahan_bisa_mengubah_pemenang_dan_peta() -> None:
    alternatif, kriteria_dasar, _, matriks_paper = muat_data_acuan()

    spesifikasi_c8, pesan_kesalahan = buat_kriteria_tambahan(
        id_kriteria="C8",
        nama="Kapasitas integrasi parkir komunal",
        satuan="skor 1–5",
        arah="benefit",
        jenis_aturan="range_1_5",
        nilai_awal=[1.0, 1.0, 1.0, 5.0, 1.0],
        rasio_terhadap_kriteria_sebelumnya={id_kriteria: 9.0 for id_kriteria in data.ID_KRITERIA},
        id_kriteria_sebelumnya=data.ID_KRITERIA,
    )
    assert pesan_kesalahan == [] and spesifikasi_c8 is not None

    konteks = susun_kriteria_aktif(kriteria_dasar, matriks_paper, [spesifikasi_c8])
    assert konteks.id_kriteria == (*data.ID_KRITERIA, "C8")
    assert konteks.matriks_bawaan.shape == (5, 8)
    assert konteks.matriks_perbandingan.shape == (8, 8)
    assert len(susun_baris_matriks_ahp(konteks.matriks_perbandingan, konteks.id_kriteria)) == 8

    ringkasan = susun_ringkasan_dasbor(
        konteks.matriks_bawaan,
        "S0",
        konteks.penanda_manfaat,
        matriks_paper=matriks_paper,
        id_kriteria=konteks.id_kriteria,
        aturan_tambahan=konteks.aturan_tambahan,
        kolom_wajib_positif=konteks.kolom_wajib_positif,
        matriks_perbandingan=konteks.matriks_perbandingan,
        jumlah_kriteria_tambahan=konteks.jumlah_tambahan,
        alternatif=alternatif,
    )
    assert ringkasan.kesalahan_validasi == []
    assert ringkasan.matriks_diubah is True
    assert ringkasan.ri_ahp == 1.41
    assert ringkasan.bobot_aktif.shape == (8,)
    assert ringkasan.bobot_aktif.sum() == pytest.approx(1.0, abs=1e-12)
    assert ringkasan.bobot_aktif[7] > 0.40
    assert ringkasan.topsis is not None
    assert ringkasan.topsis.id_pemenang == ("A4",)
    assert ringkasan.peta is not None
    assert ringkasan.peta.alternatif_rekomendasi == ("A4",)
    assert ringkasan.peta.id_simpul_aktif == (
        "N2",
        "N3",
        "N5",
        "N7",
        "N8",
        "N9",
        "N10",
        "N11",
        "N12",
    )

    daftar_baru = perbarui_perbandingan_kriteria_tambahan([spesifikasi_c8], "C8", {"C1": 0.5})
    assert daftar_baru[0].rasio_terhadap_kriteria_sebelumnya["C1"] == 0.5
    setelah_dihapus = hapus_kriteria_tambahan(daftar_baru, "C8")
    assert setelah_dihapus == []