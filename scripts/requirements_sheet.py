"""Revised copy of the trajectory / GNC requirements sheet, numbers pulled from the code and results/.

    python scripts/requirements_sheet.py

Reads data/inputs/Trajectory_GNC_Requirements_1.xlsx (never written), applies the row edits below and saves
results/Trajectory_GNC_Requirements_<date>.xlsx. Every changed cell is filled pale yellow, and a "Changes" sheet lists
old text, new text and the source of each change, plus the decisions left open for Adi. Dispositions (column H) are
not changed: suggestions go in the Changes sheet.

Sources: flight.baseline() (LC-48, finite pitch-over), results/AE443_LaunchPeriod_daily.csv, _Fairing_summary,
_MaxQAlpha_cases, _Lifetime, _MissedPass, _DispersionsPO_summary, _Sensitivity_tornado, _EngineOutPO_compare,
_Pitchover_cases, and the stored outputs of notebooks/AE443_GimbalTrim.ipynb (run_all, 2026-11-28).
"""
import json
import re
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from kairos.sizing import B_FAIRING_KG  # noqa: E402
from kairos import flight, losses  # noqa: E402
from kairos.ascent import tmi_dv  # noqa: E402
from kairos.pad import PAD_LAT_GC, PAD_NAME  # noqa: E402

SRC = ROOT / "data" / "inputs" / "Trajectory_GNC_Requirements_1.xlsx"
RES = ROOT / "results"
TODAY = date.today().isoformat()
OUT = RES / f"Trajectory_GNC_Requirements_{TODAY}.xlsx"
COL = dict(req="C", ver="F", src="G", owner="I", notes="J")
FILL = PatternFill("solid", fgColor="FFF2B3")
MINUS = re.compile(r"(?<![\w.])-(?=\d)")   # ASCII hyphen before a number -> minus sign


def mmss(t_s):
    m, s = divmod(round(t_s), 60)
    return f"{m}:{s:02d}"


