"""Sunlight / Earth-shadow geometry for the parking-orbit coast (solar exposure for boil-off, thermal and power).

Scope (Adi 2026-12-11): "radiation" = solar exposure, i.e. how long the vehicle is in sunlight vs Earth's shadow from
liftoff to separation. Ionizing radiation (docs/plan_radiation_2026-12-11.md) is not this module.

Models (SI units; positions in metres in ONE inertial equatorial frame chosen by the caller; scripts/coast_sunlight.py
uses true equator and equinox of date, as scripts/missed_pass.py):
  * Sun: geocentric position from the DE440s kernel (jplephem SPK opened by the caller, kairos.ephemeris.ensure_kernel;
    no DE421 fallback). Geometric (no light time / aberration: ~20 arcsec, below anything printed).
  * Earth: sphere of radius EARTH.r_m (WGS-84 equatorial, kairos.constants). No atmosphere (refraction / extinction
    lengthen the effective shadow by a few seconds per pass; not modelled).
  * Shadow, baseline: cylindrical (Sun at infinity, shadow cylinder of radius R_E behind Earth). Binary.
  * Shadow, comparison: conical umbra / penumbra with the Sun's finite disc (Montenbruck & Gill, Satellite Orbits,
    2000, §3.4.2): visible fraction nu in [0, 1] of the solar disc (circle-overlap area, uniform disc, no limb darkening).
  * Orbit: circular two-body (J2 optional: secular node and argument-of-latitude rates, kairos.missed_pass.j2_rates).

No module-level state: every function takes its inputs.
"""
import numpy as np
from scipy.optimize import brentq

from kairos.constants import EARTH, J2
from kairos import missed_pass as mp

R_SUN_M = 6.957e8            # nominal solar radius [m] (IAU 2015 Resolution B3)
AU_M = 1.495978707e11        # astronomical unit [m] (IAU 2012 Resolution B2)
SOLAR_CONSTANT_WM2 = 1361.0  # total solar irradiance at 1 AU [W/m^2] (Kopp & Lean 2011, GRL 38, L01706) - ASSUMED


# --------------------------------------------------------------------------------------------------------- Sun vector
def sun_position_icrf_m(kernel, jd_tdb):
    """Geocentric Sun position [m] in ICRF at TDB Julian date(s) jd_tdb (scalar or array) from an open jplephem SPK
    (DE440s: segments 0->10 Sun, 0->3 EMB, 3->399 Earth). Returns shape (3,) or (3, n)."""
    jd = np.asarray(jd_tdb, dtype=float)
    r_sun_km = kernel[0, 10].compute(jd)
    r_earth_km = kernel[0, 3].compute(jd) + kernel[3, 399].compute(jd)
    return (r_sun_km - r_earth_km) * 1e3


def unit(v, axis=0):
    v = np.asarray(v, dtype=float)
    return v / np.linalg.norm(v, axis=axis, keepdims=True)


# --------------------------------------------------------------------------------------------------- shadow functions
def cylindrical_margin_m(r_m, s_hat, r_e_m=EARTH.r_m):
    """Signed distance [m] outside the cylindrical shadow: < 0 in shadow, > 0 in sunlight. Continuous in r.

    r_m (3, n) or (3,) position; s_hat same shape, unit vector Earth -> Sun. Night side (r . s < 0): distance from the
    shadow axis minus R_E. Day side: see the comment below (always >= |r| - R_E)."""
    r = np.asarray(r_m, dtype=float)
    s = np.asarray(s_hat, dtype=float)
    proj = np.sum(r * s, axis=0)
    perp = np.linalg.norm(r - proj * s, axis=0)
    # day side: perp + proj - R_E (>= |r| - R_E >= 0 above the surface; equals the night-side value at proj = 0, so the
    # function is continuous and a point on the pad in daylight is not flagged by round-off)
    return np.where(proj >= 0, perp + proj - r_e_m, perp - r_e_m)


def in_shadow_cylindrical(r_m, s_hat, r_e_m=EARTH.r_m):
    """True where the position is inside the cylindrical shadow."""
    return cylindrical_margin_m(r_m, s_hat, r_e_m) < 0


