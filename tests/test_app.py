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


def test_app_stub_flow_validation_hide_and_reset() -> None:
    script = """
import numpy as np
from streamlit.testing.v1 import AppTest
import prototype.dashboard as dashboard_module
from prototype.data import load_performance

# Simulasikan mode stub saat modul opsional (scenarios, ranking) belum tersedia.
dashboard_module._try_import = lambda _module_name: None

at = AppTest.from_file("prototype/app.py", default_timeout=15).run()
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
assert len(at.get("vega_lite_chart")) == 1
assert len(at.get("deck_gl_json_chart")) == 1
assert len(at.dataframe) == 9

# Pindah ke S1 (mode stub)
at.selectbox[0].set_value("S1").run()
assert not at.exception
assert at.selectbox[0].value == "S1"
assert any("0.6138" in i.value for i in at.info)
assert len(at.get("vega_lite_chart")) == 1
assert len(at.get("deck_gl_json_chart")) == 1

# Input tidak valid: A2, C4 = 7.0 -> tampilkan error & sembunyikan hasil + peta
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
assert len(at.get("deck_gl_json_chart")) == 0
assert len(at.dataframe) == 5

# Input kosong: A1, C1 = None -> tampilkan error sel & sembunyikan hasil + peta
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
assert len(at.get("deck_gl_json_chart")) == 0
assert len(at.dataframe) == 5

# Perbaiki edit -> hasil & peta muncul lagi
at.session_state["performance_editor_0"] = {
    "edited_rows": {4: {"C6": 1.0}},
    "added_rows": [],
    "deleted_rows": [],
}
at.run()
assert not at.exception
assert len(at.error) == 0
assert any("Simulasi hasil edit" in w.value for w in at.warning)
assert len(at.get("vega_lite_chart")) == 1
assert len(at.get("deck_gl_json_chart")) == 1
assert len(at.dataframe) == 8

# Reset mengembalikan data asli paper dan S0
at.button(key="reset_button").click().run()
assert not at.exception
assert at.selectbox[0].value == "S0"
assert any("Data asli paper" in s.value for s in at.success)
assert len(at.error) == 0
assert len(at.get("vega_lite_chart")) == 1
assert len(at.get("deck_gl_json_chart")) == 1
assert len(at.dataframe) == 9
editor_df = at.data_editor[0].value
paper = load_performance()
actual = editor_df[["C1", "C2", "C3", "C4", "C5", "C6", "C7"]].to_numpy(dtype=float)
assert np.array_equal(actual, paper)
"""
    _run_apptest_script(script)


def test_app_live_integration_and_tied_rank_display() -> None:
    script = """
import sys
from types import ModuleType
import numpy as np
from streamlit.testing.v1 import AppTest

scenarios_mod = ModuleType("prototype.scenarios")
scenarios_mod.SCENARIO_IDS = ("S0", "S1", "S2", "S3")
scenarios_mod.SCENARIO_LABELS = {
    "S0": "S0 · Dasar",
    "S1": "S1 · Biaya",
    "S2": "S2 · Kelancaran arus",
    "S3": "S3 · Pejalan kaki",
}
def active_weights(scenario_id, baseline):
    if scenario_id == "S0":
        return baseline
    return np.array([0.1, 0.1, 0.1, 0.1, 0.1, 0.45, 0.05], dtype=float)
scenarios_mod.active_weights = active_weights

ranking_mod = ModuleType("prototype.ranking")
def evaluate(matrix, weights, benefit_mask):
    # Simulasi peringkat 1 seri pada A1 & A5 saat matriks dimodifikasi (A5/C6 == 1)
    if float(matrix[4, 5]) == 1.0 and float(weights[5]) > 0.2:
        return {
            "TOPSIS": {
                "scores": np.array([0.95, 0.60, 0.40, 0.30, 0.95]),
                "ranks": np.array([1, 3, 4, 5, 1]),
            },
            "SAW": {
                "scores": np.array([0.80, 0.70, 0.60, 0.50, 0.99]),
                "ranks": np.array([2, 3, 4, 5, 1]),
            },
        }
    return {
        "TOPSIS": {
            "scores": np.array([0.2314, 0.5911, 0.2532, 0.4585, 0.8665]),
            "ranks": np.array([5, 2, 4, 3, 1]),
        },
        "SAW": {
            "scores": np.array([0.5752, 0.6712, 0.5739, 0.6191, 0.9639]),
            "ranks": np.array([4, 2, 5, 3, 1]),
        },
    }
ranking_mod.evaluate = evaluate

sys.modules["prototype.scenarios"] = scenarios_mod
sys.modules["prototype.ranking"] = ranking_mod

at = AppTest.from_file("prototype/app.py", default_timeout=15).run()
assert not at.exception
assert not any("Stub" in w.value for w in at.warning)
assert not any("belum tersedia" in i.value for i in at.info)
assert len(at.get("vega_lite_chart")) == 1
assert len(at.get("deck_gl_json_chart")) == 1
assert len(at.dataframe) == 9

at.selectbox[0].set_value("S1").run()
at.session_state["performance_editor_0"] = {
    "edited_rows": {4: {"C6": 1.0}},
    "added_rows": [],
    "deleted_rows": [],
}
at.run()
assert not at.exception
assert any("Peringkat 1 bersama (seri)" in s.value for s in at.success)
assert any("A1" in s.value and "A5" in s.value for s in at.success)
assert any("peringkat 1 seri" in s.value.lower() for s in at.success)
assert len(at.get("vega_lite_chart")) == 1
assert len(at.get("deck_gl_json_chart")) == 1
assert len(at.dataframe) == 9
"""
    _run_apptest_script(script)


