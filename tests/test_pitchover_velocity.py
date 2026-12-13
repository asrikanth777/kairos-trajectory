"""Velocity-indexed pitch-over (steering.PitchOver.theta_of_v, 2026-12-12 stage-1 policy study): built from a
nominal flight, it must reproduce that flight; on a thrust-dispersed vehicle it must differ from the time program."""
from dataclasses import replace

import numpy as np

from kairos import stage1
from kairos.mission import Mission
from kairos.vehicle import baseline_vehicle

RATE = 1.1656


def _missions():
    veh, mis = baseline_vehicle(), Mission()
    H0 = stage1.fly(veh, mis, RATE)
    misv = replace(mis, pitchover=replace(mis.pitchover, theta_of_v=stage1.theta_v_table(H0)))
    return veh, mis, misv, H0


def test_velocity_table_reproduces_nominal():
    veh, mis, misv, H0 = _missions()
    H1 = stage1.fly(veh, misv, RATE)
    assert abs(H1["y"][0] - H0["y"][0]) < 1.0                 # burnout radius [m]
    assert np.allclose(H1["y"][2:4], H0["y"][2:4], atol=0.05)  # burnout velocity components [m/s]


def test_velocity_table_reacts_to_thrust():
    veh, mis, misv, _ = _missions()
    v = veh.scaled(thr1=1.02)
    Ht, Hv = stage1.fly(v, mis, RATE), stage1.fly(v, misv, RATE)
    # the higher-thrust vehicle reaches each speed sooner, so the velocity program turns it earlier in time
    i = np.searchsorted(Ht["t"], 20.0)
    assert Hv["theta"][i] < Ht["theta"][i]
