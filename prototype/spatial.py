from __future__ import annotations

import csv
from dataclasses import dataclass
import math
from pathlib import Path
from typing import Any, Mapping, Sequence

from prototype.data import (
    DIREKTORI_DATA,
    ID_ALTERNATIF,
    ID_SIMPUL,
    validasi_kondisi_simpul,
)

CSV_SIMPUL_KORIDOR: Path = DIREKTORI_DATA / "corridor_nodes.csv"
CSV_ALUR_KORIDOR: Path = DIREKTORI_DATA / "corridor_transfers.csv"

BATAS_LINTANG_JATINANGOR: tuple[float, float] = (-6.96, -6.90)
BATAS_BUJUR_JATINANGOR: tuple[float, float] = (107.73, 107.80)
MODA_TRANSPORTASI: tuple[str, ...] = ("Bus", "Angkot", "Shuttle Bus")

WARNA_SIMPUL_ALTERNATIF: dict[str, tuple[int, int, int, int]] = {
    "A1": (37, 99, 235, 225),
    "A2": (16, 185, 129, 225),
    "A3": (245, 158, 11, 225),
    "A4": (139, 92, 246, 225),
    "A5": (14, 165, 233, 230),
}
WARNA_ASAL_ALTERNATIF: dict[str, tuple[int, int, int, int]] = {
    "A1": (59, 130, 246, 210),
    "A2": (16, 185, 129, 210),
    "A3": (245, 158, 11, 210),
    "A4": (139, 92, 246, 210),
    "A5": (6, 182, 212, 215),
}
WARNA_TUJUAN_ALTERNATIF: dict[str, tuple[int, int, int, int]] = {
    "A1": (29, 78, 216, 235),
    "A2": (5, 150, 105, 235),
    "A3": (217, 119, 6, 235),
    "A4": (109, 40, 217, 235),
    "A5": (16, 185, 129, 235),
}
WARNA_SIMPUL_NONAKTIF: tuple[int, int, int, int] = (148, 163, 184, 150)
WARNA_SIMPUL_SERI: tuple[int, int, int, int] = (234, 179, 8, 230)


@dataclass(frozen=True)
class RekomendasiSpasial:
    alternatif_rekomendasi: tuple[str, ...]
    alternatif_tampil: tuple[str, ...]
    sedang_pratinjau: bool
    peringkat_pertama_seri: bool
    judul: str
    data_simpul: list[dict[str, Any]]
    data_alur: list[dict[str, Any]]
    baris_prioritas: list[dict[str, Any]]
    id_simpul_aktif: tuple[str, ...]
    lintang_pusat: float
    bujur_pusat: float
    perbesaran_awal: float
    filter_moda: str = "ALL"
    jumlah_simpul_tampil: int = 0


def _simpul_cocok_dengan_moda(teks_moda: str, filter_moda: str | None) -> bool:
    if filter_moda is None or filter_moda == "ALL":
        return True
    daftar_moda = [moda.strip().lower() for moda in teks_moda.replace("&", ",").split(",")]
    return filter_moda.strip().lower() in daftar_moda


def _baca_baris_csv(lokasi: Path, kolom_wajib: Sequence[str]) -> list[dict[str, str]]:
    if not lokasi.is_file():
        raise FileNotFoundError(f"Berkas spasial tidak ditemukan: {lokasi}")

    with lokasi.open(encoding="utf-8-sig", newline="") as berkas:
        pembaca = csv.DictReader(berkas)
        nama_kolom = pembaca.fieldnames or []
        kolom_hilang = [kolom for kolom in kolom_wajib if kolom not in nama_kolom]
        if kolom_hilang:
            raise ValueError(
                f"Kolom wajib tidak ditemukan pada {lokasi.name}: {', '.join(kolom_hilang)}."
            )
        baris_data = []
        for baris in pembaca:
            baris_data.append(
                {kolom: (baris[kolom] or "").strip() for kolom in kolom_wajib}
            )

    if not baris_data:
        raise ValueError(f"Berkas {lokasi.name} tidak berisi baris data.")
    return baris_data