def test_app_live_full_integration_flow() -> None:
    script = """
import numpy as np
from streamlit.testing.v1 import AppTest
from prototype.data import load_performance

at = AppTest.from_file("prototype/app.py", default_timeout=15).run()
assert not at.exception, f"Exception awal: {at.exception}"
assert not any("Stub" in w.value for w in at.warning)
assert not any("belum tersedia" in i.value for i in at.info)
assert at.selectbox[0].value == "S0"
assert ("CR dasar AHP", "0.0059 (aproksimasi)") in [(m.label, m.value) for m in at.metric]
assert ("Total bobot aktif", "1.0000") in [(m.label, m.value) for m in at.metric]
assert ("Titik rekomendasi aktif", "12 / 12 simpul") in [(m.label, m.value) for m in at.metric]
assert any("Data asli paper" in s.value for s in at.success)
a5_label = "Gabungan empat paket (A1–A4)"
editor = at.data_editor[0].value.set_index("Alternatif")
assert editor.loc["A5", "Paket"] == a5_label
assert any(a5_label in i.value and "0.8665" in i.value for i in at.info)
assert any(a5_label in i.value and "0.9639" in i.value for i in at.info)
assert len(at.get("vega_lite_chart")) == 1
assert len(at.get("deck_gl_json_chart")) == 1
assert len(at.dataframe) == 9

# Cek perpindahan skenario S0 -> S1 -> S2 -> S3 -> S0 dan pergeseran peta
at.selectbox[0].set_value("S1").run()
assert not at.exception
assert any("Trotoar dan tempat menyeberang" in i.value and "0.6138" in i.value for i in at.info)
assert ("Titik rekomendasi aktif", "8 / 12 simpul") in [(m.label, m.value) for m in at.metric]
assert ("Paket ditampilkan", "A2") in [(m.label, m.value) for m in at.metric]
assert len(at.dataframe) == 9

at.selectbox[0].set_value("S2").run()
assert not at.exception
assert any("A5" in i.value and "0.8939" in i.value for i in at.info)

at.selectbox[0].set_value("S3").run()
assert not at.exception
assert any("A5" in i.value and "0.8976" in i.value for i in at.info)

at.selectbox[0].set_value("S0").run()
assert not at.exception
assert any("A5" in i.value and "0.8665" in i.value for i in at.info)

# Kembali ke S1 lalu uji input tidak valid & kolom C3 nol semua -> hasil & peta disembunyikan
at.selectbox[0].set_value("S1").run()
at.session_state["performance_editor_0"] = {
    "edited_rows": {1: {"C4": 7.0}},
    "added_rows": [],
    "deleted_rows": [],
}
at.run()
assert not at.exception
assert len(at.error) == 1
assert "A2, C4" in at.error[0].value
assert len(at.get("vega_lite_chart")) == 0
assert len(at.get("deck_gl_json_chart")) == 0
assert len(at.dataframe) == 5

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
assert len(at.get("deck_gl_json_chart")) == 0
assert len(at.dataframe) == 5

at.session_state["performance_editor_0"] = {
    "edited_rows": {row_idx: {"C3": 0.0} for row_idx in range(5)},
    "added_rows": [],
    "deleted_rows": [],
}
at.run()
assert not at.exception
assert len(at.error) == 1
assert "C3" in at.error[0].value
assert len(at.get("vega_lite_chart")) == 0
assert len(at.get("deck_gl_json_chart")) == 0
assert len(at.dataframe) == 5

# Uji target sensitivitas di S1: ubah A5/C6 dari 5 ke 1 -> A5 peringkat 1 (1.0000) & peta kembali 12/12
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
assert ("Titik rekomendasi aktif", "12 / 12 simpul") in [(m.label, m.value) for m in at.metric]
assert len(at.get("vega_lite_chart")) == 1
assert len(at.get("deck_gl_json_chart")) == 1
assert len(at.dataframe) == 9

# Uji tampilan seri peringkat 1 tanpa mock (semua 5 baris disamakan dengan baris A1)
paper = load_performance()
row_a1 = {f"C{c + 1}": float(paper[0, c]) for c in range(7)}
at.session_state["performance_editor_0"] = {
    "edited_rows": {row_idx: dict(row_a1) for row_idx in range(1, 5)},
    "added_rows": [],
    "deleted_rows": [],
}
at.run()
assert not at.exception
assert len(at.error) == 0
assert any("Peringkat 1 bersama (seri)" in s.value and "0.5000" in s.value for s in at.success)
assert any("Peringkat 1 bersama (seri)" in s.value and "1.0000" in s.value for s in at.success)

# Reset memulihkan matriks paper & skenario S0
at.button(key="reset_button").click().run()
assert not at.exception
assert at.selectbox[0].value == "S0"
assert any("Data asli paper" in s.value for s in at.success)
assert len(at.error) == 0
assert any("A5" in i.value and "0.8665" in i.value for i in at.info)
assert any("A5" in i.value and "0.9639" in i.value for i in at.info)
assert len(at.get("vega_lite_chart")) == 1
assert len(at.get("deck_gl_json_chart")) == 1
assert len(at.dataframe) == 9
editor_df = at.data_editor[0].value
actual = editor_df[["C1", "C2", "C3", "C4", "C5", "C6", "C7"]].to_numpy(dtype=float)
assert np.array_equal(actual, paper)
"""
    _run_apptest_script(script)


