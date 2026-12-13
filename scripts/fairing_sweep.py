"""Fairing-mass sweep: margin triple vs fairing mass, for the payloads team (2026-11-28; mass-budget basis 2026-12-05).

Cases: Apr 6 (baseline day, C3 8.43), Apr 28 (worst day, C3 9.782), C3 11 (sizing point, Apr 6 geometry); inclination
and C3 per day from results/AE443_LaunchPeriod_daily.csv.

Assumptions (agreed with Adi 2026-11-28; basis switched to the team mass budget 2026-12-05):
  * Baseline vehicle = team mass budget (kairos.vehicle.baseline_vehicle), which books a 616.72 kg fairing. The swept
    mass REPLACES that fairing (GLOW changes by m - 616.72 kg); every other mass is the budget's.
  * Fairing dropped at the baseline's FIXED time after stage-2 ignition, vehicle.FAIRING_JETTISON_S2_S = 23.86 s (the
    1,135 W/m² point on the Apr 6 baseline, docs/mass_budget_2026-12-04.md), for every case and mass. ½ρV³ at that
    time is reported; a value above 1,135 W/m² means the jettison would have to wait (flagged, not re-timed).
  * Turn (pitch-over rate) re-optimised per point (ascent.kick_scan on RATE_GRID, then a bounded refine); stage-2
    linear-tangent guidance re-solves. An optimum on the grid edge is flagged (rate_at_grid_edge).
  * Finite TMI and the margin triple from kairos.flight.fly (after TMI / beyond the 250 m/s reserve / beyond reserve +
    100 m/s allowance).
  * Grid: 0–3,000 kg in 250 kg steps (agreed), plus 3,500–6,000 kg in 500 kg steps to locate where the margin
    beyond reserve + allowance reaches zero.

Outputs: results/AE443_Fairing_sweep.csv, results/AE443_Fairing_summary.csv, results/fig_fairing_sweep.png
Usage (repo root):  python scripts/fairing_sweep.py   (KAIROS_WORKERS, default 6)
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
from kairos import ascent, flight  # noqa: E402
from kairos.atmosphere import rho_heat  # noqa: E402
from kairos.mission import Mission  # noqa: E402
from kairos.sizing import B_FAIRING_KG  # noqa: E402
from kairos.vehicle import FAIRING_JETTISON_S2_S, baseline_vehicle  # noqa: E402

OUT = ROOT / "results" / "AE443_Fairing_sweep.csv"
OUT_SUM = ROOT / "results" / "AE443_Fairing_summary.csv"
FIG = ROOT / "results" / "fig_fairing_sweep.png"
N_WORKERS = int(os.environ.get("KAIROS_WORKERS", 6))
MASSES_KG = np.r_[np.arange(0, 3000 + 1, 250), np.arange(3500, 6000 + 1, 500)].astype(float)
RATE_GRID = np.round(np.arange(0.70, 1.50 + 1e-9, 0.025), 3)   # [deg/s] around the 1.039 budget baseline
CASES = {"Apr 6": ("2033-04-06", None), "Apr 28": ("2033-04-28", None), "C3 11": ("2033-04-06", 11.0)}


def qfm_at(F, t2_s):
    """½ρV³ (air-relative) [W/m²] at t2_s after stage-2 ignition, on the flight F's stage-2 history."""
    B, mis = F["B"], F["mis"]
    h = B["hist"]
    r = np.interp(t2_s, h[:, 0], h[:, 1])
    vr, vt = np.interp(t2_s, h[:, 0], h[:, 3]), np.interp(t2_s, h[:, 0], h[:, 4])
    va = np.hypot(vr, vt - B["H"]["w_in"] * r)
    return 0.5 * rho_heat(r - mis.earth.r_m) * va**3


