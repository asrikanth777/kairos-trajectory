"""Stage-1 max-q throttle (Mission.q_limit_Pa, kairos.stage1.throttle_q; added 2026-12-10).

On by default since 2026-12-10 (35 kPa); legacy_mission() turns it off for the regression tests. With a limit: q never exceeds it (beyond the RK4 step
error), the throttle stays within [throttle_min, 1], and stage 1 still burns exactly its propellant (burnout on mass,
later than the full-thrust event time).
"""
import numpy as np
import pytest

from kairos import stage1
from kairos.mission import Mission
from kairos.vehicle import baseline_vehicle

RATE = 1.0391     # baseline pitch-over rate [deg/s] (CLAUDE.md); any rate in that range will do here


@pytest.fixture(scope="module")
def flights():
    veh = baseline_vehicle()
    H0 = stage1.fly(veh, Mission(q_limit_Pa=None), RATE)
    H = stage1.fly(veh, Mission(q_limit_Pa=35e3), RATE)
    return veh, H0, H


def test_default_is_on():
    assert Mission().q_limit_Pa == 35e3          # baseline since 2026-12-10 (was None)


def test_unthrottled_exceeds_limit(flights):
    _, H0, _ = flights
    assert H0["q"].max() > 38e3          # baseline max q ~40.5 kPa: the limit is active in the test below


def test_q_held_at_limit(flights):
    _, _, H = flights
    assert H["q"].max() <= 35e3 * (1 + 1e-3)
    assert H["q"].max() >= 35e3 * (1 - 1e-2)


def test_throttle_within_bounds(flights):
    veh, _, H = flights
    thr = -np.gradient(H["m"], H["t"]) * veh.s1.engine.c_ms / veh.s1.engine.thrust_N
    k = (H["t"] > 1.0) & (H["t"] < H["t"][-1] - 1.0)
    assert thr[k].min() >= Mission().throttle_min - 1e-3
    assert thr[k].max() <= 1.0 + 1e-3
    assert thr[k].min() < 0.99           # it did throttle


def test_burnout_on_mass(flights):
    veh, H0, H = flights
    assert H["m"][-1] == pytest.approx(veh.mf_1, abs=1e-3)
    assert H["t"][-1] > H0["t"][-1]      # propellant saved in the bucket burns later
    assert H["t_bo"] == pytest.approx(H["t"][-1])
