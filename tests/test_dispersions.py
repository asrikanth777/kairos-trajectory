"""Dispersion sampling and application (src/kairos/dispersions.py)."""
import numpy as np
import pytest

from kairos import dispersions as dp


def test_sample_sigma_and_seed():
    s = dp.sample(20000, k_sigma=3.0, seed=1)
    assert set(s.columns) == set(dp.BOUNDS)
    for k, b in dp.BOUNDS.items():
        assert s[k].std() == pytest.approx(b / 3.0, rel=0.03)
        assert abs(s[k].mean()) < 0.03 * b
    assert dp.sample(5, seed=7).equals(dp.sample(5, seed=7))


def test_summarize_counts_no_orbit_as_failure():
    m = np.array([400.0, 300.0, np.nan, 200.0])
    r = dp.summarize(m, 250.0, 100.0)
    assert r["no_orbit"] == 1 and r["p_below_reserve"] == pytest.approx(0.5)
    assert r["p_below_reserve_allow"] == pytest.approx(0.75)


def test_reproduces_stage2sim_tornado():
    """One-at-a-time rows of Stage2Sim §9b (kick re-optimised there; fixed here where the kick barely moves)."""
    from kairos import engine_out as eo
    from kairos.mission import Mission, legacy_mission
    from kairos.vehicle import charlie_vehicle
    veh, mis, K = charlie_vehicle(), legacy_mission(pitchover=None), 1.362
    base = eo.run(veh, mis, K)["margin"]
    for key, val, expect in (("isp2", -0.02, -167.7), ("dry2", +0.10, -182.9), ("cd", +0.20, -8.0)):
        R = eo.run(dp.perturb(veh, {key: val}), mis, K)
        assert R["margin"] - base == pytest.approx(expect, abs=3.0), key
    assert dp.perturb(veh, {}) == veh                                          # empty sample = nominal vehicle
