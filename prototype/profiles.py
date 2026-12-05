from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np

from prototype.data import (
    ID_ALTERNATIF,
    ID_KRITERIA,
    KOLOM_KONDISI_SIMPUL,
    ambil_spesifikasi_aturan,
    validasi_definisi_kriteria_kustom,
    validasi_kinerja,
    validasi_kondisi_simpul,
)

VERSI_SKEMA_PROFIL: int = 1
ID_SKENARIO_VALID: tuple[str, ...] = ("S0", "S1", "S2", "S3")
JUMLAH_MAKSIMUM_KRITERIA: int = 15
DIREKTORI_PROFIL_LOKAL: Path = Path(__file__).resolve().parents[1] / "local_profiles"
BATAS_UKURAN_JSON_BITA: int = 1_048_576


def _konversi_matriks_ke_list(
    matriks: np.ndarray | Sequence[Sequence[float]],
) -> list[list[float]]:
    if isinstance(matriks, np.ndarray):
        return [[float(sel) for sel in baris] for baris in matriks.tolist()]
    return [[float(sel) for sel in baris] for baris in matriks]


def _salin_kondisi_simpul(
    kondisi_simpul: Mapping[str, Mapping[str, float]],
) -> dict[str, dict[str, float]]:
    return {
        str(id_simpul): {
            kolom: float(skor_simpul[kolom])
            for kolom in KOLOM_KONDISI_SIMPUL
            if kolom in skor_simpul
        }
        for id_simpul, skor_simpul in kondisi_simpul.items()
    }


def _ekstrak_kriteria_tambahan(item: object) -> dict[str, object]:
    if isinstance(item, Mapping):
        return {
            "criterion": str(item.get("criterion", "")).strip(),
            "name": str(item.get("name", "")).strip(),
            "unit": str(item.get("unit", "")).strip(),
            "direction": str(item.get("direction", "")).strip().lower(),
            "rule_kind": str(item.get("rule_kind", "")).strip(),
            "initial_values": [float(angka) for angka in item.get("initial_values", ())],
            "comparisons": {
                str(kunci): float(nilai)
                for kunci, nilai in dict(item.get("comparisons", {})).items()
            },
        }

    return {
        "criterion": str(getattr(item, "id_kriteria", "")).strip(),
        "name": str(getattr(item, "nama", "")).strip(),
        "unit": str(getattr(item, "satuan", "")).strip(),
        "direction": str(getattr(item, "arah", "")).strip().lower(),
        "rule_kind": str(getattr(item, "jenis_aturan", "")).strip(),
        "initial_values": [float(angka) for angka in getattr(item, "nilai_awal", ())],
        "comparisons": {
            str(kunci): float(nilai)
            for kunci, nilai in dict(
                getattr(item, "rasio_terhadap_kriteria_sebelumnya", {})
            ).items()
        },
    }


def buat_data_profil(
    *,
    id_skenario: str,
    matriks: np.ndarray | Sequence[Sequence[float]],
    nama: str = "",
    kriteria_tambahan: Sequence[object] = (),
    perbandingan_dasar: np.ndarray | Sequence[Sequence[float]] | None = None,
    kondisi_simpul: Mapping[str, Mapping[str, float]] | None = None,
    waktu_simpan: str | None = None,
) -> dict[str, object]:
    cap_waktu = (
        waktu_simpan
        if waktu_simpan is not None
        else datetime.now(timezone.utc).isoformat()
    )
    daftar_kriteria_tambahan = [
        _ekstrak_kriteria_tambahan(item) for item in kriteria_tambahan
    ]
    matriks_list = _konversi_matriks_ke_list(matriks)
    perbandingan_list = (
        _konversi_matriks_ke_list(perbandingan_dasar)
        if perbandingan_dasar is not None
        else None
    )
    kondisi_salinan = (
        _salin_kondisi_simpul(kondisi_simpul)
        if kondisi_simpul is not None
        else None
    )
    return {
        "schema_version": VERSI_SKEMA_PROFIL,
        "name": str(nama).strip(),
        "saved_at": cap_waktu,
        "scenario_id": str(id_skenario).strip(),
        "matrix": matriks_list,
        "custom_criteria": daftar_kriteria_tambahan,
        "base_pairwise": perbandingan_list,
        "node_conditions": kondisi_salinan,
    }


