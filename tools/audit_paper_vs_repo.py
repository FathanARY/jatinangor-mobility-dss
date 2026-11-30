from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

import numpy as np

AKAR_REPO = Path(__file__).resolve().parent.parent
DIREKTORI_DATA = AKAR_REPO / "data"

NAMA_BERKAS_PAPER = "paper-dss-jatinangor-ieee.md"

KANDIDAT_PAPER = (
    AKAR_REPO.parent / "paper-ieee" / NAMA_BERKAS_PAPER,
    AKAR_REPO.parent.parent / "paper-ieee" / NAMA_BERKAS_PAPER,
    AKAR_REPO.parent.parent.parent / "paper-ieee" / NAMA_BERKAS_PAPER,
    AKAR_REPO / "docs" / NAMA_BERKAS_PAPER,
)

JALUR_PAPER: Path = Path()

DAFTAR_GAGAL: list[str] = []
JUMLAH_CEK = 0

MATRIKS_A_PAPER = np.array(
    [
        [1, 2, 1, 0.5, 2, 3, 3],
        [0.5, 1, 0.5, 0.333, 1, 2, 2],
        [1, 2, 1, 0.5, 2, 3, 3],
        [2, 3, 2, 1, 3, 4, 4],
        [0.5, 1, 0.5, 0.333, 1, 2, 2],
        [0.333, 0.5, 0.333, 0.25, 0.5, 1, 1],
        [0.333, 0.5, 0.333, 0.25, 0.5, 1, 1],
    ],
    dtype=float,
)

MATRIKS_X_PAPER = np.array(
    [
        [68.5, 185.0, 52.0, 3.2, 65.0, 2.0, 4.0],
        [78.0, 210.0, 88.0, 1.8, 45.0, 3.0, 4.0],
        [52.4, 120.0, 48.0, 3.5, 50.0, 3.0, 3.0],
        [62.0, 160.0, 60.0, 2.4, 85.0, 4.0, 2.0],
        [44.8, 95.0, 92.0, 1.2, 90.0, 5.0, 5.0],
    ],
    dtype=float,
)

PENANDA_MANFAAT = np.array([False, False, True, False, True, False, True])

TOPSIS_S0_PAPER = {
    "A1": 0.2314,
    "A2": 0.5911,
    "A3": 0.2532,
    "A4": 0.4585,
    "A5": 0.8665,
}
PERINGKAT_TOPSIS_S0_PAPER = {"A1": 5, "A2": 2, "A3": 4, "A4": 3, "A5": 1}
SAW_S0_PAPER = {
    "A1": 0.5752,
    "A2": 0.6712,
    "A3": 0.5739,
    "A4": 0.6191,
    "A5": 0.9639,
}
PERINGKAT_SAW_S0_PAPER = {"A1": 4, "A2": 2, "A3": 5, "A4": 3, "A5": 1}

TOPSIS_PAPER = {
    "S0": {"A1": 0.2314, "A2": 0.5911, "A3": 0.2532, "A4": 0.4585, "A5": 0.8665},
    "S1": {"A1": 0.4970, "A2": 0.6138, "A3": 0.3895, "A4": 0.4140, "A5": 0.5547},
    "S2": {"A1": 0.2523, "A2": 0.4219, "A3": 0.4301, "A4": 0.4675, "A5": 0.8939},
    "S3": {"A1": 0.1896, "A2": 0.6657, "A3": 0.1946, "A4": 0.4250, "A5": 0.8976},
}
URUTAN_PAPER = {
    "S0": "A5>A2>A4>A3>A1",
    "S1": "A2>A5>A1>A4>A3",
    "S2": "A5>A4>A3>A2>A1",
    "S3": "A5>A2>A4>A3>A1",
}

BOBOT_PAPER = np.array(
    [0.1837, 0.1045, 0.1837, 0.3031, 0.1045, 0.0602, 0.0602], dtype=float
)

ID_ALTERNATIF = ["A1", "A2", "A3", "A4", "A5"]
URUTAN_ALTERNATIF = ("A1", "A2", "A3", "A4", "A5")
URUTAN_KRITERIA = ("C1", "C2", "C3", "C4", "C5", "C6", "C7")

TARGET_JUMLAH_CEK = 154


