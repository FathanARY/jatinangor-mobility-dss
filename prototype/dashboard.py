from __future__ import annotations

import csv
from dataclasses import dataclass, field, replace
import importlib
import math
from pathlib import Path
from types import ModuleType
from typing import Any, Mapping, Sequence

import numpy as np

from prototype.ahp import (
    JUMLAH_MAKSIMUM_KRITERIA,
    RI_7,
    perbarui_sel_perbandingan,
    perluas_matriks_perbandingan,
    hitung_ahp,
    hitung_ahp_dinamis,
    ambil_indeks_acak,
    muat_matriks_perbandingan,
)
from prototype.data import (
    DIREKTORI_DATA,
    ID_ALTERNATIF,
    ID_KRITERIA,
    ID_SIMPUL,
    KOLOM_KONDISI_SIMPUL,
    NILAI_BAWAAN_ATURAN_KUSTOM,
    LABEL_ATURAN_KUSTOM,
    buat_penanda_manfaat,
    muat_alternatif,
    muat_kondisi_simpul,
    muat_penanda_manfaat,
    muat_kriteria,
    muat_kinerja,
    reset_kinerja,
    reset_kondisi_simpul,
    ambil_spesifikasi_aturan,
    validasi_definisi_kriteria_kustom,
    validasi_kinerja,
    validasi_kondisi_simpul,
)
from prototype.profiles import (
    BATAS_UKURAN_JSON_BITA,
    DIREKTORI_PROFIL_LOKAL,
    buat_data_profil,
    muat_profil_lokal,
    serialisasi_profil_json,
    simpan_profil_lokal,
    urai_profil_json,
    validasi_data_profil,
)
from prototype.spatial import (
    RekomendasiSpasial,
    buat_rekomendasi_per_simpul,
    buat_rekomendasi_spasial,
    muat_simpul_koridor,
    muat_alur_koridor,
)

JALUR_PROFIL_LOKAL_BAWAAN: Path = DIREKTORI_PROFIL_LOKAL / "profil_lokal.json"
MODE_PETA: tuple[str, ...] = ("Koridor", "Per Titik")

ID_SKENARIO_CADANGAN: tuple[str, ...] = ("S0", "S1", "S2", "S3")
LABEL_SKENARIO_CADANGAN: dict[str, str] = {
    "S0": "S0 · Dasar",
    "S1": "S1 · Biaya",
    "S2": "S2 · Kelancaran arus",
    "S3": "S3 · Pejalan kaki",
}
CATATAN_FOKUS_SKENARIO: dict[str, str] = {
    "S0": "Semua 7 bobot kriteria mengikuti hasil dasar AHP.",
    "S1": "Menekankan bobot biaya C6 = 0.2500 dan C7 = 0.0500 (sisa C1–C5 diskalakan ke 0.7000).",
    "S2": "Menekankan kelancaran arus C1 = 0.4000 (sisa 6 kriteria diskalakan ke 0.6000).",
    "S3": "Menekankan pejalan kaki C3 = 0.3000 dan C4 = 0.3000 (sisa 5 kriteria diskalakan ke 0.4000).",
}
CSV_ACUAN_PERINGKAT: Path = (
    Path(__file__).resolve().parents[1] / "tests" / "fixtures" / "expected_rankings.csv"
)

LABEL_ATURAN_KRITERIA: dict[str, str] = {
    "C1": "> 0",
    "C2": "> 0",
    "C3": "0–100 (minimal satu > 0)",
    "C4": "1–5 (boleh pecahan)",
    "C5": "0–100 (minimal satu > 0)",
    "C6": "1–5 (boleh pecahan)",
    "C7": "1–5 (boleh pecahan)",
}

LABEL_SKOR_KONDISI_SIMPUL: tuple[tuple[str, str], ...] = (
    ("congestion_score", "Kemacetan"),
    ("pedestrian_conflict_score", "Konflik pejalan kaki"),
    ("dropoff_disorder_score", "Ketidakteraturan antar-jemput"),
    ("feeder_gap_score", "Kesenjangan layanan angkutan pengumpan"),
    ("implementation_complexity", "Kerumitan pelaksanaan"),
)

PILIHAN_SKALA_SAATY: tuple[tuple[str, float], ...] = (
    ("1/9 · Mutlak lebih rendah", 1.0 / 9.0),
    ("1/7 · Sangat lebih rendah", 1.0 / 7.0),
    ("1/5 · Lebih rendah", 1.0 / 5.0),
    ("1/3 · Sedikit lebih rendah", 1.0 / 3.0),
    ("1/2 · Sedikit di bawah", 1.0 / 2.0),
    ("1 · Sama penting", 1.0),
    ("2 · Sedikit di atas", 2.0),
    ("3 · Sedikit lebih penting", 3.0),
    ("5 · Lebih penting", 5.0),
    ("7 · Sangat lebih penting", 7.0),
    ("9 · Mutlak lebih penting", 9.0),
)
LABEL_SKALA_SAATY: tuple[str, ...] = tuple(label for label, _ in PILIHAN_SKALA_SAATY)
NILAI_PER_LABEL_SAATY: dict[str, float] = {label: angka for label, angka in PILIHAN_SKALA_SAATY}


def cari_label_saaty(nilai: float) -> str:
    angka = float(nilai)
    label_terdekat = "1 · Sama penting"
    selisih_terkecil = float("inf")
    for label, calon_nilai in PILIHAN_SKALA_SAATY:
        selisih = abs(angka - calon_nilai)
        if selisih < selisih_terkecil:
            selisih_terkecil = selisih
            label_terdekat = label
    return label_terdekat


@dataclass(frozen=True)
class KriteriaTambahan:
    id_kriteria: str
    nama: str
    satuan: str
    arah: str
    jenis_aturan: str
    nilai_awal: tuple[float, ...]
    rasio_terhadap_kriteria_sebelumnya: dict[str, float]

    def ke_kamus_kriteria(self) -> dict[str, str]:
        return {
            "criterion": self.id_kriteria,
            "name": self.nama,
            "unit": self.satuan,
            "direction": self.arah,
            "rule_kind": self.jenis_aturan,
        }


@dataclass(frozen=True)
class KriteriaAktif:
    kriteria: list[dict[str, str]]
    id_kriteria: tuple[str, ...]
    penanda_manfaat: np.ndarray
    matriks_bawaan: np.ndarray
    matriks_perbandingan: np.ndarray
    aturan_tambahan: dict[str, tuple[str, float | None, float | None]]
    label_aturan_tambahan: dict[str, str]
    kolom_wajib_positif: tuple[str, ...]
    jumlah_tambahan: int


@dataclass(frozen=True)
class HasilPeringkat:
    metode: str
    skor: np.ndarray
    peringkat: np.ndarray
    id_pemenang: tuple[str, ...]

    @property
    def pemenang_seri(self) -> bool:
        return len(self.id_pemenang) > 1


@dataclass(frozen=True)
class PetaPerSimpul:
    judul: str
    data_simpul: list[dict[str, Any]]
    baris_prioritas: list[dict[str, Any]]
    lintang_pusat: float
    bujur_pusat: float
    perbesaran_awal: float
    filter_moda: str = "ALL"
    jumlah_simpul_tampil: int = 0
    peringkat_pertama_seri: bool = False
    id_simpul_teratas: tuple[str, ...] = ()
    skor_teratas: float = 0.0
    jumlah_urgensi_tinggi: int = 0


