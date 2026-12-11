"""One-page explainer of the propellant-effects cost (autogenous pressurant gas + chilldown):
results/AE443_PropEffects_breakdown.xlsx.

Sheets:
  Breakdown  inputs per tank (propulsion hand calcs) -> gas per kg drained (formula) -> gas mass per tank (formula on
             the burned split) -> why it costs Δv (rocket-equation formulas on the flown masses) -> re-flown costs
  Sensitivity re-flown margins for the propulsion assumptions (results/AE443_PropEffects.csv)
  Notes      assumptions and sources
Blue = data (sourced inputs or flown values), black = formulas. Flown values: flight.baseline, Apr 6, with and without
the effects (kairos.prop_effects defaults). Run scripts/prop_effects.py first (re-flown costs are read from its CSV).
Usage (repo root):  python scripts/prop_effects_breakdown.py
"""
import sys
from pathlib import Path

import pandas as pd
from openpyxl import Workbook

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from kairos import flight, prop_effects as pe            # noqa: E402
from kairos.mission import Mission                       # noqa: E402
from kairos.vehicle import bare_vehicle as baseline_vehicle   # noqa: E402  (effects booked here, not in it)
from engine_out_workbook import f_bold, f_data, f_form, f_norm, f_note, header, put, title, wrap  # noqa: E402

OUT = ROOT / "results" / "AE443_PropEffects_breakdown.xlsx"
CSV = ROOT / "results" / "AE443_PropEffects.csv"