def cari_jalur_paper(jalur_eksplisit: str | None = None) -> Path:
    if jalur_eksplisit:
        jalur = Path(jalur_eksplisit).expanduser().resolve()
        if not jalur.is_file():
            raise SystemExit(f"Paper tidak ditemukan di path yang diberikan: {jalur}")
        return jalur

    for kandidat in KANDIDAT_PAPER:
        if kandidat.is_file():
            return kandidat.resolve()

    daftar_dicoba = "\n".join(f"  - {kandidat}" for kandidat in KANDIDAT_PAPER)
    raise SystemExit(
        "Paper UTS tidak ditemukan. Skrip ini membandingkan data repo dengan "
        "naskah paper, dan naskah itu berada di luar repo.\n"
        f"Lokasi yang dicoba:\n{daftar_dicoba}\n\n"
        "Berikan path-nya secara eksplisit:\n"
        f"  python tools/audit_paper_vs_repo.py --paper /path/ke/{NAMA_BERKAS_PAPER}"
    )


def periksa(label: str, hasil, acuan, toleransi: float = 0.0) -> None:
    global JUMLAH_CEK
    JUMLAH_CEK += 1
    if isinstance(acuan, float) or isinstance(hasil, float):
        cocok = abs(float(hasil) - float(acuan)) <= toleransi
    else:
        cocok = hasil == acuan
    if not cocok:
        DAFTAR_GAGAL.append(f"{label}\n    got  = {hasil!r}\n    want = {acuan!r}")


def baca_csv(jalur: Path) -> list[dict[str, str]]:
    with jalur.open(encoding="utf-8-sig", newline="") as berkas:
        return list(csv.DictReader(berkas))


def muat_perbandingan() -> np.ndarray:
    daftar_baris = baca_csv(DIREKTORI_DATA / "ahp_pairwise.csv")
    data = []
    for baris in daftar_baris:
        data.append([float(baris[kode]) for kode in URUTAN_KRITERIA])
    return np.array(data, dtype=float)


def hitung_bobot_ahp(matriks: np.ndarray) -> np.ndarray:
    ternormalisasi = matriks / matriks.sum(axis=0)
    return ternormalisasi.mean(axis=1)


def hitung_cr_ahp(matriks: np.ndarray, bobot: np.ndarray) -> tuple[float, float, float]:
    jumlah = matriks.shape[0]
    lambda_max = float(np.mean((matriks @ bobot) / bobot))
    ci = (lambda_max - jumlah) / (jumlah - 1)
    ri = 1.32
    return lambda_max, ci, ci / ri


def muat_kinerja() -> np.ndarray:
    daftar_baris = baca_csv(DIREKTORI_DATA / "performance.csv")
    data = []
    for baris in daftar_baris:
        data.append([float(baris[kode]) for kode in URUTAN_KRITERIA])
    return np.array(data, dtype=float)


def hitung_bobot_skenario(bobot_dasar: np.ndarray, id_skenario: str) -> np.ndarray:
    bobot_tetap: dict[str, dict[int, float]] = {
        "S0": {},
        "S1": {5: 0.25, 6: 0.05},
        "S2": {0: 0.40},
        "S3": {2: 0.30, 3: 0.30},
    }
    total_sisa = {"S0": None, "S1": 0.70, "S2": 0.60, "S3": 0.40}
    if id_skenario == "S0":
        return bobot_dasar.copy()

    bobot = np.zeros(7)
    indeks_tetap = bobot_tetap[id_skenario]
    for indeks, nilai in indeks_tetap.items():
        bobot[indeks] = nilai
    indeks_bebas = [indeks for indeks in range(7) if indeks not in indeks_tetap]
    sisa = total_sisa[id_skenario]
    assert sisa is not None
    jumlah_bebas = bobot_dasar[indeks_bebas].sum()
    for indeks in indeks_bebas:
        bobot[indeks] = bobot_dasar[indeks] / jumlah_bebas * sisa
    return bobot


def hitung_topsis(
    matriks: np.ndarray, bobot: np.ndarray, manfaat: np.ndarray
) -> np.ndarray:
    ternormalisasi = matriks / np.sqrt((matriks**2).sum(axis=0))
    tertimbang = ternormalisasi * bobot
    ideal_positif = np.where(manfaat, tertimbang.max(axis=0), tertimbang.min(axis=0))
    ideal_negatif = np.where(manfaat, tertimbang.min(axis=0), tertimbang.max(axis=0))
    jarak_positif = np.sqrt(((tertimbang - ideal_positif) ** 2).sum(axis=1))
    jarak_negatif = np.sqrt(((tertimbang - ideal_negatif) ** 2).sum(axis=1))
    penyebut = jarak_positif + jarak_negatif
    hasil = np.full(len(matriks), 0.5)
    tidak_nol = penyebut != 0
    hasil[tidak_nol] = jarak_negatif[tidak_nol] / penyebut[tidak_nol]
    return hasil