@dataclass(frozen=True)
class RingkasanDasbor:
    id_daftar_skenario: tuple[str, ...]
    label_skenario: dict[str, str]
    id_skenario: str
    bobot_dasar: np.ndarray
    cr_dasar: float
    bobot_aktif: np.ndarray
    skenario_tersedia: bool
    bobot_cadangan: bool
    peringkat_cadangan: bool
    matriks_diubah: bool
    kesalahan_validasi: list[str]
    topsis: HasilPeringkat | None
    saw: HasilPeringkat | None
    topsis_s0: HasilPeringkat | None
    id_kriteria: tuple[str, ...] = ID_KRITERIA
    jumlah_kriteria_tambahan: int = 0
    ri_ahp: float = RI_7
    perbandingan_ahp: np.ndarray | None = None
    cr_tidak_konsisten: bool = False
    peta: RekomendasiSpasial | None = None
    perbandingan_diubah: bool = False
    kondisi_simpul_diubah: bool = False
    kesalahan_kondisi_simpul: list[str] = field(default_factory=list)
    rekomendasi_per_simpul: list[dict[str, Any]] | None = None
    peta_per_simpul: PetaPerSimpul | None = None


def _coba_impor(nama_modul: str) -> ModuleType | None:
    try:
        return importlib.import_module(nama_modul)
    except ModuleNotFoundError as kesalahan:
        if kesalahan.name == nama_modul:
            return None
        raise


def muat_data_acuan() -> tuple[
    list[dict[str, str]],
    list[dict[str, str]],
    np.ndarray,
    np.ndarray,
]:
    label_paket = {
        "A1": (
            "Tempat antar-jemput",
            "Menata tempat naik-turun penumpang, jalur kendaraan antar-jemput, dan parkir.",
        ),
        "A2": (
            "Trotoar dan tempat menyeberang",
            "Membuat trotoar yang nyambung, jalur landai, jalur pemandu, peneduh, "
            "dan penyeberangan dengan lampu agar bisa dipakai lebih banyak orang.",
        ),
        "A3": (
            "Atur lampu dan arus lalu lintas",
            "Menyelaraskan lampu lalu lintas dan mengatur arah kendaraan "
            "di titik tempat arus saling berpotongan.",
        ),
        "A4": (
            "Angkutan kampus dan parkir bersama",
            "Menghubungkan angkutan kampus dengan tempat parkir bersama "
            "atau tempat pindah kendaraan.",
        ),
        "A5": (
            "Gabungan empat paket (A1–A4)",
            "Menjalankan A1–A4 secara bertahap: menata tempat antar-jemput, "
            "memperbaiki trotoar dan tempat menyeberang, mengatur lalu lintas, "
            "serta menghubungkan angkutan kampus dengan parkir bersama.",
        ),
    }
    alternatif = []
    for paket in muat_alternatif():
        nama, deskripsi = label_paket[paket["alternative"]]
        alternatif.append({**paket, "name": nama, "description": deskripsi})
    kriteria = muat_kriteria()
    penanda_manfaat = muat_penanda_manfaat()
    matriks_paper = muat_kinerja()
    return alternatif, kriteria, penanda_manfaat, matriks_paper


def muat_data_acuan_peta() -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    daftar_simpul = muat_simpul_koridor()
    alur = muat_alur_koridor(
        id_simpul_valid=[str(simpul["node_id"]) for simpul in daftar_simpul]
    )
    return daftar_simpul, alur


def susun_baris_editor_kondisi_simpul(
    simpul_koridor: Sequence[Mapping[str, Any]],
    kondisi_per_simpul: Mapping[str, Mapping[str, float]],
) -> list[dict[str, str | float | None]]:
    daftar_baris = []
    for simpul in simpul_koridor:
        kode = str(simpul["node_id"])
        nilai_simpul = kondisi_per_simpul.get(kode, {})
        baris: dict[str, str | float | None] = {"node_id": kode, "name": str(simpul["name"])}
        for kolom, _ in LABEL_SKOR_KONDISI_SIMPUL:
            baris[kolom] = nilai_simpul.get(kolom)
        daftar_baris.append(baris)
    return daftar_baris


def salin_kondisi_simpul(
    kondisi_per_simpul: Mapping[str, Mapping[str, object]],
) -> dict[str, dict[str, float]]:
    salinan: dict[str, dict[str, float]] = {}
    for kode, nilai_simpul in kondisi_per_simpul.items():
        entri: dict[str, float] = {}
        for kolom in KOLOM_KONDISI_SIMPUL:
            if kolom not in nilai_simpul:
                continue
            nilai_mentah = nilai_simpul[kolom]
            if isinstance(nilai_mentah, bool) or nilai_mentah is None:
                entri[kolom] = float("nan")
                continue
            try:
                entri[kolom] = float(nilai_mentah)
            except (TypeError, ValueError):
                entri[kolom] = float("nan")
        salinan[str(kode)] = entri
    return salinan


def ambil_kondisi_simpul_dari_baris(
    baris: Sequence[Mapping[str, Any]],
    *,
    id_simpul: Sequence[str] = ID_SIMPUL,
) -> dict[str, dict[str, float]]:
    baris_urut = list(baris)
    baris_per_id: dict[str, Mapping[str, Any]] = {}
    for entri_baris in baris_urut:
        kode = str(entri_baris.get("node_id", "")).strip()
        if kode:
            baris_per_id[kode] = entri_baris

    pakai_id = len(baris_per_id) == len(id_simpul) and all(
        kode in baris_per_id for kode in id_simpul
    )
    hasil: dict[str, dict[str, float]] = {}
    for indeks, kode in enumerate(id_simpul):
        if pakai_id:
            entri_baris = baris_per_id[kode]
        elif indeks < len(baris_urut):
            entri_baris = baris_urut[indeks]
        else:
            entri_baris = {}

        nilai_simpul: dict[str, float] = {}
        for kolom in KOLOM_KONDISI_SIMPUL:
            nilai_mentah = entri_baris.get(kolom)
            if isinstance(nilai_mentah, bool) or nilai_mentah is None:
                nilai_simpul[kolom] = float("nan")
                continue
            try:
                nilai_simpul[kolom] = float(nilai_mentah)
            except (TypeError, ValueError):
                nilai_simpul[kolom] = float("nan")
        hasil[kode] = nilai_simpul
    return hasil


def kondisi_simpul_berubah(
    kondisi_per_simpul: Mapping[str, Mapping[str, object]],
    kondisi_dasar: Mapping[str, Mapping[str, float]] | None = None,
) -> bool:
    acuan = reset_kondisi_simpul() if kondisi_dasar is None else kondisi_dasar
    if validasi_kondisi_simpul(kondisi_per_simpul):
        return True
    for kode in ID_SIMPUL:
        entri_baru = kondisi_per_simpul[kode]
        entri_acuan = acuan[kode]
        for kolom in KOLOM_KONDISI_SIMPUL:
            if float(entri_baru[kolom]) != float(entri_acuan[kolom]):
                return True
    return False


def perbandingan_berubah(
    matriks_perbandingan: np.ndarray,
    perbandingan_dasar: np.ndarray | None = None,
) -> bool:
    acuan = muat_matriks_perbandingan() if perbandingan_dasar is None else perbandingan_dasar
    jumlah = len(ID_KRITERIA)
    blok_dasar = np.asarray(matriks_perbandingan, dtype=float)[:jumlah, :jumlah]
    if blok_dasar.shape != acuan.shape:
        return True
    if not np.all(np.isfinite(blok_dasar)):
        return True
    return not bool(np.array_equal(blok_dasar, acuan))


def _tingkat_urgensi(skor_urgensi: float) -> str:
    dekat_50 = math.isclose(skor_urgensi, 50.0, rel_tol=0.0, abs_tol=1e-12)
    dekat_75 = math.isclose(skor_urgensi, 75.0, rel_tol=0.0, abs_tol=1e-12)
    if skor_urgensi < 50.0 and not dekat_50:
        return "Rendah"
    if skor_urgensi < 75.0 and not dekat_75:
        return "Sedang"
    return "Tinggi"


def _simpul_cocok_moda(teks_moda: str, filter_moda: str) -> bool:
    if filter_moda == "ALL":
        return True
    daftar_moda = [moda.strip().lower() for moda in teks_moda.replace("&", ",").split(",")]
    return filter_moda.strip().lower() in daftar_moda


