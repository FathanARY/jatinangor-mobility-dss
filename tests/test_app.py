from __future__ import annotations

from pathlib import Path
import subprocess
import sys

REPO_ROOT = Path(__file__).resolve().parents[1]


def _run_apptest_script(script: str) -> None:
    """Jalankan skrip AppTest di subproses terisolasi agar sys.modules tetap bersih."""
    result = subprocess.run(
        [sys.executable, "-c", script],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, (
        f"Subproses AppTest gagal (kode {result.returncode}).\n"
        f"STDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
    )


def test_app_live_flow_scenarios_validation_edit_and_reset() -> None:
    script = """
import numpy as np
from streamlit.testing.v1 import AppTest
from prototype.data import load_performance

at = AppTest.from_file("prototype/app.py").run()
assert not at.exception, f"Exception awal: {at.exception}"
assert [t.value for t in at.title] == ["DSS Mobilitas Jatinangor"]
assert len(at.data_editor) == 1
assert at.data_editor[0].editing_mode == "fixed"
assert at.data_editor[0].value.shape == (5, 9)
assert at.selectbox[0].value == "S0"
assert at.selectbox[0].options == [
    "S0 · Dasar",
    "S1 · Biaya",
    "S2 · Kelancaran arus",
    "S3 · Pejalan kaki",
]
assert ("CR dasar AHP", "0.0059 (aproksimasi)") in [(m.label, m.value) for m in at.metric]
assert any("Data asli paper" in s.value for s in at.success)
assert any("0.8665" in i.value for i in at.info)
assert any("0.9639" in i.value for i in at.info)
assert not any("Stub" in w.value for w in at.warning)
assert len(at.get("vega_lite_chart")) == 1
assert len(at.dataframe) == 6

# Pindah ke S1 (perhitungan langsung lewat ranking.py)
at.selectbox[0].set_value("S1").run()
assert not at.exception
assert at.selectbox[0].value == "S1"
assert any("0.6138" in i.value for i in at.info)
assert len(at.get("vega_lite_chart")) == 1
assert len(at.dataframe) == 6

# Input tidak valid: A2, C4 = 7.0 -> tampilkan error & sembunyikan hasil
at.session_state["performance_editor_0"] = {
    "edited_rows": {1: {"C4": 7.0}},
    "added_rows": [],
    "deleted_rows": [],
}
at.run()
assert not at.exception
assert len(at.error) == 1
assert "A2, C4" in at.error[0].value
assert any("Simulasi hasil edit" in w.value for w in at.warning)
assert len(at.get("vega_lite_chart")) == 0
assert len(at.dataframe) == 4

# Input kosong: A1, C1 = None -> tampilkan error sel & sembunyikan hasil
at.session_state["performance_editor_0"] = {
    "edited_rows": {0: {"C1": None}},
    "added_rows": [],
    "deleted_rows": [],
}
at.run()
assert not at.exception
assert len(at.error) == 1
assert "A1, C1" in at.error[0].value
assert len(at.get("vega_lite_chart")) == 0
assert len(at.dataframe) == 4

# Edit valid: di S1 ubah A5, C6 = 1.0 -> A5 peringkat 1 TOPSIS 1.0000
at.session_state["performance_editor_0"] = {
    "edited_rows": {4: {"C6": 1.0}},
    "added_rows": [],
    "deleted_rows": [],
}
at.run()
assert not at.exception
assert len(at.error) == 0
assert any("Simulasi hasil edit" in w.value for w in at.warning)
assert any("A5" in i.value and "1.0000" in i.value for i in at.info)
assert len(at.get("vega_lite_chart")) == 1
assert len(at.dataframe) == 6

# Reset mengembalikan data asli paper dan S0
at.button(key="reset_button").click().run()
assert not at.exception
assert at.selectbox[0].value == "S0"
assert any("Data asli paper" in s.value for s in at.success)
assert len(at.error) == 0
assert len(at.get("vega_lite_chart")) == 1
assert len(at.dataframe) == 6
editor_df = at.data_editor[0].value
paper = load_performance()
actual = editor_df[["C1", "C2", "C3", "C4", "C5", "C6", "C7"]].to_numpy(dtype=float)
assert np.array_equal(actual, paper)
"""
    _run_apptest_script(script)
