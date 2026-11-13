import csv
from pathlib import Path

import streamlit as st


PERFORMANCE_CSV = Path(__file__).resolve().parents[1] / "data" / "performance.csv"
SCENARIOS = (
    "S0 · Dasar",
    "S1 · Biaya",
    "S2 · Kelancaran arus",
    "S3 · Pejalan kaki",
)

st.set_page_config(page_title="DSS Mobilitas Jatinangor", layout="wide")
st.title("DSS Mobilitas Jatinangor")

st.header("Input")
st.caption("Matriks kinerja sintetis dari Tabel IV paper UTS.")
with PERFORMANCE_CSV.open(encoding="utf-8", newline="") as source:
    performance = []
    for row in csv.DictReader(source):
        alternative = row.pop("alternative")
        criteria_values = {criterion: float(value) for criterion, value in row.items()}
        performance.append({"Alternatif": alternative, **criteria_values})
st.dataframe(performance, hide_index=True, width="stretch")

st.header("Skenario")
scenario = st.selectbox("Pilih skenario", SCENARIOS)

st.header("Hasil")
st.info(f"Hasil {scenario} akan tampil setelah AHP, TOPSIS, dan SAW terintegrasi.")
