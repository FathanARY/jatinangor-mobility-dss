# Implementation reference

## Source and scope

The submitted *Paper UTS*, Section IV, defines five mobility intervention packages (Table II), seven criteria (Table III), the AHP pairwise matrix and synthetic performance matrix (Table IV), and comparison results (Tables V–VI). The data files and regression fixture transcribe the values needed for the prototype. A0 describes the status quo and has no performance row. C6 is a 1–5 score for CAPEX–OPEX burden.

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
| 5 · QA and demo | Turn the paper fixtures into automated checks and verify S0 → S1 → edit → reset in the app. Document setup and test the demo on a second laptop. |

The baseline CR is `0.00586460` to eight decimals. Baseline weights in C1–C7 order display as `0.1837, 0.1045, 0.1837, 0.3031, 0.1045, 0.0602, 0.0602`. The fixture holds all 20 published TOPSIS scores and five published SAW scores, with ranks. In S1, editing A5/C6 from `5` to `1` should move A5 to first at TOPSIS `1.0000`. Reset should restore the paper's matrix and S0.

### Role 1 interface (`prototype/data.py`)

Pure Python with NumPy only; it never imports Streamlit and holds no mutable global state.

| Function | Returns |
| --- | --- |
| `load_alternatives(csv_path=DEFAULT_ALTERNATIVES_CSV)` | `list[dict]` with `alternative`, `name`, `description`, in CSV order |
| `load_criteria(csv_path=DEFAULT_CRITERIA_CSV)` | `list[dict]` with `criterion`, `name`, `unit`, `direction`, in CSV order |
| `load_benefit_mask(csv_path=DEFAULT_CRITERIA_CSV)` | `np.ndarray` of `bool`, shape `(7,)`, `True` for benefits |
| `load_performance(csv_path=DEFAULT_PERFORMANCE_CSV)` | `np.ndarray` of `float`, shape `(5, 7)`, rows A1–A5, columns C1–C7 |
| `validate_performance(matrix)` | `list[str]`; empty means valid |
| `reset_performance()` | fresh copy of the paper matrix |

Two behaviours the dashboard depends on:

- **Row order is enforced, not assumed.** `load_performance` and `load_alternatives` reject a CSV whose identifiers are not exactly `A1`–`A5` in that order, because `prototype/ranking.py` addresses matrix columns positionally.
- **Directions come from the data.** `BENEFIT_MASK` is derived from `criteria.csv` on every call, so editing the CSV changes the mask without a code change. The validation ranges are the exception: they are keyed by criterion ID, since `criteria.csv` carries no bound column and C7 is a benefit that still scores 1–5.

`validate_performance` reports every offending cell rather than stopping at the first one, and names the cell in the message, for example `A2, C4 harus di antara 1 dan 5 (diterima 7).` The dashboard must hide rankings whenever this returns a non-empty list.
