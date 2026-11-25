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
    if mis.frame == "earth" and mis.pitchover is not None:
        raise NotImplementedError("the finite pitch-over is only in the inertial stage-1 model")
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
# "kick" is the stage-1 turn parameter (kairos.stage1.fly): the kick angle [deg] when mis.pitchover is None (original
# model), the pitch-over rate [deg/s] when it is set (baseline since 2026-11-24). Grids and bounds follow the mode.

KICK_GRID = np.unique(np.r_[np.arange(0.02, 0.29, 0.02), np.arange(0.3, 3.2 + 1e-9, 0.1)].round(3))   # [deg]
RATE_GRID = np.round(np.arange(0.2, 1.2 + 1e-9, 0.025), 3)   # [deg/s]; no orbit above ~0.8 on the baseline
ARES_I_RATE_RANGE = (0.5, 1.5)   # [deg/s] Ares I search range, Dukeman & Hill 2008 §III (NTRS 20080048217)
PITCH_RATE_BOUNDS = (0.1, 1.5)   # [deg/s] wide search (pitchover_study): the cited range checks the optimum, not clips it


def turn_unit(mis):
    """Unit of the turn parameter for this mission: "deg" (kick angle) or "deg/s" (pitch-over rate)."""
    return "deg" if mis.pitchover is None else "deg/s"


def default_grid(mis):
    return KICK_GRID if mis.pitchover is None else RATE_GRID


def _xatol(mis):
    return 2e-3 if mis.pitchover is None else 1e-3


def kick_bounded(veh, mis, bounds=None, guess=(10.0, 1.0), xatol=None, **kw):
    """Bounded scalar search for the margin-maximising turn parameter (Stage2Sim §9 best()). Returns the ascent dict.
    Default bounds: kick 1.0–1.8° or rate 0.45–0.80 °/s."""
    bounds = bounds or ((1.0, 1.8) if mis.pitchover is None else (0.45, 0.80))

    def f(kk):
        R = try_fly(veh, mis, kk, guess=guess, **kw)
        return 1e4 if R is None else -R["margin"]
    o = minimize_scalar(f, bounds=bounds, method="bounded", options={"xatol": xatol or _xatol(mis)})
    return fly(veh, mis, o.x, guess=guess, **kw)


def kick_scan(veh, mis, grid=None, guess=(10.0, 1.0), **kw):
    """Robust optimum for large perturbations: scan grid with continuation guesses, bounded refine between the best
    point's neighbours, keep the scan point if the refine is worse (kairos.engine_out.best_kick / Stage2Sim
    best_scan). grid None: KICK_GRID or RATE_GRID by mode. Returns (ascent dict, kick) or (None, None)."""
    grid = default_grid(mis) if grid is None else grid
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
    o = minimize_scalar(f, bounds=(lo, hi), method="bounded", options={"xatol": _xatol(mis)})
    R, kick = try_fly(veh, mis, o.x, guess=g0, **kw), o.x
    if R is None or R["dv_avail"] < dv0:
        R0 = try_fly(veh, mis, grid[i0], guess=g0, **kw)
        if R0 is not None and (R is None or R0["dv_avail"] > R["dv_avail"]):
            R, kick = R0, grid[i0]
    return R, (kick if R is not None else None)


def baseline_kick(veh, mis):
    """The baseline turn parameter. Instantaneous kick exactly as Stage2Sim §5 picks it: continuation over 1.1–1.5°,
    bounded search on 1.2–1.55°, rounded to 0.001°. Pitch-over: the same recipe on the rate, continuation over
    0.50–0.70 °/s, bounded search on 0.52–0.68 °/s, rounded to 0.0001 °/s. Returns (kick, guess (θ0, k) used)."""
    if mis.pitchover is None:
        cont, bounds, xatol, nd = [1.1, 1.2, 1.3, 1.4, 1.5], (1.2, 1.55), 2e-3, 3
    else:
        cont, bounds, xatol, nd = [0.50, 0.55, 0.60, 0.65, 0.70], (0.52, 0.68), 1e-3, 4
    guess = (10.0, 1.0)
    for kick in cont:
        R_ = fly(veh, mis, kick, guess=guess); guess = (R_["th0"], R_["k"])
    opt = minimize_scalar(lambda kk: -fly(veh, mis, kk, guess=guess)["margin"], bounds=bounds, method="bounded",
                          options={"xatol": xatol})
    return round(opt.x, nd), guess
