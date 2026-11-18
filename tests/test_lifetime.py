"""Orbit lifetime (src/kairos/lifetime.py): decay quadrature, geometry, density models."""
import numpy as np
import pytest

from kairos import lifetime as L
from kairos.constants import EARTH

DATE, INC = np.datetime64("2033-04-26T12:00"), 54.6


def test_quadrature_matches_closed_form():
    """rho = k / sqrt(a) makes the integrand constant: t = beta (a0 - a_end) / (k sqrt(mu))."""
    k, beta, h0, he = 1e-7, 500.0, 250e3, 120e3
    hg = np.linspace(100e3, 400e3, 61)
    rho = k / np.sqrt(EARTH.r_m + hg)
    t = L.lifetime_days(h0, beta, hg, rho, h_end_m=he)
    assert t == pytest.approx(beta * (h0 - he) / (k * np.sqrt(EARTH.mu)) / 86400.0, rel=1e-4)


def test_exponential_atmosphere_hand_value():
    """Isothermal layer, rho = rho0 exp(-(h - h0)/H): t ≈ beta H / (rho0 sqrt(mu a0)) (1 - exp(-(h0 - he)/H)) with
    sqrt(a) frozen at a0; the exact integral differs by < 1 % over 130 km."""
    rho0, H, beta, h0, he = 4e-11, 40e3, 300.0, 250e3, 120e3
    hg = np.linspace(100e3, 400e3, 301)
    rho = rho0 * np.exp(-(hg - h0) / H)
    hand = beta * H / (rho0 * np.sqrt(EARTH.mu * (EARTH.r_m + h0))) * (1 - np.exp(-(h0 - he) / H)) / 86400.0
    assert L.lifetime_days(h0, beta, hg, rho, h_end_m=he) == pytest.approx(hand, rel=1e-2)


def test_lifetime_scales_with_beta_and_is_zero_below_end():
    hg = np.linspace(100e3, 400e3, 31); rho = 1e-10 * np.exp(-(hg - 200e3) / 40e3)
    assert L.lifetime_days(250e3, 200.0, hg, rho) == pytest.approx(2 * L.lifetime_days(250e3, 100.0, hg, rho), rel=1e-12)
    assert L.lifetime_days(110e3, 100.0, hg, rho) == 0.0
    with pytest.raises(ValueError):
        L.lifetime_days(450e3, 100.0, hg, rho)


def test_areas_and_beta():
    A = L.areas_m2(4.5, 23.3)
    assert A["end_on"] == pytest.approx(np.pi * 4.5**2 / 4)
    assert A["broadside"] == pytest.approx(4.5 * 23.3)
    assert A["end_on"] < A["tumbling"] < A["broadside"]          # long cylinder: tumbling mean below broadside
    s = L.areas_m2(1.0, 1.0)            # cylinder L = d: surface/4 = 1.5 pi d^2 / 4
    assert s["tumbling"] == pytest.approx(1.5 * np.pi / 4)
    assert L.beta_kg_m2(2200.0, 1.0) == pytest.approx(1000.0)


def test_orbit_points_cover_the_latitude_band():
    lat, lon = L.orbit_points(INC)
    assert np.max(np.abs(lat)) <= INC + 1e-12 and np.max(np.abs(lat)) > INC - 3.0
    assert abs(np.mean(lat)) < 1e-9 and abs(np.mean(lon)) < 1e-9


def test_sun_declination():
    assert abs(L.sun_declination_deg(np.datetime64("2033-03-20"))) < 1.5
    assert L.sun_declination_deg(np.datetime64("2033-06-21")) == pytest.approx(23.44, abs=0.5)


def test_harris_priester_table_bounds():
    lo, hi = L._hp_minmax(np.array([200e3, 250e3]))
    assert lo[1] == pytest.approx(57.09e-12) and hi[1] == pytest.approx(93.10e-12)
    with pytest.raises(ValueError):
        L._hp_minmax(450e3)


def test_msis_density_rises_with_solar_flux():
    pytest.importorskip("pymsis")
    rho = [L.mean_density_msis(250e3, INC, DATE, s)[0] for s in L.SOLAR_2033]
    assert all(np.diff(rho) > 0)
    assert 1e-11 < rho[0] < rho[-1] < 2e-10            # order of magnitude for 250 km


def test_msis_and_harris_priester_agree_at_moderate_flux():
    """HP's table is 'mean solar activity'; it should sit within 25 % of MSIS at F10.7 155 over 200-300 km."""
    pytest.importorskip("pymsis")
    h = np.array([200e3, 250e3, 300e3])
    hp = L.mean_density_hp(h, INC, DATE)
    ms = L.mean_density_msis(h, INC, DATE, L.SOLAR_2033[2])
    assert np.all(np.abs(hp / ms - 1) < 0.25)
