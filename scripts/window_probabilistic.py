"""Launching anywhere in the daily window: probabilistic check of the window edge and the window the success
criteria allow (2026-12-13; docs/window_probabilistic_2026-12-13.md).

Inputs, all existing (no new assumptions; Adi 2026-12-13):
  * daily window: kairos.launch_period.window_scan (asymptote and C3 frozen at the day's optimal instant, margin from
    the dv_avail(inc) tables, range limits 37-114 deg + 1.5 deg hold, coast >= 5 min, 10 m/s budget);
  * probabilities: policy-(a) tail model, estimator 1-sigma 0.25 % (D6), launch-time penalty applied as a MEAN SHIFT
    (same method as MGA, docs/status_2026-12-12.md section 10); tail models exist for Apr 6 / 26 / 28;
  * C1 includes injection: P(within relaxed TMI-003, 0.092 km^2/s^2 / 0.145 deg) from scripts/tmi_relaxed.py on the same basis;
  * MGA = "MGA booked, no fairing MGA" (D3), shift from results/AE443_S1Policy_MGA.csv.

Allowed penalty ("headroom") per day:
  C2 as flown      : largest margin drop with P(margin < 100) <= 0.135 %;
  C1 with full MGA : largest further drop with (1 - P(margin < 0)) x P(within TMI-003) >= 99.865 %.
Computed directly on the three tail-model days; other days: worst-day (Apr 28) headroom + (nominal margin of the
day - nominal margin of Apr 28), i.e. same spread on every day (checked on Apr 6 / Apr 26, printed).

Outputs: results/AE443_Window_probabilistic.csv (per day), results/AE443_Window_probabilistic_scan_Apr28.csv,
results/figs/fig_window_probabilistic.png. Usage (repo root): python scripts/window_probabilistic.py
"""
import sys
import datetime as dtm
import multiprocessing as mpr
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import brentq

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from kairos import launch_period as lp                      # noqa: E402
from kairos.ephemeris import ensure_kernel                  # noqa: E402

RES, FIG = ROOT / "results", ROOT / "results" / "figs"
TARGET = 0.99865
SIG_E = 0.25                    # [%] (D6)
ALLOW = lp.ALLOW_MS
TAIL_DAYS = ["2033-04-06", "2033-04-26", "2033-04-28"]
ANCHOR = "2033-04-28"
MGA_ROW = "MGA booked, no fairing MGA"


def scan_day(ds):
    ensure_kernel("DE440s", ROOT / "notebooks", download=True)
    day = dtm.date.fromisoformat(ds)
    r = lp.day_solution(day)
    sc, _ = lp.window_scan(r)
    return ds, r["utc"], sc


def window_len(sc, budget_ms):
    """(lo, hi) [min] and length of the contiguous window around the optimum with penalty <= budget_ms (None: range,
    inclination, coast and margin > 0 only)."""
    lo, hi = lp.contiguous(sc, lp.window_ok(sc, budget_ms, lp.MIN_COAST_MIN))
    return lo, hi, hi - lo


def headroom(fit, p_ok_fn, base_shift):
    """Largest extra drop x >= 0 [m/s] with p_ok_fn(base_shift - x) still meeting the target (0 if not met at x = 0,
    returned as the negative shortfall)."""
    f = lambda x: np.log10(max(1 - p_ok_fn(base_shift - x), 1e-15)) - np.log10(1 - TARGET)   # noqa: E731
    if f(0.0) > 0:
        return -brentq(lambda x: f(-x), 0.0, 400.0)
    return brentq(f, 0.0, 400.0)