def _angka_nyata_positif(nilai_mentah: object) -> tuple[float | None, bool]:
    if isinstance(nilai_mentah, bool) or nilai_mentah is None:
        return None, False
    if isinstance(nilai_mentah, complex):
        return None, False
    try:
        angka = float(nilai_mentah)
    except (TypeError, ValueError, OverflowError):
        return None, False
    if not np.isfinite(angka) or angka <= 0.0:
        return None, False
    return angka, True


def _validasi_perbandingan_dasar(perbandingan_dasar: object) -> list[str]:
    try:
        bentuk_asli = np.asarray(perbandingan_dasar)
    except (TypeError, ValueError):
        return ["Matriks perbandingan AHP dasar pada profil harus berukuran 7x7."]

    if bentuk_asli.dtype.kind in {"b", "c"}:
        return ["Matriks perbandingan AHP dasar pada profil harus berisi angka nyata."]

    try:
        matriks = np.array(perbandingan_dasar, dtype=float, copy=True)
    except (TypeError, ValueError, OverflowError):
        return ["Matriks perbandingan AHP dasar pada profil harus berukuran 7x7."]

    if matriks.shape != (7, 7):
        return [
            f"Matriks perbandingan AHP dasar harus berukuran 7x7, diterima {matriks.shape}."
        ]
    if not np.all(np.isfinite(matriks)) or np.any(matriks <= 0.0):
        return [
            "Semua elemen matriks perbandingan AHP dasar harus bilangan positif hingga."
        ]

    pesan: list[str] = []
    for i in range(7):
        if abs(matriks[i, i] - 1.0) > 1e-9:
            pesan.append(
                f"Diagonal matriks AHP dasar ({ID_KRITERIA[i]}, {ID_KRITERIA[i]}) harus bernilai 1."
            )
        for j in range(i + 1, 7):
            if abs(matriks[i, j] * matriks[j, i] - 1.0) > 1e-2:
                pesan.append(
                    f"Pasangan AHP dasar ({ID_KRITERIA[i]}, {ID_KRITERIA[j]}) harus resiprokal."
                )
    return pesan


