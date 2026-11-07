"""Stage-1 engine-out for the AE443 ascent model.

Stage2Sim's ascent physics is defined in ``notebooks/AE443_Stage2Sim.ipynb``, not in ``src/``. This module loads
that notebook's code cells into a namespace ``g`` (as Stage1Impact does) and adds only what engine-out needs:

* ``simulate_s1i_eo``: the same integration loop as Stage2Sim's ``simulate_s1i`` (same ``derivs_s1i``, ``rk4_step``,
  recording and kick), with stage-1 thrust and mass flow scaled by ``frac`` from ``t_fail`` on. Isp is unchanged.
  With ``t_fail = inf`` it reproduces ``simulate_s1i`` exactly (tests/test_engine_out.py).
* ``set_case``: parking inclination for a launch day (inertial azimuth, in-plane rotation, out-of-plane speed).
* ``run``: one ascent (stage 2 re-optimised by Stage2Sim's ``ascent``) with an engine-out stage 1 swapped in.

Units: SI internally (m, s, kg, m/s, rad); degrees only where the Stage2Sim interface uses them (kick, inclination).
"""
import contextlib
import io
import os
from pathlib import Path

import numpy as np

NOMINAL = float("inf")      # t_fail value meaning "no failure"
ENGINES_OUT_FRAC = 2.0 / 3.0  # 3 Raptor 3 -> 2 remaining at nominal thrust (no throttle-up)


def load_stage2sim(nb_path, stop_key="B"):
    """Execute Stage2Sim's code cells (plots and prints suppressed) until ``stop_key`` exists: "B" (default) stops
    after the baseline ascent dict; any other name (e.g. "t_teco", §7) stops after the cell that defines it.
    Runs with the notebook's folder as working directory. Returns the namespace dict.
    Figures created by those cells are closed; the caller's matplotlib backend is left alone."""
    import matplotlib.pyplot as plt
    import nbformat
    nb_path = Path(nb_path).resolve()
    nb = nbformat.read(nb_path, as_version=4)
    g, cwd = {}, os.getcwd()
    os.chdir(nb_path.parent)
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            for cell in nb.cells:
                if cell.cell_type != "code":
                    continue
                src = "\n".join(l for l in cell.source.splitlines() if "plt.show" not in l and "savefig" not in l)
                exec(src, g)
                if stop_key == "B" and isinstance(g.get("B"), dict) and "H" in g["B"]:
                    break
                if stop_key != "B" and stop_key in g:
                    break
        if stop_key not in g:
            raise KeyError(f"{stop_key} not defined by any code cell of {nb_path.name}")
    finally:
        os.chdir(cwd)
        plt.close("all")
    return g


def set_case(g, inc_deg):
    """Set the parking inclination [deg] in the namespace: BETA (inertial azimuth), W_IN (in-plane atmosphere
    rotation rate), V_PERP (out-of-plane pad speed, yaw penalty). Same expressions as Stage2Sim §1b."""
    g["INC"] = inc_deg
    g["BETA"] = g["launch_azimuth_inertial"](inc_deg)
    g["W_IN"] = g["OMEGA"] * np.cos(g["LAT"]) * np.sin(g["BETA"])
    g["V_PERP"] = g["OMEGA"] * g["Rp"] * np.cos(g["LAT"]) * np.cos(g["BETA"])


def s1_event_times(g, veh, t_fail, frac):
    """(t_sw, t_bo) [s]: time the thrust-acceleration cap is reached (= t_bo if never) and stage-1 burnout,
    for thrust T1 before t_fail and frac*T1 after. Constant Isp, so mass flow scales with thrust."""
    T1, c1, a_cap = g["T1"], g["c1"], veh["a_cap"]
    m0, mf = veh["m0_1"], veh["mf_1"]
    m_sw = T1 / a_cap
    t_sw = (m0 - m_sw) * c1 / T1
    if not np.isfinite(t_fail) or t_fail >= t_sw:
        if np.isfinite(t_fail):
            raise ValueError("failure after the stage-1 throttle-down is not modelled")
        return t_sw, t_sw + c1 / a_cap * np.log(m_sw / mf)
    Tb = frac * T1
    m_f = m0 - T1 * t_fail / c1                       # mass at failure
    m_sw2 = Tb / a_cap                                # mass at which frac*T1 would reach the cap
    if m_sw2 > mf:
        t_sw2 = t_fail + (m_f - m_sw2) * c1 / Tb
        return t_sw2, t_sw2 + c1 / a_cap * np.log(m_sw2 / mf)
    t_bo = t_fail + (m_f - mf) * c1 / Tb
    return t_bo, t_bo


