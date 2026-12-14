"""CDR slide figures added 2026-12-13 (docs/slides_CDR_outline_2026-12-13.md), slide style of slide_figs_performance.

  slide_engineout_boundary.png  latest fatal engine-out time per day (lean 12-12 boundary run, 472.2 kg fairing)
  slide_mr_allowable.png        P(C2 fail) vs stage-2 O/F 1-sigma, with and without fuel bias (Apr 26)
  slide_winds_density.png       margin used by winds and density vs the 100 m/s allowance (Apr 26)
  slide_variance.png            variance shares of the margin after TMI (flown MC, Apr 26)
  slide_acceleration.png        thrust acceleration liftoff to TECO (Apr 6 baseline)
  slide_dispersion_margin.png   histogram of the 2,500 flown margins (Apr 26, no O/F error)
  slide_mga_lever.png           worst-day margin: baseline / full growth 250 km / full growth 200 km

Inputs: results/AE443_EngineOut_boundary.csv, AE443_MR_scan.csv, AE443_MR_bias.csv, AE443_MR_allowable.csv,
AE443_MR_bias_allowable.csv, AE443_WindDensity_cases.csv, AE443_MRFlown_variance.csv,
AE443_MRFlown_Apr26_samples.csv, AE443_WhatIf200_summary.csv, AE443_StackCheck.csv; kairos.flight.baseline().
No gray footnotes (Adi 2026-12-13): context goes in the slide text, not in the figure.
Usage (repo root): python scripts/slide_figs_cdr.py
"""
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from slide_figs_performance import (OUT, FIGSIZE_IN, ALLOWANCE_MS, INK, MUTED, GREY, BLUE, ORANGE,  # noqa: E402
                                    GREEN, RED)

RES = ROOT / "results"
TARGET_P = 1 - 0.99865
DAY = "Apr 26"


def fig_engineout_boundary():
    d = pd.read_csv(RES / "AE443_EngineOut_boundary.csv")
    d = d[d.criterion.str.startswith("beyond allowance")].copy()
    d["date"] = pd.to_datetime(d.day)
    d = d.sort_values("date")
    labels = [f"{x:%b} {x.day}" for x in d.date]
    y = np.arange(len(d))[::-1]
    fig, ax = plt.subplots(figsize=FIGSIZE_IN)
    t = d.latest_fatal_estimate_s.to_numpy()
    ax.barh(y, t, color=RED, alpha=0.35, height=0.55, edgecolor="white", linewidth=2)
    ax.barh(y, 160 - t, left=t, color=GREEN, alpha=0.35, height=0.55, edgecolor="white", linewidth=2)
    for yi, (ti, g, worst) in zip(y, zip(t, d.max_gimbal_deg, d.worst_nominal_day)):
        ax.plot([ti, ti], [yi - 0.3, yi + 0.3], color=INK, lw=2.5)
        ax.text(ti + 2, yi, f"T+{ti:.1f} s  (gimbal {g:.1f}° of 5.8°){'   worst day' if worst else ''}",
                va="center", fontsize=14, color=INK)
    ax.set_yticks(y, labels)
    ax.set_xlim(0, 160); ax.set_ylim(-0.5, y[0] + 1.0); ax.grid(axis="y", visible=False)
    ax.set_xlabel("time of stage-1 engine failure [s after liftoff]")
    ax.set_title(f"An engine lost after T+{np.ceil(t.max()):.0f} s still leaves the {ALLOWANCE_MS:.0f} m/s allowance")
    ax.text(3, y[0] + 0.4, "too early: margin < allowance", color=RED, fontsize=13, va="bottom")
    ax.text(157, y[0] + 0.4, "completes TMI with the allowance intact", color=GREEN, fontsize=13, va="bottom",
            ha="right")
    fig.savefig(OUT / "slide_engineout_boundary.png")
    plt.close(fig)


