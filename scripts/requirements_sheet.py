"""Revised copy of the trajectory / GNC requirements sheet on the 2026-12-10 baseline, numbers from the code and results/.

    python scripts/requirements_sheet.py

Reads data/inputs/Trajectory_GNC_Requirements_1.xlsx (never written), applies the row edits below, appends the new
rows and saves results/Trajectory_GNC_Requirements_<date>.xlsx. Every changed cell is filled pale yellow, and a
"Changes" sheet lists old text, new text and the reason for each change, plus the open decisions.

Rules (Adi, 2026-12-11):
- Requirement statements carry the current values (Adi, 2026-12-11: "move the requirements to all our values"):
  decided limits, and analysis values from the 12-10 baseline where a [TBD] or an old number stood. Rows with no
  value from our analysis stay [TBD].
- Owners and dispositions of existing rows are not changed (no reassignment). New rows: disposition "Add".
- Where the value is the simulation's working value (not a sourced limit), the notes say so.

Sources: kairos.flight.baseline() (12-10 vehicle: team mass budget, CDR geometry, propellant effects, 35 kPa throttle,
reserve 0), results/AE443_LaunchPeriod_daily, _Payload_vs_C3, _Fairing_summary, _MissedPass, _DispersionsPO_summary,
_Sensitivity_tornado, _EngineOut_boundary, _EngineOut_sweep_q300, _S1Footprint_summary, _PP_allocation, _PP_longterm_post,
_Lifetime, newbasis_2026-12-10/maxqalpha_cases.csv, and the stored outputs of notebooks/AE443_GimbalTrim.ipynb.
"""
import json
import re
import sys
from copy import copy
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from kairos import flight, losses  # noqa: E402
from kairos.ascent import tmi_dv  # noqa: E402
from kairos.pad import PAD_LAT_GC, PAD_NAME  # noqa: E402
from kairos.sizing import BUDGET  # noqa: E402

SRC = ROOT / "data" / "inputs" / "Trajectory_GNC_Requirements_1.xlsx"
RES = ROOT / "results"
TODAY = date.today().isoformat()
OUT = RES / f"Trajectory_GNC_Requirements_{TODAY}.xlsx"
COL = dict(req="C", ver="F", src="G", owner="I", notes="J")
FILL = PatternFill("solid", fgColor="FFF2B3")
MINUS = re.compile(r"(?<![\w.])-(?=\d)")   # ASCII hyphen before a number -> minus sign
BASIS = "12-10 baseline"


def mmss(t_s):
    m, s = divmod(round(t_s), 60)
    return f"{m}:{s:02d}"


def sci(x, d=1):
    """1e-05 -> '1×10⁻⁵' (d significant digits)."""
    m, e = f"{x:.{d - 1}e}".split("e")
    return f"{m}×10{str(int(e)).translate(str.maketrans('-0123456789', '⁻⁰¹²³⁴⁵⁶⁷⁸⁹'))}"


def gather():
    """Every number the edits quote, in display units."""
    F = flight.baseline()
    B, H, veh, mis = F["B"], F["H"], F["veh"], F["mis"]
    bud = losses.budget(F)
    v = dict(pad=PAD_NAME, lat_gc=PAD_LAT_GC, rate=F["KICK"], t_kick=mis.t_kick_s, t_po_trig=H["t_po_trig"],
             t_po_end=H["t_po_end"], q_po_kPa=mis.pitchover.end_q_Pa / 1e3, blend=mis.pitchover.blend_s,
             alpha_max=float(np.abs(H["alpha_deg"]).max()), qa_max=float(np.abs(H["qalpha_kPa_deg"]).max()),
             q_lim=mis.q_limit_Pa / 1e3, thr_floor=mis.throttle_min, allow=mis.loss_allow_ms,
             sig3=mis.disp_3sigma_ms, glow=BUDGET["GLOW"])
    i = int(np.argmax(H["q"]))
    v.update(maxq=H["q"][i] / 1e3, h_maxq=H["h"][i] / 1e3, M_maxq=H["mach"][i])
    ev = pd.read_csv(RES / "AE443_Nominal_events.csv").dropna(subset=["t_s"]).set_index("event")
    v["t_maxq"] = ev.loc["max q", "t_s"]
    v.update(t_meco=H["t"][-1], h_meco=H["h"][-1] / 1e3, t_ign2=F["t_ign_s2"], t_jett=F["t_jett"],
             h_jett=F["h_jett"], coast=F["t_coast"] / 60, t_teco=F["t_teco"], t_tmi_ign=F["t_tmi_ign"], m_teco=F["y_end"][4])
    # stage-1 throttle along the flown trajectory (mass flow / rated mass flow), and peak axial accelerations
    thr = -np.gradient(H["m"], H["t"]) * veh.s1.engine.c_ms / veh.s1.engine.thrust_N
    win = (H["t"] > 20) & (H["t"] < H["t"][-1] - 5)
    v["thr1_min"] = float(thr[win].min())
    tt = H["t"][win][thr[win] < 0.995]
    v["thr1_t0"], v["thr1_t1"] = float(tt.min()), float(tt.max())
    T = pd.read_csv(RES / "AE443_Nominal_trajectory.csv")
    T1 = T[T.phase == "stage 1"]
    v["h_maxq_ev"] = float(np.interp(v["t_maxq"], T1.t_s, T1.alt_km))
    v["M_maxq_ev"] = float(np.interp(v["t_maxq"], T1.t_s, T1.mach))
    v["g_s1"] = float(T[T.phase == "stage 1"].axial_load_g.max())
    v["g_s2"] = float(T[T.phase != "stage 1"].axial_load_g.max())
    T2 = veh.s2.engine.thrust_N
    v.update(T2_kN=T2 / 1e3, throttle_teco=veh.a_cap * F["y_end"][4] / T2, s2_floor=veh.s2.engine.min_throttle)
    v["m_floor"] = v["s2_floor"] * T2 / veh.a_cap
    v["m_bo2"] = veh.mf_2
    v.update(mrg=F["mrg"], mrg_allow=F["mrg_allow"], mrg_3s=F["mrg_3s"], left_kg=bud["left_kg"])
    v.update(g=bud["gravity"], d=bud["drag"], s=bud["steering"], yaw=bud["yaw"], v_rot=bud["v_rot"],
             loss_model=bud["gravity"] + bud["drag"] + bud["steering"] + bud["yaw"], fb=bud["loss_fb"])
    v["tmi_11"], v["tmi_843"] = tmi_dv(B["r_t"], 11.0, mis.earth.mu), tmi_dv(B["r_t"], mis.c3_km2s2, mis.earth.mu)
    v["th2_0"], v["th2_1"] = np.degrees(B["hist"][0, 6]), np.degrees(B["hist"][-1, 6])
    v.update(tmi_accuracy(F, sigma_ms=1.0))

    d = pd.read_csv(RES / "AE443_LaunchPeriod_daily.csv")
    p = d[d.in_period]
    first, last = p.iloc[0], p.iloc[-1]
    v.update(n_days=len(p), d0=first.date, d1=last.date, az0=first.azimuth_deg, faz0=first.flight_azimuth_deg,
             rla0=first.RLA_deg, dla0=first.DLA_deg, c3_0=first.C3_km2s2, c3_1=last.C3_km2s2,
             edt0=first.launch_EDT, edt1=last.launch_EDT, first_E=p[p["pass"] == "E"].date.min(),
             win_min=p.window_min.min(), win_max=p.window_min.max(), coast_min=p.coast_min.min(),
             coast_max=p.coast_min.max(), coast_min_day=p.loc[p.coast_min.idxmin(), "date"])
    w, b = p.loc[p.margin_beyond_TMI_ms.idxmin()], p.loc[p.margin_beyond_TMI_ms.idxmax()]
    v.update(worst_day=w.date, best_day=b.date, worst=w.margin_beyond_TMI_ms, best=b.margin_beyond_TMI_ms)
    fl = pd.read_csv(RES / "AE443_LaunchPeriod_flown_days.csv")          # named days flown (scripts/flown_days.py)
    fw, fb = fl.loc[fl.margin_flown_ms.idxmin()], fl.loc[fl.margin_flown_ms.idxmax()]
    v.update(worst_day=fw.date, best_day=fb.date, worst=fw.margin_flown_ms, best=fb.margin_flown_ms)
    nxt = d[d.date > last.date].iloc[0]
    v["c3_next"], v["d_next"] = nxt.C3_km2s2, nxt.date

    pc = pd.read_csv(RES / "AE443_Payload_vs_C3.csv").set_index("C3_km2s2")
    v["c3_11"] = tuple(pc.loc[11.0, ["margin_after_TMI_ms", "beyond_allowance_ms", "beyond_allowance_3sigma_ms"]])
    fa = pd.read_csv(RES / "AE443_Fairing_summary.csv").set_index("case")
    v["fair_slope"], v["qfm_max"] = fa.slope_ms_per_100kg.iloc[0], fa.max_qfm_at_jettison_Wm2.max()

    q = pd.read_csv(RES / "newbasis_2026-12-10" / "maxqalpha_cases.csv")
    q = q[q.day == "Apr 6"]
    e = q[(q.case == "envelope") & (q.direction == "headwind") & (q.pct == 95)].iloc[0]
    v.update(wind_qa=e.qa_kPa_deg, wind_h=e.h_km, wind_maxq=e.maxq_kPa, wind_t=e.t_s, wind_alpha=e.alpha_deg,
             wind_mach=e.mach)
    e99 = q[(q.case == "envelope") & (q.direction == "headwind") & (q.pct == 99)].iloc[0]
    v["wind_qa99"] = e99.qa_kPa_deg

    lt = pd.read_csv(RES / "AE443_Lifetime.csv")
    lt = lt[lt.model.str.startswith("MSIS")]
    rng = lambda att, h: tuple(lt[(lt.attitude == att) & (lt.h0_km == h)].lifetime_d.agg(["min", "max"]))  # noqa
    v.update(lt_tum250=rng("tumbling", 250), lt_tum200=rng("tumbling", 200), f107=(lt.f107_sfu.min(), lt.f107_sfu.max()))

    mp = pd.read_csv(RES / "AE443_MissedPass.csv")
    v["mp_days"] = mp.date.nunique()
    opt, edge = mp[mp.case == "optimal"], mp[mp.case != "optimal"]
    for tag, x in (("opt", opt), ("edge", edge)):
        gx = x.groupby("N").coast_min
        v[f"mp_{tag}_c0"] = (gx.min()[0], gx.max()[0])
        v[f"mp_{tag}_c2"] = gx.max()[2]
        v[f"mp_{tag}_after"] = x[x.N <= 2].margin_beyond_TMI_ms.min()
        v[f"mp_{tag}_cost"] = x[x.N <= 2].d_tmi_vs_N0_ms.max()
    v["mp_boiloff"] = mp[mp.N <= 2].breakeven_boiloff_kg.min()

    mc = pd.read_csv(RES / "AE443_DispersionsPO_summary.csv")
    r = mc[(mc["mode"] == "reopt") & (mc.k_sigma == 3)].set_index("case")
    fx = mc[(mc["mode"] == "fixed") & (mc.k_sigma == 3)].set_index("case")
    v.update(mc_sd=r.loc["Apr 6", "sd"], mc_n_re=int(r.loc["Apr 6", "n"]), mc_n_fx=int(fx.loc["Apr 6", "n"]),
             mc_noorbit=fx.loc["Apr 6", "no_orbit"] / fx.loc["Apr 6", "n"] * 100,
             mc_lo6=r.loc["Apr 6", "mean"] - 3 * r.loc["Apr 6", "sd"],
             mc_lo28=r.loc["Apr 28", "mean"] - 3 * r.loc["Apr 28", "sd"])
    s = pd.read_csv(RES / "AE443_DispersionsPO_samples.csv")
    s = s[(s["mode"] == "fixed") & (s.k_sigma == 3)]
    no, ok = s[s.margin_after_TMI_ms.isna()], s[s.margin_after_TMI_ms.notna()]
    v["cliff_first"], v["cliff_all"] = no.thr1.max() * 100, ok.thr1.min() * 100
    v["mc_below_allow"] = {c: 100 * ((g.margin_after_TMI_ms < v["allow"]) | g.margin_after_TMI_ms.isna()).mean()
                           for c, g in s.groupby("case")}

    t = pd.read_csv(RES / "AE443_Sensitivity_tornado.csv")
    adv = np.minimum(t.adverse_ms, t.favourable_ms).clip(upper=0)
    v["rss"] = float(np.sqrt((adv ** 2).sum()))
    v["maxq_s1p5"] = float(t[t.input.str.startswith("Stage-1 thrust")].maxq_favourable_kPa.iloc[0])

    eb = pd.read_csv(RES / "AE443_EngineOut_boundary.csv")
    eb = eb[eb.criterion.str.startswith("beyond allowance")].set_index("day")
    v["eo"] = {dd: (row.latest_fatal_estimate_s, row.max_gimbal_deg) for dd, row in eb.iterrows()}
    v["eo_worst_day"] = eb.latest_fatal_estimate_s.idxmax()
    v["eo_gimbal_max"] = eb.max_gimbal_deg.max()
    sw = pd.read_csv(RES / "AE443_EngineOut_sweep_q300.csv")
    v["eo_sweep"] = sw

    nb = json.loads((ROOT / "notebooks" / "AE443_GimbalTrim.ipynb").read_text(encoding="utf-8"))
    txt = "\n".join("".join(o.get("text", [])) for c in nb["cells"] if c["cell_type"] == "code" for o in c.get("outputs", []))
    v["qa_trim_nom"] = float(re.search(r"nominal \(3 engines\) : allowable q·α (\d+)", txt).group(1))
    v["qa_trim_eo"] = float(re.search(r"one engine out\s*: allowable q·α (\d+)", txt).group(1))
    v.update(probabilistic())
    return v


