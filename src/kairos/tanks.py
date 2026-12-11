"""Propellant-tank liquid head under axial acceleration, for tank pressure design.

Geometry (since 2026-12-09): the CDR sizing run's tanks, kairos.geometry.tables() (V-h built from the tank dimensions,
matching the CDR fluid-column tables), which hold the budget loads in both stages. load_tables reads Charlie's V-h
tables (data/inputs/*_fluid_columns.csv), kept for the regression tests; fit_tables/stretch_barrel lengthen a tank's
barrel when a load exceeds a table (used on Charlie's tables for the budget vehicle 2026-12-05 to 12-09; assumed).
A tank that holds more than it is loaded with is kept as is (larger ullage): the liquid height above the tank bottom
depends only on the volume below the liquid. Stage propellant is split between the tanks by the per-stage mixture
ratios (S1 3.6, S2 3.0: Charlie's and the CDR run's; the budget gives stage totals only)."""
from pathlib import Path

import numpy as np
import pandas as pd

TANKS = ("S1_CH4", "S1_LOX", "S2_CH4", "S2_LOX")
RHO = {"S1_CH4": 447.4, "S1_LOX": 1123.0, "S2_CH4": 447.4, "S2_LOX": 1122.9}
CSV = {"S1": ("stage1_burn_fluid_columns.csv",),
       "S2": ("stage2_ascent_fluid_columns.csv", "stage2_tmi_fluid_columns.csv")}
COL = {"CH4": ("fuel_volume_m3", "fuel_column_height_m"), "LOX": ("oxidizer_volume_m3", "oxidizer_column_height_m")}


def load_tables(data_dir):
    """{tank: (V ascending [m^3], h ascending [m])}. Stage-2 ascent and TMI files are joined (the TMI file's first row repeats the ascent file's last row and is dropped after checking it matches). Raises if any table is not strictly monotonic, so that h(V) is single valued and increasing."""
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


V_TOL_M3 = 1e-4


def h_of_V(table, V, tank="", tol_m3=V_TOL_M3):
    """Liquid height [m] by linear interpolation in the tank table; raises if V is more than tol_m3 outside the table (within it, V is clipped to the table end points)."""
    Vt, ht = table
    V = np.asarray(V, float)
    if np.any(V < Vt[0] - tol_m3) or np.any(V > Vt[-1] + tol_m3):
        raise ValueError(f"{tank}: V outside table [{Vt[0]:.6f}, {Vt[-1]:.6f}] m^3 "
                         f"(got {V.min():.6f}..{V.max():.6f})")
    return np.interp(np.clip(V, Vt[0], Vt[-1]), Vt, ht)


def tank_masses(veh, mr=None):
    """{tank: initial propellant mass [kg]} from the vehicle's stage propellant, split by mixture ratio mr
    {stage: O/F} (default: Charlie's per-stage ratios from sizing.CH, S1 3.6, S2 3.0)."""
    from kairos.sizing import CH
    mr = mr or stage_props(CH)[1]
    out = {}
    for st, mp in (("S1", veh.s1.prop_kg), ("S2", veh.s2.prop_kg)):
        out[f"{st}_CH4"] = mp / (1.0 + mr[st])
        out[f"{st}_LOX"] = mp * mr[st] / (1.0 + mr[st])
    return out


def barrel(table, rel_tol=1e-3):
    """(V_lo, V_hi, A [m^2]) of the constant-area (barrel) section of a V-h table: the longest run of table segments
    whose dV/dh is within rel_tol of the largest area in the table."""
    V, h = table
    A = np.diff(V) / np.diff(h)
    A_ref = np.median(A[A > (1 - rel_tol) * A.max()])
    ok = np.abs(A / A_ref - 1) < rel_tol
    best, start = (0, 0), None
    for i, o in enumerate(np.r_[ok, False]):
        if o and start is None:
            start = i
        elif not o and start is not None:
            best = max(best, (start, i), key=lambda b: b[1] - b[0])
            start = None
    i0, i1 = best
    if i1 - i0 < 2:
        raise ValueError("no barrel section found")
    seg = slice(i0, i1)
    return V[i0], V[i1], float(np.sum(np.diff(V)[seg]) / np.sum(np.diff(h)[seg]))


def stretch_barrel(table, dV_m3):
    """Table of the same tank with its barrel lengthened by dL = dV/A at the barrel's mid-volume (same diameter,
    domes unchanged). Returns ((V, h), dL [m])."""
    V, h = table
    V_lo, V_hi, A = barrel(table)
    V_s = 0.5 * (V_lo + V_hi)
    h_s = float(np.interp(V_s, V, h))
    dL = dV_m3 / A
    lo, hi = V < V_s, V > V_s
    V_new = np.r_[V[lo], V_s, V_s + dV_m3, V[hi] + dV_m3]
    h_new = np.r_[h[lo], h_s, h_s + dL, h[hi] + dL]
    return (V_new, h_new), dL


def fit_tables(tables, m0, tol_m3=V_TOL_M3):
    """Tables that hold the loads m0 {tank: kg}: a tank whose loaded volume m0/RHO exceeds the table's full volume
    by more than tol_m3 gets its barrel stretched by the difference (stretch_barrel); the others are kept. Returns
    (tables, info DataFrame: tank, V_table_m3, V_load_m3, dV_m3, barrel_area_m2, dL_m, h_full_m)."""
    out, rows = {}, []
    for k in TANKS:
        V_tab, V_load = tables[k][0][-1], m0[k] / RHO[k]
        dV, dL = V_load - V_tab, 0.0
        if dV > tol_m3:
            out[k], dL = stretch_barrel(tables[k], dV)
        else:
            out[k] = tables[k]
        A = barrel(tables[k])[2]
        rows.append(dict(tank=k, V_table_m3=V_tab, V_load_m3=V_load, dV_m3=dV, barrel_area_m2=A, dL_m=dL,
                         h_full_m=float(h_of_V(out[k], V_load, k))))
    return out, pd.DataFrame(rows).set_index("tank")


