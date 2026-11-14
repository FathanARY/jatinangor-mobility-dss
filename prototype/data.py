"""Loader dan validasi data default untuk DSS Mobilitas Jatinangor.

Modul ini adalah milik Peran 1 (Data & validasi). Isinya murni Python: tidak
mengimpor Streamlit, tidak menyimpan state global yang bisa berubah, dan selalu
mengembalikan nilai dengan presisi float penuh.

Urutan ID selalu mengikuti urutan CSV, yaitu A1-A5 untuk alternatif dan C1-C7
untuk kriteria. Modul perankingan mengindeks kolom matriks secara posisional,
jadi urutan ini adalah kontrak, bukan detail tampilan.
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Sequence

import numpy as np

ALTERNATIVE_IDS: tuple[str, ...] = ("A1", "A2", "A3", "A4", "A5")
CRITERIA_IDS: tuple[str, ...] = ("C1", "C2", "C3", "C4", "C5", "C6", "C7")

DATA_DIR: Path = Path(__file__).resolve().parents[1] / "data"
DEFAULT_ALTERNATIVES_CSV: Path = DATA_DIR / "alternatives.csv"
DEFAULT_CRITERIA_CSV: Path = DATA_DIR / "criteria.csv"
DEFAULT_PERFORMANCE_CSV: Path = DATA_DIR / "performance.csv"

_VALID_DIRECTIONS: frozenset[str] = frozenset({"benefit", "cost"})


def _read_rows(csv_path: Path | str, *, key_column: str) -> list[dict[str, str]]:
    """Baca seluruh baris CSV UTF-8 menjadi daftar dict dan pastikan kolom kunci ada."""
    path = Path(csv_path)
    if not path.is_file():
        raise FileNotFoundError(f"Berkas CSV tidak ditemukan: {path}")

    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        fieldnames = reader.fieldnames or []
        if key_column not in fieldnames:
            raise ValueError(
                f"Kolom '{key_column}' tidak ditemukan pada berkas {path.name}."
            )
        rows = [dict(row) for row in reader]

    if not rows:
        raise ValueError(f"Berkas {path.name} tidak berisi satu baris data pun.")
    return rows


def _require_column(rows: Sequence[dict[str, str]], column: str, *, filename: str) -> None:
    """Pastikan setiap baris memiliki isi untuk kolom tertentu."""
    for index, row in enumerate(rows, start=1):
        raw_value = row.get(column)
        if raw_value is None or raw_value.strip() == "":
            raise ValueError(
                f"Kolom '{column}' kosong pada baris {index} berkas {filename}."
            )


def load_alternatives(
    csv_path: Path | str = DEFAULT_ALTERNATIVES_CSV,
) -> list[dict[str, str]]:
    """Muat lima paket intervensi A1-A5 beserta nama dan deskripsinya.

    Baris dikembalikan sesuai urutan CSV. Setiap dict berisi kunci
    ``alternative``, ``name``, dan ``description``.
    """
    path = Path(csv_path)
    rows = _read_rows(path, key_column="alternative")
    for column in ("alternative", "name", "description"):
        _require_column(rows, column, filename=path.name)

    alternatives = [
        {
            "alternative": row["alternative"].strip(),
            "name": row["name"].strip(),
            "description": row["description"].strip(),
        }
        for row in rows
    ]

    identifiers = tuple(item["alternative"] for item in alternatives)
    if identifiers != ALTERNATIVE_IDS:
        raise ValueError(
            "Alternatif harus berurutan tepat A1-A5, "
            f"diterima {identifiers} pada {path.name}."
        )
    return alternatives


def load_criteria(csv_path: Path | str = DEFAULT_CRITERIA_CSV) -> list[dict[str, str]]:
    """Muat definisi tujuh kriteria C1-C7 sesuai urutan CSV.

    Setiap dict berisi ``criterion``, ``name``, ``unit``, dan ``direction``.
    Nilai ``direction`` hanya boleh ``benefit`` atau ``cost``.
    """
    path = Path(csv_path)
    rows = _read_rows(path, key_column="criterion")
    for column in ("criterion", "name", "unit", "direction"):
        _require_column(rows, column, filename=path.name)

    criteria = [
        {
            "criterion": row["criterion"].strip(),
            "name": row["name"].strip(),
            "unit": row["unit"].strip(),
            "direction": row["direction"].strip().lower(),
        }
        for row in rows
    ]

    identifiers = tuple(item["criterion"] for item in criteria)
    if identifiers != CRITERIA_IDS:
        raise ValueError(
            "Kriteria harus berurutan tepat C1-C7, "
            f"diterima {identifiers} pada {path.name}."
        )

    invalid = [
        f"{item['criterion']}={item['direction']}"
        for item in criteria
        if item["direction"] not in _VALID_DIRECTIONS
    ]
    if invalid:
        raise ValueError(
            "Arah kriteria hanya boleh 'benefit' atau 'cost'; "
            f"nilai tidak dikenal: {', '.join(invalid)} pada {path.name}."
        )
    return criteria


def benefit_mask_from_criteria(criteria: Sequence[dict[str, str]]) -> np.ndarray:
    """Turunkan mask boolean kriteria benefit dari daftar definisi kriteria.

    Nilai ``True`` menandai kriteria benefit, ``False`` menandai cost. Arah
    selalu dibaca dari data, tidak pernah di-hardcode, agar perubahan pada
    ``data/criteria.csv`` langsung terpakai tanpa menyunting kode.
    """
    directions = [item["direction"] for item in criteria]
    if len(directions) != len(CRITERIA_IDS):
        raise ValueError(
            f"Jumlah kriteria harus {len(CRITERIA_IDS)}, diterima {len(directions)}."
        )
    return np.array([direction == "benefit" for direction in directions], dtype=bool)


def load_benefit_mask(csv_path: Path | str = DEFAULT_CRITERIA_CSV) -> np.ndarray:
    """Muat mask arah kriteria C1-C7 langsung dari ``data/criteria.csv``."""
    return benefit_mask_from_criteria(load_criteria(csv_path))


def load_performance(
    csv_path: Path | str = DEFAULT_PERFORMANCE_CSV,
) -> np.ndarray:
    """Muat matriks kinerja 5x7 dari CSV sebagai ``numpy.ndarray`` float.

    Baris mengikuti urutan A1-A5 dan kolom mengikuti urutan C1-C7. Sel yang
    kosong atau bukan angka ditolak dengan pesan yang menyebut sel tersebut.
    Validasi rentang nilai bukan tanggung jawab fungsi ini; gunakan
    :func:`validate_performance` untuk memeriksa isi matriks.
    """
    path = Path(csv_path)
    rows = _read_rows(path, key_column="alternative")

    identifiers = tuple((row.get("alternative") or "").strip() for row in rows)
    if identifiers != ALTERNATIVE_IDS:
        raise ValueError(
            "Alternatif harus berurutan tepat A1-A5, "
            f"diterima {identifiers} pada {path.name}."
        )

    matrix = np.empty((len(ALTERNATIVE_IDS), len(CRITERIA_IDS)), dtype=float)
    for row_index, (alternative_id, row) in enumerate(zip(identifiers, rows)):
        for column_index, criterion_id in enumerate(CRITERIA_IDS):
            if criterion_id not in row:
                raise ValueError(
                    f"Kolom {criterion_id} tidak ada pada berkas {path.name}."
                )
            raw_value = row.get(criterion_id)
            if raw_value is None or raw_value.strip() == "":
                raise ValueError(
                    f"Nilai kosong pada sel ({alternative_id}, {criterion_id}) "
                    f"berkas {path.name}."
                )
            try:
                value = float(raw_value)
            except ValueError as exc:
                raise ValueError(
                    f"Nilai bukan angka pada sel ({alternative_id}, {criterion_id}): "
                    f"{raw_value!r}."
                ) from exc
            matrix[row_index, column_index] = value

    return matrix


def _format_number(value: float) -> str:
    """Format angka untuk pesan kesalahan tanpa nol berlebih di belakang koma."""
    return f"{value:g}"


#: Aturan rentang per kriteria, mengikuti ``docs/model-reference.md``.
#: Rentang terikat pada ID kriteria, bukan pada arah benefit/cost: C7 adalah
#: benefit namun rentangnya 1-5, bukan 0-100. ``criteria.csv`` tidak memuat
#: kolom batas eksplisit, sehingga batas di sini adalah konstanta spesifikasi.
_CRITERION_RULES: dict[str, tuple[str, float | None, float | None]] = {
    "C1": ("positive", None, None),
    "C2": ("positive", None, None),
    "C3": ("range", 0.0, 100.0),
    "C4": ("range", 1.0, 5.0),
    "C5": ("range", 0.0, 100.0),
    "C6": ("range", 1.0, 5.0),
    "C7": ("range", 1.0, 5.0),
}

#: Kriteria yang harus memiliki minimal satu nilai positif pada kolomnya.
_REQUIRE_POSITIVE_COLUMN: frozenset[str] = frozenset({"C3", "C5"})


def validate_performance(
    matrix: np.ndarray | Sequence[Sequence[float]],
    *,
    alternative_ids: Sequence[str] = ALTERNATIVE_IDS,
    criteria_ids: Sequence[str] = CRITERIA_IDS,
) -> list[str]:
    """Periksa matriks kinerja 5x7 dan kembalikan daftar pesan kesalahan.

    Daftar kosong berarti matriks valid. Setiap pesan menyebut sel atau
    kriteria yang bermasalah agar pengguna dapat langsung memperbaikinya.

    Aturan yang diterapkan, sesuai ``docs/model-reference.md``:

    - semua sel harus berupa bilangan hingga (finite);
    - C1 dan C2 harus lebih besar dari nol karena SAW memakainya sebagai pembagi;
    - C3 dan C5 berada pada rentang 0-100 dan masing-masing minimal satu nilai
      positif, sebab nilai nol pada seluruh kolom membuat penyebut SAW nol;
    - C4, C6, dan C7 berada pada rentang 1-5 dan menerima nilai pecahan.
    """
    expected_rows = len(alternative_ids)
    expected_columns = len(criteria_ids)
    expected_shape = (expected_rows, expected_columns)
    size_message = (
        f"Matriks kinerja harus berisi angka pada seluruh "
        f"{expected_rows * expected_columns} sel."
    )

    unknown = [criterion for criterion in criteria_ids if criterion not in _CRITERION_RULES]
    if unknown:
        raise ValueError(
            f"Aturan validasi belum tersedia untuk kriteria: {', '.join(unknown)}."
        )

    if not isinstance(matrix, np.ndarray):
        try:
            matrix = np.asarray(matrix, dtype=float)
        except (TypeError, ValueError):
            return [size_message]

    if matrix.shape != expected_shape:
        if matrix.ndim != 2:
            return [
                f"Matriks kinerja harus berukuran {expected_rows}x{expected_columns}."
            ]
        return [
            f"Matriks kinerja harus berukuran {expected_rows}x{expected_columns}, "
            f"diterima {matrix.shape[0]}x{matrix.shape[1]}."
        ]

    try:
        values = matrix.astype(float, copy=True)
    except (TypeError, ValueError):
        return [size_message]

    non_finite = [
        f"{alternative_ids[row_index]}, {criteria_ids[column_index]} "
        "harus berupa angka hingga."
        for row_index in range(expected_rows)
        for column_index in range(expected_columns)
        if not np.isfinite(values[row_index, column_index])
    ]
    if non_finite:
        return non_finite

    errors: list[str] = []

    for column_index, criterion_id in enumerate(criteria_ids):
        column = values[:, column_index]
        kind, low, high = _CRITERION_RULES[criterion_id]

        if kind == "positive":
            for row_index, alternative_id in enumerate(alternative_ids):
                if column[row_index] <= 0.0:
                    errors.append(
                        f"{alternative_id}, {criterion_id} harus lebih besar dari 0 "
                        f"(diterima {_format_number(float(column[row_index]))})."
                    )
            continue

        assert low is not None and high is not None
        for row_index, alternative_id in enumerate(alternative_ids):
            value = float(column[row_index])
            if not low <= value <= high:
                errors.append(
                    f"{alternative_id}, {criterion_id} harus di antara "
                    f"{_format_number(low)} dan {_format_number(high)} "
                    f"(diterima {_format_number(value)})."
                )

        if criterion_id in _REQUIRE_POSITIVE_COLUMN and column.max() <= 0.0:
            errors.append(
                f"{criterion_id} harus memiliki minimal satu nilai positif."
            )

    return errors


def reset_performance(
    csv_path: Path | str = DEFAULT_PERFORMANCE_CSV,
) -> np.ndarray:
    """Kembalikan salinan bersih matriks kinerja default dari paper.

    Pemanggil menerima array baru setiap kali, sehingga mengubah hasilnya untuk
    keperluan uji tidak akan merusak data sumber maupun pemanggilan berikutnya.
    """
    return load_performance(csv_path)


__all__ = [
    "ALTERNATIVE_IDS",
    "CRITERIA_IDS",
    "DATA_DIR",
    "DEFAULT_ALTERNATIVES_CSV",
    "DEFAULT_CRITERIA_CSV",
    "DEFAULT_PERFORMANCE_CSV",
    "benefit_mask_from_criteria",
    "load_alternatives",
    "load_benefit_mask",
    "load_criteria",
    "load_performance",
    "reset_performance",
    "validate_performance",
]
