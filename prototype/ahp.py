from __future__ import annotations

import csv
from pathlib import Path
from typing import Sequence

import numpy as np

ID_KRITERIA: tuple[str, ...] = ("C1", "C2", "C3", "C4", "C5", "C6", "C7")
RI_7: float = 1.32
RI_SAATY: dict[int, float] = {
    1: 0.0,
    2: 0.0,
    3: 0.58,
    4: 0.90,
    5: 1.12,
    6: 1.24,
    7: 1.32,
    8: 1.41,
    9: 1.45,
    10: 1.49,
    11: 1.51,
    12: 1.48,
    13: 1.56,
    14: 1.57,
    15: 1.59,
}
JUMLAH_MAKSIMUM_KRITERIA: int = 15
CSV_PERBANDINGAN_BAWAAN: Path = Path(__file__).resolve().parents[1] / "data" / "ahp_pairwise.csv"


class HasilAHP(tuple):
    def __new__(
        cls,
        bobot: np.ndarray,
        cr: float,
        lambda_max: float,
        ci: float,
        kriteria: tuple[str, ...] = ID_KRITERIA,
    ) -> HasilAHP:
        salinan_bobot = np.array(bobot, dtype=float, copy=True)
        hasil = super().__new__(cls, (salinan_bobot, float(cr)))
        hasil._lambda_max = float(lambda_max)
        hasil._ci = float(ci)
        hasil._kriteria = tuple(kriteria)
        return hasil

    @property
    def bobot(self) -> np.ndarray:
        return self[0]

    @property
    def cr(self) -> float:
        return self[1]

    @property
    def rasio_konsistensi(self) -> float:
        return self.cr

    @property
    def lambda_max(self) -> float:
        return self._lambda_max

    @property
    def ci(self) -> float:
        return self._ci

    @property
    def indeks_konsistensi(self) -> float:
        return self.ci

    @property
    def kriteria(self) -> tuple[str, ...]:
        return self._kriteria

    @property
    def bobot_per_kriteria(self) -> dict[str, float]:
        return {
            kriteria: float(bobot)
            for kriteria, bobot in zip(self.kriteria, self.bobot)
        }

    def __eq__(self, pembanding: object) -> bool:
        if isinstance(pembanding, HasilAHP):
            return (
                np.array_equal(self.bobot, pembanding.bobot)
                and self.cr == pembanding.cr
                and self.lambda_max == pembanding.lambda_max
                and self.ci == pembanding.ci
                and self.kriteria == pembanding.kriteria
            )
        if isinstance(pembanding, tuple) and len(pembanding) == 2:
            return bool(np.array_equal(self.bobot, pembanding[0]) and self.cr == pembanding[1])
        return NotImplemented

    def __repr__(self) -> str:
        return (
            f"HasilAHP(bobot={self.bobot.tolist()!r}, "
            f"cr={self.cr:.8f}, lambda_max={self.lambda_max:.8f}, ci={self.ci:.8f})"
        )


def _validasi_matriks_perbandingan(
    matriks_perbandingan: np.ndarray | Sequence[Sequence[float]],
) -> np.ndarray:
    try:
        matriks = np.asarray(matriks_perbandingan, dtype=float)
    except (TypeError, ValueError) as penyebab:
        raise ValueError("Matriks perbandingan berpasangan harus berupa array numerik 7x7.") from penyebab

    jumlah_kriteria = len(ID_KRITERIA)
    if matriks.shape != (jumlah_kriteria, jumlah_kriteria):
        raise ValueError(
            f"Matriks AHP harus berdimensi 2D ({jumlah_kriteria}, {jumlah_kriteria}), "
            f"diterima {matriks.shape}."
        )
    if not np.all(np.isfinite(matriks)):
        raise ValueError("Semua elemen matriks AHP harus berupa bilangan hingga (finite).")
    return matriks