TARGET_PCT = 99.865


def probabilistic():
    """Probabilistic results of 2026-12-12/13 (policy (a), MGA, TMI accuracy, O/F allocation, winds/density)."""
    p = {}
    mga = pd.read_csv(RES / "AE443_S1Policy_MGA.csv")
    mga = mga[(mga.policy == "est") & np.isclose(mga.sigma_est_pct, 0.25)]
    flown = mga[mga.scenario == "none (as flown)"].set_index("case")
    full = mga[mga.scenario == "MGA booked, no fairing MGA"].set_index("case")
    p["pa_c2"] = flown.p_C2.to_dict()                       # tail model, per day
    p["pa_c2_worst"], p["pa_c2_worst_day"] = flown.p_C2.max(), flown.p_C2.idxmax()
    p["pa_c1_mga_worst"] = full.p_C1.max()
    p["pa_c2_mga_worst"] = full.p_C2.max()
    p["pa_mga_share"] = 100 * flown.booked_fraction_affordable.min()
    p["pa_mga_shift"] = -full.shift_ms.iloc[0]
    p["est_sig_allowed"] = flown.est_sigma_allowed_pct.min()
    fs = pd.read_csv(RES / "AE443_MRFlown_summary.csv").set_index("case")
    p["fl_n"] = int(fs.n.min())
    p["fl_sig_mr"] = float(fs.sigma_mr_pct.iloc[0])
    p["fl_c2"] = {c: int(r.C2_failures) for c, r in fs.iterrows()}
    p["fl_c2_pred"] = {c: float(r.C2_p_scan_ownbase * r.n) for c, r in fs.iterrows()}
    p["fl_base_fail"] = {}
    p["fl_base_min"] = {}
    for c in fs.index:
        b = pd.read_csv(RES / f"AE443_MRFlown_{c.replace(' ', '').replace('Apr6', 'Apr06')}_samples.csv").margin_base_est_ms
        p["fl_base_fail"][c], p["fl_base_min"][c] = int((b < 100.0).sum()), float(b.min())
    a = pd.read_csv(RES / "AE443_MR_allowable.csv").set_index(["case", "config"])
    p["mr_s2"] = a.loc[("Apr 26", "S2 engine + loading"), "sigma_allow_C2_pct"]
    p["mr_all"] = a.loc[("Apr 26", "all four"), "sigma_allow_C2_pct"]
    p["mr_s2_c1mga"] = a.loc[("Apr 26", "S2 engine + loading"), "sigma_allow_C1_mga_pct"]
    p["mr_s1"] = a.loc[("Apr 26", "S1 engine + loading"), "sigma_allow_C2_pct"]
    bz = pd.read_csv(RES / "AE443_MR_bias_allowable.csv").set_index(["case", "config", "criterion"])
    r = bz.loc[("Apr 26", "S2 engine + loading", "C2")]
    p["mr_s2_bias"], p["mr_s2_bias_b"], p["mr_s2_bias_cost"] = (r.sigma_allow_bias_pct, r.b2_at_allow_pct,
                                                                 r.nominal_cost_at_allow_ms)
    cu = pd.read_csv(RES / "AE443_MR_curves.csv")
    cu = cu[(cu.case == "Apr 26") & (cu.dU_kg > 0)]
    p["mr_dm_s2"] = float(cu[cu.stage == 2].dmargin_per_kg.iloc[0])
    p["mr_dm_s1"] = float(cu[cu.stage == 1].dmargin_per_kg.iloc[0])
    tr = pd.read_csv(RES / "AE443_TMI_relaxed.csv")
    tr = tr[tr.sizing.str.startswith("proposed relaxed")]
    p["tmi_tol_c3"], p["tmi_tol_dir"] = float(tr.tol_C3_km2s2.iloc[0]), float(tr.tol_dir_deg.iloc[0])
    p["tmi_p_within"] = 100 * float(tr.p_within_proposed.min())
    p["tmi_p_margin_edge"] = float(tr.p_margin_fail_fullMGA.max())
    wd = pd.read_csv(RES / "AE443_WindDensity_cases.csv")
    wd = wd[wd.day == "Apr 26"]
    p["wd_head99"] = float(wd[(wd.group == "wind") & (wd.case == "envelope") & (wd.direction == "headwind")
                              & (wd.pct == 99)].dmargin_ms.iloc[0])
    dd = wd[wd.group == "density"]
    p["wd_dens_per_pct"] = float(np.polyfit(dd.density_frac * 100, dd.dmargin_ms, 1)[0])
    p["wd_bound"] = float(wd[wd.group == "wind + density"].dmargin_ms.min())
    return p


