"""Perhitungan TOPSIS, SAW, dan peringkat alternatif DSS Mobilitas Jatinangor.

Modul ini hanya berisi fungsi Python murni dan NumPy. Urutan baris matriks
mengikuti A1-A5, sedangkan urutan kolom mengikuti C1-C7.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np

ALTERNATIVE_IDS: tuple[str, ...] = ("A1", "A2", "A3", "A4", "A5")
CRITERIA_COUNT = 7
MATRIX_SHAPE = (len(ALTERNATIVE_IDS), CRITERIA_COUNT)
RANK_TOLERANCE = 1e-12


def _as_performance_matrix(matrix: np.ndarray | Sequence[Sequence[float]]) -> np.ndarray:
    """Validasi dan salin matriks kinerja berukuran 5xn (n >= 1)."""
    try:
        original = np.asarray(matrix)
    except (TypeError, ValueError) as exc:
        raise ValueError("Matriks kinerja harus berupa matriks numerik berukuran 5xn.") from exc

    if original.dtype.kind == "c":
        raise ValueError("Matriks kinerja harus berisi angka nyata, bukan bilangan kompleks.")

    try:
        values = np.array(matrix, dtype=float, copy=True)
    except (TypeError, ValueError) as exc:
        raise ValueError("Matriks kinerja harus berisi angka numerik.") from exc

    if values.ndim != 2 or values.shape[0] != len(ALTERNATIVE_IDS) or values.shape[1] < 1:
        raise ValueError(
            f"Matriks kinerja harus berukuran {len(ALTERNATIVE_IDS)}xn (n >= 1), "
            f"diterima {values.shape}."
        )
    if not np.isfinite(values).all():
        raise ValueError("Matriks kinerja harus berisi angka finite (bukan NaN atau infinity).")

    return values


def _as_weights(
    weights: np.ndarray | Sequence[float],
    *,
    expected_count: int = CRITERIA_COUNT,
) -> np.ndarray:
    """Validasi dan salin vektor bobot untuk n kriteria."""
    try:
        original = np.asarray(weights)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Bobot harus berupa {expected_count} angka numerik.") from exc

    if original.dtype.kind == "c":
        raise ValueError("Bobot harus berupa angka nyata, bukan bilangan kompleks.")

    try:
        values = np.array(weights, dtype=float, copy=True)
    except (TypeError, ValueError) as exc:
        raise ValueError("Bobot harus berupa angka numerik.") from exc

    if values.shape != (expected_count,):
        raise ValueError(
            f"Bobot harus memiliki bentuk ({expected_count},), diterima {values.shape}."
        )
    if not np.isfinite(values).all():
        raise ValueError("Bobot harus berupa angka finite.")
    if np.any(values < 0.0) or not np.any(values > 0.0):
        raise ValueError("Bobot tidak boleh negatif dan minimal satu bobot harus positif.")

    # Bobot aktif dari Role 2 sudah berjumlah 1. Tidak dilakukan normalisasi
    # ulang di sini agar nilai yang diteruskan tetap memakai presisi aslinya.
    return values


def _as_benefit_mask(
    benefit_mask: np.ndarray | Sequence[bool],
    *,
    expected_count: int = CRITERIA_COUNT,
) -> np.ndarray:
    """Validasi mask arah kriteria; True berarti benefit dan False berarti cost."""
    mask = np.asarray(benefit_mask)
    if mask.shape != (expected_count,):
        raise ValueError(
            f"Mask benefit/cost harus memiliki bentuk ({expected_count},), diterima {mask.shape}."
        )
    if mask.dtype.kind != "b":
        raise ValueError("Mask arah kriteria harus berisi nilai boolean dari Role 1.")
    return np.array(mask, dtype=bool, copy=True)


def topsis_scores(
    matrix: np.ndarray | Sequence[Sequence[float]],
    weights: np.ndarray | Sequence[float],
    benefit_mask: np.ndarray | Sequence[bool],
) -> np.ndarray:
    """Hitung skor preferensi TOPSIS untuk alternatif A1-A5 pada n kriteria.

    Args:
        matrix: Matriks kinerja dengan bentuk 5xn (A1-A5, C1-Cn).
        weights: Bobot aktif dari Role 2 dengan bentuk (n,).
        benefit_mask: Mask boolean dari Role 1 dengan bentuk (n,); True=benefit, False=cost.

    Returns:
        NumPy array skor TOPSIS berukuran (5,), urut A1-A5.
    """
    values = _as_performance_matrix(matrix)
    criteria_count = values.shape[1]
    active_weights = _as_weights(weights, expected_count=criteria_count)
    is_benefit = _as_benefit_mask(benefit_mask, expected_count=criteria_count)

    # Normalisasi vektor per kolom. Kolom bernorma nol dibiarkan nol agar
    # tidak terjadi pembagian nol pada matriks yang seluruh nilainya identik nol.
    denominators = np.linalg.norm(values, axis=0)
    normalized = np.divide(
        values,
        denominators,
        out=np.zeros_like(values, dtype=float),
        where=denominators > 0.0,
    )
    weighted = normalized * active_weights

    ideal_positive = np.where(is_benefit, weighted.max(axis=0), weighted.min(axis=0))
    ideal_negative = np.where(is_benefit, weighted.min(axis=0), weighted.max(axis=0))

    distance_positive = np.linalg.norm(weighted - ideal_positive, axis=1)
    distance_negative = np.linalg.norm(weighted - ideal_negative, axis=1)
    distance_total = distance_positive + distance_negative

    # Jika kedua jarak nol, alternatif berada pada solusi ideal yang sama.
    # Spesifikasi proyek menetapkan skor netral 0.5 untuk kondisi ini.
    return np.divide(
        distance_negative,
        distance_total,
        out=np.full(len(ALTERNATIVE_IDS), 0.5, dtype=float),
        where=distance_total > 0.0,
    )


def saw_scores(
    matrix: np.ndarray | Sequence[Sequence[float]],
    weights: np.ndarray | Sequence[float],
    benefit_mask: np.ndarray | Sequence[bool],
    *,
    criteria_ids: Sequence[str] | None = None,
) -> np.ndarray:
    """Hitung skor SAW untuk alternatif A1-A5 pada n kriteria.

    Benefit dinormalisasi dengan nilai/maksimum kolom, sedangkan cost dengan
    minimum kolom/nilai. Fungsi mengembalikan lima skor dalam urutan A1-A5.
    """
    values = _as_performance_matrix(matrix)
    criteria_count = values.shape[1]
    active_weights = _as_weights(weights, expected_count=criteria_count)
    is_benefit = _as_benefit_mask(benefit_mask, expected_count=criteria_count)

    if criteria_ids is None:
        labels = tuple(f"C{idx + 1}" for idx in range(criteria_count))
    else:
        labels = tuple(str(cid) for cid in criteria_ids)
        if len(labels) != criteria_count:
            raise ValueError(
                f"Jumlah ID kriteria ({len(labels)}) harus sama dengan jumlah kolom ({criteria_count})."
            )

    normalized = np.empty_like(values, dtype=float)

    for column_index in range(criteria_count):
        column = values[:, column_index]
        criterion_label = labels[column_index]
        if is_benefit[column_index]:
            denominator = float(np.max(column))
            if denominator <= 0.0:
                raise ValueError(
                    f"Kriteria {criterion_label} benefit harus memiliki nilai maksimum positif."
                )
            normalized[:, column_index] = column / denominator
        else:
            if np.any(column <= 0.0):
                raise ValueError(
                    f"Kriteria {criterion_label} cost harus memiliki seluruh nilai lebih besar dari 0."
                )
            denominator = float(np.min(column))
            normalized[:, column_index] = denominator / column

    return normalized @ active_weights


def rank_scores(
    scores: np.ndarray | Sequence[float],
    alternative_ids: Sequence[str] = ALTERNATIVE_IDS,
    *,
    tolerance: float = RANK_TOLERANCE,
) -> dict[str, dict[str, float | int]]:
    """Pasangkan skor dan peringkat, dengan hasil yang dikunci oleh ID alternatif.

    Skor diurutkan menurun pada presisi penuh. Selisih sampai ``tolerance``
    dibandingkan terhadap skor tertinggi pada kelompok peringkat yang sama.
    Peringkat menggunakan competition ranking: 1, 1, 3.

    Returns:
        Mapping seperti ``{"A1": {"score": 0.8, "rank": 1}, ...}``.
        Urutan key tetap mengikuti ``alternative_ids`` (A1-A5).
    """
    try:
        original = np.asarray(scores)
    except (TypeError, ValueError) as exc:
        raise ValueError("Skor harus berupa lima angka numerik.") from exc

    if original.dtype.kind == "c":
        raise ValueError("Skor harus berupa angka nyata, bukan bilangan kompleks.")

    try:
        values = np.array(scores, dtype=float, copy=True)
    except (TypeError, ValueError) as exc:
        raise ValueError("Skor harus berupa angka numerik.") from exc

    if values.shape != (len(ALTERNATIVE_IDS),):
        raise ValueError(f"Skor harus memiliki bentuk ({len(ALTERNATIVE_IDS)},), diterima {values.shape}.")
    if not np.isfinite(values).all():
        raise ValueError("Skor harus berupa angka finite.")

    ids = tuple(str(item) for item in alternative_ids)
    if len(ids) != len(ALTERNATIVE_IDS):
        raise ValueError(f"Harus ada {len(ALTERNATIVE_IDS)} ID alternatif.")
    if any(not item for item in ids) or len(set(ids)) != len(ids):
        raise ValueError("ID alternatif tidak boleh kosong atau duplikat.")
    if not np.isfinite(tolerance) or tolerance < 0.0:
        raise ValueError("Toleransi peringkat harus berupa angka finite dan tidak negatif.")

    sorted_indices = sorted(range(len(values)), key=lambda index: (-values[index], index))
    ranks = np.empty(len(values), dtype=int)
    current_rank = 1
    group_anchor = float(values[sorted_indices[0]])

    for position, index in enumerate(sorted_indices):
        score = float(values[index])
        if position > 0 and abs(group_anchor - score) > tolerance:
            current_rank = position + 1
            group_anchor = score
        ranks[index] = current_rank

    return {
        alternative_id: {"score": float(values[index]), "rank": int(ranks[index])}
        for index, alternative_id in enumerate(ids)
    }


__all__ = [
    "ALTERNATIVE_IDS",
    "CRITERIA_COUNT",
    "MATRIX_SHAPE",
    "RANK_TOLERANCE",
    "rank_scores",
    "saw_scores",
    "topsis_scores",
]
