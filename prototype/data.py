from __future__ import annotations

import csv
from pathlib import Path
from typing import Mapping, Sequence

import numpy as np

ID_ALTERNATIF: tuple[str, ...] = ("A1", "A2", "A3", "A4", "A5")
ID_KRITERIA: tuple[str, ...] = ("C1", "C2", "C3", "C4", "C5", "C6", "C7")
ID_SIMPUL: tuple[str, ...] = (
    "N1", "N2", "N3", "N4", "N5", "N6",
    "N7", "N8", "N9", "N10", "N11", "N12",
)
KOLOM_KONDISI_SIMPUL: tuple[str, ...] = (
    "congestion_score",
    "pedestrian_conflict_score",
    "dropoff_disorder_score",
    "feeder_gap_score",
    "implementation_complexity",
)

DIREKTORI_DATA: Path = Path(__file__).resolve().parents[1] / "data"
CSV_ALTERNATIF_BAWAAN: Path = DIREKTORI_DATA / "alternatives.csv"
CSV_KRITERIA_BAWAAN: Path = DIREKTORI_DATA / "criteria.csv"
CSV_KINERJA_BAWAAN: Path = DIREKTORI_DATA / "performance.csv"
CSV_KONDISI_SIMPUL_BAWAAN: Path = DIREKTORI_DATA / "corridor_node_conditions.csv"

_ARAH_VALID: frozenset[str] = frozenset({"benefit", "cost"})


def _baca_baris_csv(jalur_csv: Path | str, *, kolom_kunci: str) -> list[dict[str, str]]:
    jalur = Path(jalur_csv)
    if not jalur.is_file():
        raise FileNotFoundError(f"Berkas CSV tidak ditemukan: {jalur}")

    with jalur.open(encoding="utf-8-sig", newline="") as berkas:
        pembaca = csv.DictReader(berkas)
        judul_kolom = pembaca.fieldnames or []
        if kolom_kunci not in judul_kolom:
            raise ValueError(
                f"Kolom '{kolom_kunci}' tidak ditemukan pada berkas {jalur.name}."
            )
        baris = list(pembaca)

    if not baris:
        raise ValueError(f"Berkas {jalur.name} tidak berisi satu baris data pun.")
    return baris


def _periksa_urutan_id(
    daftar_id: Sequence[str],
    acuan: Sequence[str],
    *,
    nama_berkas: str,
) -> None:
    if tuple(daftar_id) == tuple(acuan):
        return

    id_tercatat: set[str] = set()
    for indeks, id_baris in enumerate(daftar_id):
        if id_baris in id_tercatat:
            raise ValueError(
                f"ID duplikat pada {nama_berkas}: '{id_baris}' muncul lebih dari sekali."
            )
        id_tercatat.add(id_baris)
        if indeks >= len(acuan) or id_baris != acuan[indeks]:
            id_seharusnya = acuan[indeks] if indeks < len(acuan) else "-"
            raise ValueError(
                f"Urutan ID salah pada baris {indeks + 2} berkas {nama_berkas}: "
                f"diterima '{id_baris}', diharapkan '{id_seharusnya}'. "
                f"Urutan baku: {', '.join(acuan)}."
            )
    raise ValueError(
        f"Jumlah baris pada {nama_berkas} harus {len(acuan)}, diterima {len(daftar_id)}."
    )


def _periksa_kolom_wajib(baris: Sequence[dict[str, str]], kolom: str, *, nama_berkas: str) -> None:
    for indeks, baris in enumerate(baris, start=1):
        nilai_mentah = baris.get(kolom)
        if nilai_mentah is None or nilai_mentah.strip() == "":
            raise ValueError(
                f"Kolom '{kolom}' kosong pada baris {indeks} berkas {nama_berkas}."
            )


def muat_alternatif(
    jalur_csv: Path | str = CSV_ALTERNATIF_BAWAAN,
) -> list[dict[str, str]]:
    jalur = Path(jalur_csv)
    baris = _baca_baris_csv(jalur, kolom_kunci="alternative")
    for kolom in ("alternative", "name", "description"):
        _periksa_kolom_wajib(baris, kolom, nama_berkas=jalur.name)

    alternatif = [
        {
            "alternative": baris["alternative"].strip(),
            "name": baris["name"].strip(),
            "description": baris["description"].strip(),
        }
        for baris in baris
    ]

    _periksa_urutan_id(
        [entri["alternative"] for entri in alternatif], ID_ALTERNATIF, nama_berkas=jalur.name
    )
    return alternatif