def gather():
    """Every number the edits quote, in display units."""
    F = flight.baseline()
    B, H, veh, mis = F["B"], F["H"], F["veh"], F["mis"]
    bud = losses.budget(F)
    v = {}
    v["pad"], v["lat_gc"] = PAD_NAME, PAD_LAT_GC
    v["rate"] = F["KICK"]
    v["t_kick"] = mis.t_kick_s
    v["t_po_trig"], v["t_po_end"] = H["t_po_trig"], H["t_po_end"]
    v["q_po_kPa"] = mis.pitchover.end_q_Pa / 1e3
    v["blend"] = mis.pitchover.blend_s
    v["alpha_max"] = float(np.abs(H["alpha_deg"]).max())
    v["qa_max"] = float(np.abs(H["qalpha_kPa_deg"]).max())
    i = int(np.argmax(H["q"]))
    v["maxq"], v["t_maxq"], v["h_maxq"], v["M_maxq"] = H["q"][i] / 1e3, H["t"][i], H["h"][i] / 1e3, H["mach"][i]
    v["t_meco"], v["h_meco"] = H["t"][-1], H["h"][-1] / 1e3
    v["t_ign2"] = F["t_ign_s2"]
    v["th2_0"], v["th2_1"] = np.degrees(B["hist"][0, 6]), np.degrees(B["hist"][-1, 6])
    v["coast"] = F["t_coast"] / 60
    v["t_teco"] = F["t_teco"]
    v["t_tmi"] = F["t_tmi"]
    v["m_teco"] = F["y_end"][4]
    T2 = veh.s2.engine.thrust_N
    v["T2_kN"] = T2 / 1e3
    v["throttle"] = veh.a_cap * F["y_end"][4] / T2
    v["m_floor"] = 0.65 * T2 / veh.a_cap
    v["mf2"] = veh.mf_2
    v["mrg"], v["mrg_res"], v["mrg_allow"] = F["mrg"], F["mrg_res"], F["mrg_allow"]
    v["loss_model"] = bud["gravity"] + bud["drag"] + bud["steering"] + bud["yaw"]
    v["yaw"], v["v_rot"] = bud["yaw"], bud["v_rot"]
    aT = np.minimum(veh.s1.engine.thrust_N, veh.a_cap * H["m"]) / H["m"]
    v["steer_air_s1"] = losses.trap(aT * (1 - np.cos(np.radians(H["alpha_deg"]))), H["t"])
    v["tmi_811"] = tmi_dv(B["r_t"], 11.0, mis.earth.mu)
    v["tmi_843"] = tmi_dv(B["r_t"], mis.c3_km2s2, mis.earth.mu)

    d = pd.read_csv(RES / "AE443_LaunchPeriod_daily.csv")
    p = d[d.in_period]
    v["n_days"], v["d0"], v["d1"] = len(p), p.date.iloc[0], p.date.iloc[-1]
    first, last = p.iloc[0], p.iloc[-1]
    v["az0"], v["faz0"] = first.azimuth_deg, first.flight_azimuth_deg
    v["rla0"], v["dla0"], v["c3_0"] = first.RLA_deg, first.DLA_deg, first.C3_km2s2
    v["edt0"], v["edt1"] = first.launch_EDT, last.launch_EDT
    v["first_E"] = p[p["pass"] == "E"].date.min()
    v["win_min"], v["win_max"] = p.window_min.min(), p.window_min.max()
    v["coast_min"], v["coast_max"] = p.coast_min.min(), p.coast_min.max()
    v["coast_min_day"] = p.loc[p.coast_min.idxmin(), "date"]
    w = p.loc[p.margin_beyond_reserve_allowance_ms.idxmin()]
    b = p.loc[p.margin_beyond_reserve_allowance_ms.idxmax()]
    v["worst_day"], v["best_day"] = w.date, b.date
    v["worst"] = (w.margin_beyond_TMI_ms, w.margin_beyond_reserve_ms, w.margin_beyond_reserve_allowance_ms)
    v["best_allow"] = b.margin_beyond_reserve_allowance_ms

    fa = pd.read_csv(RES / "AE443_Fairing_summary.csv").set_index("case")
    c = fa.loc["C3 11"]
    # Mass-budget basis (2026-12-05): the baseline carries the budget's 616.72 kg fairing, so the C3 11 triple is read
    # off the sweep at that mass (the 0 kg point is now fairing-free, not the baseline).
    fs = pd.read_csv(RES / "AE443_Fairing_sweep.csv")
    fs = fs[fs.case == "C3 11"].sort_values("fairing_kg")
    at = lambda col: float(np.interp(B_FAIRING_KG, fs.fairing_kg, fs[col]))  # noqa: E731
    v["c3_11"] = (at("margin_after_TMI_ms"), at("margin_beyond_reserve_ms"), at("margin_beyond_reserve_allowance_ms"))
    v["fair_slope"], v["fair_zero"] = c.slope_ms_per_100kg, c.fairing_kg_at_zero_beyond_allow
    v["fair_max_kg"] = float(fs.fairing_kg.max())
    v["fair_at_max"] = float(fs.margin_beyond_reserve_allowance_ms.iloc[-1])

    q = pd.read_csv(RES / "AE443_MaxQAlpha_cases.csv")
    e = q[(q.case == "envelope") & (q.direction == "headwind") & (q.pct == 95)].iloc[0]
    v["wind_qa"], v["wind_h"], v["wind_maxq"] = e.qa_kPa_deg, e.h_km, e.maxq_kPa

    lt = pd.read_csv(RES / "AE443_Lifetime.csv")
    lt = lt[lt.model.str.startswith("MSIS")]

    def rng(att, h):
        x = lt[(lt.attitude == att) & (lt.h0_km == h)].lifetime_d
        return x.min(), x.max()
    v["lt_tum250"], v["lt_tum200"] = rng("tumbling", 250), rng("tumbling", 200)
    v["lt_end250"], v["lt_end200"] = rng("end_on", 250), rng("end_on", 200)
    v["f107"] = (lt.f107_sfu.min(), lt.f107_sfu.max())

    mp = pd.read_csv(RES / "AE443_MissedPass.csv")
    g = mp.groupby("N")
    v["mp_cost"] = g.d_tmi_vs_N0_ms.max().to_dict()
    v["mp_coast_max"] = g.coast_min.max().to_dict()
    v["mp_min_allow"] = mp[mp.N <= 2].margin_beyond_reserve_allowance_ms.min()
    v["mp_boiloff"] = mp[mp.N <= 2].breakeven_boiloff_kg.min()
    v["mp_days"] = mp.date.nunique()
    opt, edge = mp[mp.case == "optimal"], mp[mp.case != "optimal"]
    for tag, x in (("opt", opt), ("edge", edge)):
        gx = x.groupby("N").coast_min
        v[f"mp_{tag}_c0"] = (gx.min()[0], gx.max()[0])             # nominal coast range [min]
        v[f"mp_{tag}_c2"] = gx.max()[2]                            # nominal coast + 2 revolutions, worst day [min]
        v[f"mp_{tag}_allow"] = x[x.N <= 2].margin_beyond_reserve_allowance_ms.min()
        v[f"mp_{tag}_cost"] = x[x.N <= 2].d_tmi_vs_N0_ms.max()
    v["mp_rev"] = float((opt[opt.N == 1].coast_min.values - opt[opt.N == 0].coast_min.values).mean())

    mc = pd.read_csv(RES / "AE443_DispersionsPO_summary.csv")
    r = mc[(mc["mode"] == "reopt") & (mc.k_sigma == 3)].set_index("case")
    fx = mc[(mc["mode"] == "fixed") & (mc.k_sigma == 3)].set_index("case")
    v["mc_reopt"] = {k: r.loc[k, "p_below_reserve_allow"] * 100 for k in ("Apr 6", "Apr 28", "C3 11")}
    v["mc_fixed"] = {k: fx.loc[k, "p_below_reserve_allow"] * 100 for k in ("Apr 6", "Apr 28", "C3 11")}
    v["mc_noorbit"] = fx.loc["Apr 6", "no_orbit"] / fx.loc["Apr 6", "n"] * 100
    v["mc_3s"] = r.loc["Apr 6", "p_3sigma_low"]

    t = pd.read_csv(RES / "AE443_Sensitivity_tornado.csv")
    adv = np.minimum(t.adverse_ms, t.favourable_ms).clip(upper=0)
    v["rss"] = float(np.sqrt((adv**2).sum()))
    v["s1thr"] = float(t[t.input.str.startswith("Stage-1 thrust")].adverse_ms.iloc[0])
    v["maxq_s1p5"] = float(t[t.input.str.startswith("Stage-1 thrust")].maxq_favourable_kPa.iloc[0])

    # Engine-out on the mass budget (rerun 2026-12-05): per-day latest fatal failure times and the Apr 6 variants.
    d = pd.read_csv(RES / "AE443_EngineOut_daily.csv")
    v["eo_rng"] = {k: (d[f"steered_{k}_latest_fatal_est_s"].min(), d[f"steered_{k}_latest_fatal_est_s"].max())
                   for k in ("TMI", "reserve", "allowance")}
    v["eo_held"] = {k: (d[f"held_{k}_latest_fatal_est_s"].min(), d[f"held_{k}_latest_fatal_est_s"].max())
                    for k in ("reserve", "allowance")}
    v["eo_held_tmi_cons"] = (d.held_TMI_latest_fatal_cons_s.min(), d.held_TMI_latest_fatal_cons_s.max())
    v["eo_latest_day"] = d.loc[d.steered_allowance_latest_fatal_est_s.idxmax(), "date"]
    va = pd.read_csv(RES / "AE443_EngineOutSteered_variants.csv")
    best = va[va.orbit.astype(str) == "True"].groupby(["variant", "t_fail"]).margin_after_TMI_ms.max()
    q1 = best.loc["qa100"].reindex(sorted(va[va.variant == "qa100"].t_fail.unique()))
    v["qa100_noorbit"] = [t for t, m in q1.items() if pd.isna(m)]
    v["qa100_neg"] = [t for t, m in q1.items() if pd.notna(m) and m < 0]
    bad = [t for t, m in q1.items() if pd.isna(m) or m < 0]
    v["qa100_ok_after"] = max(bad) if bad else None
    a6 = d.set_index("date").loc["2033-04-06"]
    nf = best.loc["normal_force"]
    dn = [nf[t] - a6[f"steered_margin_after_TMI_tf{int(t)}_ms"] for t in nf.index
          if f"steered_margin_after_TMI_tf{int(t)}_ms" in a6.index]
    v["nf_dmin"], v["nf_dmax"] = min(dn), max(dn)

    eo = pd.read_csv(RES / "AE443_EngineOutPO_compare.csv")
    piv = eo.pivot_table(index=["case", "t_fail"], columns="model", values="margin_after_TMI_ms")
    dlt = (piv.pitchover - piv.kick).dropna()
    v["eo_dmin"], v["eo_dmax"] = dlt.min(), dlt.max()

    po = pd.read_csv(RES / "AE443_Pitchover_cases.csv").set_index("case")
    v["po_vs_kick"] = po.loc["aresI", "margin_ms"] - po.loc["instant", "margin_ms"]
    v["kick_old"] = po.loc["instant", "kick_deg"]
    v["trim_nom"] = po.loc["aresI", "trim_gimbal_max_deg"]

    nb = json.loads((ROOT / "notebooks" / "AE443_GimbalTrim.ipynb").read_text(encoding="utf-8"))
    txt = "\n".join("".join(o.get("text", [])) for c in nb["cells"] if c["cell_type"] == "code" for o in c.get("outputs", []))
    v["trim_eo"] = float(re.search(r"Worst engine-out trim: ([\d.]+) deg", txt).group(1))
    v["qa_trim_nom"] = float(re.search(r"nominal \(3 engines\) : allowable q·α (\d+)", txt).group(1))
    v["qa_trim_eo"] = float(re.search(r"one engine out\s*: allowable q·α (\d+)", txt).group(1))
    return v


