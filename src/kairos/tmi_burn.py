"""Parking-orbit coast and the finite TMI burn (AE443_Stage2Sim §7).

The impulsive TMI point lies pad_to_burn_arc() from the pad (OrbitCalcs §8); the finite burn starts earlier so its
outgoing asymptote matches the impulsive one. TMI thrust along the inertial velocity, acceleration cap, cutoff when
2E = C3. Finite-burn loss = c ln(m_ign / m_end) − ideal Δv (≈ 1 m/s).
"""
import numpy as np
from scipy.optimize import brentq

from kairos import stage2


def nu_inf_deg(r, c3_km2s2, mu):
    """True anomaly of the outgoing asymptote [deg] for a hyperbola with perigee r and C3 (OrbitCalcs §6)."""
    return np.degrees(np.arccos(-1 / (1 + r * c3_km2s2 * 1e6 / mu)))


def pad_to_burn_arc(r, mis):
    """In-plane arc pad -> impulsive TMI point [deg], NE pass, DLA < 0, i = |DLA| (OrbitCalcs §8)."""
    return (270.0 - nu_inf_deg(r, mis.c3_km2s2, mis.earth.mu)) - np.degrees(
        np.arcsin(np.sin(mis.lat) / np.sin(np.radians(mis.inc_deg))))


def asymptote_angle(y, mu):
    """In-plane direction of the outgoing asymptote [rad] and C3 [m^2/s^2] from an inertial polar state."""
    r, ph, vr, vt, m = y
    R_ = np.array([r * np.cos(ph), r * np.sin(ph)])
    V_ = np.array([vr * np.cos(ph) - vt * np.sin(ph), vr * np.sin(ph) + vt * np.cos(ph)])
    c3_ = V_ @ V_ - 2 * mu / r
    e_vec = ((V_ @ V_ - mu / r) * R_ - (R_ @ V_) * V_) / mu
    return np.arctan2(e_vec[1], e_vec[0]) + np.arccos(-1 / np.linalg.norm(e_vec)), c3_


def along_velocity(t, y):
    return np.arctan2(y[2], y[3])


def fly(y0, veh, mis, scale=1.0, dt=0.05, record=False):
    """Finite TMI burn from state y0 until 2E = C3. scale multiplies thrust and the acceleration cap (impulsive-limit
    check). Returns (t_burn, y_end, history[t, r, phi, vr, vt, m, pitch] or None)."""
    mu, c3 = mis.earth.mu, mis.c3_km2s2
    a_cap, T_max, c2 = veh.a_cap * scale, veh.s2.engine.thrust_N * scale, veh.s2.engine.c_ms
    T_min = veh.s2.engine.min_throttle * T_max
    adv = lambda y, t, h: stage2.step(y, t, h, along_velocity, T_max, c2, a_cap, mu, T_min=T_min)
    y, t, hist = np.array(y0, float), 0.0, []
    over = lambda y: (y[2]**2 + y[3]**2) - 2 * mu / y[0] >= c3 * 1e6
    while True:
        if record:
            hist.append((t, *y, along_velocity(t, y)))
        y_n = adv(y, t, dt)
        if over(y_n):
            lo, hi = 0.0, dt
            for _ in range(50):
                mid = 0.5 * (lo + hi)
                lo, hi = (lo, mid) if over(adv(y, t, mid)) else (mid, hi)
            y = adv(y, t, hi); t += hi
            if record:
                hist.append((t, *y, along_velocity(t, y)))
            return t, y, np.array(hist) if record else None
        y, t = y_n, t + dt


def solve_ignition(r_t, m_ign, phi_imp, veh, mis, scale=1.0, dt=0.05):
    """Ignition angle [rad] on the circular orbit r_t so the finite burn's asymptote matches the impulsive one.
    Returns (phi_ign, target asymptote angle)."""
    mu = mis.earth.mu
    target = phi_imp + np.radians(nu_inf_deg(r_t, mis.c3_km2s2, mu))
    v_c = np.sqrt(mu / r_t)

    def miss(ph):
        _, y = fly([r_t, ph, 0.0, v_c, m_ign], veh, mis, scale, dt)[:2]
        return asymptote_angle(y, mu)[0] - target
    ph = brentq(miss, phi_imp - np.radians(20), phi_imp + np.radians(1), xtol=1e-12)
    return ph, target


def coast(y, t_coast, veh, mis, dt=1.0):
    """Thrust-off two-body coast for t_coast [s] (RK4, step dt)."""
    T2, c2, mu = veh.s2.engine.thrust_N, veh.s2.engine.c_ms, mis.earth.mu
    y, t = np.array(y, float), 0.0
    while t < t_coast - 1e-9:
        dt_ = min(dt, t_coast - t)
        y = stage2.step(y, t, dt_, None, T2, c2, veh.a_cap, mu, False); t += dt_
    return y