def fig_mr_allowable():
    s = pd.read_csv(RES / "AE443_MR_scan.csv")
    s = s[(s.case == DAY) & (s.config == "S2 engine + loading")].sort_values("sigma_pct")
    b = pd.read_csv(RES / "AE443_MR_bias.csv")
    b = b[(b.case == DAY) & (b.config == "S2 engine + loading") & (b.criterion == "C2")].sort_values("sigma_pct")
    a = pd.read_csv(RES / "AE443_MR_allowable.csv").set_index(["case", "config"]).loc[(DAY, "S2 engine + loading")]
    ab = pd.read_csv(RES / "AE443_MR_bias_allowable.csv").set_index(["case", "config", "criterion"]).loc[
        (DAY, "S2 engine + loading", "C2")]
    x0, x1 = float(a.sigma_allow_C2_pct), float(ab.sigma_allow_bias_pct)
    fig, ax = plt.subplots(figsize=FIGSIZE_IN)
    clip = lambda p: np.clip(p, 1e-6, None)
    ax.semilogy(s.sigma_pct, clip(s.p_C2), color=BLUE, lw=3)
    ax.semilogy(b.sigma_pct, clip(b.p_fail_bias), color=ORANGE, lw=3, ls="--")
    ax.axhline(TARGET_P, color=INK, lw=1.5, ls=":")
    ax.text(0.595, TARGET_P * 1.25, "target 99.865 % per day", ha="right", va="bottom", fontsize=13, color=INK)
    for x, c, lab in ((x0, BLUE, f"no bias\n≤ {x0:.2f} %"),
                      (x1, ORANGE, f"fuel bias −{-ab.b2_at_allow_pct:.2f} %\n≤ {x1:.2f} %  (−{-ab.nominal_cost_at_allow_ms:.0f} m/s nominal)")):
        ax.plot(x, TARGET_P, "o", color=c, ms=10, zorder=5, markeredgecolor="white", markeredgewidth=2)
        ax.annotate(lab, (x, TARGET_P), (x + 0.015, TARGET_P / 12), fontsize=13, color=INK,
                    arrowprops=dict(arrowstyle="-", color=MUTED, lw=1))
    ax.set_xlim(0, 0.6); ax.set_ylim(1e-6, 1)
    ax.set_xlabel("stage-2 engine and loading mixture-ratio error, each [% 1σ]")
    ax.set_ylabel("P(margin < allowance), worst day")
    ax.set_title("Stage-2 mixture ratio must be held to about 0.17 % (1σ)")
    ax.legend(handles=[plt.Line2D([], [], color=BLUE, lw=3, label="loaded for both tanks to empty together"),
                       plt.Line2D([], [], color=ORANGE, lw=3, ls="--", label="with optimal fuel bias")],
              loc="lower right", frameon=False, fontsize=13)
    fig.savefig(OUT / "slide_mr_allowable.png")
    plt.close(fig)


def fig_winds_density():
    w = pd.read_csv(RES / "AE443_WindDensity_cases.csv")
    w = w[w.day == DAY]

    def pick(group, **k):
        r = w[w.group == group]
        for c, v in k.items():
            r = r[np.isclose(r[c], v)] if isinstance(v, float) else r[r[c] == v]
        return -float(r.dmargin_ms.iloc[0])
    rows = [("95 % headwind", pick("wind", case="envelope", direction="headwind", pct=95.0), BLUE),
            ("99 % headwind", pick("wind", case="envelope", direction="headwind", pct=99.0), BLUE),
            ("density +10 %", pick("density", density_frac=0.10), ORANGE),
            ("density +20 %", pick("density", density_frac=0.20), ORANGE),
            ("95 % headwind + density +10 %", pick("wind + density", direction="headwind", pct=95.0, density_frac=0.10), GREY),
            ("99 % headwind + density +20 %", pick("wind + density", direction="headwind", pct=99.0, density_frac=0.20), GREY)]
    y = np.arange(len(rows))[::-1]
    fig, ax = plt.subplots(figsize=FIGSIZE_IN)
    for yi, (lab, v, c) in zip(y, rows):
        ax.barh(yi, v, color=c, height=0.6, edgecolor="white", linewidth=2)
        ax.text(v + 1.5, yi, f"{v:.0f} m/s", va="center", fontsize=14, color=INK)
    ax.axvline(ALLOWANCE_MS, color=INK, lw=1.5, ls=":")
    ax.text(ALLOWANCE_MS - 1.5, (y[0] + y[1]) / 2, f"{ALLOWANCE_MS:.0f} m/s\nallowance", ha="right", va="center", fontsize=13, color=INK)
    ax.set_yticks(y, [r[0] for r in rows]); ax.grid(axis="y", visible=False)
    ax.set_xlim(0, 110); ax.set_xlabel("margin used [m/s]")
    ax.set_title("Winds and density use at most half of the allowance")
    fig.savefig(OUT / "slide_winds_density.png")
    plt.close(fig)


NAMES = {"isp2": "stage-2 Isp", "dry2": "stage-2 dry mass", "pen2": "stage-2 mixture ratio",
         "isp1": "stage-1 Isp", "thr1": "stage-1 thrust", "dry1": "stage-1 dry mass", "pen1": "stage-1 mixture ratio",
         "thr2": "stage-2 thrust", "cd": "drag coefficient", "z_est": "stage-1 thrust estimate"}


