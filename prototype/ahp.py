from __future__ import annotations

import csv
from pathlib import Path
from typing import Sequence

import numpy as np

CRITERIA_IDS: tuple[str, ...] = ("C1", "C2", "C3", "C4", "C5", "C6", "C7")
RI_7: float = 1.32
DEFAULT_PAIRWISE_CSV: Path = Path(__file__).resolve().parents[1] / "data" / "ahp_pairwise.csv"


class AHPResult(tuple):
    """Hasil perhitungan AHP dasar: mendukung tuple unpacking ``(weights, cr)`` dan akses atribut."""

    def __new__(
        cls,
        weights: np.ndarray,
        cr: float,
        lambda_max: float,
        ci: float,
        criteria: tuple[str, ...] = CRITERIA_IDS,
    ) -> AHPResult:
        weights_arr = np.array(weights, dtype=float, copy=True)
        cr_val = float(cr)
        instance = super().__new__(cls, (weights_arr, cr_val))
        instance._weights = weights_arr
        instance._cr = cr_val
        instance._lambda_max = float(lambda_max)
        instance._ci = float(ci)
        instance._criteria = tuple(criteria)
        return instance

    @property
    def weights(self) -> np.ndarray:
        """Vektor bobot kriteria C1–C7 dalam urutan baku."""
        return self._weights

    @property
    def cr(self) -> float:
        """Consistency Ratio (CR) aproksimasi."""
        return self._cr

    @property
    def consistency_ratio(self) -> float:
        """Alias untuk Consistency Ratio (CR) aproksimasi."""
        return self._cr

    @property
    def lambda_max(self) -> float:
        """Estimasi aproksimasi nilai eigen maksimum."""
        return self._lambda_max

    @property
    def ci(self) -> float:
        """Consistency Index (CI) aproksimasi."""
        return self._ci

    @property
    def consistency_index(self) -> float:
        """Alias untuk Consistency Index (CI) aproksimasi."""
        return self._ci

    @property
    def criteria(self) -> tuple[str, ...]:
        """Urutan ID kriteria yang berkorespondensi dengan bobot."""
        return self._criteria

    @property
    def weights_by_criterion(self) -> dict[str, float]:
        """Pemetaan ID kriteria ke nilai bobot presisi penuh."""
        return {
            criterion: float(weight)
            for criterion, weight in zip(self._criteria, self._weights)
        }

    def __eq__(self, other: object) -> bool:
        if isinstance(other, AHPResult):
            return (
                np.array_equal(self._weights, other._weights)
                and self._cr == other._cr
                and self._lambda_max == other._lambda_max
                and self._ci == other._ci
                and self._criteria == other._criteria
            )
        if isinstance(other, tuple) and len(other) == 2:
            return bool(np.array_equal(self._weights, other[0]) and self._cr == other[1])
        return NotImplemented

    def __repr__(self) -> str:
        return (
            f"AHPResult(weights={self._weights.tolist()!r}, "
            f"cr={self._cr:.8f}, lambda_max={self._lambda_max:.8f}, ci={self._ci:.8f})"
        )


def _as_pairwise_matrix(
    pairwise_matrix: np.ndarray | Sequence[Sequence[float]],
) -> np.ndarray:
    try:
        matrix = np.asarray(pairwise_matrix, dtype=float)
    except (TypeError, ValueError) as exc:
        raise ValueError("Matriks perbandingan berpasangan harus berupa array numerik 7x7.") from exc

    expected_size = len(CRITERIA_IDS)
    if matrix.ndim != 2 or matrix.shape != (expected_size, expected_size):
        raise ValueError(
            f"Matriks AHP harus berdimensi 2D ({expected_size}, {expected_size}), "
            f"diterima {matrix.shape}."
        )
    if not np.all(np.isfinite(matrix)):
        raise ValueError("Semua elemen matriks AHP harus berupa bilangan hingga (finite).")
    return matrix


