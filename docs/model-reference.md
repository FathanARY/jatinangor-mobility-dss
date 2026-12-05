# Implementation reference

## Source and scope

The submitted *Paper UTS*, Section IV, defines five mobility intervention packages (Table II), seven criteria (Table III), the AHP pairwise matrix as an unnumbered equation in Section IV.C, the synthetic performance matrix (Table IV), and comparison results (Tables V–VI). The data files and regression fixture transcribe the values needed for the prototype. A0 describes the status quo and has no performance row. C6 is a 1–5 score for CAPEX–OPEX burden.

## Input files

| File | Structure | Used by |
| --- | --- | --- |
| `data/alternatives.csv` | Five packages keyed by `alternative`, ordered A1–A5 | Dashboard and result labels |
| `data/criteria.csv` | Seven criteria keyed by `criterion`, ordered C1–C7 | Input labels, validation, and ranking direction |
| `data/performance.csv` | A1–A5 × C1–C7, with `alternative` as the row key | Editable default performance matrix |
| `data/ahp_pairwise.csv` | C1–C7 × C1–C7, with `criterion` as the row key | AHP baseline calculation |
| `tests/fixtures/expected_rankings.csv` | Rows keyed by method, scenario, and alternative | Paper-based regression tests |

Keep the CSV files in UTF-8. Numeric cells use a decimal point. Preserve the order of the row and column IDs when converting matrices to NumPy arrays. The editor changes only the 35 values of the performance matrix. Validate finite numeric values in every cell and report the corresponding cell or criterion. C1 and C2 must be positive. C3 and C5 accept 0–100 and must each contain at least one positive value. C4, C6, and C7 accept 1–5, including fractional values.

## Calculation

1. **AHP.** Normalize each column of the pairwise matrix and average each row to obtain the weights. Keep `0.333` as supplied. Compute the approximate maximum eigenvalue as the mean of `(A @ weights) / weights`. With seven criteria and RI of `1.32`, compute `CR = ((lambda_max - 7) / 6) / 1.32`. Use full precision for the calculations.
2. **Scenarios.** S0 is the AHP baseline. Every other preset starts from S0. Set the weights below, then scale the remaining baseline weights proportionally to the stated total.
3. **TOPSIS.** Apply vector normalization and the active weights. The positive ideal takes the maximum for benefits and the minimum for costs. Reverse the direction for the negative ideal. Divide the Euclidean distance to the negative ideal by the sum of the two distances. When both distances are zero, assign the neutral score `0.5`.
4. **SAW.** Normalize each benefit as value divided by column maximum and each cost as column minimum divided by value. Sum the weighted ratios for each alternative.
5. **Rank.** Sort scores in descending order at full precision. Scores within `1e-12` share a rank using competition ranking, such as 1, 1, 3. Display scores to four decimals.

| Scenario | Fixed weights | Total for remaining weights |
| --- | --- | --- |
| S0 · Baseline | Use all seven AHP weights | — |
| S1 · Cost | C6 = 0.25, C7 = 0.05 | 0.70 |
| S2 · Traffic flow | C1 = 0.40 | 0.60 |
| S3 · Pedestrians | C3 = 0.30, C4 = 0.30 | 0.40 |

## Team handoffs

| Role | Deliverable |
| --- | --- |
| 1 · Data and validation | Load the default matrices and validate edits. Supply errors that identify the offending cell or column. |
| 2 · AHP and scenarios | Return seven baseline weights and the approximate CR from the pairwise matrix. Provide active weights for a scenario ID. |
| 3 · TOPSIS and SAW | Accept the performance matrix, active weights, and criterion directions. Return scores and ranks keyed by alternative. |
| 4 · Dashboard and integration | Build the Streamlit editor, preset selector, weight and ranking tables, comparison chart, and reset. Compare S0 and the active scenario using the currently displayed matrix. Hide results while input is invalid. |
| 5 · QA and demo | Turn the paper fixtures into automated checks and verify S0 → S1 → edit → reset in the app. Cover the extension features (pairwise edit, `C8+`, point conditions, JSON profiles) with end-to-end `AppTest` flows in `tests/test_app.py`. Document setup and test the demo on a second laptop. |

The baseline CR is `0.00586460` to eight decimals. Baseline weights in C1–C7 order display as `0.1837, 0.1045, 0.1837, 0.3031, 0.1045, 0.0602, 0.0602`. The fixture holds all 20 published TOPSIS scores and five published SAW scores, with ranks. In S1, editing A5/C6 from `5` to `1` should move A5 to first at TOPSIS `1.0000`. Reset should restore the paper's matrix and S0.