def test_app_dynamic_criteria_and_spatial_map_flow() -> None:
    script = """
import numpy as np
from streamlit.testing.v1 import AppTest
from prototype.data import CRITERIA_IDS, load_performance

at = AppTest.from_file("prototype/app.py", default_timeout=15).run()
assert not at.exception
assert at.data_editor[0].value.shape == (5, 9)

# 1. Uji penolakan definisi invalid (cost + 0-100)
at.text_input(key="new_criterion_name").set_value("Emisi relatif")
at.text_input(key="new_criterion_unit").set_value("indeks 0–100")
at.radio(key="new_criterion_direction").set_value("cost")
at.radio(key="new_criterion_rule_kind").set_value("range_0_100")
at.button[1].click().run()  # form submit button untuk tambah C8
assert not at.exception
assert any("cost" in e.value.lower() and "0–100" in e.value for e in at.error)
assert at.data_editor[0].value.shape == (5, 9)

# 2. Tambah C8 valid yang sangat mengunggulkan A4 -> peringkat 1 & peta bergeser ke A4
at.text_input(key="new_criterion_name").set_value("Kapasitas parkir komunal")
at.text_input(key="new_criterion_unit").set_value("skor 1–5")
at.radio(key="new_criterion_direction").set_value("benefit")
at.radio(key="new_criterion_rule_kind").set_value("range_1_5")
vals = [1.0, 1.0, 1.0, 5.0, 1.0]
for idx, val in enumerate(vals):
    at.number_input(key=f"new_criterion_val_C8_{idx}").set_value(val)
for cid in CRITERIA_IDS:
    at.select_slider(key=f"new_criterion_pair_C8_{cid}").set_value("9 · Mutlak lebih penting")
at.button[1].click().run()
assert not at.exception, f"Exception setelah tambah C8: {at.exception}"
assert len(at.error) == 0
assert at.data_editor[0].value.shape == (5, 10)
assert "C8" in list(at.data_editor[0].value.columns)
assert any(m.label == "CR AHP (8 kriteria)" for m in at.metric)
assert ("Total bobot aktif", "1.0000") in [(m.label, m.value) for m in at.metric]
assert ("Paket ditampilkan", "A4") in [(m.label, m.value) for m in at.metric]
assert ("Titik rekomendasi aktif", "9 / 12 simpul") in [(m.label, m.value) for m in at.metric]
assert len(at.get("deck_gl_json_chart")) == 1

# Uji filter moda Shuttle Bus -> 3 titik shuttle aktif pada A4
at.radio(key="map_mode_filter").set_value("Shuttle Bus").run()
assert not at.exception
assert ("Titik rekomendasi aktif", "3 / 3 simpul") in [(m.label, m.value) for m in at.metric]

# 3. Edit sel C8 menjadi di luar rentang -> tampilkan error A2, C8 dan sembunyikan hasil & peta
editor_ver = at.session_state["editor_version"]
at.session_state[f"performance_editor_{editor_ver}"] = {
    "edited_rows": {1: {"C8": 7.0}},
    "added_rows": [],
    "deleted_rows": [],
}
at.run()
assert not at.exception
assert any("A2, C8" in e.value for e in at.error)
assert len(at.get("vega_lite_chart")) == 0
assert len(at.get("deck_gl_json_chart")) == 0

# 4. Reset mengembalikan tepat 7 kriteria paper & S0 (A5 -> 12/12 simpul)
at.button(key="reset_button").click().run()
assert not at.exception
assert at.data_editor[0].value.shape == (5, 9)
assert "C8" not in list(at.data_editor[0].value.columns)
assert ("CR dasar AHP", "0.0059 (aproksimasi)") in [(m.label, m.value) for m in at.metric]
assert ("Paket ditampilkan", "A5") in [(m.label, m.value) for m in at.metric]
assert ("Titik rekomendasi aktif", "12 / 12 simpul") in [(m.label, m.value) for m in at.metric]
paper = load_performance()
actual = at.data_editor[0].value[["C1", "C2", "C3", "C4", "C5", "C6", "C7"]].to_numpy(dtype=float)
assert np.array_equal(actual, paper)
"""
    _run_apptest_script(script)