def muat_simpul_koridor(
    lokasi_csv: Path | str = CSV_SIMPUL_KORIDOR,
) -> list[dict[str, Any]]:
    lokasi = Path(lokasi_csv)
    kolom_wajib = (
        "node_id",
        "short_label",
        "name",
        "modes",
        "zone",
        "latitude",
        "longitude",
        "corridor_role",
        "description",
    )
    baris_data = _baca_baris_csv(lokasi, kolom_wajib)

    id_tercatat: set[str] = set()
    daftar_simpul: list[dict[str, Any]] = []
    for nomor_baris, baris in enumerate(baris_data, start=2):
        id_simpul = baris["node_id"]
        if not id_simpul:
            raise ValueError(f"node_id kosong pada baris {nomor_baris} berkas {lokasi.name}.")
        if id_simpul in id_tercatat:
            raise ValueError(f"node_id duplikat pada {lokasi.name}: '{id_simpul}'.")
        id_tercatat.add(id_simpul)

        try:
            lintang = float(baris["latitude"])
            bujur = float(baris["longitude"])
        except ValueError as galat:
            raise ValueError(
                f"Koordinat tidak valid untuk titik '{id_simpul}' pada {lokasi.name}."
            ) from galat

        if not math.isfinite(lintang) or not math.isfinite(bujur):
            raise ValueError(
                f"Koordinat titik '{id_simpul}' harus berupa angka hingga (finite)."
            )
        lintang_min, lintang_maks = BATAS_LINTANG_JATINANGOR
        bujur_min, bujur_maks = BATAS_BUJUR_JATINANGOR
        if not (lintang_min <= lintang <= lintang_maks and bujur_min <= bujur <= bujur_maks):
            raise ValueError(
                f"Koordinat titik '{id_simpul}' ({lintang}, {bujur}) berada di luar rentang "
                "koridor Jatinangor."
            )

        kolom_teks = ("short_label", "name", "modes", "zone", "corridor_role", "description")
        for kolom in kolom_teks:
            if not baris[kolom]:
                raise ValueError(
                    f"Kolom '{kolom}' kosong untuk titik '{id_simpul}' pada {lokasi.name}."
                )
        daftar_simpul.append(dict(baris, latitude=lintang, longitude=bujur))

    return daftar_simpul


def muat_alur_koridor(
    lokasi_csv: Path | str = CSV_ALUR_KORIDOR,
    *,
    id_simpul_valid: Sequence[str] | None = None,
) -> list[dict[str, str]]:
    lokasi = Path(lokasi_csv)
    kolom_wajib = (
        "alternative",
        "transfer_id",
        "from_node",
        "to_node",
        "transfer_type",
        "phase",
        "action_summary",
    )
    daftar_alur = _baca_baris_csv(lokasi, kolom_wajib)

    simpul_diizinkan = set(id_simpul_valid) if id_simpul_valid is not None else None
    id_alur_tercatat: set[str] = set()
    for nomor_baris, alur in enumerate(daftar_alur, start=2):
        for kolom, nilai in alur.items():
            if not nilai:
                raise ValueError(
                    f"Kolom '{kolom}' kosong pada baris {nomor_baris} berkas {lokasi.name}."
                )
        if alur["alternative"] not in ID_ALTERNATIF:
            raise ValueError(
                f"Alternatif tidak dikenal '{alur['alternative']}' pada baris {nomor_baris} {lokasi.name}."
            )
        id_alur = alur["transfer_id"]
        if id_alur in id_alur_tercatat:
            raise ValueError(
                f"transfer_id duplikat pada {lokasi.name}: '{id_alur}'."
            )
        id_alur_tercatat.add(id_alur)

        asal = alur["from_node"]
        tujuan = alur["to_node"]
        if asal == tujuan:
            raise ValueError(
                f"Alur '{id_alur}' tidak boleh memiliki titik asal dan tujuan yang sama."
            )
        if simpul_diizinkan is not None:
            for ujung in (asal, tujuan):
                if ujung not in simpul_diizinkan:
                    raise ValueError(
                        f"Titik '{ujung}' pada alur '{id_alur}' tidak "
                        "terdaftar di corridor_nodes.csv."
                    )

    alternatif_tercakup = {alur["alternative"] for alur in daftar_alur}
    alternatif_tanpa_alur = [
        id_alternatif
        for id_alternatif in ID_ALTERNATIF
        if id_alternatif not in alternatif_tercakup
    ]
    if alternatif_tanpa_alur:
        raise ValueError(
            f"Alternatif berikut belum memiliki pemetaan perpindahan pada {lokasi.name}: "
            f"{', '.join(alternatif_tanpa_alur)}."
        )

    return daftar_alur


