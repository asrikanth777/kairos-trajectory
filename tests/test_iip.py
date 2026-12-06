"""Instantaneous impact point (src/kairos/iip.py): thrust-off Kepler arc from a powered-flight state to the surface.

Interface these tests fix (SI units; angles in deg unless the name says rad):

    iip.MU_E = 3.986004418e14   [m^3/s^2]   iip.R_E = 6378137.0 [m]   iip.OMEGA_E = 7.2921159e-5 [rad/s]
    iip.E2_WGS84 = 6.69437999014e-3

    iip.geodetic_to_geocentric_lat(lat_gd_deg) -> lat_gc_deg
    iip.geocentric_to_geodetic_lat(lat_gc_deg) -> lat_gd_deg
    iip.pad_eci(lat_gd_deg, lon_deg, r_surf=R_E) -> (3,) [m]
    iip.plane_to_eci(r, phi, vr, vt, beta_rad, lat_gd_deg, lon_deg) -> (r_eci, v_eci)   [m], [m/s]
    iip.impact_point(r_eci, v_eci, t_s, mu=MU_E, r_surf=R_E, omega=OMEGA_E)
        -> dict(lat_gc_deg, lat_gd_deg, lon_deg, t_fall_s, t_impact_s); all NaN if the arc never reaches r_surf.

Frame: ECI axes coincide with ECEF at liftoff (t = 0); z = spin axis. A state at time t_s since liftoff lands at
t_impact_s = t_s + t_fall_s, and the ECEF impact point is the ECI point rotated by -omega * t_impact_s about z.

Assumptions agreed 2026-11-13: no drag on the fall; spherical surface r_surf for the crossing, geodetic latitude only
for reporting; one pad constant (geodetic in, geocentric used for the position vector); planar Stage2Sim states
mapped onto the inertial launch plane (no yaw).
"""
import numpy as np
import pytest
from scipy.integrate import solve_ivp

from kairos import iip, pad

PAD_GD = iip.PAD_GD             # the pad (kairos.pad: LC-48), geodetic lat / lon [deg]


def _two_body_reference(r0, v0, t_s, mu, r_surf, omega):
    """Independent check: integrate two-body ECI motion to r = r_surf, then rotate to ECEF. Returns (lat_gc, lon, t_fall)."""
    def f(t, y):
        r = y[:3]
        return np.r_[y[3:], -mu * r / np.linalg.norm(r)**3]
    hit = lambda t, y: np.linalg.norm(y[:3]) - r_surf
    hit.terminal, hit.direction = True, -1
    s = solve_ivp(f, [0.0, 2.0e4], np.r_[r0, v0], events=hit, rtol=1e-12, atol=1e-6, max_step=5.0)
    tf, p = s.t_events[0][0], s.y_events[0][0][:3]
    a = -omega * (t_s + tf)
    p = np.array([[np.cos(a), -np.sin(a), 0.0], [np.sin(a), np.cos(a), 0.0], [0.0, 0.0, 1.0]]) @ p
    return np.degrees(np.arcsin(p[2] / np.linalg.norm(p))), np.degrees(np.arctan2(p[1], p[0])), tf


def _wrap(dlon_deg):
    return (dlon_deg + 180.0) % 360.0 - 180.0


# ---------------------------------------------------------------- latitude and pad

def test_pad_geocentric_latitude():
    """Old pad LC-39A: 28.608 deg geodetic <-> 28.447 deg geocentric (the value Mission used); LC-48 matches kairos.pad."""
    assert iip.geodetic_to_geocentric_lat(pad.LC39A_LAT_GD) == pytest.approx(pad.LC39A_LAT_GC, abs=1e-3)
    assert iip.geodetic_to_geocentric_lat(PAD_GD[0]) == pytest.approx(pad.PAD_LAT_GC, abs=1e-12)
    assert iip.geocentric_to_geodetic_lat(iip.geodetic_to_geocentric_lat(PAD_GD[0])) == pytest.approx(PAD_GD[0], abs=1e-10)
    assert iip.geodetic_to_geocentric_lat(0.0) == 0.0 and iip.geodetic_to_geocentric_lat(90.0) == pytest.approx(90.0)