def conical_angles(r_m, r_sun_m, r_e_m=EARTH.r_m, r_s_m=R_SUN_M):
    """Apparent radii and separation seen from the vehicle [rad]: a = Sun, b = Earth, c = angle between the Earth and
    Sun centres (Montenbruck & Gill Eq. 3.85-3.87). r_m and r_sun_m are geocentric, shape (3,) or (3, n)."""
    r = np.asarray(r_m, dtype=float)
    d = np.asarray(r_sun_m, dtype=float) - r
    rn, dn = np.linalg.norm(r, axis=0), np.linalg.norm(d, axis=0)
    a = np.arcsin(np.clip(r_s_m / dn, -1, 1))
    b = np.arcsin(np.clip(r_e_m / rn, -1, 1))
    c = np.arccos(np.clip(np.sum(-r * d, axis=0) / (rn * dn), -1, 1))
    return a, b, c


def visible_fraction(r_m, r_sun_m, r_e_m=EARTH.r_m, r_s_m=R_SUN_M):
    """Fraction nu of the solar disc visible from the vehicle (1 sunlit, 0 umbra, between: penumbra; annular case
    a > b gives 1 - (b/a)^2). Uniform disc, circle-overlap area (Montenbruck & Gill Eq. 3.88-3.90)."""
    a, b, c = conical_angles(r_m, r_sun_m, r_e_m, r_s_m)
    a, b, c = np.broadcast_arrays(np.atleast_1d(a), np.atleast_1d(b), np.atleast_1d(c))
    nu = np.ones_like(a)
    full = c <= np.abs(a - b)                    # one disc inside the other
    nu = np.where(full & (b >= a), 0.0, nu)
    nu = np.where(full & (a > b), 1.0 - (b / a) ** 2, nu)
    part = (c < a + b) & ~full
    if np.any(part):
        ap, bp, cp = a[part], b[part], c[part]
        x = (cp**2 + ap**2 - bp**2) / (2 * cp)
        y = np.sqrt(np.clip(ap**2 - x**2, 0, None))
        area = ap**2 * np.arccos(np.clip(x / ap, -1, 1)) + bp**2 * np.arccos(np.clip((cp - x) / bp, -1, 1)) - cp * y
        nu[part] = 1.0 - area / (np.pi * ap**2)
    return nu


def penumbra_margin(r_m, r_sun_m, r_e_m=EARTH.r_m, r_s_m=R_SUN_M):
    """c - (a + b) [rad]: < 0 inside the penumbra (or umbra), > 0 fully sunlit."""
    a, b, c = conical_angles(r_m, r_sun_m, r_e_m, r_s_m)
    return c - (a + b)


def umbra_margin(r_m, r_sun_m, r_e_m=EARTH.r_m, r_s_m=R_SUN_M):
    """c - (b - a) [rad]: < 0 inside the umbra (Sun fully hidden), > 0 otherwise."""
    a, b, c = conical_angles(r_m, r_sun_m, r_e_m, r_s_m)
    return c - (b - a)


# --------------------------------------------------------------------------------------------------- orbit geometry
def beta_angle_rad(h_hat, s_hat):
    """Solar beta angle [rad]: angle between the orbit plane and the Earth -> Sun direction, positive toward h."""
    return float(np.arcsin(np.clip(np.dot(unit(h_hat), unit(s_hat)), -1, 1)))


def critical_beta_rad(a_m, r_e_m=EARTH.r_m):
    """|beta| above which a circular orbit of radius a has no cylindrical eclipse [rad]: asin(R_E / a)."""
    return float(np.arcsin(r_e_m / a_m))


def eclipse_fraction_cylindrical(a_m, beta_rad, r_e_m=EARTH.r_m):
    """Fraction of one circular orbit in the cylindrical shadow (Vallado / standard result):
    cos(half-arc) = sqrt(1 - (R/a)^2) / cos(beta); 0 above the critical beta."""
    cb = np.cos(beta_rad)
    x = np.sqrt(1.0 - (r_e_m / a_m) ** 2) / cb
    if x >= 1.0:
        return 0.0
    return float(np.arccos(x) / np.pi)