def muat_matriks_perbandingan(jalur_csv: Path | str = CSV_PERBANDINGAN_BAWAAN) -> np.ndarray:
    jalur = Path(jalur_csv)
    with jalur.open(encoding="utf-8-sig", newline="") as berkas:
        pembaca = csv.DictReader(berkas)
        judul_kolom = pembaca.fieldnames or []
        if "criterion" not in judul_kolom:
            raise ValueError("Kolom 'criterion' tidak ditemukan pada file matriks AHP.")
        kolom_kurang = [id_kriteria for id_kriteria in ID_KRITERIA if id_kriteria not in judul_kolom]
        if kolom_kurang:
            raise ValueError(
                f"Kolom kriteria tidak lengkap pada matriks AHP: {', '.join(kolom_kurang)}."
            )

        baris_per_id: dict[str, dict[str, str]] = {}
        for baris in pembaca:
            id_kriteria = (baris.get("criterion") or "").strip()
            if not id_kriteria:
                raise ValueError("Terdapat baris tanpa ID kriteria pada matriks AHP.")
            if id_kriteria in baris_per_id:
                raise ValueError(f"ID kriteria duplikat pada matriks AHP: {id_kriteria}.")
            baris_per_id[id_kriteria] = baris

    baris_kurang = [id_kriteria for id_kriteria in ID_KRITERIA if id_kriteria not in baris_per_id]
    baris_berlebih = [id_kriteria for id_kriteria in baris_per_id if id_kriteria not in ID_KRITERIA]
    if baris_kurang or baris_berlebih:
        raise ValueError(
            "Baris matriks AHP harus memuat tepat C1–C7 "
            f"(kurang: {baris_kurang or '-'}, berlebih: {baris_berlebih or '-'})."
        )

    matriks = np.empty((len(ID_KRITERIA), len(ID_KRITERIA)), dtype=float)
    for indeks_baris, id_baris in enumerate(ID_KRITERIA):
        baris = baris_per_id[id_baris]
        for indeks_kolom, id_kolom in enumerate(ID_KRITERIA):
            nilai_mentah = baris.get(id_kolom)
            if nilai_mentah is None or nilai_mentah.strip() == "":
                raise ValueError(f"Nilai kosong pada sel ({id_baris}, {id_kolom}) matriks AHP.")
            try:
                nilai = float(nilai_mentah)
            except ValueError as penyebab:
                raise ValueError(
                    f"Nilai bukan angka valid pada sel ({id_baris}, {id_kolom}): {nilai_mentah!r}."
                ) from penyebab
            if not np.isfinite(nilai) or nilai <= 0.0:
                raise ValueError(
                    f"Nilai sel ({id_baris}, {id_kolom}) harus bilangan positif hingga: {nilai!r}."
                )
            matriks[indeks_baris, indeks_kolom] = nilai

    return matriks


def normalisasi_kolom_perbandingan(
    matriks_perbandingan: np.ndarray | Sequence[Sequence[float]],
) -> np.ndarray:
    matriks = _validasi_matriks_perbandingan(matriks_perbandingan)
    jumlah_kolom = matriks.sum(axis=0)
    if np.any(jumlah_kolom <= 0.0):
        raise ValueError("Jumlah setiap kolom matriks AHP harus lebih besar dari nol.")
    return matriks / jumlah_kolom


def hitung_bobot(
    matriks_perbandingan: np.ndarray | Sequence[Sequence[float]],
) -> np.ndarray:
    ternormalisasi = normalisasi_kolom_perbandingan(matriks_perbandingan)
    return ternormalisasi.mean(axis=1)


def _hitung_ukuran_konsistensi(
    matriks: np.ndarray,
    bobot: np.ndarray,
    ri: float,
) -> tuple[float, float, float]:
    jumlah_kriteria = matriks.shape[0]
    jumlah_tertimbang = matriks @ bobot
    lambda_max = float(np.mean(jumlah_tertimbang / bobot))
    ci = (lambda_max - jumlah_kriteria) / (jumlah_kriteria - 1)
    cr = ci / ri
    return lambda_max, ci, float(cr)


def hitung_konsistensi(
    matriks_perbandingan: np.ndarray | Sequence[Sequence[float]],
    bobot: np.ndarray | Sequence[float] | None = None,
    *,
    ri: float = RI_7,
) -> tuple[float, float, float]:
    matriks = _validasi_matriks_perbandingan(matriks_perbandingan)
    jumlah_kriteria = len(ID_KRITERIA)

    if bobot is None:
        vektor_bobot = hitung_bobot(matriks)
    else:
        try:
            vektor_bobot = np.asarray(bobot, dtype=float)
        except (TypeError, ValueError) as penyebab:
            raise ValueError("Vektor bobot harus berupa array numerik 1D sepanjang 7.") from penyebab
        if vektor_bobot.shape != (jumlah_kriteria,):
            raise ValueError(f"Vektor bobot harus berdimensi ({jumlah_kriteria},), diterima {vektor_bobot.shape}.")
        if not np.all(np.isfinite(vektor_bobot)) or np.any(vektor_bobot <= 0.0):
            raise ValueError("Semua bobot kriteria harus bilangan positif hingga untuk menghitung CR.")

    if not np.isfinite(ri) or ri <= 0.0:
        raise ValueError(f"Random Index (RI) harus bilangan positif hingga, diterima {ri!r}.")

    return _hitung_ukuran_konsistensi(matriks, vektor_bobot, ri)


