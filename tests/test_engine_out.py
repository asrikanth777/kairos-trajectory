"""Engine-out stage 1 (src/kairos/engine_out.py) against Stage2Sim's own stage-1 model.

Slow: executes AE443_Stage2Sim.ipynb up to the baseline ascent (~1 min). Deselect with ``-m "not slow"``.
"""
from pathlib import Path

import numpy as np
import pytest

from kairos import engine_out as eo

NB = Path(__file__).resolve().parents[1] / "notebooks" / "AE443_Stage2Sim.ipynb"


@pytest.fixture(scope="module")
def g():
    return eo.load_stage2sim(NB)


@pytest.mark.slow
def test_no_failure_reproduces_simulate_s1i(g):
    """t_fail = inf must reproduce Stage2Sim's simulate_s1i exactly (same steps, same arithmetic)."""
    veh = g["B"]["veh"]
    ref = g["simulate_s1i"](g["KICK"], veh)
    new = eo.simulate_s1i_eo(g, g["KICK"], veh)
    for k in ("t", "r", "phi", "vr", "vt", "m", "q", "mach"):
        np.testing.assert_array_equal(new[k], ref[k], err_msg=k)
    assert new["t_bo"] == ref["t_bo"] and new["t_sw"] == ref["t_sw"]


@pytest.mark.slow
def test_engine_out_burnout_time_and_mass(g):
    """Cap never reached on two engines -> burnout when propellant runs out: t_bo = t_f + (m(t_f) - m_f1) c1 / (frac T1)."""
    veh, t_f, frac = g["B"]["veh"], 60.0, 2.0 / 3.0
    H = eo.simulate_s1i_eo(g, g["KICK"], veh, t_fail=t_f, frac=frac)
    m_f = veh["m0_1"] - g["T1"] * t_f / g["c1"]
    t_bo = t_f + (m_f - veh["mf_1"]) * g["c1"] / (frac * g["T1"])
    assert frac * g["T1"] / veh["mf_1"] < veh["a_cap"]          # premise: no throttle-down on two engines
    assert H["t"][-1] == pytest.approx(t_bo, abs=1e-9)
    assert H["m"][-1] == pytest.approx(veh["mf_1"], rel=1e-9)
    # mass flow drops to frac of nominal at t_f
    i = np.searchsorted(H["t"], [t_f - 1.0, t_f + 1.0])
    dt = np.diff(H["t"])                                         # the kick row repeats a time stamp (dt = 0)
    mdot = -np.diff(H["m"]) / np.where(dt > 0, dt, np.nan)
    assert mdot[i[0]] == pytest.approx(g["T1"] / g["c1"], rel=1e-9)
    assert mdot[i[1]] == pytest.approx(frac * g["T1"] / g["c1"], rel=1e-9)


def test_failure_after_throttle_down_rejected():
    g = dict(T1=7.357e6, c1=341.8 * 9.80665)
    veh = dict(a_cap=6 * 9.80665, m0_1=512446.0, mf_1=120318.0)
    with pytest.raises(ValueError):
        eo.s1_event_times(g, veh, 177.0, 2 / 3)