def main():
    import s1_policy_mga as mg
    import tmi_relaxed as tr
    daily = pd.read_csv(RES / "AE443_LaunchPeriod_daily.csv")
    days = list(daily[daily.in_period].date)
    with mpr.Pool(min(12, mpr.cpu_count())) as pool:
        scans = {ds: (utc, sc) for ds, utc, sc in pool.map(scan_day, days)}
    MGA = pd.read_csv(RES / "AE443_S1Policy_MGA.csv")

    # direct headrooms on the tail-model days
    H = {}
    for ds in TAIL_DAYS:
        case = f"{pd.Timestamp(ds):%b} {pd.Timestamp(ds).day}"
        fits, _ = mg.day_model(ds)
        fe = fits["est"]
        s_mga = float(MGA[(MGA.case == case) & (MGA.policy == "est") & (MGA.sigma_est_pct == SIG_E)
                          & (MGA.scenario == MGA_ROW)].shift_ms.iloc[0])
        dc, ang = tr.injection_samples(ds)
        pw = tr.p_within(dc, ang)
        c2 = lambda s, fe=fe: 1 - mg.p_fail(fe, s, ALLOW, SIG_E / 100)                       # noqa: E731
        c1 = lambda s, fe=fe, pw=pw: (1 - mg.p_fail(fe, s, 0.0, SIG_E / 100)) * pw           # noqa: E731
        H[ds] = dict(case=case, H_C2_asflown=headroom(fe, c2, 0.0), H_C1_fullMGA=headroom(fe, c1, s_mga),
                     shift_mga=s_mga, p_within_tmi=pw, c2=c2, c1=c1)
        print(f"{case}: headroom C2 as flown {H[ds]['H_C2_asflown']:.1f} m/s, C1 full MGA {H[ds]['H_C1_fullMGA']:.1f} m/s "
              f"(P within relaxed TMI-003: {pw:.5f})", flush=True)

    m0 = {ds: float(sc[np.argmin(abs(sc[:, 0])), 3]) for ds, (_, sc) in scans.items()}
    for ds in TAIL_DAYS:
        for key in ("H_C2_asflown", "H_C1_fullMGA"):
            est = H[ANCHOR][key] + m0[ds] - m0[ANCHOR]
            print(f"  offset check {ds} {key}: direct {H[ds][key]:.1f}, anchored {est:.1f}", flush=True)

    rows = []
    for ds in days:
        utc, sc = scans[ds]
        i0 = int(np.argmin(abs(sc[:, 0])))
        h2 = H[ds]["H_C2_asflown"] if ds in H else H[ANCHOR]["H_C2_asflown"] + m0[ds] - m0[ANCHOR]
        h1 = H[ds]["H_C1_fullMGA"] if ds in H else H[ANCHOR]["H_C1_fullMGA"] + m0[ds] - m0[ANCHOR]
        lo, hi, L10 = window_len(sc, lp.WINDOW_BUDGET_MS)
        inw = (sc[:, 0] / 60 >= lo) & (sc[:, 0] / 60 <= hi)
        pen10 = float(sc[i0, 3] - sc[inw, 3].min())
        rlo, rhi, Lr = window_len(sc, None)
        inr = (sc[:, 0] / 60 >= rlo) & (sc[:, 0] / 60 <= rhi)
        pen_r = float(sc[i0, 3] - sc[inr, 3].min())
        _, _, L2 = window_len(sc, h2) if h2 > 0 else (0, 0, 0.0)
        _, _, L1 = window_len(sc, h1) if h1 > 0 else (0, 0, 0.0)
        coast_in = sc[inw, 4]
        row = dict(date=ds, launch_UTC=utc.strftime("%H:%M:%S"), margin_beyond_allow_ms=m0[ds],
                   window_10ms_min=L10, edge_penalty_10ms_ms=pen10, window_range_min=Lr, edge_penalty_range_ms=pen_r,
                   headroom_C2_asflown_ms=h2, window_C2_asflown_min=min(L2, Lr),
                   headroom_C1_fullMGA_ms=h1, window_C1_fullMGA_min=min(L1, Lr),
                   coast_min_in_window=float(coast_in.min()), coast_max_in_window=float(coast_in.max()),
                   inc_range_deg=float(np.ptp(sc[inw, 1])), az_range_deg=float(np.ptp(sc[inw, 2])),
                   headroom_source="direct" if ds in H else "anchored on Apr 28")
        if ds in H:
            row.update(P_C2_fail_at_10ms_edge=1 - H[ds]["c2"](-pen10),
                       P_C1_fail_fullMGA_at_10ms_edge=1 - H[ds]["c1"](H[ds]["shift_mga"] - pen10),
                       P_C1_fail_fullMGA_at_optimum=1 - H[ds]["c1"](H[ds]["shift_mga"]))
        rows.append(row)
    R = pd.DataFrame(rows)
    R.to_csv(RES / "AE443_Window_probabilistic.csv", index=False, float_format="%.5g")
    sc28 = scans[ANCHOR][1]
    pd.DataFrame(sc28, columns=["dt_s", "inc_deg", "az_deg", "margin_beyond_allow_ms", "coast_min"]).to_csv(
        RES / "AE443_Window_probabilistic_scan_Apr28.csv", index=False, float_format="%.5g")
    fig(R, sc28, H[ANCHOR])
    pd.set_option("display.width", 250)
    cols = ["date", "margin_beyond_allow_ms", "window_10ms_min", "edge_penalty_10ms_ms", "window_range_min",
            "edge_penalty_range_ms", "headroom_C2_asflown_ms", "window_C2_asflown_min", "headroom_C1_fullMGA_ms", "window_C1_fullMGA_min",
            "coast_min_in_window"]
    print(R[cols].to_string(index=False, float_format=lambda v: f"{v:.1f}"))
    print(R[R.date.isin(TAIL_DAYS)][["date", "P_C2_fail_at_10ms_edge", "P_C1_fail_fullMGA_at_optimum",
                                      "P_C1_fail_fullMGA_at_10ms_edge"]].to_string(index=False))