def fig_variance():
    v = pd.read_csv(RES / "AE443_MRFlown_variance.csv")
    v = v[v.case == DAY].sort_values("share")
    v = v[v.share >= 0.005]
    y = np.arange(len(v))
    fig, ax = plt.subplots(figsize=FIGSIZE_IN)
    cols = [ORANGE if k == "pen2" else BLUE for k in v.input]
    ax.barh(y, 100 * v.share, color=cols, height=0.6, edgecolor="white", linewidth=2)
    for yi, sh in zip(y, v.share):
        ax.text(100 * sh + 0.6, yi, f"{100 * sh:.0f} %", va="center", fontsize=14, color=INK)
    ax.set_yticks(y, [NAMES[k] for k in v.input]); ax.grid(axis="y", visible=False)
    ax.set_xlim(0, 45); ax.set_xlabel("share of the margin variance [%]")
    ax.set_title("Stage 2 drives the spread; stage-1 thrust no longer does")
    sd, r2 = float(v.sd_margin_ms.iloc[0]), float(v.r2.iloc[0])
    fig.savefig(OUT / "slide_variance.png")
    plt.close(fig)


def fig_acceleration():
    """Thrust acceleration T/m [g] from liftoff to TECO (April 6 baseline)."""
    sys.path.insert(0, str(ROOT / "src"))
    from kairos import flight
    from kairos.constants import G0
    F = flight.baseline()
    H, B, veh = F["H"], F["B"], F["veh"]
    c1 = veh.s1.engine.c_ms
    t1, m1 = np.asarray(H["t"]), np.asarray(H["m"])
    a1 = -np.gradient(m1, t1) * c1 / m1 / G0                         # stage 1: thrust from the mass flow (throttle)
    T2, cap = veh.s2.engine.thrust_N, veh.a_cap
    t2 = F["t_ign_s2"] + B["hist"][:, 0]; m2 = B["hist"][:, 5]
    a2 = np.minimum(T2, cap * m2) / m2 / G0                            # stage 2: full thrust, 6 g cap
    t3 = F["t_tmi_ign"] + F["h_tmi"][:, 0]; m3 = F["h_tmi"][:, 5]
    a3 = np.minimum(T2, cap * m3) / m3 / G0
    fig, (ax, bx) = plt.subplots(1, 2, figsize=FIGSIZE_IN, sharey=True, gridspec_kw=dict(width_ratios=[4, 1], wspace=0.05))
    for a in (ax, bx):
        a.axhline(6.0, color=RED, lw=1.5, ls="--")
    ax.plot(t1, a1, color=GREY, lw=3); ax.plot(t2, a2, color=BLUE, lw=3); bx.plot(t3, a3, color=BLUE, lw=3)
    ax.text(10, 6.15, "6 g limit (RFP App. A3)", color=RED, fontsize=14)
    i_q = int(np.argmin(np.where((t1 > 30) & (t1 < 80), a1, np.inf)))
    ax.annotate("max-q throttle", (t1[i_q], a1[i_q]), (t1[i_q] + 25, a1[i_q] - 1.0), fontsize=14, color=INK,
                arrowprops=dict(arrowstyle="-", color=INK, lw=1))
    ax.annotate(f"MECO {a1[-1]:.1f} g", (t1[-1], a1[-1]), (t1[-1] + 30, a1[-1] - 0.7), fontsize=14, color=INK,
                arrowprops=dict(arrowstyle="-", color=INK, lw=1))
    ax.annotate(f"SECO-1 {a2[-1]:.1f} g", (t2[-1], a2[-1]), (t2[-1] - 170, a2[-1] + 1.0), fontsize=14, color=INK,
                arrowprops=dict(arrowstyle="-", color=INK, lw=1))
    bx.text(t3[0] + 2, 1.0, "TMI:\nreaches and\nholds 6 g", fontsize=14, color=INK)
    bx.set_xticks([1470, 1530])
    ax.set_xlim(0, t2[-1] + 15); bx.set_xlim(t3[0] - 5, t3[-1] + 5); ax.set_ylim(0, 6.8)
    ax.set_xlabel("time from liftoff [s]"); bx.set_xlabel("[s]")
    ax.set_ylabel("thrust acceleration [g]")
    ax.set_title("Stage 1 ends below the 6 g limit; stage 2 holds 6 g only in TMI")
    ax.legend(handles=[plt.Line2D([], [], color=GREY, lw=3, label="stage 1"),
                       plt.Line2D([], [], color=BLUE, lw=3, label="stage 2")], loc="upper left", bbox_to_anchor=(0.0, 0.9),
              frameon=False)
    fig.savefig(OUT / "slide_acceleration.png")
    plt.close(fig)