def job(spec):
    case, m_kg, inc, c3, t2 = spec
    mis = Mission(inc_deg=inc, c3_km2s2=c3)
    veh = baseline_vehicle().with_fairing(m_kg, t2)
    # Robust optimum (continuation scan + bounded refine, warm-started from the baseline guidance): ascent.baseline_kick's
    # cold-start continuation fails to converge the stage-2 guidance at some fairing masses.
    R, rate = ascent.kick_scan(veh, mis, grid=RATE_GRID, guess=flight.baseline_guess())
    if R is None:
        return dict(case=case, date=CASES[case][0], inc_deg=inc, C3_km2s2=c3, fairing_kg=m_kg, failed=True)
    F = flight.fly(veh, mis, rate, B=R)
    return dict(case=case, date=CASES[case][0], inc_deg=inc, C3_km2s2=c3, fairing_kg=m_kg,
                jettison_s_after_s2_ign=t2, jettison_T_plus_s=F["t_ign_s2"] + t2,
                qfm_at_jettison_Wm2=qfm_at(F, t2), pitch_rate_deg_s=rate,
                rate_at_grid_edge=bool(min(abs(rate - RATE_GRID[0]), abs(rate - RATE_GRID[-1])) < 1e-6),
                margin_after_TMI_ms=F["mrg"], margin_beyond_reserve_ms=F["mrg_res"],
                margin_beyond_reserve_allowance_ms=F["mrg_allow"], maxq_kPa=F["B"]["maxq"] / 1e3,
                t_meco_s=F["H"]["t"][-1], t_seco_s=F["t_seco"], failed=False)


def zero_crossing(m, y):
    """Fairing mass [kg] where y crosses 0 (linear interpolation), NaN if it does not on the grid."""
    i = np.where(np.diff(np.sign(y)) != 0)[0]
    return float(np.interp(0.0, [y[i[0] + 1], y[i[0]]], [m[i[0] + 1], m[i[0]]])) if len(i) else np.nan


COLORS = {"Apr 6": "#257de0", "Apr 28": "#f47230", "C3 11": "#00b894"}   # dataviz reference palette, slots 1-3
LABELS = {"Apr 6": "Apr 6 (baseline, C3 8.43)", "Apr 28": "Apr 28 (worst day, C3 9.78)",
          "C3 11": "C3 11 (sizing point)"}