def _pilih_warna_simpul(
    aktif: bool,
    alternatif_tampil: tuple[str, ...],
) -> list[int]:
    if not aktif:
        return list(WARNA_SIMPUL_NONAKTIF)
    if len(alternatif_tampil) > 1:
        return list(WARNA_SIMPUL_SERI)
    return list(WARNA_SIMPUL_ALTERNATIF.get(alternatif_tampil[0], (14, 165, 233, 230)))


def buat_rekomendasi_spasial(
    id_peringkat_pertama: Sequence[str],
    skor_per_alternatif: Mapping[str, float],
    peringkat_per_alternatif: Mapping[str, int],
    daftar_alternatif: Sequence[Mapping[str, str]],
    daftar_simpul: Sequence[Mapping[str, Any]],
    daftar_alur: Sequence[Mapping[str, str]],
    *,
    id_alternatif_pratinjau: str | None = None,
    filter_moda: str | None = None,
) -> RekomendasiSpasial:
    alternatif_teratas = tuple(str(id_alternatif) for id_alternatif in id_peringkat_pertama)
    if not alternatif_teratas:
        raise ValueError("Daftar alternatif peringkat 1 (top_ids) tidak boleh kosong.")
    for id_alternatif in alternatif_teratas:
        if id_alternatif not in ID_ALTERNATIF:
            raise ValueError(f"Alternatif pemenang tidak dikenal: {id_alternatif!r}.")

    if id_alternatif_pratinjau is not None and id_alternatif_pratinjau not in ID_ALTERNATIF:
        raise ValueError(f"Alternatif pratinjau tidak dikenal: {id_alternatif_pratinjau!r}.")

    moda_aktif = str(filter_moda).strip() if filter_moda else "ALL"
    if moda_aktif != "ALL" and moda_aktif not in MODA_TRANSPORTASI:
        raise ValueError(
            f"Filter moda tidak dikenal: {moda_aktif!r}. "
            f"Pilihan: ALL, {', '.join(MODA_TRANSPORTASI)}."
        )

    paket_tampil = alternatif_teratas
    if id_alternatif_pratinjau is not None:
        paket_tampil = (id_alternatif_pratinjau,)
    sedang_pratinjau = paket_tampil != alternatif_teratas
    peringkat_pertama_seri = len(alternatif_teratas) > 1

    nama_alternatif = {
        alternatif["alternative"]: alternatif["name"] for alternatif in daftar_alternatif
    }
    simpul_tampil = [
        simpul
        for simpul in daftar_simpul
        if _simpul_cocok_dengan_moda(str(simpul.get("modes", "")), moda_aktif)
    ]
    simpul_per_id = {str(simpul["node_id"]): simpul for simpul in daftar_simpul}
    alur_per_simpul: dict[str, list[Mapping[str, str]]] = {
        str(simpul["node_id"]): [] for simpul in simpul_tampil
    }

    data_alur: list[dict[str, Any]] = []
    for alur in daftar_alur:
        id_alternatif = alur["alternative"]
        if id_alternatif not in paket_tampil:
            continue
        id_asal = alur["from_node"]
        id_tujuan = alur["to_node"]
        ujung_tampil = [
            id_ujung for id_ujung in (id_asal, id_tujuan) if id_ujung in alur_per_simpul
        ]
        if moda_aktif != "ALL" and not ujung_tampil:
            continue

        for id_ujung in ujung_tampil:
            alur_per_simpul[id_ujung].append(alur)

        asal = simpul_per_id[id_asal]
        tujuan = simpul_per_id[id_tujuan]
        nama_paket = nama_alternatif.get(id_alternatif, id_alternatif)
        skor = float(skor_per_alternatif[id_alternatif])
        peringkat = int(peringkat_per_alternatif[id_alternatif])
        data_alur.append(
            {
                "transfer_id": alur["transfer_id"],
                "alternative": id_alternatif,
                "package_name": nama_paket,
                "from_node": id_asal,
                "to_node": id_tujuan,
                "from_name": asal["name"],
                "to_name": tujuan["name"],
                "source_position": [float(asal["longitude"]), float(asal["latitude"])],
                "target_position": [float(tujuan["longitude"]), float(tujuan["latitude"])],
                "source_color": list(
                    WARNA_ASAL_ALTERNATIF.get(id_alternatif, (6, 182, 212, 215))
                ),
                "target_color": list(
                    WARNA_TUJUAN_ALTERNATIF.get(id_alternatif, (16, 185, 129, 235))
                ),
                "transfer_type": alur["transfer_type"],
                "phase": alur["phase"],
                "action_summary": alur["action_summary"],
                "topsis_score": f"{skor:.4f}",
                "rank": peringkat,
                "tooltip_title": f"{asal['short_label']} -> {tujuan['short_label']}",
                "tooltip_body": (
                    f"{id_alternatif} · {nama_paket} (Peringkat {peringkat}, TOPSIS {skor:.4f})\n"
                    f"Jenis: {alur['transfer_type']} ({alur['phase']})\n"
                    f"Aksi: {alur['action_summary']}"
                ),
            }
        )

    ringkasan_paket = []
    for id_alternatif in paket_tampil:
        nama_paket = nama_alternatif.get(id_alternatif, id_alternatif)
        skor = float(skor_per_alternatif[id_alternatif])
        ringkasan_paket.append(f"{id_alternatif} · {nama_paket} (TOPSIS {skor:.4f})")
    ringkasan_tampilan = ", ".join(ringkasan_paket)
    keterangan_moda = f" [Filter moda: {moda_aktif}]" if moda_aktif != "ALL" else ""
    if sedang_pratinjau:
        ringkasan_rekomendasi = ", ".join(alternatif_teratas)
        judul = (
            f"Pratinjau spasial {ringkasan_tampilan}{keterangan_moda} — "
            f"Rekomendasi utama hasil perhitungan saat ini: {ringkasan_rekomendasi}."
        )
    elif peringkat_pertama_seri:
        judul = (
            f"Titik rekomendasi gabungan (peringkat 1 seri): {ringkasan_tampilan}{keterangan_moda}."
        )
    else:
        judul = (
            f"Titik rekomendasi utama (Peringkat 1 TOPSIS): {ringkasan_tampilan}{keterangan_moda}."
        )

    data_simpul: list[dict[str, Any]] = []
    baris_prioritas: list[dict[str, Any]] = []
    daftar_id_aktif: list[str] = []
    for simpul in simpul_tampil:
        id_simpul = str(simpul["node_id"])
        alur_simpul = alur_per_simpul[id_simpul]
        jumlah_alur = len(alur_simpul)
        aktif = bool(alur_simpul)
        status_simpul = "Titik Konteks Koridor"
        aksi_utama = "Tidak termasuk fokus langsung paket yang ditampilkan."
        teks_jenis_alur = "-"
        teks_tahap = "-"
        jari_jari = 14
        if aktif:
            status_simpul = (
                "Titik Paket Pratinjau" if sedang_pratinjau else "Titik Rekomendasi Utama"
            )
            aksi_unik = list(dict.fromkeys(alur["action_summary"] for alur in alur_simpul))
            aksi_utama = " | ".join(aksi_unik[:2])
            jenis_alur = dict.fromkeys(alur["transfer_type"] for alur in alur_simpul)
            teks_jenis_alur = ", ".join(jenis_alur)
            tahap = {alur["phase"] for alur in alur_simpul}
            teks_tahap = ", ".join(sorted(tahap))
            jari_jari = 20 + min(jumlah_alur, 4) * 4
        warna = _pilih_warna_simpul(aktif, paket_tampil)
        teks_moda = str(simpul.get("modes", "-"))
        lintang = float(simpul["latitude"])
        bujur = float(simpul["longitude"])

        data_simpul.append(
            {
                "node_id": id_simpul,
                "short_label": simpul["short_label"],
                "name": simpul["name"],
                "modes": teks_moda,
                "zone": simpul["zone"],
                "latitude": lintang,
                "longitude": bujur,
                "position": [bujur, lintang],
                "corridor_role": simpul["corridor_role"],
                "description": simpul["description"],
                "is_active": aktif,
                "status": status_simpul,
                "connections": jumlah_alur,
                "radius": jari_jari,
                "color": warna,
                "transfer_types": teks_jenis_alur,
                "phase": teks_tahap,
                "action_summary": aksi_utama,
                "tooltip_title": f"{simpul['short_label']} — {status_simpul}",
                "tooltip_body": (
                    f"{simpul['name']} ({simpul['zone']})\n"
                    f"Moda: {teks_moda} | Peran: {simpul['corridor_role']}\n"
                    f"Koordinat: {lintang:.6f}, {bujur:.6f}\n"
                    f"Jenis perpindahan: {teks_jenis_alur}\n"
                    f"Aksi: {aksi_utama}"
                ),
            }
        )

        if aktif:
            daftar_id_aktif.append(id_simpul)
            baris_prioritas.append(
                {
                    "Titik": id_simpul,
                    "Lokasi Simpul": simpul["name"],
                    "Moda": teks_moda,
                    "Zona": simpul["zone"],
                    "Alur Terhubung": jumlah_alur,
                    "Tahap": teks_tahap,
                    "Jenis Perpindahan": teks_jenis_alur,
                }
            )

    baris_prioritas.sort(key=lambda baris: (-int(baris["Alur Terhubung"]), str(baris["Titik"])))

    simpul_acuan_pusat = simpul_tampil or daftar_simpul
    daftar_lintang = [float(simpul["latitude"]) for simpul in simpul_acuan_pusat]
    daftar_bujur = [float(simpul["longitude"]) for simpul in simpul_acuan_pusat]
    lintang_pusat = sum(daftar_lintang) / len(daftar_lintang)
    bujur_pusat = sum(daftar_bujur) / len(daftar_bujur)

    return RekomendasiSpasial(
        alternatif_rekomendasi=alternatif_teratas,
        alternatif_tampil=paket_tampil,
        sedang_pratinjau=sedang_pratinjau,
        peringkat_pertama_seri=peringkat_pertama_seri,
        judul=judul,
        data_simpul=data_simpul,
        data_alur=data_alur,
        baris_prioritas=baris_prioritas,
        id_simpul_aktif=tuple(daftar_id_aktif),
        lintang_pusat=lintang_pusat,
        bujur_pusat=bujur_pusat,
        perbesaran_awal=15.0 if moda_aktif == "ALL" else 15.2,
        filter_moda=moda_aktif,
        jumlah_simpul_tampil=len(simpul_tampil),
    )


