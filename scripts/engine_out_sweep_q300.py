"""Stage-1 engine-out sweep on the worst-margin day for a figure (propulsion request 2026-12-11): margin after TMI vs
failure time, baseline vehicle and mission, headline steering q.alpha <= 300 kPa.deg, alpha <= 20 deg, instant kick,
no detection delay. Program lintan (best near the boundary; the boundary runs also have knots). Merges the T+30 / 32.5 / 35 s boundary runs
(results/AE443_EngineOut_boundary_runs.csv) and adds the other failure times. Criterion: margin after TMI >= 100 m/s
(reserve removed 2026-12-10). Each best run gets the two-engine gimbal trim it needs (5.8 deg limit).
Outputs: results/AE443_EngineOut_sweep_q300.csv (best per failure time), _runs.csv (all runs)
Usage (repo root): python scripts/engine_out_sweep_q300.py [--workers N]
"""
import multiprocessing as mp
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "scripts"))
from kairos import engine_out as eo, engine_out_steer as es, engine_out_tables as eot     # noqa: E402
from kairos.mission import Mission                                                        # noqa: E402
from kairos.vehicle import baseline_vehicle                                               # noqa: E402
import engine_out_boundary as eb                                                          # noqa: E402

DATE = "2033-04-26"
T_FAILS = (10.0, 20.0, 25.0, 40.0, 50.0, 60.0)   # trimmed 2026-12-11: later failures are far above 100 m/s;
                                               # the curve ends at the nominal margin at MECO
WORKERS = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 3


def main():
    d = pd.read_csv(ROOT / "results" / "AE443_LaunchPeriod_daily.csv").set_index("date").loc[DATE]
    prev = pd.read_csv(ROOT / "results" / "AE443_EngineOut_boundary_runs.csv")
    prev = prev[prev.case == DATE]
    base = dict(case=DATE, inc_deg=float(d.inc_deg), c3=float(d.C3_km2s2), kick_deg=float(prev.kick_deg.iloc[0]))
    QA, AM = float(eot.HEADLINE[0]), eot.HEADLINE[1]
    specs = [dict(base, t_fail=tf, kind=k, qa_max=QA, alpha_max=AM) for tf in T_FAILS for k in ("lintan",)]   # lintan wins near the boundary
    chill = eb.chill_cost_ms()
    with mp.get_context("spawn").Pool(WORKERS, initializer=eb.init) as pool:
        res = pool.map(es.job, specs)
    rows = []
    for r in res:
        r["margin_after_TMI_ms"] = eb.margin(r, chill)
        rows.append({k: (" ".join(f"{x:.6g}" for x in v) if k == "params" and v is not None else v)
                     for k, v in r.items() if k != "guess"})
    R = pd.concat([prev, pd.DataFrame(rows)], ignore_index=True)
    R.to_csv(ROOT / "results" / "AE443_EngineOut_sweep_q300_runs.csv", index=False)
    veh = baseline_vehicle()
    HN = es.simulate_s1_steer(veh, Mission(inc_deg=base["inc_deg"], pitchover=None), base["kick_deg"], eo.NOMINAL)
    best = R[R.margin_after_TMI_ms.notna()].loc[lambda x: x.groupby("t_fail").margin_after_TMI_ms.idxmax()].copy()
    best["max_gimbal_deg"] = [eb.gimbal_deg(r, veh, HN["m"][0], HN["m"][-1])[0] for _, r in best.iterrows()]
    nofail = sorted(set(R.t_fail) - set(best.t_fail))
    out = best[["t_fail", "kind", "margin_after_TMI_ms", "max_alpha_deg", "max_qalpha_kPa_deg", "max_gimbal_deg"]]
    out = pd.concat([out, pd.DataFrame(dict(t_fail=nofail, kind="no orbit"))]).sort_values("t_fail")
    out["margin_beyond_allowance_ms"] = out.margin_after_TMI_ms - 100.0
    out.to_csv(ROOT / "results" / "AE443_EngineOut_sweep_q300.csv", index=False)
    print(out.round(2).to_string(index=False))


def plot():
    """Margin after TMI vs failure time (figure for propulsion): sweep + nominal point at MECO, 100 m/s line, boundary."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    S = pd.read_csv(ROOT / "results" / "AE443_EngineOut_sweep_q300.csv").dropna(subset=["margin_after_TMI_ms"])
    b = pd.read_csv(ROOT / "results" / "AE443_EngineOut_boundary.csv")
    b = b[(b.day == DATE) & b.criterion.str.startswith("beyond allowance")].iloc[0]
    nom = pd.read_csv(ROOT / "results" / "AE443_EngineOut_boundary_runs.csv")
    t_meco = 156.5
    t = list(S.t_fail) + [t_meco]; m = list(S.margin_after_TMI_ms) + [float(b.nominal_margin_after_TMI_ms)]
    BLUE, INK, INK2 = "#257de0", "#191919", "#666666"
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
                         "grid.color": "#e6e6e6", "axes.edgecolor": INK2, "xtick.color": INK2, "ytick.color": INK2})
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.plot(t[:-1], m[:-1], color=BLUE, lw=2, marker="o", ms=5)
    ax.plot(t[-2:], m[-2:], color=BLUE, lw=1.4, ls=(0, (4, 3)))                     # no runs here: straight to MECO
    ax.plot(t[-1], m[-1], "o", ms=5, mfc="white", mec=BLUE, mew=1.5)
    ax.annotate(f"no failure: {m[-1]:.0f} m/s\n(failure at MECO costs nothing)", (t[-1], m[-1]), xytext=(-6, -75),
                textcoords="offset points", ha="right", va="top", fontsize=8, color=INK2)
    for y, lab in ((0.0, "TMI reached"), (100.0, "100 m/s allowance")):
        ax.axhline(y, color=INK2, lw=0.8, ls=(0, (3, 3)))
        ax.annotate(lab, (t[-1], y), xytext=(0, 3), textcoords="offset points", ha="right", fontsize=8, color=INK2)
    tb = float(b.latest_fatal_estimate_s)
    ax.axvline(tb, color="#cf222e", lw=1, ls=(0, (1, 2)))
    ax.annotate(f"survivable after T+{tb:.1f} s", (tb, -140), xytext=(5, 0), textcoords="offset points", fontsize=8.5,
                color="#cf222e")
    ax.set_xlabel("Stage-1 engine failure time [s after liftoff]"); ax.set_ylabel("Margin after TMI [m/s]")
    ax.set_xlim(0, 165)
    ax.set_title("One Raptor out: margin after TMI vs failure time (26 Apr 2033, worst day)", loc="left", fontsize=10,
                 color=INK)
    fig.text(0.01, -0.04, "Re-steered stage 1 within qα ≤ 300 kPa·deg, α ≤ 20°; no detection delay; stage 2 and TMI "
             "re-solved. Gimbal needed ≤ 5.1° (limit 5.8°).", fontsize=7.5, color=INK2)
    out = ROOT / "notebooks" / "figs" / "fig_engineout_sweep_q300.png"
    fig.savefig(out, dpi=200, bbox_inches="tight"); plt.close(fig)
    print("wrote", out.relative_to(ROOT))


if __name__ == "__main__":
    if "--plot" in sys.argv:
        plot()
    else:
        main()
        plot()