def muat_kriteria(jalur_csv: Path | str = CSV_KRITERIA_BAWAAN) -> list[dict[str, str]]:
    jalur = Path(jalur_csv)
    baris = _baca_baris_csv(jalur, kolom_kunci="criterion")
    for kolom in ("criterion", "name", "unit", "direction"):
        _periksa_kolom_wajib(baris, kolom, nama_berkas=jalur.name)

    kriteria = [
        {
            "criterion": baris["criterion"].strip(),
            "name": baris["name"].strip(),
            "unit": baris["unit"].strip(),
            "direction": baris["direction"].strip().lower(),
        }
        for baris in baris
    ]

    _periksa_urutan_id(
        [entri["criterion"] for entri in kriteria], ID_KRITERIA, nama_berkas=jalur.name
    )

    arah_tidak_valid = [
        f"{entri['criterion']}={entri['direction']}"
        for entri in kriteria
        if entri["direction"] not in _ARAH_VALID
    ]
    if arah_tidak_valid:
        raise ValueError(
            "Arah kriteria hanya boleh 'benefit' atau 'cost'; "
            f"nilai tidak dikenal: {', '.join(arah_tidak_valid)} pada {jalur.name}."
        )
    return kriteria


def buat_penanda_manfaat(
    kriteria: Sequence[dict[str, str]],
    *,
    izinkan_tambahan: bool = False,
) -> np.ndarray:
    if izinkan_tambahan:
        if len(kriteria) < len(ID_KRITERIA):
            raise ValueError(
                f"Jumlah kriteria minimal {len(ID_KRITERIA)}, diterima {len(kriteria)}."
            )
    elif len(kriteria) != len(ID_KRITERIA):
        raise ValueError(
            f"Jumlah kriteria harus {len(ID_KRITERIA)}, diterima {len(kriteria)}."
        )

    penanda_manfaat: list[bool] = []
    for indeks, entri in enumerate(kriteria, start=1):
        if "direction" not in entri:
            raise ValueError(
                f"Kriteria pada urutan {indeks} tidak memiliki kunci 'direction'."
            )
        arah = str(entri["direction"]).strip().lower()
        if arah not in _ARAH_VALID:
            label = entri.get("criterion", f"urutan {indeks}")
            raise ValueError(
                "Arah kriteria hanya boleh 'benefit' atau 'cost'; "
                f"{label} bernilai '{entri['direction']}'."
            )
        penanda_manfaat.append(arah == "benefit")

    return np.array(penanda_manfaat, dtype=bool)


def muat_penanda_manfaat(jalur_csv: Path | str = CSV_KRITERIA_BAWAAN) -> np.ndarray:
    return buat_penanda_manfaat(muat_kriteria(jalur_csv))


def muat_kinerja(
    jalur_csv: Path | str = CSV_KINERJA_BAWAAN,
) -> np.ndarray:
    jalur = Path(jalur_csv)
    baris = _baca_baris_csv(jalur, kolom_kunci="alternative")

    daftar_id = [(baris.get("alternative") or "").strip() for baris in baris]
    _periksa_urutan_id(daftar_id, ID_ALTERNATIF, nama_berkas=jalur.name)

    baris_pertama = baris[0]
    kolom_kurang = [
        id_kriteria for id_kriteria in ID_KRITERIA if id_kriteria not in baris_pertama
    ]
    if kolom_kurang:
        raise ValueError(
            f"Kolom {', '.join(kolom_kurang)} tidak ada pada berkas {jalur.name}."
        )

    matriks = np.empty((len(ID_ALTERNATIF), len(ID_KRITERIA)), dtype=float)
    for indeks_baris, (id_alternatif, baris) in enumerate(zip(daftar_id, baris)):
        for indeks_kolom, id_kriteria in enumerate(ID_KRITERIA):
            nilai_mentah = baris.get(id_kriteria)
            if nilai_mentah is None or nilai_mentah.strip() == "":
                raise ValueError(
                    f"Nilai kosong pada sel ({id_alternatif}, {id_kriteria}) "
                    f"berkas {jalur.name}."
                )
            try:
                nilai = float(nilai_mentah)
            except ValueError as penyebab:
                raise ValueError(
                    f"Nilai bukan angka pada sel ({id_alternatif}, {id_kriteria}): "
                    f"{nilai_mentah!r}."
                ) from penyebab
            matriks[indeks_baris, indeks_kolom] = nilai

    return matriks