def hitung_ahp(
    matriks_perbandingan: np.ndarray | Sequence[Sequence[float]] | Path | str | None = None,
    *,
    ri: float = RI_7,
) -> HasilAHP:
    if matriks_perbandingan is None:
        matriks = muat_matriks_perbandingan()
    elif isinstance(matriks_perbandingan, (str, Path)):
        matriks = muat_matriks_perbandingan(matriks_perbandingan)
    else:
        matriks = _validasi_matriks_perbandingan(matriks_perbandingan)

    bobot = hitung_bobot(matriks)
    lambda_max, ci, cr = hitung_konsistensi(matriks, bobot, ri=ri)
    return HasilAHP(bobot, cr, lambda_max, ci)


def ambil_indeks_acak(jumlah_kriteria: int) -> float:
    if not isinstance(jumlah_kriteria, int) or RI_SAATY.get(jumlah_kriteria, 0.0) <= 0.0:
        raise ValueError(
            f"Random Index (RI) Saaty hanya tersedia untuk 3 sampai {JUMLAH_MAKSIMUM_KRITERIA} kriteria, "
            f"diterima n={jumlah_kriteria!r}."
        )
    return RI_SAATY[jumlah_kriteria]


def _validasi_matriks_perbandingan_dinamis(
    matriks_perbandingan: np.ndarray | Sequence[Sequence[float]],
) -> np.ndarray:
    try:
        bentuk_asli = np.asarray(matriks_perbandingan)
    except (TypeError, ValueError) as penyebab:
        raise ValueError("Matriks perbandingan berpasangan harus berupa array numerik 2D.") from penyebab

    if bentuk_asli.dtype.kind == "c":
        raise ValueError("Matriks AHP harus berisi angka nyata, bukan bilangan kompleks.")

    try:
        matriks = np.array(matriks_perbandingan, dtype=float, copy=True)
    except (TypeError, ValueError) as penyebab:
        raise ValueError("Matriks perbandingan berpasangan harus berupa array numerik 2D.") from penyebab

    if matriks.ndim != 2 or matriks.shape[0] != matriks.shape[1]:
        raise ValueError(
            f"Matriks AHP harus berbentuk persegi 2D (n, n), diterima {matriks.shape}."
        )
    jumlah_kriteria = matriks.shape[0]
    if not 3 <= jumlah_kriteria <= JUMLAH_MAKSIMUM_KRITERIA:
        raise ValueError(
            f"Ukuran matriks AHP harus di antara 3x3 dan {JUMLAH_MAKSIMUM_KRITERIA}x{JUMLAH_MAKSIMUM_KRITERIA}, "
            f"diterima {jumlah_kriteria}x{jumlah_kriteria}."
        )
    if not np.all(np.isfinite(matriks)) or np.any(matriks <= 0.0):
        raise ValueError(
            "Semua elemen matriks AHP harus berupa bilangan positif hingga (finite > 0)."
        )
    return matriks


def perluas_matriks_perbandingan(
    matriks_dasar: np.ndarray | Sequence[Sequence[float]],
    perbandingan: Sequence[Sequence[float]],
) -> np.ndarray:
    matriks_sekarang = _validasi_matriks_perbandingan_dinamis(matriks_dasar)
    for langkah, rasio_mentah in enumerate(perbandingan, start=1):
        ukuran_lama = matriks_sekarang.shape[0]
        ukuran_baru = ukuran_lama + 1
        if ukuran_baru > JUMLAH_MAKSIMUM_KRITERIA:
            raise ValueError(
                f"Jumlah maksimum kriteria untuk AHP diperluas adalah {JUMLAH_MAKSIMUM_KRITERIA}."
            )
        try:
            rasio = np.array(rasio_mentah, dtype=float, copy=True)
        except (TypeError, ValueError) as penyebab:
            raise ValueError(
                f"Perbandingan kriteria tambahan ke-{langkah} harus berupa angka numerik."
            ) from penyebab
        if rasio.shape != (ukuran_lama,):
            raise ValueError(
                f"Perbandingan kriteria tambahan ke-{langkah} harus berisi tepat "
                f"{ukuran_lama} rasio, diterima bentuk {rasio.shape}."
            )
        if not np.all(np.isfinite(rasio)) or np.any(rasio <= 0.0):
            raise ValueError(
                f"Semua rasio perbandingan kriteria tambahan ke-{langkah} "
                "harus bilangan positif hingga."
            )

        matriks_baru = np.ones((ukuran_baru, ukuran_baru), dtype=float)
        matriks_baru[:ukuran_lama, :ukuran_lama] = matriks_sekarang
        matriks_baru[ukuran_lama, :ukuran_lama] = rasio
        matriks_baru[:ukuran_lama, ukuran_lama] = 1.0 / rasio
        matriks_sekarang = matriks_baru

    return matriks_sekarang


