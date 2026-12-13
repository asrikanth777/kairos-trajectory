"""kairos.injection: Jacobian against the full two-body map and closed forms (2026-12-13)."""
import numpy as np

from kairos import injection as inj

MU = 3.986004418e14


def _teco():
    # perigee-like hyperbolic state at 250 km, C3 = 9.78 km²/s², flight-path angle 0
    r = 6378137.0 + 250e3
    v = np.sqrt(9.78e6 + 2 * MU / r)
    return np.array([r, 0.0, 0.0, v, 1.0e4])


def test_c3_along_track_closed_form():
    # dC3/dv_S = 2 v at perigee (km²/s² per m/s)
    y = _teco()
    J = inj.jacobian(y, MU)
    assert np.isclose(J[0, 4], 2 * y[3] / 1e6, rtol=1e-6)


def test_linear_model_matches_full_map():
    y = _teco()
    J = inj.jacobian(y, MU)
    d = np.array([30.0, -50.0, 80.0, 0.6, -1.2, 0.9])       # m and m/s, RSW
    r0, v0 = inj.lift(y)
    c0, S0 = inj.c3_asymptote(r0, v0, MU)
    R = r0 / np.linalg.norm(r0); n = np.array([0, 0, 1.0]); Sd = np.cross(n, R)
    c1, S1 = inj.c3_asymptote(r0 + d[0] * R + d[1] * Sd + d[2] * n, v0 + d[3] * R + d[4] * Sd + d[5] * n, MU)
    dc, ang = inj.errors(J, d[None, :])
    assert abs(dc[0] - (c1 - c0) / 1e6) < 1e-4
    assert abs(ang[0] - np.degrees(np.arccos(np.clip(S1 @ S0, -1, 1)))) < 1e-4


def test_out_of_plane_velocity_rotates_plane():
    # a normal velocity error tilts the asymptote out of plane by about dv / v (small angle) times a geometry factor <= 1
    y = _teco()
    J = inj.jacobian(y, MU)
    assert abs(J[1, 5]) < 1e-9 and abs(J[0, 5]) < 1e-9
    assert 0 < abs(J[2, 5]) <= np.degrees(1 / y[3]) * 1.0001