def susun_peta_per_simpul(
    rekomendasi_per_simpul: Sequence[Mapping[str, Any]],
    simpul_koridor: Sequence[Mapping[str, Any]],
    alternatif: Sequence[Mapping[str, str]],
    *,
    filter_moda: str | None = None,
) -> PetaPerSimpul:
    moda_aktif = str(filter_moda).strip() if filter_moda else "ALL"
    simpul_per_id = {str(simpul["node_id"]): simpul for simpul in simpul_koridor}
    nama_paket_per_id = {paket["alternative"]: paket["name"] for paket in alternatif}

    data_simpul: list[dict[str, Any]] = []
    baris_prioritas: list[dict[str, Any]] = []
    for entri in rekomendasi_per_simpul:
        kode_simpul = str(entri["node_id"])
        simpul = simpul_per_id[kode_simpul]
        teks_moda = str(simpul.get("modes", "-"))
        if not _simpul_cocok_moda(teks_moda, moda_aktif):
            continue

        skor = float(entri["skor_urgensi"])
        peringkat = int(entri["peringkat_urgensi"])
        kode_paket = str(entri["kode_paket"])
        nama_paket = nama_paket_per_id.get(kode_paket, kode_paket)
        alasan = str(entri["alasan"])
        tingkat = _tingkat_urgensi(skor)
        lintang = float(simpul["latitude"])
        bujur = float(simpul["longitude"])
        jari_jari = 16 + round((skor / 100.0) * 18)

        data_simpul.append(
            {
                "node_id": kode_simpul,
                "short_label": str(simpul["short_label"]),
                "map_label": f"#{peringkat} {simpul['short_label']} · {kode_paket}",
                "name": str(simpul["name"]),
                "modes": teks_moda,
                "zone": str(simpul["zone"]),
                "latitude": lintang,
                "longitude": bujur,
                "position": [bujur, lintang],
                "corridor_role": str(simpul["corridor_role"]),
                "description": str(simpul["description"]),
                "peringkat_urgensi": peringkat,
                "skor_urgensi": skor,
                "tingkat_urgensi": tingkat,
                "kode_paket": kode_paket,
                "nama_paket": nama_paket,
                "alasan": alasan,
                "radius": jari_jari,
                "color": list(entri["warna_rgba"]),
                "tooltip_title": f"#{peringkat} · {simpul['short_label']} — Rekomendasi {kode_paket}",
                "tooltip_body": (
                    f"{simpul['name']} ({simpul['zone']})\n"
                    f"Urgensi: {skor:.2f} / 100 ({tingkat}) | Prioritas: #{peringkat}\n"
                    f"Paket rekomendasi: {kode_paket} · {nama_paket}\n"
                    f"Alasan: {alasan}\n"
                    f"Moda: {teks_moda}"
                ),
            }
        )
        baris_prioritas.append(
            {
                "Prioritas": f"#{peringkat}",
                "Titik": kode_simpul,
                "Lokasi Simpul": str(simpul["name"]),
                "Moda": teks_moda,
                "Skor Urgensi": f"{skor:.2f}",
                "Tingkat": tingkat,
                "Paket Rekomendasi": f"{kode_paket} · {nama_paket}",
                "Alasan": alasan,
            }
        )

    simpul_acuan = data_simpul if data_simpul else list(simpul_koridor)
    lintang_pusat = sum(float(s["latitude"]) for s in simpul_acuan) / len(simpul_acuan)
    bujur_pusat = sum(float(s["longitude"]) for s in simpul_acuan) / len(simpul_acuan)

    keterangan_moda = f" [Filter moda: {moda_aktif}]" if moda_aktif != "ALL" else ""
    if data_simpul:
        peringkat_terkecil = min(int(s["peringkat_urgensi"]) for s in data_simpul)
        teratas = [s for s in data_simpul if int(s["peringkat_urgensi"]) == peringkat_terkecil]
        id_simpul_teratas = tuple(str(s["node_id"]) for s in teratas)
        skor_teratas = float(teratas[0]["skor_urgensi"])
        peringkat_pertama_seri = len(teratas) > 1
        ringkasan_teratas = ", ".join(
            f"{s['node_id']} · {s['name']} ({s['kode_paket']})" for s in teratas
        )
        if peringkat_pertama_seri:
            judul = (
                f"Prioritas #{peringkat_terkecil} bersama (seri, urgensi {skor_teratas:.2f}): "
                f"{ringkasan_teratas}{keterangan_moda}."
            )
        else:
            judul = (
                f"Prioritas #{peringkat_terkecil} (urgensi {skor_teratas:.2f}): "
                f"{ringkasan_teratas}{keterangan_moda}."
            )
    else:
        id_simpul_teratas = ()
        skor_teratas = 0.0
        peringkat_pertama_seri = False
        judul = f"Tidak ada titik yang cocok dengan filter moda {moda_aktif}."

    jumlah_urgensi_tinggi = sum(
        1 for item in data_simpul if item["tingkat_urgensi"] == "Tinggi"
    )
    return PetaPerSimpul(
        judul=judul,
        data_simpul=data_simpul,
        baris_prioritas=baris_prioritas,
        lintang_pusat=lintang_pusat,
        bujur_pusat=bujur_pusat,
        perbesaran_awal=15.0 if moda_aktif == "ALL" else 15.2,
        filter_moda=moda_aktif,
        jumlah_simpul_tampil=len(data_simpul),
        peringkat_pertama_seri=peringkat_pertama_seri,
        id_simpul_teratas=id_simpul_teratas,
        skor_teratas=skor_teratas,
        jumlah_urgensi_tinggi=jumlah_urgensi_tinggi,
    )


def siapkan_ekspor_profil(
    *,
    id_skenario: str,
    matriks: np.ndarray | Sequence[Sequence[float]],
    kriteria_tambahan: Sequence[KriteriaTambahan] = (),
    perbandingan_dasar: np.ndarray | Sequence[Sequence[float]] | None = None,
    kondisi_simpul: Mapping[str, Mapping[str, float]] | None = None,
    nama: str = "",
) -> tuple[dict[str, object] | None, str | None, list[str]]:
    perbandingan_simpan = (
        muat_matriks_perbandingan()
        if perbandingan_dasar is None
        else np.asarray(perbandingan_dasar, dtype=float)[: len(ID_KRITERIA), : len(ID_KRITERIA)]
    )
    data_profil = buat_data_profil(
        id_skenario=id_skenario,
        matriks=matriks,
        nama=nama,
        kriteria_tambahan=kriteria_tambahan,
        perbandingan_dasar=perbandingan_simpan,
        kondisi_simpul=kondisi_simpul,
    )
    kesalahan = validasi_data_profil(data_profil)
    if kesalahan:
        return None, None, kesalahan
    teks_json = serialisasi_profil_json(data_profil)
    if len(teks_json.encode("utf-8")) > BATAS_UKURAN_JSON_BITA:
        return None, None, ["Ukuran profil JSON melebihi batas maksimum 1 MB."]
    return data_profil, teks_json, []


def profil_lokal_tersedia(jalur_berkas: Path | str | None = None) -> bool:
    jalur = Path(JALUR_PROFIL_LOKAL_BAWAAN if jalur_berkas is None else jalur_berkas)
    return jalur.is_file()


def simpan_profil_dasbor_lokal(
    data_profil: Mapping[str, object],
    jalur_berkas: Path | str | None = None,
) -> Path:
    jalur = Path(JALUR_PROFIL_LOKAL_BAWAAN if jalur_berkas is None else jalur_berkas).resolve()
    if jalur.suffix.lower() != ".json":
        raise ValueError("Berkas profil lokal harus berekstensi .json.")
    folder_data = DIREKTORI_DATA.resolve()
    if jalur.parent == folder_data or folder_data in jalur.parents:
        raise ValueError("Profil lokal tidak boleh disimpan ke dalam folder data/ Paper UTS.")
    return simpan_profil_lokal(data_profil, jalur)


