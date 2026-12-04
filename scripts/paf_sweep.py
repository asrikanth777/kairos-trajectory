"""Payload-adapter (PAF) mass sweep: margin triple vs total PAF mass, for payloads and Charlie (2026-12-02).

Source of the masses: "PAF and Fairing Masses from NX.xlsx" (payloads, received 2026-12-01). NX has no Al-7075, so the
parts were modelled in Al-6061 and scaled by the density ratio 1.041 (2.81 / 2.70 g/cm³). NX values, 7075-adjusted:
  * PAF (lower 1,184.20 + upper-1 682.54 + upper-2 251.11 kg) = 2,117.85 kg x 1.041 = 2,204.68 kg. The PAF beams are
    CAD'ed solid; they are to be shelled / machined out, so the real mass is lower (payloads' first guess -30..-45 %;
    Sylda-5-class dual structure 440 kg + ~70 kg per adapter suggests ~600-900 kg, i.e. a ~60-70 % cut).
  * Fairing (2 x 308.36 kg) = 616.72 kg x 1.041 = 642.01 kg. Used here as the fairing mass (not swept).
  The workbook's "ADJUSTED FOR AL-7075" cell also scales the payloads by 1.041; this script does not.

Assumptions (agreed with Adi 2026-12-02):
  * Charlie's sizing already holds a 389 kg adapter (sizing.ADAPTER_KG) inside S2 dry mass; the PAF mass above that is
    extra stage-2 dry mass (Vehicle.with_mass(s2_kg=PAF - 389)), carried to TMI, on top of GLOM. Sizing unchanged.
  * Fairing 642.01 kg (NX, 7075-adjusted), carried from liftoff and dropped at the case's nominal fairing-free
    jettison time (½ρV³ < 1,135 W/m², fixed time as in scripts/fairing_sweep.py; ½ρV³ at that time is reported).
  * Turn (pitch-over rate) re-optimised per point, stage-2 linear-tangent guidance re-solved, finite TMI, margin triple
    from kairos.flight.fly. Cases as in fairing_sweep: Apr 6, Apr 28 (worst day), C3 11 (Apr 6 geometry).
  * Grid: 389 kg, then 400-2,200 kg in 100 kg steps, then 2,204.68 kg (NX solid).

Outputs: results/AE443_PAF_sweep.csv, results/AE443_PAF_summary.csv, results/fig_paf_sweep.png
Usage (repo root):  python scripts/paf_sweep.py   (KAIROS_WORKERS, default 6)
"""
import os
import sys
import time
import multiprocessing as mp
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from kairos import ascent, flight  # noqa: E402
from kairos.mission import Mission  # noqa: E402
from kairos.sizing import ADAPTER_KG  # noqa: E402
from kairos.vehicle import baseline_vehicle  # noqa: E402
from fairing_sweep import CASES, COLORS, LABELS, RATE_GRID, qfm_at, zero_crossing  # noqa: E402

OUT = ROOT / "results" / "AE443_PAF_sweep.csv"
OUT_SUM = ROOT / "results" / "AE443_PAF_summary.csv"
FIG = ROOT / "results" / "fig_paf_sweep.png"
N_WORKERS = int(os.environ.get("KAIROS_WORKERS", 6))

AL7075_OVER_6061 = 1.041                          # density ratio used by payloads [-]
PAF_NX_KG = 2117.8464 * AL7075_OVER_6061          # NX solid PAF, 7075-adjusted [kg]
FAIRING_NX_KG = 616.7232 * AL7075_OVER_6061       # NX fairing, 7075-adjusted [kg]
EXPECTED_BAND_KG = (600.0, 900.0)                 # shelled-PAF estimate (Sylda-class benchmark), not a design value
PAF_KG = np.r_[ADAPTER_KG, np.arange(400, 2200 + 1, 100), PAF_NX_KG].astype(float)


def job(spec):
    case, paf_kg, inc, c3, t2 = spec
    mis = Mission(inc_deg=inc, c3_km2s2=c3)
    veh = baseline_vehicle().with_mass(s2_kg=paf_kg - ADAPTER_KG).with_fairing(FAIRING_NX_KG, t2)
    R, rate = ascent.kick_scan(veh, mis, grid=RATE_GRID, guess=flight.baseline_guess())
    if R is None:
        return dict(case=case, date=CASES[case][0], inc_deg=inc, C3_km2s2=c3, paf_kg=paf_kg, failed=True)
    F = flight.fly(veh, mis, rate, B=R)
    return dict(case=case, date=CASES[case][0], inc_deg=inc, C3_km2s2=c3, paf_kg=paf_kg,
                extra_s2_dry_kg=paf_kg - ADAPTER_KG, fairing_kg=FAIRING_NX_KG, jettison_s_after_s2_ign=t2,
                qfm_at_jettison_Wm2=qfm_at(F, t2), pitch_rate_deg_s=rate,
                margin_after_TMI_ms=F["mrg"], margin_beyond_reserve_ms=F["mrg_res"],
                margin_beyond_reserve_allowance_ms=F["mrg_allow"], maxq_kPa=F["B"]["maxq"] / 1e3,
                t_meco_s=F["H"]["t"][-1], t_seco_s=F["t_seco"], failed=False)