def edits(v):
    """{requirement ID: {column key: new text}} and one reason per ID."""
    w = v["worst"]
    c11 = v["c3_11"]
    E, R = {}, {}

    E["TRAJ-MSN-003"] = dict(notes=f"RLA {v['rla0']:.1f}° vs handbook 271° (≈ 4 min launch time per degree): check handbook frame.")
    R["TRAJ-MSN-003"] = "Note said RLA 270.0°, the statement 269.2°; daily CSV gives the note value."

    E["TRAJ-MSN-004"] = dict(
        ver=f"Full ascent (finite pitch-over) + finite TMI at C3 11 (AE443_Fairing_sweep at the mass-budget "
            f"{B_FAIRING_KG:.0f} kg fairing): "
            f"+{c11[0]:.0f} / +{c11[1]:.0f} / +{c11[2]:.0f} m/s after TMI / beyond the reserve / beyond the reserve "
            f"and allowance.",
        notes=f"Covers Traj-009. Sizing: team mass budget (2026-12-04), fairing {B_FAIRING_KG:.0f} kg flown and "
              f"jettisoned. Fairing mass costs {v['fair_slope']:+.2f} m/s per 100 kg; "
              + (f"margin beyond allowance reaches 0 at a {v['fair_zero']:,.0f} kg fairing."
                 if v["fair_zero"] == v["fair_zero"] else
                 f"margin beyond allowance stays positive to a {v['fair_max_kg']:,.0f} kg fairing "
                 f"(+{v['fair_at_max']:.0f} m/s)."))
    R["TRAJ-MSN-004"] = "Re-run on the mass-budget baseline, fairing in the baseline (2026-12-05)."

    E["TRAJ-MSN-005"] = dict(
        ver=f"Launch time of day for every day of the period (AE443_LaunchPeriod, pad {v['pad']}): one NE opportunity "
            f"per day through the day before {v['first_E']}, due east (90°) from {v['first_E']}; SE azimuths exceed the "
            f"range limit.",
        notes=f"Period opens on the baseline date: {v['edt0']} EDT on {v['d0']}; {v['edt1']} EDT on {v['d1']}. "
              f"Covers Traj-005 (backup dates).")
    R["TRAJ-MSN-005"] = "Launch times moved a few seconds with the LC-48 switch; source is now LaunchPeriod (all days)."

    E["TRAJ-MSN-006"] = dict(
        notes=f"Daily windows are {v['win_min']:.0f}–{v['win_max']:.0f} min across the period with a 10 m/s margin "
              f"budget (AE443_LaunchPeriod §4b). Set the value after the team trade; the requirement needs its own "
              f"basis, not a restatement of the computed window.")
    R["TRAJ-MSN-006"] = "Values from the current daily CSV; MSN-006 basis decision from the Nov 5 audit carried."

    E["TRAJ-MSN-007"] = dict(
        ver=f"Daily margin for every day of the launch period (AE443_LaunchPeriod, finite pitch-over): worst day "
            f"{v['worst_day']}, +{w[0]:.0f} / +{w[1]:.0f} / +{w[2]:.0f} m/s.",
        notes=f"All {v['n_days']} days close beyond the reserve and allowance (+{w[2]:.0f} to +{v['best_allow']:.0f} "
              f"m/s, best {v['best_day']}).")
    R["TRAJ-MSN-007"] = "Pitch-over baseline moved the worst day by −1 m/s."

    E["TRAJ-ASC-001"] = dict(
        req=f"The vehicle shall launch from KSC {v['pad']} on a launch azimuth within the Eastern Range limits of 37° "
            f"to 114°.",
        ver=f"Launch azimuth sin β = cos i / cos φ (Lecture 6 slide 24), φ = {v['lat_gc']:.3f}° geocentric "
            f"(kairos.pad), for each launch-period date (AE443_LaunchPeriod): {v['az0']:.1f}° ({v['d0']}, baseline) "
            f"to 90° ({v['d1']}); flight azimuth over the ground {v['faz0']:.1f}° to 90°.",
        notes="Pad LC-48 is ground operations' decision (2026-11-24, docs/pad_lc48_2026-11-24.md). Limits are from "
              "secondary sources (114° vs 112°). Get the 45th SW primary document. The period opens with a 1.5° hold "
              "above the 37° limit; Apr 1–5 conditional on a range ruling.")
    R["TRAJ-ASC-001"] = "Pad changed LC-39A → LC-48 (2026-11-24)."

    E["TRAJ-ASC-003"] = dict(
        ver=f"Required throttle from TECO mass {v['m_teco']:,.0f} kg and T = {v['T2_kN']:.0f} kN (AE443_Stage2Sim §8c). "
            f"Archimedes minimum throttle 0.65 (engines.toml): margin {v['throttle'] - 0.65:.3f}.",
        notes=f"The 0.65 floor holds 6 g down to {v['m_floor']:,.0f} kg of stage-2 mass, below the "
              f"{v['mf2']:,.0f} kg dry stage, so the 6 g cap can always be held.")
    R["TRAJ-ASC-003"] = "TECO mass re-read from the pitch-over baseline."

    E["TRAJ-ASC-004"] = dict(
        req=f"The ascent shall consist of a vertical rise to T+{v['t_kick']:.0f} s, a constant-rate pitch-over until "
            f"dynamic pressure reaches 150 psf ({v['q_po_kPa']:.2f} kPa), a {v['blend']:.0f} s blend to zero angle of "
            f"attack, and a zero-angle-of-attack gravity turn to stage-1 burnout.",
        ver=f"Ares I pitch-over sequence (docs/pitchover_2026-11-24.md); rate chosen to maximise TMI margin "
            f"(kairos.ascent.baseline_kick): {v['rate']:.4f} °/s, T+{v['t_kick']:.1f} → {v['t_po_trig']:.1f} s, gravity "
            f"turn from T+{v['t_po_end']:.1f} s; peak α {v['alpha_max']:.1f}°, q·α {v['qa_max']:.1f} kPa·deg.",
        notes=f"Replaces the instantaneous {v['kick_old']:.2f}° kick (decided 2026-11-24); margin "
              f"{v['po_vs_kick']:+.2f} m/s vs the kick. Engine-out studies still use the instant kick (pitch-over "
              f"check within ±1.5 m/s, TRAJ-PERF-004).")
    R["TRAJ-ASC-004"] = "Baseline turn is now the finite pitch-over (2026-11-24)."

    E["TRAJ-ASC-005"] = dict(
        ver=f"US76 atmosphere, C_D(Mach) from Lecture 5 slide 57 (flight.baseline). Predicted max-q "
            f"{v['maxq']:.1f} kPa at T+{v['t_maxq']:.1f} s, {v['h_maxq']:.1f} km, Mach {v['M_maxq']:.2f}.",
        notes=f"Structures to set the q limit. Max-q rises to {v['maxq_s1p5']:.1f} kPa at +5 % stage-1 thrust and "
              f"{v['wind_maxq']:.1f} kPa in the 95 % KSC design wind (TRAJ-ASC-006). Optimum is flat, so a lower "
              f"limit costs little margin.")
    R["TRAJ-ASC-005"] = "Added the dispersed and wind max-q values for structures."

    E["TRAJ-ASC-006"] = dict(
        ver=f"Stage 1 re-flown through the 95 % KSC design wind (NASA/TM-2008-215633; kairos.wind, in-plane, point "
            f"mass, no load relief): q·α ≈ {v['wind_qa']:.0f} kPa·deg (headwind, {v['wind_h']:.1f} km), max-q "
            f"{v['wind_maxq']:.1f} kPa (docs/maxqalpha_2026-11-25.md). Gimbal can trim {v['qa_trim_nom']:,.0f} "
            f"kPa·deg on three engines, {v['qa_trim_eo']:,.0f} with one out (AE443_GimbalTrim).",
        notes="Primary wind source now used. No load relief or day-of-launch biasing: upper bound. Structures, not the "
              "gimbal, sets the limit: allowable requested from structures.")
    R["TRAJ-ASC-006"] = "Wind study done 2026-11-25 with the primary source; old secondary-source estimate removed."

    E["TRAJ-ASC-007"] = dict(
        req=f"Stage separation shall occur at T+{v['t_meco']:.1f} s and {v['h_meco']:.1f} km, followed by a [TBD] s "
            f"coast to second-stage ignition.",
        ver=f"Simulated staging state (flight.baseline): MECO T+{v['t_meco']:.1f} s, {v['h_meco']:.1f} km; 4 s coast "
            f"placeholder; stage-2 ignition T+{v['t_ign2']:.1f} s.")
    R["TRAJ-ASC-007"] = "Statement and source updated to the mass-budget baseline (2026-12-05)."

    E["TRAJ-ORB-002"] = dict(
        req=f"The upper stage shall insert into a 250 km circular parking orbit with inclination max(|DLA|, "
            f"{v['lat_gc']:.2f}°) for the launch date ({-v['dla0']:.1f}° on the baseline date).",
        notes=f"Reason: orbit lifetime if the TMI restart fails (kairos.lifetime, NRLMSIS 2.1, F10.7 "
              f"{v['f107'][0]:.0f}–{v['f107'][1]:.0f}): tumbling {v['lt_tum250'][0]:.0f}–{v['lt_tum250'][1]:.0f} d at "
              f"250 km vs {v['lt_tum200'][0]:.0f}–{v['lt_tum200'][1]:.0f} d at 200 km; end-on "
              f"{v['lt_end250'][0]:.0f}–{v['lt_end250'][1]:.0f} d vs {v['lt_end200'][0]:.0f}–{v['lt_end200'][1]:.0f} d "
              f"(docs/lifetime_solar_2026-11-18.md). 250 km costs ≈ 98 m/s vs 200 km; no required lifetime yet; "
              f"revisit before the final review.")
    R["TRAJ-ORB-002"] = "Pad latitude LC-48 (28.44°); lifetime basis from the NRLMSIS study replaces the US76 estimate."

    E["TRAJ-ORB-003"] = dict(
        ver=f"Coast propagated from the simulated insertion state to the solved TMI ignition point (flight.baseline): "
            f"{v['coast']:.1f} min baseline; {v['coast_min']:.1f}–{v['coast_max']:.1f} min across the period in "
            f"AE443_LaunchPeriod ({v['coast_min']:.1f} on {v['coast_min_day']}), which uses the OrbitCalcs 20° "
            f"insertion-arc placeholder.")
    R["TRAJ-ORB-003"] = "Daily coast range from the current CSV."

    co, ce = int(np.ceil(v["mp_opt_c2"])), int(np.ceil(v["mp_edge_c2"]))
    E["TRAJ-ORB-004"] = dict(
        req=f"The launch vehicle shall be able to perform TMI on either of the two revolutions after the nominal TMI "
            f"opportunity with positive performance margin, for parking-orbit coasts of up to {co} min (launch at the "
            f"daily optimal time) and up to {ce} min (launch anywhere in the daily window).",
        ver=f"Missed-pass study (AE443_MissedPass, {v['mp_days']} days, launch at the daily optimal time and at both "
            f"window edges, J2 coast, ignition re-solved against the asymptote). Optimal time: nominal coast "
            f"{v['mp_opt_c0'][0]:.1f}–{v['mp_opt_c0'][1]:.1f} min, two revolutions later ≤ {v['mp_opt_c2']:.1f} min, "
            f"TMI cost ≤ {v['mp_opt_cost']:.1f} m/s, margin beyond reserve and allowance ≥ +{v['mp_opt_allow']:.0f} "
            f"m/s. Window edges: nominal coast {v['mp_edge_c0'][0]:.1f}–{v['mp_edge_c0'][1]:.1f} min, ≤ "
            f"{v['mp_edge_c2']:.1f} min, TMI cost ≤ {v['mp_edge_cost']:.1f} m/s, margin ≥ +{v['mp_edge_allow']:.0f} m/s "
            f"(the lower edge margin is the 10 m/s window budget, TRAJ-MSN-006).",
        notes=f"Replaces 'total coast ≤ 179 min' (two revolutions only, {v['mp_rev']:.1f} min each), which left out the "
              f"nominal coast. Longest coast is a window-open launch (later TMI on the orbit). Coast bounds feed "
              f"boil-off, power and RCS sizing (Propulsion, Avionics). Boil-off not modelled: the margin covers "
              f"≥ {v['mp_boiloff']:,.0f} kg of boil-off before going negative.")
    R["TRAJ-ORB-004"] = ("Now modelled (2026-11-13). Statement restated (Adi, 2026-12-02): coast bound split into "
                         "daily-optimal and any-time-in-window cases, nominal coast included.")

    E["TRAJ-TMI-001"] = dict(
        ver=f"Vis-viva from circular orbit to hyperbola (Lecture 5 slides 26–27; kairos.ascent.tmi_dv): "
            f"{v['tmi_843']:,.0f} m/s at C3 {v['c3_0']:.3f}, {v['tmi_811']:,.0f} m/s at C3 11.")
    R["TRAJ-TMI-001"] = "Source now the code (values unchanged)."

    E["TRAJ-TMI-003"] = dict(
        notes="Values set by the Kairos trajectory-correction Δv budget: asked of the customer team (team request "
              "doc, 2026-11-28). The dispersion Monte Carlo (AE443_DispersionsPO) gives margin only; injection "
              "accuracy not yet an output.")
    R["TRAJ-TMI-003"] = "Status of the customer ask and the MC."

    E["TRAJ-PERF-001"] = dict(
        ver=f"Margin from stage-2 mass at TMI cutoff (flight.baseline, finite pitch-over, {v['pad']}): "
            f"+{v['mrg']:.0f} m/s after TMI, +{v['mrg_res']:.0f} m/s beyond the reserve, +{v['mrg_allow']:.0f} m/s "
            f"beyond the reserve and allowance.",
        notes=f"Replaces Traj-006 ([X]% margin). Reserve is a flight performance reserve for dispersions; residuals "
              f"booked separately as inert mass (2026-11-18). Bounding RSS of the tornado {v['rss']:.0f} m/s vs "
              f"+{w[1]:.0f} beyond reserve on the worst day. Dispersion MC (k = 3, assumed): P(margin < reserve + "
              f"allowance) {v['mc_reopt']['Apr 6']:.1f} / {v['mc_reopt']['Apr 28']:.1f} / "
              f"{v['mc_reopt']['C3 11']:.1f} % (Apr 6 / Apr 28 / C3 11) with stage 1 re-optimised; open-loop stage 1 "
              f"{v['mc_noorbit']:.1f} % no orbit, {v['mc_fixed']['Apr 6']:.0f} / {v['mc_fixed']['Apr 28']:.0f} / "
              f"{v['mc_fixed']['C3 11']:.0f} %. PROP-PERF-003 says ≥ 100 m/s reserve; agree one value.")
    R["TRAJ-PERF-001"] = "Added RSS, dispersion MC and reserve definition (2026-11-18 to 11-29)."

    E["TRAJ-PERF-002"] = dict(
        ver=f"Loss integrals along the simulated trajectory with speed-budget closure (kairos.losses.budget): "
            f"{v['loss_model']:,.0f} m/s modelled (incl. {v['yaw']:.0f} m/s yaw penalty) + 100 m/s allowance = "
            f"{v['loss_model'] + 100:,.0f} m/s.",
        notes=f"Compare totals, not line items: the gravity/steering split depends on frame and guidance. Rotation "
              f"credit = ω R cos φ sin β ({v['v_rot']:.0f} m/s).")
    R["TRAJ-PERF-002"] = "Re-read on the pitch-over baseline (unchanged to 1 m/s)."

    E["TRAJ-PERF-003"] = dict(
        ver=f"Finite pitch-over now modelled (TRAJ-ASC-004): {v['po_vs_kick']:+.2f} m/s vs the instant kick; stage-1 "
            f"air-relative steering {v['steer_air_s1']:.2f} m/s (peak α {v['alpha_max']:.1f}°). Engine start/stop "
            f"ramps not yet modelled.",
        notes="Allowance now covers engine transients, trim and winds (baseline ascent is windless).")
    R["TRAJ-PERF-003"] = "Pitch-over study done; old ≈ 19 m/s steering note was stale."

    rg, hd = v["eo_rng"], v["eo_held"]
    fmt = lambda a: f"T+{a[0]:.0f}–{a[1]:.0f} s"  # noqa: E731
    q100 = (f"at q·α ≤ 100 kPa·deg (Apr 6) failures at "
            + ("/".join(f"T+{t:.0f}" for t in v["qa100_noorbit"]) + " s reach no orbit" if v["qa100_noorbit"]
               else "every failure time reaches orbit")
            + (f", T+{'/'.join(f'{t:.0f}' for t in v['qa100_neg'])} s end below 0" if v["qa100_neg"] else "")
            + (f"; TMI ≥ 0 holds after T+{v['qa100_ok_after']:.0f} s" if v["qa100_ok_after"] else ""))
    E["TRAJ-PERF-004"] = dict(
        notes_replace=[
            ("Open: engine-out gimbal trim vs the 5.8° sim limit (15° engine capability). ", ""),
            ("TMI margin ≥ 0 T+12–22 s; beyond reserve T+32–52 s; beyond reserve + allowance T+45–76 s (latest on "
             "2033-04-26). Held gravity turn (no re-plan): T+108–112 s / T+115–119 s / T+118–133 s.",
             f"TMI margin ≥ 0 {fmt(rg['TMI'])}; beyond reserve {fmt(rg['reserve'])}; beyond reserve + allowance "
             f"{fmt(rg['allowance'])} (latest on {v['eo_latest_day']}). Held gravity turn (no re-plan): TMI fatal "
             f"to between T+60 and T+{v['eo_held_tmi_cons'][1]:.0f} s (no orbit at T+60 s) / {fmt(hd['reserve'])} / "
             f"{fmt(hd['allowance'])}. Mass-budget vehicle, LC-48 (rerun 2026-12-05)."),
            ("at q·α ≤ 100 kPa·deg (Apr 6) failures at T+35/40 s reach no orbit and TMI ≥ 0 holds only after T+45 s",
             q100),
            ("Detection delay 1–2 s and α-rate limit 2–5 °/s cost < 1 m/s; normal force in the EOM is slightly "
             "favourable.",
             f"Detection delay 1–2 s and α-rate limit 2–5 °/s cost < 1 m/s (Charlie's vehicle, 2026-11; not rerun); "
             f"normal force in the EOM changes the best margin by {v['nf_dmin']:+.0f} to {v['nf_dmax']:+.0f} m/s."),
        ],
        notes_append=f" Pitch-over check (rerun 2026-12-05, AE443_EngineOutPO_compare, Apr 6 / Apr 28 / C3 11): best "
                     f"margins within {v['eo_dmin']:+.1f} to {v['eo_dmax']:+.1f} m/s of the instant-kick results; "
                     f"latest fatal failure time unchanged. Gimbal trim along the headline trajectories: worst "
                     f"{v['trim_eo']:.2f}° of 5.8° (AE443_GimbalTrim).")
    R["TRAJ-PERF-004"] = ("Engine-out rerun on the mass budget (2026-12-05): failure-time ranges, q·α 100 and normal-force "
                          "variants regenerated; pitch-over comparison and trim check; gimbal-trim open item closed.")

    E["GNC-002"] = dict(
        ver=f"Stage-1 pitch-over (TRAJ-ASC-004) and stage-2 linear-tangent law (flight.baseline): stage-2 pitch "
            f"{v['th2_0']:.1f}° at ignition to {v['th2_1']:.1f}° at insertion.")
    R["GNC-002"] = "Stage 1 now a pitch-over."

    E["GNC-003"] = dict(notes="Needs pad heading and roll-rate choice (task #40). LC-48 is a clean pad with no fixed "
                              "tower (NASA FS-2021-03-218-KSC): no tower-clearance constraint on the roll start.")
    R["GNC-003"] = "Pad change; tower point from the LC-48 decision doc."

    E["GNC-004"] = dict(notes="Also sets the parking-altitude floor. Dispersion MC exists (AE443_DispersionsPO) but "
                              "reports margin only; insertion dispersions not yet an output.")
    R["GNC-004"] = "MC status."

    E["GNC-008"] = dict(
        ver=f"Quasi-static trim (kairos.trim, AE443_GimbalTrim): nominal pitch-over {v['trim_nom']:.2f}°, worst "
            f"engine-out {v['trim_eo']:.2f}° of the 5.8° limit; allowable q·α {v['qa_trim_nom']:,.0f} kPa·deg "
            f"(three engines) / {v['qa_trim_eo']:,.0f} (one out) vs ≈ {v['wind_qa']:.0f} in the 95 % design wind. "
            f"Dynamic check (slosh, flex, gimbal rate) still to do.",
        notes="Pivot station read off the layout plot; C_N and CP vs Mach are estimates (aero).")
    R["GNC-008"] = "Trim study done (2026-11-13, regenerated 2026-11-28); wind case added."
    return E, R