def simulate_s1i_eo(g, kick_deg, veh, t_fail=NOMINAL, frac=ENGINES_OUT_FRAC, dt=0.1, t_kick=None, w_in=None,
                    grav="mu"):
    """Stage 1, inertial, with an engine-out at t_fail [s]. Mirrors Stage2Sim's simulate_s1i step for step;
    returns the same keys plus t_fail and frac."""
    derivs, rk4_step, ATM, Rp = g["derivs_s1i"], g["rk4_step"], g["ATM"], g["Rp"]
    T1, c1 = g["T1"], g["c1"]
    t_kick = g["T_KICK"] if t_kick is None else t_kick
    w_in = g["W_IN"] if w_in is None else w_in
    t_sw, t_bo = s1_event_times(g, veh, t_fail, frac)
    y, t = np.array([Rp, 0.0, 0.0, w_in * Rp, veh["m0_1"]]), 0.0
    rows = [(0.0, *y, 0.0, 0.0, np.pi / 2, np.pi / 2, 0.0)]

    def rec(t, y, vertical):
        rho, a = ATM(y[0] - Rp)
        vta = y[3] - w_in * y[0]; Va = np.hypot(y[2], vta)
        ga = np.arctan2(y[2], vta) if Va > 1e-9 else np.pi / 2
        th = np.pi / 2 if vertical else ga
        rows.append((t, *y, 0.5 * rho * Va**2, Va / a, th, ga, Va))

    bounds = sorted({t_kick, t_sw, t_bo} | ({t_fail} if t_fail < t_bo else set()))
    for t_end in bounds:
        vertical = t_end <= t_kick + 1e-9
        T_max = T1 if t_end <= t_fail + 1e-9 else frac * T1
        while t < t_end - 1e-9:
            dt_ = min(dt, t_end - t)
            y = rk4_step(derivs, y, dt_, T_max, c1, veh["a_cap"], vertical, True, w_in, grav); t += dt_
            if y[0] < Rp:
                raise RuntimeError(f"hit the ground (kick {kick_deg} deg, engine out at T+{t_fail:g} s)")
            rec(t, y, vertical)
        if abs(t_end - t_kick) < 1e-9:                  # instantaneous kick of the air-relative velocity
            vta = y[3] - w_in * y[0]; Va = np.hypot(y[2], vta); ga = np.radians(90.0 - kick_deg)
            y[2], y[3] = Va * np.sin(ga), Va * np.cos(ga) + w_in * y[0]
            rec(t, y, False)
    A = np.array(rows)
    return dict(t=A[:, 0], r=A[:, 1], phi=A[:, 2], vr=A[:, 3], vt=A[:, 4], m=A[:, 5], q=A[:, 6], mach=A[:, 7],
                theta=A[:, 8], v=A[:, 10], gam=np.degrees(A[:, 9]), h=A[:, 1] - Rp, x=A[:, 2] * Rp,
                v_i=np.hypot(A[:, 3], A[:, 4]), t_sw=t_sw, t_bo=t_bo, y=y.copy(), w_in=w_in,
                t_fail=t_fail, frac=frac)


@contextlib.contextmanager
def engine_out(g, t_fail, frac=ENGINES_OUT_FRAC):
    """Within the block, Stage2Sim's ascent() flies the engine-out stage 1 (name looked up at call time)."""
    orig = g["simulate_s1i"]
    g["simulate_s1i"] = lambda kick, veh, **kw: simulate_s1i_eo(g, kick, veh, t_fail, frac, **kw)
    try:
        yield
    finally:
        g["simulate_s1i"] = orig


def run(g, kick_deg, t_fail=NOMINAL, guess=None, frac=ENGINES_OUT_FRAC, veh=None):
    """One ascent with stage 2 re-optimised (Stage2Sim ascent). Returns its dict, or None if there is no orbit
    (ground impact, stage 2 out of propellant / below 60 km, or guidance not converged)."""
    guess = guess or (g["B"]["th0"], g["B"]["k"])
    with engine_out(g, t_fail, frac):
        try:
            return g["ascent"](kick_deg, veh=veh, guess=guess)
        except (RuntimeError, TypeError):       # TypeError: fly_s2 returned None after guidance "converged"
            return None