def test_pad_eci_direction_and_radius():
    p = iip.pad_eci(*PAD_GD)
    assert np.linalg.norm(p) == pytest.approx(iip.R_E, rel=1e-12)
    assert np.degrees(np.arcsin(p[2] / np.linalg.norm(p))) == pytest.approx(iip.geodetic_to_geocentric_lat(PAD_GD[0]), abs=1e-10)
    assert np.degrees(np.arctan2(p[1], p[0])) == pytest.approx(PAD_GD[1], abs=1e-10)


# ---------------------------------------------------------------- plane_to_eci

@pytest.mark.parametrize("beta_deg", [41.2, 90.0, 120.0])
def test_plane_to_eci_basis(beta_deg):
    """phi = 0 is the pad; the horizontal velocity at phi = 0 points along the inertial azimuth beta."""
    b = np.radians(beta_deg)
    r, v = iip.plane_to_eci(iip.R_E + 1.0e5, 0.0, 0.0, 7000.0, b, *PAD_GD)
    up = iip.pad_eci(*PAD_GD) / iip.R_E
    lo = np.radians(PAD_GD[1])
    east = np.array([-np.sin(lo), np.cos(lo), 0.0])
    north = np.cross(up, east)
    np.testing.assert_allclose(r, (iip.R_E + 1.0e5) * up, atol=1e-6)
    assert v @ north / 7000.0 == pytest.approx(np.cos(b), abs=1e-12)
    assert v @ east / 7000.0 == pytest.approx(np.sin(b), abs=1e-12)
    assert v @ up == pytest.approx(0.0, abs=1e-9)


def test_plane_to_eci_preserves_speed_radius_and_plane():
    b = np.radians(41.2)
    for phi, vr, vt in [(0.1, 500.0, 6000.0), (0.5, -200.0, 7800.0), (1.4, 0.0, 7750.0)]:
        r, v = iip.plane_to_eci(iip.R_E + 2.5e5, phi, vr, vt, b, *PAD_GD)
        assert np.linalg.norm(r) == pytest.approx(iip.R_E + 2.5e5, rel=1e-12)
        assert np.linalg.norm(v) == pytest.approx(np.hypot(vr, vt), rel=1e-12)
        assert v @ r / np.linalg.norm(r) == pytest.approx(vr, abs=1e-8)
        r0, v0 = iip.plane_to_eci(iip.R_E, 0.0, 0.0, 1.0, b, *PAD_GD)
        n = np.cross(r0, v0)
        assert abs(n @ r) / (np.linalg.norm(n) * np.linalg.norm(r)) < 1e-12  # stays in the launch plane


# ---------------------------------------------------------------- impact_point: analytic limits

def test_vehicle_on_pad_impacts_at_pad():
    """At rest on the rotating Earth: IIP is the pad, fall time zero."""
    p = iip.pad_eci(*PAD_GD)
    v = np.cross([0.0, 0.0, iip.OMEGA_E], p)
    out = iip.impact_point(p, v, 0.0)
    assert out["t_fall_s"] == pytest.approx(0.0, abs=1e-6)
    assert out["lat_gd_deg"] == pytest.approx(PAD_GD[0], abs=1e-9)
    assert out["lon_deg"] == pytest.approx(PAD_GD[1], abs=1e-9)


def test_rectilinear_state_is_rejected():
    """Purely radial inertial velocity (h = 0) is a degenerate conic. Never happens in flight (the vehicle always
    carries Earth rotation, >= 400 m/s at KSC), so raise rather than return a silently wrong point."""
    p = iip.pad_eci(*PAD_GD)
    with pytest.raises(ValueError):
        iip.impact_point(p, 300.0 * p / np.linalg.norm(p), 0.0, omega=0.0)


def test_vertical_shot_rotating_lands_west():
    """Equator, straight up relative to the ground at 300 m/s: lands west by ~ (4/3) omega v^3 / g^2 = 27 m
    (flat-Earth formula; the spherical result is ~2.5 % larger, checked by integration 2026-11-13)."""
    w, v0 = iip.OMEGA_E, 300.0
    out = iip.impact_point(np.array([iip.R_E, 0, 0]), np.array([v0, w * iip.R_E, 0.0]), 0.0)
    g = iip.MU_E / iip.R_E**2
    west_m = -np.radians(out["lon_deg"]) * iip.R_E
    assert west_m == pytest.approx(4 / 3 * w * v0**3 / g**2, rel=0.05)
    assert out["lat_gc_deg"] == pytest.approx(0.0, abs=1e-12)