def tmi_accuracy(F, sigma_ms):
    """3-sigma C3 [km²/s²] and outgoing-asymptote direction [deg] errors for an injection velocity error of sigma_ms
    (1 sigma per axis: radial, along-track, cross-track) at the TECO state, two-body hyperbola, RSS of the axes."""
    y, mu = F["y_end"], F["mis"].earth.mu
    r, v0 = np.array([y[0], 0.0, 0.0]), np.array([y[2], y[3], 0.0])

    def asym(v):
        h = np.cross(r, v)
        e = np.cross(v, h) / mu - r / np.linalg.norm(r)
        P = e / np.linalg.norm(e)
        nu = np.arccos(-1 / np.linalg.norm(e))
        S = np.cos(nu) * P + np.sin(nu) * np.cross(h / np.linalg.norm(h), P)
        return S, (v @ v - 2 * mu / np.linalg.norm(r)) / 1e6
    S0, c0 = asym(v0)
    dc, da = [], []
    for k in range(3):
        S, c = asym(v0 + sigma_ms * np.eye(3)[k])
        dc.append(c - c0)
        da.append(np.degrees(np.arccos(np.clip(S @ S0, -1, 1))))
    return dict(tmi_sig=sigma_ms, tmi_c3_3s=3 * float(np.hypot.reduce(dc)), tmi_dir_3s=3 * float(np.hypot.reduce(da)),
                tmi_c3_along=dc[1], tmi_dir_along=da[1])


def sweep_text(sw):
    """'T+10 −148, T+20 −20, …' margin after TMI per failure time from the Apr 26 q·α ≤ 300 sweep."""
    cols = [c for c in sw.columns if "margin" in c.lower()]
    tcol = [c for c in sw.columns if c.lower().startswith("t_fail") or c.lower() == "t_fail_s"][0]
    m = sw.dropna(subset=[cols[0]]).sort_values(tcol)
    return ", ".join(f"T+{r[tcol]:g} {r[cols[0]]:+.0f}" for _, r in m.iterrows())


