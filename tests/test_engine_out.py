"""Engine-out stage 1 (kairos.engine_out over kairos.stage1)."""
import numpy as np
import pytest

from kairos import engine_out as eo
from kairos import stage1
from kairos.mission import Mission, legacy_mission
from kairos.vehicle import charlie_vehicle

VEH, MIS = charlie_vehicle(), legacy_mission(pitchover=None)   # engine-out studies use the instant kick
K = 1.362


def test_no_failure_is_the_nominal_stage1():
    """t_fail = inf is exactly the nominal integrator (one code path)."""
    ref = stage1.fly(VEH, MIS, K)
    new = eo.simulate_s1i_eo(VEH, MIS, K)
    for k in ("t", "r", "phi", "vr", "vt", "m", "q", "mach"):
        np.testing.assert_array_equal(new[k], ref[k], err_msg=k)
    assert new["t_bo"] == ref["t_bo"] and new["t_sw"] == ref["t_sw"]


def test_engine_out_burnout_time_and_mass():
    """Cap never reached on two engines -> burnout when propellant runs out: t_bo = t_f + (m(t_f) - m_f1) c1 / (frac T1)."""
    t_f, frac = 60.0, 2.0 / 3.0
    T1, c1 = VEH.s1.engine.thrust_N, VEH.s1.engine.c_ms
    H = eo.simulate_s1i_eo(VEH, MIS, K, t_fail=t_f, frac=frac)
    m_f = VEH.m0_1 - T1 * t_f / c1
    t_bo = t_f + (m_f - VEH.mf_1) * c1 / (frac * T1)
    assert frac * T1 / VEH.mf_1 < VEH.a_cap
    assert H["t"][-1] == pytest.approx(t_bo, abs=1e-9)
    assert H["m"][-1] == pytest.approx(VEH.mf_1, rel=1e-9)
    i = np.searchsorted(H["t"], [t_f - 1.0, t_f + 1.0])
    dt = np.diff(H["t"])
    mdot = -np.diff(H["m"]) / np.where(dt > 0, dt, np.nan)
    assert mdot[i[0]] == pytest.approx(T1 / c1, rel=1e-9)
    assert mdot[i[1]] == pytest.approx(frac * T1 / c1, rel=1e-9)


def test_failure_after_throttle_down_rejected():
    with pytest.raises(ValueError):
        eo.s1_event_times(VEH, 177.0, 2 / 3)
