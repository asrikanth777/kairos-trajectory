"""kairos.sunlight: shadow geometry against analytic results, and the DE440s Sun vector."""
from pathlib import Path

import numpy as np
import pytest

from kairos import sunlight as sl
from kairos.constants import EARTH

A_M = EARTH.r_m + 250e3
N_RAD_S = np.sqrt(EARTH.mu / A_M**3)
PERIOD_S = 2 * np.pi / N_RAD_S


def orbit_for_beta(beta_deg, t_s):
    """Circular orbit with the Sun along +x at distance 1 AU and the orbit normal tilted so beta = beta_deg."""
    b = np.radians(beta_deg)
    h = np.array([np.sin(b), 0.0, np.cos(b)])          # h . s_hat = sin(beta)
    e1 = np.array([0.0, 1.0, 0.0])
    e2 = np.cross(h, e1)
    u = N_RAD_S * t_s
    r = A_M * (np.outer(e1, np.cos(u)) + np.outer(e2, np.sin(u)))
    s_hat = np.tile(np.array([[1.0], [0.0], [0.0]]), (1, t_s.size))
    return r, s_hat, h


def shadow_time_cyl(beta_deg, dt=0.5):
    t = np.arange(0.0, 2 * PERIOD_S, dt)
    r, s, _ = orbit_for_beta(beta_deg, t)
    ivs = sl.intervals_below_zero(t, sl.cylindrical_margin_m(r, s))
    full = [iv for iv in ivs if iv[0] > t[0] and iv[1] < t[-1]]
    return full


def test_beta_zero_eclipse_matches_analytic():
    full = shadow_time_cyl(0.0)
    assert len(full) >= 1
    d = full[0][1] - full[0][0]
    analytic = 2 * np.arcsin(EARTH.r_m / A_M) / N_RAD_S
    assert d == pytest.approx(analytic, abs=0.05)
    assert sl.eclipse_fraction_cylindrical(A_M, 0.0) * PERIOD_S == pytest.approx(analytic, rel=1e-12)


@pytest.mark.parametrize("beta_deg", [20.0, 45.0, 60.0])
def test_eclipse_duration_vs_beta_formula(beta_deg):
    d = shadow_time_cyl(beta_deg)[0]
    assert d[1] - d[0] == pytest.approx(sl.eclipse_fraction_cylindrical(A_M, np.radians(beta_deg)) * PERIOD_S,
                                        abs=0.05)


def test_no_eclipse_above_critical_beta():
    bc = np.degrees(sl.critical_beta_rad(A_M))
    assert bc == pytest.approx(74.2, abs=0.1)
    assert shadow_time_cyl(bc + 0.5) == []
    assert sl.eclipse_fraction_cylindrical(A_M, np.radians(bc + 0.5)) == 0.0
    assert shadow_time_cyl(bc - 2.0) != []


def test_beta_angle_sign():
    _, s, h = orbit_for_beta(30.0, np.array([0.0]))
    assert np.degrees(sl.beta_angle_rad(h, s[:, 0])) == pytest.approx(30.0, abs=1e-9)


def test_conical_brackets_cylindrical():
    """Penumbra starts before and ends after the cylindrical shadow; umbra is inside it; each edge differs by about
    the Sun's angular radius / n (~8 s at 250 km)."""
    t = np.arange(0.0, PERIOD_S * 1.5, 0.25)
    r, s, _ = orbit_for_beta(0.0, t)
    r_sun = s * sl.AU_M
    cyl = sl.intervals_below_zero(t, sl.cylindrical_margin_m(r, s))
    pen = sl.intervals_below_zero(t, sl.penumbra_margin(r, r_sun))
    umb = sl.intervals_below_zero(t, sl.umbra_margin(r, r_sun))
    (c0, c1), (p0, p1), (u0, u1) = cyl[0], pen[0], umb[0]
    assert p0 < c0 < u0 < u1 < c1 < p1
    for d in (c0 - p0, u0 - c0, p1 - c1, c1 - u1):
        assert 3.0 < d < 20.0
    nu = sl.visible_fraction(r, r_sun)
    assert nu.min() == 0.0 and nu.max() == 1.0
    mid = 0.5 * (u0 + u1)
    assert nu[np.argmin(abs(t - mid))] == 0.0
    # equivalent sunlit time over one eclipse equals the cylindrical one to within a few seconds (symmetry)
    dark_equiv = sl.nu_integral_s(t, 1 - nu, p0 - 10, p1 + 10)
    assert dark_equiv == pytest.approx(c1 - c0, abs=3.0)


def test_cylindrical_day_side_positive():
    s = np.array([1.0, 0.0, 0.0])
    on_surface = EARTH.r_m * np.array([np.cos(0.3), np.sin(0.3), 0.0])
    assert sl.cylindrical_margin_m(on_surface, s) > 0
    assert sl.cylindrical_margin_m(-on_surface * 1.04, s) < 0


def test_interval_helpers():
    ivs = [(10.0, 20.0), (30.0, 40.0)]
    assert sl.overlap_s(ivs, 15.0, 35.0) == pytest.approx(10.0)
    assert sl.clip_intervals(ivs, 15.0, 35.0) == [(15.0, 20.0), (30.0, 35.0)]
    assert sl.in_any(ivs, 12.0) and not sl.in_any(ivs, 25.0)


def test_planar_kepler_circular():
    r0 = A_M
    v = np.sqrt(EARTH.mu / r0)
    r, dphi = sl.planar_kepler(r0, 0.0, v, np.array([0.0, 100.0, 600.0]))
    assert np.allclose(r, r0, rtol=1e-8)
    assert dphi[-1] == pytest.approx(N_RAD_S * 600.0, rel=1e-7)


def test_circular_positions_two_body():
    r = sl.circular_positions_m(0.3, 0.9, A_M, 0.0, np.array([0.0, PERIOD_S]))
    assert np.allclose(np.linalg.norm(r, axis=0), A_M)
    assert np.allclose(r[:, 0], r[:, 1], atol=1e-3)


def test_sun_vector_de440s():
    kdir = Path(__file__).resolve().parents[1] / "notebooks"
    from kairos.ephemeris import ensure_kernel, KernelError
    try:
        path = ensure_kernel("DE440s", kdir, download=False)
    except KernelError:
        pytest.skip("DE440s kernel not present in notebooks/")
    from jplephem.spk import SPK
    k = SPK.open(str(path))
    jd = 2451545.0 + (np.datetime64("2033-04-06T18:00") - np.datetime64("2000-01-01T12:00")) / np.timedelta64(1, "D")
    r = sl.sun_position_icrf_m(k, jd)
    d_au = np.linalg.norm(r) / sl.AU_M
    assert 0.983 < d_au < 1.017
    s = sl.unit(r)
    assert np.linalg.norm(s) == pytest.approx(1.0, abs=1e-12)
    dec = np.degrees(np.arcsin(s[2]))
    assert 5.0 < dec < 8.5            # solar declination on Apr 6 ~ +6.6 deg
    jd_v = 2451545.0 + (np.datetime64("2033-03-20T12:00") - np.datetime64("2000-01-01T12:00")) / np.timedelta64(1, "D")
    assert abs(np.degrees(np.arcsin(sl.unit(sl.sun_position_icrf_m(k, jd_v))[2]))) < 0.5   # near the equinox