### Role 1 interface (`prototype/data.py`)

Pure Python with NumPy only; it never imports Streamlit and holds no mutable global state.

| Function | Returns |
| --- | --- |
| `muat_alternatif(jalur_csv=CSV_ALTERNATIF_BAWAAN)` | `list[dict]` with `alternative`, `name`, `description`, in CSV order |
| `muat_kriteria(jalur_csv=CSV_KRITERIA_BAWAAN)` | `list[dict]` with `criterion`, `name`, `unit`, `direction`, in CSV order |
| `muat_penanda_manfaat(jalur_csv=CSV_KRITERIA_BAWAAN)` | `np.ndarray` of `bool`, shape `(7,)`, `True` for benefits |
| `muat_kinerja(jalur_csv=CSV_KINERJA_BAWAAN)` | `np.ndarray` of `float`, shape `(5, 7)`, rows A1–A5, columns C1–C7 |
| `validasi_kinerja(matriks)` | `list[str]`; empty means valid |
| `reset_kinerja()` | fresh copy of the paper matrix |
| `muat_kondisi_simpul(jalur_csv=CSV_KONDISI_SIMPUL_BAWAAN)` | `dict[str, dict[str, float]]` keyed by `N1`–`N12` for 5 condition columns (`1–5`) |
| `validasi_kondisi_simpul(kondisi_per_simpul)` | `list[str]`; empty means valid (checks `N1`–`N12`, 5 columns, finite `1–5`) |
| `reset_kondisi_simpul(jalur_csv=CSV_KONDISI_SIMPUL_BAWAAN)` | fresh copy of default node conditions from `data/corridor_node_conditions.csv` |

### Role 1 profile persistence (`prototype/profiles.py`)

Pure Python with NumPy and stdlib only; it never imports Streamlit and holds no mutable global state. Uses versioned JSON schema (`VERSI_SKEMA_PROFIL = 1`) covering `scenario_id`, `matrix`, `custom_criteria`, `base_pairwise`, and `node_conditions`.

| Function | Returns |
| --- | --- |
| `buat_data_profil(...)` | `dict` matching schema v1 (`list` matrices at full float precision) |
| `validasi_data_profil(data_profil)` | `list[str]`; empty means valid (never raises) |
| `serialisasi_profil_json(data_profil)` | validated UTF-8 JSON string (`allow_nan=False`); raises `ValueError` if invalid |
| `urai_profil_json(sumber)` | `(profil_siap, [])` with NumPy arrays restored, or `(None, errors)` |
| `simpan_profil_lokal(data_profil, jalur_berkas)` | writes validated JSON to disk and returns `Path` |
| `muat_profil_lokal(jalur_berkas)` | `(profil_siap, [])` or `(None, errors)` |

The dashboard saves local profiles to `local_profiles/profil_lokal.json` (git-ignored). Loading or uploading a profile restores the matrix, scenario, custom criteria, pairwise edits, and point conditions; **Reset** still restores the paper data, `S0`, and the default point conditions, and never writes to `data/*.csv`. `tests/test_app.py` checks the save → reset → import round trip and the SHA-256 of every `data/*.csv`.

Two behaviours the dashboard depends on:

- **Row order is enforced, not assumed.** `muat_kinerja` and `muat_alternatif` reject a CSV whose identifiers are not exactly `A1`–`A5` in that order, because `prototype/ranking.py` addresses matrix columns positionally. The error names the first divergent row and the expected ID; duplicate IDs are rejected separately.
- **Directions come from the data.** `muat_penanda_manfaat()` derives the mask from `criteria.csv` on every call, so editing the CSV changes the mask without a code change. An unrecognised `direction` raises `ValueError` rather than being treated as a cost, because a typo would otherwise silently flip a criterion. The validation ranges are the exception: they are keyed by criterion ID, since `criteria.csv` carries no bound column and C7 is a benefit that still scores 1–5.

Files are read as `utf-8-sig`, so a UTF-8 file carrying a BOM — an Excel "CSV UTF-8" export, for instance — loads normally instead of reporting the key column as missing.

`validasi_kinerja` names the offending cell in every message, for example `A2, C4 harus di antara 1 dan 5 (diterima 7).` It has two reporting modes, and the difference matters to the dashboard:

- a cell that is not finite (NaN or infinite) is reported first and exclusively, since comparing NaN against a range bound yields nothing useful;
- otherwise every finite cell outside its range is reported, not just the first one.

Either way the result is a `list[str]`, never an exception, so the dashboard can hide rankings whenever it is non-empty.