# Kick scan [deg]: Stage2Sim §9b best_scan covers 0.3-3.2 in 0.1 steps; engine-out optima can sit lower
# (T+20 reaches orbit only near 0.05 deg), so 0.02-0.28 is added in 0.02 steps.
KICK_GRID = np.unique(np.r_[np.arange(0.02, 0.29, 0.02), np.arange(0.3, 3.2 + 1e-9, 0.1)].round(3))


def best_kick(g, t_fail=NOMINAL, guess=None, frac=ENGINES_OUT_FRAC, veh=None, grid=KICK_GRID):
    """Kick [deg] that maximises the Δv available after insertion: scan ``grid`` with continuation guesses, then a
    bounded refine between the best point's neighbours (Stage2Sim §9b best_scan method; the optimum does not depend
    on C3, which only sets the TMI requirement). Returns (ascent dict, kick) or (None, None)."""
    from scipy.optimize import minimize_scalar
    g_ = guess or (g["B"]["th0"], g["B"]["k"])
    scan = []
    for i, kk in enumerate(grid):
        R = run(g, kk, t_fail, g_, frac, veh)
        if R is not None:
            g_ = (R["th0"], R["k"]); scan.append((R["dv_avail"], i, g_))
    if not scan:
        return None, None
    _, i0, g0 = max(scan)
    lo, hi = grid[max(i0 - 1, 0)], grid[min(i0 + 1, len(grid) - 1)]

    def f(kk):
        R = run(g, kk, t_fail, g0, frac, veh)
        return 1e4 if R is None else -R["dv_avail"]
    o = minimize_scalar(f, bounds=(lo, hi), method="bounded", options={"xatol": 2e-3})
    R = run(g, o.x, t_fail, g0, frac, veh)
    return R, (o.x if R is not None else None)


def summarize(g, R, kick, c3):
    """Plain-float summary of one ascent for tables (SI except where the key says otherwise). Max-q is taken over
    the whole stage-1 burn (Stage2Sim's max_q_index ignores descending flight, which engine-out cases can have)."""
    if R is None:
        return dict(orbit=False, kick_deg=kick)
    H = R["H"]; iq = 1 + int(np.argmax(H["q"][1:]))
    return dict(orbit=True, kick_deg=float(kick), t_bo_s=float(H["t"][-1]), meco_h_m=float(H["h"][-1]),
                meco_vi_ms=float(H["v_i"][-1]), meco_gam_air_deg=float(H["gam"][-1]),
                s2_ign_h_m=float(R["y0"][0] - g["Rp"]), maxq_Pa=float(H["q"][iq]), t_maxq_s=float(H["t"][iq]),
                s2_burn_s=float(R["t_burn"]), pitch_seco_deg=float(np.degrees(R["hist"][-1, 6])),
                dv_avail_ms=float(R["dv_avail"]), tmi_dv_ms=float(g["tmi_dv"](R["r_t"], c3)),
                th0_deg=float(R["th0"]), k_1e3_s=float(R["k"]))


# ---- parallel sweep (multiprocessing; workers load Stage2Sim once) ----
_G = None


def init_worker(nb_path):
    global _G
    import matplotlib
    matplotlib.use("Agg")          # worker processes never display
    _G = load_stage2sim(nb_path)


def job(spec):
    """One sweep point. spec: case, inc_deg, c3, t_fail, policy in {"nominal", "held", "foreknown"},
    kick_deg (used by "held"), guess (th0, k) or None. Returns spec merged with summarize()."""
    g = _G
    set_case(g, spec["inc_deg"])
    if spec["policy"] == "held":
        kick = spec["kick_deg"]
        R = run(g, kick, spec["t_fail"], spec.get("guess"))
    else:   # "nominal" (t_fail = inf) or "foreknown" (kick re-optimised knowing the failure time)
        R, kick = best_kick(g, spec["t_fail"], spec.get("guess"))
    return {**spec, **summarize(g, R, kick, spec["c3"])}
