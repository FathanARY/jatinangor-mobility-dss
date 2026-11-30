from __future__ import annotations

from collections.abc import Sequence

import numpy as np

ID_KRITERIA: tuple[str, ...] = ("C1", "C2", "C3", "C4", "C5", "C6", "C7")

ID_SKENARIO: tuple[str, ...] = ("S0", "S1", "S2", "S3")

LABEL_SKENARIO: dict[str, str] = {
    "S0": "S0 · Dasar",
    "S1": "S1 · Biaya",
    "S2": "S2 · Kelancaran arus",
    "S3": "S3 · Pejalan kaki",
}

BOBOT_TETAP: dict[str, dict[str, float]] = {
    "S1": {"C6": 0.25, "C7": 0.05},
    "S2": {"C1": 0.40},
    "S3": {"C3": 0.30, "C4": 0.30},
}
TOTAL_SISA: dict[str, float] = {"S1": 0.70, "S2": 0.60, "S3": 0.40}


def _ambil_id_kriteria(id_kriteria: Sequence[str] | None) -> tuple[str, ...]:
    if id_kriteria is None:
        return ID_KRITERIA
    daftar_id = tuple(str(kriteria).strip() for kriteria in id_kriteria)
    if daftar_id[:len(ID_KRITERIA)] != ID_KRITERIA:
        raise ValueError(
            "Daftar kriteria harus diawali C1–C7 dalam urutan baku "
            f"(diterima {daftar_id!r})."
        )
    if "" in daftar_id or len(set(daftar_id)) != len(daftar_id):
        raise ValueError("Daftar ID kriteria tidak boleh kosong atau duplikat.")
    return daftar_id


def bobot_aktif(
    id_skenario: str,
    bobot_dasar: np.ndarray,
    *,
    id_kriteria: Sequence[str] | None = None,
) -> np.ndarray:
    if id_skenario not in ID_SKENARIO:
        raise ValueError(
            f"Skenario tidak dikenal: {id_skenario!r}. Pilihan: {', '.join(ID_SKENARIO)}."
        )
    daftar_id = _ambil_id_kriteria(id_kriteria)
    dasar = np.asarray(bobot_dasar, dtype=float)
    if dasar.shape != (len(daftar_id),):
        raise ValueError(
            f"Bobot baseline harus berbentuk ({len(daftar_id)},), diterima {dasar.shape}."
        )
    if not np.all(np.isfinite(dasar)) or np.any(dasar <= 0):
        raise ValueError("Bobot baseline harus finite dan positif.")

    if id_skenario == "S0":
        return dasar.copy()

    tetap = BOBOT_TETAP[id_skenario]
    penanda_bobot_sisa = np.array([kriteria not in tetap for kriteria in daftar_id])
    sisa = dasar[penanda_bobot_sisa]
    hasil = np.empty_like(dasar)
    hasil[penanda_bobot_sisa] = sisa / sisa.sum() * TOTAL_SISA[id_skenario]
    for kriteria, nilai in tetap.items():
        hasil[daftar_id.index(kriteria)] = nilai
    return hasil


def format_cr(cr: float) -> str:
    return f"CR {cr:.4f} (aproksimasi)".replace(".", ",")


def catatan_skenario(
    id_skenario: str,
    *,
    id_kriteria: Sequence[str] | None = None,
) -> str:
    if id_skenario not in ID_SKENARIO:
        raise ValueError(f"Skenario tidak dikenal: {id_skenario!r}.")
    daftar_id = _ambil_id_kriteria(id_kriteria)
    if id_skenario == "S0":
        if len(daftar_id) > len(ID_KRITERIA):
            return (
                f"Bobot dasar AHP ({len(daftar_id)} kriteria aktif); tidak ada bobot "
                "skenario tetap yang menimpa."
            )
        return "Bobot dasar AHP; tidak ada kriteria yang diubah."
    tetap = BOBOT_TETAP[id_skenario]
    teks_bobot_tetap = ", ".join(f"{kriteria} = {nilai:.2f}".replace(".", ",") for kriteria, nilai in tetap.items())
    total = f"{TOTAL_SISA[id_skenario]:.2f}".replace(".", ",")
    kriteria_lain = ", ".join(kriteria for kriteria in daftar_id if kriteria not in tetap)
    return (
        f"Bobot tetap: {teks_bobot_tetap}. Kriteria lain ({kriteria_lain}) diskalakan "
        f"proporsional hingga berjumlah {total}."
    )