def edits(v):
    """{requirement ID: {column key: new text}} and one reason per ID."""
    E, R = {}, {}
    A = f"{v['allow']:.0f}"
    trip = lambda a, b, c: f"+{a:.0f} / +{b:.0f} / +{c:.0f} m/s"  # noqa: E731
    TRIP = f"after TMI / beyond the {A} m/s allowance / beyond the allowance + 3σ ({v['sig3']:.0f} m/s)"

    E["TRAJ-T0-002"] = dict(ver=f"Verified through TRAJ-TMI-002 and GNC-009 (timeline ends at TECO T+{mmss(v['t_teco'])}, "
                                f"then separation).")
    R["TRAJ-T0-002"] = f"TECO time on the {BASIS}."

    E["TRAJ-MSN-002"] = dict(notes="RFP says 2034 opportunity (LV-001) and 2034 first launch (LV-026); 2033 departure season "
                                   "accepted by the instructor (Adi, confirmed 2026-12-12). Flag the schedule impact "
                                   "to the LV-026 owner.")
    R["TRAJ-MSN-002"] = "Instructor agreement on the 2033 season confirmed (Adi 2026-12-12)."

    E["TRAJ-MSN-003"] = dict(notes=f"RLA {v['rla0']:.1f}° vs handbook 271° (≈ 4 min launch time per degree): check "
                                   f"handbook frame.")
    R["TRAJ-MSN-003"] = "RLA from the current daily CSV."

    c = v["c3_11"]
    E["TRAJ-MSN-004"] = dict(
        ver=f"Full ascent + finite TMI at C3 11 on the 6 April geometry (i = 54.6°), {BASIS} "
            f"(results/AE443_Payload_vs_C3.csv): {trip(*c)} ({TRIP}).",
        notes=f"Covers Traj-009. The launch period itself reaches C3 {v['c3_1']:.2f} ({v['d1']}); C3 11 is the sizing "
              f"point of the RFP band. Fairing mass costs {v['fair_slope']:+.1f} m/s per 100 kg.")
    R["TRAJ-MSN-004"] = f"Re-run on the {BASIS} (reserve removed, allowance mandatory)."

    E["TRAJ-MSN-005"] = dict(
        ver=f"Launch time of day for every day of the period (AE443_LaunchPeriod, pad {v['pad']}): one NE opportunity "
            f"per day until {v['first_E']}, due east (90°) from {v['first_E']}; SE azimuths exceed the range limit.",
        notes=f"Period opens on the baseline date: {v['edt0']} EDT on {v['d0']}; {v['edt1']} EDT on {v['d1']}. "
              f"Covers Traj-005 (backup dates).")
    R["TRAJ-MSN-005"] = "Launch times from the current daily CSV."

    E["TRAJ-MSN-006"] = dict(
        req=f"The daily launch window shall be at least {v['win_min']:.0f} min long.",
        ver=f"Daily window for every day of the period (AE443_LaunchPeriod, {BASIS}): {v['win_min']:.0f}–"
            f"{v['win_max']:.0f} min.",
        notes=f"Value = shortest computed daily window over the period, with the 10 m/s margin budget "
              f"(AE443_LaunchPeriod).")
    R["TRAJ-MSN-006"] = "[TBD] set to the current analysis value (Adi 2026-12-11)."

    E["TRAJ-MSN-007"] = dict(
        req=f"The launch vehicle shall maintain a performance margin after TMI of at least the {A} m/s unmodelled-loss "
            f"allowance for every launch date in the launch period.",
        ver=f"Daily margin for every day of the launch period (AE443_LaunchPeriod, {BASIS}; named days flown, "
            f"results/AE443_LaunchPeriod_flown_days.csv): worst day "
            f"{v['worst_day']}, +{v['worst']:.0f} m/s after TMI (+{v['worst'] - v['allow']:.0f} beyond the allowance); "
            f"best {v['best_day']}, +{v['best']:.0f}.",
        notes=f"All {v['n_days']} days keep the allowance. The 250 m/s Δv reserve was removed on 2026-12-10 (propellant "
              f"effects modelled on the vehicle instead); the allowance is mandatory in every case.")
    R["TRAJ-MSN-007"] = "Decision 2026-12-10: reserve removed, 100 m/s allowance mandatory in every case."

    E["TRAJ-ASC-001"] = dict(
        req=f"The vehicle shall launch from KSC {v['pad']} on a launch azimuth within the Eastern Range limits of 37° "
            f"to 114°.",
        ver=f"Launch azimuth sin β = cos i / cos φ (Lecture 6 slide 24), φ = {v['lat_gc']:.3f}° geocentric "
            f"(kairos.pad), for each launch-period date (AE443_LaunchPeriod): {v['az0']:.1f}° ({v['d0']}, baseline) "
            f"to 90° ({v['d1']}); flight azimuth over the ground {v['faz0']:.1f}° to 90°.",
        notes="Pad LC-48 is ground operations' decision (2026-11-24, docs/pad_lc48_2026-11-24.md). Limits are from "
              "secondary sources (114° vs 112°): get the 45th SW primary document. The period opens with a 1.5° hold "
              "above the 37° limit; Apr 1–5 conditional on a range ruling.")
    R["TRAJ-ASC-001"] = "Pad changed LC-39A → LC-48 (decision 2026-11-24)."

    E["TRAJ-ASC-002"] = dict(
        ver=f"Throttle law T = min(T_max, 6 g·m) in the trajectory simulation (flight.baseline, {BASIS}): stage 1 "
            f"peaks at {v['g_s1']:.2f} g at burnout (never reaches the cap); stage 2 held at {v['g_s2']:.2f} g in the "
            f"TMI burn.")
    R["TRAJ-ASC-002"] = f"Peak accelerations on the {BASIS}."

    E["TRAJ-ASC-003"] = dict(
        req=f"The upper-stage engine shall throttle to {v['throttle_teco']:.3f} of rated thrust or lower at TMI cutoff "
            f"to hold the thrust-acceleration cap.",
        ver=f"Required throttle from TECO mass {v['m_teco']:,.0f} kg and T = {v['T2_kN']:.0f} kN (flight.baseline). "
            f"Archimedes minimum throttle {v['s2_floor']:.2f} (vehicle.S2_MIN_THROTTLE, CDR configuration): margin "
            f"{v['throttle_teco'] - v['s2_floor']:.3f}.",
        notes=f"The {v['s2_floor']:.2f} floor holds 6 g down to {v['m_floor']:,.0f} kg of stage-2 mass, below the "
              f"{v['m_bo2']:,.0f} kg stage-2 burnout mass, so the floor never binds.")
    R["TRAJ-ASC-003"] = f"Derived allocation to Propulsion re-derived on the {BASIS} (was 0.788)."

    E["TRAJ-ASC-004"] = dict(
        req=f"The ascent shall consist of a vertical rise to T+{v['t_kick']:.0f} s, a constant-rate pitch-over until "
            f"dynamic pressure reaches 150 psf ({v['q_po_kPa']:.2f} kPa), a {v['blend']:.0f} s blend to zero angle of "
            f"attack, and a zero-angle-of-attack gravity turn to stage-1 burnout.",
        ver=f"Ares I pitch-over sequence (docs/pitchover_2026-11-24.md); rate chosen to maximise TMI margin "
            f"(kairos.ascent): {v['rate']:.3f} °/s on the {BASIS}, T+{v['t_kick']:.0f} → {v['t_po_trig']:.1f} s, "
            f"gravity turn from T+{v['t_po_end']:.1f} s; peak α {v['alpha_max']:.1f}°, q·α {v['qa_max']:.1f} kPa·deg.",
        notes="Replaces the instantaneous 1.36° kick (decision 2026-11-24).")
    R["TRAJ-ASC-004"] = "Ascent sequence decision 2026-11-24 (finite pitch-over)."

    E["TRAJ-ASC-005"] = dict(
        req=f"Maximum dynamic pressure during ascent shall not exceed {v['q_lim']:.0f} kPa.",
        ver=f"US76 atmosphere, C_D(Mach) table; stage-1 throttle holds q at {v['q_lim']:.0f} kPa (flight.baseline, "
            f"{BASIS}): max q {v['maxq']:.1f} kPa, held T+{v['thr1_t0']:.0f}–{v['thr1_t1']:.0f} s, ending at "
            f"T+{v['t_maxq']:.1f} s ({v['h_maxq_ev']:.1f} km, Mach {v['M_maxq_ev']:.2f}). See TRAJ-ASC-008 for the throttle.",
        notes=f"35 kPa set 2026-12-10; accepted by structures. Windless value: max q rises to {v['wind_maxq']:.1f} kPa "
              f"in the 95 % KSC design wind with the open-loop throttle schedule (TRAJ-ASC-006) and to "
              f"{v['maxq_s1p5']:.1f} kPa at +5 % stage-1 thrust.")
    R["TRAJ-ASC-005"] = "Limit set 2026-12-10 (35 kPa stage-1 max-q throttle, structures accepted)."

    E["TRAJ-ASC-006"] = dict(
        req="The ascent shall accommodate the KSC design wind profile at max-q with q·α not exceeding 550 kPa·deg "
            "[TBR].",
        ver=f"Stage 1 re-flown through the KSC design winds (NASA/TM-2008-215633; kairos.wind, in-plane, point mass, "
            f"open-loop steering and throttle, no load relief; {BASIS}, results/newbasis_2026-12-10/maxqalpha_cases.csv): "
            f"95 % headwind + gust {v['wind_qa']:.0f} kPa·deg at T+{v['wind_t']:.1f} s ({v['wind_h']:.1f} km, "
            f"α {v['wind_alpha']:.1f}°, Mach {v['wind_mach']:.2f}); 99 % {v['wind_qa99']:.0f} kPa·deg. Gimbal can trim "
            f"{v['qa_trim_nom']:,.0f} kPa·deg on three engines, {v['qa_trim_eo']:,.0f} with one out (AE443_GimbalTrim).",
        notes="550 kPa·deg is structures' provisional (pre-FEA) limit, 440 with their 1.25 gust factor "
              "(MaxQ_Alpha_Limit_Assumptions.md); TBR until their final allowable. No load relief: upper bound.")
    R["TRAJ-ASC-006"] = "Limit from structures (provisional 550 kPa·deg); design-wind rerun on the 12-10 baseline."

    E["TRAJ-ASC-007"] = dict(
        req=f"Stage separation shall occur after stage-1 burnout, followed by a {v['t_ign2'] - v['t_meco']:.0f} s coast to second-stage ignition.",
        ver=f"Simulated staging state (flight.baseline, {BASIS}): stage-1 burnout T+{v['t_meco']:.1f} s, "
            f"{v['h_meco']:.1f} km; 4 s coast placeholder; stage-2 ignition T+{v['t_ign2']:.1f} s.",
        notes="Coast is the simulation value (Mission.t_stage_s); confirm with the separation sequence design.")
    R["TRAJ-ASC-007"] = "Design description turned into a constraint; simulated staging state moved to verification."

    E["TRAJ-ORB-002"] = dict(
        req=f"The upper stage shall insert into a 250 km circular parking orbit with inclination max(|DLA|, "
            f"{v['lat_gc']:.2f}°) for the launch date ({-v['dla0']:.1f}° on the baseline date).",
        notes=f"Reason: orbit lifetime if the TMI restart fails (kairos.lifetime, NRLMSIS 2.1, F10.7 "
              f"{v['f107'][0]:.0f}–{v['f107'][1]:.0f}): tumbling {v['lt_tum250'][0]:.0f}–{v['lt_tum250'][1]:.0f} d at "
              f"250 km vs {v['lt_tum200'][0]:.0f}–{v['lt_tum200'][1]:.0f} d at 200 km "
              f"(docs/lifetime_solar_2026-11-18.md). 250 km costs ≈ 98 m/s vs 200 km; no required lifetime yet.")
    R["TRAJ-ORB-002"] = "Pad latitude LC-48; lifetime basis from the NRLMSIS study."

    E["TRAJ-ORB-003"] = dict(
        ver=f"Coast propagated from the simulated insertion state to the solved TMI ignition point (flight.baseline): "
            f"{v['coast']:.1f} min baseline; {v['coast_min']:.1f}–{v['coast_max']:.1f} min across the period "
            f"(AE443_LaunchPeriod; shortest {v['coast_min_day']}).")
    R["TRAJ-ORB-003"] = f"Coast values on the {BASIS}."

    co, ce = int(np.ceil(v["mp_opt_c2"])), int(np.ceil(v["mp_edge_c2"]))
    E["TRAJ-ORB-004"] = dict(
        req=f"The launch vehicle shall be able to perform TMI on either of the two revolutions after the nominal TMI "
            f"opportunity with positive performance margin, for parking-orbit coasts of up to {co} min (launch at the "
            f"daily optimal time) and up to {ce} min (launch anywhere in the daily window).",
        ver=f"Missed-pass study (AE443_MissedPass, {v['mp_days']} days, launch at the daily optimal time and at both "
            f"window edges, J2 coast, ignition re-solved against the asymptote; {BASIS}). Optimal time: nominal coast "
            f"{v['mp_opt_c0'][0]:.1f}–{v['mp_opt_c0'][1]:.1f} min, two revolutions later ≤ {v['mp_opt_c2']:.1f} min, "
            f"TMI cost ≤ {v['mp_opt_cost']:.1f} m/s, margin after TMI ≥ +{v['mp_opt_after']:.0f} m/s. Window edges: "
            f"≤ {v['mp_edge_c2']:.1f} min, TMI cost ≤ {v['mp_edge_cost']:.1f} m/s, margin after TMI ≥ "
            f"+{v['mp_edge_after']:.0f} m/s.",
        notes=f"Statement restated by Adi 2026-12-02 (coast bounds from this study). Coast bounds feed boil-off, power "
              f"and RCS sizing. Boil-off not modelled: the margin covers ≥ {v['mp_boiloff']:,.0f} kg of boil-off "
              f"before going negative.")
    R["TRAJ-ORB-004"] = "Statement as restated 2026-12-02; margins on the 12-10 baseline (no reserve)."

    E["TRAJ-TMI-001"] = dict(
        ver=f"Vis-viva from circular orbit to hyperbola (Lecture 5 slides 26–27; kairos.ascent.tmi_dv): "
            f"{v['tmi_843']:,.0f} m/s at C3 {v['c3_0']:.3f}, {v['tmi_11']:,.0f} m/s at C3 11.")
    R["TRAJ-TMI-001"] = "Values re-read from the code."

    E["TRAJ-TMI-002"] = dict(
        ver=f"Integrated finite burn, ignition solved so the asymptote matches the impulsive one (flight.baseline, "
            f"{BASIS}): TMI T+{mmss(v['t_tmi_ign'])}–T+{mmss(v['t_teco'])}, finite-burn loss {v['fb']:.2f} m/s, "
            f"included in the margin.")
    R["TRAJ-TMI-002"] = f"Burn values on the {BASIS}."

    E["TRAJ-TMI-003"] = dict(
        req=f"TMI shall achieve the target C3 within ±{v['tmi_tol_c3']:.3f} km²/s² and the target asymptote direction "
            f"within ±{v['tmi_tol_dir']:.3f}°, both together with a probability of at least {TARGET_PCT} % [TBR] on "
            f"every day of the launch period.",
        ver=f"Injection velocity error {v['tmi_sig']:.0f} m/s (1σ per axis) mapped through the TECO state "
            f"(flight.baseline, {BASIS}; two-body hyperbola): 3σ C3 ±{v['tmi_c3_3s']:.3f} km²/s², asymptote direction "
            f"±{v['tmi_dir_3s']:.3f}°; along-track dominates ({v['tmi_c3_along']:.4f} km²/s² and "
            f"{v['tmi_dir_along']:.3f}° per m/s). Relaxed sizing (scripts/tmi_relaxed.py, "
            f"docs/tmi_accuracy_2026-12-13.md): navigation 1 m/s, cutoff at 25 Hz (assumption), shutdown impulse "
            f"0.25 m/s → P(within both) ≥ {v['tmi_p_within']:.3f} % on every day, also at the 10 m/s daily-window edge "
            f"with the full booked MGA.",
        src="Derived: LV-001, LV-003 (the RFP sets no TMI accuracy; ICD App. A4 is payload attach and separation)",
        notes=f"σ = {v['tmi_sig']:.0f} m/s is the TMI planning value (Adi 2026-12-02), the same value the "
              f"planetary-protection bias uses (TRAJ-DSP-003). Derived from the assumed σ, so not an independent "
              f"check: replace with the customer's TCM-1 budget or GNC's achievable σ when available. With cutoff "
              f"error added, the earlier 3σ values (±{np.ceil(v['tmi_c3_3s'] * 100) / 100:.2f} km²/s², "
              f"±{np.ceil(v['tmi_dir_3s'] * 100) / 100:.2f}°) hold only ~98.8 %: relaxed (Adi 2026-12-13, proposed). "
              f"Cutoff-timing requirement on hold.")
    R["TRAJ-TMI-003"] = ("Relaxed to 0.092 km²/s² / 0.145° (Adi 2026-12-13, proposed): the 1 m/s planning value "
                         "fails once cutoff error is included.")

    E["GNC-007"] = dict(
        req="The navigation system shall estimate vehicle position, velocity and attitude to the accuracy required by "
            "TRAJ-TMI-003.",
        notes="Was Traj-GNC-001. Values follow from TRAJ-TMI-003.")
    R["GNC-007"] = "Reference to the removed GNC-004 dropped."

    E["TRAJ-PERF-001"] = dict(
        req=f"The launch vehicle shall demonstrate positive performance margin after TMI, after the {A} m/s "
            f"unmodelled-loss allowance, and after the 3σ performance dispersion, using trajectory-simulated gravity, "
            f"drag, steering and finite-burn losses.",
        ver=f"Margin from stage-2 mass at TMI cutoff (flight.baseline, {BASIS}, 6 April): {trip(v['mrg'], v['mrg_allow'], v['mrg_3s'])} "
            f"({TRIP}); {v['left_kg']:,.0f} kg of propellant left. Worst day {v['worst_day']}: +{v['worst']:.0f} / "
            f"+{v['worst'] - v['allow']:.0f} / +{v['worst'] - v['allow'] - v['sig3']:.0f} m/s.",
        notes=f"Replaces Traj-006 ([X]% margin). The 250 m/s reserve was removed (2026-12-10): pressurant gas and "
              f"chilldown are modelled on the vehicle (kairos.prop_effects). 3σ = 3 × SD of the re-optimised "
              f"dispersion MC (TRAJ-PERF-005). Bounding RSS of the tornado {v['rss']:.0f} m/s.")
    R["TRAJ-PERF-001"] = "Decision 2026-12-10: reserve removed; margin triple now after TMI / allowance / allowance + 3σ."

    E["TRAJ-PERF-002"] = dict(
        req=f"Total ascent loss to the parking orbit (gravity + drag + steering, inertial frame, including the {A} m/s "
            f"allowance) shall not exceed {np.ceil(v['loss_model'] + v['allow']):,.0f} m/s.",
        ver=f"Loss integrals along the simulated trajectory with speed-budget closure (kairos.losses.budget, {BASIS}): "
            f"gravity {v['g']:,.0f} + drag {v['d']:.0f} + steering {v['s']:.0f} + yaw {v['yaw']:.1f} = "
            f"{v['loss_model']:,.0f} m/s modelled + {A} m/s allowance = {v['loss_model'] + v['allow']:,.1f} m/s.",
        notes=f"Was the 1,658 m/s PDR sizing allocation (Charlie); now the 12-10 baseline value. Compare totals, not "
              f"line items. Rotation credit {v['v_rot']:.0f} m/s.")
    R["TRAJ-PERF-002"] = "Allocation set to the 12-10 baseline value (Adi 2026-12-11)."

    E["TRAJ-PERF-003"] = dict(
        ver=f"Finite pitch-over now modelled (TRAJ-ASC-004; peak α {v['alpha_max']:.1f}°). Engine start/stop ramps "
            f"not modelled.",
        notes=f"Allowance still covers engine transients, trim, winds and density (baseline ascent is windless). "
              f"Checked 2026-12-13 (docs/winds_density_2026-12-13.md): 99 % KSC headwind envelope "
              f"{v['wd_head99']:.1f} m/s, density {v['wd_dens_per_pct']:.1f} m/s per +1 %, bounding 99 % headwind + "
              f"20 % density {v['wd_bound']:.0f} m/s (about half the allowance).")
    R["TRAJ-PERF-003"] = "Pitch-over part done; transients still open. Winds/density checked against the allowance."

    eo = v["eo"]
    days = ", ".join(f"{d_[5:]} T+{t:.1f} s (gimbal {g:.2f}°)" for d_, (t, g) in sorted(eo.items()))
    E["TRAJ-PERF-004"] = dict(
        req=f"Following the loss of one stage-1 engine at or after T+{np.ceil(v['eo'][v['eo_worst_day']][0] * 10) / 10:.1f} s, the launch vehicle shall complete TMI "
            f"with a performance margin after TMI of at least the {A} m/s allowance, steering within q·α ≤ 300 "
            f"kPa·deg and α ≤ 20°.",
        ver=f"Steered engine-out (kairos.engine_out_steer, {BASIS}, q·α ≤ 300, α ≤ 20°, stage 1 re-optimised after "
            f"the failure): latest failure time that misses the criterion {days}. Worst day {v['eo_worst_day']}: margin "
            f"after TMI {sweep_text(v['eo_sweep'])} m/s (results/AE443_EngineOut_sweep_q300.csv).",
        notes="Criterion (margin after TMI ≥ 100 m/s) and steering limit (q·α ≤ 300, α ≤ 20°) set 2026-12-10; "
              "q·α 400 needed 6.0–6.3° of gimbal (> 5.8°). Time = the worst-day boundary (was T+25 s [TBR]). "
              "Propulsion is running the engine-out analysis with these limits "
              "(docs/prop_team_data_2026-12-11.md).")
    R["TRAJ-PERF-004"] = "Criterion and steering limit decided 2026-12-10; rerun on the 12-10 baseline."

    E["GNC-002"] = dict(
        ver=f"Stage-1 pitch-over (TRAJ-ASC-004) and stage-2 linear-tangent law (flight.baseline, {BASIS}): stage-2 "
            f"pitch {v['th2_0']:.1f}° at ignition to {v['th2_1']:.1f}° at insertion.")
    R["GNC-002"] = f"Pitch values on the {BASIS}."

    E["GNC-003"] = dict(req=f"The GNC system shall execute a roll from the pad heading to the launch azimuth "
                            f"({v['az0']:.1f}° on the baseline date) before T+{v['t_kick']:.0f} s.",
                        notes=f"Roll target {v['az0']:.1f}° inertial / {v['faz0']:.1f}° over the ground on the "
                              f"baseline date. T+{v['t_kick']:.0f} s = start of the pitch-over (TRAJ-ASC-004). Roll rate from the pad heading. LC-48 is a clean pad with no "
                              f"fixed tower (NASA FS-2021-03-218-KSC).")
    R["GNC-003"] = "Azimuth pair and pad note."

    E["GNC-008"] = dict(
        ver=f"Quasi-static trim (kairos.trim, AE443_GimbalTrim, CDR geometry): allowable q·α {v['qa_trim_nom']:,.0f} "
            f"kPa·deg (three engines) / {v['qa_trim_eo']:,.0f} (one out) vs {v['wind_qa']:.0f} in the 95 % design wind; "
            f"engine-out boundary trajectories need ≤ {v['eo_gimbal_max']:.2f}° of the 5.8° limit "
            f"(results/AE443_EngineOut_boundary.csv). Dynamic check (slosh, flex, gimbal rate) not done.",
        notes="Pivot station assumed at the stage-1 engine-section top (not a CAD value); C_N and CP vs Mach are "
              "estimates.")
    R["GNC-008"] = f"Trim on the {BASIS}; engine-out gimbal from the new boundary runs."
    return E, R


