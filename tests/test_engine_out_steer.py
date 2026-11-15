"""Steered engine-out stage 1 (src/kairos/engine_out_steer.py) against the unsteered model."""
from pathlib import Path

import numpy as np
import pytest

from kairos import engine_out as eo
from kairos import engine_out_steer as es

NB = Path(__file__).resolve().parents[1] / "notebooks" / "AE443_Stage2Sim.ipynb"


@pytest.fixture(scope="module")
def g():
    return eo.load_stage2sim(NB)


def test_alpha_limit():
    assert es.alpha_limit_deg(36e3, None) == es.ALPHA_MAX_DEG
    assert es.alpha_limit_deg(36e3, 0.0) == 0.0
    assert es.alpha_limit_deg(40e3, 200.0) == pytest.approx(5.0)
    assert es.alpha_limit_deg(1e3, 200.0) == es.ALPHA_MAX_DEG


def test_programs_start_at_failure():
    f = es.make_program("rate", (0.5, 20.0), 60.0, 238.0, 40.0)
    assert f(60.0, 40.0) == pytest.approx(0.0) and f(70.0, 38.0) == pytest.approx(7.0) and f(90.0, 30.0) == 0.0
    f = es.make_program("knots", (2.0, 4.0, 0.0), 60.0, 240.0, 40.0)
    assert f(150.0, 0.0) == pytest.approx(4.0) and f(240.0, 0.0) == pytest.approx(0.0)


@pytest.mark.slow
def test_gravity_turn_reproduces_engine_out(g):
    """kind None is step-for-step the unsteered engine-out stage 1."""
    veh = g["B"]["veh"]
    ref = eo.simulate_s1i_eo(g, g["KICK"], veh, 60.0)
    new = es.simulate_s1_steer(g, g["KICK"], veh, 60.0)
    for k in ("t", "r", "phi", "vr", "vt", "m", "q", "mach"):
        np.testing.assert_array_equal(new[k], ref[k], err_msg=k)


@pytest.mark.slow
@pytest.mark.parametrize("kind,params,qa", [("knots", (0.0, 0.0, 0.0), None), ("knots", (8.0, 8.0, 8.0), 0.0),
                                            ("rate", (0.5, 0.0), None)])
def test_zero_alpha_programs_match_gravity_turn(g, kind, params, qa):
    """Programs that command (or are clipped to) alpha = 0 reproduce the gravity turn to rounding."""
    veh = g["B"]["veh"]
    ref = eo.simulate_s1i_eo(g, g["KICK"], veh, 60.0)
    new = es.simulate_s1_steer(g, g["KICK"], veh, 60.0, kind, params, qa_max=qa)
    for k in ("r", "phi", "vr", "vt", "m"):
        np.testing.assert_allclose(new[k], ref[k], rtol=1e-10, atol=1e-6, err_msg=k)
    assert np.max(np.abs(new["alpha_deg"])) < 1e-9


@pytest.mark.slow
def test_alpha_respects_load_limit(g):
    veh = g["B"]["veh"]
    H = es.simulate_s1_steer(g, g["KICK"], veh, 60.0, "knots", (10.0, 10.0, 10.0), qa_max=200.0)
    assert np.max(H["qalpha_kPa_deg"]) <= 200.0 + 1e-6
    assert np.max(np.abs(H["alpha_deg"])) <= es.ALPHA_MAX_DEG + 1e-9


@pytest.mark.slow
def test_alpha_sign_lofts(g):
    """alpha > 0 (thrust above the air-relative velocity) lofts: higher, steeper burnout; alpha < 0 the opposite. At T+120 there is room on both sides (at T+60 the gravity turn already burns out descending at 4.7 km, so any alpha < 0 hits the ground)."""
    veh = g["B"]["veh"]
    H0 = es.simulate_s1_steer(g, g["KICK"], veh, 120.0, "knots", (0.0, 0.0, 0.0), qa_max=None)
    Hp = es.simulate_s1_steer(g, g["KICK"], veh, 120.0, "knots", (3.0, 3.0, 3.0), qa_max=None)
    Hm = es.simulate_s1_steer(g, g["KICK"], veh, 120.0, "knots", (-3.0, -3.0, -3.0), qa_max=None)
    assert Hp["h"][-1] > H0["h"][-1] > Hm["h"][-1]
    assert Hp["gam"][-1] > H0["gam"][-1] > Hm["gam"][-1]
    H60 = es.simulate_s1_steer(g, g["KICK"], veh, 60.0, "knots", (5.0, 5.0, 5.0), qa_max=None)
    assert H60["h"][-1] > 50e3 and H60["gam"][-1] > 0