def buat_detail_simpul(
    id_simpul: str,
    daftar_simpul: Sequence[Mapping[str, Any]],
    daftar_alur: Sequence[Mapping[str, str]],
    daftar_alternatif: Sequence[Mapping[str, str]],
    skor_per_alternatif: Mapping[str, float],
    peringkat_per_alternatif: Mapping[str, int],
    alternatif_tampil: Sequence[str],
) -> dict[str, Any]:
    simpul_per_id = {str(simpul["node_id"]): simpul for simpul in daftar_simpul}
    if id_simpul not in simpul_per_id:
        raise ValueError(f"Titik simpul tidak dikenal: {id_simpul!r}.")

    simpul = simpul_per_id[id_simpul]
    nama_alternatif = {alternatif["alternative"]: alternatif["name"] for alternatif in daftar_alternatif}

    alur_terkait_per_alternatif: dict[str, list[dict[str, str]]] = {}
    for alur in daftar_alur:
        if alur["from_node"] == id_simpul or alur["to_node"] == id_simpul:
            alur_terkait_per_alternatif.setdefault(alur["alternative"], []).append(dict(alur))

    baris_paket: list[dict[str, Any]] = []
    for id_alternatif in ID_ALTERNATIF:
        if id_alternatif not in alur_terkait_per_alternatif:
            continue
        alur_terkait = alur_terkait_per_alternatif[id_alternatif]
        rute = ", ".join(
            f"{alur['from_node']}->{alur['to_node']} ({alur['transfer_type']})"
            for alur in alur_terkait
        )
        baris_paket.append(
            {
                "Alternatif": id_alternatif,
                "Paket": nama_alternatif.get(id_alternatif, id_alternatif),
                "Peringkat TOPSIS": int(peringkat_per_alternatif[id_alternatif]),
                "Skor TOPSIS": f"{float(skor_per_alternatif[id_alternatif]):.4f}",
                "Status Peta": "Aktif" if id_alternatif in alternatif_tampil else "Tidak aktif",
                "Alur Perpindahan di Titik Ini": rute,
            }
        )
    baris_paket.sort(key=lambda baris: (int(baris["Peringkat TOPSIS"]), str(baris["Alternatif"])))

    return {
        "node_id": id_simpul,
        "name": simpul["name"],
        "modes": str(simpul.get("modes", "-")),
        "zone": simpul["zone"],
        "latitude": float(simpul["latitude"]),
        "longitude": float(simpul["longitude"]),
        "corridor_role": simpul["corridor_role"],
        "description": simpul["description"],
        "is_active": any(id_alternatif in alur_terkait_per_alternatif for id_alternatif in alternatif_tampil),
        "package_rows": baris_paket,
    }