def _ambil_indeks_kriteria(penanda: int | str, ukuran: int) -> int:
    if isinstance(penanda, bool):
        raise ValueError(f"Baris atau kolom matriks AHP tidak valid: {penanda!r}.")
    if isinstance(penanda, str):
        kode = penanda.strip().upper()
        if not kode.startswith("C") or not kode[1:].isdigit():
            raise ValueError(f"ID kriteria tidak valid: {penanda!r}.")
        indeks = int(kode[1:]) - 1
    elif isinstance(penanda, (int, np.integer)):
        indeks = int(penanda)
    else:
        raise ValueError(f"Baris atau kolom matriks AHP tidak valid: {penanda!r}.")
    if not 0 <= indeks < ukuran:
        raise ValueError(
            f"Baris atau kolom {penanda!r} di luar matriks AHP {ukuran}x{ukuran}."
        )
    return indeks


def perbarui_sel_perbandingan(
    matriks: np.ndarray | Sequence[Sequence[float]],
    baris: int | str,
    kolom: int | str,
    nilai: float,
) -> np.ndarray:
    matriks_baru = _validasi_matriks_perbandingan_dinamis(matriks)
    ukuran = matriks_baru.shape[0]
    indeks_baris = _ambil_indeks_kriteria(baris, ukuran)
    indeks_kolom = _ambil_indeks_kriteria(kolom, ukuran)

    try:
        nilai_baru = float(nilai)
    except (TypeError, ValueError) as penyebab:
        raise ValueError(f"Nilai perbandingan harus berupa angka, diterima {nilai!r}.") from penyebab
    if not np.isfinite(nilai_baru) or nilai_baru <= 0.0:
        raise ValueError(
            f"Nilai perbandingan harus bilangan positif hingga, diterima {nilai!r}."
        )

    if indeks_baris == indeks_kolom:
        if nilai_baru != 1.0:
            raise ValueError(
                f"Sel diagonal (C{indeks_baris + 1}, C{indeks_kolom + 1}) harus bernilai 1.0, "
                f"diterima {nilai!r}."
            )
        return matriks_baru

    matriks_baru[indeks_baris, indeks_kolom] = nilai_baru
    matriks_baru[indeks_kolom, indeks_baris] = 1.0 / nilai_baru
    return matriks_baru


def hitung_ahp_dinamis(
    matriks_perbandingan: np.ndarray | Sequence[Sequence[float]],
    id_kriteria: Sequence[str],
    *,
    ri: float | None = None,
) -> HasilAHP:
    matriks = _validasi_matriks_perbandingan_dinamis(matriks_perbandingan)
    jumlah_kriteria = matriks.shape[0]

    daftar_id = tuple(str(kode).strip() for kode in id_kriteria)
    if len(daftar_id) != jumlah_kriteria:
        raise ValueError(
            f"Jumlah ID kriteria ({len(daftar_id)}) harus sama dengan ukuran matriks AHP ({jumlah_kriteria})."
        )
    if "" in daftar_id or len(set(daftar_id)) != jumlah_kriteria:
        raise ValueError("ID kriteria tidak boleh kosong atau duplikat.")

    nilai_ri = ambil_indeks_acak(jumlah_kriteria) if ri is None else float(ri)
    if not np.isfinite(nilai_ri) or nilai_ri <= 0.0:
        raise ValueError(
            f"Random Index (RI) harus bilangan positif hingga, diterima {nilai_ri!r}."
        )

    jumlah_kolom = matriks.sum(axis=0)
    ternormalisasi = matriks / jumlah_kolom
    bobot = ternormalisasi.mean(axis=1)

    lambda_max, ci, cr = _hitung_ukuran_konsistensi(matriks, bobot, nilai_ri)
    return HasilAHP(bobot, cr, lambda_max, ci, daftar_id)


kalkulasi_ahp = hitung_ahp
ambil_ahp_dasar = hitung_ahp

__all__ = [
    "HasilAHP",
    "ID_KRITERIA",
    "CSV_PERBANDINGAN_BAWAAN",
    "JUMLAH_MAKSIMUM_KRITERIA",
    "RI_7",
    "RI_SAATY",
    "perluas_matriks_perbandingan",
    "perbarui_sel_perbandingan",
    "hitung_ahp",
    "hitung_ahp_dinamis",
    "hitung_konsistensi",
    "hitung_bobot",
    "kalkulasi_ahp",
    "ambil_ahp_dasar",
    "ambil_indeks_acak",
    "muat_matriks_perbandingan",
    "normalisasi_kolom_perbandingan",
]