def disposal_rows(v):
    """Verification / notes for the existing TRAJ-DSP rows on the current footprint and PP results."""
    f = pd.read_csv(RES / "AE443_S1Footprint_summary.csv")
    fx, ro = f[f["mode"] == "fixed"], f[f["mode"] == "reopt"]
    us = fx[fx.min_land_name == "United States of America"]
    a = pd.read_csv(RES / "AE443_PP_allocation.csv")
    L = pd.read_csv(RES / "AE443_PP_longterm_post.csv")
    Ld = L[L.date != "POOLED"]
    w50 = Ld.loc[Ld.p_flux_50k.idxmax()]
    wf = Ld.loc[Ld.first_P_nbody.idxmax()]
    E = {}
    E["TRAJ-DSP-001"] = dict(
        req=f"The spent first stage shall impact the ocean on every day of the launch period, with its 99.73 % "
            f"dispersed impact footprint inside the range-approved hazard area and at least "
            f"{np.floor(fx.min_dist_to_land_km.min()):.0f} km from land.",
        ver=f"Stage 1 re-flown for {int(fx.n.iloc[0]):,} dispersion samples per day on all {len(fx)} days "
            f"(scripts/s1_footprint.py, {BASIS}). Nominal impact {fx.nom_downrange_km.min():,.0f}–"
            f"{fx.nom_downrange_km.max():,.0f} km downrange, ≥ {fx.nom_dist_to_land_km.min():.0f} km from land. Open-loop "
            f"stage 1: 99.73 % within {fx.dr_p_lo_km.min():+,.0f} / {fx.dr_p_hi_km.max():+,.0f} km downrange, crossrange "
            f"≤ {fx.cr_absmax_km.max():.0f} km; {int(fx.n_on_land.sum())} samples on land; closest "
            f"{us.min_dist_to_land_km.min():.0f} km from the US coast ({us.loc[us.min_dist_to_land_km.idxmin(), 'date']}). "
            f"Re-optimised stage 1: {ro.dr_p_lo_km.min():+.0f} / {ro.dr_p_hi_km.max():+.0f} km, ≥ "
            f"{ro.min_dist_to_land_km.min():.0f} km from land.",
        notes="Stand-off = closest dispersed impact over all samples of the period (open-loop stage 1). Hazard-area dimensions from the range. Package for the range: "
              "docs/range_package_2026-12-11/. Not modelled: winds, guidance errors, break-up debris.")
    E["TRAJ-DSP-002"] = dict(
        ver=f"50-year Monte Carlo (scripts/pp_longterm.py, results/AE443_PP_longterm_post.csv, rerun 2026-12-11): "
            f"{len(Ld)} days × {int(Ld.n.iloc[0]):,} samples, n-body + SRP; {int(Ld.impacts.sum())} impacts. 50-year term "
            f"by the flux estimator ≤ {sci(w50.p_flux_50k, 2)} per day (B_max 50,000 km, worst {w50.date}); per-day 95 % "
            f"bounds {sci(Ld.p_flux_50k_up95.min(), 2)}–{sci(Ld.p_flux_50k_up95.max(), 2)}.")
    E["TRAJ-DSP-003"] = dict(
        req=f"The launch vehicle shall target TMI to an aim point biased away from Mars such that the upper stage's "
            f"first-encounter impact probability, with no stage manoeuvre credited, is at most 5×10⁻⁵ for an injection "
            f"error of 1 m/s (1σ per axis, TRAJ-TMI-003).",
        notes=f"Interface with the customer: they must accept the bias-removal TCM ({a.dv_bias_ms.max():.1f} m/s max; "
              f"MSL precedent ≈ 40,000 km). At 3 m/s the cost roughly doubles (8.9–11 m/s at the 1×10⁻⁴ passive "
              f"target, results/AE443_PP_bias.csv).",
        ver=f"Bias solved per day (results/AE443_PP_allocation.csv): {a.bias_km.min():,.0f}–{a.bias_km.max():,.0f} km "
            f"in the B-plane; spacecraft removal {a.dv_bias_ms.min():.1f}–{a.dv_bias_ms.max():.1f} m/s. n-body check: "
            f"{sci(wf.first_P_nbody, 2)} on {wf.date} (the narrow axis is wider in n-body than in the linear design).")
    E["TRAJ-DSP-005"] = dict(
        req="After spacecraft separation, the upper stage shall be passivated: residual propellant and pressurant "
            "vented, batteries discharged and all stored energy sources depleted.",
        ver="Inspection / analysis of the vent and battery design (Propulsion, Avionics). Trajectory: no stage "
            "manoeuvre is credited in the planetary-protection bias (TRAJ-DSP-003); vent impulse assumed too small "
            "to undo the bias (to confirm with a vent rate from Propulsion).",
        src="NASA-STD-8719.14C Req. 4.4-2 (passivation); TRAJ-DSP-002, TRAJ-DSP-003",
        notes="Reworded 2026-12-11 (Adi): the stage is safed after mission completion; no CCAM / blowdown Δv "
              "required, so no RCS data needed.")
    E["TRAJ-DSP-006"] = dict(
        notes="Not yet analysed: NASA DAS run planned (stage 2 + PAF + attached spacecraft, 250 km parking orbit). "
              "An uncontrolled re-entry of this mass is expected to exceed 1:10,000; if confirmed, the requirement "
              "needs a mitigation (controlled deorbit on an abandoned TMI, or a risk weighted by P(restart failure)).")
    return E


