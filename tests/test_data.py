from __future__ import annotations

import ast
import sys
import warnings
from pathlib import Path

import numpy as np
import pytest

from prototype.data import (
    ID_ALTERNATIF,
    ID_KRITERIA,
    ID_SIMPUL,
    KOLOM_KONDISI_SIMPUL,
    CSV_KINERJA_BAWAAN,
    buat_penanda_manfaat,
    muat_alternatif,
    muat_penanda_manfaat,
    muat_kriteria,
    muat_kinerja,
    muat_kondisi_simpul,
    reset_kinerja,
    reset_kondisi_simpul,
    validasi_kinerja,
    validasi_kondisi_simpul,
)

KINERJA_PAPER = np.array(
    [
        [68.5, 185.0, 52.0, 3.2, 65.0, 2.0, 4.0],
        [78.0, 210.0, 88.0, 1.8, 45.0, 3.0, 4.0],
        [52.4, 120.0, 48.0, 3.5, 50.0, 3.0, 3.0],
        [62.0, 160.0, 60.0, 2.4, 85.0, 4.0, 2.0],
        [44.8, 95.0, 92.0, 1.2, 90.0, 5.0, 5.0],
    ]
)


def test_konstanta_menjaga_urutan_paper() -> None:
    assert ID_ALTERNATIF == ("A1", "A2", "A3", "A4", "A5")
    assert ID_KRITERIA == ("C1", "C2", "C3", "C4", "C5", "C6", "C7")


def test_muat_kinerja_mengembalikan_matriks_paper() -> None:
    matriks = muat_kinerja()

    assert isinstance(matriks, np.ndarray)
    assert matriks.shape == (5, 7)
    assert matriks.dtype == float
    assert np.array_equal(matriks, KINERJA_PAPER)