### Role 2 interfaces (`prototype/ahp.py`, `prototype/scenarios.py`)

Pure Python with NumPy only; it never imports Streamlit and holds no mutable global state.

| Name | Returns |
| --- | --- |
| `muat_matriks_perbandingan()` | Original `7 × 7` matrix from the paper CSV |
| `hitung_ahp()` | `HasilAHP` with `.bobot` and `.cr`, also unpackable as `(bobot, cr)` |
| `hitung_ahp_dinamis(matriks_perbandingan, id_kriteria)` | `HasilAHP` for an extended pairwise matrix |
| `perbarui_sel_perbandingan(matriks, baris, kolom, nilai)` | New `np.ndarray` copy with cell `[baris, kolom] = nilai` and its reciprocal `[kolom, baris] = 1 / nilai`; the input is not modified. Raises `ValueError` for a non-numeric, non-finite, or non-positive value, or a diagonal value other than `1.0` |
| `ID_SKENARIO` | `("S0", "S1", "S2", "S3")` |
| `LABEL_SKENARIO` | `dict[str, str]`, ID → display label (`"S1"` → `"S1 · Biaya"`) |
| `bobot_aktif(id_skenario, bobot_dasar)` | `np.ndarray` of `float`, shape `(7,)`, sum `1.0`, C1–C7 order |
| `format_cr(cr)` | `str`, for example `"CR 0,0059 (aproksimasi)"` |
| `catatan_skenario(id_skenario)` | `str` naming which criteria are fixed and the total of the rest |

Behaviours the dashboard and ranking tests depend on:

- **Functions take the ID, not the label.** `bobot_aktif("S1", ...)` is correct; `"S1 · Biaya"` raises `ValueError`. Labels live only in `LABEL_SKENARIO`.
- **Every preset starts from the baseline.** The input array is never modified. `S0` returns a copy, so switching S0 → S1 → S2 → S3 → S0 returns identical weights.
- **No rounding.** Weights keep full precision; rounding to four decimals happens only in `app.py`.
- **Invalid input raises `ValueError`:** unknown scenario ID, baseline not of shape `(7,)` (or `(len(id_kriteria),)` when extended criteria IDs are explicitly supplied), or baseline with non-finite or non-positive values.

### Role 3 interface (`prototype/ranking.py`)

| Function | Returns |
| --- | --- |
| `skor_topsis(matriks, bobot, penanda_manfaat)` | Five scores in A1–A5 order |
| `skor_saw(matriks, bobot, penanda_manfaat)` | Five scores in A1–A5 order |
| `urutkan_skor(skor)` | Dictionary keyed by alternative ID with `score` and `rank` for each result |

## Dynamic custom criteria (extended AHP $n \times n$)

To support exploratory sensitivity analysis beyond the seven paper criteria (`C1–C7`), the dashboard optionally accepts custom criteria (`C8–C15`, up to $n = 15$ total criteria) while preserving the `7 × 7` paper baseline unchanged whenever no custom criteria are active or after clicking **Reset**.

1. **Custom criterion definition.** Each custom criterion specifies a non-empty `name`, `unit`, `direction` (`benefit` or `cost`), and a validation rule preset (`range_1_5`: 1–5 fractional allowed; `positive`: > 0; or `range_0_100`: 0–100 with at least one positive value). A `cost` criterion may not use `range_0_100` because SAW cost normalization (`min / value`) forbids zero.
2. **Extended AHP pairwise matrix.** The upper-left `7 × 7` block always comes verbatim from `data/ahp_pairwise.csv` (keeping `0.333` as supplied). Each added criterion supplies positive Saaty ratios against all prior criteria; reciprocal entries are computed automatically as `1 / ratio` with `1.0` on the diagonal. Weights and approximate `lambda_max` use the same column-normalization and row-average method at full float precision, with Saaty's Random Index table `RI(n)` (`7 → 1.32`, `8 → 1.41`, `9 → 1.45`, `10 → 1.49`, `11 → 1.51`, `12 → 1.48`, `13 → 1.56`, `14 → 1.57`, `15 → 1.59`). If `CR >= 0.10`, the dashboard displays an inconsistency warning while keeping rankings visible for interactive tuning; invalid performance cells still hide all outputs.
3. **Extended scenario weights (`S0–S3`).** Passing `id_kriteria` (`C1–C7` followed by custom IDs) to `scenarios.bobot_aktif()` keeps the scenario's fixed weights exact (`S1`: `C6 = 0.25`, `C7 = 0.05`; `S2`: `C1 = 0.40`; `S3`: `C3 = 0.30`, `C4 = 0.30`) and scales all remaining criteria — including `C8+` — proportionally to the scenario's remaining total (`0.70`, `0.60`, `0.40`) so weights always sum to `1.0`.
4. **Extended ranking (`5 × n`).** `prototype/ranking.py` accepts any `5 × n` ($n \ge 1$) matrix paired with length-`n` weights and boolean `penanda_manfaat`, preserving exact behavior for `5 × 7`.