def muat_keadaan_dari_profil(profil: Mapping[str, Any]) -> dict[str, Any]:
    daftar_kustom: list[KriteriaTambahan] = []
    indeks_maks = len(ID_KRITERIA)
    for item in profil.get("custom_criteria", ()):
        kode = str(item["criterion"]).strip()
        if kode.upper().startswith("C") and kode[1:].isdigit():
            indeks_maks = max(indeks_maks, int(kode[1:]))
        daftar_kustom.append(
            KriteriaTambahan(
                id_kriteria=kode,
                nama=str(item["name"]).strip(),
                satuan=str(item["unit"]).strip(),
                arah=str(item["direction"]).strip().lower(),
                jenis_aturan=str(item["rule_kind"]).strip(),
                nilai_awal=tuple(float(nilai) for nilai in item["initial_values"]),
                rasio_terhadap_kriteria_sebelumnya={
                    str(kunci): float(nilai)
                    for kunci, nilai in dict(item["comparisons"]).items()
                },
            )
        )

    id_kriteria_lengkap = (*ID_KRITERIA, *(k.id_kriteria for k in daftar_kustom))
    matriks = np.array(profil["matrix"], dtype=float, copy=True)
    kolom_tersimpan = {
        kode: matriks[:, indeks].astype(float).tolist()
        for indeks, kode in enumerate(id_kriteria_lengkap)
    }

    perbandingan_mentah = profil.get("base_pairwise")
    perbandingan_dasar: np.ndarray | None = None
    if perbandingan_mentah is not None:
        matriks_pw = np.array(perbandingan_mentah, dtype=float, copy=True)
        if not np.array_equal(matriks_pw, muat_matriks_perbandingan()):
            perbandingan_dasar = matriks_pw

    kondisi_mentah = profil.get("node_conditions")
    if kondisi_mentah is not None:
        kondisi_simpul = salin_kondisi_simpul(kondisi_mentah)
    else:
        kondisi_simpul = reset_kondisi_simpul()

    return {
        "scenario_id": str(profil["scenario_id"]),
        "custom_criteria": daftar_kustom,
        "next_custom_index": max(len(ID_KRITERIA) + 1, indeks_maks + 1),
        "saved_columns": kolom_tersimpan,
        "base_pairwise": perbandingan_dasar,
        "node_conditions": kondisi_simpul,
        "profile_name": str(profil.get("name", "")).strip(),
    }


def impor_profil_json(
    sumber: str | bytes | bytearray,
) -> tuple[dict[str, Any] | None, list[str]]:
    profil, kesalahan = urai_profil_json(sumber)
    if kesalahan or profil is None:
        return None, kesalahan
    return muat_keadaan_dari_profil(profil), []


def muat_profil_dasbor_lokal(
    jalur_berkas: Path | str | None = None,
) -> tuple[dict[str, Any] | None, list[str]]:
    jalur = JALUR_PROFIL_LOKAL_BAWAAN if jalur_berkas is None else jalur_berkas
    profil, kesalahan = muat_profil_lokal(jalur)
    if kesalahan or profil is None:
        return None, kesalahan
    return muat_keadaan_dari_profil(profil), []


def buat_kriteria_tambahan(
    *,
    id_kriteria: str,
    nama: str,
    satuan: str,
    arah: str,
    jenis_aturan: str,
    nilai_awal: Sequence[float],
    rasio_terhadap_kriteria_sebelumnya: Mapping[str, float],
    id_kriteria_sebelumnya: Sequence[str],
) -> tuple[KriteriaTambahan | None, list[str]]:
    kesalahan = validasi_definisi_kriteria_kustom(
        nama=nama,
        satuan=satuan,
        arah=arah,
        jenis_aturan=jenis_aturan,
    )

    id_baru = str(id_kriteria).strip()
    if not id_baru or id_baru in ID_KRITERIA or id_baru in id_kriteria_sebelumnya:
        kesalahan.append(f"ID kriteria '{id_baru}' tidak valid atau sudah digunakan.")
    if len(id_kriteria_sebelumnya) + 1 > JUMLAH_MAKSIMUM_KRITERIA:
        kesalahan.append(
            f"Jumlah maksimum kriteria aktif adalah {JUMLAH_MAKSIMUM_KRITERIA} (C1–C{JUMLAH_MAKSIMUM_KRITERIA})."
        )

    nilai_berurutan: tuple[float, ...] = ()
    if len(nilai_awal) != len(ID_ALTERNATIF):
        kesalahan.append(
            f"Nilai awal kriteria harus berisi {len(ID_ALTERNATIF)} angka (A1–A5)."
        )
    else:
        angka_valid: list[float] = []
        for id_paket, nilai_mentah in zip(ID_ALTERNATIF, nilai_awal):
            try:
                angka = float(nilai_mentah)
            except (TypeError, ValueError):
                kesalahan.append(f"{id_paket}, {id_baru} harus berupa angka hingga.")
                continue
            if not np.isfinite(angka):
                kesalahan.append(f"{id_paket}, {id_baru} harus berupa angka hingga.")
                continue
            angka_valid.append(angka)
        if not kesalahan:
            spesifikasi_aturan = ambil_spesifikasi_aturan(jenis_aturan)
            wajib_positif = (id_baru,) if jenis_aturan == "range_0_100" else ()
            kesalahan.extend(
                validasi_kinerja(
                    np.array(angka_valid, dtype=float).reshape(-1, 1),
                    id_kriteria=(id_baru,),
                    aturan_kustom={id_baru: spesifikasi_aturan},
                    kolom_wajib_positif=wajib_positif,
                )
            )
            nilai_berurutan = tuple(angka_valid)

    rasio_tersaring: dict[str, float] = {}
    for id_sebelumnya in id_kriteria_sebelumnya:
        rasio_mentah = rasio_terhadap_kriteria_sebelumnya.get(id_sebelumnya, 1.0)
        try:
            rasio = float(rasio_mentah)
        except (TypeError, ValueError):
            kesalahan.append(
                f"Perbandingan AHP {id_baru} terhadap {id_sebelumnya} harus berupa bilangan positif."
            )
            continue
        if not np.isfinite(rasio) or rasio <= 0.0:
            kesalahan.append(
                f"Perbandingan AHP {id_baru} terhadap {id_sebelumnya} harus lebih besar dari 0."
            )
            continue
        rasio_tersaring[id_sebelumnya] = rasio

    if kesalahan:
        return None, kesalahan

    spesifikasi = KriteriaTambahan(
        id_kriteria=id_baru,
        nama=str(nama).strip(),
        satuan=str(satuan).strip(),
        arah=str(arah).strip().lower(),
        jenis_aturan=jenis_aturan,
        nilai_awal=nilai_berurutan,
        rasio_terhadap_kriteria_sebelumnya=rasio_tersaring,
    )
    return spesifikasi, []


def perbarui_perbandingan_kriteria_tambahan(
    kriteria_tambahan: Sequence[KriteriaTambahan],
    id_kriteria_tujuan: str,
    rasio_baru: Mapping[str, float],
) -> list[KriteriaTambahan]:
    daftar_baru: list[KriteriaTambahan] = []
    for spesifikasi in kriteria_tambahan:
        if spesifikasi.id_kriteria != id_kriteria_tujuan:
            daftar_baru.append(spesifikasi)
            continue
        gabungan = dict(spesifikasi.rasio_terhadap_kriteria_sebelumnya)
        for id_sebelumnya, rasio_mentah in rasio_baru.items():
            rasio = float(rasio_mentah)
            if not np.isfinite(rasio) or rasio <= 0.0:
                raise ValueError(
                    f"Rasio perbandingan AHP {id_kriteria_tujuan} terhadap {id_sebelumnya} "
                    "harus positif hingga."
                )
            gabungan[id_sebelumnya] = rasio
        daftar_baru.append(replace(spesifikasi, rasio_terhadap_kriteria_sebelumnya=gabungan))
    return daftar_baru