def fig(R, sc, h):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.dates as mdates
    BLUE, ORANGE, GREEN, INK, INK2 = "#257de0", "#f47230", "#2a9d5c", "#1f1f1f", "#666666"
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
                         "grid.color": "#e6e6e6", "savefig.dpi": 200, "savefig.bbox": "tight",
                         "axes.edgecolor": INK2, "xtick.color": INK2, "ytick.color": INK2})
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10.5, 3.8), gridspec_kw=dict(width_ratios=[1, 1.25]))
    i0 = int(np.argmin(abs(sc[:, 0])))
    ok = lp.window_ok(sc, None, lp.MIN_COAST_MIN)
    lo, hi = lp.contiguous(sc, ok)
    dt = sc[:, 0] / 60
    sel = (dt >= lo) & (dt <= hi)
    a1.plot(dt[sel], sc[i0, 3] - sc[sel, 3], color=BLUE, lw=2)
    for y, lab, off in ((lp.WINDOW_BUDGET_MS, "baseline budget", 1),
                        (h["H_C2_asflown"], "C2 limit, as flown", -3),
                        (h["H_C1_fullMGA"], "C1 limit, full MGA", -9)):
        a1.hlines(y, dt[sel][0], dt[sel][-1], color=INK2, lw=0.8, ls=(0, (3, 3)))
        a1.annotate(f"{lab}: {y:.0f} m/s", (dt[sel][-1], y), xytext=(4, off), textcoords="offset points",
                    fontsize=7.5, color=INK2, ha="left")
    a1.set_xlim(dt[sel][0] - 5, dt[sel][-1] + 95)
    a1.set_xticks([x for x in range(-300, 301, 50) if dt[sel][0] <= x <= dt[sel][-1]])
    a1.set_xlabel("Launch time after the optimal instant [min]")
    a1.set_ylabel("Margin penalty vs optimal instant [m/s]")
    a1.set_title("Apr 28 (worst day): penalty across the range-limited window", loc="left", fontsize=9.5)
    d = pd.to_datetime(R.date)
    assert np.allclose(R.window_C2_asflown_min, R.window_range_min)
    for col, c, lab in (("window_C2_asflown_min", BLUE, "C2 at 99.865 %, as flown (= range / coast limits, every day)"),
                        ("window_C1_fullMGA_min", GREEN, "C1 at 99.865 %, full booked MGA"),
                        ("window_10ms_min", ORANGE, "baseline (10 m/s budget)")):
        a2.plot(d, R[col], color=c, lw=2, marker="o", ms=3, label=lab)
    a2.set_ylabel("Daily window [min]")
    a2.set_ylim(0, None)
    a2.xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
    a2.legend(loc="lower right", frameon=False, fontsize=7.5)
    a2.set_title("Daily window allowed by each criterion", loc="left", fontsize=9.5)
    fig.text(0.0, -0.07, "Policy (a), estimator 1σ 0.25 %; σ = range/3 (assumption). Penalty as a mean shift on the "
             "tail model; days other than Apr 6/26/28 anchored on Apr 28 by nominal margin. C1 includes relaxed "
             "TMI-003 (0.092 km²/s², 0.145°).", fontsize=7, color=INK2)
    fig.tight_layout()
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / "fig_window_probabilistic.png")
    plt.close(fig)


if __name__ == "__main__":
    main()