def fig_dispersion_margin():
    """Histogram of the 2,500 flown policy-(a) margins on the worst day (no O/F error)."""
    d = pd.read_csv(RES / "AE443_MRFlown_Apr26_samples.csv")
    m = d.margin_base_est_ms.to_numpy()
    fig, ax = plt.subplots(figsize=FIGSIZE_IN)
    ax.hist(m, bins=np.arange(0, 800, 20), color=BLUE, edgecolor="white", linewidth=1.5)
    ax.axvline(ALLOWANCE_MS, color=RED, lw=2, ls="--")
    ax.text(ALLOWANCE_MS + 8, ax.get_ylim()[1] * 0.9, f"{ALLOWANCE_MS:.0f} m/s allowance", color=RED, fontsize=14)
    lo = m.min()
    ax.annotate(f"lowest of {len(m):,}:\n+{lo:.0f} m/s", (lo, 2), (ALLOWANCE_MS + 12, ax.get_ylim()[1] * 0.62), fontsize=14,
                color=INK, arrowprops=dict(arrowstyle="-", color=INK, lw=1))
    ax.text(0.98, 0.9, f"mean {m.mean():.0f} m/s\nSD {m.std(ddof=1):.0f} m/s\n0 of {len(m):,} below the allowance",
            transform=ax.transAxes, ha="right", va="top", fontsize=15, color=INK)
    ax.set_xlim(0, 800); ax.grid(axis="x", visible=False)
    ax.set_xlabel("margin after TMI [m/s]"); ax.set_ylabel("flights")
    ax.set_title(f"Every dispersed flight keeps the allowance (worst day, {DAY})")
    fig.savefig(OUT / "slide_dispersion_margin.png")
    plt.close(fig)


def fig_mga_lever():
    """Worst-day margin: baseline, full booked mass growth at 250 km, and at 200 km; bar = nominal, dot = worst flight."""
    w = pd.read_csv(RES / "AE443_WhatIf200_summary.csv").set_index("case").loc[DAY]
    st = pd.read_csv(RES / "AE443_StackCheck.csv")
    st = st[(st.case == DAY) & (st.vehicle == "as flown") & (st.weather == "no wind")].set_index("mga").worst_ms
    rows = [("Baseline (250 km)", float(w.nominal_250), float(st["no MGA"]), GREEN),
            ("Full mass growth, 250 km", float(w.nominal_250 + (w.nominal_200_mga - w.nominal_200)), float(st["full MGA"]), ORANGE),
            ("Full mass growth, 200 km", float(w.nominal_200_mga), float(w.min_base_mga), BLUE)]
    y = np.arange(len(rows))[::-1]
    fig, ax = plt.subplots(figsize=FIGSIZE_IN)
    for yi, (lab, nom, worst, c) in zip(y, rows):
        ax.barh(yi, nom, color=c, height=0.55, edgecolor="white", linewidth=2)
        ax.text(nom + 8, yi + 0.08, f"nominal {nom:.0f}", va="center", fontsize=14, color=INK)
        ax.plot(worst, yi, "D", color=INK, ms=11, zorder=5)
        ax.text(worst + 8, yi - 0.2, f"worst of 2,500: {worst:+.0f}".replace("-", "−"), va="center", fontsize=13, color=INK)
    ax.axvline(0, color=INK, lw=1)
    ax.axvline(ALLOWANCE_MS, color=RED, lw=2, ls="--")
    ax.text(ALLOWANCE_MS + 5, y[-1] - 0.45, f"{ALLOWANCE_MS:.0f} m/s allowance", color=RED, fontsize=14, va="top")
    ax.set_yticks(y, [r[0] for r in rows]); ax.grid(axis="y", visible=False)
    ax.set_xlim(-80, 620); ax.set_ylim(y[-1] - 0.7, y[0] + 0.5); ax.set_xlabel(f"margin after TMI, worst day ({DAY}) [m/s]")
    ax.set_title("A 200 km parking orbit recovers the mass-growth margin")
    fig.savefig(OUT / "slide_mga_lever.png")
    plt.close(fig)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    fig_engineout_boundary()
    fig_mr_allowable()
    fig_winds_density()
    fig_variance()
    fig_acceleration()
    fig_dispersion_margin()
    fig_mga_lever()
    print("wrote slide_engineout_boundary, slide_mr_allowable, slide_winds_density, slide_variance, slide_acceleration, "
          "slide_dispersion_margin, slide_mga_lever (.png)")