def test_launch_time_offset_rotates_impact_west():
    """Same inertial state, reported 600 s later after liftoff: impact longitude moves west by omega * 600 s."""
    r, v = iip.plane_to_eci(iip.R_E + 6.0e4, 0.05, 800.0, 2000.0, np.radians(41.2), *PAD_GD)
    a, b = iip.impact_point(r, v, 0.0), iip.impact_point(r, v, 600.0)
    assert a["t_fall_s"] == pytest.approx(b["t_fall_s"], rel=1e-12)
    assert _wrap(b["lon_deg"] - a["lon_deg"]) == pytest.approx(-np.degrees(iip.OMEGA_E * 600.0), abs=1e-9)
    assert b["lat_gd_deg"] == pytest.approx(a["lat_gd_deg"], abs=1e-12)


# ---------------------------------------------------------------- impact_point: against integration

@pytest.mark.parametrize("h_m, phi, vr, vt, t_s", [
    (6.0e4, 0.02, 1000.0, 1500.0, 120.0),     # mid stage 1
    (8.0e4, 0.12, 1200.0, 3500.0, 178.7),     # near MECO
    (1.6e5, 0.30, 300.0, 6500.0, 350.0),      # stage 2, still suborbital
    (2.0e5, 0.50, -100.0, 7600.0, 450.0),     # stage 2, close to orbit, long arc
])
def test_matches_two_body_integration(h_m, phi, vr, vt, t_s):
    r, v = iip.plane_to_eci(iip.R_E + h_m, phi, vr, vt, np.radians(41.2), *PAD_GD)
    out = iip.impact_point(r, v, t_s)
    lat_ref, lon_ref, tf_ref = _two_body_reference(r, v, t_s, iip.MU_E, iip.R_E, iip.OMEGA_E)
    assert out["t_fall_s"] == pytest.approx(tf_ref, abs=0.05)
    assert out["t_impact_s"] == pytest.approx(t_s + tf_ref, abs=0.05)
    assert out["lat_gc_deg"] == pytest.approx(lat_ref, abs=1e-4)   # ~10 m
    assert _wrap(out["lon_deg"] - lon_ref) == pytest.approx(0.0, abs=1e-4)
    assert out["lat_gd_deg"] == pytest.approx(iip.geocentric_to_geodetic_lat(out["lat_gc_deg"]), abs=1e-12)


def test_custom_mu_and_surface_radius():
    """Non-default mu / surface radius (here the legacy HW7 set, mu 3.986e14, R 6378e3): the function must honour them."""
    mu, rs = 3.986e14, 6378e3
    r, v = iip.plane_to_eci(rs + 8.0e4, 0.12, 1200.0, 3500.0, np.radians(41.2), *PAD_GD)
    out = iip.impact_point(r, v, 178.7, mu=mu, r_surf=rs)
    lat_ref, lon_ref, tf_ref = _two_body_reference(r, v, 178.7, mu, rs, iip.OMEGA_E)
    assert out["t_fall_s"] == pytest.approx(tf_ref, abs=0.05)
    assert _wrap(out["lon_deg"] - lon_ref) == pytest.approx(0.0, abs=1e-4)


# ---------------------------------------------------------------- no impact

def test_circular_orbit_has_no_impact():
    r = np.array([iip.R_E + 2.5e5, 0.0, 0.0])
    v = np.array([0.0, np.sqrt(iip.MU_E / np.linalg.norm(r)), 0.0])
    out = iip.impact_point(r, v, 470.6)
    assert all(np.isnan(out[k]) for k in ("lat_gc_deg", "lat_gd_deg", "lon_deg", "t_fall_s", "t_impact_s"))


def test_escape_outbound_has_no_impact():
    r = np.array([iip.R_E + 2.5e5, 0.0, 0.0])
    v = np.array([1000.0, 1.2 * np.sqrt(2 * iip.MU_E / np.linalg.norm(r)), 0.0])
    assert np.isnan(iip.impact_point(r, v, 0.0)["t_fall_s"])


