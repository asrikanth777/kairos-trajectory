"""Missed-pass TMI: cost of burning one or more parking orbits late (TRAJ-RISK-008, entrance criterion T12).

Geometry (all vectors in one inertial equatorial frame, true equator and equinox of date in the scripts):
  * parking orbit circular, radius a, inclination i, RAAN Omega(t), argument of latitude u(t);
  * J2 secular rates only (Vallado Eq. 9-41): Omega_dot and u_dot = n + omega_dot + M0_dot; no drag;
  * the departure hyperbola is fixed by its outgoing asymptote direction s_hat and C3 (both may vary with time);
  * TMI is one impulsive burn. The burn point is free along the orbit: for each candidate point we take the hyperbola
    that passes through it with the required asymptote, and minimise |v_hyp - v_circ| over the point. In-plane this is
    the perigee burn (sqrt(C3 + 2 mu / a) - sqrt(mu / a)); out of plane the plane change is folded into the burn.

Finite-burn loss is handled by the caller (kairos.tmi.fb_loss), as in AE443_LaunchPeriod.
"""
import numpy as np
from scipy.optimize import brentq, minimize_scalar


from kairos.constants import EARTH, J2  # noqa: F401  (J2 re-exported: missed_pass.J2)

MU_E = EARTH.mu             # m^3/s^2, WGS-84 (kairos.constants)
R_E = EARTH.r_m             # m, WGS-84 equatorial radius


def j2_rates(a_m, i_rad, mu=MU_E, r_e=R_E, j2=J2):
    """Secular J2 rates for a circular orbit: (Omega_dot, u_dot) [rad/s]. u_dot = n + omega_dot + M_dot correction."""
    n = np.sqrt(mu / a_m**3)
    k = 1.5 * n * j2 * (r_e / a_m)**2
    c = np.cos(i_rad)
    raan_dot = -k * c
    argp_dot = 0.5 * k * (5 * c**2 - 1)
    m_dot = 0.5 * k * (3 * c**2 - 1)
    return raan_dot, n + argp_dot + m_dot


def orbit_basis(raan_rad, i_rad):
    """Node unit vector, in-plane unit vector 90 deg ahead of the node, and orbit normal (3 x 3, rows)."""
    cO, sO, ci, si = np.cos(raan_rad), np.sin(raan_rad), np.cos(i_rad), np.sin(i_rad)
    nhat = np.array([cO, sO, 0.0])
    what = np.array([-sO * ci, cO * ci, si])
    hhat = np.array([sO * si, -cO * si, ci])
    return nhat, what, hhat


def circ_state(raan_rad, i_rad, u_rad, a_m, mu=MU_E):
    """Position [m] and velocity [m/s] on the circular orbit at argument of latitude u."""
    nhat, what, _ = orbit_basis(raan_rad, i_rad)
    rhat = np.cos(u_rad) * nhat + np.sin(u_rad) * what
    that = -np.sin(u_rad) * nhat + np.cos(u_rad) * what
    return a_m * rhat, np.sqrt(mu / a_m) * that


def plane_through(p_hat, s_hat):
    """Prograde (h_z > 0) plane containing directions p_hat and s_hat -> (i, RAAN, u of p_hat) [rad].
    Used for the parking plane at liftoff: pad position and asymptote (AE443_LaunchPeriod §4b window_scan)."""
    h = np.cross(p_hat, s_hat)
    h /= np.linalg.norm(h)
    if h[2] < 0:
        h = -h
    i = np.arccos(np.clip(h[2], -1, 1))
    raan = np.arctan2(h[0], -h[1])
    nhat, what, _ = orbit_basis(raan, i)
    return i, raan % (2 * np.pi), np.arctan2(p_hat @ what, p_hat @ nhat) % (2 * np.pi)


def out_of_plane(raan_rad, i_rad, s_hat):
    """Angle of the asymptote out of the orbit plane [rad], positive toward the orbit normal."""
    return np.arcsin(np.clip(orbit_basis(raan_rad, i_rad)[2] @ s_hat, -1, 1))