def hapus_kriteria_tambahan(
    kriteria_tambahan: Sequence[KriteriaTambahan],
    id_kriteria_tujuan: str,
) -> list[KriteriaTambahan]:
    daftar_sisa: list[KriteriaTambahan] = []
    for spesifikasi in kriteria_tambahan:
        if spesifikasi.id_kriteria == id_kriteria_tujuan:
            continue
        rasio_tersaring = {
            id_sebelumnya: rasio
            for id_sebelumnya, rasio in spesifikasi.rasio_terhadap_kriteria_sebelumnya.items()
            if id_sebelumnya != id_kriteria_tujuan
        }
        daftar_sisa.append(
            replace(spesifikasi, rasio_terhadap_kriteria_sebelumnya=rasio_tersaring)
        )
    return daftar_sisa


def susun_kriteria_aktif(
    kriteria_dasar: Sequence[Mapping[str, str]],
    matriks_paper: np.ndarray,
    kriteria_tambahan: Sequence[KriteriaTambahan] = (),
    *,
    perbandingan_dasar: np.ndarray | None = None,
) -> KriteriaAktif:
    if perbandingan_dasar is None:
        perbandingan = muat_matriks_perbandingan()
    else:
        perbandingan = np.array(perbandingan_dasar, dtype=float, copy=True)
    daftar_kriteria = [dict(entri_data) for entri_data in kriteria_dasar]
    matriks = np.array(matriks_paper, dtype=float, copy=True)

    aturan_tambahan: dict[str, tuple[str, float | None, float | None]] = {}
    label_aturan_tambahan: dict[str, str] = {}
    wajib_positif: list[str] = []
    daftar_perbandingan: list[list[float]] = []
    kolom_tambahan: list[np.ndarray] = []

    id_terkumpul: list[str] = list(ID_KRITERIA)
    for spesifikasi in kriteria_tambahan:
        id_baru = spesifikasi.id_kriteria
        jenis_aturan = spesifikasi.jenis_aturan
        daftar_kriteria.append(spesifikasi.ke_kamus_kriteria())
        aturan_tambahan[id_baru] = ambil_spesifikasi_aturan(jenis_aturan)
        label_aturan_tambahan[id_baru] = LABEL_ATURAN_KUSTOM[jenis_aturan]
        if jenis_aturan == "range_0_100":
            wajib_positif.append(id_baru)
        rasio = spesifikasi.rasio_terhadap_kriteria_sebelumnya
        rasio_baris = [
            float(rasio.get(id_sebelumnya, 1.0)) for id_sebelumnya in id_terkumpul
        ]
        daftar_perbandingan.append(rasio_baris)
        kolom_tambahan.append(np.array(spesifikasi.nilai_awal, dtype=float).reshape(-1, 1))
        id_terkumpul.append(id_baru)

    if kriteria_tambahan:
        perbandingan = perluas_matriks_perbandingan(perbandingan, daftar_perbandingan)
        matriks = np.hstack([matriks, *kolom_tambahan])
    penanda_manfaat = buat_penanda_manfaat(daftar_kriteria, izinkan_tambahan=bool(kriteria_tambahan))

    return KriteriaAktif(
        kriteria=daftar_kriteria,
        id_kriteria=tuple(id_terkumpul),
        penanda_manfaat=penanda_manfaat,
        matriks_bawaan=matriks,
        matriks_perbandingan=perbandingan,
        aturan_tambahan=aturan_tambahan,
        label_aturan_tambahan=label_aturan_tambahan,
        kolom_wajib_positif=tuple(wajib_positif),
        jumlah_tambahan=len(kriteria_tambahan),
    )


def susun_baris_editor(
    matriks: np.ndarray,
    alternatif: Sequence[Mapping[str, str]],
    id_kriteria: Sequence[str] = ID_KRITERIA,
) -> list[dict[str, Any]]:
    nilai_matriks = np.asarray(matriks, dtype=float)
    baris: list[dict[str, Any]] = []
    for indeks_baris, paket in enumerate(alternatif):
        entri_baris: dict[str, Any] = {
            "Alternatif": paket["alternative"],
            "Paket": paket["name"],
        }
        for indeks_kolom, id_kolom in enumerate(id_kriteria):
            entri_baris[id_kolom] = float(nilai_matriks[indeks_baris, indeks_kolom])
        baris.append(entri_baris)
    return baris


def ambil_matriks_dari_baris(
    baris: Sequence[Mapping[str, Any]],
    *,
    id_alternatif: Sequence[str] = ID_ALTERNATIF,
    id_kriteria: Sequence[str] = ID_KRITERIA,
) -> np.ndarray:
    baris_urut = list(baris)
    baris_per_id: dict[str, Mapping[str, Any]] = {}
    for entri_baris in baris_urut:
        id_paket = str(entri_baris.get("Alternatif", "")).strip()
        if id_paket:
            baris_per_id[id_paket] = entri_baris

    matriks = np.full((len(id_alternatif), len(id_kriteria)), np.nan)
    pakai_id_baris = len(baris_per_id) == len(id_alternatif) and all(
        id_paket in baris_per_id for id_paket in id_alternatif
    )

    for indeks_baris, id_paket in enumerate(id_alternatif):
        if pakai_id_baris:
            entri_baris = baris_per_id[id_paket]
        elif indeks_baris < len(baris_urut):
            entri_baris = baris_urut[indeks_baris]
        else:
            continue

        for indeks_kolom, id_kolom in enumerate(id_kriteria):
            nilai_mentah = entri_baris.get(id_kolom)
            if isinstance(nilai_mentah, bool):
                continue
            try:
                matriks[indeks_baris, indeks_kolom] = float(nilai_mentah)
            except (TypeError, ValueError):
                continue
    return matriks


def matriks_berubah(
    matriks: np.ndarray,
    matriks_dasar: np.ndarray | None = None,
) -> bool:
    acuan = reset_kinerja() if matriks_dasar is None else matriks_dasar
    matriks_sekarang = np.asarray(matriks, dtype=float)
    if matriks_sekarang.shape != acuan.shape:
        return True
    if not np.all(np.isfinite(matriks_sekarang)):
        return True
    return not bool(np.array_equal(matriks_sekarang, acuan))


def ambil_skenario(
    modul_skenario: ModuleType | None = None,
) -> tuple[tuple[str, ...], dict[str, str], bool]:
    modul = modul_skenario if modul_skenario is not None else _coba_impor("prototype.scenarios")
    if modul is None:
        return ID_SKENARIO_CADANGAN, dict(LABEL_SKENARIO_CADANGAN), False

    id_mentah = getattr(modul, "ID_SKENARIO", getattr(modul, "SCENARIO_IDS", ID_SKENARIO_CADANGAN))
    label_mentah = getattr(
        modul, "LABEL_SKENARIO", getattr(modul, "SCENARIO_LABELS", LABEL_SKENARIO_CADANGAN)
    )
    id_daftar_skenario = tuple(str(kode) for kode in id_mentah)
    label_skenario = {kode: str(label_mentah.get(kode, kode)) for kode in id_daftar_skenario}
    return id_daftar_skenario, label_skenario, True


def ambil_catatan_skenario(
    id_skenario: str,
    modul_skenario: ModuleType | None = None,
    *,
    id_kriteria: Sequence[str] | None = None,
) -> str:
    modul = modul_skenario if modul_skenario is not None else _coba_impor("prototype.scenarios")
    catatan = getattr(modul, "catatan_skenario", None)
    nama_parameter = "id_kriteria"
    if catatan is None:
        catatan = getattr(modul, "scenario_note", None)
        nama_parameter = "criteria_ids"
    if catatan is None:
        return CATATAN_FOKUS_SKENARIO.get(id_skenario, "")

    if id_kriteria is not None and tuple(id_kriteria) != ID_KRITERIA:
        try:
            return str(catatan(id_skenario, **{nama_parameter: id_kriteria}))
        except TypeError:
            pass
    return str(catatan(id_skenario))


