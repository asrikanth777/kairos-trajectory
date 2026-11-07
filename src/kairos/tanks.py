"""Propellant-tank liquid head under axial acceleration, for tank pressure design.

Inputs:
* Charlie's tank tables (data/inputs/*_fluid_columns.csv): liquid column height h [m] and volume V [m^3] per tank
  vs time in *his* burn simulation. Only the V -> h geometry is used here, never his timeline.
* The baseline Stage2Sim histories (stage 1, stage-2 ascent, TMI), loaded with kairos.engine_out.load_stage2sim.

Per tank and time: propellant mass (stage propellant split by the stage's mixture ratio), V = m / rho,
h = h(V) from Charlie's table, axial load factor n = (T - D) / (m g0), liquid head n*h [m] and hydrostatic pressure
rho g0 n h [Pa] at the tank bottom. SI units throughout; kPa only where a name says so.

Assumptions (stated in the workbook): quasi-static axial head only (no slosh, lateral or dynamic loads); h is the
liquid height above the tank bottom/outlet; constant mixture ratio; no residuals, boil-off or feed-line head;
ullage pressure belongs to p_MEOP; coast and staging gaps excluded (n ~ 0, settling not modelled).
"""
from pathlib import Path

import numpy as np
import pandas as pd

TANKS = ("S1_CH4", "S1_LOX", "S2_CH4", "S2_LOX")
# kg/m^3, implied by Charlie's propellant masses / initial table volumes (verified by check_densities):
# S1 LOX 1123.0 vs S2 LOX 1122.9 — per-stage values so V round-trips through each stage's table.
RHO = {"S1_CH4": 447.4, "S1_LOX": 1123.0, "S2_CH4": 447.4, "S2_LOX": 1122.9}
CSV = {"S1": ("stage1_burn_fluid_columns.csv",),
       "S2": ("stage2_ascent_fluid_columns.csv", "stage2_tmi_fluid_columns.csv")}
COL = {"CH4": ("fuel_volume_m3", "fuel_column_height_m"), "LOX": ("oxidizer_volume_m3", "oxidizer_column_height_m")}


def load_tables(data_dir):
    """{tank: (V ascending [m^3], h ascending [m])}. Stage-2 ascent and TMI files are joined (the TMI file's first
    row repeats the ascent file's last row and is dropped after checking it matches). Raises if any table is not
    strictly monotonic, so that h(V) is single valued and increasing."""
    data_dir = Path(data_dir)
    out = {}
    for st, files in CSV.items():
        frames = [pd.read_csv(data_dir / f) for f in files]
        for a, b in zip(frames, frames[1:]):
            if not np.allclose(a.iloc[-1, 1:].values, b.iloc[0, 1:].values, rtol=0, atol=1e-12):
                raise ValueError(f"{st}: tables do not join ({files})")
        d = pd.concat([frames[0]] + [f.iloc[1:] for f in frames[1:]], ignore_index=True)
        for prop, (vc, hc) in COL.items():
            V, h = d[vc].to_numpy(float), d[hc].to_numpy(float)
            if not ((np.diff(V) < 0).all() and (np.diff(h) < 0).all()):
                raise ValueError(f"{st}_{prop}: V and h are not strictly decreasing in time")
            out[f"{st}_{prop}"] = (V[::-1].copy(), h[::-1].copy())
    return out


V_TOL_M3 = 1e-4   # m^3: table end points vs m/rho (Charlie's rounding is ~1e-5 m^3); same as check_densities


def h_of_V(table, V, tank="", tol_m3=V_TOL_M3):
    """Liquid height [m] by linear interpolation in the tank table; raises if V is more than tol_m3 outside the
    table (within it, V is clipped to the table end points)."""
    Vt, ht = table
    V = np.asarray(V, float)
    if np.any(V < Vt[0] - tol_m3) or np.any(V > Vt[-1] + tol_m3):
        raise ValueError(f"{tank}: V outside table [{Vt[0]:.6f}, {Vt[-1]:.6f}] m^3 "
                         f"(got {V.min():.6f}..{V.max():.6f})")
    return np.interp(np.clip(V, Vt[0], Vt[-1]), Vt, ht)


