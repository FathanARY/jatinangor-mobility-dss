import numpy as np
import pytest

from prototype import ahp, scenarios

BASELINE_DISPLAY = [0.1837, 0.1045, 0.1837, 0.3031, 0.1045, 0.0602, 0.0602]


@pytest.fixture(scope="module")
def baseline():
    return np.asarray(ahp.calculate_ahp().weights, dtype=float)


def test_constants_match_reference():
    assert scenarios.SCENARIO_IDS == ("S0", "S1", "S2", "S3")
    assert scenarios.SCENARIO_LABELS["S0"] == "S0 · Dasar"
    assert set(scenarios.SCENARIO_LABELS) == set(scenarios.SCENARIO_IDS)


def test_s0_matches_machine_numbers(baseline):
    w = scenarios.active_weights("S0", baseline)
    assert np.round(w, 4).tolist() == BASELINE_DISPLAY


@pytest.mark.parametrize("sid", scenarios.SCENARIO_IDS)
def test_weights_sum_to_one(baseline, sid):
    w = scenarios.active_weights(sid, baseline)
    assert w.shape == (7,)
    assert w.sum() == pytest.approx(1.0, abs=1e-12)


@pytest.mark.parametrize("sid", ["S1", "S2", "S3"])
def test_fixed_weights_exact_and_rest_proportional(baseline, sid):
    w = scenarios.active_weights(sid, baseline)
    fixed = scenarios.FIXED_WEIGHTS[sid]
    idx = {c: i for i, c in enumerate(scenarios.CRITERION_IDS)}
    for c, v in fixed.items():
        assert w[idx[c]] == pytest.approx(v, abs=1e-15)
    rest = [i for c, i in idx.items() if c not in fixed]
    assert w[rest].sum() == pytest.approx(scenarios.REMAINING_TOTAL[sid], abs=1e-12)
    assert w[rest] / w[rest].sum() == pytest.approx(baseline[rest] / baseline[rest].sum(), abs=1e-12)


def test_s1_c1_to_c5_total_is_070(baseline):
    assert scenarios.active_weights("S1", baseline)[:5].sum() == pytest.approx(0.70, abs=1e-12)


def test_roundtrip_is_exact_and_input_untouched(baseline):
    original = baseline.copy()
    first = {s: scenarios.active_weights(s, baseline) for s in scenarios.SCENARIO_IDS}
    for s in ("S1", "S2", "S3", "S0", "S1"):
        scenarios.active_weights(s, baseline)
    again = {s: scenarios.active_weights(s, baseline) for s in scenarios.SCENARIO_IDS}
    for s in scenarios.SCENARIO_IDS:
        assert np.array_equal(first[s], again[s])
    assert np.array_equal(baseline, original)
    assert np.array_equal(first["S0"], baseline)


def test_s0_returns_copy(baseline):
    w = scenarios.active_weights("S0", baseline)
    w[0] = 99
    assert baseline[0] != 99


def test_unknown_id_and_bad_baseline(baseline):
    with pytest.raises(ValueError):
        scenarios.active_weights("S9", baseline)
    with pytest.raises(ValueError):
        scenarios.active_weights("S1", np.ones(6))
    with pytest.raises(ValueError):
        scenarios.active_weights("S1", np.array([np.nan] + [0.1] * 6))


def test_ui_text():
    assert scenarios.format_cr(0.00586460) == "CR 0,0059 (aproksimasi)"
    assert "C6 = 0,25" in scenarios.scenario_note("S1")
    assert "0,70" in scenarios.scenario_note("S1")
    assert "tidak ada" in scenarios.scenario_note("S0")