def hitung_saw(
    matriks: np.ndarray, bobot: np.ndarray, manfaat: np.ndarray
) -> np.ndarray:
    ternormalisasi = np.where(
        manfaat, matriks / matriks.max(axis=0), matriks.min(axis=0) / matriks
    )
    return (ternormalisasi * bobot).sum(axis=1)


def hitung_peringkat(skor: np.ndarray, toleransi: float = 1e-12) -> list[int]:
    urutan = np.argsort(-skor)
    hasil = [0] * len(skor)
    for posisi, indeks in enumerate(urutan, start=1):
        sebelumnya = urutan[posisi - 2]
        if posisi > 1 and abs(skor[indeks] - skor[sebelumnya]) <= toleransi:
            hasil[indeks] = hasil[sebelumnya]
        else:
            hasil[indeks] = posisi
    return hasil


def _periksa_model() -> tuple[np.ndarray, np.ndarray]:
    matriks_perbandingan = muat_perbandingan()
    periksa(
        "ahp_pairwise.csv == paper persamaan A",
        matriks_perbandingan.tolist(),
        MATRIKS_A_PAPER.tolist(),
    )

    bobot = hitung_bobot_ahp(matriks_perbandingan)
    for indeks, acuan in enumerate(BOBOT_PAPER):
        periksa(
            f"bobot AHP C{indeks + 1} (4 desimal)",
            round(bobot[indeks], 4),
            acuan,
            toleransi=1e-9,
        )

    lambda_max, ci, cr = hitung_cr_ahp(matriks_perbandingan, bobot)
    periksa("lambda_max approx", round(lambda_max, 8), 7.04644765, toleransi=1e-8)
    periksa("CI approx", round(ci, 8), 0.00774128, toleransi=1e-8)
    periksa("CR approx", round(cr, 8), 0.00586460, toleransi=1e-8)

    matriks_kinerja = muat_kinerja()
    periksa(
        "performance.csv == paper Tabel IV",
        matriks_kinerja.tolist(),
        MATRIKS_X_PAPER.tolist(),
    )

    for id_skenario in ("S0", "S1", "S2", "S3"):
        bobot_aktif = hitung_bobot_skenario(bobot, id_skenario)
        periksa(
            f"{id_skenario}: jumlah bobot = 1",
            round(float(bobot_aktif.sum()), 10),
            1.0,
            toleransi=1e-9,
        )
        skor = hitung_topsis(matriks_kinerja, bobot_aktif, PENANDA_MANFAAT)
        daftar_peringkat = hitung_peringkat(skor)
        for indeks, kode_alt in enumerate(ID_ALTERNATIF):
            periksa(
                f"TOPSIS {id_skenario} {kode_alt} (4 desimal)",
                round(float(skor[indeks]), 4),
                TOPSIS_PAPER[id_skenario][kode_alt],
                toleransi=1e-9,
            )
        urutan = ">".join(ID_ALTERNATIF[indeks] for indeks in np.argsort(-skor))
        periksa(f"TOPSIS {id_skenario} urutan", urutan, URUTAN_PAPER[id_skenario])
        if id_skenario == "S0":
            for indeks, kode_alt in enumerate(ID_ALTERNATIF):
                periksa(
                    f"TOPSIS S0 rank {kode_alt}",
                    daftar_peringkat[indeks],
                    PERINGKAT_TOPSIS_S0_PAPER[kode_alt],
                )

    skor_saw = hitung_saw(matriks_kinerja, bobot, PENANDA_MANFAAT)
    peringkat_saw = hitung_peringkat(skor_saw)
    for indeks, kode_alt in enumerate(ID_ALTERNATIF):
        periksa(
            f"SAW S0 {kode_alt} (4 desimal)",
            round(float(skor_saw[indeks]), 4),
            SAW_S0_PAPER[kode_alt],
            toleransi=1e-9,
        )
        periksa(
            f"SAW S0 rank {kode_alt}",
            peringkat_saw[indeks],
            PERINGKAT_SAW_S0_PAPER[kode_alt],
        )

    return matriks_kinerja, bobot


