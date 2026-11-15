"""Missed-pass TMI geometry and burn model (src/kairos/missed_pass.py)."""
import numpy as np
import pytest

from kairos import missed_pass as mp

A = mp.R_E + 250e3
C3 = 8.43e6


def _unit(ra_deg, dec_deg):
    a, d = np.radians(ra_deg), np.radians(dec_deg)
    return np.array([np.cos(d) * np.cos(a), np.cos(d) * np.sin(a), np.sin(d)])


def test_j2_rates_250km():
    """RAAN drift at 250 km, i = 54.6 deg: about -0.314 deg per orbit (hand estimate in the plan)."""
    raan_dot, u_dot = mp.j2_rates(A, np.radians(54.6))
    period = 2 * np.pi / np.sqrt(mp.MU_E / A**3)
    assert np.degrees(raan_dot) * period == pytest.approx(-0.314, abs=0.005)
    assert u_dot == pytest.approx(2 * np.pi / period, rel=2e-3)
    # sun-synchronous-style sanity: polar orbit has no node drift
    assert mp.j2_rates(A, np.pi / 2)[0] == pytest.approx(0.0, abs=1e-15)


def test_orbit_basis_orthonormal_and_plane_through():
    nh, wh, hh = mp.orbit_basis(np.radians(40), np.radians(54.6))
    M = np.vstack([nh, wh, hh])
    np.testing.assert_allclose(M @ M.T, np.eye(3), atol=1e-14)
    assert hh[2] == pytest.approx(np.cos(np.radians(54.6)))
    p, s = _unit(10, 28.447), _unit(270, -54.6)
    i, raan, u_p = mp.plane_through(p, s)
    assert abs(mp.out_of_plane(raan, i, p)) < 1e-12 and abs(mp.out_of_plane(raan, i, s)) < 1e-12
    np.testing.assert_allclose(mp.circ_state(raan, i, u_p, 1.0, 1.0)[0], p, atol=1e-12)


def test_hyperbola_velocity_is_on_the_right_hyperbola():
    """Energy matches C3, and the asymptote direction of the resulting orbit is s_hat."""
    s = _unit(270, -54.6)
    r = A * _unit(150, 10)
    v = mp.hyperbola_velocity(r, s, C3)
    assert v @ v / 2 - mp.MU_E / A == pytest.approx(C3 / 2, rel=1e-10)
    h = np.cross(r, v)
    e_vec = np.cross(v, h) / mp.MU_E - r / A
    e = np.linalg.norm(e_vec)
    nu = np.arccos(-1 / e)
    p_hat, q_hat = e_vec / e, np.cross(h / np.linalg.norm(h), e_vec / e)
    np.testing.assert_allclose(np.cos(nu) * p_hat + np.sin(nu) * q_hat, s, atol=1e-9)


def test_coplanar_best_burn_is_perigee_burn():
    """Asymptote in the plane: minimum Δv = sqrt(C3 + 2 mu/a) - sqrt(mu/a), at u = u_asym - nu_inf."""
    i, raan = np.radians(54.6), np.radians(30.0)
    nh, wh, _ = mp.orbit_basis(raan, i)
    u_s = np.radians(200.0)
    s = np.cos(u_s) * nh + np.sin(u_s) * wh
    nu = mp.nu_inf(C3, A)
    b = mp.best_burn(lambda u: (raan, s, C3), i, A, u_s - nu - 0.5, u_s - nu + 0.5)
    assert b["dv"] == pytest.approx(np.sqrt(C3 + 2 * mp.MU_E / A) - np.sqrt(mp.MU_E / A), abs=1e-6)
    assert b["u"] == pytest.approx(u_s - nu, abs=1e-5)
    assert abs(b["oop"]) < 1e-12


@pytest.mark.parametrize("beta_deg", [0.05, 0.25, 1.0])
def test_out_of_plane_cost_small_angle(beta_deg):
    """Asymptote tilted beta out of plane: extra Δv is second order. The perigee point (angle nu_inf from s, in the
    parking plane) sees the hyperbola plane tilted by alpha = asin(sin beta / sin nu_inf) about the radius, ~2.1 beta at
    C3 8.43 (nu_inf ~151 deg). Bounded above by that perigee-burn plane change sqrt(vc^2 + vp^2 - 2 vc vp cos alpha)
    - (vp - vc), and close to it for small beta (free burn point helps a little)."""
    i, raan = np.radians(54.6), np.radians(30.0)
    nh, wh, hh = mp.orbit_basis(raan, i)
    u_s, b = np.radians(200.0), np.radians(beta_deg)
    s = np.cos(b) * (np.cos(u_s) * nh + np.sin(u_s) * wh) + np.sin(b) * hh
    nu = mp.nu_inf(C3, A)
    res = mp.best_burn(lambda u: (raan, s, C3), i, A, u_s - nu - 0.5, u_s - nu + 0.5)
    vc, vp = np.sqrt(mp.MU_E / A), np.sqrt(C3 + 2 * mp.MU_E / A)
    extra = res["dv"] - (vp - vc)
    al = np.arcsin(np.sin(b) / np.sin(nu))
    upper = np.sqrt(vc**2 + vp**2 - 2 * vc * vp * np.cos(al)) - (vp - vc)
    assert res["oop"] == pytest.approx(b, abs=1e-12)
    assert 0 < extra <= upper + 1e-9
    assert extra == pytest.approx(upper, rel=0.35)


def test_edge_minimum_raises():
    i, raan = np.radians(54.6), 0.0
    s = mp.circ_state(raan, i, 3.0, 1.0, 1.0)[0]
    with pytest.raises(ValueError):
        mp.best_burn(lambda u: (raan, s, C3), i, A, 0.0, 0.3)


def test_dv_per_kg_baseline():
    """Stage 2 at insertion on Apr 6: Δv_avail 4159.3 m/s, dry 10,173.72 kg, Isp 365 s -> m_ins ~32.5 t, ~0.110 m/s/kg."""
    k = mp.dv_per_kg(4159.3, 10173.72, 365.0)
    assert 9.80665 * 365 / k == pytest.approx(32522, rel=2e-3)
    assert k == pytest.approx(0.110, abs=0.001)