def test_muat_kinerja_menolak_baris_salah_urutan(tmp_path: Path) -> None:
    urutan_acak = tmp_path / "performance.csv"
    urutan_acak.write_text(
        "alternative,C1,C2,C3,C4,C5,C6,C7\n"
        "A5,44.8,95.0,92.0,1.2,90.0,5.0,5.0\n"
        "A2,78.0,210.0,88.0,1.8,45.0,3.0,4.0\n"
        "A1,68.5,185.0,52.0,3.2,65.0,2.0,4.0\n"
        "A3,52.4,120.0,48.0,3.5,50.0,3.0,3.0\n"
        "A4,62.0,160.0,60.0,2.4,85.0,4.0,2.0\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="Urutan ID salah pada baris 2"):
        muat_kinerja(urutan_acak)


def test_muat_kriteria_memberi_nama_satuan_dan_arah() -> None:
    kriteria = muat_kriteria()

    assert [entri["criterion"] for entri in kriteria] == list(ID_KRITERIA)
    assert kriteria[0]["name"] == "Rata-rata tundaan"
    assert kriteria[0]["unit"] == "detik/kendaraan"
    assert kriteria[2]["unit"] == "indeks 0–100"
    assert kriteria[3]["direction"] == "cost"
    assert kriteria[6]["direction"] == "benefit"


def test_nama_kriteria_sama_persis_dengan_paper() -> None:
    nama_di_paper = {
        "C1": "Rata-rata tundaan",
        "C2": "Antrean maksimum",
        "C3": "Kelayakan berjalan kaki",
        "C4": "Risiko konflik penyeberangan",
        "C5": "Akses/keterandalan feeder",
        "C6": "Beban biaya CAPEX–OPEX",
        "C7": "Keselarasan antar-lembaga",
    }

    kriteria = muat_kriteria()

    assert {entri["criterion"]: entri["name"] for entri in kriteria} == nama_di_paper


def test_penanda_manfaat_berasal_dari_csv_kriteria() -> None:
    penanda = muat_penanda_manfaat()

    assert penanda.dtype == bool
    assert penanda.shape == (7,)
    assert penanda.tolist() == [False, False, True, False, True, False, True]


def test_penanda_manfaat_mengikuti_perubahan_arah(tmp_path: Path) -> None:
    csv_arah_baru = tmp_path / "criteria.csv"
    baris = [
        "criterion,name,unit,direction",
        "C1,Rata-rata tundaan,detik/kendaraan,benefit",
        "C2,Antrean maksimum,meter,cost",
        "C3,Kelayakan berjalan kaki,indeks 0–100,cost",
        "C4,Risiko konflik penyeberangan,skor 1–5,cost",
        "C5,Akses/keterandalan feeder,indeks 0–100,benefit",
        "C6,Beban biaya CAPEX–OPEX,skor 1–5,cost",
        "C7,Keselarasan antar-lembaga,skor 1–5,benefit",
    ]
    csv_arah_baru.write_text("\n".join(baris) + "\n", encoding="utf-8")

    penanda = muat_penanda_manfaat(csv_arah_baru)

    assert penanda.tolist() == [True, False, False, False, True, False, True]


def test_muat_alternatif_mendeskripsikan_lima_paket() -> None:
    alternatif = muat_alternatif()

    assert [entri["alternative"] for entri in alternatif] == list(ID_ALTERNATIF)
    assert alternatif[1]["name"] == "Trotoar dan penyeberangan inklusif"
    assert alternatif[4]["name"] == "Paket terpadu"
    assert all(entri["description"] for entri in alternatif)


def test_pembaca_menolak_csv_tidak_valid(tmp_path: Path) -> None:
    kolom_hilang = tmp_path / "criteria.csv"
    kolom_hilang.write_text(
        "criterion,name,unit\nC1,Rata-rata tundaan,detik/kendaraan\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="direction"):
        muat_kriteria(kolom_hilang)

    arah_tidak_dikenal = tmp_path / "bad_direction.csv"
    arah_tidak_dikenal.write_text(
        "criterion,name,unit,direction\n"
        "C1,Rata-rata tundaan,detik/kendaraan,tinggi\n"
        "C2,Antrean maksimum,meter,cost\n"
        "C3,Kelayakan berjalan kaki,indeks 0-100,benefit\n"
        "C4,Risiko konflik penyeberangan,skor 1-5,cost\n"
        "C5,Akses/keterandalan feeder,indeks 0-100,benefit\n"
        "C6,Beban biaya CAPEX-OPEX,skor 1-5,cost\n"
        "C7,Keselarasan antar-lembaga,skor 1-5,benefit\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="benefit"):
        muat_kriteria(arah_tidak_dikenal)

    csv_kosong = tmp_path / "empty.csv"
    csv_kosong.write_text("criterion,name,unit,direction\n", encoding="utf-8")
    with pytest.raises(ValueError, match="tidak berisi"):
        muat_kriteria(csv_kosong)

    with pytest.raises(FileNotFoundError):
        muat_kriteria(tmp_path / "does-not-exist.csv")

    kinerja_sebagian = tmp_path / "performance.csv"
    kinerja_sebagian.write_text(
        "alternative,C1,C2,C3,C4,C5,C6,C7\nA1,68.5,185.0,52.0,3.2,65.0,2.0,4.0\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="harus 5"):
        muat_kinerja(kinerja_sebagian)


def test_modul_tidak_mengimpor_streamlit() -> None:
    assert "streamlit" not in sys.modules

    kode_data = Path(__file__).resolve().parents[1] / "prototype" / "data.py"
    pohon_sintaks = ast.parse(kode_data.read_text(encoding="utf-8"))
    modul_diimpor: set[str] = set()
    for simpul in ast.walk(pohon_sintaks):
        if isinstance(simpul, ast.Import):
            modul_diimpor.update(alias_impor.name.split(".")[0] for alias_impor in simpul.names)
        elif isinstance(simpul, ast.ImportFrom) and simpul.module:
            modul_diimpor.add(simpul.module.split(".")[0])

    assert "streamlit" not in modul_diimpor


def test_penanda_manfaat_menolak_jumlah_kriteria_salah() -> None:
    with pytest.raises(ValueError, match="7"):
        buat_penanda_manfaat([{"criterion": "C1", "direction": "cost"}])


def test_matriks_paper_valid() -> None:
    assert validasi_kinerja(muat_kinerja()) == []


def test_validasi_menyebut_sel_yang_salah() -> None:
    matriks = muat_kinerja()
    matriks[1, 3] = 7.0

    pesan_kesalahan = validasi_kinerja(matriks)

    assert pesan_kesalahan == ["A2, C4 harus di antara 1 dan 5 (diterima 7)."]


def test_validasi_menerima_pecahan_dalam_rentang() -> None:
    matriks = muat_kinerja()
    matriks[0, 3] = 2.5
    matriks[0, 5] = 1.25

    assert validasi_kinerja(matriks) == []


def test_validasi_menolak_antrean_dan_tundaan_nol_atau_negatif() -> None:
    matriks = muat_kinerja()
    matriks[1, 0] = 0.0
    matriks[2, 1] = -5.0

    pesan_kesalahan = validasi_kinerja(matriks)

    assert "A2, C1 harus lebih besar dari 0 (diterima 0)." in pesan_kesalahan
    assert "A3, C2 harus lebih besar dari 0 (diterima -5)." in pesan_kesalahan


def test_validasi_menegakkan_rentang_indeks_c3_dan_c5() -> None:
    matriks = muat_kinerja()
    matriks[0, 2] = 150.0
    matriks[4, 4] = -1.0

    pesan_kesalahan = validasi_kinerja(matriks)

    assert "A1, C3 harus di antara 0 dan 100 (diterima 150)." in pesan_kesalahan
    assert "A5, C5 harus di antara 0 dan 100 (diterima -1)." in pesan_kesalahan


def test_validasi_mewajibkan_nilai_positif_untuk_penyebut_saw() -> None:
    matriks = muat_kinerja()
    matriks[:, 2] = 0.0

    pesan_kesalahan = validasi_kinerja(matriks)

    assert pesan_kesalahan == ["C3 harus memiliki minimal satu nilai positif."]


def test_validasi_mewajibkan_nilai_positif_di_c5() -> None:
    matriks = muat_kinerja()
    matriks[:, 4] = 0.0

    pesan_kesalahan = validasi_kinerja(matriks)

    assert pesan_kesalahan == ["C5 harus memiliki minimal satu nilai positif."]


def test_validasi_menerima_nilai_batas() -> None:
    matriks = muat_kinerja()
    matriks[0, 2] = 0.0
    matriks[0, 4] = 0.0
    matriks[1, 3] = 1.0
    matriks[2, 3] = 5.0
    matriks[3, 5] = 1.0
    matriks[4, 5] = 5.0
    matriks[0, 6] = 1.0
    matriks[1, 6] = 5.0

    assert validasi_kinerja(matriks) == []


def test_validasi_memberi_pesan_untuk_turunan_ndarray() -> None:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", PendingDeprecationWarning)
        matriks = np.matrix(muat_kinerja())

    assert validasi_kinerja(matriks) == []


def test_validasi_memberi_pesan_untuk_masukan_bukan_matriks() -> None:
    masukan_tidak_valid: list[object] = [
        None,
        {"a": [1] * 7},
        np.float64(5.0),
        [[1, 2, 3], [4, 5], [6, 7, 8]],
        (nilai for nilai in range(35)),
        ["a"] * 35,
    ]

    for nilai in masukan_tidak_valid:
        hasil = validasi_kinerja(nilai)
        assert isinstance(hasil, list)
        assert hasil != [], f"input {type(nilai).__name__} seharusnya dilaporkan tidak valid"
        assert all(isinstance(pesan, str) for pesan in hasil)


def test_validasi_menerima_bentuk_setara_matriks_paper() -> None:
    matriks_paper = muat_kinerja()
    bentuk_setara: list[object] = [
        np.ma.masked_array(matriks_paper.copy()),
        np.array(matriks_paper, dtype=object).astype(str),
        matriks_paper.astype(int),
    ]

    for nilai in bentuk_setara:
        assert validasi_kinerja(nilai) == []


def test_validasi_melaporkan_none_sebagai_sel_kosong() -> None:
    matriks = np.array(muat_kinerja(), dtype=object)
    matriks[0, 2] = None

    pesan_kesalahan = validasi_kinerja(matriks)

    assert pesan_kesalahan == ["A1, C3 harus berupa angka hingga."]


def test_validasi_melaporkan_rentang_dan_penyebut_nol() -> None:
    matriks = muat_kinerja()
    matriks[:, 2] = -5.0

    pesan_kesalahan = validasi_kinerja(matriks)

    assert len(pesan_kesalahan) == 6
    assert "A1, C3 harus di antara 0 dan 100 (diterima -5)." in pesan_kesalahan
    assert "C3 harus memiliki minimal satu nilai positif." in pesan_kesalahan


def test_validasi_menolak_bilangan_kompleks() -> None:
    matriks = muat_kinerja().astype(complex)
    matriks[0, 0] = 1 + 2j

    pesan_kesalahan = validasi_kinerja(matriks)

    assert pesan_kesalahan == [
        "Matriks kinerja harus berisi angka nyata, bukan bilangan kompleks."
    ]


def test_validasi_melaporkan_semua_sel_di_luar_rentang() -> None:
    matriks = muat_kinerja()
    matriks[0, 3] = 9.0
    matriks[2, 5] = 0.5

    pesan_kesalahan = validasi_kinerja(matriks)

    assert len(pesan_kesalahan) == 2
    assert "A1, C4 harus di antara 1 dan 5 (diterima 9)." in pesan_kesalahan
    assert "A3, C6 harus di antara 1 dan 5 (diterima 0.5)." in pesan_kesalahan


def test_validasi_menolak_nol_pada_kriteria_manfaat_rentang_1_5() -> None:
    matriks = muat_kinerja()
    matriks[0, 6] = 0.0

    pesan_kesalahan = validasi_kinerja(matriks)

    assert pesan_kesalahan == ["A1, C7 harus di antara 1 dan 5 (diterima 0)."]


def test_validasi_menolak_sel_nan_dan_tak_hingga() -> None:
    matriks = muat_kinerja()
    matriks[2, 4] = np.nan
    matriks[3, 1] = np.inf

    pesan_kesalahan = validasi_kinerja(matriks)

    assert "A3, C5 harus berupa angka hingga." in pesan_kesalahan
    assert "A4, C2 harus berupa angka hingga." in pesan_kesalahan


def test_validasi_menolak_bentuk_salah_dan_masukan_bukan_angka() -> None:
    assert validasi_kinerja(np.ones((4, 7))) == [
        "Matriks kinerja harus berukuran 5x7, diterima 4x7."
    ]
    assert validasi_kinerja(np.ones(5)) == [
        "Matriks kinerja harus berukuran 5x7."
    ]

    dengan_teks = [["a"] * 7 for _ in range(5)]
    assert validasi_kinerja(dengan_teks) == [
        "Matriks kinerja harus berukuran 5x7 dengan angka nyata pada setiap sel."
    ]


def test_validasi_menerima_daftar_biasa() -> None:
    assert validasi_kinerja(muat_kinerja().tolist()) == []


def test_reset_kinerja_memulihkan_matriks_paper() -> None:
    matriks = reset_kinerja()

    assert np.array_equal(matriks, KINERJA_PAPER)


def test_reset_kinerja_mengembalikan_salinan_terpisah() -> None:
    pertama = reset_kinerja()
    pertama[0, 0] = 999.0

    kedua = reset_kinerja()

    assert kedua[0, 0] == 68.5
    assert np.array_equal(kedua, KINERJA_PAPER)


def test_pembaca_menerima_utf8_dengan_bom(tmp_path: Path) -> None:
    berkas_bom = tmp_path / "performance.csv"
    isi = CSV_KINERJA_BAWAAN.read_bytes()
    berkas_bom.write_bytes(b"\xef\xbb\xbf" + isi)

    assert np.array_equal(muat_kinerja(berkas_bom), KINERJA_PAPER)


def test_pembaca_melaporkan_baris_pertama_yang_menyimpang(tmp_path: Path) -> None:
    tertukar = tmp_path / "performance.csv"
    tertukar.write_text(
        "alternative,C1,C2,C3,C4,C5,C6,C7\n"
        "A1,68.5,185.0,52.0,3.2,65.0,2.0,4.0\n"
        "A3,52.4,120.0,48.0,3.5,50.0,3.0,3.0\n"
        "A2,78.0,210.0,88.0,1.8,45.0,3.0,4.0\n"
        "A4,62.0,160.0,60.0,2.4,85.0,4.0,2.0\n"
        "A5,44.8,95.0,92.0,1.2,90.0,5.0,5.0\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="baris 3"):
        muat_kinerja(tertukar)


def test_pembaca_menolak_id_alternatif_duplikat(tmp_path: Path) -> None:
    id_duplikat = tmp_path / "performance.csv"
    id_duplikat.write_text(
        "alternative,C1,C2,C3,C4,C5,C6,C7\n"
        "A1,68.5,185.0,52.0,3.2,65.0,2.0,4.0\n"
        "A1,78.0,210.0,88.0,1.8,45.0,3.0,4.0\n"
        "A3,52.4,120.0,48.0,3.5,50.0,3.0,3.0\n"
        "A4,62.0,160.0,60.0,2.4,85.0,4.0,2.0\n"
        "A5,44.8,95.0,92.0,1.2,90.0,5.0,5.0\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="duplikat"):
        muat_kinerja(id_duplikat)


def test_pembaca_menolak_id_alternatif_terakhir_yang_salah(tmp_path: Path) -> None:
    baris_terakhir_salah = tmp_path / "performance.csv"
    baris_terakhir_salah.write_text(
        "alternative,C1,C2,C3,C4,C5,C6,C7\n"
        "A1,68.5,185.0,52.0,3.2,65.0,2.0,4.0\n"
        "A2,78.0,210.0,88.0,1.8,45.0,3.0,4.0\n"
        "A3,52.4,120.0,48.0,3.5,50.0,3.0,3.0\n"
        "A4,62.0,160.0,60.0,2.4,85.0,4.0,2.0\n"
        "A6,44.8,95.0,92.0,1.2,90.0,5.0,5.0\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="baris 6"):
        muat_kinerja(baris_terakhir_salah)


def test_pembaca_menolak_kolom_kinerja_yang_hilang(tmp_path: Path) -> None:
    terpotong = tmp_path / "performance.csv"
    terpotong.write_text(
        "alternative,C1,C2,C3,C4,C5,C7\n"
        "A1,68.5,185.0,52.0,3.2,65.0,4.0\n"
        "A2,78.0,210.0,88.0,1.8,45.0,4.0\n"
        "A3,52.4,120.0,48.0,3.5,50.0,3.0\n"
        "A4,62.0,160.0,60.0,2.4,85.0,2.0\n"
        "A5,44.8,95.0,92.0,1.2,90.0,5.0\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="C6"):
        muat_kinerja(terpotong)


def test_penanda_manfaat_menolak_arah_tidak_dikenal() -> None:
    kriteria = [
        {"criterion": f"C{indeks}", "direction": "mx"} for indeks in range(1, 8)
    ]

    with pytest.raises(ValueError, match="benefit"):
        buat_penanda_manfaat(kriteria)


def test_penanda_manfaat_menolak_kunci_arah_yang_hilang() -> None:
    kriteria = [{"criterion": f"C{indeks}"} for indeks in range(1, 8)]

    with pytest.raises(ValueError, match="direction"):
        buat_penanda_manfaat(kriteria)


def test_validasi_kembalikan_pesan_untuk_integer_overflow() -> None:
    matriks_besar = [[10**400] * 7 for _ in range(5)]

    kesalahan = validasi_kinerja(matriks_besar)

    assert len(kesalahan) == 1
    assert "5x7" in kesalahan[0]


def test_muat_kondisi_simpul_mengembalikan_dua_belas_titik() -> None:
    kondisi = muat_kondisi_simpul()

    assert tuple(kondisi.keys()) == ID_SIMPUL
    for id_simpul in ID_SIMPUL:
        assert tuple(kondisi[id_simpul].keys()) == KOLOM_KONDISI_SIMPUL
        for nilai in kondisi[id_simpul].values():
            assert isinstance(nilai, float)
            assert 1.0 <= nilai <= 5.0


def test_muat_kondisi_simpul_terima_utf8_bom_dan_reset(tmp_path: Path) -> None:
    berkas = tmp_path / "kondisi_bom.csv"
    baris = [
        "node_id," + ",".join(KOLOM_KONDISI_SIMPUL),
        *[f"{id_simpul},1,2.5,3,4.5,5" for id_simpul in ID_SIMPUL],
    ]
    berkas.write_text("\n".join(baris) + "\n", encoding="utf-8-sig")

    kondisi = reset_kondisi_simpul(berkas)

    assert kondisi["N1"]["congestion_score"] == 1.0
    assert kondisi["N12"]["implementation_complexity"] == 5.0


def test_muat_kondisi_simpul_menolak_urutan_salah_dan_kolom_hilang(tmp_path: Path) -> None:
    urutan_salah = tmp_path / "urutan_salah.csv"
    baris = [
        "node_id," + ",".join(KOLOM_KONDISI_SIMPUL),
        "N2,3,3,3,3,3",
        "N1,3,3,3,3,3",
        *[f"N{nomor},3,3,3,3,3" for nomor in range(3, 13)],
    ]
    urutan_salah.write_text("\n".join(baris) + "\n", encoding="utf-8")

    with pytest.raises(ValueError, match="Urutan ID salah"):
        muat_kondisi_simpul(urutan_salah)

    kolom_hilang = tmp_path / "kolom_hilang.csv"
    baris_kurang = [
        "node_id,congestion_score",
        *[f"{id_simpul},3" for id_simpul in ID_SIMPUL],
    ]
    kolom_hilang.write_text("\n".join(baris_kurang) + "\n", encoding="utf-8")

    with pytest.raises(ValueError, match="pedestrian_conflict_score"):
        muat_kondisi_simpul(kolom_hilang)


def test_validasi_kondisi_simpul_bawaan_valid_dan_menolak_hostile() -> None:
    kondisi = muat_kondisi_simpul()
    assert validasi_kondisi_simpul(kondisi) == []

    assert validasi_kondisi_simpul(["bukan", "mapping"])

    kondisi["N5"]["congestion_score"] = 5.5
    kondisi["N8"]["feeder_gap_score"] = 0.5
    kondisi["N1"]["implementation_complexity"] = float("nan")
    kondisi["N2"]["dropoff_disorder_score"] = True
    kondisi["N3"]["pedestrian_conflict_score"] = 10**400
    kondisi["N4"]["congestion_score"] = 1 + 2j

    kesalahan = validasi_kondisi_simpul(kondisi)
    teks = " | ".join(kesalahan)

    assert "N5, congestion_score" in teks
    assert "N8, feeder_gap_score" in teks
    assert "N1, implementation_complexity" in teks
    assert "N2, dropoff_disorder_score" in teks
    assert "N3, pedestrian_conflict_score" in teks
    assert "N4, congestion_score" in teks
