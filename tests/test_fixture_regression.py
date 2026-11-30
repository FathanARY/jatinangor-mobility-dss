from __future__ import annotations

import csv
from pathlib import Path
from types import ModuleType

import numpy as np
import pytest

from prototype.ahp import hitung_ahp
from prototype.data import ID_ALTERNATIF, muat_kinerja, muat_penanda_manfaat

CSV_ACUAN: Path = Path(__file__).resolve().parent / "fixtures" / "expected_rankings.csv"
ID_SKENARIO: tuple[str, ...] = ("S0", "S1", "S2", "S3")


def _muat_acuan() -> list[dict[str, object]]:
    hasil: list[dict[str, object]] = []
    with CSV_ACUAN.open(encoding="utf-8", newline="") as berkas:
        for baris in csv.DictReader(berkas):
            hasil.append(
                {
                    "method": baris["method"].strip(),
                    "scenario": baris["scenario"].strip(),
                    "alternative": baris["alternative"].strip(),
                    "score": float(baris["score"]),
                    "rank": int(baris["rank"]),
                }
            )
    return hasil


BARIS_ACUAN: list[dict[str, object]] = _muat_acuan()


def _kelompok(metode: str, id_skenario: str) -> dict[str, dict[str, object]]:
    hasil: dict[str, dict[str, object]] = {}
    for baris in BARIS_ACUAN:
        if baris["method"] == metode and baris["scenario"] == id_skenario:
            hasil[str(baris["alternative"])] = baris
    return hasil


def _daftar_kelompok() -> list[tuple[str, str]]:
    pasangan = {(str(baris["method"]), str(baris["scenario"])) for baris in BARIS_ACUAN}
    return sorted(pasangan)


def test_acuan_memuat_dua_puluh_topsis_dan_lima_saw() -> None:
    daftar_metode = [baris["method"] for baris in BARIS_ACUAN]
    assert len(BARIS_ACUAN) == 25
    assert daftar_metode.count("TOPSIS") == 20
    assert daftar_metode.count("SAW") == 5


def test_acuan_mencakup_semua_alternatif_per_kelompok() -> None:
    assert _daftar_kelompok() == [
        ("SAW", "S0"),
        ("TOPSIS", "S0"),
        ("TOPSIS", "S1"),
        ("TOPSIS", "S2"),
        ("TOPSIS", "S3"),
    ]
    for metode, id_skenario in _daftar_kelompok():
        daftar_alternatif = [
            baris["alternative"]
            for baris in BARIS_ACUAN
            if baris["method"] == metode and baris["scenario"] == id_skenario
        ]
        assert sorted(daftar_alternatif) == list(ID_ALTERNATIF), (metode, id_skenario)


@pytest.mark.parametrize(("metode", "id_skenario"), _daftar_kelompok())
def test_peringkat_acuan_sesuai_skor_menurun(metode: str, id_skenario: str) -> None:
    kelompok = _kelompok(metode, id_skenario)
    daftar_skor = sorted((float(baris["score"]) for baris in kelompok.values()), reverse=True)
    for baris in kelompok.values():
        skor_baris = float(baris["score"])
        peringkat_diharapkan = 1 + sum(1 for nilai in daftar_skor if nilai > skor_baris)
        assert baris["rank"] == peringkat_diharapkan, baris


def test_skor_acuan_dalam_rentang_nol_sampai_satu() -> None:
    for baris in BARIS_ACUAN:
        assert 0.0 <= float(baris["score"]) <= 1.0, baris


def _bobot_aktif(id_skenario: str) -> np.ndarray:
    bobot_dasar = hitung_ahp().bobot
    if id_skenario == "S0":
        return bobot_dasar
    modul_skenario = pytest.importorskip(
        "prototype.scenarios", reason="prototype/scenarios.py (Role 2) belum ada"
    )
    return np.asarray(modul_skenario.bobot_aktif(id_skenario, bobot_dasar), dtype=float)


def _modul_peringkat() -> ModuleType:
    return pytest.importorskip(
        "prototype.ranking", reason="prototype/ranking.py (Role 3) belum ada"
    )


def _evaluasi(
    metode: str, id_skenario: str, matriks: np.ndarray | None = None
) -> tuple[np.ndarray, np.ndarray]:
    modul_peringkat = _modul_peringkat()
    bobot = _bobot_aktif(id_skenario)
    kinerja = muat_kinerja() if matriks is None else matriks
    fungsi_skor = (
        modul_peringkat.skor_topsis if metode == "TOPSIS" else modul_peringkat.skor_saw
    )
    skor = np.asarray(fungsi_skor(kinerja, bobot, muat_penanda_manfaat()), dtype=float)
    hasil_urut = modul_peringkat.urutkan_skor(skor)
    peringkat = np.array(
        [int(hasil_urut[kode]["rank"]) for kode in ID_ALTERNATIF], dtype=int
    )
    return skor, peringkat


@pytest.mark.parametrize(
    "baris",
    BARIS_ACUAN,
    ids=[
        f"{baris['method']}-{baris['scenario']}-{baris['alternative']}"
        for baris in BARIS_ACUAN
    ],
)
def test_mesin_cocok_dengan_acuan_paper(baris: dict[str, object]) -> None:
    skor, peringkat = _evaluasi(str(baris["method"]), str(baris["scenario"]))
    indeks = ID_ALTERNATIF.index(str(baris["alternative"]))
    assert round(float(skor[indeks]), 4) == pytest.approx(float(baris["score"]), abs=1e-9)
    assert int(peringkat[indeks]) == baris["rank"]


def _peringkat_pertama(skor: np.ndarray, peringkat: np.ndarray) -> tuple[str, float]:
    indeks = int(np.argmin(peringkat))
    assert int(peringkat[indeks]) == 1
    return ID_ALTERNATIF[indeks], round(float(skor[indeks]), 4)


def test_penerimaan_s0_topsis_a5_pertama() -> None:
    skor, peringkat = _evaluasi("TOPSIS", "S0")
    assert _peringkat_pertama(skor, peringkat) == ("A5", 0.8665)


def test_penerimaan_s1_topsis_a2_pertama() -> None:
    skor, peringkat = _evaluasi("TOPSIS", "S1")
    assert _peringkat_pertama(skor, peringkat) == ("A2", 0.6138)


def test_penerimaan_s1_edit_a5_c6_jadi_satu_a5_pertama() -> None:
    matriks = muat_kinerja()
    indeks_a5 = ID_ALTERNATIF.index("A5")
    indeks_c6 = 5
    assert matriks[indeks_a5, indeks_c6] == 5
    matriks[indeks_a5, indeks_c6] = 1.0

    skor, peringkat = _evaluasi("TOPSIS", "S1", matriks)

    assert _peringkat_pertama(skor, peringkat) == ("A5", 1.0)
    assert muat_kinerja()[indeks_a5, indeks_c6] == 5


def test_penerimaan_a1_dan_a3_bertukar_antara_topsis_dan_saw() -> None:
    _, peringkat_topsis = _evaluasi("TOPSIS", "S0")
    _, peringkat_saw = _evaluasi("SAW", "S0")
    indeks_a1 = ID_ALTERNATIF.index("A1")
    indeks_a3 = ID_ALTERNATIF.index("A3")
    assert (peringkat_topsis[indeks_a3], peringkat_topsis[indeks_a1]) == (4, 5)
    assert (peringkat_saw[indeks_a1], peringkat_saw[indeks_a3]) == (4, 5)
