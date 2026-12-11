"""Stage 2: vacuum, inertial planar polar EOM, linear-tangent guidance to a circular orbit (AE443_Stage2Sim §2, §4).

ṙ = v_r, φ̇ = v_θ/r, v̇_r = v_θ²/r − μ/r² + a sin θ, v̇_θ = −v_r v_θ/r + a cos θ, ṁ = −T/c, with T = max(min(T₂, a_cap m), T_min)
(T_min = engine throttle floor; above the cap when it binds) and θ the thrust pitch above the local horizontal. Guidance: tan ψ = tan θ₀ − k t from the ignition horizontal, so
θ = ψ + Δφ; cutoff at the circular-orbit energy; θ₀ and k solved so r = r_target and v_r = 0 (Bryson & Ho, PEG form).
"""
import numpy as np
from scipy.optimize import fsolve

from kairos.integrate import rk4


def derivs(y, t, pitch_fn, T_max, c, a_cap, mu, thrust_on=True, T_min=0.0):
    """Inertial polar EOM. pitch_fn(t, y) -> pitch above the local horizontal [rad]. T_min [N]: throttle floor; the
    engine cannot throttle below it, so the acceleration exceeds a_cap once a_cap·m < T_min."""
    r, ph, vr, vt, m = y
    T = max(min(T_max, a_cap * m), T_min) if thrust_on else 0.0
    a = T / m
    th = pitch_fn(t, y) if thrust_on else 0.0
    return np.array([vr, vt / r, vt * vt / r - mu / r**2 + a * np.sin(th),
                     -vr * vt / r + a * np.cos(th), -T / c])


def step(y, t, dt, pitch_fn, T_max, c, a_cap, mu, thrust_on=True, T_min=0.0):
    """One RK4 step of derivs."""
    return rk4(lambda tt, yy: derivs(yy, tt, pitch_fn, T_max, c, a_cap, mu, thrust_on, T_min), t, y, dt)


def energy(y, mu):
    """Specific orbital energy [J/kg]."""
    return 0.5 * (y[2]**2 + y[3]**2) - mu / y[0]


def ang_mom(y):
    return y[0] * y[3]


def orbit_rp_ra(y, mu):
    """Perigee and apogee radius [m] from the inertial state."""
    E, h = energy(y, mu), ang_mom(y)
    a = -mu / (2 * E); e = np.sqrt(max(1 - h**2 / (mu * a), 0.0))
    return a * (1 - e), a * (1 + e)


def fly(y0, th0, k, r_tgt, veh, mis, dt=0.5, record=False):
    """Stage-2 burn with linear-tangent pitch until the circular-orbit energy at r_tgt. Drops the fairing at
    veh.fairing_jettison_s. Returns (t_burn, y, history[t, r, phi, vr, vt, m, pitch] or None), or None if stage 2
    runs out of propellant or falls below 60 km."""
    mu, Rp = mis.earth.mu, mis.earth.r_m
    T2, c2, a_cap = veh.s2.engine.thrust_N, veh.s2.engine.c_ms, veh.a_cap
    phi0, tan0 = y0[1], np.tan(th0)
    pitch = lambda t, y: np.arctan(tan0 - k * t) + (y[1] - phi0)
    E_t = -mu / (2 * r_tgt)
    y, t, hist = np.array(y0, float), 0.0, []
    FAIR_M, FAIR_T2 = veh.fairing_kg, veh.fairing_jettison_s
    dropped = not (FAIR_M > 0 and FAIR_T2 is not None)
    T_min = veh.s2.engine.min_throttle * T2
    adv = lambda y, t, h: step(y, t, h, pitch, T2, c2, a_cap, mu, T_min=T_min)
    while True:
        if record:
            hist.append((t, *y, pitch(t, y)))
        if not dropped and t + dt >= FAIR_T2:
            y = adv(y, t, FAIR_T2 - t); t = FAIR_T2
            y = y.copy(); y[4] -= FAIR_M; dropped = True
            continue
        y_n = adv(y, t, dt)
        if y_n[4] <= veh.mf_2 or y_n[0] < Rp + 60e3:
            return None
        if energy(y_n, mu) >= E_t:
            lo, hi = 0.0, dt
            for _ in range(50):
                mid = 0.5 * (lo + hi)
                (lo, hi) = (mid, hi) if energy(adv(y, t, mid), mu) < E_t else (lo, mid)
            y = adv(y, t, hi); t += hi
            if record:
                hist.append((t, *y, pitch(t, y)))
            return t, y, np.array(hist) if record else None
        y, t = y_n, t + dt


GUESSES = [(10.0, 1.0), (25.0, 1.5), (40.0, 4.0), (-20.0, -1.5)]


def solve_guidance(y0, r_tgt, veh, mis, guess=(10.0, 1.0), dt=0.5):
    """θ0 [deg], k [1e-3 /s] such that r = r_tgt and v_r = 0 at cutoff. Tries guess, then the fallbacks GUESSES."""
    def res(p):
        out = fly(y0, np.radians(p[0]), p[1] * 1e-3, r_tgt, veh, mis, dt)
        if out is None:
            return [1e3, 1e3]
        return [(out[1][0] - r_tgt) / 1e3, out[1][2] / 10.0]
    for g in [guess] + GUESSES:
        p, info, ier, msg = fsolve(res, g, full_output=True, xtol=1e-12)
        if ier == 1 and max(abs(np.array(res(p)))) < 1e-6:
            return p
    raise RuntimeError("guidance did not converge from any starting guess")