_ATURAN_KRITERIA: dict[str, tuple[str, float | None, float | None]] = {
    "C1": ("positive", None, None),
    "C2": ("positive", None, None),
    "C3": ("range", 0.0, 100.0),
    "C4": ("range", 1.0, 5.0),
    "C5": ("range", 0.0, 100.0),
    "C6": ("range", 1.0, 5.0),
    "C7": ("range", 1.0, 5.0),
}

SPESIFIKASI_ATURAN_KUSTOM: dict[str, tuple[str, float | None, float | None]] = {
    "range_1_5": ("range", 1.0, 5.0),
    "positive": ("positive", None, None),
    "range_0_100": ("range", 0.0, 100.0),
}

LABEL_ATURAN_KUSTOM: dict[str, str] = {
    "range_1_5": "1–5 (boleh pecahan)",
    "positive": "> 0",
    "range_0_100": "0–100 (minimal satu > 0)",
}

NILAI_BAWAAN_ATURAN_KUSTOM: dict[str, float] = {
    "range_1_5": 3.0,
    "positive": 10.0,
    "range_0_100": 50.0,
}

_KOLOM_WAJIB_POSITIF: frozenset[str] = frozenset({"C3", "C5"})


def ambil_spesifikasi_aturan(jenis_aturan: str) -> tuple[str, float | None, float | None]:
    if jenis_aturan not in SPESIFIKASI_ATURAN_KUSTOM:
        pilihan = ", ".join(SPESIFIKASI_ATURAN_KUSTOM)
        raise ValueError(
            f"Aturan validasi kriteria kustom tidak dikenal: {jenis_aturan!r}. Pilihan: {pilihan}."
        )
    return SPESIFIKASI_ATURAN_KUSTOM[jenis_aturan]


def validasi_definisi_kriteria_kustom(
    *,
    nama: str,
    satuan: str,
    arah: str,
    jenis_aturan: str,
) -> list[str]:
    pesan_kesalahan: list[str] = []
    if not str(nama).strip():
        pesan_kesalahan.append("Nama kriteria tambahan wajib diisi.")
    if not str(satuan).strip():
        pesan_kesalahan.append("Satuan kriteria tambahan wajib diisi.")
    arah_baku = str(arah).strip().lower()
    if arah_baku not in _ARAH_VALID:
        pesan_kesalahan.append("Arah kriteria tambahan harus 'benefit' atau 'cost'.")
    if jenis_aturan not in SPESIFIKASI_ATURAN_KUSTOM:
        pesan_kesalahan.append(f"Aturan rentang '{jenis_aturan}' tidak dikenal.")
    elif arah_baku == "cost" and jenis_aturan == "range_0_100":
        pesan_kesalahan.append(
            "Kriteria berarah 'cost' tidak dapat menggunakan rentang 0–100 karena "
            "normalisasi SAW cost (min / nilai) melarang nilai 0. Pilih '1–5' atau '> 0'."
        )
    return pesan_kesalahan


