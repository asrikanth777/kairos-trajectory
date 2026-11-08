"""Engine-out summary workbook for the team: results/AE443_EngineOut_summary.xlsx.

    python scripts/engine_out_workbook.py

Reads the engine-out CSVs (AE443_EngineOut, AE443_EngineOutSteered runs and survivability), takes the tables from
kairos.engine_out_tables (same code as notebooks/AE443_EngineOutSteered), and re-flies the headline and held
stage-1 trajectories with Stage2Sim (unchanged, via kairos.engine_out.load_stage2sim) for the physics-check, loss-budget
and profile tabs. Margins after TMI are data; beyond-reserve columns, fatal fractions and reliability are live
formulas on the Inputs tab (reserve, allowance, engines, per-engine failure probability).
"""
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.drawing.image import Image
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from kairos import engine_out as eo, engine_out_steer as es, engine_out_tables as eot  # noqa: E402

RES = ROOT / "results"
OUT = RES / "AE443_EngineOut_summary.xlsx"
FIGS = [ROOT / "notebooks" / "figs" / f for f in ("fig_engineoutsteered_1_margin_vs_failure_time.png",
                                                  "fig_engineoutsteered_2_alpha_profiles.png",
                                                  "fig_engineout_1_margin_vs_failure_time.png")]
fb_loss = lambda c3: np.interp(c3, [8.43, 9.7, 10.955], [0.83, 0.87, 0.91])   # m/s, AE443_LaunchPeriod fb_loss

# ---- styles (AE443 workbook conventions: blue data/inputs, black formulas, green links, yellow = enter) ----
F = "Arial"
f_norm, f_bold = Font(name=F, size=10), Font(name=F, size=10, bold=True)
f_title, f_note = Font(name=F, size=13, bold=True), Font(name=F, size=9, italic=True, color="555555")
f_data, f_link, f_form = Font(name=F, size=10, color="0000FF"), Font(name=F, size=10, color="008000"), f_norm
fill_hdr, fill_in = PatternFill("solid", fgColor="DDE4EE"), PatternFill("solid", fgColor="FFFF00")
fill_head = PatternFill("solid", fgColor="EAF1FB")
thin = Side(style="thin", color="B0B7C3")
box = Border(top=thin, bottom=thin, left=thin, right=thin)
wrap = Alignment(wrap_text=True, vertical="top")
center = Alignment(horizontal="center", vertical="center", wrap_text=True)


def title(ws, text, note=None):
    ws["A1"] = text; ws["A1"].font = f_title
    if note:
        ws["A2"] = note; ws["A2"].font = f_note; ws["A2"].alignment = Alignment(wrap_text=False)


def header(ws, row, cols, widths=None):
    for j, h in enumerate(cols, 1):
        c = ws.cell(row, j, h); c.font = f_bold; c.fill = fill_hdr; c.border = box; c.alignment = center
    ws.row_dimensions[row].height = 42
    for j, w in enumerate(widths or [], 1):
        ws.column_dimensions[get_column_letter(j)].width = w


def put(ws, row, col, v, font=f_data, fmt=None):
    if isinstance(v, (float, np.floating)) and not np.isfinite(v):
        v = None
    elif isinstance(v, np.generic):
        v = v.item()
    c = ws.cell(row, col, v); c.font = font; c.border = box
    if fmt:
        c.number_format = fmt
    return c


def df_sheet(wb, name, df, note, fmts=None, widths=12):
    """Raw data tab: header row 3, data from row 4, filter and frozen header."""
    ws = wb.create_sheet(name)
    title(ws, name.replace("_", " "), note)
    header(ws, 3, list(df.columns), [widths] * len(df.columns))
    for i, row in enumerate(df.itertuples(index=False), 4):
        for j, v in enumerate(row, 1):
            put(ws, i, j, v, fmt=(fmts or {}).get(df.columns[j - 1]))
    ws.freeze_panes = "A4"
    ws.auto_filter.ref = f"A3:{get_column_letter(len(df.columns))}{3 + len(df)}"
    return ws