_PAKET_MASALAH: tuple[tuple[str, str, str], ...] = (
    ("A1", "dropoff_disorder_score", "Gangguan drop-off"),
    ("A2", "pedestrian_conflict_score", "Konflik penyeberangan"),
    ("A3", "congestion_score", "Kemacetan"),
    ("A4", "feeder_gap_score", "Kesenjangan feeder"),
)


def _ubah_nilai_rekomendasi(nilai: object, label: str) -> float:
    if isinstance(nilai, bool) or isinstance(nilai, complex):
        raise ValueError(f"{label} harus berupa angka hingga.")
    try:
        angka = float(nilai)
    except (TypeError, ValueError, OverflowError) as galat:
        raise ValueError(f"{label} harus berupa angka hingga.") from galat
    if not math.isfinite(angka):
        raise ValueError(f"{label} harus berupa angka hingga.")
    return angka


def _pasangkan_bobot_kriteria(
    bobot_aktif: Sequence[float],
    id_kriteria: Sequence[str],
) -> dict[str, float]:
    if len(bobot_aktif) != len(id_kriteria):
        raise ValueError(
            "Jumlah bobot aktif harus sama dengan jumlah ID kriteria."
        )

    daftar_id = [str(id_kriteria_saat_ini).strip() for id_kriteria_saat_ini in id_kriteria]
    if any(not id_kriteria_saat_ini for id_kriteria_saat_ini in daftar_id):
        raise ValueError("ID kriteria tidak boleh kosong.")
    if len(set(daftar_id)) != len(daftar_id):
        raise ValueError("ID kriteria tidak boleh duplikat.")

    hasil: dict[str, float] = {}
    for id_kriteria_saat_ini, nilai_bobot in zip(daftar_id, bobot_aktif):
        bobot = _ubah_nilai_rekomendasi(
            nilai_bobot, f"Bobot {id_kriteria_saat_ini}"
        )
        if bobot < 0.0:
            raise ValueError(f"Bobot {id_kriteria_saat_ini} tidak boleh negatif.")
        hasil[id_kriteria_saat_ini] = bobot

    kriteria_wajib = ("C1", "C2", "C4", "C5")
    kriteria_hilang = [
        id_kriteria_saat_ini
        for id_kriteria_saat_ini in kriteria_wajib
        if id_kriteria_saat_ini not in hasil
    ]
    if kriteria_hilang:
        raise ValueError(
            "Bobot aktif tidak memuat kriteria yang diperlukan: "
            f"{', '.join(kriteria_hilang)}."
        )

    jumlah_bobot = sum(hasil[id_kriteria_saat_ini] for id_kriteria_saat_ini in kriteria_wajib)
    if jumlah_bobot <= 0.0:
        raise ValueError("Jumlah bobot C1, C2, C4, dan C5 harus lebih besar dari 0.")
    return hasil