def circular_positions_m(raan_rad, i_rad, a_m, u0_rad, t_s, mu=EARTH.mu, j2=0.0, r_e_m=EARTH.r_m, t_raan0_s=0.0):
    """Positions (3, n) [m] on the circular orbit at times t_s [s after the epoch at which u = u0_rad].

    j2 = 0: two-body, u = u0 + n t, fixed node. j2 = J2: secular node drift and u rate (kairos.missed_pass.j2_rates);
    the node is raan_rad at t = -t_raan0_s (lets the caller anchor the node at liftoff)."""
    t = np.asarray(t_s, dtype=float)
    if j2:
        raan_dot, u_dot = mp.j2_rates(a_m, i_rad, mu, r_e_m, j2)
    else:
        raan_dot, u_dot = 0.0, np.sqrt(mu / a_m**3)
    u = u0_rad + u_dot * t
    raan = raan_rad + raan_dot * (t + t_raan0_s)
    cO, sO, ci, si = np.cos(raan), np.sin(raan), np.cos(i_rad), np.sin(i_rad)
    nhat = np.array([cO, sO, np.zeros_like(cO)])
    what = np.array([-sO * ci, cO * ci, si * np.ones_like(cO)])
    return a_m * (np.cos(u) * nhat + np.sin(u) * what)


def planar_kepler(r0_m, vr0_ms, vt0_ms, t_s, mu=EARTH.mu):
    """Two-body coast in the orbit plane from radius r0, radial / transverse speed: returns (r [m], dphi [rad]) at the
    times t_s (>= 0, s after the start). Used after TMI cutoff (hyperbola) up to separation."""
    from scipy.integrate import solve_ivp
    t = np.asarray(t_s, dtype=float)

    def f(_, y):
        r, _, vr, vt = y
        return [vr, vt / r, vt**2 / r - mu / r**2, -vr * vt / r]

    sol = solve_ivp(f, (0.0, float(t.max()) if t.size else 0.0), [r0_m, 0.0, vr0_ms, vt0_ms], t_eval=t,
                    rtol=1e-10, atol=1e-6)
    return sol.y[0], sol.y[1]


def nu_integral_s(t_s, nu, t0_s, t1_s):
    """Integral of the visible fraction over [t0, t1] [s] (trapezoid, end points interpolated)."""
    t = np.asarray(t_s, dtype=float)
    m = (t > t0_s) & (t < t1_s)
    tt = np.r_[t0_s, t[m], t1_s]
    return float(np.trapezoid(np.interp(tt, t, nu), tt))


# --------------------------------------------------------------------------------------------------- interval search
def intervals_below_zero(t_s, g, refine=None, xtol_s=1e-3):
    """Intervals [(t_in, t_out)] where the sampled function g(t) < 0, edges refined with brentq on refine(t) -> g
    (scalar) if given, else linear interpolation. An interval open at either end of the grid is clipped to it."""
    t = np.asarray(t_s, dtype=float)
    neg = np.asarray(g) < 0
    out = []
    if not neg.any():
        return out

    def edge(k):                       # sign change between samples k and k + 1
        if refine is not None:
            return brentq(refine, t[k], t[k + 1], xtol=xtol_s)
        g0, g1 = g[k], g[k + 1]
        return t[k] + (t[k + 1] - t[k]) * g0 / (g0 - g1)

    d = np.diff(neg.astype(int))
    starts = list(np.nonzero(d == 1)[0])
    ends = list(np.nonzero(d == -1)[0])
    t_in = [t[0]] if neg[0] else []
    t_in += [edge(k) for k in starts]
    t_out = [edge(k) for k in ends]
    if neg[-1]:
        t_out.append(t[-1])
    return list(zip(t_in, t_out))


def overlap_s(intervals, t0_s, t1_s):
    """Total time [s] of the intervals inside [t0, t1]."""
    return float(sum(max(0.0, min(b, t1_s) - max(a, t0_s)) for a, b in intervals))


def clip_intervals(intervals, t0_s, t1_s):
    """Intervals clipped to [t0, t1] (empty ones dropped)."""
    return [(max(a, t0_s), min(b, t1_s)) for a, b in intervals if min(b, t1_s) > max(a, t0_s)]


def in_any(intervals, t_s):
    return any(a <= t_s < b for a, b in intervals)


__all__ = ["R_SUN_M", "AU_M", "SOLAR_CONSTANT_WM2", "J2", "sun_position_icrf_m", "unit", "cylindrical_margin_m",
           "in_shadow_cylindrical", "conical_angles", "visible_fraction", "penumbra_margin", "umbra_margin",
           "beta_angle_rad", "critical_beta_rad", "eclipse_fraction_cylindrical", "circular_positions_m",
           "planar_kepler", "nu_integral_s", "intervals_below_zero", "overlap_s", "clip_intervals", "in_any"]
