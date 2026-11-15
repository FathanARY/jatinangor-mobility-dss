# Jatinangor Mobility Decision Support System

An academic project for comparing five mobility interventions along the Jatinangor higher-education corridor. The planned local dashboard uses AHP to weight seven criteria, TOPSIS to rank the alternatives, and SAW to compare rankings across methods.

This repository contains the Streamlit dashboard, data loader and validation (`prototype/data.py`), baseline AHP calculation (`prototype/ahp.py`), dashboard integration/adapter logic (`prototype/dashboard.py`, `prototype/app.py`), synthetic inputs, paper-based regression fixtures, and implementation notes for the five-person team.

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

Open `http://localhost:8501` if your browser does not open automatically. The dashboard provides the fixed 5 × 7 performance matrix editor (35 editable cells), per-cell validation with hidden results when invalid, AHP baseline weights and approximate CR, S0–S3 scenario selection, S0 vs active comparison chart, and reset to the paper matrix and S0. While `prototype/scenarios.py` (Role 2) and `prototype/ranking.py` (Role 3) are not yet merged, the UI falls back to S0 AHP weights and `tests/fixtures/expected_rankings.csv` preview stubs with an explicit banner.

Run the automated test suite:

```sh
python -m pytest -v
```

`tests/test_fixture_regression.py` checks the ranking engine against all 25 paper scores and the acceptance targets below. Until `prototype/ranking.py` (Role 3) and `prototype/scenarios.py` (Role 2) are merged, those checks are reported as **skipped**, not passed. Run `python -m pytest -rs` to list the skip reasons. Once both modules exist, the file must report no skips.

The manual browser checklist (S0 → S1 → edit → reset, invalid-input cases) and the four-minute demo order are in [docs/demo-script.md](docs/demo-script.md).

## Repository layout

```text
prototype/          Streamlit app and Python modules
data/               Alternative and criterion definitions, plus default input matrices
tests/fixtures/     Expected scores and ranks transcribed from the UTS paper
docs/               Model assumptions, formulas, validation rules, and team handoffs
```

## Demo target

With the paper's synthetic performance matrix, the integrated package (A5) ranks first in the baseline TOPSIS scenario with a score of **0.8665**. Raising the priority of implementation cost puts inclusive sidewalks and crossings (A2) first at **0.6138**. The scores illustrate the model's sensitivity to weights. Field observations and validated local scoring would be needed to use the model for a corridor decision.

Start with the [implementation reference](docs/model-reference.md) for data formats, module boundaries, and acceptance targets. [Work plan](docs/work-plan.md) maps the five roles onto concrete task IDs and shows which six handoffs actually require waiting.
