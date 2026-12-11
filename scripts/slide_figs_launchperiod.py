"""Slide versions of the launch-period figures (short titles, large text, minimal annotation).
Run: python scripts/slide_figs_launchperiod.py"""
import sys
from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from kairos.pad import PAD_LAT_GD as PAD_LAT_DEG, PAD_LON as PAD_LON_DEG  # noqa: E402
CSV = ROOT / "results" / "AE443_LaunchPeriod_daily.csv"
OUT = ROOT / "results" / "figs" / "slides"

FIGSIZE_IN = (12, 6.3)
AZ_LIMIT_DEG = 37.0
AZ_HOLD_DEG = 1.5
C3_MAX_KM2S2 = 11.0

GREEN, ORANGE, GREY, BLUE, INK, MUTED = "#1a7f37", "#d9822b", "#b5bcc6", "#4f6fd8", "#1f2328", "#59636e"

plt.rcParams.update({
    "font.size": 15, "axes.titlesize": 20, "axes.titleweight": "bold", "axes.titlelocation": "left",
    "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": MUTED,
    "axes.grid": True, "axes.grid.axis": "y", "grid.color": "#e6e8eb", "axes.axisbelow": True,
    "xtick.color": INK, "ytick.color": INK, "savefig.dpi": 200, "savefig.bbox": "tight",
})


def load():
    d = pd.read_csv(CSV, parse_dates=["date"])
    d["conditional"] = (~d["in_period"] & (d["flight_azimuth_deg"] >= AZ_LIMIT_DEG)
                        & (d["flight_azimuth_deg"] < AZ_LIMIT_DEG + AZ_HOLD_DEG)
                        & (d["C3_km2s2"] <= C3_MAX_KM2S2))
    return d


