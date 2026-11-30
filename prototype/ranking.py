from __future__ import annotations

from collections.abc import Sequence

import numpy as np

ID_ALTERNATIF: tuple[str, ...] = ("A1", "A2", "A3", "A4", "A5")
JUMLAH_KRITERIA = 7
BENTUK_MATRIKS = (len(ID_ALTERNATIF), JUMLAH_KRITERIA)
TOLERANSI_PERINGKAT = 1e-12


def _validasi_matriks_kinerja(matriks: np.ndarray | Sequence[Sequence[float]]) -> np.ndarray:
    try:
        bentuk_asli = np.asarray(matriks)
    except (TypeError, ValueError) as penyebab:
        raise ValueError("Matriks kinerja harus berupa matriks numerik berukuran 5xn.") from penyebab

    if bentuk_asli.dtype.kind == "c":
        raise ValueError("Matriks kinerja harus berisi angka nyata, bukan bilangan kompleks.")

    try:
        nilai = np.array(matriks, dtype=float, copy=True)
    except (TypeError, ValueError) as penyebab:
        raise ValueError("Matriks kinerja harus berisi angka numerik.") from penyebab

    if nilai.ndim != 2 or nilai.shape[0] != len(ID_ALTERNATIF) or nilai.shape[1] < 1:
        raise ValueError(
            f"Matriks kinerja harus berukuran {len(ID_ALTERNATIF)}xn (n >= 1), "
            f"diterima {nilai.shape}."
        )
    if not np.isfinite(nilai).all():
        raise ValueError("Matriks kinerja harus berisi angka finite (bukan NaN atau infinity).")

    return nilai


def _validasi_bobot(
    bobot: np.ndarray | Sequence[float],
    jumlah_kriteria: int,
) -> np.ndarray:
    try:
        bentuk_asli = np.asarray(bobot)
    except (TypeError, ValueError) as penyebab:
        raise ValueError(f"Bobot harus berupa {jumlah_kriteria} angka numerik.") from penyebab

    if bentuk_asli.dtype.kind == "c":
        raise ValueError("Bobot harus berupa angka nyata, bukan bilangan kompleks.")

    try:
        nilai = np.array(bobot, dtype=float, copy=True)
    except (TypeError, ValueError) as penyebab:
        raise ValueError("Bobot harus berupa angka numerik.") from penyebab

    if nilai.shape != (jumlah_kriteria,):
        raise ValueError(
            f"Bobot harus memiliki bentuk ({jumlah_kriteria},), diterima {nilai.shape}."
        )
    if not np.isfinite(nilai).all():
        raise ValueError("Bobot harus berupa angka finite.")
    if np.any(nilai < 0.0) or not np.any(nilai > 0.0):
        raise ValueError("Bobot tidak boleh negatif dan minimal satu bobot harus positif.")

    return nilai


def _validasi_penanda_manfaat(
    penanda_manfaat: np.ndarray | Sequence[bool],
    jumlah_kriteria: int,
) -> np.ndarray:
    penanda = np.asarray(penanda_manfaat)
    if penanda.shape != (jumlah_kriteria,):
        raise ValueError(
            f"Mask benefit/cost harus memiliki bentuk ({jumlah_kriteria},), diterima {penanda.shape}."
        )
    if penanda.dtype.kind != "b":
        raise ValueError("Mask arah kriteria harus berisi nilai boolean dari Role 1.")
    return np.array(penanda, dtype=bool, copy=True)


def skor_topsis(
    matriks: np.ndarray | Sequence[Sequence[float]],
    bobot: np.ndarray | Sequence[float],
    penanda_manfaat: np.ndarray | Sequence[bool],
) -> np.ndarray:
    nilai = _validasi_matriks_kinerja(matriks)
    jumlah_kriteria = nilai.shape[1]
    bobot_aktif = _validasi_bobot(bobot, jumlah_kriteria)
    kriteria_manfaat = _validasi_penanda_manfaat(penanda_manfaat, jumlah_kriteria)

    norma_kolom = np.linalg.norm(nilai, axis=0)
    ternormalisasi = np.divide(
        nilai,
        norma_kolom,
        out=np.zeros_like(nilai, dtype=float),
        where=norma_kolom > 0.0,
    )
    matriks_tertimbang = ternormalisasi * bobot_aktif

    maksimum_kolom = matriks_tertimbang.max(axis=0)
    minimum_kolom = matriks_tertimbang.min(axis=0)
    ideal_positif = np.where(kriteria_manfaat, maksimum_kolom, minimum_kolom)
    ideal_negatif = np.where(kriteria_manfaat, minimum_kolom, maksimum_kolom)

    jarak_positif = np.linalg.norm(matriks_tertimbang - ideal_positif, axis=1)
    jarak_negatif = np.linalg.norm(matriks_tertimbang - ideal_negatif, axis=1)
    jumlah_jarak = jarak_positif + jarak_negatif

    return np.divide(
        jarak_negatif,
        jumlah_jarak,
        out=np.full(len(ID_ALTERNATIF), 0.5, dtype=float),
        where=jumlah_jarak > 0.0,
    )