def plot(df, S):
    """Margin beyond reserve + allowance [m/s] vs fairing mass [kg], one line per case, direct-labelled."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(8.0, 4.6), dpi=150)
    for case, g in df.groupby("case", sort=False):
        ax.plot(g.fairing_kg, g.margin_beyond_reserve_allowance_ms, color=COLORS[case], lw=2, label=LABELS[case])
        ax.plot(g.fairing_kg, g.margin_beyond_reserve_allowance_ms, "o", color=COLORS[case], ms=4)
        last = g.iloc[-1]
        ax.annotate(LABELS[case], (last.fairing_kg, last.margin_beyond_reserve_allowance_ms), xytext=(6, 0),
                    textcoords="offset points", va="center", fontsize=8, color="#333333")
    ax.axhline(0, color="#555555", lw=1)
    ax.axvline(B_FAIRING_KG, color="#999999", lw=1, ls=":")
    ax.text(B_FAIRING_KG + 30, ax.get_ylim()[1] * 0.97, f"baseline {B_FAIRING_KG:g} kg", fontsize=8, color="#555555", va="top")
    z = S.set_index("case").fairing_kg_at_zero_beyond_allow.get("C3 11")
    if z == z:
        ax.plot([z], [0], "o", color="#333333", ms=5)
        ax.annotate(f"{z:,.0f} kg", (z, 0), xytext=(0, -14), textcoords="offset points", ha="center", fontsize=8,
                    color="#333333")
    slope = S.slope_ms_per_100kg.mean()
    ax.set_xlabel(f"Fairing mass carried from liftoff, dropped {FAIRING_JETTISON_S2_S:.1f} s after S2 ignition [kg]")
    ax.set_ylabel("Margin beyond reserve + allowance [m/s]")
    ax.set_title(f"Fairing mass cost: {slope:.2f} m/s per 100 kg (turn and guidance re-optimised)", fontsize=10)
    ax.grid(color="#e6e6e6", lw=0.8); ax.set_axisbelow(True)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.set_xlim(0, df.fairing_kg.max() * 1.32)
    ax.legend(loc="lower left", fontsize=8, frameon=False)
    fig.text(0.01, 0.01, "Reserve 250 m/s, allowance 100 m/s. Team mass budget (2026-12-04); swept mass replaces its "
             "617 kg fairing. scripts/fairing_sweep.py", fontsize=6.5, color="#777777")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(FIG); plt.close(fig)


def main():
    daily = pd.read_csv(ROOT / "results" / "AE443_LaunchPeriod_daily.csv").set_index("date")
    specs = []
    for case, (date, c3) in CASES.items():
        inc = float(daily.loc[date, "inc_deg"])
        c3 = float(daily.loc[date, "C3_km2s2"]) if c3 is None else c3
        t2 = FAIRING_JETTISON_S2_S
        print(f"{case:7s} inc {inc:.3f}  C3 {c3:.3f}  jettison {t2:.2f} s after S2 ignition (fixed)", flush=True)
        specs += [(case, m, inc, c3, t2) for m in MASSES_KG]
    t0 = time.time()
    with mp.get_context("spawn").Pool(N_WORKERS) as pool:
        rows = pool.map(job, specs)
    df = pd.DataFrame(rows).sort_values(["case", "fairing_kg"])
    if df.failed.any():
        print("NO CONVERGED ASCENT:", df[df.failed][["case", "fairing_kg"]].to_string(index=False))
        df = df[~df.failed]
    # 1 % tolerance: qfm_at interpolates linearly on the 0.5 s stage-2 history, flight.fairing_jettison in log(½ρV³),
    # so the fairing-free point itself reads ≈ 1,138 W/m² at its own jettison time.
    df["jettison_heating_ok"] = df.qfm_at_jettison_Wm2 <= 1.01 * Mission().q_fm_jettison_Wm2
    df.to_csv(OUT, index=False, float_format="%.4f")

    summ = []
    for case, g in df.groupby("case", sort=False):
        m, g0 = g.fairing_kg.to_numpy(), g.iloc[0]
        lin = g[g.fairing_kg <= 3000]
        slope = np.polyfit(lin.fairing_kg, lin.margin_after_TMI_ms, 1)[0] * 100
        r1500 = g[g.fairing_kg == 1500].iloc[0]
        rb = float(np.interp(B_FAIRING_KG, m, g.margin_beyond_reserve_allowance_ms.to_numpy()))
        summ.append(dict(case=case, margin_after_TMI_0kg_ms=g0.margin_after_TMI_ms,
                         margin_beyond_reserve_0kg_ms=g0.margin_beyond_reserve_ms,
                         margin_beyond_allow_0kg_ms=g0.margin_beyond_reserve_allowance_ms,
                         slope_ms_per_100kg=slope,
                         margin_beyond_allow_budget_fairing_ms=rb,
                         delta_1500kg_ms=r1500.margin_after_TMI_ms - g0.margin_after_TMI_ms,
                         fairing_kg_at_zero_beyond_allow=zero_crossing(m, g.margin_beyond_reserve_allowance_ms.to_numpy()),
                         fairing_kg_at_zero_beyond_reserve=zero_crossing(m, g.margin_beyond_reserve_ms.to_numpy()),
                         max_qfm_at_jettison_Wm2=g.qfm_at_jettison_Wm2.max()))
    S = pd.DataFrame(summ)
    S.to_csv(OUT_SUM, index=False, float_format="%.2f")
    plot(df, S)
    pd.set_option("display.width", 220)
    if df.rate_at_grid_edge.any():
        print("RATE OPTIMUM ON GRID EDGE:", df[df.rate_at_grid_edge][["case", "fairing_kg"]].to_string(index=False))
    print(df[["case", "fairing_kg", "pitch_rate_deg_s", "qfm_at_jettison_Wm2", "margin_after_TMI_ms",
              "margin_beyond_reserve_ms", "margin_beyond_reserve_allowance_ms"]].round(2).to_string(index=False))
    print(S.round(2).to_string(index=False))
    print(f"wrote {OUT.name}, {OUT_SUM.name}, {FIG.name} in {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