def sci(x, d=1):
    """1e-05 -> '1×10⁻⁵' (d significant digits, for probabilities in requirement text)."""
    m, e = f"{x:.{d - 1}e}".split("e")
    sup = str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹")
    return f"{m}×10{str(int(e)).translate(sup)}"


def disposal(v):
    """Numbers for the disposal rows (TRAJ-DSP-xxx), from results/AE443_S1Footprint_summary.csv and
    results/AE443_PP_allocation.csv (scripts/s1_footprint.py, scripts/pp_allocation.py)."""
    f = pd.read_csv(RES / "AE443_S1Footprint_summary.csv")
    fx, ro = f[f["mode"] == "fixed"], f[f["mode"] == "reopt"]
    w = fx.loc[fx.min_dist_to_land_km.idxmin()]
    a = pd.read_csv(RES / "AE443_PP_allocation.csv")
    v.update(
        fp_n=int(fx.n.iloc[0]), fp_days=len(fx),
        fp_dr_lo=fx.nom_downrange_km.min(), fp_dr_hi=fx.nom_downrange_km.max(),
        fp_sd_lo=fx.dr_sd_km.min(), fp_sd_hi=fx.dr_sd_km.max(),
        fp_ext_lo=fx.dr_min_km.min(), fp_ext_hi=fx.dr_max_km.max(),
        fp_plo=fx.dr_p_lo_km.min(), fp_phi=fx.dr_p_hi_km.max(), fp_cr=fx.cr_absmax_km.max(),
        fp_short=fx.frac_short_200km.mean() * 100, fp_thr_short=fx.thr1_max_short.max() * 100,
        fp_ro_sd=ro.dr_sd_km.max(), fp_ro_plo=ro.dr_p_lo_km.min(), fp_ro_phi=ro.dr_p_hi_km.max(),
        fp_ro_land=ro.min_dist_to_land_km.min(), fp_fail=int(fx.n_s1_failed.max()),
        fp_us=fx[fx.min_land_name == "United States of America"].min_dist_to_land_km.min(),
        fp_us_day=fx.loc[fx[fx.min_land_name == "United States of America"].min_dist_to_land_km.idxmin(), "date"],
        fp_on_land=int(fx.n_on_land.sum()) + int(ro.n_on_land.sum()),
        fp_worst_day=w.date, fp_worst_land=w.min_land_name, fp_worst_km=w.min_dist_to_land_km,
        fp_worst_nom=w.nom_dist_to_land_km, fp_worst_p01=w.p01_dist_to_land_km,
        fp_nom_min=fx.nom_dist_to_land_km.min(),
        fp_lt200=int((fx.min_dist_to_land_km < 370.4).sum()),
        pp_sigma=a.sigma_ms.iloc[0], pp_first=a.p_first_target.iloc[0], pp_50=a.p_50yr_held.iloc[0],
        pp_sep=a.p_sep_required.iloc[0], pp_sep_alloc=1 - a.p_sep_required.iloc[0], pp_bias_lo=a.bias_km.min(), pp_bias_hi=a.bias_km.max(),
        pp_dv_lo=a.dv_bias_ms.min(), pp_dv_hi=a.dv_bias_ms.max(), pp_dv_day=a.loc[a.dv_bias_ms.idxmax(), "date"],
        pp_cc_lo=a.dv_bias_ccam_credit_ms.min(), pp_cc_hi=a.dv_bias_ccam_credit_ms.max(),
        pp_res=int((a.res_dist < 0.01).sum()), pp_days=len(a),
        pp_b_lo=a.b_km.min(), pp_b_hi=a.b_km.max())
    # 50-year MC (scripts/pp_longterm.py, scripts/pp_longterm_post.py)
    L = pd.read_csv(RES / "AE443_PP_longterm_post.csv")
    Ld, Lp = L[L.date != "POOLED"], L[L.date == "POOLED"].iloc[0]
    w50 = Ld.loc[Ld.p_flux_50k.idxmax()]
    wf = Ld.loc[Ld.first_P_nbody.idxmax()]
    v.update(
        lt_days=len(Ld), lt_n=int(Ld.n.iloc[0]), lt_ntot=int(Lp.n), lt_imp=int(Lp.impacts),
        lt_ret_lo=int(Ld.samples_returning.min()), lt_ret_hi=int(Ld.samples_returning.max()),
        lt_p50_hi=w50.p_flux_50k, lt_p50_day=w50.date, lt_p100_hi=Ld.p_flux_100k.max(),
        lt_u50_lo=Ld.p_flux_50k_up95.min(), lt_u50_hi=Ld.p_flux_50k_up95.max(),
        lt_u100_lo=Ld.p_flux_100k_up95.min(), lt_u100_hi=Ld.p_flux_100k_up95.max(),
        lt_pool50=Lp.p_flux_50k, lt_pool50_u=Lp.p_flux_50k_up95, lt_pool100=Lp.p_flux_100k,
        lt_pool100_u=Lp.p_flux_100k_up95, lt_k50=int(Lp.n_enc_lt_50k), lt_k100=int(Lp.n_enc_lt_100k),
        lt_count_u=1 - 0.05 ** (1 / int(Ld.n.iloc[0])),
        lt_total_hi=v["pp_first"] + v["pp_sep_alloc"] + w50.p_flux_50k,
        lt_f_day=wf.date, lt_f_p=wf.first_P_nbody, lt_f_b05=wf.first_P_boot05, lt_f_b95=wf.first_P_boot95,
        lt_f_minor_nb=wf.first_sd_minor_km_nbody, lt_f_minor_lin=wf.first_sd_minor_km_linear,
        lt_f_others=Ld[Ld.date != wf.date].first_P_nbody.max(),
        lt_epochs=sorted({float(x) for e in Ld.return_epochs_yr.dropna() for x in str(e).split()}))
    return v