def skor_saw(
    matriks: np.ndarray | Sequence[Sequence[float]],
    bobot: np.ndarray | Sequence[float],
    penanda_manfaat: np.ndarray | Sequence[bool],
    *,
    id_kriteria: Sequence[str] | None = None,
) -> np.ndarray:
    nilai = _validasi_matriks_kinerja(matriks)
    jumlah_kriteria = nilai.shape[1]
    bobot_aktif = _validasi_bobot(bobot, jumlah_kriteria)
    kriteria_manfaat = _validasi_penanda_manfaat(penanda_manfaat, jumlah_kriteria)

    if id_kriteria is None:
        label_kriteria = tuple(f"C{indeks + 1}" for indeks in range(jumlah_kriteria))
    else:
        label_kriteria = tuple(str(kode) for kode in id_kriteria)
        if len(label_kriteria) != jumlah_kriteria:
            raise ValueError(
                f"Jumlah ID kriteria ({len(label_kriteria)}) harus sama dengan jumlah kolom ({jumlah_kriteria})."
            )

    ternormalisasi = np.empty_like(nilai, dtype=float)

    daftar_kolom = zip(nilai.T, label_kriteria, kriteria_manfaat)
    for indeks, (kolom, label, manfaat) in enumerate(daftar_kolom):
        if manfaat:
            maksimum = kolom.max()
            if maksimum <= 0.0:
                raise ValueError(
                    f"Kriteria {label} benefit harus memiliki nilai maksimum positif."
                )
            ternormalisasi[:, indeks] = kolom / maksimum
        else:
            if np.any(kolom <= 0.0):
                raise ValueError(
                    f"Kriteria {label} cost harus memiliki seluruh nilai lebih besar dari 0."
                )
            ternormalisasi[:, indeks] = kolom.min() / kolom

    return ternormalisasi @ bobot_aktif


def urutkan_skor(
    skor: np.ndarray | Sequence[float],
    id_alternatif: Sequence[str] = ID_ALTERNATIF,
    *,
    toleransi: float = TOLERANSI_PERINGKAT,
) -> dict[str, dict[str, float | int]]:
    try:
        bentuk_asli = np.asarray(skor)
    except (TypeError, ValueError) as penyebab:
        raise ValueError("Skor harus berupa lima angka numerik.") from penyebab

    if bentuk_asli.dtype.kind == "c":
        raise ValueError("Skor harus berupa angka nyata, bukan bilangan kompleks.")

    try:
        nilai = np.array(skor, dtype=float, copy=True)
    except (TypeError, ValueError) as penyebab:
        raise ValueError("Skor harus berupa angka numerik.") from penyebab

    if nilai.shape != (len(ID_ALTERNATIF),):
        raise ValueError(f"Skor harus memiliki bentuk ({len(ID_ALTERNATIF)},), diterima {nilai.shape}.")
    if not np.isfinite(nilai).all():
        raise ValueError("Skor harus berupa angka finite.")

    daftar_id = tuple(str(entri) for entri in id_alternatif)
    if len(daftar_id) != len(ID_ALTERNATIF):
        raise ValueError(f"Harus ada {len(ID_ALTERNATIF)} ID alternatif.")
    if "" in daftar_id or len(set(daftar_id)) != len(daftar_id):
        raise ValueError("ID alternatif tidak boleh kosong atau duplikat.")
    if not np.isfinite(toleransi) or toleransi < 0.0:
        raise ValueError("Toleransi peringkat harus berupa angka finite dan tidak negatif.")

    indeks_terurut = sorted(range(len(nilai)), key=lambda indeks: -nilai[indeks])
    peringkat = [0] * len(nilai)
    peringkat_sekarang = 1
    skor_tertinggi_kelompok = float(nilai[indeks_terurut[0]])

    for posisi, indeks in enumerate(indeks_terurut):
        skor_alternatif = float(nilai[indeks])
        if skor_tertinggi_kelompok - skor_alternatif > toleransi:
            peringkat_sekarang = posisi + 1
            skor_tertinggi_kelompok = skor_alternatif
        peringkat[indeks] = peringkat_sekarang

    return {
        kode: {"score": float(nilai[indeks]), "rank": peringkat[indeks]}
        for indeks, kode in enumerate(daftar_id)
    }


__all__ = [
    "ID_ALTERNATIF",
    "JUMLAH_KRITERIA",
    "BENTUK_MATRIKS",
    "TOLERANSI_PERINGKAT",
    "urutkan_skor",
    "skor_saw",
    "skor_topsis",
]
