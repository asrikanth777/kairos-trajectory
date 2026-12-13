"""kairos.tracking: station geometry and visibility (2026-12-13)."""
import numpy as np

from kairos import tracking as tk
from kairos.constants import EARTH


def test_dms_signs():
    assert np.isclose(tk.dms(28, 32, 31.43, "N"), 28.542064, atol=1e-6)      # KUS, matches Table 2-1 28.542064 N
    assert np.isclose(tk.dms(80, 38, 34.63, "W"), -80.642953, atol=1e-6)     # KUS, Table 2-1 80.642953 W


def test_zenith_and_horizon():
    st = tk.station_ecef(0.0, 0.0)
    above = st[:, None] * (1 + 250e3 / EARTH.r_m)
    assert np.isclose(tk.elevation_deg(above, st)[0], 90.0)
    # point on the local horizontal plane 1000 km east: elevation 0
    east = st[:, None] + np.array([[0.0], [1.0e6], [0.0]])
    assert abs(tk.elevation_deg(east, st)[0]) < 1e-9


def test_tod_to_ecef_rotation():
    r = np.array([[EARTH.r_m], [0.0], [0.0]])
    # GAST 90 deg at t = 0: inertial x-axis sits at longitude -90
    lat, lon, h = tk.subpoint(tk.tod_to_ecef(r, [0.0], 90.0))
    assert np.isclose(lon[0], -90.0) and np.isclose(lat[0], 0.0) and abs(h[0]) < 1e-6
    # one sidereal day later the same inertial point is at the same longitude
    lat2, lon2, _ = tk.subpoint(tk.tod_to_ecef(r, [86400.0 * 360.0 / 360.98564736629], 90.0))
    assert np.isclose(lon2[0], -90.0, atol=1e-6)


def test_geodetic_round_trip():
    for lat in (-77.8, -29.0, 0.0, 28.6, 64.9):
        assert np.isclose(tk.geodetic_lat_deg(tk.geocentric_lat_deg(lat)), lat)


def test_intervals_above():
    t = np.arange(0.0, 11.0)
    el = 10.0 - (t - 5.0) ** 2           # >= 1 for |t - 5| <= 3
    iv = tk.intervals_above(t, el, 1.0)
    assert len(iv) == 1 and np.isclose(iv[0][0], 2.0) and np.isclose(iv[0][1], 8.0)
    assert tk.intervals_above(t, el, 20.0) == []