def _pasangkan_skor_topsis(skor_topsis: Sequence[float]) -> dict[str, float]:
    if len(skor_topsis) != len(ID_ALTERNATIF):
        raise ValueError(
            f"Vektor skor TOPSIS harus berisi {len(ID_ALTERNATIF)} skor A1–A5."
        )
    return {
        id_alternatif: _ubah_nilai_rekomendasi(
            skor, f"Skor TOPSIS {id_alternatif}"
        )
        for id_alternatif, skor in zip(ID_ALTERNATIF, skor_topsis)
    }


def _pilih_paket_per_simpul(
    kondisi: Mapping[str, object],
    skor_per_alternatif: Mapping[str, float],
) -> tuple[str, str]:
    skor_masalah = {
        id_alternatif: float(kondisi[kolom_kondisi])
        for id_alternatif, kolom_kondisi, _ in _PAKET_MASALAH
    }
    kompleksitas = float(kondisi["implementation_complexity"])
    jumlah_masalah_tinggi = sum(nilai >= 4.0 for nilai in skor_masalah.values())

    if jumlah_masalah_tinggi >= 2 and kompleksitas < 4.0:
        return (
            "A5",
            "Minimal dua masalah memiliki skor 4 atau lebih dan kompleksitas di bawah 4.",
        )

    skor_maksimum = max(skor_masalah.values())
    kandidat = [
        (id_alternatif, label_masalah)
        for id_alternatif, kolom_kondisi, label_masalah in _PAKET_MASALAH
        if skor_masalah[id_alternatif] == skor_maksimum
    ]

    if all(nilai == 1.0 for nilai in skor_masalah.values()):
        kandidat = [
            (id_alternatif, label_masalah)
            for id_alternatif, _, label_masalah in _PAKET_MASALAH
        ]
        return _pilih_kandidat_topsis(
            kandidat, skor_per_alternatif, alasan_awal="Urgensi minimum"
        )

    if len(kandidat) == 1:
        return kandidat[0][0], f"{kandidat[0][1]} menjadi masalah tertinggi."

    nama_masalah = " dan ".join(label for _, label in kandidat)
    return _pilih_kandidat_topsis(
        kandidat,
        skor_per_alternatif,
        alasan_awal=f"{nama_masalah} sama tinggi",
    )