def _validasi_kriteria_tambahan(
    daftar_kriteria: object,
) -> tuple[list[str], list[str], dict[str, tuple[str, float | None, float | None]], list[str]]:
    if not isinstance(daftar_kriteria, list):
        return ["Daftar kriteria tambahan pada profil harus berupa list."], [], {}, []

    if len(ID_KRITERIA) + len(daftar_kriteria) > JUMLAH_MAKSIMUM_KRITERIA:
        return [
            f"Total kriteria pada profil maksimal {JUMLAH_MAKSIMUM_KRITERIA} (C1–C{JUMLAH_MAKSIMUM_KRITERIA})."
        ], [], {}, []

    pesan: list[str] = []
    id_aktif: list[str] = list(ID_KRITERIA)
    aturan_kustom: dict[str, tuple[str, float | None, float | None]] = {}
    kolom_wajib_positif: list[str] = []

    for indeks, item in enumerate(daftar_kriteria, start=1):
        if not isinstance(item, Mapping):
            pesan.append(f"Kriteria tambahan ke-{indeks} pada profil harus berupa objek.")
            continue

        id_baru = str(item.get("criterion", "")).strip()
        if not id_baru or id_baru in id_aktif:
            pesan.append(
                f"ID kriteria tambahan ke-{indeks} ('{id_baru}') tidak valid atau duplikat."
            )
            continue

        nama = str(item.get("name", ""))
        satuan = str(item.get("unit", ""))
        arah = str(item.get("direction", ""))
        jenis_aturan = str(item.get("rule_kind", ""))
        kesalahan_definisi = validasi_definisi_kriteria_kustom(
            nama=nama,
            satuan=satuan,
            arah=arah,
            jenis_aturan=jenis_aturan,
        )
        pesan.extend(kesalahan_definisi)

        if jenis_aturan in ("range_1_5", "positive", "range_0_100"):
            aturan_kustom[id_baru] = ambil_spesifikasi_aturan(jenis_aturan)
            if jenis_aturan == "range_0_100":
                kolom_wajib_positif.append(id_baru)

        nilai_awal = item.get("initial_values")
        if not isinstance(nilai_awal, list) or len(nilai_awal) != len(ID_ALTERNATIF):
            pesan.append(
                f"initial_values pada kriteria {id_baru} harus berisi {len(ID_ALTERNATIF)} angka."
            )
        elif id_baru in aturan_kustom:
            pesan.extend(
                validasi_kinerja(
                    [[nilai] for nilai in nilai_awal],
                    id_kriteria=(id_baru,),
                    aturan_kustom={id_baru: aturan_kustom[id_baru]},
                    kolom_wajib_positif=(id_baru,) if jenis_aturan == "range_0_100" else (),
                )
            )

        perbandingan = item.get("comparisons")
        if not isinstance(perbandingan, Mapping):
            pesan.append(f"comparisons pada kriteria {id_baru} harus berupa objek.")
        else:
            for id_sebelumnya in id_aktif:
                if id_sebelumnya not in perbandingan:
                    pesan.append(
                        f"Perbandingan AHP {id_baru} terhadap {id_sebelumnya} belum diisi."
                    )
                    continue
                _, valid = _angka_nyata_positif(perbandingan[id_sebelumnya])
                if not valid:
                    pesan.append(
                        f"Perbandingan AHP {id_baru} terhadap {id_sebelumnya} harus bilangan positif hingga."
                    )

        id_aktif.append(id_baru)

    return pesan, id_aktif[len(ID_KRITERIA):], aturan_kustom, kolom_wajib_positif


def validasi_data_profil(data_profil: object) -> list[str]:
    if not isinstance(data_profil, Mapping):
        return ["Berkas profil harus berupa objek JSON."]

    pesan: list[str] = []

    versi = data_profil.get("schema_version")
    if isinstance(versi, bool) or versi != VERSI_SKEMA_PROFIL:
        pesan.append(
            f"Versi skema profil harus {VERSI_SKEMA_PROFIL}, diterima {versi!r}."
        )

    nama = data_profil.get("name", "")
    if not isinstance(nama, str):
        pesan.append("Nama profil harus berupa teks.")

    id_skenario = data_profil.get("scenario_id")
    if not isinstance(id_skenario, str) or id_skenario not in ID_SKENARIO_VALID:
        pesan.append(
            f"scenario_id pada profil harus salah satu dari {', '.join(ID_SKENARIO_VALID)}."
        )

    daftar_kustom = data_profil.get("custom_criteria", [])
    kesalahan_kustom, id_kustom, aturan_kustom, wajib_positif = _validasi_kriteria_tambahan(
        daftar_kustom
    )
    pesan.extend(kesalahan_kustom)

    if "matrix" not in data_profil:
        pesan.append("Profil tidak memiliki kunci 'matrix'.")
    elif not kesalahan_kustom:
        id_kriteria_lengkap = (*ID_KRITERIA, *id_kustom)
        pesan.extend(
            validasi_kinerja(
                data_profil["matrix"],
                id_kriteria=id_kriteria_lengkap,
                aturan_kustom=aturan_kustom,
                kolom_wajib_positif=wajib_positif,
            )
        )

    perbandingan_dasar = data_profil.get("base_pairwise")
    if perbandingan_dasar is not None:
        pesan.extend(_validasi_perbandingan_dasar(perbandingan_dasar))

    kondisi_simpul = data_profil.get("node_conditions")
    if kondisi_simpul is not None:
        pesan.extend(validasi_kondisi_simpul(kondisi_simpul))

    return pesan