def new_rows(v):
    """Rows appended after the last requirement: (ID, tier, text, type, method, verification, source, disposition,
    owner, notes)."""
    v = disposal(v)
    pp_src = ("NASA/SP-20240016475 (PP Handbook) App. 5; NASA-STD-8719.27 Table 4.3; NPR 8715.24 (NODIS expiry "
              "2026-09-24, replacement pending); RFP silent")
    sep_rel = 1 - v["pp_sep"]
    return [
        ("TRAJ-DSP-001", "Tier 2",
         "The spent first stage shall impact the ocean on every day of the launch period, with its 99.73 % dispersed "
         "impact footprint inside the range-approved hazard area and at least [TBD] km from land.",
         "Constraint", "Analysis",
         f"Stage 1 re-flown for {v['fp_n']:,} performance-dispersion samples (k = 3, same draws as the margin MC) on "
         f"all {v['fp_days']} days (scripts/s1_footprint.py, results/AE443_S1Footprint_*.csv); drag-free IIP at "
         f"MECO. Nominal impact {v['fp_dr_lo']:,.0f}–{v['fp_dr_hi']:,.0f} km downrange. Open-loop pitch-over: "
         f"99.73 % of impacts within {v['fp_plo']:+,.0f} / {v['fp_phi']:+,.0f} km downrange of nominal (skewed "
         f"short by low stage-1 thrust; {v['fp_short']:.0f} % fall > 200 km short), crossrange ≤ {v['fp_cr']:.0f} km; "
         f"no sample on land; closest {v['fp_us']:.0f} km from the US coast ({v['fp_us_day']}) and "
         f"{v['fp_worst_km']:.0f} km from {v['fp_worst_land']} ({v['fp_worst_day']}). Re-optimised stage 1 "
         f"(thrust known): {v['fp_ro_plo']:+.0f} / {v['fp_ro_phi']:+.0f} km, ≥ {v['fp_ro_land']:.0f} km from land "
         f"(Apr 6, Apr 28).",
         "LV-024, TRAJ-ASC-001", "Add", "Adi Srikanth",
         f"Hazard-area dimensions and the land stand-off come from the range (Eastern Range). The open-loop "
         f"footprint is ~{v['fp_phi'] - v['fp_plo']:,.0f} km long because stage 1 has no thrust knowledge: the "
         f"stage-1 measured-thrust guidance update (open with propulsion, same item as the dispersion-MC bracket) "
         f"shrinks it to ±{max(-v['fp_ro_plo'], v['fp_ro_phi']):.0f} km. May 12–14: nominal impact 120–190 km from "
         f"Bermuda (Stage1Impact) and samples to {v['fp_worst_km']:.0f} km: waiver, dogleg or drop from the backup "
         f"list. {v['fp_fail']} sample per day from May 6 hits the ground before MECO (thrust cliff, a launch failure, "
         f"excluded). Not modelled: winds, guidance/attitude errors (crossrange), breakup debris; drag shortens the "
         f"nominal point ≤ 40 km (Stage1Impact)."),
        ("TRAJ-DSP-002", "Tier 1",
         "The probability that the launch vehicle upper stage impacts Mars within 50 years of launch shall be less "
         "than 1×10⁻⁴.",
         "Constraint", "Analysis",
         f"Handbook App. 5 method, option B (docs/planetary_protection_2026-11-28.md, docs/disposal_2026-12-02.md): "
         f"linear first-encounter B-plane mapping per day (capture radius b = {v['pp_b_lo']:,.0f}–"
         f"{v['pp_b_hi']:,.0f} km), Eq. 3 event tree, resonance flag. Budget split: first encounter "
         f"{sci(v['pp_first'])} (TRAJ-DSP-003), separation-failure branch {sci(v['pp_sep_alloc'])} (TRAJ-DSP-004), "
         f"50-year term {sci(v['pp_50'])}. 50-year Monte Carlo (scripts/pp_longterm.py, pp_longterm_post.py, "
         f"results/AE443_PP_longterm_*.csv): {v['lt_days']} days × {v['lt_n']:,} samples, n-body (Sun, planets, "
         f"Moon; DE440s) + SRP (tumbling, A/m 0.0154 m²/kg), biased start re-targeted, σ = {v['pp_sigma']:.0f} m/s. "
         f"{v['lt_imp']} impacts in {v['lt_ntot']:,}; {v['lt_ret_lo']}–{v['lt_ret_hi']} samples per day return "
         f"inside Mars' SOI. 50-year term by the flux estimator: ≤ {sci(v['lt_p50_hi'], 2)} per day "
         f"(B_max 50,000 km; worst {v['lt_p50_day']}) / ≤ {sci(v['lt_p100_hi'], 2)} (100,000 km); pooled over the "
         f"{v['lt_days']} days {sci(v['lt_pool50'], 2)} (95 % ≤ {sci(v['lt_pool50_u'], 2)}) / {sci(v['lt_pool100'], 2)} "
         f"(95 % ≤ {sci(v['lt_pool100_u'], 2)}). Per-day 95 % bounds {sci(v['lt_u50_lo'], 2)}–{sci(v['lt_u50_hi'], 2)} / "
         f"{sci(v['lt_u100_lo'], 2)}–{sci(v['lt_u100_hi'], 2)}. Worst-day total at the point estimates: "
         f"{sci(v['lt_total_hi'], 2)} ({v['lt_p50_day']}, 50,000 km), "
         f"{'over' if v['lt_total_hi'] > 1e-4 else 'within'} the 1×10⁻⁴ limit; {sci(v['pp_first'] + v['pp_sep_alloc'] + v['lt_p100_hi'], 2)} "
         f"on the worst day at 100,000 km.",
         pp_src, "Add", "Adi Srikanth",
         f"Policy requirement, not RFP. TBR: the 50-year term is the right size for its {sci(v['pp_50'])} share "
         f"(point estimates at or below it except {v['lt_p50_day']} at 50,000 km) but is not demonstrated: the "
         f"95 % bounds exceed it on most days, and {v['lt_n']:,} samples with no impacts bound a raw count only "
         f"to {sci(v['lt_count_u'])}. Returns cluster at resonant epochs "
         f"({', '.join(f'{y:.1f}' for y in v['lt_epochs'])} yr), so they are not independent and the Poisson bounds "
         f"are optimistic; the flux estimator assumes uniform B inside B_max. {v['lt_days']} of {v['pp_days']} days "
         f"run ({v['pp_res']} sit near a 5:7 / 2:3 resonance). Not modelled: outgassing/venting, asteroids, "
         f"relativity; Cr 1.3 and the tumbling area assumed. Budget split is a trajectory proposal, to be agreed "
         f"with systems."),
        ("TRAJ-DSP-003", "Tier 2",
         f"The launch vehicle shall target TMI to an aim point biased away from Mars such that the upper stage's "
         f"first-encounter impact probability, with no stage manoeuvre credited, is at most {sci(v['pp_first'])} for "
         f"an injection error of {v['pp_sigma']:.0f} m/s (1σ per axis) [TBR: TMI-003].",
         "Performance / Operational", "Analysis",
         f"Bias solved per day (scripts/pp_allocation.py, results/AE443_PP_allocation.csv): "
         f"{v['pp_bias_lo']:,.0f}–{v['pp_bias_hi']:,.0f} km in the B-plane; the spacecraft removes it at an "
         f"estimated {v['pp_dv_lo']:.1f}–{v['pp_dv_hi']:.1f} m/s (worst {v['pp_dv_day']}). n-body check on "
         f"{v['lt_days']} days (results/AE443_PP_longterm_post.csv; Gaussian fit to 1,000 first-encounter B points): "
         f"≤ {sci(v['lt_f_others'], 2)} on the other days, {sci(v['lt_f_p'], 2)} on {v['lt_f_day']} (bootstrap 90 % "
         f"{sci(v['lt_f_b05'], 2)}–{sci(v['lt_f_b95'], 2)}): the narrow axis is {v['lt_f_minor_nb']:,.0f} km vs "
         f"{v['lt_f_minor_lin']:,.0f} km linear.",
         "TRAJ-DSP-002, TRAJ-TMI-003, GNC-005", "Add", "Adi Srikanth",
         f"Interface with the customer: they must accept the bias-removal TCM ({v['pp_dv_hi']:.1f} m/s max; MSL "
         f"precedent ≈ 40,000 km). σ = {v['pp_sigma']:.0f} m/s is a planning value (Adi 2026-12-02) until TMI-003 "
         f"is answered; at 3 m/s the cost roughly doubles (8.9–11 m/s at the 1×10⁻⁴ passive target, results/AE443_PP_bias.csv). Crediting a 3 m/s CCAM at 0.99 reliability would cut the "
         f"cost to {v['pp_cc_lo']:.1f}–{v['pp_cc_hi']:.1f} m/s (TRAJ-DSP-005)."),
        ("TRAJ-DSP-004", "Tier 3",
         f"Spacecraft separation from the upper stage shall succeed with probability ≥ {v['pp_sep']:.5f} [TBR], "
         f"unless analysis shows that a separation failure leaves the stack on the biased trajectory.",
         "Interface", "Analysis / Test",
         f"Allocation from TRAJ-DSP-002: (1 − P(sep)) × P(impact | sep failure) ≤ {sci(v['pp_sep_alloc'])}, "
         f"conservative P(impact | failure) = 1. With the stack staying biased (baseline model) the branch is "
         f"covered by TRAJ-DSP-003 and needs no allocation.",
         "TRAJ-DSP-002, GNC-009, LV-014", "Add", "TBD (Payload Integration / Structures)",
         f"{v['pp_sep']:.5f} (1 failure in {1 / sep_rel:,.0f}) is likely beyond a demonstrable separation "
         f"reliability. The practical close is the operational argument: the spacecraft cannot remove the bias "
         f"while attached, so a failed separation stays on the miss trajectory. Needs Payload Integration to confirm."),
        ("TRAJ-DSP-005", "Tier 3",
         "After spacecraft separation the upper stage shall perform a collision-and-contamination avoidance "
         "manoeuvre of at least [TBD] m/s and vent its remaining propellant (blowdown).",
         "Performance / Operational", "Analysis / Demonstration",
         "Not credited in TRAJ-DSP-003 (event tree run with and without: docs/planetary_protection_2026-11-28.md "
         "§4). CCAM direction: along the fastest miss-growing direction for the day's bias.",
         "TRAJ-DSP-002, GNC-006, GNC-009, PROP-RCS-001", "Keep / Reassign", "TBD (Propulsion)",
         "Needed for recontact avoidance (GNC-009) regardless of planetary protection. Propulsion to give the RCS "
         "Δv, blowdown Δv and their reliabilities; if credited, the bias and spacecraft cost drop (TRAJ-DSP-003)."),
        ("TRAJ-DSP-006", "Tier 2",
         "If the TMI restart fails, the uncontrolled re-entry of the upper stage and attached payload shall have a "
         "human casualty risk of less than 1:10,000.",
         "Constraint", "Analysis",
         "NASA DAS debris-survivability analysis of the stage and payload materials; re-entry from the 250 km "
         "parking orbit (lifetime TRAJ-ORB-002).",
         "NASA-STD-8719.14C; TRAJ-ORB-002", "Keep / Reassign", "TBD (Systems / Structures)",
         "Trajectory provides the orbit and decay time; needs a materials list for DAS. Not started."),
    ]


