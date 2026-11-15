"""Preset bobot skenario S0-S3 (Role 2). Python murni, tanpa state global mutabel."""
from __future__ import annotations

import numpy as np

CRITERION_IDS: tuple[str, ...] = ("C1", "C2", "C3", "C4", "C5", "C6", "C7")

SCENARIO_IDS: tuple[str, ...] = ("S0", "S1", "S2", "S3")

SCENARIO_LABELS: dict[str, str] = {
    "S0": "S0 · Dasar",
    "S1": "S1 · Biaya",
    "S2": "S2 · Kelancaran arus",
    "S3": "S3 · Pejalan kaki",
}

# Bobot tetap per skenario, dan total untuk sisa bobot (model-reference.md).
FIXED_WEIGHTS: dict[str, dict[str, float]] = {
    "S1": {"C6": 0.25, "C7": 0.05},
    "S2": {"C1": 0.40},
    "S3": {"C3": 0.30, "C4": 0.30},
}
REMAINING_TOTAL: dict[str, float] = {"S1": 0.70, "S2": 0.60, "S3": 0.40}


def active_weights(scenario_id: str, baseline: np.ndarray) -> np.ndarray:
    """Bobot aktif (7,) untuk ID skenario; selalu mulai dari baseline S0.

    Bobot tetap diset persis, sisa bobot baseline diskalakan proporsional
    ke total yang ditentukan. Tidak ada pembulatan; input tidak diubah.
    """
    if scenario_id not in SCENARIO_IDS:
        raise ValueError(
            f"Skenario tidak dikenal: {scenario_id!r}. Pilihan: {', '.join(SCENARIO_IDS)}."
        )
    base = np.asarray(baseline, dtype=float)
    if base.shape != (len(CRITERION_IDS),):
        raise ValueError(f"Bobot baseline harus berbentuk (7,), diterima {base.shape}.")
    if not np.all(np.isfinite(base)) or np.any(base <= 0):
        raise ValueError("Bobot baseline harus finite dan positif.")

    if scenario_id == "S0":
        return base.copy()

    fixed = FIXED_WEIGHTS[scenario_id]
    fixed_mask = np.array([c in fixed for c in CRITERION_IDS])
    result = np.empty_like(base)
    for i, cid in enumerate(CRITERION_IDS):
        if cid in fixed:
            result[i] = fixed[cid]
    rest = base[~fixed_mask]
    result[~fixed_mask] = rest / rest.sum() * REMAINING_TOTAL[scenario_id]
    return result


def format_cr(cr: float) -> str:
    """Teks UI: 'CR 0,0059 (aproksimasi)' (koma desimal)."""
    return f"CR {cr:.4f} (aproksimasi)".replace(".", ",")


def scenario_note(scenario_id: str) -> str:
    """Kalimat kriteria mana yang berubah di skenario."""
    if scenario_id not in SCENARIO_IDS:
        raise ValueError(f"Skenario tidak dikenal: {scenario_id!r}.")
    if scenario_id == "S0":
        return "Bobot dasar AHP; tidak ada kriteria yang diubah."
    fixed = FIXED_WEIGHTS[scenario_id]
    fixed_txt = ", ".join(f"{c} = {v:.2f}".replace(".", ",") for c, v in fixed.items())
    total = f"{REMAINING_TOTAL[scenario_id]:.2f}".replace(".", ",")
    others = ", ".join(c for c in CRITERION_IDS if c not in fixed)
    return (
        f"Bobot tetap: {fixed_txt}. Kriteria lain ({others}) diskalakan "
        f"proporsional hingga berjumlah {total}."
    )