def _pilih_kandidat_topsis(
    kandidat: Sequence[tuple[str, str]],
    skor_per_alternatif: Mapping[str, float],
    *,
    alasan_awal: str,
) -> tuple[str, str]:
    skor_tertinggi = max(skor_per_alternatif[id_alternatif] for id_alternatif, _ in kandidat)
    kandidat_seri = [
        id_alternatif
        for id_alternatif, _ in kandidat
        if skor_tertinggi - skor_per_alternatif[id_alternatif] <= 1e-12
    ]
    id_terpilih = min(kandidat_seri, key=lambda id_alternatif: int(id_alternatif[1:]))
    if alasan_awal == "Urgensi minimum":
        return id_terpilih, alasan_awal
    if len(kandidat_seri) > 1:
        return (
            id_terpilih,
            f"{alasan_awal}; TOPSIS seri, dipilih {id_terpilih} berdasarkan urutan kode paket.",
        )
    return id_terpilih, f"{alasan_awal}; TOPSIS memilih {id_terpilih}."


def _warna_urgensi(skor_urgensi: float) -> list[int]:
    dekat_50 = math.isclose(skor_urgensi, 50.0, rel_tol=0.0, abs_tol=1e-12)
    dekat_75 = math.isclose(skor_urgensi, 75.0, rel_tol=0.0, abs_tol=1e-12)
    if skor_urgensi < 50.0 and not dekat_50:
        return [148, 163, 184, 230]
    if skor_urgensi < 75.0 and not dekat_75:
        return [245, 158, 11, 235]
    return [239, 68, 68, 245]