def new_rows(v):
    """Rows appended after the last requirement: (ID, tier, text, type, method, verification, source, disposition,
    owner, notes)."""
    A = f"{v['allow']:.0f}"
    lo = v["worst"] - v["allow"] - v["sig3"]
    return [
        ("TRAJ-ASC-008", "Tier 3",
         f"The stage-1 engines shall throttle to {100 * v['thr1_min']:.0f} % of rated thrust or lower during the max-q "
         f"phase to hold dynamic pressure at or below {v['q_lim']:.0f} kPa (TRAJ-ASC-005).",
         "Interface", "Analysis",
         f"Throttle along the simulated ascent (flight.baseline, {BASIS}; Mission.q_limit_Pa = {v['q_lim']:.0f} kPa): "
         f"throttled T+{v['thr1_t0']:.0f}–{v['thr1_t1']:.0f} s, minimum {100 * v['thr1_min']:.0f} % of rated thrust. Raptor 3 "
         f"throttle floor {100 * v['thr_floor']:.0f} % (Mission.throttle_min, CDR configuration).",
         "TRAJ-ASC-005, LV-021", "Add", "Adi Srikanth",
         "Derived allocation to Propulsion. The design-wind runs fly this throttle schedule open loop "
         "(TRAJ-ASC-006)."),
        ("TRAJ-ASC-009", "Tier 3",
         "The payload fairing shall be jettisoned only after the free-molecular heating rate ½ρV³ has fallen below "
         "1,135 W/m².",
         "Interface", "Analysis",
         f"Simulated jettison {v['t_jett'] - v['t_ign2']:.2f} s after stage-2 ignition on every day (T+{v['t_jett']:.1f} s, "
         f"{v['h_jett']:.0f} km on 6 April), where ½ρV³ = 1,135 W/m² on the 6 April flight; up to "
         f"{v['qfm_max']:,.0f} W/m² on other days with the fixed time (results/AE443_Fairing_summary.csv).",
         "TRAJ-T0-009", "Add", "Adi Srikanth",
         "1,135 W/m² is the simulation's jettison criterion (Mission.q_fm_jettison_Wm2), not from the RFP or ICD. "
         "The fixed jettison time gives up to 1,164 W/m² on later days: hold the jettison per day to meet it."),
        ("TRAJ-ASC-010", "Tier 3",
         "Following a stage-1 engine failure, the ascent steering shall keep q·α ≤ 300 kPa·deg, α ≤ 20° and the "
         "engine gimbal angle within the 5.8° limit.",
         "Performance / Operational", "Analysis",
         f"Engine-out boundary trajectories (results/AE443_EngineOut_boundary.csv, {BASIS}): steering held to "
         f"q·α ≤ 300, α ≤ 20° by the optimiser; trim gimbal ≤ {v['eo_gimbal_max']:.2f}° of 5.8° (kairos.trim).",
         "TRAJ-PERF-004, TRAJ-ASC-006, GNC-008", "Add", "Adi Srikanth",
         "Limits set 2026-12-10: q·α 300 inside structures' provisional 550 (440 with gust factor); q·α 400 needed "
         "6.0–6.3° of gimbal. These are the limits given to propulsion for their engine-out analysis."),
        ("TRAJ-PERF-005", "Tier 2",
         f"The probability that the performance margin after TMI is at least the {A} m/s unmodelled-loss allowance "
         f"shall be at least {TARGET_PCT} % [TBR] on every day of the launch period, with no-orbit cases counted as "
         f"failures.",
         "Performance / Operational", "Analysis",
         f"Dispersion Monte Carlo with policy-(a) stage-1 guidance (GNC-014, estimator 1σ 0.25 %; Isp ±2 %, thrust ±5 %, "
         f"dry mass ±10 %, C_D ±20 % as 3σ bounds, independent normals; full mission per sample). Flown, "
         f"{v['fl_n']:,} samples per day (scripts/mr_flown_mc.py, base without O/F errors): "
         f"{v['fl_base_fail']['Apr 26']} failures on 26 April (lowest {v['fl_base_min']['Apr 26']:.0f} m/s), "
         f"{v['fl_base_fail']['Apr 6']} on 6 April: counted 95 % upper bound 1.2×10⁻³ < 1.35×10⁻³. Tail model "
         f"(scripts/s1_policy_tail.py): worst day {v['pa_c2_worst_day']} P(fail) {sci(v['pa_c2_worst'], 2)}. With the "
         f"full booked MGA (−{v['pa_mga_shift']:.0f} m/s) the worst day fails ({sci(v['pa_c2_mga_worst'], 2)}); "
         f"~{v['pa_mga_share']:.0f} % of the booked MGA fits.",
         "TRAJ-PERF-001, LV-006, docs/success_criteria_2026-12-12.md (C2)", "Add", "Adi Srikanth",
         f"{TARGET_PCT} % = one-sided 3σ; citation open (the RFP sets no reliability number). Holds only with the "
         f"stage-2 mixture-ratio allocation (TRAJ-PERF-007). σ = sensitivity range / 3 is an unsourced assumption. "
         f"Replaces the 2026-12-11 wording (allowance + 3 × SD)."),
        ("TRAJ-PERF-006", "Tier 2",
         f"The probability that the performance margin after TMI is non-negative and the injection meets TRAJ-TMI-003 "
         f"shall be at least {TARGET_PCT} % [TBR] on every day of the launch period.",
         "Performance / Operational", "Analysis",
         f"Policy-(a) tail model with the full booked MGA: worst-day P(margin < 0) {sci(v['pa_c1_mga_worst'], 2)}; "
         f"at the 10 m/s daily-window edge {sci(v['tmi_p_margin_edge'], 2)}; injection within TRAJ-TMI-003 "
         f"≥ {v['tmi_p_within']:.3f} % (scripts/s1_policy_mga.py, scripts/tmi_relaxed.py).",
         "LV-001, LV-003, docs/success_criteria_2026-12-12.md (C1)", "Add", "Adi Srikanth",
         "C1 (mission success) is reported next to C2 (TRAJ-PERF-005). Holds with the full booked MGA."),
        ("TRAJ-PERF-007", "Tier 3",
         f"With no propellant-utilisation system, the stage-2 engine mixture ratio and the stage-2 loaded mixture "
         f"ratio shall each be within {np.floor(v['mr_s2'] * 100) / 100:.2f} % (1σ) of nominal; or stage 2 shall "
         f"carry a propellant-utilisation system or a fuel bias at loading that meets TRAJ-PERF-005.",
         "Interface", "Analysis",
         f"Stranded propellant from O/F errors (kairos.prop_effects.stage_split) flown as burnout mass "
         f"(scripts/mr_loading_scan.py; stage 2 {v['mr_dm_s2']:.3f} m/s per kg, stage 1 {v['mr_dm_s1']:.4f}): "
         f"allowable 1σ on 26 April {v['mr_s2']:.3f} % each for stage 2 (all four O/F errors {v['mr_all']:.3f} %, "
         f"stage 1 alone {v['mr_s1']:.2f} %; {v['mr_s2_c1mga']:.3f} % for C1 with the full MGA). Optimal fuel bias "
         f"({v['mr_s2_bias_b']:.2f} % loaded O/F) raises it to {v['mr_s2_bias']:.3f} % at a nominal cost of "
         f"{-v['mr_s2_bias_cost']:.0f} m/s. Flown check: {v['fl_n']:,} samples per day at {v['fl_sig_mr']:.2f} % "
         f"(scripts/mr_flown_mc.py), {v['fl_c2']['Apr 26']} C2 failures on 26 April (scan on the same base: "
         f"{v['fl_c2_pred']['Apr 26']:.1f}). Requirement value = the allowable 1σ rounded down.",
         "TRAJ-PERF-005, PROP (engine and loading O/F accuracy)", "Add", "Adi Srikanth",
         "Derived allocation to Propulsion / ground operations: no sourced O/F accuracy exists; propulsion chooses "
         "the route (O/F control, PU system or fuel bias). docs/mr_loading_2026-12-13.md."),
        ("GNC-014", "Tier 2",
         "Stage-1 guidance shall set the pitch-over rate from the stage-1 thrust estimated from sensed acceleration "
         "before the pitch-over starts (T+10 s).",
         "Performance / Operational", "Analysis",
         f"Policy (a) (scripts/s1_policy_mc.py, s1_policy_tail.py): rate from a table re-optimised on stage-1 thrust "
         f"(±9 %); meets TRAJ-PERF-005 for estimator 1σ ≤ {v['est_sig_allowed']:.2f} %. Open-loop pitch program "
         f"(bounding case, {BASIS}, {v['mc_n_fx']:,} samples per day): samples fail to reach orbit from "
         f"{v['cliff_first']:.1f} % stage-1 thrust and none reach orbit below {v['cliff_all']:.1f} %; "
         f"{v['mc_noorbit']:.0f} % no orbit.",
         "TRAJ-PERF-005, PROP (Raptor 3 thrust dispersion)", "Add", "Adi Srikanth",
         "Adopted 2026-12-12 (Adi): policy (a) is the modelled stage-1 policy; velocity-indexed pitch-over (c) the "
         "sensor-free fallback; open loop the bound. Replaces the 2026-12-11 wording (thrust dispersions up to ±5 %)."),
        ("GNC-015", "Tier 3",
         "The stage-1 thrust estimate used by GNC-014 shall be accurate to 0.25 % (1σ) or better.",
         "Performance / Operational", "Analysis",
         f"Policy-(a) tail model: TRAJ-PERF-005 met for estimator 1σ ≤ {v['est_sig_allowed']:.2f} % on the worst day; "
         f"at 0.25 % the worst-day P(fail) is {sci(v['pa_c2_worst'], 2)}, and C1 holds with the full booked MGA.",
         "GNC-014, TRAJ-PERF-005, TRAJ-PERF-006", "Add", "Adi Srikanth",
         "Derived GNC requirement (decision D6, Adi 2026-12-13): IMU-class argument ≈ 4 mg effective at ≈ 15 m/s² "
         "sensed. Estimator accuracy and MGA compete for the same margin."),
    ]