def _ubah_ke_vektor_bobot(
    bobot_mentah: Any,
    id_kriteria: Sequence[str] = ID_KRITERIA,
) -> np.ndarray:
    if isinstance(bobot_mentah, Mapping):
        return np.array([float(bobot_mentah[kode]) for kode in id_kriteria], dtype=float)
    return np.asarray(bobot_mentah, dtype=float)


def ambil_bobot(
    id_skenario: str,
    bobot_dasar: np.ndarray,
    modul_skenario: ModuleType | None = None,
    *,
    id_kriteria: Sequence[str] = ID_KRITERIA,
) -> tuple[np.ndarray, np.ndarray, bool, bool]:
    modul = modul_skenario if modul_skenario is not None else _coba_impor("prototype.scenarios")
    vektor_dasar = np.array(bobot_dasar, dtype=float, copy=True)
    daftar_id = tuple(id_kriteria)
    pakai_kriteria_tambahan = daftar_id != ID_KRITERIA

    hitung_bobot = getattr(modul, "bobot_aktif", None)
    nama_parameter = "id_kriteria"
    if hitung_bobot is None:
        hitung_bobot = getattr(modul, "active_weights", None)
        nama_parameter = "criteria_ids"
    if hitung_bobot is None:
        return vektor_dasar, vektor_dasar.copy(), False, id_skenario != "S0"

    opsi = {}
    if pakai_kriteria_tambahan:
        opsi[nama_parameter] = daftar_id
    bobot_s0 = _ubah_ke_vektor_bobot(hitung_bobot("S0", vektor_dasar, **opsi), daftar_id)
    bobot_aktif = _ubah_ke_vektor_bobot(
        hitung_bobot(id_skenario, vektor_dasar, **opsi), daftar_id
    )
    return bobot_s0, bobot_aktif, True, False


def muat_acuan_peringkat(
    jalur_acuan: Path | str = CSV_ACUAN_PERINGKAT,
) -> dict[tuple[str, str], HasilPeringkat]:
    hasil_per_skenario: dict[tuple[str, str], dict[str, tuple[float, int]]] = {}
    jalur = Path(jalur_acuan)
    with jalur.open(encoding="utf-8", newline="") as berkas:
        for entri_baris in csv.DictReader(berkas):
            kunci = (entri_baris["method"].strip().upper(), entri_baris["scenario"].strip())
            hasil_per_skenario.setdefault(kunci, {})[entri_baris["alternative"].strip()] = (
                float(entri_baris["score"]),
                int(entri_baris["rank"]),
            )

    hasil: dict[tuple[str, str], HasilPeringkat] = {}
    for (metode, id_skenario), per_alternatif in hasil_per_skenario.items():
        skor = np.array([per_alternatif[id_paket][0] for id_paket in ID_ALTERNATIF], dtype=float)
        peringkat = np.array([per_alternatif[id_paket][1] for id_paket in ID_ALTERNATIF], dtype=int)
        id_pemenang = tuple(id_paket for id_paket, posisi in zip(ID_ALTERNATIF, peringkat) if posisi == 1)
        hasil[(metode, id_skenario)] = HasilPeringkat(
            metode=metode,
            skor=skor,
            peringkat=peringkat,
            id_pemenang=id_pemenang,
        )
    return hasil


def _ambil_nilai_entri(entri: Any, nama_nilai: str) -> Any:
    if isinstance(entri, Mapping):
        return entri[nama_nilai]
    return entri


def _normalkan_hasil_metode(
    metode: str,
    keluaran: Any,
    id_alternatif: Sequence[str] = ID_ALTERNATIF,
) -> HasilPeringkat:
    if isinstance(keluaran, Mapping):
        if "scores" not in keluaran and "ranks" not in keluaran and all(
            id_paket in keluaran for id_paket in id_alternatif
        ):
            skor_mentah = peringkat_mentah = keluaran
        else:
            skor_mentah = keluaran["scores"]
            peringkat_mentah = keluaran["ranks"]
    elif isinstance(keluaran, HasilPeringkat):
        skor_mentah = keluaran.skor
        peringkat_mentah = keluaran.peringkat
    else:
        skor_mentah = keluaran.scores
        peringkat_mentah = keluaran.ranks

    if isinstance(skor_mentah, Mapping):
        skor = np.array(
            [float(_ambil_nilai_entri(skor_mentah[id_paket], "score")) for id_paket in id_alternatif],
            dtype=float,
        )
    else:
        skor = np.asarray(skor_mentah, dtype=float)

    if isinstance(peringkat_mentah, Mapping):
        peringkat = np.array(
            [int(_ambil_nilai_entri(peringkat_mentah[id_paket], "rank")) for id_paket in id_alternatif],
            dtype=int,
        )
    else:
        peringkat = np.asarray(peringkat_mentah, dtype=int)

    id_pemenang = tuple(id_paket for id_paket, posisi in zip(id_alternatif, peringkat) if posisi == 1)
    return HasilPeringkat(metode=metode, skor=skor, peringkat=peringkat, id_pemenang=id_pemenang)


def hitung_peringkat(
    matriks: np.ndarray,
    bobot: np.ndarray,
    penanda_manfaat: np.ndarray,
    id_skenario: str,
    *,
    id_kriteria: Sequence[str] = ID_KRITERIA,
    modul_peringkat: ModuleType | None = None,
    jalur_acuan: Path | str = CSV_ACUAN_PERINGKAT,
) -> tuple[HasilPeringkat | None, HasilPeringkat | None, bool]:
    modul = modul_peringkat if modul_peringkat is not None else _coba_impor("prototype.ranking")
    daftar_id = tuple(id_kriteria)
    pakai_kriteria_tambahan = daftar_id != ID_KRITERIA

    evaluasi = getattr(modul, "evaluasi", getattr(modul, "evaluate", None))
    if evaluasi is not None:
        hasil_evaluasi = evaluasi(matriks, bobot, penanda_manfaat)
        keluaran_topsis = hasil_evaluasi.get("TOPSIS") or hasil_evaluasi.get("topsis")
        keluaran_saw = hasil_evaluasi.get("SAW") or hasil_evaluasi.get("saw")
        topsis = None
        saw = None
        if keluaran_topsis is not None:
            topsis = _normalkan_hasil_metode("TOPSIS", keluaran_topsis)
        if keluaran_saw is not None:
            saw = _normalkan_hasil_metode("SAW", keluaran_saw)
        return topsis, saw, False

    hitung_topsis = getattr(modul, "skor_topsis", getattr(modul, "topsis_scores", None))
    hitung_saw = getattr(modul, "skor_saw", None)
    nama_parameter = "id_kriteria"
    if hitung_saw is None:
        hitung_saw = getattr(modul, "saw_scores", None)
        nama_parameter = "criteria_ids"
    urutkan = getattr(modul, "urutkan_skor", getattr(modul, "rank_scores", None))
    if hitung_topsis is not None and hitung_saw is not None and urutkan is not None:
        skor_topsis = hitung_topsis(matriks, bobot, penanda_manfaat)
        peringkat_topsis = urutkan(skor_topsis)

        opsi = {}
        if pakai_kriteria_tambahan:
            opsi[nama_parameter] = daftar_id
        try:
            skor_saw = hitung_saw(matriks, bobot, penanda_manfaat, **opsi)
        except TypeError:
            if not pakai_kriteria_tambahan:
                raise
            skor_saw = hitung_saw(matriks, bobot, penanda_manfaat)
        peringkat_saw = urutkan(skor_saw)

        topsis = _normalkan_hasil_metode(
            "TOPSIS", {"scores": skor_topsis, "ranks": peringkat_topsis}
        )
        saw = _normalkan_hasil_metode("SAW", {"scores": skor_saw, "ranks": peringkat_saw})
        return topsis, saw, False

    acuan = muat_acuan_peringkat(jalur_acuan)
    return acuan.get(("TOPSIS", id_skenario)), acuan.get(("SAW", id_skenario)), True