def _siapkan_payload_serialisasi(data_profil: Mapping[str, object]) -> dict[str, object]:
    salinan = dict(data_profil)
    if "matrix" in salinan and isinstance(salinan["matrix"], np.ndarray):
        salinan["matrix"] = _konversi_matriks_ke_list(salinan["matrix"])
    if salinan.get("base_pairwise") is not None and isinstance(
        salinan["base_pairwise"], np.ndarray
    ):
        salinan["base_pairwise"] = _konversi_matriks_ke_list(salinan["base_pairwise"])
    return salinan


def serialisasi_profil_json(data_profil: Mapping[str, object]) -> str:
    payload = _siapkan_payload_serialisasi(data_profil)
    kesalahan = validasi_data_profil(payload)
    if kesalahan:
        raise ValueError(" ".join(kesalahan))
    return json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False) + "\n"


def urai_profil_json(
    sumber: str | bytes | bytearray,
) -> tuple[dict[str, object] | None, list[str]]:
    if isinstance(sumber, (bytes, bytearray)):
        if len(sumber) > BATAS_UKURAN_JSON_BITA:
            return None, ["Ukuran berkas profil JSON melebihi batas maksimum 1 MB."]
        try:
            teks = bytes(sumber).decode("utf-8-sig")
        except UnicodeDecodeError:
            return None, ["Berkas profil JSON harus menggunakan encoding UTF-8 yang valid."]
    elif isinstance(sumber, str):
        if len(sumber.encode("utf-8")) > BATAS_UKURAN_JSON_BITA:
            return None, ["Ukuran berkas profil JSON melebihi batas maksimum 1 MB."]
        teks = sumber.lstrip("\ufeff")
    else:
        return None, ["Masukan profil JSON harus berupa teks atau bita UTF-8."]

    try:
        data_mentah: Any = json.loads(teks)
    except json.JSONDecodeError as penyebab:
        return None, [f"Format JSON profil tidak valid: {penyebab.msg}."]

    kesalahan = validasi_data_profil(data_mentah)
    if kesalahan:
        return None, kesalahan

    profil_siap: dict[str, object] = {
        "schema_version": VERSI_SKEMA_PROFIL,
        "name": str(data_mentah.get("name", "")).strip(),
        "saved_at": str(data_mentah.get("saved_at", "")),
        "scenario_id": str(data_mentah["scenario_id"]),
        "matrix": np.array(data_mentah["matrix"], dtype=float, copy=True),
        "custom_criteria": [
            _ekstrak_kriteria_tambahan(item)
            for item in data_mentah.get("custom_criteria", [])
        ],
        "base_pairwise": (
            np.array(data_mentah["base_pairwise"], dtype=float, copy=True)
            if data_mentah.get("base_pairwise") is not None
            else None
        ),
        "node_conditions": (
            _salin_kondisi_simpul(data_mentah["node_conditions"])
            if data_mentah.get("node_conditions") is not None
            else None
        ),
    }
    return profil_siap, []


def simpan_profil_lokal(
    data_profil: Mapping[str, object],
    jalur_berkas: Path | str,
) -> Path:
    teks_json = serialisasi_profil_json(data_profil)
    jalur = Path(jalur_berkas)
    jalur.parent.mkdir(parents=True, exist_ok=True)
    jalur.write_text(teks_json, encoding="utf-8")
    return jalur


def muat_profil_lokal(
    jalur_berkas: Path | str,
) -> tuple[dict[str, object] | None, list[str]]:
    jalur = Path(jalur_berkas)
    if not jalur.is_file():
        return None, [f"Berkas profil tidak ditemukan: {jalur}"]
    return urai_profil_json(jalur.read_bytes())


__all__ = [
    "BATAS_UKURAN_JSON_BITA",
    "DIREKTORI_PROFIL_LOKAL",
    "ID_SKENARIO_VALID",
    "VERSI_SKEMA_PROFIL",
    "buat_data_profil",
    "muat_profil_lokal",
    "serialisasi_profil_json",
    "simpan_profil_lokal",
    "urai_profil_json",
    "validasi_data_profil",
]