def fig_margin(d):
    p = d[d["in_period"]]
    start, end = p["date"].min(), p["date"].max()
    d = d[(d["date"] >= start - pd.Timedelta(days=12)) & (d["date"] <= end + pd.Timedelta(days=5))]
    col = [GREEN if ip else ORANGE if c else GREY for ip, c in zip(d["in_period"], d["conditional"])]
    m = "margin_beyond_reserve_allowance_ms"

    fig, ax = plt.subplots(figsize=FIGSIZE_IN)
    ax.bar(d["date"], d[m], width=0.8, color=col)
    ax.set_title(f"Positive margin every day: {start:%b} {start.day} – {end:%b} {end.day} ({len(p)} days)")
    ax.set_ylabel("margin beyond the 100 m/s\nallowance [m/s]")   # reserve 0 since 2026-12-10
    ymax = 1.3 * d[m].max()             # data-relative (was a fixed 380, which clipped the budget margins)
    ax.set_ylim(0, ymax)

    def note(row, text, dy=55, dx_days=0):
        ax.annotate(text, (row["date"], row[m]), (row["date"] + pd.Timedelta(days=dx_days), row[m] + dy),
                    ha="center", fontsize=14, color=INK, arrowprops=dict(arrowstyle="-", color=MUTED, lw=1))

    base = p.iloc[0]
    note(base, f"Baseline\n+{base[m]:.0f}", dy=60, dx_days=4)
    worst = p[p[m] == p[m].min()]
    w_mid = worst.iloc[len(worst) // 2]
    days = f"{worst['date'].iloc[0]:%b} {worst['date'].iloc[0].day}"
    if len(worst) > 1:
        days += f"–{worst['date'].iloc[-1].day}"
    note(w_mid, f"Worst {days}\n+{w_mid[m]:.0f}")
    best = p.loc[p[m].idxmax()]
    note(best, f"Best\n+{best[m]:.0f}", dy=25)

    for x, label, ha in ((start - pd.Timedelta(hours=12), f"opens: azimuth\n≥ {AZ_LIMIT_DEG:.0f}° + {AZ_HOLD_DEG}°", "right"),
                         (end + pd.Timedelta(hours=12), f"closes:\nC3 > {C3_MAX_KM2S2:.0f}", "left")):
        ax.axvline(x, color=MUTED, lw=1.2, ls="--")
        ax.text(x + pd.Timedelta(hours=-18 if ha == "right" else 18), 0.97 * ymax, label, ha=ha, va="top", fontsize=13,
                color=MUTED)
    if d["conditional"].any():
        c = d[d["conditional"]]
        ax.text(c["date"].mean(), c[m].max() + 12, "range\nruling", ha="center", fontsize=12, color=ORANGE)

    ax.xaxis.set_major_locator(mdates.WeekdayLocator(byweekday=mdates.MO, interval=2))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
    fig.savefig(OUT / "slide_launchperiod_1_margin.png")
    plt.close(fig)


def hours(s):
    h, mi = s.split(":")[:2]
    return int(h) + int(mi) / 60


def fig_window(d):
    p = d[d["in_period"]].copy()
    p["open_h"], p["close_h"] = p["window_open_EDT"].map(hours), p["window_close_EDT"].map(hours)
    p["t0_h"] = p["launch_EDT"].map(lambda s: hours(s) + int(s.split(":")[2]) / 3600)

    fig, ax = plt.subplots(figsize=FIGSIZE_IN)
    ax.bar(p["date"], p["close_h"] - p["open_h"], bottom=p["open_h"], width=0.75, color=BLUE, alpha=0.55,
           label="launch window")
    ax.plot(p["date"], p["t0_h"], color=INK, lw=2, marker="o", ms=3.5, label="optimal liftoff")
    ax.set_title(f"Daily launch window: {p['window_min'].min():.0f}–{p['window_min'].max():.0f} min, every day")
    ax.set_ylabel("time of day [EDT]")
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{int(v):02d}:00"))
    ax.set_ylim(11, 18.5)

    b = p.iloc[0]
    ax.annotate(f"Baseline {b['date']:%b} {b['date'].day}\n{b['window_open_EDT']}–{b['window_close_EDT']} EDT",
                (b["date"], b["close_h"]), (b["date"] + pd.Timedelta(days=4), 17.4), fontsize=14, color=INK,
                arrowprops=dict(arrowstyle="-", color=MUTED, lw=1))
    ax.legend(loc="upper right", frameon=False, fontsize=13)
    ax.xaxis.set_major_locator(mdates.WeekdayLocator(byweekday=mdates.MO))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
    fig.savefig(OUT / "slide_launchperiod_2_window.png")
    plt.close(fig)


AZ_MAX_DEG = 114.0
R_E_KM = 6378.137
RAY_KM = 1900.0
RED = "#cf222e"
LANDMARKS = {"Cape Hatteras": (35.25, -75.53), "Bermuda": (32.30, -64.78)}


def coastline():
    """Coastline polylines [lon, lat] embedded in AE443_LaunchPeriod.ipynb (Figure 3 cell), reused for the map."""
    import json
    nb = json.loads((ROOT / "notebooks" / "AE443_LaunchPeriod.ipynb").read_text(encoding="utf8"))
    for c in nb["cells"]:
        src = "".join(c["source"])
        if src.startswith("COAST = json.loads('"):
            return json.loads(src[len("COAST = json.loads('"):src.index("')")])
    raise RuntimeError("COAST data not found in AE443_LaunchPeriod.ipynb")


def ray(az_deg, dist_km=RAY_KM, n=60):
    """Great-circle points (lat, lon) [deg] from the pad along azimuth az_deg."""
    import numpy as np
    la, lo, a = np.radians(PAD_LAT_DEG), np.radians(PAD_LON_DEG), np.radians(az_deg)
    d = np.linspace(0, dist_km, n) / R_E_KM
    la2 = np.arcsin(np.sin(la) * np.cos(d) + np.cos(la) * np.sin(d) * np.cos(a))
    lo2 = lo + np.arctan2(np.sin(a) * np.sin(d) * np.cos(la), np.cos(d) - np.sin(la) * np.sin(la2))
    return np.degrees(la2), np.degrees(lo2)


def fig_azimuth(d):
    import numpy as np
    p = d[d["in_period"]]
    lo_az, hi_az = p["flight_azimuth_deg"].min(), p["flight_azimuth_deg"].max()
    base = p.iloc[0]

    fig, ax = plt.subplots(figsize=FIGSIZE_IN)
    ax.grid(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_visible(False)
    ax.set_xticks([]); ax.set_yticks([])
    for seg in coastline():
        seg = np.array(seg)
        ax.plot(seg[:, 0], seg[:, 1], color=GREY, lw=0.8, zorder=1)

    la, lo = ray(AZ_LIMIT_DEG)
    ax.plot(lo, la, color=RED, lw=1.6, ls="--", zorder=2)
    ax.text(lo[-1] + 0.4, la[-1], f"{AZ_LIMIT_DEG:.0f}°", color=RED, fontsize=14, va="center")
    la, lo = ray(base["flight_azimuth_deg"])
    ax.plot(lo, la, color=BLUE, lw=3, zorder=3)
    for name, (lat, lon) in LANDMARKS.items():
        ax.plot(lon, lat, "o", color=INK, ms=6, zorder=4)
        left = name == "Cape Hatteras"
        ax.text(lon + (-0.5 if left else 0.4), lat - (0 if left else 0.5), name, fontsize=14, color=INK,
                ha="right" if left else "left", va="center" if left else "top")
    ax.plot(PAD_LON_DEG, PAD_LAT_DEG, marker="*", ms=22, color="#f2b705", mec=INK, zorder=5)

    ax.set_xlim(-84, -56); ax.set_ylim(22.5, 45)
    ax.set_aspect(1 / np.cos(np.radians(33)))
    fig.savefig(OUT / "slide_launchperiod_3_azimuth.png")
    plt.close(fig)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    data = load()
    fig_margin(data)
    fig_window(data)
    fig_azimuth(data)
    print("wrote", *sorted(x.name for x in OUT.glob("slide_launchperiod_*.png")))