DECISIONS = [
    ("TRAJ-MSN-006", "Daily-window requirement needs its own basis (still [TBD])."),
    ("TRAJ-ASC-002", "6.0 g cap equals the App. A3 limit: zero transient margin (LV-021 open)."),
    ("GNC-003", "Roll target: 41.2° inertial vs 38.9° over ground."),
    ("Dispositions", "Column H not changed. Candidates: TRAJ-ORB-004 (Add → verified), GNC-008 (Defer / Trade → "
                     "Keep?), TRAJ-ASC-004 stays Revise until the SDR delta is written."),
    ("TRAJ-DSP-002", "Budget split 5e-5 first encounter / 2e-5 separation failure / 3e-5 50-year term is a "
                     "trajectory proposal: agree with systems. The 50-year MC puts the term at about its share but "
                     "cannot demonstrate it (worst-day point estimate and 95 % bounds in the DSP-002 row). Options: accept "
                     "on point estimates, run more samples / all 48 days, or add bias on the late-period days."),
    ("TRAJ-DSP-003", "n-body first-encounter check exceeds the linear design on one day (DSP-003 row): the narrow "
                     "axis is wider in n-body. Re-solve the bias from sampled (not linear) B points before final."),
    ("TRAJ-DSP-003", "σ = 1 m/s planning value until the customer answers TMI-003; customer must accept the "
                     "bias-removal TCM."),
    ("TRAJ-DSP-004", "P(sep) ≥ 0.99998 is unlikely to be demonstrable: close with the 'stack stays biased' "
                     "argument (Payload Integration to confirm)."),
    ("TRAJ-DSP-001", "Land stand-off [TBD] and hazard area from the range. Open-loop footprint comes close to "
                     "Bermuda (May 13) and the US coast (Apr 6), distances in the DSP-001 row: push the stage-1 thrust-update question "
                     "with propulsion, and decide May 12–14."),
    ("Policy", "NPR 8715.24 expired 2026-09-24 on NODIS; replacement pending. Requirement cites the Handbook and "
               "NASA-STD-8719.27."),
    ("Other new rows?", "Candidates not added: required parking-orbit lifetime (drives 250 km), dispersion "
                        "probability criterion (k-σ basis open), fairing mass/jettison."),
]