def _periksa_acuan_dan_sensitivitas(
    matriks_kinerja: np.ndarray, bobot: np.ndarray
) -> None:
    daftar_acuan = baca_csv(AKAR_REPO / "tests" / "fixtures" / "expected_rankings.csv")
    kunci_acuan = {
        (baris["method"], baris["scenario"], baris["alternative"])
        for baris in daftar_acuan
    }
    kunci_diharapkan = {
        ("TOPSIS", id_skenario, kode_alt)
        for id_skenario in TOPSIS_PAPER
        for kode_alt in ID_ALTERNATIF
    } | {("SAW", "S0", kode_alt) for kode_alt in ID_ALTERNATIF}
    periksa("fixture: jumlah baris", len(daftar_acuan), 25)
    periksa("fixture: kunci lengkap", kunci_acuan == kunci_diharapkan, True)

    for baris in daftar_acuan:
        metode = baris["method"]
        id_skenario = baris["scenario"]
        kode_alt = baris["alternative"]
        if metode == "TOPSIS":
            periksa(
                f"fixture TOPSIS {id_skenario} {kode_alt}",
                float(baris["score"]),
                TOPSIS_PAPER[id_skenario][kode_alt],
                toleransi=1e-9,
            )
            if id_skenario == "S0":
                peringkat_acuan = PERINGKAT_TOPSIS_S0_PAPER[kode_alt]
            else:
                bobot_sken = hitung_bobot_skenario(bobot, id_skenario)
                skor_sken = hitung_topsis(matriks_kinerja, bobot_sken, PENANDA_MANFAAT)
                peringkat_acuan = hitung_peringkat(skor_sken)[ID_ALTERNATIF.index(kode_alt)]
            periksa(
                f"fixture rank TOPSIS {id_skenario} {kode_alt}",
                int(baris["rank"]),
                peringkat_acuan,
            )
        else:
            periksa(
                f"fixture SAW {id_skenario} {kode_alt}",
                float(baris["score"]),
                SAW_S0_PAPER[kode_alt],
                toleransi=1e-9,
            )
            periksa(
                f"fixture rank SAW {id_skenario} {kode_alt}",
                int(baris["rank"]),
                PERINGKAT_SAW_S0_PAPER[kode_alt],
            )

    matriks_edit = matriks_kinerja.copy()
    matriks_edit[4, 5] = 1.0
    bobot_s1 = hitung_bobot_skenario(bobot, "S1")
    skor_edit = hitung_topsis(matriks_edit, bobot_s1, PENANDA_MANFAAT)
    periksa(
        "klaim: S1 + A5/C6=1 => A5 TOPSIS 1.0000",
        round(float(skor_edit[4]), 4),
        1.0000,
        toleransi=1e-9,
    )
    periksa("klaim: S1 + A5/C6=1 => A5 rank 1", hitung_peringkat(skor_edit)[4], 1)