## Conceptual spatial corridor map (`prototype/spatial.py`)

Three supplementary UTF-8 CSV files map the five paper intervention packages (`A1–A5`) onto conceptual transfer nodes and movement flows along the Jatinangor higher-education corridor without altering any paper CSV:

| File | Structure | Used by |
| --- | --- | --- |
| `data/corridor_nodes.csv` | Twelve actual arterial transit stop coordinates along Jl. Raya Jatinangor (`N1–N12`: Angkot IPDN, IPDN B, IPDN A, IKOPIN, Halte ITB, Toserba Griya, Jatos, Unpad, Arnes Shuttle, Lintas Shuttle, Bhisa Shuttle, Gerlam Unpad) tagged by transport mode (`Bus`, `Angkot`, `Bus & Angkot`, `Shuttle Bus`) | `prototype/spatial.py` and PyDeck map |
| `data/corridor_node_conditions.csv` | Five conceptual 1–5 condition scores for each point N1–N12; fractional values are allowed | `prototype/data.py`: `muat_kondisi_simpul()`, `validasi_kondisi_simpul()`; `prototype/spatial.py`: point-level priority |
| `data/corridor_transfers.csv` | Directional transfer segments and actions keyed by `alternative` (`A1–A5`), `from_node`, and `to_node` | `prototype/spatial.py` and PyDeck map |

`prototype/spatial.py` is pure Python (no Streamlit or PyDeck imports). It translates the active TOPSIS ranking into highlighted recommendation nodes and transfer arcs (including rank-1 tie unions, mode filtering across `Bus`/`Angkot`/`Shuttle Bus`, and optional package previews). While stop coordinates reflect actual Jatinangor transit stop locations supplied by the team, package-to-transfer mappings remain **conceptual sensitivity illustrations** rather than field traffic surveys, and all spatial outputs are hidden automatically whenever matrix validation fails.


### Per-point priority and package recommendation

`buat_rekomendasi_per_simpul(simpul, kondisi_simpul, bobot_aktif, id_kriteria, skor_topsis, alternatif)` returns 12 records ordered by urgency. It first calls `validasi_kondisi_simpul()`; invalid condition data raises `ValueError`. The weight vector is paired with `id_kriteria`, so C1, C2, C4, and C5 are read by ID even when extra criteria are active.

The flow score is the mean of congestion and drop-off disorder. Urgency is the weighted mean of flow (weight C1 + C2), pedestrian conflict (C4), and feeder gap (C5), converted from 1–5 to 0–100 with `25 × (weighted_mean − 1)`. Implementation complexity does not reduce the urgency score; it only controls A5 eligibility.

A5 is selected when at least two of the four issue scores are `>= 4` and implementation complexity is `< 4`. Otherwise, the highest issue selects A1 (drop-off disorder), A2 (pedestrian conflict), A3 (congestion), or A4 (feeder gap). If the highest issue is tied, the active TOPSIS score breaks the tie; TOPSIS scores within `1e-12` are tied and the lower package ID wins. When all four issue scores equal `1`, the package is still chosen among A1–A4 by the same TOPSIS tie rule and the reason is `Urgensi minimum`.

Urgency ranks use descending full-precision scores and competition ranking with tolerance `1e-12` (`1, 1, 3`). Points within a tied group are ordered by numeric point ID (for example, N2 before N10). RGBA colors are gray below 50, orange from 50 to below 75, and red from 75 upward. Machine-precision differences within `1e-12` of a color threshold are treated as that exact threshold.

Each returned record has this handoff contract for Role 4:

| Key | Type | Meaning |
| --- | --- | --- |
| `node_id` | `str` | Point ID (`N1`–`N12`) |
| `skor_urgensi` | `float` | Urgency score from 0 to 100 |
| `peringkat_urgensi` | `int` | Competition rank among 12 points |
| `kode_paket` | `str` | Recommended package (`A1`–`A5`) |
| `alasan` | `str` | Short recommendation reason for the point tooltip |
| `warna_rgba` | `list[int]` | RGBA color for the point marker |