def plot(df, S):
    """Margin beyond reserve [m/s] and beyond reserve + allowance (dashed) vs PAF mass, one colour per case."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(8.4, 4.8), dpi=150)
    ax.axvspan(*EXPECTED_BAND_KG, color="#eeeeee", zorder=0)
    ax.text(np.mean(EXPECTED_BAND_KG), 0.97, "expected\nshelled PAF", transform=ax.get_xaxis_transform(),
            ha="center", va="top", fontsize=7.5, color="#555555")
    for case, g in df.groupby("case", sort=False):
        ax.plot(g.paf_kg, g.margin_beyond_reserve_ms, color=COLORS[case], lw=2, label=LABELS[case])
        ax.plot(g.paf_kg, g.margin_beyond_reserve_allowance_ms, color=COLORS[case], lw=1.3, ls="--")
    ax.axhline(0, color="#555555", lw=1)
    for x, txt in ((ADAPTER_KG, "sizing 389 kg"), (PAF_NX_KG, "NX solid\n2,205 kg")):
        ax.axvline(x, color="#999999", lw=1, ls=":")
        ax.text(x, 0.03, txt, transform=ax.get_xaxis_transform(), ha="left" if x < 1000 else "right",
                fontsize=7.5, color="#555555")
    slope = S.slope_ms_per_100kg.mean()
    ax.set_xlabel("Total PAF mass, stays on stage 2 to TMI [kg]")
    ax.set_ylabel("Margin [m/s]  (solid: beyond reserve, dashed: + allowance)")
    ax.set_title(f"PAF mass cost: {slope:.1f} m/s per 100 kg (fairing 642 kg, turn and guidance re-optimised)",
                 fontsize=10)
    ax.grid(color="#e6e6e6", lw=0.8); ax.set_axisbelow(True)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.legend(loc="upper right", fontsize=8, frameon=False)
    fig.text(0.01, 0.01, "Reserve 250 m/s, allowance 100 m/s. PAF above 389 kg and the fairing on top of GLOM "
             "512,446 kg (Charlie's sizing unchanged). scripts/paf_sweep.py", fontsize=6.5, color="#777777")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(FIG); plt.close(fig)


def main():
    daily = pd.read_csv(ROOT / "results" / "AE443_LaunchPeriod_daily.csv").set_index("date")
    specs = []
    for case, (date, c3) in CASES.items():
        inc = float(daily.loc[date, "inc_deg"])
        c3 = float(daily.loc[date, "C3_km2s2"]) if c3 is None else c3
        mis = Mission(inc_deg=inc, c3_km2s2=c3)
        F0 = flight.fly(baseline_vehicle(), mis, ascent.baseline_kick(baseline_vehicle(), mis)[0])
        t2 = round(F0["FAIR_T2_BASE"], 2)
        specs += [(case, m, inc, c3, t2) for m in PAF_KG]
    t0 = time.time()
    with mp.get_context("spawn").Pool(N_WORKERS) as pool:
        rows = pool.map(job, specs)
    df = pd.DataFrame(rows).sort_values(["case", "paf_kg"])
    if df.failed.any():
        print("NO CONVERGED ASCENT:", df[df.failed][["case", "paf_kg"]].to_string(index=False))
        df = df[~df.failed]
    df["jettison_heating_ok"] = df.qfm_at_jettison_Wm2 <= 1.01 * Mission().q_fm_jettison_Wm2
    df.to_csv(OUT, index=False, float_format="%.4f")

    summ = []
    for case, g in df.groupby("case", sort=False):
        m = g.paf_kg.to_numpy()
        at = lambda col, x: float(np.interp(x, m, g[col].to_numpy()))  # noqa: E731
        summ.append(dict(case=case,
                         slope_ms_per_100kg=np.polyfit(m, g.margin_after_TMI_ms, 1)[0] * 100,
                         **{f"beyond_reserve_at_{int(x)}kg_ms": at("margin_beyond_reserve_ms", x)
                            for x in (ADAPTER_KG, *EXPECTED_BAND_KG)},
                         **{f"beyond_allow_at_{int(x)}kg_ms": at("margin_beyond_reserve_allowance_ms", x)
                            for x in (ADAPTER_KG, *EXPECTED_BAND_KG)},
                         paf_kg_at_zero_beyond_allow=zero_crossing(m, g.margin_beyond_reserve_allowance_ms.to_numpy()),
                         paf_kg_at_zero_beyond_reserve=zero_crossing(m, g.margin_beyond_reserve_ms.to_numpy()),
                         paf_kg_at_zero_after_TMI=zero_crossing(m, g.margin_after_TMI_ms.to_numpy()),
                         max_qfm_at_jettison_Wm2=g.qfm_at_jettison_Wm2.max()))
    S = pd.DataFrame(summ)
    S.to_csv(OUT_SUM, index=False, float_format="%.2f")
    plot(df, S)
    pd.set_option("display.width", 240)
    print(df[["case", "paf_kg", "pitch_rate_deg_s", "margin_after_TMI_ms", "margin_beyond_reserve_ms",
              "margin_beyond_reserve_allowance_ms", "jettison_heating_ok"]].round(1).to_string(index=False))
    print(S.round(1).T.to_string())
    print(f"wrote {OUT.name}, {OUT_SUM.name}, {FIG.name} in {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
