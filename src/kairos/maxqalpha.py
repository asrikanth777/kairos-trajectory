"""Stage-1 max q·α in a KSC design wind (docs/maxqalpha_2026-11-25.md).

Method (assumptions listed in the doc):
  * The no-wind stage-1 flight (finite pitch-over, gravity turn) gives the commanded thrust attitude θ_nom(t).
  * Stage 1 is re-flown through an in-plane horizontal wind W(h) [m/s, + = blowing downrange (tailwind)], holding
    θ_nom(t): open-loop attitude program, no load relief, no guidance correction. α = θ_nom − γ_air.
  * Point mass, no attitude dynamics: α follows the wind instantly. Axial drag only (no normal force), as the
    nominal pitch-over.
  * The discrete gust (kairos.wind) is added after the flight as an α increment atan(G / V_air), G perpendicular to
    the vehicle axis, at the altitude where it is placed (§2.4.5.2: base at the reference altitude).
  * With the stage-1 max-q throttle on (Mission.q_limit_Pa), the wind run flies the no-wind throttle schedule T(t)
    (open loop, added 2026-12-10); it does not re-throttle on the wind-changed q.
"""
import numpy as np

from kairos import stage1
from kairos.integrate import rk4
from kairos.wind import CORRELATION, GUST_MS


def nominal(veh, mis, rate_deg_s, dt=0.1):
    """No-wind stage-1 history (stage1.fly)."""
    return stage1.fly(veh, mis, rate_deg_s, dt=dt)


def fly_wind(veh, mis, H0, wind, sign=+1.0, dt=0.1):
    """Re-fly stage 1 holding H0's attitude program through the wind sign·wind(h). Returns a dict of histories
    (t, h, q [Pa], v [air speed], gam [deg, air-relative], theta [deg], alpha [deg], mach, w [m/s])."""
    e, aero, atm = mis.earth, veh.aero, mis.atmosphere
    Rp, w_in = e.r_m, H0["w_in"]
    T1, c1 = veh.s1.engine.thrust_N, veh.s1.engine.c_ms
    t_nom, th_nom = H0["t"], H0["theta"]                       # theta [rad] above the local horizontal
    t_bo = H0["t_bo"]
    # Max-q throttle (Mission.q_limit_Pa): the wind run flies the no-wind flight's throttle schedule T(t), open loop
    # like the attitude (a pre-planned bucket; assumed). Thrust from the nominal mass history, T = -dm/dt · c.
    if mis.q_limit_Pa is not None:
        tm = 0.5 * (t_nom[1:] + t_nom[:-1])
        T_sched = -np.diff(H0["m"]) / np.maximum(np.diff(t_nom), 1e-12) * c1
        thrust = lambda t, m: min(float(np.interp(t, tm, T_sched)), T1, veh.a_cap * m)
    else:
        thrust = lambda t, m: min(T1, veh.a_cap * m)

    def air(y):
        r, _, vr, vt, _ = y
        W = sign * float(wind(r - Rp))
        vta = vt - w_in * r - W
        return vr, vta, np.hypot(vr, vta), W

    def f(t, y):
        r, ph, vr, vt, m = y
        gr = e.mu / r**2
        rho, a_snd = atm(r - Rp)
        vr_a, vt_a, Va, _ = air(y)
        th = float(np.interp(t, t_nom, th_nom))
        T = thrust(t, m)
        D = 0.5 * aero.cd(Va / a_snd) * aero.s_ref * rho * Va**2
        ur, ut = (vr_a / Va, vt_a / Va) if Va > 1e-9 else (1.0, 0.0)
        a = T / m
        return np.array([vr, vt / r, vt * vt / r - gr + a * np.sin(th) - D / m * ur,
                         -vr * vt / r + a * np.cos(th) - D / m * ut, -T / c1])

    y = np.array([Rp, 0.0, 0.0, w_in * Rp, veh.m0_1])
    rows, t = [], 0.0

    def rec(t, y):
        rho, a_snd = atm(y[0] - Rp)
        vr_a, vt_a, Va, W = air(y)
        gam = np.degrees(np.arctan2(vr_a, vt_a)) if Va > 1e-9 else 90.0
        th = np.degrees(float(np.interp(t, t_nom, th_nom)))
        rows.append((t, y[0] - Rp, 0.5 * rho * Va**2, Va, gam, th, th - gam, Va / a_snd, W))

    rec(t, y)
    for t_end in sorted({H0["t_kick"], H0["t_sw"], t_bo}):
        while t < t_end - 1e-9:
            h_ = min(dt, t_end - t)
            y = rk4(f, t, y, h_)
            t += h_
            if y[0] < Rp:
                raise RuntimeError("hit the ground in the wind run")
            rec(t, y)
    A = np.array(rows)
    return dict(t=A[:, 0], h=A[:, 1], q=A[:, 2], v=A[:, 3], gam=A[:, 4], theta=A[:, 5], alpha=A[:, 6],
                mach=A[:, 7], w=A[:, 8], y=y)


def gust_alpha_deg(v_air, gust_ms):
    """α increment [deg] of a gust perpendicular to the vehicle axis (point mass, instant response)."""
    return np.degrees(np.arctan2(gust_ms, v_air))


def peak(Hw, gust_ms=0.0, h_gust_m=None, gust_width_m=None):
    """Peak |q·α| [kPa·deg] of a wind run, with the gust added (same sign as the local wind α) over
    [h_gust, h_gust + width] if given, or everywhere if h_gust_m is None (envelope case: gust may sit at any altitude).
    Returns dict(qa, t, h, alpha, q, mach)."""
    al = Hw["alpha"].copy()
    if gust_ms:
        k = np.ones_like(al, bool) if h_gust_m is None else \
            (Hw["h"] >= h_gust_m) & (Hw["h"] <= h_gust_m + gust_width_m)
        al[k] += np.sign(al[k]) * gust_alpha_deg(Hw["v"][k], gust_ms)
    qa = Hw["q"] / 1e3 * np.abs(al)
    i = int(np.argmax(qa))
    return dict(qa=float(qa[i]), t=float(Hw["t"][i]), h=float(Hw["h"][i]), alpha=float(al[i]), q=float(Hw["q"][i]),
                mach=float(Hw["mach"][i]))


SYNTHETIC_GUST_MS = CORRELATION * GUST_MS      # 7.65 m/s with the shear buildup
ENVELOPE_GUST_MS = GUST_MS                     # 9 m/s on the envelope alone