def stage_props(CH):
    """{tank: initial propellant mass [kg]} and {stage: mixture ratio O/F} from Charlie's sizing dict."""
    m0 = {"S1_CH4": CH["S1_LCH4"], "S1_LOX": CH["S1_LOX"], "S2_CH4": CH["S2_LCH4"], "S2_LOX": CH["S2_LOX"]}
    mr = {"S1": CH["S1_LOX"] / CH["S1_LCH4"], "S2": CH["S2_LOX"] / CH["S2_LCH4"]}
    return m0, mr


def check_densities(CH, tables, tol_m3=V_TOL_M3):
    """Initial volume m0/rho vs the table's full volume, per tank. Returns {tank: (implied rho, V error [m^3])};
    raises if any error exceeds tol_m3."""
    m0, _ = stage_props(CH)
    res = {}
    for k in TANKS:
        V_full = tables[k][0][-1]
        res[k] = (m0[k] / V_full, m0[k] / RHO[k] - V_full)
        if abs(res[k][1]) > tol_m3:
            raise ValueError(f"{k}: m0/rho = {m0[k]/RHO[k]:.6f} m^3 vs table {V_full:.6f} m^3")
    return res


def _resample(t, *ys, dt):
    """Values on t0, t0+dt, ..., plus the final time. Duplicate time stamps (the kick row) keep the last value."""
    t = np.asarray(t, float)
    keep = np.r_[np.diff(t) > 0, True]
    t = t[keep]
    grid = np.arange(t[0], t[-1], dt)
    grid = np.r_[grid, t[-1]] if t[-1] - grid[-1] > 1e-9 else grid
    return grid, [np.interp(grid, t, np.asarray(y, float)[keep]) for y in ys]


def rerun_baseline(g, dt):
    """Re-integrate the baseline (kick g["KICK"] held) with RK4 step dt [s] in all three burns, using Stage2Sim's own
    functions (no edits): stage 1 via kairos.engine_out.simulate_s1i_eo with no failure (identical algorithm to
    simulate_s1i), stage-2 guidance re-solved by ascent(dt=dt), TMI ignition re-solved by solve_tmi(dt=dt) and flown
    by fly_tmi(dt=dt). The coast and the 4 s staging coast keep Stage2Sim's steps (thrust off). Mirrors Stage2Sim §7.
    Returns dict(H, B, h_tmi, t_ign_s2, t_seco, t_tmi_ign, t_teco, y_end, margin_after_TMI_ms)."""
    from kairos import engine_out as eo
    orig = g["simulate_s1i"]
    g["simulate_s1i"] = lambda kick, veh, **kw: eo.simulate_s1i_eo(g, kick, veh, dt=dt)
    try:
        B = g["ascent"](g["KICK"], guess=(g["B"]["th0"], g["B"]["k"]), dt=dt)
    finally:
        g["simulate_s1i"] = orig
    H, veh, mu = B["H"], B["veh"], g["mu"]
    r_t, m_ins = B["r_t"], B["m_ins"]
    n_orb = np.sqrt(mu / r_t**3)
    phi_imp = np.radians(g["pad_to_burn_arc"](r_t))
    phi_ign, _ = g["solve_tmi"](r_t, m_ins, phi_imp, dt=dt)
    t_coast = (phi_ign - B["y"][1]) / n_orb
    y, t = B["y"].copy(), 0.0
    while t < t_coast - 1e-9:                                   # coast, thrust off (Stage2Sim: 1 s RK4 steps)
        dt_ = min(1.0, t_coast - t)
        y = g["rk4_t"](g["derivs_s2"], y, t, dt_, None, g["T2"], g["c2"], veh["a_cap"], mu, False); t += dt_
    t_tmi, y_end, h_tmi = g["fly_tmi"](y, dt=dt, record=True)
    t_ign_s2 = H["t"][-1] + g["T_STAGE"]
    t_seco = t_ign_s2 + B["t_burn"]
    margin = g["c2"] * np.log(y_end[4] / veh["mf_2"])
    return dict(H=H, B=B, h_tmi=h_tmi, t_ign_s2=t_ign_s2, t_seco=t_seco, t_tmi_ign=t_seco + t_coast,
                t_teco=t_seco + t_coast + t_tmi, y_end=y_end, margin_after_TMI_ms=margin)


