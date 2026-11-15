"""Ascent to the parking orbit: stage 1 + staging coast + guided stage 2, and the kick optimisers (Stage2Sim §5–6, §9).

    from kairos.vehicle import baseline_vehicle
    from kairos.mission import Mission
    from kairos import ascent
    R = ascent.fly(baseline_vehicle(), Mission(), kick_deg=1.362)
    R["margin"]                      # impulsive margin after TMI [m/s], before the reserve

Variants are arguments: another vehicle (veh.scaled(...)), another mission (Mission(inc_deg=57.3)), an engine-out
(t_fail=60.0), a steered stage 1 (steering=Steering(...)), or a ready-made stage-1 history (H=...).

Margin bookkeeping (Stage2Sim §6): Δv available = c₂ ln(m_ins / m_dry,2) after the yaw penalty; impulsive TMI Δv
from the circular parking orbit; margin = available − required. Finite-burn TMI and the timeline are kairos.flight.
"""
import numpy as np
from scipy.optimize import minimize_scalar

from kairos import legacy_earth, stage1, stage2


def tmi_dv(r, c3_km2s2, mu):
    """Ideal impulsive TMI Δv [m/s] from a circular orbit of radius r (OrbitCalcs §5; Lecture 5 slides 26-27)."""
    return np.sqrt(c3_km2s2 * 1e6 + 2 * mu / r) - np.sqrt(mu / r)


def fly(veh, mis, kick_deg, guess=(10.0, 1.0), dt=0.5, H=None, t_fail=stage1.NOMINAL, frac=stage1.ENGINES_OUT_FRAC,
        steering=None):
    """Full ascent for one kick [deg]. Raises RuntimeError if there is no orbit (ground impact, guidance fails).
    Returns a dict: kick, H (stage-1 history), y0 (stage-2 ignition state), y (insertion state after the yaw
    penalty), hist (stage-2 history), th0 [deg], k [1e-3/s], t_burn [s], veh, mis, r_t, oop (yaw penalty [m/s]),
    m_ins, prop_left, dv_avail, dv_req, margin, prop_req, maxq [Pa], c3."""
    mu, Rp = mis.earth.mu, mis.earth.r_m
    if H is None and mis.frame == "earth":
        H = legacy_earth.fly(veh, mis, kick_deg)
        y0, _ = legacy_earth.staging_state(H, veh, mis)
    else:
        if H is None:
            H = stage1.fly(veh, mis, kick_deg, t_fail=t_fail, frac=frac, steering=steering)
        y0 = stage1.staging_state(H, veh, mis)
    r_t = mis.r_target
    p = stage2.solve_guidance(y0, r_t, veh, mis, guess, dt)
    t_b, y, hist = stage2.fly(y0, np.radians(p[0]), p[1] * 1e-3, r_t, veh, mis, dt, record=True)
    oop = 0.0
    c2 = veh.s2.engine.c_ms
    if mis.frame == "inertial":
        v_ref = np.hypot(y0[2], y0[3]) if mis.yaw_basis == "stage2" else H["w_in"] * Rp
        oop = mis.v_perp**2 / (2 * (np.hypot(y[2], y[3]) - v_ref))
        y = y.copy(); y[4] *= np.exp(-oop / c2)
    dv_avail = c2 * np.log(y[4] / veh.mf_2)
    dv_req = tmi_dv(r_t, mis.c3_km2s2, mu)
    return dict(kick=kick_deg, H=H, y0=y0, y=y, hist=hist, th0=p[0], k=p[1], t_burn=t_b, veh=veh, mis=mis, r_t=r_t,
                oop=oop, m_ins=y[4], prop_left=y[4] - veh.mf_2, dv_avail=dv_avail, dv_req=dv_req,
                margin=dv_avail - dv_req, prop_req=veh.mf_2 * (np.exp(dv_req / c2) - 1),
                maxq=H["q"][stage1.max_q_index(H)], c3=mis.c3_km2s2)


def try_fly(veh, mis, kick_deg, **kw):
    """fly(), or None when there is no orbit."""
    try:
        return fly(veh, mis, kick_deg, **kw)
    except (RuntimeError, TypeError):
        return None


# ------------------------------------------------------------------------------------------------- kick optimisers
# The optimum maximises Δv available; the margin differs by the C3-dependent TMI requirement only.

def kick_bounded(veh, mis, bounds=(1.0, 1.8), guess=(10.0, 1.0), xatol=2e-3, **kw):
    """Bounded scalar search for the margin-maximising kick (Stage2Sim §9 best()). Returns the ascent dict."""
    def f(kk):
        R = try_fly(veh, mis, kk, guess=guess, **kw)
        return 1e4 if R is None else -R["margin"]
    o = minimize_scalar(f, bounds=bounds, method="bounded", options={"xatol": xatol})
    return fly(veh, mis, o.x, guess=guess, **kw)


KICK_GRID = np.unique(np.r_[np.arange(0.02, 0.29, 0.02), np.arange(0.3, 3.2 + 1e-9, 0.1)].round(3))


def kick_scan(veh, mis, grid=KICK_GRID, guess=(10.0, 1.0), **kw):
    """Robust optimum for large perturbations: scan grid with continuation guesses, bounded refine between the best
    point's neighbours, keep the scan point if the refine is worse (kairos.engine_out.best_kick / Stage2Sim
    best_scan). Returns (ascent dict, kick) or (None, None)."""
    g_, scan = guess, []
    for i, kk in enumerate(grid):
        R = try_fly(veh, mis, kk, guess=g_, **kw)
        if R is not None:
            g_ = (R["th0"], R["k"]); scan.append((R["dv_avail"], i, g_))
    if not scan:
        return None, None
    dv0, i0, g0 = max(scan)
    lo, hi = grid[max(i0 - 1, 0)], grid[min(i0 + 1, len(grid) - 1)]

    def f(kk):
        R = try_fly(veh, mis, kk, guess=g0, **kw)
        return 1e4 if R is None else -R["dv_avail"]
    o = minimize_scalar(f, bounds=(lo, hi), method="bounded", options={"xatol": 2e-3})
    R, kick = try_fly(veh, mis, o.x, guess=g0, **kw), o.x
    if R is None or R["dv_avail"] < dv0:
        R0 = try_fly(veh, mis, grid[i0], guess=g0, **kw)
        if R0 is not None and (R is None or R0["dv_avail"] > R["dv_avail"]):
            R, kick = R0, grid[i0]
    return R, (kick if R is not None else None)


def baseline_kick(veh, mis):
    """The baseline kick exactly as Stage2Sim §5 picks it: continuation over 1.1–1.5°, bounded search on 1.2–1.55°,
    rounded to 0.001°. Returns (kick [deg], guess (θ0, k) used)."""
    guess = (10.0, 1.0)
    for kick in [1.1, 1.2, 1.3, 1.4, 1.5]:
        R_ = fly(veh, mis, kick, guess=guess); guess = (R_["th0"], R_["k"])
    opt = minimize_scalar(lambda kk: -fly(veh, mis, kk, guess=guess)["margin"], bounds=(1.2, 1.55), method="bounded",
                          options={"xatol": 2e-3})
    return round(opt.x, 3), guess
