"""Stage-2 throttle floor (Engine.min_throttle; 0.65 on the budget vehicle's Archimedes, added 2026-12-10).

Thrust T = max(min(T2, a_cap·m), min_throttle·T2): the engine holds the acceleration cap until the floor is reached,
then the acceleration rises above it. Nominally the floor never binds (6 g needs 0.75 throttle at TECO); with a 4 g cap
it does, and flight.fly reports it.
"""
from dataclasses import replace

import numpy as np
import pytest

from kairos import flight, stage2
from kairos.constants import G0
from kairos.vehicle import Engine, S2_MIN_THROTTLE, baseline_vehicle, charlie_vehicle


def test_defaults():
    assert Engine(1.0, 1.0).min_throttle == 0.0
    assert charlie_vehicle().s2.engine.min_throttle == 0.0          # golden regression vehicle unchanged
    assert baseline_vehicle().s2.engine.min_throttle == S2_MIN_THROTTLE == 0.65
    assert baseline_vehicle().s1.engine.min_throttle == 0.0


def test_scaled_keeps_floor():
    v = baseline_vehicle().scaled(isp2=0.98, thr2=1.05)
    assert v.s2.engine.min_throttle == 0.65


def test_derivs_floor():
    T2, a_cap, mu = 890e3, 6 * G0, 3.986e14
    y = np.array([6.6e6, 0.0, 0.0, 7.7e3, 9000.0])                  # light: 6 g would need 0.595 throttle
    pitch = lambda t, y: 0.0
    d_cap = stage2.derivs(y, 0.0, pitch, T2, 3579.0, a_cap, mu)
    d_flr = stage2.derivs(y, 0.0, pitch, T2, 3579.0, a_cap, mu, T_min=0.65 * T2)
    assert -d_cap[4] * 3579.0 == pytest.approx(a_cap * 9000.0)
    assert -d_flr[4] * 3579.0 == pytest.approx(0.65 * T2)


def test_nominal_floor_not_bound():
    F = flight.baseline()
    assert not F["s2_floor_bound"]
    assert F["a_end"] == pytest.approx(6.0, abs=1e-6)
    assert F["throttle_end"] > 0.65


def test_floor_binds_with_low_cap():
    F = flight.baseline(replace(baseline_vehicle(), a_cap_g=4.0))
    assert F["s2_floor_bound"]
    assert F["a_end"] > 4.0 + 1e-3
    assert F["throttle_end"] == pytest.approx(0.65)