NEW_1213 = {"TRAJ-PERF-005", "TRAJ-PERF-006", "TRAJ-PERF-007", "GNC-014", "GNC-015"}

REMOVE = {
    "GNC-004": "Removed (Adi 2026-12-11): no insertion-accuracy value from our analysis (ideal guidance, no navigation "
               "or cutoff error model).",
    "GNC-013": "Removed (Adi 2026-12-11): loop rate needs bending-mode frequencies, not available.",
}

DECISIONS = [
    ("TRAJ-PERF-004", "Time set to the worst-day boundary (T+33.7 s, 26 April, q·α ≤ 300)."),
    ("TRAJ-PERF-002", "Allocation set to the 12-10 losses + allowance (was 1,658 m/s from the PDR sizing)."),
    ("TRAJ-ASC-009", "1,135 W/m² is the simulation criterion; the fixed jettison time exceeds it on later days "
                     "(up to 1,164 W/m²), so per-day jettison timing is needed to verify."),
    ("GNC-014", "Reworded to policy (a) (adopted 2026-12-12); open loop is the bounding case."),
    ("TRAJ-PERF-005/006", "99.865 % [TBR]: citation open (RFP has none); σ = range / 3 unsourced."),
    ("TRAJ-PERF-007", "New derived allocation to propulsion (2026-12-13): stage-2 O/F 1σ, or a PU system / fuel bias. "
                      "Their call; no sourced O/F accuracy."),
    ("GNC-015", "Estimator 1σ 0.25 % (D6, 2026-12-13)."),
    ("TRAJ-ASC-006", "550 kPa·deg is provisional (structures, pre-FEA)."),
    ("TRAJ-ASC-002", "6.0 g cap equals the App. A3 limit: zero transient margin (LV-021 open)."),
    ("TRAJ-DSP-002", "Planetary-protection budget split (5 / 2 / 3 × 10⁻⁵) is a trajectory proposal, not agreed."),
    ("TRAJ-TMI-003", "Relaxed to 0.092 km²/s² / 0.145° (proposed 2026-12-13); customer acceptance (TCM budget) still "
                     "to confirm. Cutoff-timing requirement on hold."),
    ("Removed", "GNC-004 and GNC-013 (no value available); see the Changes rows. TRAJ-DSP-005 reworded to passivation."),
    ("TRAJ-DSP-002", "8 May: first encounter (n-body) 8.2×10⁻⁵ + 50-year term 3.5×10⁻⁵ = 1.2×10⁻⁴ > 1×10⁻⁴; increase the 8 May bias and rerun pp_longterm."),
    ("TRAJ-DSP-006", "NASA DAS run not done; uncontrolled re-entry of stage 2 + spacecraft likely exceeds 1:10,000."),
]


