# Jatinangor Mobility Decision Support System

An academic project for comparing five mobility interventions along the Jatinangor higher-education corridor. The planned local dashboard uses AHP to weight seven criteria, TOPSIS to rank the alternatives, and SAW to compare rankings across methods.

This repository is at the setup stage. It contains the Streamlit scaffold, synthetic inputs, paper-based regression fixtures, and implementation notes for the five-person team.

## Run the scaffold locally

From the repository root, install the dependency once in a Python virtual environment:

```sh
python -m pip install -r prototype/requirements.txt
```

Then open the dashboard with one command:

```sh
python -m streamlit run prototype/app.py
```

Open `http://localhost:8501` if your browser does not open automatically. The page shows the synthetic matrix and the S0–S3 selector. The results section is reserved for the AHP, TOPSIS, and SAW integration.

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
