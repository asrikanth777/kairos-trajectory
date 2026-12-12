"""Payload-fairing fall (src/kairos/fairing_impact.py).

Checks: vacuum fall = kairos.iip.impact_point; sea-level impact speed = terminal speed sqrt(2 beta g / rho0); a zero
wind = no wind; lower beta lands shorter (monotonic); the halves split symmetrically; wind "from" convention; jettison
state of the baseline matches its own history. Uses a synthetic suborbital state (no flight) except the last test.
"""
import numpy as np
import pytest

from kairos import fairing_impact as fi, iip
from kairos.atmosphere import us76
from kairos.constants import G0
from kairos.mission import Mission

MIS = Mission()


def _state(h_m=112e3, v_ms=3440.0, gamma_deg=16.6, az_deg=41.2):
    """Suborbital ECI state over the pad at liftoff + 185 s: speed v_ms inertial, flight-path angle gamma, heading az."""
    r = iip.pad_eci(*iip.PAD_GD, MIS.earth.r_m + h_m)
    e, n, u = fi.enu_basis(r)
    g, a = np.radians(gamma_deg), np.radians(az_deg)
    v = v_ms * (np.sin(g) * u + np.cos(g) * (np.cos(a) * n + np.sin(a) * e))
    return r, v, 185.0


def test_vacuum_matches_iip():
    r, v, t = _state()
    ref = iip.impact_point(r, v, t, mu=MIS.earth.mu, r_surf=MIS.earth.r_m)
    res = fi.fall(r, v, t, None, MIS)
    assert res["t_fall_s"] == pytest.approx(ref["t_fall_s"], abs=0.01)
    assert iip.gc_distance_km(ref["lat_gd_deg"], ref["lon_deg"], res["lat_gd_deg"], res["lon_deg"]) < 0.01


def test_terminal_speed_at_sea_level():
    r, v, t = _state()
    rho0 = us76(0.0)[2]
    for beta in (1.5, 3.0, 30.0):
        res = fi.fall(r, v, t, beta, MIS)
        vt = fi.terminal_speed_ms(beta, rho0)
        assert vt == pytest.approx(np.sqrt(2 * beta * G0 / 1.225), rel=1e-3)
        assert res["v_impact_ms"] == pytest.approx(vt, rel=0.02)


def test_zero_wind_equals_no_wind():
    r, v, t = _state()
    a = fi.fall(r, v, t, 3.0, MIS)
    b = fi.fall(r, v, t, 3.0, MIS, wind=fi.wind_from(lambda h: 0.0 * h, 90.0))
    assert b["t_fall_s"] == pytest.approx(a["t_fall_s"], abs=1e-6)
    assert iip.gc_distance_km(a["lat_gd_deg"], a["lon_deg"], b["lat_gd_deg"], b["lon_deg"]) < 1e-6


def test_lower_beta_lands_shorter():
    r, v, t = _state()
    vac = fi.fall(r, v, t, None, MIS)["downrange_km"]
    dr = [fi.fall(r, v, t, b, MIS)["downrange_km"] for b in (1.5, 3.0, 10.0, 30.0, 300.0)]
    assert np.all(np.diff(dr) > 0) and dr[-1] < vac


def test_wind_from_east_pushes_west():
    r, v, t = _state()
    a = fi.fall(r, v, t, 3.0, MIS)
    b = fi.fall(r, v, t, 3.0, MIS, wind=fi.wind_from(lambda h: np.full_like(np.asarray(h, float), 10.0), 90.0))
    assert b["lon_deg"] < a["lon_deg"] - 0.1
    assert abs(b["lat_gd_deg"] - a["lat_gd_deg"]) < 0.1


def test_halves_symmetric():
    r, v, t = _state()
    p, m = fi.halves(r, v, t, None, MIS, dv_ms=2.0)
    c = fi.fall(r, v, t, None, MIS)
    dp = iip.gc_distance_km(c["lat_gd_deg"], c["lon_deg"], p["lat_gd_deg"], p["lon_deg"])
    dm = iip.gc_distance_km(c["lat_gd_deg"], c["lon_deg"], m["lat_gd_deg"], m["lon_deg"])
    assert 0.2 < dp < 5.0 and dm == pytest.approx(dp, rel=0.05)


@pytest.mark.slow
def test_baseline_jettison_state():
    from kairos import flight
    F = flight.baseline()
    t, r, v = fi.jettison_state(dict(F["B"], H=F["H"]), F["mis"], F["veh"])
    assert t == pytest.approx(F["t_ign_s2"] + F["veh"].fairing_jettison_s, abs=1e-6)
    assert (np.linalg.norm(r) - F["mis"].earth.r_m) / 1e3 == pytest.approx(112.15, abs=0.5)
