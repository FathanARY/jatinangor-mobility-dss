# Jatinangor Mobility Decision Support System

An academic project for comparing five mobility interventions along the Jatinangor higher-education corridor. The planned local dashboard uses AHP to weight seven criteria, TOPSIS to rank the alternatives, and SAW to compare rankings across methods.

This repository is at the setup stage. It contains the synthetic inputs, paper-based regression fixtures, and implementation notes for the five-person team. The Streamlit app and automated tests are next.

## Repository layout

```text
prototype/          Streamlit app and Python modules
data/               Alternative and criterion definitions, plus default input matrices
tests/fixtures/     Expected scores and ranks transcribed from the UTS paper
docs/               Model assumptions, formulas, validation rules, and team handoffs
```

## Demo target

With the paper's synthetic performance matrix, the integrated package (A5) ranks first in the baseline TOPSIS scenario with a score of **0.8665**. Raising the priority of implementation cost puts inclusive sidewalks and crossings (A2) first at **0.6138**. The scores illustrate the model's sensitivity to weights. Field observations and validated local scoring would be needed to use the model for a corridor decision.

Start with the [implementation reference](docs/model-reference.md) for data formats, module boundaries, and acceptance targets.
