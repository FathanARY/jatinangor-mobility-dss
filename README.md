# Jatinangor Mobility Decision Support System

An academic project for comparing five mobility interventions along the Jatinangor higher-education corridor. The planned local dashboard uses AHP to weight seven criteria, TOPSIS to rank the alternatives, and SAW to compare rankings across methods.

This repository contains the Streamlit dashboard, data loader and validation (`prototype/data.py`), baseline and extended $n \times n$ AHP calculation (`prototype/ahp.py`), scenario weight presets (`prototype/scenarios.py`), TOPSIS and SAW ranking (`prototype/ranking.py`), conceptual corridor spatial mapping (`prototype/spatial.py`), dashboard integration/adapter logic (`prototype/dashboard.py`, `prototype/app.py`), synthetic inputs, conceptual Jatinangor corridor node/transfer CSVs, paper-based regression fixtures, and implementation notes for the five-person team.

## Setup and run locally

Create and activate a Python virtual environment (`.venv`) from the repository root, then install the pinned runtime dependencies:

**Windows (PowerShell):**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r prototype/requirements.txt
```

**macOS / Linux:**

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r prototype/requirements.txt
```

To run the automated test suite locally as well, install `pytest` into `.venv` (kept outside `prototype/requirements.txt`):

```sh
python -m pip install pytest
```

Open the dashboard with one command (from an activated `.venv`, or prefix with `.\.venv\Scripts\python.exe` on Windows):

```sh
python -m streamlit run prototype/app.py
```

Open `http://localhost:8501` if your browser does not open automatically. The dashboard integrates `prototype/data.py`, `prototype/ahp.py`, `prototype/scenarios.py`, `prototype/ranking.py`, and `prototype/spatial.py` (rendered with pinned `pydeck==0.9.3` on Carto road tiles, requiring no Mapbox API key) to provide:

- the 5 × 7 default paper performance matrix editor (35 editable cells) plus optional **custom criteria (`C8–C15`)** with extended $n \times n$ AHP Saaty pairwise comparisons and automatic `RI(n)` consistency ratio calculation;
- per-cell validation with hidden rankings, charts, and map whenever any input cell is invalid;
- `S0–S3` scenario presets (automatically scaling custom criteria proportionally alongside non-fixed baseline criteria);
- live TOPSIS and SAW ranking tables with tie handling and S0 vs active comparison chart computed on the displayed matrix;
- an interactive **Jatinangor Corridor Transfer Recommendation Map** plotting 12 actual arterial transit stop coordinates along Jl. Raya Jatinangor (`N1–N12`: Bus Trans Metro Pasundan, Angkot, and Shuttle Bus — Arnes, Lintas, Bhisa) with mode filtering and highlighted priority nodes for the winning TOPSIS package (updating live across scenarios, cell edits, and custom criteria), plus clickable node inspection and one-click reset to the paper matrix and `S0`;
- a **Mode Per Titik** map view with an editable *Kondisi 12 Titik (N1–N12)* table (five conceptual 1–5 condition scores per point) that ranks point urgency `#1–#12` and recommends a package per point;
- an **Edit Pairwise AHP C1–C7** panel that changes one pairwise ratio at a time (the reciprocal cell updates automatically) and recomputes weights, approximate CR, rankings, and the map, with a *Pulihkan pairwise* button to return to `data/ahp_pairwise.csv`;
- a **Profil simulasi** panel to save/load a local profile, download it as `.json`, or upload a `.json` profile. A profile stores the matrix, scenario, custom criteria, pairwise edits, and point conditions. Local profiles are written to `local_profiles/` (git-ignored); `data/*.csv` is never overwritten, and **Reset** still returns to the paper data and `S0`.

Run the automated test suite (`-rs` lists any skipped test; the expected result is 0 skipped, 0 failed):

```sh
python -m pytest -v -rs
```

`tests/test_app.py` drives the dashboard end to end with Streamlit `AppTest`, one subprocess per flow, so it is the slowest file (about a minute). Run it on its own with `python -m pytest tests/test_app.py -v -rs`. The flows it covers, and the cases that still need a manual browser check, are listed in [docs/skenario-uji-e2e.md](docs/skenario-uji-e2e.md). The tests write profiles to a temporary folder, not to `local_profiles/`.

### Auditing the data against the paper

`data/*.csv` and `tests/fixtures/expected_rankings.csv` are transcriptions of the
UTS paper, so they can drift from it silently. `tools/audit_paper_vs_repo.py`
recomputes every number from the CSVs — AHP weights, CR, all TOPSIS and SAW
scores across S0–S3, and every rank — and compares them with the values in the
paper, along with the criterion names, units, directions, and row order:

```sh
python tools/audit_paper_vs_repo.py
```

The paper itself lives outside this repository. The script looks for it in a few
nearby locations; if it cannot find it, pass the path explicitly:

```sh
python tools/audit_paper_vs_repo.py --paper /path/to/paper-dss-jatinangor-ieee.md
```

Exit code `0` means the data still matches the paper. Any mismatch prints the
label, the value found, and the value expected, and exits `1`. Run this after
editing a CSV under `data/`.

## Repository layout

```text
prototype/          Streamlit app and pure-Python modules (data, profiles, ahp, scenarios, ranking, spatial, dashboard)
data/               Paper definitions/matrices, conceptual Jatinangor corridor CSVs, and dataset dictionary (data/README.md)
tests/              Unit tests per module and AppTest end-to-end flows (test_app.py)
tests/fixtures/     Expected scores and ranks transcribed from the UTS paper
docs/               Model reference, team code map (peta-kode-tim.md), demo script (demo-script.md), E2E test scenarios (skenario-uji-e2e.md), and handover docs
tools/              audit_paper_vs_repo.py: audits the CSVs against the paper
local_profiles/     Saved simulation profiles (created on first save, git-ignored)
```

## Demo target

With the paper's synthetic performance matrix, A5 (**Gabungan empat paket (A1–A4)** in the dashboard) ranks first in the baseline TOPSIS scenario with a score of **0.8665**. A5 combines the four proposals in stages. Raising the priority of implementation cost puts A2 (**Trotoar dan tempat menyeberang**) first at **0.6138**. The scores illustrate the model's sensitivity to weights. Field observations and validated local scoring would be needed to use the model for a corridor decision.

Start with the [implementation reference](docs/model-reference.md) for data formats, module boundaries, and acceptance targets, [data dictionary](data/README.md) for dataset provenance, [team code map](docs/peta-kode-tim.md) for a quick module walkthrough, [demo script](docs/demo-script.md) for presentation steps and manual checks, and [E2E test scenarios](docs/skenario-uji-e2e.md) for what the automated dashboard tests cover. [Work plan](docs/work-plan.md) maps the five roles onto concrete task IDs and shows which six handoffs actually require waiting.