def susun_ringkasan_dasbor(
    matriks: np.ndarray,
    id_skenario: str,
    penanda_manfaat: np.ndarray,
    *,
    matriks_paper: np.ndarray | None = None,
    id_kriteria: Sequence[str] = ID_KRITERIA,
    aturan_tambahan: Mapping[str, tuple[str, float | None, float | None]] | None = None,
    kolom_wajib_positif: Sequence[str] = (),
    matriks_perbandingan: np.ndarray | None = None,
    jumlah_kriteria_tambahan: int = 0,
    alternatif: Sequence[Mapping[str, str]] | None = None,
    simpul_koridor: Sequence[Mapping[str, Any]] | None = None,
    alur_koridor: Sequence[Mapping[str, str]] | None = None,
    kondisi_simpul: Mapping[str, Mapping[str, object]] | None = None,
    id_pratinjau_alternatif: str | None = None,
    filter_moda: str | None = None,
    modul_skenario: ModuleType | None = None,
    modul_peringkat: ModuleType | None = None,
    jalur_acuan: Path | str = CSV_ACUAN_PERINGKAT,
) -> RingkasanDasbor:
    id_daftar_skenario, label_skenario, skenario_tersedia = ambil_skenario(
        modul_skenario=modul_skenario
    )
    id_terpilih = id_skenario if id_skenario in id_daftar_skenario else id_daftar_skenario[0]
    daftar_id = tuple(id_kriteria)
    if matriks_perbandingan is None:
        perbandingan_aktif = muat_matriks_perbandingan()
    else:
        perbandingan_aktif = np.array(matriks_perbandingan, dtype=float, copy=True)

    perlu_ahp_dinamis = (
        jumlah_kriteria_tambahan > 0
        or daftar_id != ID_KRITERIA
        or matriks_perbandingan is not None
    )
    if perlu_ahp_dinamis:
        hasil_ahp = hitung_ahp_dinamis(perbandingan_aktif, daftar_id)
        ri_ahp = ambil_indeks_acak(len(daftar_id))
    else:
        hasil_ahp = hitung_ahp(perbandingan_aktif)
        ri_ahp = RI_7

    bobot_s0, bobot_aktif, _, bobot_cadangan = ambil_bobot(
        id_terpilih,
        hasil_ahp.bobot,
        modul_skenario=modul_skenario,
        id_kriteria=daftar_id,
    )

    kesalahan = validasi_kinerja(
        matriks,
        id_kriteria=daftar_id,
        aturan_kustom=aturan_tambahan,
        kolom_wajib_positif=kolom_wajib_positif,
    )
    berubah = (
        jumlah_kriteria_tambahan > 0
        or matriks_berubah(matriks, matriks_dasar=matriks_paper)
    )
    pw_berubah = perbandingan_berubah(perbandingan_aktif)

    kondisi_dasar = muat_kondisi_simpul()
    kondisi_aktif = kondisi_dasar if kondisi_simpul is None else kondisi_simpul
    kesalahan_kondisi = validasi_kondisi_simpul(kondisi_aktif)
    kondisi_diubah = (
        False
        if kondisi_simpul is None
        else kondisi_simpul_berubah(kondisi_aktif, kondisi_dasar=kondisi_dasar)
    )

    topsis = None
    saw = None
    topsis_s0 = None
    if kesalahan:
        modul_hitung = (
            modul_peringkat
            if modul_peringkat is not None
            else _coba_impor("prototype.ranking")
        )
        peringkat_cadangan = modul_hitung is None
    else:
        topsis, saw, peringkat_cadangan = hitung_peringkat(
            matriks,
            bobot_aktif,
            penanda_manfaat,
            id_terpilih,
            id_kriteria=daftar_id,
            modul_peringkat=modul_peringkat,
            jalur_acuan=jalur_acuan,
        )
        topsis_s0 = topsis
        if id_terpilih != "S0":
            topsis_s0, _, _ = hitung_peringkat(
                matriks,
                bobot_s0,
                penanda_manfaat,
                "S0",
                id_kriteria=daftar_id,
                modul_peringkat=modul_peringkat,
                jalur_acuan=jalur_acuan,
            )

    peta: RekomendasiSpasial | None = None
    rekomendasi_titik: list[dict[str, Any]] | None = None
    peta_titik: PetaPerSimpul | None = None
    if topsis is not None:
        daftar_alternatif = list(alternatif) if alternatif is not None else muat_alternatif()
        if simpul_koridor is not None and alur_koridor is not None:
            data_simpul = list(simpul_koridor)
            data_alur = list(alur_koridor)
        else:
            data_simpul, data_alur = muat_data_acuan_peta()
        skor_per_id = {
            id_paket: float(topsis.skor[indeks]) for indeks, id_paket in enumerate(ID_ALTERNATIF)
        }
        peringkat_per_id = {
            id_paket: int(topsis.peringkat[indeks]) for indeks, id_paket in enumerate(ID_ALTERNATIF)
        }
        peta = buat_rekomendasi_spasial(
            topsis.id_pemenang,
            skor_per_id,
            peringkat_per_id,
            daftar_alternatif,
            data_simpul,
            data_alur,
            id_alternatif_pratinjau=id_pratinjau_alternatif,
            filter_moda=filter_moda,
        )
        if not kesalahan_kondisi:
            rekomendasi_titik = buat_rekomendasi_per_simpul(
                data_simpul,
                kondisi_aktif,
                [float(bobot) for bobot in bobot_aktif],
                daftar_id,
                [float(skor) for skor in topsis.skor],
                daftar_alternatif,
            )
            peta_titik = susun_peta_per_simpul(
                rekomendasi_titik,
                data_simpul,
                daftar_alternatif,
                filter_moda=filter_moda,
            )

    return RingkasanDasbor(
        id_daftar_skenario=id_daftar_skenario,
        label_skenario=label_skenario,
        id_skenario=id_terpilih,
        bobot_dasar=hasil_ahp.bobot,
        cr_dasar=hasil_ahp.cr,
        bobot_aktif=bobot_aktif,
        skenario_tersedia=skenario_tersedia,
        bobot_cadangan=bobot_cadangan,
        peringkat_cadangan=peringkat_cadangan,
        matriks_diubah=berubah,
        kesalahan_validasi=kesalahan,
        topsis=topsis,
        saw=saw,
        topsis_s0=topsis_s0,
        id_kriteria=daftar_id,
        jumlah_kriteria_tambahan=jumlah_kriteria_tambahan,
        ri_ahp=ri_ahp,
        perbandingan_ahp=perbandingan_aktif,
        cr_tidak_konsisten=bool(hasil_ahp.cr >= 0.10),
        peta=peta,
        perbandingan_diubah=pw_berubah,
        kondisi_simpul_diubah=kondisi_diubah,
        kesalahan_kondisi_simpul=kesalahan_kondisi,
        rekomendasi_per_simpul=rekomendasi_titik,
        peta_per_simpul=peta_titik,
    )