def _periksa_csv_dan_teks_paper() -> None:
    daftar_kriteria = baca_csv(DIREKTORI_DATA / "criteria.csv")
    arah_paper = {
        "C1": "cost",
        "C2": "cost",
        "C3": "benefit",
        "C4": "cost",
        "C5": "benefit",
        "C6": "cost",
        "C7": "benefit",
    }
    for baris in daftar_kriteria:
        periksa(
            f"arah {baris['criterion']}",
            baris["direction"],
            arah_paper[baris["criterion"]],
        )

    daftar_alternatif = baca_csv(DIREKTORI_DATA / "alternatives.csv")
    periksa("jumlah alternatif", len(daftar_alternatif), 5)
    periksa(
        "urutan alternatif",
        [baris["alternative"] for baris in daftar_alternatif],
        list(URUTAN_ALTERNATIF),
    )

    isi_paper = JALUR_PAPER.read_text(encoding="utf-8")

    periksa("jumlah baris criteria.csv", len(daftar_kriteria), 7)
    periksa("jumlah baris alternatives.csv", len(daftar_alternatif), 5)
    periksa(
        "urutan ID kriteria",
        [baris["criterion"] for baris in daftar_kriteria],
        list(URUTAN_KRITERIA),
    )
    periksa(
        "urutan ID alternatif",
        [baris["alternative"] for baris in daftar_alternatif],
        list(URUTAN_ALTERNATIF),
    )
    periksa(
        "tidak ada ID kriteria duplikat",
        len({baris["criterion"] for baris in daftar_kriteria}),
        len(daftar_kriteria),
    )
    periksa(
        "tidak ada ID alternatif duplikat",
        len({baris["alternative"] for baris in daftar_alternatif}),
        len(daftar_alternatif),
    )

    kriteria_paper = {
        "C1": ("Rata-rata tundaan", "detik/kendaraan"),
        "C2": ("Antrean maksimum", "meter"),
        "C3": ("Kelayakan berjalan kaki", "indeks 0–100"),
        "C4": ("Risiko konflik penyeberangan", "skor 1–5"),
        "C5": ("Akses/keterandalan feeder", "indeks 0–100"),
        "C6": ("Beban biaya CAPEX–OPEX", "skor 1–5"),
        "C7": ("Keselarasan antar-lembaga", "skor 1–5"),
    }
    for baris in daftar_kriteria:
        kode_kriteria = baris["criterion"]
        nama_acuan, satuan_acuan = kriteria_paper[kode_kriteria]
        periksa(f"nama {kode_kriteria} == paper Tabel III", baris["name"], nama_acuan)
        periksa(f"unit {kode_kriteria} == paper Tabel III", baris["unit"], satuan_acuan)

    alternatif_paper = {
        "A1": "Titik henti dan drop-off",
        "A2": "Trotoar dan penyeberangan inklusif",
        "A3": "Rekayasa arus dan sinyal",
        "A4": "Feeder dan parkir komunal",
        "A5": "Paket terpadu",
    }
    for baris in daftar_alternatif:
        kode_alt = baris["alternative"]
        periksa(f"nama {kode_alt} == paper Tabel II", baris["name"], alternatif_paper[kode_alt])

    for baris in daftar_alternatif:
        periksa(f"deskripsi {baris['alternative']} terisi", bool(baris["description"].strip()), True)
    periksa(
        "deskripsi tidak tertukar antar-alternatif",
        len({baris["description"] for baris in daftar_alternatif}),
        len(daftar_alternatif),
    )

    periksa(
        "paper: caption Tabel IV = matriks kinerja sintetis saja",
        "Tabel IV. Matriks kinerja sintetis" in isi_paper,
        True,
    )
    periksa(
        "paper: matriks AHP disajikan sebagai persamaan (bukan tabel)",
        "Matriks skenario AHP yang digunakan adalah" in isi_paper
        and "A=\\begin{pmatrix}" in isi_paper,
        True,
    )
    acuan_model = (AKAR_REPO / "docs" / "model-reference.md").read_text(encoding="utf-8")
    periksa(
        "model-reference tidak mengatributkan matriks AHP ke Table IV",
        "the AHP pairwise matrix and synthetic performance matrix (Table IV)"
        in acuan_model,
        False,
    )
    periksa(
        "model-reference menyebut matriks AHP sebagai persamaan IV.C",
        "unnumbered equation" in acuan_model.lower()
        or "Section IV.C" in acuan_model,
        True,
    )


def utama() -> int:
    global JUMLAH_CEK
    matriks_kinerja, bobot = _periksa_model()
    _periksa_acuan_dan_sensitivitas(matriks_kinerja, bobot)
    _periksa_csv_dan_teks_paper()

    JUMLAH_CEK += 1
    if JUMLAH_CEK != TARGET_JUMLAH_CEK:
        DAFTAR_GAGAL.append(
            "jumlah pemeriksaan tetap\n"
            f"    got  = {JUMLAH_CEK}\n"
            f"    want = {TARGET_JUMLAH_CEK}"
        )

    print(f"checks dijalankan: {JUMLAH_CEK}")
    if DAFTAR_GAGAL:
        print(f"\nMISMATCH: {len(DAFTAR_GAGAL)}\n")
        for nomor, pesan in enumerate(DAFTAR_GAGAL, 1):
            print(f"[{nomor}] {pesan}\n")
        return 1
    print("SEMUA COCOK dengan paper.")
    return 0


if __name__ == "__main__":
    pengurai = argparse.ArgumentParser(
        description="Bandingkan data/*.csv dan fixture repo dengan naskah Paper UTS."
    )
    pengurai.add_argument(
        "--paper",
        metavar="PATH",
        help=f"path ke {NAMA_BERKAS_PAPER}; kalau tidak diberikan, dicari otomatis",
    )
    argumen = pengurai.parse_args()

    JALUR_PAPER = cari_jalur_paper(argumen.paper)
    print(f"paper: {JALUR_PAPER}")
    sys.exit(utama())
