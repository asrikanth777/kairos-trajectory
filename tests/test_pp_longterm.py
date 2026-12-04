"""50-year planetary-protection propagation (kairos.pp_longterm)."""
import numpy as np
import pytest

from kairos import pp_longterm as lt
from kairos.constants import MU_MARS_KM3S2
from kairos.planetary_protection import kepler
from kairos.transfer import DAY, MU_SUN, state

JD = 2463500.5     # 2032-05, inside DE440s


def test_two_body_matches_kepler():
    """Planets and SRP off: the integrator reproduces the universal-variable Kepler solution over a year."""
    rE, vE = state("earth", JD)
    y0 = np.r_[rE, vE * 1.1]
    sol, enc = lt.propagate(y0, JD, 365.25 * DAY, k_srp=0.0, bodies=[])
    r1, v1 = kepler(y0[:3], y0[3:], 365.25 * DAY, MU_SUN)
    assert np.linalg.norm(sol.y[:3, -1] - r1) < 1.0
    assert np.linalg.norm(sol.y[3:, -1] - v1) < 1e-6


def test_body_positions_match_transfer_state():
    for b in ("earth", "mars"):
        p = lt.body_positions(JD, [b])[b]
        assert np.linalg.norm(p - state(b, JD)[0]) < 1e-3


def test_bplane_recovers_known_B():
    """Periapsis state of a Mars hyperbola built from a known incoming asymptote S and B vector returns that B."""
    S = np.array([1.0, 0.0, 0.0]); T = np.array([0.0, 1.0, 0.0]); R = np.cross(S, T)
    mu, vinf, B = MU_MARS_KM3S2, 3.0, np.array([0.0, 40000.0, -15000.0])
    Bn = np.linalg.norm(B)
    rp = mu / vinf**2 * (np.sqrt(1 + (Bn * vinf**2 / mu) ** 2) - 1)
    e = 1 + rp * vinf**2 / mu
    h_hat = np.cross(B / Bn, S)                       # B = (S x h) / v_inf  =>  h along B_hat x S
    phi = np.arccos(1 / e)                            # S makes angle phi with periapsis, toward q_hat
    p_hat = np.cos(phi) * S - np.sin(phi) * np.cross(h_hat, S)
    q_hat = np.cross(h_hat, p_hat)
    bp = lt.bplane(rp * p_hat, np.sqrt(vinf**2 + 2 * mu / rp) * q_hat, (S, T, R))
    assert bp["vinf_kms"] == pytest.approx(vinf, rel=1e-9)
    assert bp["rp_km"] == pytest.approx(rp, rel=1e-9)
    assert bp["BT_km"] == pytest.approx(B[1], rel=1e-6)
    assert bp["BR_km"] == pytest.approx(B[2], rel=1e-6)


def test_srp_scale():
    """1 AU SRP for 1 m^2/kg, Cr 1: 4.56e-6 m/s^2."""
    assert lt.srp_k(1.0, 1.0, 1.0) * 1e3 == pytest.approx(4.56e-6)


def test_flux_estimate():
    rows = [dict(B_km=10_000.0, b_km=5_000.0), dict(B_km=80_000.0, b_km=5_000.0), dict(B_km=np.nan, b_km=5_000.0)]
    p, n = lt.flux_estimate(rows, 100, 50_000.0)
    assert n == 1 and p == pytest.approx((5_000 / 50_000) ** 2 / 100)


def test_flux_upper95_zero_count():
    assert lt.flux_upper95(0, 1000, 5_000.0, 50_000.0) == pytest.approx(2.9957 / 1000 * 0.01, rel=1e-3)
