"""Checks for kairos.planetary_protection (stage-2 first-encounter B-plane mapping)."""
import numpy as np
import pandas as pd
import pytest

from kairos import planetary_protection as pp
from kairos.transfer import MU_SUN

DAILY = pd.read_csv("results/AE443_LaunchPeriod_daily.csv")
DAYS = ["2033-04-06", "2033-04-28", "2033-05-23"]


def _row(date):
    return DAILY[DAILY.date == date].iloc[0]


@pytest.fixture(scope="module", params=DAYS)
def nom(request):
    r = _row(request.param)
    return r, pp.nominal(pp.launch_datetime(r.date, r.launch_UTC), int(r.tof_d))


def test_kepler_round_trip():
    """Propagate forward then back: returns to the start (circular-ish and eccentric orbit)."""
    r0, v0 = np.array([1.5e8, 0.0, 0.0]), np.array([0.0, 29.0, 3.0])
    r1, v1 = pp.kepler(r0, v0, 200 * 86400.0, MU_SUN)
    r2, v2 = pp.kepler(r1, v1, -200 * 86400.0, MU_SUN)
    assert np.linalg.norm(r2 - r0) < 1e-3 and np.linalg.norm(v2 - v0) < 1e-9


def test_kepler_energy():
    r0, v0 = np.array([1.5e8, 0.0, 0.0]), np.array([0.0, 32.0, 1.0])
    r1, v1 = pp.kepler(r0, v0, 150 * 86400.0, MU_SUN)
    e = lambda r, v: v @ v / 2 - MU_SUN / np.linalg.norm(r)
    assert abs(e(r1, v1) - e(r0, v0)) < 1e-9 * abs(e(r0, v0))


def test_lambert_closure(nom):
    _, n = nom
    assert pp.closure_km(n) < 1.0


def test_matches_launch_period_csv(nom):
    """Same epochs as LaunchPeriod: C3 and arrival vinf agree with the daily CSV to its printed digits."""
    r, n = nom
    assert abs(np.linalg.norm(n["vinf_arr"]) - r.vinf_arr_kms) < 6e-4
    assert abs(n["vinf_dep"] @ n["vinf_dep"] - r.C3_km2s2) < 6e-4


def test_frame_orthonormal(nom):
    _, n = nom
    S, T, R = pp.bplane_frame(n["vinf_arr"])
    M = np.vstack([S, T, R])
    assert np.allclose(M @ M.T, np.eye(3), atol=1e-12)


def test_K_linear(nom):
    """K does not depend on the finite-difference step between 0.5 and 2 m/s (linear regime)."""
    _, n = nom
    K1 = pp.sensitivity(n, 1.0)
    for eps in (0.5, 2.0):
        assert np.allclose(pp.sensitivity(n, eps), K1, rtol=1e-3, atol=1e-2 * np.abs(K1).max())


def test_b_capture_limits():
    assert pp.b_capture(1e6) == pytest.approx(pp.R_MARS_KM, rel=1e-9)   # no focusing at huge vinf
    assert pp.b_capture(3.0) > pp.R_MARS_KM


# ---- part 2: probability, bias, event tree, resonance -------------------------------------------------------------
def test_p_disk_circular_exact():
    """Centred isotropic Gaussian: P(|B| < b) = 1 - exp(-b^2 / 2 s^2)."""
    for s, b in ((1000.0, 1000.0), (5000.0, 800.0), (300.0, 2000.0)):
        assert pp.p_disk([0, 0], np.eye(2) * s**2, b) == pytest.approx(1 - np.exp(-b**2 / (2 * s**2)), rel=1e-6)


def test_p_disk_monte_carlo():
    rng = np.random.default_rng(1)
    P, mu, b = np.array([[4e6, 1.5e6], [1.5e6, 2e6]]), np.array([3000.0, -1500.0]), 2500.0
    x = rng.multivariate_normal(mu, P, 1_000_000)
    mc = (np.hypot(*x.T) < b).mean()
    assert pp.p_disk(mu, P, b) == pytest.approx(mc, abs=4 * np.sqrt(mc / 1e6))


def test_event_tree_arithmetic():
    p0 = dict(sep_fail=0.5, ccam_fail=0.4, blow_fail=0.3, nominal=0.2)
    tot, t = pp.event_tree(p0, dict(s=0.9, c=0.8, b=0.7))
    assert tot == pytest.approx(0.1 * 0.5 + 0.9 * 0.2 * 0.4 + 0.9 * 0.8 * 0.3 * 0.3 + 0.9 * 0.8 * 0.7 * 0.2)
    assert tot == pytest.approx(sum(t.values()))


def test_bias_meets_target(nom):
    _, n = nom
    K, b = pp.sensitivity(n), float(pp.b_capture(np.linalg.norm(n["vinf_arr"])))
    r = pp.bias_for_tree(K, 1.0, b, 1e-4, n_dir=12)
    assert r["P_total"] == pytest.approx(1e-4, rel=1e-3) and r["bias_km"] > b
    # the bias in the cheapest direction is never cheaper than distance / largest singular value
    assert r["dv_bias_ms"] >= r["bias_km"] / np.linalg.svd(K, compute_uv=False)[0] - 1e-9


def test_best_push_gain(nom):
    _, n = nom
    K = pp.sensitivity(n)
    u = np.array([0.6, 0.8])
    d, gain = pp.best_push(K, u)
    assert np.linalg.norm(d) == pytest.approx(1.0) and (K @ d) @ u == pytest.approx(gain)


def test_flyby_conserves_vinf_and_bends_toward_planet():
    vin, B = np.array([3.0, 0.0, 0.0]), np.array([0.0, 20000.0, 0.0])
    vout, delta = pp.flyby_out(vin, B)
    assert np.linalg.norm(vout) == pytest.approx(3.0) and 0 < delta < np.pi and vout[1] < 0
    far = pp.flyby_out(vin, np.array([0.0, 1e9, 0.0]))[1]           # far miss: small-angle limit 2 mu / (B v^2)
    assert far == pytest.approx(2 * pp.MU_MARS_KM3S2 / (1e9 * 9.0), rel=1e-4)


def test_nearest_ratio():
    assert pp.nearest_ratio(0.7142857)[:2] == (5, 7)
    assert pp.nearest_ratio(1.5)[:2] == (3, 2)
