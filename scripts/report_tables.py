"""LaTeX table rows for the report section "Trajectory and Vehicle Performance" (report_section.md), generated from
the baseline so no number is hand-typed (CLAUDE.md). Baseline since 2026-12-10: baseline_vehicle() / Mission()
(12-10 budget, propellant effects booked, reserve 0, 35 kPa max-q throttle), Apr 6 2033 (baseline day, C3 8.43).

Tables (results/AE443_report_tables.tex, and Markdown in results/AE443_report_tables.md):
  timeline   Flight event timeline: event, time, altitude, inertial velocity, trigger (from flight.baseline()).
  dv_budget  Delta-V budget: required (to orbit, TMI, chilldown) vs capability (rocket equation per stage), margin
             after TMI, beyond the 100 m/s allowance; the 3-sigma dispersion line reads results/AE443_DispersionsPO_summary.csv
             if present (reopt, k = 3: 3 x SD of the Apr 6 case), else Mission().disp_3sigma_ms (assumed).
Usage (repo root): python scripts/report_tables.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from kairos import flight, losses                       # noqa: E402

OUT = ROOT / "results" / "AE443_report_tables.tex"
OUT_MD = ROOT / "results" / "AE443_report_tables.md"


def fmt(x, nd=0):
    return "--" if x is None or (isinstance(x, float) and not np.isfinite(x)) else f"{x:,.{nd}f}".replace(",", "{,}")


def timeline(F):
    ev = pd.read_csv(ROOT / "results" / "AE443_Nominal_events.csv")
    ev = ev[ev.t_s.notna()].set_index("event")
    mis, veh = F["mis"], F["veh"]
    trig = {
        "liftoff": "Ignition of 3 Raptor 3; T/W " + f"{veh.s1.engine.thrust_N / (veh.m0_1 * 9.80665):.2f}",
        "pitch-over start": f"End of vertical rise (T+{mis.t_kick_s:.0f} s); constant pitch rate {F['KICK']:.3f} deg/s",
        "max q": f"Peak dynamic pressure; held at {mis.q_limit_Pa / 1e3:.0f} kPa by the stage-1 throttle bucket",
        "MECO": "Stage-1 propellant depleted (full thrust; peak axial 5.5 g)",
        "stage-2 ignition": f"MECO + {mis.t_stage_s:.0f} s coast and separation",
        "fairing jettison": f"Free-molecular heating $\\tfrac{{1}}{{2}}\\rho V^3$ below {mis.q_fm_jettison_Wm2:,.0f} W/m$^2$",
        "SECO-1 / parking-orbit insertion": f"Circular {mis.h_target_m / 1e3:.0f} km orbit (energy cutoff, linear-tangent guidance)",
        "TMI ignition": "Coast to the departure-asymptote ignition point",
        "TMI cutoff (TECO)": f"C3 = {mis.c3_km2s2:.2f} km$^2$/s$^2$ reached; stage 2 throttled to hold 6 g",
        # spacecraft separation omitted: its time (TECO + t_sep_delay_s) is a placeholder, set by payload integration
    }
    rows = []
    for name, tr in trig.items():
        r = ev.loc[name]
        rows.append(f"{name[0].upper() + name[1:]} & {fmt(r.t_s, 1)} & {fmt(r.alt_km, 1)} & {fmt(r.v_inertial_ms)} & {tr}\\\\")
    return rows


def dv_budget(F):
    b = losses.budget(F)
    veh, mis = F["veh"], F["mis"]
    dv1 = veh.s1.engine.c_ms * np.log(veh.m0_1 / veh.mf_1)
    dv2 = b["dv_vehicle"] - dv1
    to_orbit = (b["v_ins"] - b["v_rot"]) + b["gravity"] + b["drag"] + b["steering"] + b["yaw"]
    chill = b["closing"]            # the budget's residual is the pre-TMI chilldown dump (flown, not in the loss terms)
    sig = mis.disp_3sigma_ms
    src = "assumed (Mission.disp_3sigma_ms)"
    p = ROOT / "results" / "AE443_DispersionsPO_summary.csv"
    if p.exists():
        s = pd.read_csv(p)
        s = s[(s["mode"] == "reopt") & (s.k_sigma == 3.0) & (s.case == "Apr 6")]
        if len(s):
            sig, src = 3 * float(s.sd.iloc[0]), "3 x SD, dispersion Monte Carlo (reopt, Apr 6)"
    rows = [
        f"Stage 1 ideal (rocket equation) & -- & {fmt(dv1)} & $c_1\\ln(m_0/m_f)$, effective Isp {veh.s1.engine.isp_s:.1f} s\\\\",
        f"Stage 2 ideal (rocket equation) & -- & {fmt(dv2)} & Isp {veh.s2.engine.isp_s:.1f} s; fairing dropped in burn\\\\",
        f"\\textbf{{Vehicle capability}} & -- & \\textbf{{{fmt(b['dv_vehicle'])}}} & Pressurant gas and residual-free loads\\\\",
        f"Orbital speed gain ($v_{{ins}} - v_{{rot}}$) & {fmt(b['v_ins'] - b['v_rot'])} & -- & 250 km circular, Earth rotation {fmt(b['v_rot'])} m/s\\\\",
        f"Gravity loss & {fmt(b['gravity'])} & -- & Stage 1 + coast + stage 2\\\\",
        f"Drag loss & {fmt(b['drag'])} & -- & $C_D$(Mach), US76\\\\",
        f"Steering loss & {fmt(b['steering'])} & -- & Pitch-over + linear-tangent guidance\\\\",
        f"Yaw (plane) penalty & {fmt(b['yaw'], 1)} & -- & Out-of-plane pad velocity\\\\",
        f"\\textbf{{To parking orbit}} & \\textbf{{{fmt(to_orbit)}}} & -- & \\\\",
        f"TMI (finite burn) & {fmt(b['tmi_dv'])} & -- & C3 {mis.c3_km2s2:.2f}; finite-burn loss {b['loss_fb']:.2f} m/s\\\\",
        f"Pre-TMI chilldown & {fmt(chill, 1)} & -- & 10 kg dumped before TMI\\\\",
        f"\\textbf{{Total required}} & \\textbf{{{fmt(to_orbit + b['tmi_dv'] + chill)}}} & -- & \\\\",
        f"\\textbf{{Margin after TMI}} & -- & \\textbf{{{fmt(b['left_ms'])}}} & {fmt(b['left_kg'])} kg propellant left; no reserve\\\\",
        f"Unmodelled-loss allowance & {fmt(mis.loss_allow_ms)} & -- & Mandatory in every case\\\\",
        f"Margin beyond allowance & -- & {fmt(b['beyond_allow'])} & \\\\",
        f"Dispersion (3$\\sigma$) & {fmt(sig)} & -- & {src}\\\\",
        f"\\textbf{{Margin beyond allowance + 3$\\sigma$}} & -- & \\textbf{{{fmt(b['beyond_allow'] - sig)}}} & Apr 6 (C3 8.43)\\\\",
    ]
    return rows


def to_md(lines):
    """Markdown pipe tables from the LaTeX rows (same numbers): {,} -> ',', math and bold markup simplified."""
    import re
    hdr = {"timeline": ["Event", "Time [s]", "Altitude [km]", "Velocity [m/s]", "Trigger / condition"],
           "dv_budget": ["Item", "Required ΔV [m/s]", "Capability ΔV [m/s]", "Basis / reserve"]}
    rep = [("{,}", ","), ("\\\\", ""), ("\\textbf{", "**"), ("$c_1\\ln(m_0/m_f)$", "c₁ ln(m₀/m_f)"),
           ("$v_{ins} - v_{rot}$", "v_ins − v_rot"), ("$C_D$", "C_D"), ("3$\\sigma$", "3σ"),
           ("$\\tfrac{1}{2}\\rho V^3$", "½ρV³"), ("W/m$^2$", "W/m²"), ("km$^2$/s$^2$", "km²/s²")]
    md, cur = ["<!-- generated by scripts/report_tables.py; do not edit by hand -->", ""], None
    for ln in lines:
        m = re.match(r"% --- (\w+):", ln)
        if m:
            cur = m.group(1); h = hdr[cur]
            md += ["", f"### {cur}", "", "| " + " | ".join(h) + " |", "|" + "|".join(["---"] * len(h)) + "|"]
            continue
        if cur and ln.rstrip().endswith("\\\\"):
            t = ln
            for a, b in rep:
                t = t.replace(a, b)
            t = re.sub(r"\*\*([^*}]*)}", r"**\1**", t)
            md.append("| " + " | ".join(c.strip() for c in t.split("&")) + " |")
    return "\n".join(md) + "\n"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    F = flight.baseline()
    out = ["% generated by scripts/report_tables.py (baseline, Apr 6 2033); do not edit by hand", "",
           "% --- timeline: Event & Time [s] & Altitude [km] & Velocity [m/s] & Trigger / condition"] + timeline(F)
    out += ["", "% --- dv_budget: Item & Required [m/s] & Capability [m/s] & Basis / reserve"] + dv_budget(F)
    OUT.write_text("\n".join(out) + "\n", encoding="utf-8")
    OUT_MD.write_text(to_md(out), encoding="utf-8")
    print("\n".join(out))
    print(f"\nwrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