def format_baris_bobot(
    kriteria: Sequence[Mapping[str, str]],
    bobot_s0: np.ndarray,
    bobot_aktif: np.ndarray,
) -> list[dict[str, str]]:
    baris: list[dict[str, str]] = []
    for indeks, entri_kriteria in enumerate(kriteria):
        angka_dasar = float(bobot_s0[indeks])
        angka_aktif = float(bobot_aktif[indeks])
        selisih_bobot = angka_aktif - angka_dasar
        baris.append(
            {
                "Kriteria": entri_kriteria["criterion"],
                "Nama": entri_kriteria["name"],
                "Arah": entri_kriteria["direction"],
                "Bobot S0": f"{angka_dasar:.4f}",
                "Bobot Aktif": f"{angka_aktif:.4f}",
                "Selisih": f"{selisih_bobot:+.4f}",
            }
        )
    return baris


def susun_baris_matriks_ahp(
    matriks_perbandingan: np.ndarray,
    id_kriteria: Sequence[str],
) -> list[dict[str, str]]:
    nilai_matriks = np.asarray(matriks_perbandingan, dtype=float)
    baris: list[dict[str, str]] = []
    for indeks_baris, id_baris in enumerate(id_kriteria):
        entri: dict[str, str] = {"Kriteria": str(id_baris)}
        for indeks_kolom, id_kolom in enumerate(id_kriteria):
            nilai = nilai_matriks[indeks_baris, indeks_kolom]
            entri[str(id_kolom)] = f"{float(nilai):.4f}"
        baris.append(entri)
    return baris


def format_baris_peringkat(
    hasil_peringkat: HasilPeringkat,
    alternatif: Sequence[Mapping[str, str]],
    *,
    label_skor: str,
) -> list[dict[str, Any]]:
    jumlah_peringkat: dict[int, int] = {}
    for peringkat in hasil_peringkat.peringkat:
        angka_peringkat = int(peringkat)
        jumlah_peringkat[angka_peringkat] = jumlah_peringkat.get(angka_peringkat, 0) + 1

    paket_terurut = [
        (int(hasil_peringkat.peringkat[indeks]), indeks, paket)
        for indeks, paket in enumerate(alternatif)
    ]
    paket_terurut.sort()

    baris: list[dict[str, Any]] = []
    for angka_peringkat, indeks, paket in paket_terurut:
        seri = jumlah_peringkat[angka_peringkat] > 1
        if angka_peringkat == 1 and seri:
            status = "Peringkat 1 (seri)"
        elif angka_peringkat == 1:
            status = "Peringkat 1"
        elif seri:
            status = f"Seri peringkat {angka_peringkat}"
        else:
            status = "-"

        baris.append(
            {
                "Peringkat": angka_peringkat,
                "Status": status,
                "Alternatif": paket["alternative"],
                "Paket": paket["name"],
                label_skor: f"{float(hasil_peringkat.skor[indeks]):.4f}",
            }
        )
    return baris


def format_ringkasan_pemenang(
    hasil_peringkat: HasilPeringkat,
    alternatif: Sequence[Mapping[str, str]],
) -> tuple[bool, str]:
    nama_per_id = {paket["alternative"]: paket["name"] for paket in alternatif}
    indeks_pemenang = [
        indeks for indeks, peringkat in enumerate(hasil_peringkat.peringkat) if int(peringkat) == 1
    ]
    if not indeks_pemenang:
        return False, f"Tidak ada peringkat 1 terdeteksi untuk {hasil_peringkat.metode}."

    skor_pemenang = float(hasil_peringkat.skor[indeks_pemenang[0]])
    if len(indeks_pemenang) > 1:
        daftar_label = ", ".join(
            f"{ID_ALTERNATIF[indeks]} ({nama_per_id[ID_ALTERNATIF[indeks]]})"
            for indeks in indeks_pemenang
        )
        return (
            True,
            f"Peringkat 1 bersama (seri) pada {hasil_peringkat.metode}: {daftar_label} — "
            f"skor {skor_pemenang:.4f}.",
        )

    indeks_juara = indeks_pemenang[0]
    id_pemenang = ID_ALTERNATIF[indeks_juara]
    return (
        False,
        f"Peringkat 1 {hasil_peringkat.metode}: {id_pemenang} · {nama_per_id[id_pemenang]} "
        f"(skor {skor_pemenang:.4f}).",
    )


def susun_baris_grafik_pembanding(
    topsis_s0: HasilPeringkat,
    topsis_aktif: HasilPeringkat,
    id_skenario: str,
    label_skenario: Mapping[str, str],
) -> tuple[list[dict[str, Any]], list[str]]:
    label_s0 = label_skenario.get("S0", "S0 · Dasar")
    label_aktif = label_skenario.get(id_skenario, id_skenario)

    baris: list[dict[str, Any]] = []
    for indeks, id_paket in enumerate(ID_ALTERNATIF):
        entri: dict[str, Any] = {
            "Alternatif": id_paket,
            label_s0: round(float(topsis_s0.skor[indeks]), 4),
        }
        if id_skenario != "S0":
            entri[label_aktif] = round(float(topsis_aktif.skor[indeks]), 4)
        baris.append(entri)

    kolom_sumbu_y = [label_s0] if id_skenario == "S0" else [label_s0, label_aktif]
    return baris, kolom_sumbu_y


def susun_baris_acuan_kriteria(
    kriteria: Sequence[Mapping[str, str]],
    *,
    label_aturan_tambahan: Mapping[str, str] | None = None,
) -> list[dict[str, str]]:
    gabungan_label = dict(LABEL_ATURAN_KRITERIA)
    if label_aturan_tambahan:
        gabungan_label.update(label_aturan_tambahan)
    return [
        {
            "Kriteria": entri_data["criterion"],
            "Nama": entri_data["name"],
            "Satuan": entri_data["unit"],
            "Arah": entri_data["direction"],
            "Rentang / Aturan Input": gabungan_label.get(entri_data["criterion"], "-"),
        }
        for entri_data in kriteria
    ]


__all__ = [
    "KriteriaAktif",
    "JALUR_PROFIL_LOKAL_BAWAAN",
    "LABEL_ATURAN_KRITERIA",
    "LABEL_SKOR_KONDISI_SIMPUL",
    "MODE_PETA",
    "NILAI_BAWAAN_ATURAN_KUSTOM",
    "LABEL_ATURAN_KUSTOM",
    "KriteriaTambahan",
    "CSV_ACUAN_PERINGKAT",
    "PetaPerSimpul",
    "RingkasanDasbor",
    "ID_SKENARIO_CADANGAN",
    "LABEL_SKENARIO_CADANGAN",
    "JUMLAH_MAKSIMUM_KRITERIA",
    "HasilPeringkat",
    "NILAI_PER_LABEL_SAATY",
    "LABEL_SKALA_SAATY",
    "PILIHAN_SKALA_SAATY",
    "CATATAN_FOKUS_SKENARIO",
    "susun_kriteria_aktif",
    "susun_baris_editor_kondisi_simpul",
    "susun_baris_matriks_ahp",
    "susun_baris_grafik_pembanding",
    "susun_baris_acuan_kriteria",
    "susun_peta_per_simpul",
    "buat_kriteria_tambahan",
    "susun_ringkasan_dasbor",
    "susun_baris_editor",
    "hitung_peringkat",
    "ambil_kondisi_simpul_dari_baris",
    "ambil_matriks_dari_baris",
    "format_baris_peringkat",
    "format_ringkasan_pemenang",
    "format_baris_bobot",
    "impor_profil_json",
    "kondisi_simpul_berubah",
    "matriks_berubah",
    "muat_acuan_peringkat",
    "muat_data_acuan",
    "muat_data_acuan_peta",
    "muat_keadaan_dari_profil",
    "muat_profil_dasbor_lokal",
    "perbandingan_berubah",
    "profil_lokal_tersedia",
    "hapus_kriteria_tambahan",
    "salin_kondisi_simpul",
    "siapkan_ekspor_profil",
    "simpan_profil_dasbor_lokal",
    "ambil_catatan_skenario",
    "ambil_skenario",
    "ambil_bobot",
    "cari_label_saaty",
    "perbarui_perbandingan_kriteria_tambahan",
    "perbarui_sel_perbandingan",
]
