"""Audit: hitung ulang semua angka dari data/*.csv, bandingkan dengan angka paper.

Jalankan dari root repo:

    python tools/audit_paper_vs_repo.py

Paper UTS adalah artefak di luar repo ini. Skrip mencari berkasnya di beberapa
lokasi lazim; jika tidak ketemu, berikan path-nya secara eksplisit:

    python tools/audit_paper_vs_repo.py --paper /path/ke/paper-dss-jatinangor-ieee.md

Exit 0 = semua cocok. Exit 1 = ada mismatch (dicetak).
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parent.parent
DATA = REPO / "data"

#: Nama berkas paper yang dibandingkan dengan isi repo.
PAPER_FILENAME = "paper-dss-jatinangor-ieee.md"

#: Lokasi paper yang dicoba otomatis. Paper adalah artefak di luar repo ini,
#: jadi tidak ada jalur tunggal yang selalu benar; semuanya hanya tebakan awal.
PAPER_CANDIDATES = (
    REPO.parent / "paper-ieee" / PAPER_FILENAME,
    REPO.parent.parent / "paper-ieee" / PAPER_FILENAME,
    REPO.parent.parent.parent / "paper-ieee" / PAPER_FILENAME,
    REPO / "docs" / PAPER_FILENAME,
)

#: Diisi oleh resolve_paper_path() sebelum audit dijalankan.
PAPER_PATH: Path = Path()


def resolve_paper_path(explicit: str | None = None) -> Path:
    """Temukan berkas paper, atau hentikan dengan pesan yang bisa ditindaklanjuti."""
    if explicit:
        path = Path(explicit).expanduser().resolve()
        if not path.is_file():
            raise SystemExit(f"Paper tidak ditemukan di path yang diberikan: {path}")
        return path

    for candidate in PAPER_CANDIDATES:
        if candidate.is_file():
            return candidate.resolve()

    tried = "\n".join(f"  - {c}" for c in PAPER_CANDIDATES)
    raise SystemExit(
        "Paper UTS tidak ditemukan. Skrip ini membandingkan data repo dengan "
        "naskah paper, dan naskah itu berada di luar repo.\n"
        f"Lokasi yang dicoba:\n{tried}\n\n"
        "Berikan path-nya secara eksplisit:\n"
        f"  python tools/audit_paper_vs_repo.py --paper /path/ke/{PAPER_FILENAME}"
    )

FAILS: list[str] = []
CHECKS = 0


def check(label: str, got, want, tol: float = 0.0) -> None:
    global CHECKS
    CHECKS += 1
    if isinstance(want, float) or isinstance(got, float):
        ok = abs(float(got) - float(want)) <= tol
    else:
        ok = got == want
    if not ok:
        FAILS.append(f"{label}\n    got  = {got!r}\n    want = {want!r}")


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


# ---------------------------------------------------------------- AHP pairwise
def load_pairwise() -> np.ndarray:
    rows = read_csv(DATA / "ahp_pairwise.csv")
    return np.array(
        [[float(r[c]) for c in (f"C{i}" for i in range(1, 8))] for r in rows],
        dtype=float,
    )


# Paper, lines 208-218 (matriks A)
PAPER_A = np.array(
    [
        [1, 2, 1, 0.5, 2, 3, 3],
        [0.5, 1, 0.5, 0.333, 1, 2, 2],
        [1, 2, 1, 0.5, 2, 3, 3],
        [2, 3, 2, 1, 3, 4, 4],
        [0.5, 1, 0.5, 0.333, 1, 2, 2],
        [0.333, 0.5, 0.333, 0.25, 0.5, 1, 1],
        [0.333, 0.5, 0.333, 0.25, 0.5, 1, 1],
    ],
    dtype=float,
)


def ahp_weights(matrix: np.ndarray) -> np.ndarray:
    """Paper, lines 222-224: rata-rata normalisasi kolom."""
    normalized = matrix / matrix.sum(axis=0)
    return normalized.mean(axis=1)


def ahp_cr(matrix: np.ndarray, weights: np.ndarray) -> tuple[float, float, float]:
    """Paper, lines 228-232."""
    n = matrix.shape[0]
    lambda_max = float(np.mean((matrix @ weights) / weights))
    ci = (lambda_max - n) / (n - 1)
    ri = 1.32
    return lambda_max, ci, ci / ri


# ---------------------------------------------------------------- performance
def load_performance() -> np.ndarray:
    rows = read_csv(DATA / "performance.csv")
    return np.array(
        [[float(r[c]) for c in (f"C{i}" for i in range(1, 8))] for r in rows],
        dtype=float,
    )


# Paper, lines 240-246 (Tabel IV)
PAPER_X = np.array(
    [
        [68.5, 185.0, 52.0, 3.2, 65.0, 2.0, 4.0],
        [78.0, 210.0, 88.0, 1.8, 45.0, 3.0, 4.0],
        [52.4, 120.0, 48.0, 3.5, 50.0, 3.0, 3.0],
        [62.0, 160.0, 60.0, 2.4, 85.0, 4.0, 2.0],
        [44.8, 95.0, 92.0, 1.2, 90.0, 5.0, 5.0],
    ],
    dtype=float,
)

# Paper, Tabel III: C1 cost, C2 cost, C3 benefit, C4 cost, C5 benefit, C6 cost, C7 benefit
BENEFIT_MASK = np.array([False, False, True, False, True, False, True])


# ---------------------------------------------------------------- scenarios
def scenario_weights(base: np.ndarray, scenario: str) -> np.ndarray:
    """Paper, lines 282-285 + Tabel di model-reference."""
    fixed: dict[str, dict[int, float]] = {
        # index -> bobot tetap (0-based)
        "S0": {},
        "S1": {5: 0.25, 6: 0.05},   # C6, C7
        "S2": {0: 0.40},            # C1
        "S3": {2: 0.30, 3: 0.30},   # C3, C4
    }
    totals = {"S0": None, "S1": 0.70, "S2": 0.60, "S3": 0.40}
    if scenario == "S0":
        return base.copy()

    w = np.zeros(7)
    fixed_idx = fixed[scenario]
    for idx, value in fixed_idx.items():
        w[idx] = value
    free = [i for i in range(7) if i not in fixed_idx]
    remaining = totals[scenario]
    free_total = base[free].sum()
    for i in free:
        w[i] = base[i] / free_total * remaining
    return w


# ---------------------------------------------------------------- TOPSIS / SAW
def topsis(x: np.ndarray, w: np.ndarray, benefit: np.ndarray) -> np.ndarray:
    r = x / np.sqrt((x**2).sum(axis=0))
    v = r * w
    ideal_pos = np.where(benefit, v.max(axis=0), v.min(axis=0))
    ideal_neg = np.where(benefit, v.min(axis=0), v.max(axis=0))
    d_pos = np.sqrt(((v - ideal_pos) ** 2).sum(axis=1))
    d_neg = np.sqrt(((v - ideal_neg) ** 2).sum(axis=1))
    denom = d_pos + d_neg
    out = np.full(len(x), 0.5)
    nonzero = denom != 0
    out[nonzero] = d_neg[nonzero] / denom[nonzero]
    return out


def saw(x: np.ndarray, w: np.ndarray, benefit: np.ndarray) -> np.ndarray:
    z = np.where(benefit, x / x.max(axis=0), x.min(axis=0) / x)
    return (z * w).sum(axis=1)


def ranks(scores: np.ndarray, tol: float = 1e-12) -> list[int]:
    """Competition ranking, paper baris 25 (model-reference)."""
    order = np.argsort(-scores)
    out = [0] * len(scores)
    for position, idx in enumerate(order, start=1):
        if position > 1 and abs(scores[idx] - scores[order[position - 2]]) <= tol:
            out[idx] = out[order[position - 2]]
        else:
            out[idx] = position
    return out


# ---------------------------------------------------------------- paper tables
# Tabel V (baris 270-276): TOPSIS CC + SAW V untuk S0
PAPER_TOPSIS_S0 = {
    "A1": 0.2314, "A2": 0.5911, "A3": 0.2532, "A4": 0.4585, "A5": 0.8665,
}
PAPER_TOPSIS_RANK_S0 = {"A1": 5, "A2": 2, "A3": 4, "A4": 3, "A5": 1}
PAPER_SAW_S0 = {
    "A1": 0.5752, "A2": 0.6712, "A3": 0.5739, "A4": 0.6191, "A5": 0.9639,
}
PAPER_SAW_RANK_S0 = {"A1": 4, "A2": 2, "A3": 5, "A4": 3, "A5": 1}

# Tabel VI (baris 291-296): TOPSIS per skenario
PAPER_TOPSIS = {
    "S0": {"A1": 0.2314, "A2": 0.5911, "A3": 0.2532, "A4": 0.4585, "A5": 0.8665},
    "S1": {"A1": 0.4970, "A2": 0.6138, "A3": 0.3895, "A4": 0.4140, "A5": 0.5547},
    "S2": {"A1": 0.2523, "A2": 0.4219, "A3": 0.4301, "A4": 0.4675, "A5": 0.8939},
    "S3": {"A1": 0.1896, "A2": 0.6657, "A3": 0.1946, "A4": 0.4250, "A5": 0.8976},
}
PAPER_ORDER = {
    "S0": "A5>A2>A4>A3>A1",
    "S1": "A2>A5>A1>A4>A3",
    "S2": "A5>A4>A3>A2>A1",
    "S3": "A5>A2>A4>A3>A1",
}

# Tabel III (baris 186-192): bobot AHP
PAPER_WEIGHTS = np.array(
    [0.1837, 0.1045, 0.1837, 0.3031, 0.1045, 0.0602, 0.0602], dtype=float
)

ALT_IDS = ["A1", "A2", "A3", "A4", "A5"]
ALT_ORDER = ("A1", "A2", "A3", "A4", "A5")
CRITERIA_ORDER = ("C1", "C2", "C3", "C4", "C5", "C6", "C7")

#: Jumlah pemeriksaan yang diharapkan. Dipatok supaya baris data yang hilang
#: tidak hanya mengurangi hitungan diam-diam sambil tetap melaporkan "cocok".
EXPECTED_CHECKS = 154


def main() -> int:
    global CHECKS
    # 1. AHP pairwise
    pairwise = load_pairwise()
    check("ahp_pairwise.csv == paper persamaan A", pairwise.tolist(), PAPER_A.tolist())

    # 2. Bobot AHP
    weights = ahp_weights(pairwise)
    for i, want in enumerate(PAPER_WEIGHTS):
        check(f"bobot AHP C{i + 1} (4 desimal)", round(weights[i], 4), want, tol=1e-9)

    # 3. CR
    lam, ci, cr = ahp_cr(pairwise, weights)
    check("lambda_max approx", round(lam, 8), 7.04644765, tol=1e-8)
    check("CI approx", round(ci, 8), 0.00774128, tol=1e-8)
    check("CR approx", round(cr, 8), 0.00586460, tol=1e-8)

    # 4. Matriks kinerja
    x = load_performance()
    check("performance.csv == paper Tabel IV", x.tolist(), PAPER_X.tolist())

    # 5. TOPSIS + SAW per skenario
    for scenario in ("S0", "S1", "S2", "S3"):
        w = scenario_weights(weights, scenario)
        check(f"{scenario}: jumlah bobot = 1", round(float(w.sum()), 10), 1.0, tol=1e-9)
        scores = topsis(x, w, BENEFIT_MASK)
        rk = ranks(scores)
        for i, alt in enumerate(ALT_IDS):
            check(
                f"TOPSIS {scenario} {alt} (4 desimal)",
                round(float(scores[i]), 4),
                PAPER_TOPSIS[scenario][alt],
                tol=1e-9,
            )
        order = ">".join(
            ALT_IDS[i] for i in np.argsort(-scores)
        )
        check(f"TOPSIS {scenario} urutan", order, PAPER_ORDER[scenario])
        if scenario == "S0":
            for i, alt in enumerate(ALT_IDS):
                check(f"TOPSIS S0 rank {alt}", rk[i], PAPER_TOPSIS_RANK_S0[alt])

    # 6. SAW S0
    saw_scores = saw(x, weights, BENEFIT_MASK)
    saw_ranks = ranks(saw_scores)
    for i, alt in enumerate(ALT_IDS):
        check(
            f"SAW S0 {alt} (4 desimal)",
            round(float(saw_scores[i]), 4),
            PAPER_SAW_S0[alt],
            tol=1e-9,
        )
        check(f"SAW S0 rank {alt}", saw_ranks[i], PAPER_SAW_RANK_S0[alt])

    # 7. Fixture vs paper
    fixture = read_csv(REPO / "tests" / "fixtures" / "expected_rankings.csv")
    fixture_keys = {(r["method"], r["scenario"], r["alternative"]) for r in fixture}
    want_keys = {
        ("TOPSIS", s, a) for s in PAPER_TOPSIS for a in ALT_IDS
    } | {("SAW", "S0", a) for a in ALT_IDS}
    check("fixture: jumlah baris", len(fixture), 25)
    check("fixture: kunci lengkap", fixture_keys == want_keys, True)
    for row in fixture:
        m, s, a = row["method"], row["scenario"], row["alternative"]
        if m == "TOPSIS":
            check(
                f"fixture TOPSIS {s} {a}",
                float(row["score"]),
                PAPER_TOPSIS[s][a],
                tol=1e-9,
            )
            want_rank = (
                PAPER_TOPSIS_RANK_S0[a]
                if s == "S0"
                else ranks(
                    topsis(x, scenario_weights(weights, s), BENEFIT_MASK)
                )[ALT_IDS.index(a)]
            )
            check(f"fixture rank TOPSIS {s} {a}", int(row["rank"]), want_rank)
        else:
            check(
                f"fixture SAW {s} {a}", float(row["score"]), PAPER_SAW_S0[a], tol=1e-9
            )
            check(f"fixture rank SAW {s} {a}", int(row["rank"]), PAPER_SAW_RANK_S0[a])

    # 8. Kriteria & alternatif dari CSV vs paper
    criteria = read_csv(DATA / "criteria.csv")
    paper_dirs = {
        "C1": "cost", "C2": "cost", "C3": "benefit", "C4": "cost",
        "C5": "benefit", "C6": "cost", "C7": "benefit",
    }
    for row in criteria:
        check(
            f"arah {row['criterion']}",
            row["direction"],
            paper_dirs[row["criterion"]],
        )

    alternatives = read_csv(DATA / "alternatives.csv")
    check("jumlah alternatif", len(alternatives), 5)
    check(
        "urutan alternatif",
        [r["alternative"] for r in alternatives],
        ["A1", "A2", "A3", "A4", "A5"],
    )

    # 9. Klaim AGENTS.md: edit A5/C6 5->1 di S1 => A5 rank 1, TOPSIS 1.0000
    x_edit = x.copy()
    x_edit[4, 5] = 1.0
    w_s1 = scenario_weights(weights, "S1")
    edited = topsis(x_edit, w_s1, BENEFIT_MASK)
    check(
        "klaim: S1 + A5/C6=1 => A5 TOPSIS 1.0000",
        round(float(edited[4]), 4),
        1.0000,
        tol=1e-9,
    )
    check("klaim: S1 + A5/C6=1 => A5 rank 1", ranks(edited)[4], 1)

    # 10. Klaim TEKSTUAL repo vs paper (nama, unit, atribusi tabel)
    paper = PAPER_PATH.read_text(encoding="utf-8")

    # 10a0. STRUKTUR: jumlah, urutan, dan keunikan baris.
    # Tanpa ini, menghapus satu baris kriteria hanya mengurangi jumlah check
    # (138, bukan 141) dan verdict tetap hijau; menukar atau menduplikasi baris
    # juga lolos. Harness adalah satu-satunya bukti kesesuaian data, jadi
    # strukturnya harus dipatok, bukan disimpulkan dari apa yang ada.
    check("jumlah baris criteria.csv", len(criteria), 7)
    check("jumlah baris alternatives.csv", len(alternatives), 5)
    check(
        "urutan ID kriteria",
        [row["criterion"] for row in criteria],
        list(CRITERIA_ORDER),
    )
    check(
        "urutan ID alternatif",
        [row["alternative"] for row in alternatives],
        list(ALT_ORDER),
    )
    check(
        "tidak ada ID kriteria duplikat",
        len({row["criterion"] for row in criteria}),
        len(criteria),
    )
    check(
        "tidak ada ID alternatif duplikat",
        len({row["alternative"] for row in alternatives}),
        len(alternatives),
    )

    # 10a. Nama & unit kriteria harus transkripsi persis Tabel III
    paper_criteria = {
        "C1": ("Rata-rata tundaan", "detik/kendaraan"),
        "C2": ("Antrean maksimum", "meter"),
        "C3": ("Kelayakan berjalan kaki", "indeks 0–100"),
        "C4": ("Risiko konflik penyeberangan", "skor 1–5"),
        "C5": ("Akses/keterandalan feeder", "indeks 0–100"),
        "C6": ("Beban biaya CAPEX–OPEX", "skor 1–5"),
        "C7": ("Keselarasan antar-lembaga", "skor 1–5"),
    }
    for row in criteria:
        cid = row["criterion"]
        want_name, want_unit = paper_criteria[cid]
        check(f"nama {cid} == paper Tabel III", row["name"], want_name)
        check(f"unit {cid} == paper Tabel III", row["unit"], want_unit)

    # 10b. Nama alternatif harus transkripsi persis Tabel II.
    # Perbandingan case-sensitive: nama tampil di UI apa adanya, jadi
    # "TITIK HENTI..." bukan transkripsi yang sah.
    paper_alts = {
        "A1": "Titik henti dan drop-off",
        "A2": "Trotoar dan penyeberangan inklusif",
        "A3": "Rekayasa arus dan sinyal",
        "A4": "Feeder dan parkir komunal",
        "A5": "Paket terpadu",
    }
    for row in alternatives:
        aid = row["alternative"]
        check(f"nama {aid} == paper Tabel II", row["name"], paper_alts[aid])

    # 10b2. Deskripsi alternatif tidak diklaim verbatim: paper memakai kalimat
    # penuh, CSV memakai versi ringkas untuk UI. Yang diaudit di sini hanya
    # bahwa kolomnya terisi dan setiap deskripsi menyebut paketnya sendiri,
    # supaya deskripsi tertukar antar-baris tetap tertangkap.
    for row in alternatives:
        check(f"deskripsi {row['alternative']} terisi", bool(row["description"].strip()), True)
    check(
        "deskripsi tidak tertukar antar-alternatif",
        len({row["description"] for row in alternatives}),
        len(alternatives),
    )

    # 10c. Atribusi tabel. Fakta paper:
    #   - matriks AHP = persamaan tak bernomor di Section IV.C
    #   - Tabel IV     = HANYA matriks kinerja sintetis
    check(
        "paper: caption Tabel IV = matriks kinerja sintetis saja",
        "Tabel IV. Matriks kinerja sintetis" in paper,
        True,
    )
    check(
        "paper: matriks AHP disajikan sebagai persamaan (bukan tabel)",
        "Matriks skenario AHP yang digunakan adalah" in paper
        and "A=\\begin{pmatrix}" in paper,
        True,
    )
    model_ref = (REPO / "docs" / "model-reference.md").read_text(encoding="utf-8")
    check(
        "model-reference tidak mengatributkan matriks AHP ke Table IV",
        "the AHP pairwise matrix and synthetic performance matrix (Table IV)"
        in model_ref,
        False,
    )
    check(
        "model-reference menyebut matriks AHP sebagai persamaan IV.C",
        "unnumbered equation" in model_ref.lower()
        or "Section IV.C" in model_ref,
        True,
    )

    # ------------------------------------------------------------ report
    # Jumlah check dipatok. Baris data yang hilang atau bertambah mengubah
    # jumlah ini, dan itu sendiri adalah kegagalan — bukan sekadar angka
    # yang dicetak lalu diabaikan.
    CHECKS += 1
    if CHECKS != EXPECTED_CHECKS:
        FAILS.append(
            "jumlah pemeriksaan tetap\n"
            f"    got  = {CHECKS}\n"
            f"    want = {EXPECTED_CHECKS}"
        )

    print(f"checks dijalankan: {CHECKS}")
    if FAILS:
        print(f"\nMISMATCH: {len(FAILS)}\n")
        for i, msg in enumerate(FAILS, 1):
            print(f"[{i}] {msg}\n")
        return 1
    print("SEMUA COCOK dengan paper.")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Bandingkan data/*.csv dan fixture repo dengan naskah Paper UTS."
    )
    parser.add_argument(
        "--paper",
        metavar="PATH",
        help=f"path ke {PAPER_FILENAME}; kalau tidak diberikan, dicari otomatis",
    )
    args = parser.parse_args()

    PAPER_PATH = resolve_paper_path(args.paper)
    print(f"paper: {PAPER_PATH}")
    sys.exit(main())
