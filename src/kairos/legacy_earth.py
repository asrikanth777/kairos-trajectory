"""Previous stage-1 model: Earth-relative EOM (Lecture 11 slide 41), comparison and regression only.

Kept so Stage2Sim's checks (R1 reproduces AscentSim; I1 inertial model with ω_in = 0 matches) and the
"previous model" sensitivity row still run. Mission.frame = "earth" makes kairos.ascent use it.
State y = [v, γ, h, x, m] (Earth-relative speed and flight-path angle).
"""
import numpy as np

from kairos.atmosphere import us76
from kairos.constants import G0
from kairos.integrate import rk4


def derivs(y, veh, mis, T_max, c, vertical, thrust_on=True):
    """Earth-relative EOM, US76 drag with the vehicle C_D (L, B and α + δ neglected)."""
    Rp = mis.earth.r_m
    v, gam, h, x, m = y
    g = G0 / (1 + h / Rp)**2
    _, _, rho, a_snd = us76(h)
    D = 0.5 * veh.aero.cd(v / a_snd) * veh.aero.s_ref * rho * v**2
    T = min(T_max, veh.a_cap * m) if thrust_on else 0.0
    return np.array([(T - D) / m - g * np.sin(gam),
                     0.0 if vertical else -(g / v - v / (Rp + h)) * np.cos(gam),
                     v * np.sin(gam), v * np.cos(gam) * Rp / (Rp + h), -T / c])


def fly(veh, mis, kick_deg, dt=0.1, t_kick=10.0):
    """Vertical rise, instantaneous kick at t_kick, gravity turn to burnout. Histories t, v, gam [deg], h, x, m, q, mach."""
    T1, c1 = veh.s1.engine.thrust_N, veh.s1.engine.c_ms
    m_sw = T1 / veh.a_cap
    t_sw = (veh.m0_1 - m_sw) * c1 / T1
    t_bo = t_sw + c1 / veh.a_cap * np.log(m_sw / veh.mf_1)
    y, t = np.array([0.0, np.pi / 2, 0.0, 0.0, veh.m0_1]), 0.0
    H = dict(t=[0.0], v=[0.0], gam=[90.0], h=[0.0], x=[0.0], m=[veh.m0_1], q=[0.0], mach=[0.0])
    for t_end, vertical in [(t_kick, True), (t_sw, False), (t_bo, False)]:
        f = lambda tt, yy: derivs(yy, veh, mis, T1, c1, vertical)
        while t < t_end - 1e-9:
            dt_ = min(dt, t_end - t)
            y = rk4(f, t, y, dt_); t += dt_
            if y[2] < 0:
                raise RuntimeError(f"hit the ground (kick {kick_deg} deg too large)")
            _, _, rho, a = us76(y[2])
            for k, val in zip(H, [t, y[0], np.degrees(y[1]), y[2], y[3], y[4], 0.5*rho*y[0]**2, y[0]/a]):
                H[k].append(val)
        if vertical:
            y[1] = np.radians(90.0 - kick_deg)
    H = {k: np.array(v) for k, v in H.items()}
    H["t_sw"], H["t_bo"] = t_sw, t_bo
    return H


def to_inertial(v, gam, h, beta_i, mis):
    """Earth-relative (v, γ) -> inertial (v_r, v_θ) with the inertial heading along beta_i (AscentSim K)."""
    v_e = mis.earth.omega * (mis.earth.r_m + h) * np.cos(mis.lat)
    u = v * np.cos(gam)
    w = v_e * np.sin(beta_i) + np.sqrt(max(u**2 - (v_e * np.cos(beta_i))**2, 0.0))
    return v * np.sin(gam), w


def staging_state(H, veh, mis, dt=0.1):
    """Stage-2 inertial state at ignition [r, φ, v_r, v_θ, m] after the staging coast, and the Earth-relative state."""
    Rp = mis.earth.r_m
    T2, c2 = veh.s2.engine.thrust_N, veh.s2.engine.c_ms
    y = np.array([H["v"][-1], np.radians(H["gam"][-1]), H["h"][-1], H["x"][-1], veh.m0_2])
    t = 0.0
    f = lambda tt, yy: derivs(yy, veh, mis, T2, c2, False, False)
    while t < mis.t_stage_s - 1e-9:
        dt_ = min(dt, mis.t_stage_s - t)
        y = rk4(f, t, y, dt_); t += dt_
    vr, vt = to_inertial(y[0], y[1], y[2], mis.beta, mis)
    return np.array([Rp + y[2], y[3] / Rp, vr, vt, veh.m0_2]), y