def test_hyperbolic_inbound_does_impact():
    """Unbound but heading down steeply: still hits (don't reject on energy alone)."""
    r = np.array([iip.R_E + 2.0e5, 0.0, 0.0])
    v = np.array([-8000.0, 9000.0, 0.0])
    out = iip.impact_point(r, v, 0.0, omega=0.0)
    lat_ref, lon_ref, tf_ref = _two_body_reference(r, v, 0.0, iip.MU_E, iip.R_E, 0.0)
    assert out["t_fall_s"] == pytest.approx(tf_ref, abs=0.05)
    assert _wrap(out["lon_deg"] - lon_ref) == pytest.approx(0.0, abs=1e-4)


# ---------------------------------------------------------------- live data (slow)

@pytest.mark.slow
def test_meco_iip_near_stage1impact():
    """IIP at MECO (drag off) vs Stage1Impact's nominal impact, ~1,116 km downrange with drag (mass budget; was ~1,430) (docs: drag <= 40 km,
    pad-latitude difference < 20 km, Stage1Impact gaps 2 and 7)."""
    from kairos import flight
    F = flight.baseline()
    H, mis = F["H"], F["mis"]
    y = H["y"]
    r, v = iip.plane_to_eci(y[0], y[1], y[2], y[3], mis.beta, *PAD_GD)
    out = iip.impact_point(r, v, H["t_bo"], mu=mis.earth.mu, r_surf=mis.earth.r_m)
    la1, lo1, la2, lo2 = map(np.radians, (*PAD_GD, out["lat_gd_deg"], out["lon_deg"]))
    rng_km = 6371.0 * np.arccos(np.sin(la1) * np.sin(la2) + np.cos(la1) * np.cos(la2) * np.cos(lo2 - lo1))
    assert rng_km == pytest.approx(1116.0, abs=60.0)   # Stage1Impact on the mass budget (2026-12-04; was 1,430)
    assert H["t_bo"] + out["t_fall_s"] == pytest.approx(8.7 * 60, abs=30.0)   # Stage1Impact T+8.7 min (was 9.5)


# ---------------------------------------------------------------- Stage2Sim history and land helpers

def test_stage2sim_powered_states_concatenates_and_offsets():
    H = dict(t=np.array([0.0, 1.0, 2.0]), r=np.array([1.0, 2.0, 3.0]), phi=np.zeros(3), vr=np.ones(3), vt=np.ones(3))
    hist = np.array([[0.0, 4.0, 0.1, 5.0, 6.0, 9.0, 0.0], [0.5, 5.0, 0.2, 5.0, 6.0, 8.0, 0.0]])
    t, r, phi, vr, vt = iip.stage2sim_powered_states(dict(H=H, hist=hist), t_stage=4.0)
    np.testing.assert_allclose(t, [0.0, 1.0, 2.0, 6.0, 6.5])
    np.testing.assert_allclose(r, [1, 2, 3, 4, 5])
    np.testing.assert_allclose(phi, [0, 0, 0, 0.1, 0.2])
    np.testing.assert_allclose(vt, [1, 1, 1, 6, 6])


@pytest.fixture(scope="module")
def land():
    from pathlib import Path
    return iip.Land.from_json(Path(__file__).resolve().parents[1] / "data" / "reference" / "land_ne50m_atlantic.json")


def test_land_point_in_polygon(land):
    names = land.name_at([28.5, 30.0, 32.293, 48.8, 53.4, np.nan], [-81.5, -70.0, -64.782, 2.35, -8.0, 0.0])
    assert names[0] == "United States of America"      # central Florida
    assert names[1] == ""                               # open Atlantic
    assert names[2] == "Bermuda"                        # Hamilton (the 1:50m island is an 8-vertex crescent)
    assert names[3] == "France"                         # Paris
    assert names[4] == "Ireland"
    assert names[5] == ""                               # NaN point


def test_land_distance(land):
    d, nm = land.nearest([35.0, 30.0], [-75.0, -70.0])
    assert nm[0] == "United States of America" and 15.0 < d[0] < 60.0   # ~ 25 km SE of Cape Hatteras
    assert d[1] > 500.0
    d_nan, _ = land.nearest([np.nan], [0.0])
    assert np.isnan(d_nan[0])


def test_overflights_segments():
    t = np.arange(8.0)
    names = np.array(["USA", "USA", "", "", "Canada", "", "Ireland", "Ireland"], dtype=object)
    runs = iip.overflights(t, names)
    assert [(r["name"], r["t_in_s"], r["t_out_s"]) for r in runs] == [
        ("USA", 0.0, 1.0), ("Canada", 4.0, 4.0), ("Ireland", 6.0, 7.0)]
