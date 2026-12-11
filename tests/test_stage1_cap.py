"""Stage-1 burnout when the 6 g acceleration cap is never reached (kairos.stage1.event_times, fixed 2026-11-28).

Before the fix, m_sw = T1 / a_cap below mf_1 gave t_sw > t_bo and stage1.fly integrated at full thrust to t_sw,
burning propellant below the stage-1 burnout mass (fairing sweep above ~4.7 t; stage-1 thrust below about -3.8 %).
"""
import pytest

from kairos import stage1
from kairos.mission import Mission, legacy_mission
from kairos.vehicle import charlie_vehicle

BASE = charlie_vehicle()


def _uncapped_vehicles():
    return {"fairing 6 t": BASE.with_fairing(6000.0, 18.35), "S1 thrust -5 %": BASE.scaled(thr1=0.95)}


@pytest.mark.parametrize("name", list(_uncapped_vehicles()))
def test_cap_never_reached_burns_to_mf1(name):
    veh = _uncapped_vehicles()[name]
    T1, c1 = veh.s1.engine.thrust_N, veh.s1.engine.c_ms
    assert T1 / veh.a_cap < veh.mf_1                          # the case under test: cap never reached
    t_sw, t_bo = stage1.event_times(veh)
    assert t_sw == t_bo == pytest.approx((veh.m0_1 - veh.mf_1) * c1 / T1, rel=1e-12)
    H = stage1.fly(veh, legacy_mission(), 0.55)
    assert H["t"][-1] == pytest.approx(t_bo, abs=1e-9)
    assert H["m"][-1] == pytest.approx(veh.mf_1, rel=1e-9)   # no propellant burned below the burnout mass


def test_baseline_still_throttles():
    """Baseline vehicle reaches the cap before burnout: unchanged two-phase burn, ends at mf_1."""
    T1 = BASE.s1.engine.thrust_N
    assert T1 / BASE.a_cap > BASE.mf_1
    t_sw, t_bo = stage1.event_times(BASE)
    assert t_sw < t_bo
    H = stage1.fly(BASE, legacy_mission(), 0.5948)
    assert H["m"][-1] == pytest.approx(BASE.mf_1, rel=1e-9)