def main():
    v = gather()
    E, R = edits(v)
    for k, cols in disposal_rows(v).items():
        E[k] = cols
        R[k] = f"Verification re-read from the {BASIS} footprint and the 2026-12-11 planetary-protection run."
    wb = load_workbook(SRC)
    ws = wb["Requirements"]
    log = []

    # ---- disposal rows from the 12-02 study, appended first so the edits can address them
    last = ws.max_row
    while not ws[f"A{last}"].value:
        last -= 1
    prev = load_workbook(RES / "Trajectory_GNC_Requirements_2026-12-06.xlsx")["Requirements"]
    dsp = [[c.value for c in r] for r in prev.iter_rows(min_row=3) if str(r[0].value or "").startswith("TRAJ-DSP")]
    added = [tuple(r[:10]) for r in dsp] + new_rows(v)
    for k, rec in enumerate(added, 1):
        r = last + k
        for j, val in enumerate(rec):
            src_c, c = ws.cell(row=last, column=j + 1), ws.cell(row=r, column=j + 1)
            c.font, c.border, c.alignment, c.number_format = (copy(src_c.font), copy(src_c.border),
                                                              copy(src_c.alignment), src_c.number_format)
            c.value = MINUS.sub("−", val) if isinstance(val, str) else val
            c.fill = FILL
        ws.row_dimensions[r].height = ws.row_dimensions[last].height
        why = ("Disposal study 2026-12-02 (docs/disposal_2026-12-02.md)." if rec[0].startswith("TRAJ-DSP")
               else "Probabilistic criteria and allocations (2026-12-13)." if rec[0] in NEW_1213
               else "New requirement (2026-12-11 revamp).")
        log.append((rec[0], "(new row)", None, rec[2], why))

    rows = {ws[f"A{r}"].value: r for r in range(3, ws.max_row + 1) if ws[f"A{r}"].value}
    for rid, cols in E.items():
        r = rows[rid]
        for key, new in cols.items():
            new = MINUS.sub("−", new)
            cell = ws[f"{COL[key]}{r}"]
            old = cell.value
            if old == new:
                continue
            cell.value = new
            cell.fill = FILL
            log.append((rid, ws[f"{COL[key]}2"].value, old, new, R[rid]))
    for rid in sorted(REMOVE, key=lambda k: -rows[k]):
        r = rows[rid]
        log.append((rid, "(row removed)", ws[f"C{r}"].value, None, REMOVE[rid]))
        ws.delete_rows(r)
    for dv in ws.data_validations.dataValidation:
        col = str(dv.sqref).split(":")[0][0]
        dv.sqref = type(dv.sqref)(f"{col}3:{col}{ws.max_row}")

    srr = wb["SRR Notes"]
    for r in range(1, srr.max_row + 1):
        key, old = srr[f"A{r}"].value, srr[f"B{r}"].value
        new = {"Measurability": "Values come from the code in src/kairos and the generated tables in results/ "
                                "(scripts/requirements_sheet.py builds this sheet); [TBD] where a value is neither "
                                "sourced nor decided.",
               "Margins": f"State margin three ways: after TMI, beyond the {v['allow']:.0f} m/s unmodelled-loss "
                          f"allowance, and beyond the allowance plus the 3σ performance dispersion "
                          f"({v['sig3']:.0f} m/s). No Δv reserve (removed 2026-12-10).",
               "Source": "AE443_Fall2026_SLV_RFP.pdf; kairos.flight (12-10 baseline: team mass budget, CDR geometry, "
                         "LC-48, finite pitch-over, 35 kPa throttle); results/ (LaunchPeriod, MissedPass, "
                         "Dispersions, EngineOut_boundary, S1Footprint, PP); docs/ decision log."}.get(key)
        if new and new != old:
            srr[f"B{r}"].value = new
            srr[f"B{r}"].fill = FILL
            log.append(("SRR Notes", key, old, new, "Basis and sources on the 12-10 baseline."))

    ch = wb.create_sheet("Changes")
    ch["A1"] = f"Changes vs Trajectory_GNC_Requirements_1.xlsx — generated {TODAY} by scripts/requirements_sheet.py"
    ch["A1"].font = Font(bold=True, size=12)
    for j, h in enumerate(["ID", "Column", "Old", "New", "Why / source"], 1):
        ch.cell(row=2, column=j, value=h).font = Font(bold=True)
    for i, rec in enumerate(log, 3):
        for j, x in enumerate(rec, 1):
            ch.cell(row=i, column=j, value=x).alignment = Alignment(wrap_text=True, vertical="top")
    r0 = len(log) + 5
    ch.cell(row=r0, column=1, value="Open decisions (Adi)").font = Font(bold=True, size=12)
    for i, (k, t) in enumerate(DECISIONS, r0 + 1):
        ch.cell(row=i, column=1, value=k)
        ch.cell(row=i, column=2, value=t).alignment = Alignment(wrap_text=True, vertical="top")
    for c, wdt in zip("ABCDE", (16, 22, 60, 60, 40)):
        ch.column_dimensions[c].width = wdt
    ws["A1"].value = f"{ws['A1'].value} (revised {TODAY}, 12-10 baseline)"
    wb.save(OUT)
    print(f"{len(log)} changes -> {OUT}")


if __name__ == "__main__":
    main()