def validasi_kinerja(
    matriks: np.ndarray | Sequence[Sequence[float]],
    *,
    id_alternatif: Sequence[str] = ID_ALTERNATIF,
    id_kriteria: Sequence[str] = ID_KRITERIA,
    aturan_kustom: Mapping[str, tuple[str, float | None, float | None]] | None = None,
    kolom_wajib_positif: Sequence[str] = (),
) -> list[str]:
    jumlah_baris = len(id_alternatif)
    jumlah_kolom = len(id_kriteria)
    bentuk_seharusnya = (jumlah_baris, jumlah_kolom)
    pesan_ukuran = (
        f"Matriks kinerja harus berukuran {jumlah_baris}x{jumlah_kolom} "
        "dengan angka nyata pada setiap sel."
    )

    aturan = dict(_ATURAN_KRITERIA)
    if aturan_kustom:
        aturan.update(aturan_kustom)
    wajib_positif = _KOLOM_WAJIB_POSITIF | frozenset(kolom_wajib_positif)

    kriteria_tanpa_aturan = [kriteria for kriteria in id_kriteria if kriteria not in aturan]
    if kriteria_tanpa_aturan:
        raise ValueError(
            f"Aturan validasi belum tersedia untuk kriteria: {', '.join(kriteria_tanpa_aturan)}."
        )

    try:
        bentuk_asli = np.asarray(matriks)
    except (TypeError, ValueError):
        return [pesan_ukuran]
    if bentuk_asli.dtype.kind == "c":
        return [
            "Matriks kinerja harus berisi angka nyata, bukan bilangan kompleks."
        ]

    try:
        angka = np.array(matriks, dtype=float, copy=True)
    except (TypeError, ValueError, OverflowError):
        return [pesan_ukuran]

    if angka.shape != bentuk_seharusnya:
        if angka.ndim != 2:
            return [
                f"Matriks kinerja harus berukuran {jumlah_baris}x{jumlah_kolom}."
            ]
        return [
            f"Matriks kinerja harus berukuran {jumlah_baris}x{jumlah_kolom}, "
            f"diterima {angka.shape[0]}x{angka.shape[1]}."
        ]

    sel_tidak_hingga = np.argwhere(~np.isfinite(angka))
    if len(sel_tidak_hingga) > 0:
        return [
            f"{id_alternatif[indeks_baris]}, {id_kriteria[indeks_kolom]} "
            "harus berupa angka hingga."
            for indeks_baris, indeks_kolom in sel_tidak_hingga
        ]

    pesan_kesalahan: list[str] = []

    for kode_kriteria, kolom in zip(id_kriteria, angka.T):
        jenis, batas_bawah, batas_atas = aturan[kode_kriteria]

        if jenis == "positive":
            for kode_alternatif, nilai in zip(id_alternatif, kolom):
                if nilai <= 0.0:
                    pesan_kesalahan.append(
                        f"{kode_alternatif}, {kode_kriteria} harus lebih besar dari 0 "
                        f"(diterima {nilai:g})."
                    )
            continue

        assert batas_bawah is not None and batas_atas is not None
        for kode_alternatif, nilai in zip(id_alternatif, kolom):
            if not batas_bawah <= nilai <= batas_atas:
                pesan_kesalahan.append(
                    f"{kode_alternatif}, {kode_kriteria} harus di antara "
                    f"{batas_bawah:g} dan {batas_atas:g} (diterima {nilai:g})."
                )

        if kode_kriteria in wajib_positif and kolom.max() <= 0.0:
            pesan_kesalahan.append(
                f"{kode_kriteria} harus memiliki minimal satu nilai positif."
            )

    return pesan_kesalahan


def reset_kinerja(
    jalur_csv: Path | str = CSV_KINERJA_BAWAAN,
) -> np.ndarray:
    return muat_kinerja(jalur_csv)


def _ubah_ke_angka_simpul(nilai_mentah: object) -> tuple[float | None, bool]:
    if isinstance(nilai_mentah, bool) or nilai_mentah is None:
        return None, False
    if isinstance(nilai_mentah, complex):
        return None, False
    try:
        angka = float(nilai_mentah)
    except (TypeError, ValueError, OverflowError):
        return None, False
    if not np.isfinite(angka):
        return None, False
    return angka, True