def main():
    t0 = time.time()
    g = eo.load_stage2sim(str(ROOT / "notebooks" / "AE443_Stage2Sim.ipynb"))
    RESERVE, ALLOW = float(g["RESERVE_DV"]), float(g["LOSS_ALLOW"])
    T_BO_NOM = float(g["B"]["H"]["t"][-1])
    daily = pd.read_csv(RES / "AE443_LaunchPeriod_daily.csv").set_index("date")
    CASES = {"Apr 6": (float(daily.loc["2033-04-06", "inc_deg"]), float(daily.loc["2033-04-06", "C3_km2s2"])),
             "Apr 28": (float(daily.loc["2033-04-28", "inc_deg"]), float(daily.loc["2033-04-28", "C3_km2s2"])),
             "C3 11": (float(daily.loc["2033-04-06", "inc_deg"]), 11.0)}
    OLD = pd.read_csv(RES / "AE443_EngineOut_sweep.csv")
    NOMINAL = OLD[OLD.policy == "nominal"].set_index("case")
    KICK = NOMINAL.kick_deg.to_dict()
    SURV = pd.read_csv(RES / "AE443_EngineOut_survivability.csv")
    sw_csv, rf_csv = RES / "AE443_EngineOutSteered_sweep.csv", RES / "AE443_EngineOutSteered_refined.csv"
    SW, RF, RAW = eot.load_runs(sw_csv, rf_csv)
    best = lambda c, tf, s, kinds=eot.PROGRAMS + ("turn",): eot.best(RAW, c, tf, *s, kinds)
    T_FAILS = eot.T_FAILS

    def old_row(c, tf, pol):
        return OLD[(OLD.case == c) & (OLD.t_fail_s == tf) & (OLD.policy == pol)].iloc[0]

    def old_m(c, tf, pol):
        r = old_row(c, tf, pol)
        return float(r.margin_after_TMI_ms) if r.orbit else np.nan

    wb = Workbook()
    # ================= README =================
    ws = wb.active; ws.title = "README"
    title(ws, "AE443 Kairos — stage-1 engine-out: margins, survivability and reliability inputs")
    lines = [
        ("Generated by", "scripts/engine_out_workbook.py from results/AE443_EngineOut_sweep.csv (held / foreknowledge), "
                         "results/AE443_EngineOutSteered_sweep.csv + _refined.csv (steered), "
                         "results/AE443_EngineOut_survivability.csv, and re-flown trajectories (Stage2Sim unchanged). "
                         "Do not hand-edit data tabs; re-run the script. Notebooks: AE443_EngineOut, AE443_EngineOutSteered."),
        ("Question", "One of three stage-1 Raptor 3 engines fails at T+t_f. Can the vehicle still deliver the payload "
                     "to TMI, and with how much margin? Cases: Apr 6 2033 (baseline, C3 8.43), Apr 28 (worst day of the "
                     "launch period, C3 9.78), C3 11 (sizing C3, Apr 6 geometry). Failure times T+10, 20, 40, 60, 90, 120 s."),
        ("Policies", "kick held = nominal gravity turn kept after the failure (no re-steer). kick w/ foreknowledge = "
                     "kick re-chosen knowing the failure (not causal after T+10 s). steered = stage 1 re-steered after "
                     "the failure: thrust rotated by angle of attack α from the air-relative velocity, following one of "
                     "three optimised pitch programs (knots, lintan, rate); stage-2 guidance re-solved in every case."),
        ("Headline setting", "q·α ≤ 200 kPa·deg and α ≤ 20°. Sensitivity: q·α ∈ {200, 400, none} × α ≤ {10, 20, 30}°. "
                             "α_max is a model-validity cap (aero changes with α neglected), not a vehicle limit."),
        ("Margin", "Margin after TMI = Δv left after the TMI burn (impulsive TMI minus finite-burn loss). Reported as "
                   "the triple after TMI / beyond the 250 m/s reserve / beyond reserve + 100 m/s allowance (Inputs tab)."),
        ("Failure model", "Clean shutdown; thrust and mass flow × 2/3; same Isp 341.8 s; no throttle-up; no detection "
                          "delay. Stage 1 only; failures after the T+176.5 s throttle-down not modelled."),
        ("Caveats", "1. Steered results are an upper bound: each program is optimised knowing t_f (real guidance must be "
                    "adaptive). 2. No engine-out trim against the 15° gimbal limit. 3. No attitude-rate limit: α can step "
                    "at t_f (Profiles tab). 4. Aerodynamic normal force not in the equations of motion (checked after the "
                    "fact, Physics_checks). 5. Constant effective Isp. 6. Optimiser not global: early-time steered margins "
                    "are lower bounds on the model optimum. 7. Model-family error ±40 m/s or more."),
        ("Survivability", "Fatal = no orbit or margin below the criterion. Conservative latest fatal time = first simulated "
                          "time from which every later time survives (every earlier failure counted fatal). Estimate = "
                          "linear interpolation across that bracket. Fatal fraction = latest fatal time / nominal "
                          "stage-1 burn time (failure equally likely at any time in the burn)."),
        ("Reliability", "Illustration only: P(success) ≈ 1 − N·p·f (independent engines, single failures). p is "
                        "back-calculated from the teammate's 97.8 % (held results, C3 11, inferred criterion 'after TMI') "
                        "unless you enter your own p in Inputs!B9."),
        ("Colour code", "Blue = data from the runs or sourced inputs. Black = formulas. Green = links to other tabs. "
                        "Yellow = enter a value."),
    ]
    tabs = [("Inputs", "reserve, allowance, engines, failure probability (edit here)"),
            ("Headline", "steered (headline) vs held vs foreknowledge, margin triples per case and failure time"),
            ("Survivability", "latest fatal failure time per case, criterion and policy"),
            ("Reliability", "P(success) from the fatal fractions; p sweep"),
            ("Sensitivity", "steered margin after TMI for all 9 limit settings"),
            ("Programs", "each pitch program alone at the headline setting"),
            ("Trajectory", "headline steered trajectories: burnout, staging, max-q, stage 2"),
            ("Physics_checks", "re-flown headline trajectories: margin reproduces, Δv budget closes, limits, normal force"),
            ("Loss_budget", "stage-1 Δv losses, steered vs held, per case and failure time"),
            ("Profiles", "α, q·α, altitude, q, Mach vs time after the failure (headline, 1 s)"),
            ("Held_EngineOut", "the original AE443_EngineOut table (all policies)"),
            ("Raw_sweep / Raw_refined", "every optimisation run"),
            ("Figures", "notebook figures")]
    r = 3
    for k, v in lines:
        ws.cell(r, 1, k).font = f_bold; c = ws.cell(r, 2, v); c.font = f_norm; c.alignment = wrap
        ws.row_dimensions[r].height = max(15, 15 * (len(v) // 110 + 1)); r += 1
    r += 1; ws.cell(r, 1, "Tabs").font = f_bold; r += 1
    for k, v in tabs:
        ws.cell(r, 1, k).font = f_norm; ws.cell(r, 2, v).font = f_norm; r += 1
    ws.column_dimensions["A"].width = 22; ws.column_dimensions["B"].width = 120

    # ================= Inputs =================
    wi = wb.create_sheet("Inputs")
    title(wi, "Inputs", "Blue: from Stage2Sim / the runs (change only by re-running). Yellow: enter values.")
    header(wi, 3, ["Input", "Value", "Unit", "Source / note"], [40, 14, 10, 90])
    INP = [("Δv reserve held at TECO", RESERVE, "m/s", "Stage2Sim RESERVE_DV (CLAUDE.md baseline)", "0"),
           ("Unmodelled-loss allowance", ALLOW, "m/s", "Stage2Sim LOSS_ALLOW", "0"),
           ("Nominal stage-1 burn time (liftoff to MECO)", T_BO_NOM, "s", "Stage2Sim baseline (3 engines)", "0.0"),
           ("Stage-1 engines", 3, "-", "3× Raptor 3", "0"),
           ("Teammate P(success) given engine-out risk", 0.978, "-",
            "Teammate's worst-day figure (C3 11) from the held AE443_EngineOut results", "0.0%"),
           ("Per-engine failure probability p — your value (optional)", None, "-",
            "Enter p per engine per stage-1 burn to override the implied value below", "0.00%"),
           ("Implied p (reproduces the teammate's 97.8 % from held, C3 11, after TMI)", None, "-",
            "p = (1 − P_team) / (N × fatal fraction held); inferred, not read from the teammate's sheet", "0.00%"),
           ("p used in Reliability", None, "-", "your value if entered, else the implied value", "0.00%")]
    for i, (k, v, u, s, fmt) in enumerate(INP, 4):
        put(wi, i, 1, k, f_norm); put(wi, i, 3, u, f_norm); put(wi, i, 4, s, f_norm)
        put(wi, i, 2, v, f_data, fmt)
    wi["B9"].fill = fill_in
    # B10 implied p: link to Survivability (C3 11, after TMI, held) fatal fraction, filled after that tab is built
    wi["B11"] = '=IF(ISNUMBER(B9),B9,B10)'; wi["B11"].font = f_form; wi["B11"].number_format = "0.00%"
    REF_RES, REF_ALL, REF_TBO, REF_N, REF_R, REF_P = ("Inputs!$B$4", "Inputs!$B$5", "Inputs!$B$6", "Inputs!$B$7",
                                                      "Inputs!$B$8", "Inputs!$B$11")

    # ================= Headline =================
    wh = wb.create_sheet("Headline")
    title(wh, f"Margin after engine-out — steered ({eot.set_lab(eot.HEADLINE)}) vs held vs foreknowledge [m/s]",
          "After TMI is data; beyond reserve (+ allowance) are formulas on Inputs. 'no orbit' = the vehicle does not "
          "reach the parking orbit.")
    cols = ["case", "engine out [T+ s]", "steered: after TMI", "steered: beyond reserve", "steered: beyond res. + allow.",
            "winning program", "from setting (qα / α cap)", "max α [deg]", "max q·α [kPa·deg]", "S2 ignition alt. [km]",
            "held: after TMI", "held: beyond reserve", "held: beyond res. + allow.",
            "foreknowledge: after TMI", "foreknowledge: beyond reserve", "foreknowledge: beyond res. + allow.",
            "steered − held [m/s]", "steered − foreknowledge [m/s]"]
    header(wh, 3, cols, [9, 9, 11, 11, 11, 10, 12, 9, 10, 10, 11, 11, 11, 13, 13, 13, 11, 13])
    r = 4
    triple = lambda col: [f'=IF(ISNUMBER({col}{{r}}),{col}{{r}}-{REF_RES},"no orbit")',
                          f'=IF(ISNUMBER({col}{{r}}),{col}{{r}}-{REF_RES}-{REF_ALL},"no orbit")']
    for c in CASES:
        rows_case = [(tf, best(c, tf, eot.HEADLINE), old_m(c, tf, "kick held"), old_m(c, tf, "kick w/ foreknowledge"))
                     for tf in T_FAILS] + [("nominal", None, float(NOMINAL.loc[c, "margin_after_TMI_ms"]), None)]
        for tf, b, held, fk in rows_case:
            put(wh, r, 1, c, f_norm); put(wh, r, 2, tf if tf != "nominal" else "none (nominal)", f_norm)
            if b is None:                                   # nominal row: no failure, same margin for all policies
                for col in (3, 11, 14):
                    put(wh, r, col, held, f_data, "+0;-0;0")
            else:
                put(wh, r, 3, b.margin if b.orbit else "no orbit", f_data, "+0;-0;0")
                put(wh, r, 6, b.kind, f_data); put(wh, r, 7, "-" if b.kind == "turn" else f"{b.qa} / {b.am:.0f}°", f_data)
                if b.orbit:
                    put(wh, r, 8, b.max_alpha, f_data, "0.0"); put(wh, r, 9, b.max_qa, f_data, "0")
                    put(wh, r, 10, b.s2_ign_km, f_data, "0.0")
                put(wh, r, 11, held if np.isfinite(held) else "no orbit", f_data, "+0;-0;0")
                put(wh, r, 14, fk if np.isfinite(fk) else "no orbit", f_data, "+0;-0;0")
            for base, cs in (("C", (4, 5)), ("K", (12, 13)), ("N", (15, 16))):
                for col, f in zip(cs, triple(base)):
                    put(wh, r, col, f.format(r=r), f_form, "+0;-0;0")
            put(wh, r, 17, f'=IF(AND(ISNUMBER(C{r}),ISNUMBER(K{r})),C{r}-K{r},"-")', f_form, "+0;-0;0")
            put(wh, r, 18, f'=IF(AND(ISNUMBER(C{r}),ISNUMBER(N{r})),C{r}-N{r},"-")', f_form, "+0;-0;0")
            r += 1
    wh.freeze_panes = "C4"

    # ================= Survivability =================
    wsv = wb.create_sheet("Survivability")
    title(wsv, "Survivability — latest fatal engine-out time [s after liftoff]",
          "Fatal = no orbit or margin below the criterion. Conservative / estimate / bracket are data "
          "(kairos.engine_out_tables.latest_fatal); fractions are formulas on the nominal burn time (Inputs).")
    cols = ["case", "criterion", "threshold [m/s]", "policy", "setting", "latest fatal, conservative [s]",
            "latest fatal, estimate [s]", "bracket low [s]", "bracket high [s]", "fatal fraction, conservative",
            "fatal fraction, estimate", "survivable fraction, conservative", "non-monotonic", "note"]
    header(wsv, 3, cols, [9, 22, 10, 24, 20, 12, 12, 10, 10, 11, 11, 11, 10, 48])
    sv_row = {}
    for i, s in enumerate(SURV.itertuples(index=False), 4):
        put(wsv, i, 1, s.case, f_norm); put(wsv, i, 2, s.criterion, f_norm)
        put(wsv, i, 3, s.threshold_ms, f_data, "0"); put(wsv, i, 4, s.policy, f_norm); put(wsv, i, 5, s.setting, f_norm)
        put(wsv, i, 6, s.latest_fatal_conservative_s, f_data, "0.0"); put(wsv, i, 7, s.latest_fatal_estimate_s, f_data, "0.0")
        put(wsv, i, 8, s.bracket_lo_s, f_data, "0"); put(wsv, i, 9, s.bracket_hi_s, f_data, "0.0")
        put(wsv, i, 10, f"=F{i}/{REF_TBO}", f_form, "0.0%")
        put(wsv, i, 11, f'=IF(ISNUMBER(G{i}),G{i}/{REF_TBO},"-")', f_form, "0.0%")
        put(wsv, i, 12, f"=1-J{i}", f_form, "0.0%")
        put(wsv, i, 13, "yes" if s.non_monotonic else "no", f_data)
        put(wsv, i, 14, s.note if isinstance(s.note, str) else "", f_norm)
        sv_row[(s.case, s.criterion, s.policy)] = i
    wsv.freeze_panes = "F4"; wsv.auto_filter.ref = f"A3:N{3 + len(SURV)}"
    # compact view: steered headline vs held
    r0 = 6 + len(SURV)
    wsv.cell(r0, 1, "Compact view — conservative latest fatal time [s] (estimate in brackets), links to the table above").font = f_bold
    header(wsv, r0 + 1, ["case", "criterion", "held", "steered headline", "steered tightest", "steered loosest",
                         "held: est.", "steered headline: est."])
    rr = r0 + 2
    crits = list(dict.fromkeys(SURV.criterion))
    for c in CASES:
        for crit in crits:
            put(wsv, rr, 1, c, f_norm); put(wsv, rr, 2, crit, f_norm)
            for col, pol in zip((3, 4, 5, 6), ("kick held (AE443_EngineOut)", "steered headline", "steered tightest",
                                               "steered loosest")):
                put(wsv, rr, col, f"=F{sv_row[(c, crit, pol)]}", f_link, "0")
            put(wsv, rr, 7, f'=G{sv_row[(c, crit, "kick held (AE443_EngineOut)")]}', f_link, "0")
            put(wsv, rr, 8, f'=G{sv_row[(c, crit, "steered headline")]}', f_link, "0")
            rr += 1
    i_held = sv_row[("C3 11", "after TMI", "kick held (AE443_EngineOut)")]
    wi["B10"] = f"=(1-{REF_R})/({REF_N}*Survivability!J{i_held})"; wi["B10"].font = f_link
    wi["B10"].number_format = "0.00%"

    # ================= Reliability =================
    wr = wb.create_sheet("Reliability")
    title(wr, "Reliability illustration — P(success) ≈ 1 − N·p·f (not a reliability analysis)",
          "N, p from Inputs (enter your own p in Inputs!B9). f = fatal fraction from Survivability. Independent engines, "
          "single failures, failure equally likely over the burn, any failure contained (clean shutdown).")
    header(wr, 3, ["case", "criterion", "policy", "fatal fraction, conservative", "P(success), conservative",
                   "fatal fraction, estimate", "P(success), estimate", "P(failure) from engine-out, conservative"],
           [9, 24, 26, 13, 13, 13, 13, 15])
    for i, s in enumerate(SURV.itertuples(index=False), 4):
        j = sv_row[(s.case, s.criterion, s.policy)]
        put(wr, i, 1, s.case, f_norm); put(wr, i, 2, s.criterion, f_norm); put(wr, i, 3, s.policy, f_norm)
        put(wr, i, 4, f"=Survivability!J{j}", f_link, "0.0%")
        put(wr, i, 5, f"=1-{REF_N}*{REF_P}*D{i}", f_form, "0.00%")
        put(wr, i, 6, f"=Survivability!K{j}", f_link, "0.0%")
        put(wr, i, 7, f'=IF(ISNUMBER(F{i}),1-{REF_N}*{REF_P}*F{i},"-")', f_form, "0.00%")
        put(wr, i, 8, f"=1-E{i}", f_form, "0.00%")
    wr.freeze_panes = "D4"; wr.auto_filter.ref = f"A3:H{3 + len(SURV)}"
    r0 = 6 + len(SURV)
    P_GRID = [0.005, 0.01, 0.015, 0.02, 0.03, 0.05]
    wr.cell(r0, 1, "P(success), conservative, vs per-engine failure probability p — C3 11 (worst case)").font = f_bold
    header(wr, r0 + 1, ["criterion", "policy", "fatal fraction"] + [f"p = {p:.1%}" for p in P_GRID])
    for k, p in enumerate(P_GRID):
        put(wr, r0 + 2, 4 + k, p, f_data, "0.0%"); wr.cell(r0 + 2, 4 + k).fill = fill_in
    wr.cell(r0 + 2, 3, "p (edit) →").font = f_note
    rr = r0 + 3
    for crit in crits:
        for pol in ("kick held (AE443_EngineOut)", "steered headline", "steered tightest", "steered loosest"):
            j = sv_row[("C3 11", crit, pol)]
            put(wr, rr, 1, crit, f_norm); put(wr, rr, 2, pol, f_norm)
            put(wr, rr, 3, f"=Survivability!J{j}", f_link, "0.0%")
            for k in range(len(P_GRID)):
                cl = get_column_letter(4 + k)
                put(wr, rr, 4 + k, f"=1-{REF_N}*{cl}${r0 + 2}*$C{rr}", f_form, "0.00%")
            rr += 1

    # ================= Sensitivity / Programs =================
    wsn = wb.create_sheet("Sensitivity")
    settings = [(q, a) for q in eot.QA_SET for a in eot.AM_SET]
    title(wsn, "Steered margin after TMI [m/s] for every limit setting (envelope: best over equal-or-tighter settings)",
          "Where a row stops changing with α cap, the cap is not binding. Winning program in the lower table.")
    header(wsn, 3, ["case", "engine out [T+ s]"] + [eot.set_lab(s) for s in settings], [9, 9] + [13] * 9)
    r = 4
    for c in CASES:
        for tf in T_FAILS:
            put(wsn, r, 1, c, f_norm); put(wsn, r, 2, tf, f_norm)
            for k, s in enumerate(settings):
                b = best(c, tf, s)
                put(wsn, r, 3 + k, b.margin if b.orbit else "no orbit", f_data, "+0;-0;0")
                put(wsn, r + 20, 3 + k, f"{b.kind}" + ("" if b.kind == "turn" else f" ({b.qa}/{b.am:.0f}°)"), f_data)
            put(wsn, r + 20, 1, c, f_norm); put(wsn, r + 20, 2, tf, f_norm)
            r += 1
    wsn.cell(22, 1, "Winning program (and the setting row it came from)").font = f_bold
    header(wsn, 23, ["case", "engine out [T+ s]"] + [eot.set_lab(s) for s in settings])
    wsn.freeze_panes = "C4"

    wp = wb.create_sheet("Programs")
    title(wp, f"Each pitch program alone at the headline setting ({eot.set_lab(eot.HEADLINE)}): margin after TMI [m/s]",
          "knots: α at t_f, mid-burn and burnout, linear between. lintan: linear-tangent pitch from t_f. rate: constant "
          "pitch rate for a duration, then gravity turn. turn: α = 0 (= held). Parameters in the lower table.")
    kinds = eot.PROGRAMS + ("turn",)
    header(wp, 3, ["case", "engine out [T+ s]"] + list(kinds) + ["best"], [9, 9, 11, 11, 11, 11, 11])
    r = 4
    for c in CASES:
        for tf in T_FAILS:
            put(wp, r, 1, c, f_norm); put(wp, r, 2, tf, f_norm)
            for k, kind in enumerate(kinds):
                b = best(c, tf, eot.HEADLINE, (kind,))
                put(wp, r, 3 + k, b.margin if b.orbit else "no orbit", f_data, "+0;-0;0")
            put(wp, r, 7, f'=IF(COUNT(C{r}:F{r})>0,MAX(C{r}:F{r}),"no orbit")', f_form, "+0;-0;0")
            r += 1
    r += 2
    wp.cell(r, 1, "Optimised parameters at the headline setting (knots: α0 α1 α2 [deg]; lintan: θ0 [deg], k [1e-2/s]; "
                  "rate: rate [deg/s], duration [s])").font = f_bold
    r += 1
    header(wp, r, ["case", "engine out [T+ s]", "knots", "lintan", "rate"])
    r += 1
    for c in CASES:
        for tf in T_FAILS:
            put(wp, r, 1, c, f_norm); put(wp, r, 2, tf, f_norm)
            for k, kind in enumerate(eot.PROGRAMS):
                b = best(c, tf, eot.HEADLINE, (kind,))
                put(wp, r, 3 + k, b.params if b.orbit else "no orbit", f_data)
            r += 1

    # ================= re-fly: Trajectory, Physics_checks, Loss_budget, Profiles =================
    traj, pc, lb, prof = [], [], [], []
    veh = g["vehicle"]()
    for c, (inc, c3) in CASES.items():
        eo.set_case(g, inc); g["KICK_CASE"] = KICK[c]
        for tf in T_FAILS:
            b = best(c, tf, eot.HEADLINE)
            for policy in ("steered", "held"):
                if policy == "steered":
                    kind = None if b.kind == "turn" else b.kind
                    params = None if kind is None else tuple(float(v) for v in b.params.split())
                    qa = None if (kind is None or b.qa == "none") else float(b.qa)
                    am = b.am if kind else es.ALPHA_MAX_DEG
                else:
                    kind, params, qa, am = None, None, None, es.ALPHA_MAX_DEG
                R, H = es.fly(g, tf, kind, params, qa, None, am)
                if H is None:
                    lb.append(dict(case=c, t_fail=tf, policy=policy, note="hit the ground")); continue
                L = es.loss_budget(g, H, veh)
                m = np.nan
                if R is not None:
                    s = eo.summarize(g, R, KICK[c], c3)
                    m = s["dv_avail_ms"] - s["tmi_dv_ms"] - fb_loss(c3)
                lb.append(dict(case=c, t_fail=tf, policy=policy, program=b.kind if policy == "steered" else "turn",
                               orbit=R is not None, margin_after_TMI=m, ideal=L["ideal"], gravity=L["gravity"],
                               drag=L["drag"], steering=L["steering"], kick=L["kick"], dV=L["dV"], closure=L["closure"],
                               t_bo=H["t"][-1], meco_h_km=H["h"][-1] / 1e3, meco_gam_air=H["gam"][-1],
                               meco_vi=H["v_i"][-1], note=""))
                if policy != "steered" or R is None:
                    continue
                n2, n4 = es.normal_force_g(g, H, 2.0), es.normal_force_g(g, H, 4.0)
                iq = 1 + int(np.argmax(H["q"][1:]))
                pc.append(dict(case=c, t_fail=tf, program=b.kind, setting=f"{b.qa} / {b.am:.0f}°", margin_csv=b.margin,
                               margin_rerun=m, diff=m - b.margin, max_alpha=np.abs(H["alpha_deg"]).max(), alpha_cap=20.0,
                               max_qa=H["qalpha_kPa_deg"].max(), qa_limit=200.0, closure=L["closure"],
                               ideal_minus_rocket_eq=L["ideal"] - L["rocket_eq"], N_CNa2=n2.max(), N_CNa4=n4.max()))
                traj.append(dict(case=c, t_fail=tf, program=b.kind, t_bo=H["t"][-1], extra_burn=H["t"][-1] - T_BO_NOM,
                                 meco_h_km=H["h"][-1] / 1e3, meco_vi=H["v_i"][-1], meco_gam_air=H["gam"][-1],
                                 maxq_kPa=H["q"][iq] / 1e3, t_maxq=H["t"][iq], s2_ign_km=s["s2_ign_h_m"] / 1e3,
                                 s2_burn=s["s2_burn_s"], pitch_seco=s["pitch_seco_deg"], dv_avail=s["dv_avail_ms"],
                                 tmi_dv=s["tmi_dv_ms"], margin=m))
                k = H["t"] > tf + 1e-9
                tg = np.arange(np.ceil(tf), np.floor(H["t"][k][-1]) + 1, 1.0)
                cols_ = {n: np.interp(tg, H["t"][k], y[k]) for n, y in (("alpha", H["alpha_deg"]),
                                                                         ("qa", H["qalpha_kPa_deg"]), ("h", H["h"] / 1e3),
                                                                         ("q", H["q"] / 1e3), ("mach", H["mach"]))}
                for i_, t_ in enumerate(tg):
                    prof.append(dict(case=c, t_fail=tf, program=b.kind, t=t_, alpha=cols_["alpha"][i_],
                                     qa=cols_["qa"][i_], h=cols_["h"][i_], q=cols_["q"][i_], mach=cols_["mach"][i_]))
    del g["KICK_CASE"]
    PC = pd.DataFrame(pc)
    assert (PC["diff"].abs() < 1.0).all() and (PC.closure.abs() < 1.0).all(), PC
    assert (PC.max_alpha <= 20.0 + 1e-9).all() and (PC.max_qa <= 200.0 + 1e-6).all()

    wt = wb.create_sheet("Trajectory")
    title(wt, f"Headline steered trajectories ({eot.set_lab(eot.HEADLINE)}) — re-flown",
          f"Nominal stage-1 burnout T+{T_BO_NOM:.1f} s. γ = air-relative flight-path angle at MECO. Stage-2 pitch at SECO "
          "from the re-solved linear-tangent guidance.")
    tcols = ["case", "engine out [T+ s]", "program", "MECO [T+ s]", "extra S1 burn [s]", "MECO alt. [km]",
             "MECO inertial speed [m/s]", "MECO γ air [deg]", "max-q [kPa]", "max-q time [T+ s]", "S2 ignition alt. [km]",
             "S2 burn [s]", "S2 pitch at SECO [deg]", "Δv available after insertion [m/s]", "TMI Δv [m/s]",
             "margin after TMI [m/s]"]
    header(wt, 3, tcols, [9, 9, 9, 10, 10, 10, 11, 10, 9, 10, 10, 9, 10, 13, 10, 11])
    fm = ["", "0", "", "0.0", "+0.0;-0.0", "0.0", "0", "+0.00;-0.00", "0.0", "0.0", "0.0", "0.0", "+0.00;-0.00", "0", "0", "+0;-0"]
    for i, d in enumerate(traj, 4):
        for j, v in enumerate(d.values(), 1):
            put(wt, i, j, v, f_data if j > 3 else f_norm, fm[j - 1] or None)
    wt.freeze_panes = "D4"

    wc = wb.create_sheet("Physics_checks")
    title(wc, "Physics checks on the re-flown headline trajectories (all pass; the script asserts them)",
          "Margin reproduces the CSV; stage-1 inertial Δv budget closes (ideal = Δ|v| − kick + gravity + drag + steering) "
          "and ideal = rocket equation; α and q·α within limits; neglected normal force N/(m g0) = q S C_Nα α/(m g0) "
          "for C_Nα = 2 and 4 per rad vs the 2.0 g lateral limit (RFP App. A3).")
    ccols = ["case", "engine out [T+ s]", "program", "setting", "margin from CSV [m/s]", "margin re-flown [m/s]",
             "difference [m/s]", "max α [deg]", "α cap [deg]", "max q·α [kPa·deg]", "q·α limit [kPa·deg]",
             "budget closure [m/s]", "ideal − rocket eq. [m/s]", "max N/(m g0), C_Nα 2", "max N/(m g0), C_Nα 4",
             "lateral limit [g]", "all checks pass"]
    header(wc, 3, ccols, [9, 9, 9, 10, 11, 11, 10, 9, 8, 10, 10, 10, 10, 11, 11, 9, 10])
    fm = ["", "0", "", "", "+0.00;-0.00", "+0.00;-0.00", "0.000", "0.00", "0", "0.0", "0", "0.000", "0.000", "0.000", "0.000"]
    for i, d in enumerate(pc, 4):
        for j, v in enumerate(d.values(), 1):
            put(wc, i, j, v, f_data if j > 4 else f_norm, fm[j - 1] or None)
        put(wc, i, 16, 2.0, f_data, "0.0")
        put(wc, i, 17, f'=IF(AND(ABS(G{i})<1,H{i}<=I{i}+1E-9,J{i}<=K{i}+1E-6,ABS(L{i})<1,ABS(M{i})<1,O{i}<P{i}),"yes","NO")',
            f_form)
    wc.freeze_panes = "E4"

    wl = wb.create_sheet("Loss_budget")
    title(wl, "Stage-1 Δv budget [m/s], steered (headline) vs held, re-flown",
          "Inertial frame: ideal ∫T/m dt = Δ|v| − kick + gravity + drag + steering (closure ≈ 0). 'steering' is measured "
          "against the inertial velocity, which carries Earth's rotation, so it is large even nominally. Held cases that "
          "reach no orbit still have a stage-1 burnout (low, descending): that is why they fail.")
    lcols = ["case", "engine out [T+ s]", "policy", "program", "orbit", "margin after TMI", "ideal ∫T/m dt", "gravity loss",
             "drag loss", "steering loss", "kick Δ|v|", "Δ|v|", "closure", "MECO [T+ s]", "MECO alt. [km]",
             "MECO γ air [deg]", "MECO inertial speed"]
    header(wl, 3, lcols, [9, 9, 9, 9, 7, 10, 10, 10, 9, 10, 9, 9, 8, 9, 9, 9, 10])
    fm = ["", "0", "", "", "", "+0;-0", "0", "0", "0.0", "0", "0.0", "0", "0.00", "0.0", "0.0", "+0.0;-0.0", "0"]
    for i, d in enumerate(lb, 4):
        vals = [d.get(k) for k in ("case", "t_fail", "policy", "program", "orbit", "margin_after_TMI", "ideal", "gravity",
                                   "drag", "steering", "kick", "dV", "closure", "t_bo", "meco_h_km", "meco_gam_air", "meco_vi")]
        if vals[5] is not None and not np.isfinite(vals[5]):
            vals[5] = "no orbit"
        for j, v in enumerate(vals, 1):
            put(wl, i, j, v, f_data if j > 4 else f_norm, fm[j - 1] or None)
    wl.freeze_panes = "E4"; wl.auto_filter.ref = f"A3:Q{3 + len(lb)}"

    df_sheet(wb, "Profiles", pd.DataFrame(prof).rename(columns=dict(
        t_fail="engine out [T+ s]", t="t [T+ s]", alpha="α [deg]", qa="q·α [kPa·deg]", h="altitude [km]", q="q [kPa]",
        mach="Mach")), f"Headline steered trajectories ({eot.set_lab(eot.HEADLINE)}), 1 s after the failure to MECO. "
                       "Use the filter on case / engine-out time. α steps at t_f: no attitude-rate limit modelled.",
        fmts={"α [deg]": "0.00", "q·α [kPa·deg]": "0.0", "altitude [km]": "0.00", "q [kPa]": "0.00", "Mach": "0.00"})

    df_sheet(wb, "Held_EngineOut", OLD, "results/AE443_EngineOut_sweep.csv (AE443_EngineOut, unchanged): nominal, kick "
                                        "held and kick w/ foreknowledge per case and failure time.")
    raw_cols = ["case", "t_fail", "kind", "qa_max", "alpha_max", "params", "orbit", "margin_after_TMI_ms",
                "margin_beyond_reserve_ms", "margin_beyond_allowance_ms", "max_alpha_deg", "max_qalpha_kPa_deg",
                "maxq_Pa", "t_maxq_s", "t_bo_s", "meco_h_m", "meco_vi_ms", "s2_ign_h_m", "s2_burn_s", "pitch_seco_deg",
                "dv_avail_ms", "tmi_dv_ms", "inc_deg", "c3", "kick_deg"]
    df_sheet(wb, "Raw_sweep", pd.read_csv(sw_csv)[raw_cols],
             "results/AE443_EngineOutSteered_sweep.csv: every run, optimised independently from a start grid.")
    df_sheet(wb, "Raw_refined", pd.read_csv(rf_csv)[raw_cols + ["optimiser"]],
             "results/AE443_EngineOutSteered_refined.csv: T+10–60 s re-optimised (continuation over α cap + restarts).")

    wf = wb.create_sheet("Figures")
    title(wf, "Figures (from the notebooks)")
    row = 3
    for p in FIGS:
        if p.exists():
            wf.cell(row, 1, p.name).font = f_bold
            img = Image(str(p)); sc = 900 / img.width; img.width, img.height = img.width * sc, img.height * sc
            wf.add_image(img, f"A{row + 1}"); row += int(img.height / 20) + 4

    for w in wb.worksheets:
        w.sheet_view.zoomScale = 90
    wb.calculation.fullCalcOnLoad = True
    wb.save(OUT)
    print(f"wrote {OUT.relative_to(ROOT)} in {time.time() - t0:.0f} s: tabs {', '.join(wb.sheetnames)}")
    print(f"physics checks: max |margin diff| {PC['diff'].abs().max():.3f} m/s, max |closure| {PC.closure.abs().max():.3f} m/s")


if __name__ == "__main__":
    main()