def buat_rekomendasi_per_simpul(
    simpul: Sequence[Mapping[str, Any]],
    kondisi_simpul: Mapping[str, Mapping[str, object]],
    bobot_aktif: Sequence[float],
    id_kriteria: Sequence[str],
    skor_topsis: Sequence[float],
    alternatif: Sequence[Mapping[str, str]],
) -> list[dict[str, Any]]:
    pesan_kesalahan = validasi_kondisi_simpul(kondisi_simpul)
    if pesan_kesalahan:
        raise ValueError("Data kondisi simpul tidak valid: " + "; ".join(pesan_kesalahan))

    simpul_per_id: dict[str, Mapping[str, Any]] = {}
    for data_simpul in simpul:
        id_simpul = str(data_simpul.get("node_id", "")).strip()
        if not id_simpul:
            raise ValueError("Setiap metadata simpul harus memiliki node_id.")
        if id_simpul in simpul_per_id:
            raise ValueError(f"Metadata simpul duplikat: {id_simpul}.")
        simpul_per_id[id_simpul] = data_simpul

    id_simpul_hilang = [id_simpul for id_simpul in ID_SIMPUL if id_simpul not in simpul_per_id]
    id_simpul_tidak_dikenal = [
        id_simpul for id_simpul in simpul_per_id if id_simpul not in ID_SIMPUL
    ]
    if id_simpul_hilang or id_simpul_tidak_dikenal:
        bagian_pesan = []
        if id_simpul_hilang:
            bagian_pesan.append(f"metadata titik hilang: {', '.join(id_simpul_hilang)}")
        if id_simpul_tidak_dikenal:
            bagian_pesan.append(f"ID titik tidak dikenal: {', '.join(id_simpul_tidak_dikenal)}")
        raise ValueError("; ".join(bagian_pesan) + ".")

    bobot_per_kriteria = _pasangkan_bobot_kriteria(bobot_aktif, id_kriteria)
    skor_per_alternatif = _pasangkan_skor_topsis(skor_topsis)
    id_alternatif_input = [str(entri.get("alternative", "")).strip() for entri in alternatif]
    if tuple(id_alternatif_input) != ID_ALTERNATIF:
        raise ValueError("Daftar alternatif harus berurutan A1–A5.")

    bobot_arus = bobot_per_kriteria["C1"] + bobot_per_kriteria["C2"]
    jumlah_bobot = bobot_arus + bobot_per_kriteria["C4"] + bobot_per_kriteria["C5"]
    hasil: list[dict[str, Any]] = []

    for id_simpul in ID_SIMPUL:
        kondisi = kondisi_simpul[id_simpul]
        kemacetan = _ubah_nilai_rekomendasi(
            kondisi["congestion_score"], f"{id_simpul}, congestion_score"
        )
        konflik_penyeberangan = _ubah_nilai_rekomendasi(
            kondisi["pedestrian_conflict_score"],
            f"{id_simpul}, pedestrian_conflict_score",
        )
        gangguan_dropoff = _ubah_nilai_rekomendasi(
            kondisi["dropoff_disorder_score"], f"{id_simpul}, dropoff_disorder_score"
        )
        kesenjangan_feeder = _ubah_nilai_rekomendasi(
            kondisi["feeder_gap_score"], f"{id_simpul}, feeder_gap_score"
        )

        arus = (kemacetan + gangguan_dropoff) / 2.0
        rata_rata_lebih = math.fsum(
            (
                bobot_arus * (arus - 1.0),
                bobot_per_kriteria["C4"] * (konflik_penyeberangan - 1.0),
                bobot_per_kriteria["C5"] * (kesenjangan_feeder - 1.0),
            )
        ) / jumlah_bobot
        skor_urgensi = 25.0 * rata_rata_lebih

        kondisi_untuk_paket = {
            "congestion_score": kemacetan,
            "pedestrian_conflict_score": konflik_penyeberangan,
            "dropoff_disorder_score": gangguan_dropoff,
            "feeder_gap_score": kesenjangan_feeder,
            "implementation_complexity": _ubah_nilai_rekomendasi(
                kondisi["implementation_complexity"],
                f"{id_simpul}, implementation_complexity",
            ),
        }
        kode_paket, alasan = _pilih_paket_per_simpul(
            kondisi_untuk_paket, skor_per_alternatif
        )
        hasil.append(
            {
                "node_id": id_simpul,
                "skor_urgensi": skor_urgensi,
                "peringkat_urgensi": 0,
                "kode_paket": kode_paket,
                "alasan": alasan,
                "warna_rgba": _warna_urgensi(skor_urgensi),
            }
        )

    hasil_terurut = sorted(hasil, key=lambda entri: -float(entri["skor_urgensi"]))
    kelompok: list[list[dict[str, Any]]] = []
    for entri in hasil_terurut:
        if not kelompok:
            kelompok.append([entri])
            continue
        skor_acuan = float(kelompok[-1][0]["skor_urgensi"])
        if skor_acuan - float(entri["skor_urgensi"]) <= 1e-12:
            kelompok[-1].append(entri)
        else:
            kelompok.append([entri])

    hasil_akhir: list[dict[str, Any]] = []
    jumlah_sebelumnya = 0
    for kelompok_skor in kelompok:
        kelompok_skor.sort(key=lambda entri: int(str(entri["node_id"])[1:]))
        peringkat = jumlah_sebelumnya + 1
        for entri in kelompok_skor:
            entri["peringkat_urgensi"] = peringkat
            hasil_akhir.append(entri)
        jumlah_sebelumnya += len(kelompok_skor)

    return hasil_akhir


__all__ = [
    "WARNA_ASAL_ALTERNATIF",
    "WARNA_TUJUAN_ALTERNATIF",
    "WARNA_SIMPUL_ALTERNATIF",
    "CSV_SIMPUL_KORIDOR",
    "CSV_ALUR_KORIDOR",
    "WARNA_SIMPUL_NONAKTIF",
    "BATAS_LINTANG_JATINANGOR",
    "BATAS_BUJUR_JATINANGOR",
    "RekomendasiSpasial",
    "WARNA_SIMPUL_SERI",
    "MODA_TRANSPORTASI",
    "buat_detail_simpul",
    "buat_rekomendasi_per_simpul",
    "buat_rekomendasi_spasial",
    "muat_simpul_koridor",
    "muat_alur_koridor",
]