def load_pairwise_matrix(csv_path: Path | str = DEFAULT_PAIRWISE_CSV) -> np.ndarray:
    """Muat matriks perbandingan berpasangan 7x7 dari CSV UTF-8 dengan urutan baku C1–C7."""
    path = Path(csv_path)
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        fieldnames = reader.fieldnames or []
        if "criterion" not in fieldnames:
            raise ValueError("Kolom 'criterion' tidak ditemukan pada file matriks AHP.")
        missing_cols = [c for c in CRITERIA_IDS if c not in fieldnames]
        if missing_cols:
            raise ValueError(
                f"Kolom kriteria tidak lengkap pada matriks AHP: {', '.join(missing_cols)}."
            )

        rows_by_id: dict[str, dict[str, str]] = {}
        for row in reader:
            criterion_id = (row.get("criterion") or "").strip()
            if not criterion_id:
                raise ValueError("Terdapat baris tanpa ID kriteria pada matriks AHP.")
            if criterion_id in rows_by_id:
                raise ValueError(f"ID kriteria duplikat pada matriks AHP: {criterion_id}.")
            rows_by_id[criterion_id] = row

    missing_rows = [c for c in CRITERIA_IDS if c not in rows_by_id]
    unexpected_rows = [c for c in rows_by_id if c not in CRITERIA_IDS]
    if missing_rows or unexpected_rows:
        raise ValueError(
            "Baris matriks AHP harus memuat tepat C1–C7 "
            f"(kurang: {missing_rows or '-'}, berlebih: {unexpected_rows or '-'})."
        )

    matrix = np.empty((len(CRITERIA_IDS), len(CRITERIA_IDS)), dtype=float)
    for i, row_id in enumerate(CRITERIA_IDS):
        row = rows_by_id[row_id]
        for j, col_id in enumerate(CRITERIA_IDS):
            raw_val = row.get(col_id)
            if raw_val is None or raw_val.strip() == "":
                raise ValueError(f"Nilai kosong pada sel ({row_id}, {col_id}) matriks AHP.")
            try:
                value = float(raw_val)
            except ValueError as exc:
                raise ValueError(
                    f"Nilai bukan angka valid pada sel ({row_id}, {col_id}): {raw_val!r}."
                ) from exc
            if not np.isfinite(value) or value <= 0.0:
                raise ValueError(
                    f"Nilai sel ({row_id}, {col_id}) harus bilangan positif hingga: {value!r}."
                )
            matrix[i, j] = value

    return matrix


def normalize_pairwise_columns(
    pairwise_matrix: np.ndarray | Sequence[Sequence[float]],
) -> np.ndarray:
    """Normalisasi setiap kolom matriks perbandingan berpasangan dengan jumlah kolomnya."""
    matrix = _as_pairwise_matrix(pairwise_matrix)
    col_sums = matrix.sum(axis=0)
    if np.any(col_sums <= 0.0):
        raise ValueError("Jumlah setiap kolom matriks AHP harus lebih besar dari nol.")
    return matrix / col_sums


def calculate_weights(
    pairwise_matrix: np.ndarray | Sequence[Sequence[float]],
) -> np.ndarray:
    """Hitung tujuh bobot kriteria (C1–C7) dengan rata-rata baris matriks ternormalisasi."""
    normalized = normalize_pairwise_columns(pairwise_matrix)
    return normalized.mean(axis=1)


def calculate_consistency(
    pairwise_matrix: np.ndarray | Sequence[Sequence[float]],
    weights: np.ndarray | Sequence[float] | None = None,
    *,
    ri: float = RI_7,
) -> tuple[float, float, float]:
    """Hitung aproksimasi lambda_max, CI, dan CR dari matriks AHP dan vektor bobot."""
    matrix = _as_pairwise_matrix(pairwise_matrix)
    n = len(CRITERIA_IDS)

    if weights is None:
        weight_vec = calculate_weights(matrix)
    else:
        try:
            weight_vec = np.asarray(weights, dtype=float)
        except (TypeError, ValueError) as exc:
            raise ValueError("Vektor bobot harus berupa array numerik 1D sepanjang 7.") from exc
        if weight_vec.ndim != 1 or weight_vec.shape != (n,):
            raise ValueError(f"Vektor bobot harus berdimensi ({n},), diterima {weight_vec.shape}.")
        if not np.all(np.isfinite(weight_vec)) or np.any(weight_vec <= 0.0):
            raise ValueError("Semua bobot kriteria harus bilangan positif hingga untuk menghitung CR.")

    if not np.isfinite(ri) or ri <= 0.0:
        raise ValueError(f"Random Index (RI) harus bilangan positif hingga, diterima {ri!r}.")

    weighted_sum = matrix @ weight_vec
    lambda_max = float(np.mean(weighted_sum / weight_vec))
    ci = float((lambda_max - n) / (n - 1))
    cr = float(ci / ri)
    return lambda_max, ci, cr


def calculate_ahp(
    pairwise_matrix: np.ndarray | Sequence[Sequence[float]] | Path | str | None = None,
    *,
    ri: float = RI_7,
) -> AHPResult:
    """Hitung bobot dasar C1–C7 dan rasio konsistensi (CR) aproksimasi AHP."""
    if pairwise_matrix is None:
        matrix = load_pairwise_matrix()
    elif isinstance(pairwise_matrix, (str, Path)):
        matrix = load_pairwise_matrix(pairwise_matrix)
    else:
        matrix = _as_pairwise_matrix(pairwise_matrix)

    weights = calculate_weights(matrix)
    lambda_max, ci, cr = calculate_consistency(matrix, weights, ri=ri)
    return AHPResult(
        weights=weights,
        cr=cr,
        lambda_max=lambda_max,
        ci=ci,
        criteria=CRITERIA_IDS,
    )


compute_ahp = calculate_ahp
get_baseline_ahp = calculate_ahp

__all__ = [
    "AHPResult",
    "CRITERIA_IDS",
    "DEFAULT_PAIRWISE_CSV",
    "RI_7",
    "calculate_ahp",
    "calculate_consistency",
    "calculate_weights",
    "compute_ahp",
    "get_baseline_ahp",
    "load_pairwise_matrix",
    "normalize_pairwise_columns",
]