def history(g, tables, dt=0.5, run=None):
    """DataFrame on a dt grid per burn (stage 1, stage-2 ascent, TMI) from a Stage2Sim namespace g loaded through
    TMI (stop_key="t_teco"). Columns: t_s (T+), phase, t_phase_s, n_axial, and per tank V_m3, h_m, nh_m, p_hydro_kPa.
    ``run``: optional dict with keys H, B, h_tmi, t_ign_s2, t_tmi_ign (e.g. from rerun_baseline) replacing g's."""
    if g["FAIR_M"] != 0:
        raise NotImplementedError("fairing mass in stage-2 mass history is not handled")
    run = run or {k: g[k] for k in ("H", "B", "h_tmi", "t_ign_s2", "t_tmi_ign")}
    H, B, h_tmi, veh, g0 = run["H"], run["B"], run["h_tmi"], run["B"]["veh"], g["g0"]
    m0, mr = stage_props(g["CH"])
    a_cap = veh["a_cap"]
    phases = []
    # stage 1: thrust along the air-relative velocity, drag axial; stage-2 tanks full
    D = H["q"] * g["S_REF"] * g["CD_FN"](H["mach"])
    T = np.minimum(g["T1"], a_cap * H["m"])
    tg, (m, n) = _resample(H["t"], H["m"], (T - D) / (H["m"] * g0), dt=dt)
    mp1 = np.maximum(m - veh["mf_1"], 0.0)
    phases.append(("S1 burn", tg, tg - tg[0], n,
                   {"S1": mp1, "S2": np.full_like(tg, m0["S2_CH4"] + m0["S2_LOX"])}))
    # stage-2 ascent and TMI: no drag term in Stage2Sim; stage-1 tanks gone
    for name, hist, t_start in (("S2 ascent", B["hist"], run["t_ign_s2"]), ("TMI", h_tmi, run["t_tmi_ign"])):
        mh = hist[:, 5]
        tg, (m, n) = _resample(hist[:, 0], mh, np.minimum(g["T2"], a_cap * mh) / (mh * g0), dt=dt)
        phases.append((name, t_start + tg, tg, n, {"S1": None, "S2": np.maximum(m - veh["mf_2"], 0.0)}))
    frames = []
    for name, t, tp, n, mp in phases:
        d = pd.DataFrame({"t_s": t, "phase": name, "t_phase_s": tp, "n_axial": n})
        for st in ("S1", "S2"):
            for prop in ("CH4", "LOX"):
                k = f"{st}_{prop}"
                if mp[st] is None:
                    d[[f"{k}_V_m3", f"{k}_h_m", f"{k}_nh_m", f"{k}_p_hydro_kPa"]] = np.nan
                    continue
                share = 1.0 / (1.0 + mr[st]) if prop == "CH4" else mr[st] / (1.0 + mr[st])
                V = mp[st] * share / RHO[k]
                h = h_of_V(tables[k], V, k)
                d[f"{k}_V_m3"], d[f"{k}_h_m"] = V, h
                d[f"{k}_nh_m"] = n * h
                d[f"{k}_p_hydro_kPa"] = RHO[k] * g0 * n * h / 1e3
        frames.append(d)
    return pd.concat(frames, ignore_index=True)


def peaks(df, g0=9.80665):
    """Per tank: max(n*h) [m], its time, phase, n and h there, and rho g0 max(n*h) [kPa]."""
    rows = []
    for k in TANKS:
        i = df[f"{k}_nh_m"].idxmax()
        r = df.loc[i]
        rows.append(dict(tank=k, rho_kg_m3=RHO[k], max_nh_m=r[f"{k}_nh_m"], t_s=r.t_s, phase=r.phase,
                         n_axial=r.n_axial, h_m=r[f"{k}_h_m"], V_m3=r[f"{k}_V_m3"],
                         p_hydro_max_kPa=RHO[k] * g0 * r[f"{k}_nh_m"] / 1e3))
    return pd.DataFrame(rows)