def main():
    v = gather()
    E, R = edits(v)
    wb = load_workbook(SRC)
    ws = wb["Requirements"]
    rows = {ws[f"A{r}"].value: r for r in range(3, ws.max_row + 1) if ws[f"A{r}"].value}
    log = []
    for rid, cols in E.items():
        r = rows[rid]
        for key, new in cols.items():
            if key == "notes_replace":
                continue
            if key == "notes_append":
                base = ws[f"{COL['notes']}{r}"].value or ""
                if "notes_replace" in cols:
                    pairs = cols["notes_replace"]
                    for a, b_ in ([pairs] if isinstance(pairs[0], str) else pairs):
                        assert a in base, (rid, a)
                        base = base.replace(a, b_)
                key, new = "notes", base + new
            new = MINUS.sub("−", new)
            cell = ws[f"{COL[key]}{r}"]
            old = cell.value
            if old == new:
                continue
            cell.value = new
            cell.fill = FILL
            log.append((rid, ws[f"{COL[key]}2"].value, old, new, R[rid]))

    # ---- new rows (disposal) appended after the last requirement, formatted like it
    from copy import copy
    last = ws.max_row
    while not ws[f"A{last}"].value:
        last -= 1
    for k, rec in enumerate(new_rows(v), 1):
        r = last + k
        for j, val in enumerate(rec):
            src_c, c = ws.cell(row=last, column=j + 1), ws.cell(row=r, column=j + 1)
            c.font, c.border, c.alignment, c.number_format = copy(src_c.font), copy(src_c.border), copy(src_c.alignment), src_c.number_format
            c.value = MINUS.sub("\u2212", val)
            c.fill = FILL
        ws.row_dimensions[r].height = ws.row_dimensions[last].height
        log.append((rec[0], "(new row)", None, rec[2], "Disposal study 2026-12-02 (docs/disposal_2026-12-02.md)."))
    for dv in ws.data_validations.dataValidation:
        col = str(dv.sqref).split(":")[0][0]
        dv.sqref = type(dv.sqref)(f"{col}3:{col}{ws.max_row}")

    srr = wb["SRR Notes"]
    for addr, new in (("B13", "Values come from the code in src/kairos and the generated tables in results/ "
                               "(scripts/requirements_sheet.py builds this sheet); [TBD] where a trade or another "
                               "team's input is pending."),
                      ("B18", "AE443_Fall2026_SLV_RFP.pdf; kairos.flight (baseline: LC-48, finite pitch-over); "
                              "AE443_LaunchPeriod, Stage2Sim, OrbitCalcs, PorkchopPlots, EngineOutSteered, "
                              "MissedPass, GimbalTrim; docs/ decision log.")):
        old = srr[addr].value
        srr[addr].value = new
        srr[addr].fill = FILL
        log.append(("SRR Notes", addr, old, new, "Sources moved from notebooks to src/ and results/."))

    ch = wb.create_sheet("Changes")
    ch["A1"] = f"Changes vs Trajectory_GNC_Requirements_1.xlsx — generated {TODAY} by scripts/requirements_sheet.py"
    ch["A1"].font = Font(bold=True, size=12)
    hdr = ["ID", "Column", "Old", "New", "Why / source"]
    for j, h in enumerate(hdr, 1):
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
    ws["A1"].value = f"{ws['A1'].value} (revised {TODAY})"
    wb.save(OUT)
    print(f"{len(log)} cells changed -> {OUT}")


if __name__ == "__main__":
    main()