def muat_kondisi_simpul(
    jalur_csv: Path | str = CSV_KONDISI_SIMPUL_BAWAAN,
) -> dict[str, dict[str, float]]:
    jalur = Path(jalur_csv)
    daftar_baris = _baca_baris_csv(jalur, kolom_kunci="node_id")

    daftar_id = [(baris.get("node_id") or "").strip() for baris in daftar_baris]
    _periksa_urutan_id(daftar_id, ID_SIMPUL, nama_berkas=jalur.name)

    kolom_kurang = [
        kolom for kolom in KOLOM_KONDISI_SIMPUL if kolom not in daftar_baris[0]
    ]
    if kolom_kurang:
        raise ValueError(
            f"Kolom {', '.join(kolom_kurang)} tidak ada pada berkas {jalur.name}."
        )

    hasil: dict[str, dict[str, float]] = {}
    for id_simpul, baris in zip(daftar_id, daftar_baris):
        skor_simpul: dict[str, float] = {}
        for kolom in KOLOM_KONDISI_SIMPUL:
            nilai_mentah = baris.get(kolom)
            if nilai_mentah is None or nilai_mentah.strip() == "":
                raise ValueError(
                    f"Nilai kosong pada sel ({id_simpul}, {kolom}) berkas {jalur.name}."
                )
            try:
                nilai = float(nilai_mentah)
            except ValueError as penyebab:
                raise ValueError(
                    f"Nilai bukan angka pada sel ({id_simpul}, {kolom}): {nilai_mentah!r}."
                ) from penyebab
            if not np.isfinite(nilai) or not 1.0 <= nilai <= 5.0:
                raise ValueError(
                    f"{id_simpul}, {kolom} harus di antara 1 dan 5 (diterima {nilai!r})."
                )
            skor_simpul[kolom] = nilai
        hasil[id_simpul] = skor_simpul

    return hasil


def validasi_kondisi_simpul(
    kondisi_per_simpul: Mapping[str, Mapping[str, object]],
) -> list[str]:
    if not isinstance(kondisi_per_simpul, Mapping):
        return ["Data kondisi 12 titik harus berupa pemetaan per ID simpul (N1–N12)."]

    pesan_kesalahan: list[str] = []
    simpul_tak_dikenal = [
        str(kunci) for kunci in kondisi_per_simpul if str(kunci) not in ID_SIMPUL
    ]
    if simpul_tak_dikenal:
        pesan_kesalahan.append(
            f"ID simpul tidak dikenal pada kondisi titik: {', '.join(simpul_tak_dikenal)}."
        )

    for id_simpul in ID_SIMPUL:
        entri = kondisi_per_simpul.get(id_simpul)
        if not isinstance(entri, Mapping):
            pesan_kesalahan.append(
                f"Data kondisi untuk simpul {id_simpul} tidak ditemukan atau tidak valid."
            )
            continue

        for kolom in KOLOM_KONDISI_SIMPUL:
            if kolom not in entri:
                pesan_kesalahan.append(
                    f"Kolom {kolom} belum diisi pada simpul {id_simpul}."
                )
                continue
            angka, valid = _ubah_ke_angka_simpul(entri[kolom])
            if not valid or angka is None:
                pesan_kesalahan.append(
                    f"{id_simpul}, {kolom} harus berupa angka hingga."
                )
                continue
            if not 1.0 <= angka <= 5.0:
                pesan_kesalahan.append(
                    f"{id_simpul}, {kolom} harus di antara 1 dan 5 (diterima {angka:g})."
                )

    return pesan_kesalahan


def reset_kondisi_simpul(
    jalur_csv: Path | str = CSV_KONDISI_SIMPUL_BAWAAN,
) -> dict[str, dict[str, float]]:
    return muat_kondisi_simpul(jalur_csv)


__all__ = [
    "ID_ALTERNATIF",
    "ID_KRITERIA",
    "ID_SIMPUL",
    "KOLOM_KONDISI_SIMPUL",
    "NILAI_BAWAAN_ATURAN_KUSTOM",
    "LABEL_ATURAN_KUSTOM",
    "SPESIFIKASI_ATURAN_KUSTOM",
    "DIREKTORI_DATA",
    "CSV_ALTERNATIF_BAWAAN",
    "CSV_KRITERIA_BAWAAN",
    "CSV_KINERJA_BAWAAN",
    "CSV_KONDISI_SIMPUL_BAWAAN",
    "buat_penanda_manfaat",
    "muat_alternatif",
    "muat_penanda_manfaat",
    "muat_kriteria",
    "muat_kinerja",
    "muat_kondisi_simpul",
    "reset_kinerja",
    "reset_kondisi_simpul",
    "ambil_spesifikasi_aturan",
    "validasi_definisi_kriteria_kustom",
    "validasi_kinerja",
    "validasi_kondisi_simpul",
]