def u_of(raan_rad, i_rad, x):
    """Argument of latitude of direction x projected on the plane [rad, 0..2pi)."""
    nhat, what, _ = orbit_basis(raan_rad, i_rad)
    return np.arctan2(x @ what, x @ nhat) % (2 * np.pi)


def nu_inf(c3_m2s2, r_p_m, mu=MU_E):
    """True anomaly of the outgoing asymptote [rad] for a hyperbola of C3 with perigee radius r_p."""
    return np.arccos(-1.0 / (1.0 + r_p_m * c3_m2s2 / mu))


def hyperbola_velocity(r_vec, s_hat, c3_m2s2, mu=MU_E):
    """Velocity [m/s] at r_vec on the hyperbola of C3 whose outgoing asymptote is s_hat (prograde from r toward s).

    The plane holds r and s; with phi = angle(r, s), the true anomaly at r is theta = nu_inf(e) - phi. Solve
    r = p / (1 + e cos theta), p = (mu / C3)(e^2 - 1), for e (r(e) runs from 0 at e -> 1 to infinity)."""
    r = np.linalg.norm(r_vec)
    rhat = r_vec / r
    phi = np.arccos(np.clip(rhat @ s_hat, -1, 1))
    a = mu / c3_m2s2
    if phi < 1e-9 or phi > np.pi - 1e-9:
        raise ValueError("position parallel to the asymptote: plane undefined")

    def f(e):
        th = np.arccos(-1.0 / e) - phi
        return a * (e**2 - 1) / (1 + e * np.cos(th)) - r

    e = brentq(f, 1 + 1e-12, 1e3, xtol=1e-14, rtol=1e-14)
    th = np.arccos(-1.0 / e) - phi
    p = a * (e**2 - 1)
    hh = np.cross(rhat, s_hat)
    hh /= np.linalg.norm(hh)
    k = np.sqrt(mu / p)
    return k * e * np.sin(th) * rhat + k * (1 + e * np.cos(th)) * np.cross(hh, rhat)


def burn_dv(r_vec, v_vec, s_hat, c3_m2s2, mu=MU_E):
    """Impulsive Δv [m/s] from (r, v) onto the hyperbola through r with asymptote s_hat and C3."""
    return float(np.linalg.norm(hyperbola_velocity(r_vec, s_hat, c3_m2s2, mu) - v_vec))


def best_burn(geom, i_rad, a_m, u_lo, u_hi, mu=MU_E, n_grid=81):
    """Minimum-Δv burn point on the circular orbit for u in [u_lo, u_hi] (unwrapped, rad).

    geom(u) -> (raan_rad, s_hat, c3_m2s2) at the time the vehicle reaches unwrapped argument of latitude u, so RAAN
    drift and asymptote / C3 drift during the search are included. Returns dict(u, dv, raan, s_hat, c3, oop)."""
    def dv(u):
        raan, s, c3 = geom(u)
        r, v = circ_state(raan, i_rad, u, a_m, mu)
        return burn_dv(r, v, s, c3, mu)

    us = np.linspace(u_lo, u_hi, n_grid)
    vals = np.array([dv(u) for u in us])
    k = int(np.argmin(vals))
    if k in (0, n_grid - 1):
        raise ValueError("minimum at the edge of the search interval: widen it")
    res = minimize_scalar(dv, bounds=(us[k - 1], us[k + 1]), method="bounded", options=dict(xatol=1e-10))
    raan, s, c3 = geom(res.x)
    return dict(u=float(res.x), dv=float(res.fun), raan=float(raan), s_hat=s, c3=float(c3),
                oop=float(out_of_plane(raan, i_rad, s)))


def dv_per_kg(dv_avail_ms, m_dry_kg, isp_s, g0=9.80665):
    """Δv lost per kg of propellant lost before TMI [m/s/kg] at insertion: dΔv = g0 Isp dm / m_ins,
    m_ins = m_dry exp(Δv_avail / (g0 Isp)). Converts a boil-off / residual mass into margin."""
    m_ins = m_dry_kg * np.exp(dv_avail_ms / (g0 * isp_s))
    return g0 * isp_s / m_ins