@pytest.mark.slow
@pytest.mark.parametrize("t_fail,kind,params", [(np.inf, None, None), (60.0, None, None),
                                                (60.0, "knots", (8.0, 10.0, 5.0)), (90.0, "rate", (0.3, 60.0))])
def test_loss_budget_closes(g, t_fail, kind, params):
    """ideal Δv = Δ|v| + gravity + drag + steering + kick, to the trapezoid error; ideal matches the rocket equation."""
    veh = g["B"]["veh"]
    H = es.simulate_s1_steer(g, g["KICK"], veh, t_fail, kind, params, qa_max=None)
    L = es.loss_budget(g, H, veh)
    assert abs(L["closure"]) < 0.1, L
    assert L["ideal"] == pytest.approx(L["rocket_eq"], abs=1.0)
    assert L["gravity"] > 0 and L["drag"] > 0 and L["steering"] >= 0


@pytest.mark.slow
def test_loss_budget_nominal_matches_stage2sim(g):
    """Nominal stage 1 drag = Stage2Sim §8's whole-ascent drag (25 m/s; stage 2 has none). Inertial 'steering' is large by frame: stage 1 thrusts along the air-relative velocity, the inertial velocity carries Earth's rotation (Stage2Sim §8 whole ascent: steering 461 m/s)."""
    veh = g["B"]["veh"]
    L = es.loss_budget(g, es.simulate_s1_steer(g, g["KICK"], veh, np.inf), veh)
    assert L["drag"] == pytest.approx(25.0, abs=0.6)
    assert 300 < L["steering"] < 461 and L["gravity"] > 500


@pytest.mark.slow
def test_normal_force_scales(g):
    veh = g["B"]["veh"]
    H = es.simulate_s1_steer(g, g["KICK"], veh, 60.0, "knots", (10.0, 10.0, 10.0), qa_max=200.0)
    n2, n4 = es.normal_force_g(g, H, 2.0), es.normal_force_g(g, H, 4.0)
    assert np.allclose(n4, 2 * n2) and np.all(n2 >= 0)
    assert n4.max() < 0.2


@pytest.mark.slow
def test_detection_delay_and_rate_limit(g):
    """Delay: zero alpha (nominal gravity turn) from t_fail to t_fail + t_detect. Rate limit: |d alpha/dt| <= rate from alpha = 0 at the program start. Budget still closes."""
    veh = g["B"]["veh"]
    H = es.simulate_s1_steer(g, g["KICK"], veh, 60.0, "knots", (10.0, 10.0, 10.0), qa_max=None, alpha_max=30.0,
                             t_detect=2.0, alpha_rate=2.0)
    t, a = H["t"], H["alpha_deg"]
    assert np.max(np.abs(a[(t > 60.0) & (t <= 62.0 + 1e-6)])) == 0.0
    m = np.diff(t) > 0
    assert np.max(np.abs(np.diff(a)[m] / np.diff(t)[m])) <= 2.0 + 1e-9
    assert np.interp([65.0, 70.0], t, a) == pytest.approx([6.0, 10.0], abs=1e-6)
    assert abs(es.loss_budget(g, H, veh)["closure"]) < 0.1
    H0 = es.simulate_s1_steer(g, g["KICK"], veh, 60.0, "knots", (10.0, 10.0, 10.0), qa_max=None, alpha_max=30.0)
    H1 = es.simulate_s1_steer(g, g["KICK"], veh, 60.0, "knots", (10.0, 10.0, 10.0), qa_max=None, alpha_max=30.0,
                              t_detect=0.0, alpha_rate=None)
    assert np.array_equal(H0["y"], H1["y"])
    assert H["y"][4] == pytest.approx(H0["y"][4])


def test_normal_force_option(g):
    """normal_force: no effect at alpha = 0 (gravity turn); at alpha > 0 the normal force lofts (lift toward the thrust side) and adds drag. Default off = the original model."""
    veh = g["B"]["veh"]
    T0 = es.simulate_s1_steer(g, g["KICK"], veh, 60.0, None)
    T1 = es.simulate_s1_steer(g, g["KICK"], veh, 60.0, None, normal_force=True)
    assert np.array_equal(T0["y"], T1["y"])
    args = (g, g["KICK"], veh, 60.0, "knots", (8.0, 8.0, 8.0))
    H0 = es.simulate_s1_steer(*args, qa_max=None, alpha_max=30.0)
    H1 = es.simulate_s1_steer(*args, qa_max=None, alpha_max=30.0, normal_force=True)
    assert H1["h"][-1] > H0["h"][-1]
    assert es.cn_estimate(0.0) == 0.0 and es.cn_estimate(-0.1) == -es.cn_estimate(0.1)
    assert es.cn_estimate(np.radians(5.6)) == pytest.approx(2.0 * 0.0977 + 13.0 * 0.0977**2, rel=1e-3)