def stage_props(CH):
    """{tank: initial propellant mass [kg]} and {stage: mixture ratio O/F} from Charlie's sizing dict."""
    m0 = {"S1_CH4": CH["S1_LCH4"], "S1_LOX": CH["S1_LOX"], "S2_CH4": CH["S2_LCH4"], "S2_LOX": CH["S2_LOX"]}
    mr = {"S1": CH["S1_LOX"] / CH["S1_LCH4"], "S2": CH["S2_LOX"] / CH["S2_LCH4"]}
    return m0, mr


def check_densities(CH, tables, tol_m3=V_TOL_M3):
    """Initial volume m0/rho vs the table's full volume, per tank. Returns {tank: (implied rho, V error [m^3])}; raises if any error exceeds tol_m3."""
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


def rerun_baseline(F, dt):
    """Re-integrate the flight F (kairos.flight dict; kick F["KICK"] held) with RK4 step dt [s] in all three burns:
    stage 1 at step dt, stage-2 guidance re-solved at dt, TMI ignition re-solved and flown at dt. The coast and the
    staging coast keep their own steps (thrust off). Returns dict(H, B, h_tmi, t_ign_s2, t_seco, t_tmi_ign, t_teco,
    y_end, margin_after_TMI_ms, veh)."""
    from kairos import ascent, stage1, tmi_burn
    veh, mis, B0 = F["veh"], F["mis"], F["B"]
    H = stage1.fly(veh, mis, F["KICK"], dt=dt)
    B = ascent.fly(veh, mis, F["KICK"], guess=(B0["th0"], B0["k"]), dt=dt, H=H)
    mu = mis.earth.mu
    r_t, m_ins = B["r_t"], B["m_ins"]
    n_orb = np.sqrt(mu / r_t**3)
    phi_imp = np.radians(tmi_burn.pad_to_burn_arc(r_t, mis))
    phi_ign, _ = tmi_burn.solve_ignition(r_t, m_ins, phi_imp, veh, mis, dt=dt)
    t_coast = (phi_ign - B["y"][1]) / n_orb
    y = tmi_burn.coast(B["y"], t_coast, veh, mis)
    t_tmi, y_end, h_tmi = tmi_burn.fly(y, veh, mis, dt=dt, record=True)
    t_ign_s2 = H["t"][-1] + mis.t_stage_s
    t_seco = t_ign_s2 + B["t_burn"]
    margin = veh.s2.engine.c_ms * np.log(y_end[4] / veh.mf_2)
    return dict(H=H, B=B, h_tmi=h_tmi, t_ign_s2=t_ign_s2, t_seco=t_seco, t_tmi_ign=t_seco + t_coast,
                t_teco=t_seco + t_coast + t_tmi, y_end=y_end, margin_after_TMI_ms=margin, veh=veh)


def history(F, tables, dt=0.5, run=None, mr=None):
    """DataFrame on a dt grid per burn (stage 1, stage-2 ascent, TMI) from a flight dict F (kairos.flight.fly /
    baseline). Columns: t_s (T+), phase, t_phase_s, n_axial, and per tank V_m3, h_m, nh_m, p_hydro_kPa. ``run``:
    optional dict with keys H, B, h_tmi, t_ign_s2, t_tmi_ign (e.g. from rerun_baseline) replacing F's. Tank loads
    from the vehicle (tank_masses(veh, mr)); a fairing still on is subtracted from the stage-2 mass before the split.
    tables must hold the loads (fit_tables)."""
    from kairos.constants import G0 as g0
    from kairos.sizing import CH
    veh = F["veh"]
    run = run or {k: F[k] for k in ("H", "B", "h_tmi", "t_ign_s2", "t_tmi_ign")}
    H, B, h_tmi = run["H"], run["B"], run["h_tmi"]
    mr = mr or stage_props(CH)[1]
    m0 = tank_masses(veh, mr)
    has_fairing = veh.fairing_kg > 0 and veh.fairing_jettison_s is not None
    a_cap, T1, T2 = veh.a_cap, veh.s1.engine.thrust_N, veh.s2.engine.thrust_N
    phases = []
    D = H["q"] * veh.aero.s_ref * veh.aero.cd(H["mach"])
    from kairos.stage1 import thrust_history
    T = thrust_history(H, veh, F["mis"])        # flown thrust (max-q throttle included)
    tg, (m, n) = _resample(H["t"], H["m"], (T - D) / (H["m"] * g0), dt=dt)
    mp1 = np.maximum(m - veh.mf_1, 0.0)
    phases.append(("S1 burn", tg, tg - tg[0], n,
                   {"S1": mp1, "S2": np.full_like(tg, m0["S2_CH4"] + m0["S2_LOX"])}))
    for name, hist, t_start in (("S2 ascent", B["hist"], run["t_ign_s2"]), ("TMI", h_tmi, run["t_tmi_ign"])):
        mh = hist[:, 5]
        fair = veh.fairing_kg * (hist[:, 0] < veh.fairing_jettison_s) if (has_fairing and name == "S2 ascent") else 0.0
        tg, (mp2, n) = _resample(hist[:, 0], mh - veh.mf_2 - fair, np.maximum(np.minimum(T2, a_cap * mh), veh.s2.engine.min_throttle * T2) / (mh * g0), dt=dt)
        phases.append((name, t_start + tg, tg, n, {"S1": None, "S2": np.maximum(mp2, 0.0)}))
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
