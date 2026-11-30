import csv
from pathlib import Path

import pandas as pd

from prototype.ahp import hitung_ahp
from prototype.ranking import skor_saw, skor_topsis, urutkan_skor
from prototype.scenarios import bobot_aktif


DIREKTORI_PROYEK = Path(__file__).resolve().parents[1]
DIREKTORI_DATA = DIREKTORI_PROYEK / "data"
CSV_PERINGKAT_ACUAN = DIREKTORI_PROYEK / "tests" / "fixtures" / "expected_rankings.csv"


def muat_masukan_proyek():
    kinerja = pd.read_csv(DIREKTORI_DATA / "performance.csv")
    kriteria = pd.read_csv(DIREKTORI_DATA / "criteria.csv")

    id_alternatif = [f"A{nomor}" for nomor in range(1, 6)]
    id_kriteria = [f"C{nomor}" for nomor in range(1, 8)]

    kinerja = kinerja.set_index("alternative").loc[id_alternatif]
    kriteria = kriteria.set_index("criterion").loc[id_kriteria]

    matriks = kinerja[id_kriteria].to_numpy(dtype=float)
    penanda_manfaat = kriteria["direction"].eq("benefit").to_numpy(dtype=bool)

    hasil_ahp = hitung_ahp(DIREKTORI_DATA / "ahp_pairwise.csv")
    return matriks, penanda_manfaat, hasil_ahp.bobot


def test_semua_skor_dan_peringkat_sesuai_acuan():
    matriks, penanda_manfaat, bobot_dasar = muat_masukan_proyek()

    with CSV_PERINGKAT_ACUAN.open(encoding="utf-8", newline="") as berkas:
        baris_acuan = list(csv.DictReader(berkas))

    assert len(baris_acuan) == 25

    for baris in baris_acuan:
        metode = baris["method"]
        skenario = baris["scenario"]
        alternatif = baris["alternative"]
        skor_acuan = float(baris["score"])
        peringkat_acuan = int(baris["rank"])

        bobot = bobot_aktif(skenario, bobot_dasar)

        if metode == "TOPSIS":
            skor = skor_topsis(matriks, bobot, penanda_manfaat)
        elif metode == "SAW":
            assert skenario == "S0"
            skor = skor_saw(matriks, bobot, penanda_manfaat)
        else:
            raise AssertionError(f"Metode tidak dikenal: {metode}")

        hasil = urutkan_skor(skor)[alternatif]

        assert round(hasil["score"], 4) == round(skor_acuan, 4)
        assert hasil["rank"] == peringkat_acuan


def test_sensitivitas_a5_c6_di_s1():
    matriks, penanda_manfaat, bobot_dasar = muat_masukan_proyek()
    matriks_edit = matriks.copy()

    matriks_edit[4, 5] = 1.0

    bobot = bobot_aktif("S1", bobot_dasar)
    hasil = urutkan_skor(skor_topsis(matriks_edit, bobot, penanda_manfaat))

    assert hasil["A5"]["score"] == 1.0
    assert hasil["A5"]["rank"] == 1