def main():
    hc = pe.HandCalc()
    v0 = baseline_vehicle()
    v1 = pe.apply(v0)
    F0 = flight.baseline(v0, Mission())
    F1 = flight.baseline(v1, Mission(reserve_ms=0.0))
    fr = pe.fractions(hc)
    split = {"S1": pe.stage_split(v0.s1.prop_kg, hc.mr1, *fr["S1"]),
             "S2": pe.stage_split(v0.s2.prop_kg, hc.mr2, *fr["S2"])}
    PE = pd.read_csv(CSV)

    wb = Workbook()
    ws = wb.active; ws.title = "Breakdown"
    title(ws, "Why the propellant effects cost what they do (Apr 6, mass-budget vehicle; collapse factors 1.0, team 2026-12-10)",
          "Blue = sourced input or flown value; black = formula. Source of inputs: propulsion hand calcs "
          "(data/inputs/Kairos_Propulsion_HandCalcs_2026-12-07.xlsx), cells in column H.")
    for col, w in zip("ABCDEFGH", (34, 13, 13, 13, 13, 4, 4, 44)):
        ws.column_dimensions[col].width = w

    # 1. gas per kg drained
    r = 4
    ws.cell(r, 1, "1. Pressurant gas left in the tank per kg of liquid drained:  f = C · p / (ρ · R · T)").font = f_bold
    header(ws, r + 1, ["", "S1 LOX", "S1 LCH4", "S2 LOX", "S2 LCH4", "", "", "sheet cells"])
    rows = [("tank pressure p [Pa, abs]", (hc.p_s1_lox_Pa, hc.p_s1_ch4_Pa, hc.p_s2_lox_Pa, hc.p_s2_ch4_Pa), "Inputs!B64–B67", "#,##0"),
            ("ullage gas temperature T [K]", (hc.T_ull_lox_K, hc.T_ull_ch4_K) * 2, "Inputs!B69, B135", "0"),
            ("gas constant R [J/(kg·K)]", (hc.R_o2, hc.R_ch4) * 2, "Inputs!B9, B10", "0.0"),
            ("liquid density ρ [kg/m³]", (hc.rho_lox, hc.rho_ch4) * 2, "Properties!B7, B8", "0.0"),
            ("collapse factor C [-] (team 2026-12-10; sheet 1.4 / 1.6)", (hc.collapse_lox, hc.collapse_ch4) * 2, "team update (sheet B70, B71 = 1.4 / 1.6)", "0.0")]
    r += 2
    first = r
    for lab, vals, src, fmt in rows:
        put(ws, r, 1, lab, f_norm)
        for j, val in enumerate(vals, 2):
            put(ws, r, j, val, f_data, fmt)
        put(ws, r, 8, src, f_note); r += 1
    put(ws, r, 1, "f = gas per kg drained [%]", f_bold)
    for j, L in enumerate("BCDE", 2):
        p, T, R, rho, C = (f"{L}{first + k}" for k in range(5))
        put(ws, r, j, f"={C}*{p}/({rho}*{R}*{T})", f_form, "0.000%")
    put(ws, r, 8, "methane ≈ 3×: low liquid density → more tank volume per kg drained", f_note)
    r_f = r

    # 2. gas mass
    r += 2
    ws.cell(r, 1, "2. Gas mass at burnout = f × liquid burned from that tank (load biased so both tanks empty together)").font = f_bold
    header(ws, r + 1, ["", "S1 LOX", "S1 LCH4", "S2 LOX", "S2 LCH4", "", "", "note"])
    r += 2
    burned = []
    for st, mr in (("S1", hc.mr1), ("S2", hc.mr2)):
        s = split[st]
        b_f = (s["burned"]) / (1 + mr)
        burned += [mr * b_f, b_f]
    put(ws, r, 1, "liquid burned [kg]", f_norm)
    for j, val in enumerate(burned, 2):
        put(ws, r, j, val, f_data, "#,##0")
    put(ws, r, 8, f"stage loads {v0.s1.prop_kg:,.0f} / {v0.s2.prop_kg:,.0f} kg (budget); engine O/F {hc.mr1} / {hc.mr2}", f_note)
    r_b = r; r += 1
    put(ws, r, 1, "gas mass [kg]", f_bold)
    for j, L in enumerate("BCDE", 2):
        put(ws, r, j, f"={L}{r_b}*{L}{r_f}", f_form, "#,##0")
    r_g = r; r += 1
    put(ws, r, 1, "gas per stage [kg]", f_bold)
    put(ws, r, 2, f"=B{r_g}+C{r_g}", f_form, "#,##0"); put(ws, r, 4, f"=D{r_g}+E{r_g}", f_form, "#,##0")
    put(ws, r, 8, f"model: S1 {split['S1']['gas']:,.1f} kg, S2 {split['S2']['gas']:,.1f} kg", f_note)
    r_gs = r; r += 1
    put(ws, r, 1, "chilldown before TMI [kg]", f_norm); put(ws, r, 4, pe.chilldown_kg(hc), f_data, "0.0")
    put(ws, r, 8, "∫c dT × feed hardware / h_fg (sheet E27)", f_note)
    r_ch = r

    # 3. why it costs
    r += 2
    ws.cell(r, 1, "3. Why it costs Δv: the gas is dead mass at burnout (rocket equation, flown masses)").font = f_bold
    header(ws, r + 1, ["", "no effects", "with effects", "difference", "", "", "", "note"])
    r += 2
    c2, c1 = float(v0.s2.engine.c_ms), float(v0.s1.engine.c_ms)
    put(ws, r, 1, "stage-2 exhaust velocity c₂ [m/s]", f_norm); put(ws, r, 2, c2, f_data, "0.0"); put(ws, r, 3, f"=B{r}", f_form, "0.0")
    put(ws, r, 8, "Isp 365.0 s × g₀", f_note); r_c2 = r; r += 1
    put(ws, r, 1, "stage-2 burnout mass m_f,2 [kg]", f_norm); put(ws, r, 2, float(v0.mf_2), f_data, "#,##0")
    put(ws, r, 3, f"=B{r}+D{r_gs}", f_form, "#,##0"); put(ws, r, 4, f"=C{r}-B{r}", f_form, "+#,##0")
    put(ws, r, 8, "dry incl. payload + PAF; + S2 gas", f_note); r_mf = r; r += 1
    put(ws, r, 1, "mass at TMI cutoff m_TECO [kg]", f_norm); put(ws, r, 2, float(F0["y_end"][4]), f_data, "#,##0")
    put(ws, r, 3, float(F1["y_end"][4]), f_data, "#,##0"); put(ws, r, 4, f"=C{r}-B{r}", f_form, "+#,##0")
    put(ws, r, 8, "flown (flight.baseline, Apr 6)", f_note); r_mt = r; r += 1
    put(ws, r, 1, "margin after TMI = c₂ · ln(m_TECO / m_f,2) [m/s]", f_bold)
    for L in "BC":
        put(ws, r, "BC".index(L) + 2, f"={L}{r_c2}*LN({L}{r_mt}/{L}{r_mf})", f_form, "+0.0")
    put(ws, r, 4, f"=C{r}-B{r}", f_form, "+0.0;-0.0")
    put(ws, r, 8, f"model: {F0['mrg']:+.1f} → {F1['mrg']:+.1f} (S1 gas and chilldown included in m_TECO)", f_note)
    r_m = r; r += 2
    put(ws, r, 1, "rule of thumb, stage 2: cost per kg ≈ c₂ / m_f,2 [m/s per kg]", f_norm)
    put(ws, r, 2, f"=B{r_c2}/B{r_mf}", f_form, "0.000"); put(ws, r, 3, f"=B{r}*D{r_gs}", f_form, "0")
    put(ws, r, 8, "× S2 gas → ≈ m/s (re-flown: see section 4)", f_note); r += 1
    m_meco = float(F0["H"]["m"][-1])
    put(ws, r, 1, "stage-1 burnout mass incl. upper stack [kg]", f_norm); put(ws, r, 2, m_meco, f_data, "#,##0")
    put(ws, r, 8, "flown, at MECO", f_note); r_mb = r; r += 1
    put(ws, r, 1, "rule of thumb, stage 1: cost per kg ≈ c₁ / m_MECO [m/s per kg]", f_norm)
    put(ws, r, 2, f"={c1:.3f}/B{r_mb}", f_form, "0.000"); put(ws, r, 3, f"=B{r}*B{r_gs}", f_form, "0")
    put(ws, r, 8, "a kg on stage 1 is worth ≈ 1/7 of a kg on stage 2", f_note); r += 1

    # 4. re-flown costs
    r += 1
    ws.cell(r, 1, "4. Re-flown cost of each effect alone [m/s] (scripts/prop_effects.py, pitch-over re-optimised)").font = f_bold
    header(ws, r + 1, ["effect", "Apr 6", "Apr 26", "C3 11", "", "", "", "note"])
    r += 2
    labels = {"s2_gas": "S2 pressurant gas", "s1_gas": "S1 pressurant gas", "chill": "chilldown before TMI",
              "all": "all together (baseline for the report)"}
    for var, lab in labels.items():
        put(ws, r, 1, lab, f_bold if var == "all" else f_norm)
        for j, case in enumerate(("Apr 6", "Apr 26", "C3 11"), 2):
            put(ws, r, j, float(PE[(PE.case == case) & (PE.variant == var)].d_mrg.iloc[0]), f_data, "+0.0;-0.0")
        r += 1
    put(ws, r - 1, 8, "≈ the same every day: fixed masses, Δv cost set by stage-2 mass ratio", f_note)
    ws.freeze_panes = "B4"

    # Sensitivity
    w2 = wb.create_sheet("Sensitivity")
    title(w2, "Re-flown margins for the propulsion assumptions [m/s] (results/AE443_PropEffects.csv)",
          "Margin after TMI / beyond the 100 m/s allowance; change = vs no effects. No reserve (Adi 2026-12-10).")
    header(w2, 3, ["case", "variant", "what it is", "S1 gas+stranded [kg]", "S2 gas+stranded [kg]", "after TMI",
                   "beyond allowance", "change"], [9, 18, 52, 12, 12, 10, 11, 9])
    what = {"baseline": "no effects (old vehicle)", "all": "baseline: collapse factors 1.0 (team 2026-12-10)",
            "collapse_sheet": "collapse factors 1.4 / 1.6 (hand-calc sheet as written)",
            "collapse_hi": "collapse factors 2.0 (high end)", "coast_vented": "all + vented coast boil-off (16 min)",
            "pad_lox_1min": "all + 1 min S1 LOX boil-off after topping stops",
            "load_at_engine_mr": "loaded at engine O/F (not biased): stranded liquid on top",
            "s1_gas": "S1 gas only", "s2_gas": "S2 gas only", "chill": "chilldown only"}
    r = 4
    for case in ("Apr 6", "Apr 26", "C3 11"):
        for var in ("baseline", "all", "collapse_sheet", "collapse_hi", "coast_vented", "pad_lox_1min", "load_at_engine_mr"):
            x = PE[(PE.case == case) & (PE.variant == var)].iloc[0]
            put(w2, r, 1, case, f_norm); put(w2, r, 2, var, f_norm); put(w2, r, 3, what[var], f_norm)
            put(w2, r, 4, float(x.s1_unusable), f_data, "#,##0"); put(w2, r, 5, float(x.s2_unusable), f_data, "#,##0")
            put(w2, r, 6, float(x.mrg), f_data, "+0;-0;0")
            put(w2, r, 7, f"=F{r}-100", f_form, "+0;-0;0"); put(w2, r, 8, float(x.d_mrg), f_data, "+0;-0;0")
            r += 1
        r += 1

    w3 = wb.create_sheet("Notes")
    title(w3, "Assumptions and sources")
    notes = [
        ("What the gas is", "Autogenous pressurisation: hot GOX / GCH4 tapped off after the pumps refills the drained "
                            "ullage to hold tank pressure. It stays in the tank and is never burned (sourced: propulsion sheet E5)."),
        ("Booking", "GLOW unchanged: usable propellant down, burnout mass up by the gas mass. Exact if the rated thrust "
                    "and Isp already include the tap-off (inferred, to confirm with propulsion; if not, extra ≈ 0.5 % Isp loss)."),
        ("Load split", "Load biased so both tanks run dry together (assumed; the budget gives stage totals only). At the "
                       "engine O/F the first tank to empty strands the other's liquid: ≈ −522 m/s total (Sensitivity)."),
        ("Biggest uncertainty", "Collapse factors set to 1.0 by the team (2026-12-10); the sheet had 1.4 / 1.6 ('best guess 1.2–2'). C = 1 means no gas cooling or condensation in the ullage: the optimistic limit. See Sensitivity. "
                                "Stage 2 dominates: each 10 % less S2 gas ≈ +20 m/s."),
        ("Coast boil-off", "Zero with closed tanks (sheet: stays below boiling at flight pressure); vented bound ≈ 19 kg."),
        ("Sheet basis", "The hand-calc sheet's own loads and burn times are Charlie-era; the model applies its per-kg "
                        "fractions to the budget loads (reproduces the sheet exactly on its own loads, tests/test_prop_effects.py)."),
        ("Reserve", "Adi 2026-12-10: 250 m/s reserve removed; these effects are modelled on the vehicle; 100 m/s allowance kept."),
    ]
    for i, (k, t) in enumerate(notes, 3):
        w3.cell(i, 1, k).font = f_bold; c = w3.cell(i, 2, t); c.font = f_norm; c.alignment = wrap
        w3.row_dimensions[i].height = 30
    w3.column_dimensions["A"].width = 20; w3.column_dimensions["B"].width = 120
    wb.save(OUT)

    # python cross-check of the formulas
    f_ = [fr["S1"][0], fr["S1"][1], fr["S2"][0], fr["S2"][1]]
    gas = [b * f for b, f in zip(burned, f_)]
    import math
    m0 = c2 * math.log(F0["y_end"][4] / v0.mf_2)
    m1 = c2 * math.log(F1["y_end"][4] / (v0.mf_2 + gas[2] + gas[3]))
    print("f [%]:", " ".join(f"{x*100:.3f}" for x in f_))
    print(f"gas S1 {gas[0]+gas[1]:,.1f} kg (model {split['S1']['gas']:,.1f}), S2 {gas[2]+gas[3]:,.1f} kg (model {split['S2']['gas']:,.1f})")
    print(f"margin {m0:+.1f} -> {m1:+.1f} (model {F0['mrg']:+.1f} -> {F1['mrg']:+.1f})")
    print(f"rule of thumb S2 {c2 / v0.mf_2 * (gas[2]+gas[3]):.0f} m/s, S1 {c1 / m_meco * (gas[0]+gas[1]):.0f} m/s")
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
