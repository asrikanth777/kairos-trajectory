"""Figures and the payload-vs-C3 table for the report section (report_section.md), from the baseline results.

  notebooks/figs/fig_report_ascent_profile.png   altitude, inertial velocity, dynamic pressure, axial acceleration and
                                                 inertial flight-path angle vs time, liftoff -> SECO-1 (Apr 6 2033),
                                                 from results/AE443_Nominal_trajectory.csv and _events.csv
  notebooks/figs/fig_report_margin_vs_date.png   margin after TMI vs launch date over the launch period
                                                 (results/AE443_LaunchPeriod_daily.csv), with the 100 m/s allowance and
                                                 allowance + 3 sigma levels
  results/AE443_Payload_vs_C3.csv / .md          margin after TMI at C3 8.43-11 (Apr 6 geometry, flown) and the payload
                                                 the margin allows, linear in the PAF-sweep slope
                                                 (results/AE443_PAF_summary.csv)
Usage (repo root): python scripts/report_figures.py
"""
import os
import sys
import textwrap
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                   # noqa: E402
import matplotlib.dates as mdates                                 # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from kairos import flight                                         # noqa: E402
from kairos.mission import Mission                                # noqa: E402

RES, FIGS = ROOT / "results", ROOT / "notebooks" / "figs"
BLUE, INK, INK2, GRID = "#257de0", "#191919", "#666666", "#e6e6e6"   # dataviz reference palette: series 1, text, grid
plt.rcParams.update({"font.size": 9, "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2,
                     "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
                     "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True, "lines.linewidth": 2,
                     "savefig.dpi": 200, "savefig.bbox": "tight", "figure.facecolor": "white"})


def ascent_profile():
    T = pd.read_csv(RES / "AE443_Nominal_trajectory.csv")
    T = T[T.phase != "TMI burn"]
    ev = pd.read_csv(RES / "AE443_Nominal_events.csv").dropna(subset=["t_s"]).set_index("event")
    marks = [("Max q", ev.loc["max q", "t_s"]), ("MECO", ev.loc["MECO", "t_s"]),
             ("Fairing", ev.loc["fairing jettison", "t_s"]), ("SECO-1", ev.loc["SECO-1 / parking-orbit insertion", "t_s"])]
    panels = [("alt_km", "Altitude [km]"), ("v_inertial_ms", "Inertial velocity [m/s]"), ("q_kPa", "Dynamic pressure [kPa]"),
              ("axial_load_g", "Axial acceleration [g]"), ("gamma_inertial_deg", "Flight-path angle [deg]")]
    fig, axs = plt.subplots(5, 1, figsize=(6.5, 9.0), sharex=True)
    for ax, (col, lab) in zip(axs, panels):
        d = T[T[col].notna()]
        if col == "axial_load_g":           # stage-2 ignition jump: plot each phase separately (no line across staging)
            for _, g in d.groupby("phase", sort=False):
                ax.plot(g.t_s, g[col], color=BLUE)
        else:
            ax.plot(d.t_s, d[col], color=BLUE)
        ax.set_ylabel(lab)
        for name, t in marks:
            ax.axvline(t, color=INK2, lw=0.8, ls=(0, (3, 3)), zorder=0)
    for name, t in marks:
        axs[0].annotate(name, (t, axs[0].get_ylim()[1]), xytext=(2, -2), textcoords="offset points",
                        fontsize=8, color=INK2, va="top", rotation=90)
    axs[2].annotate("Throttle holds 35 kPa", (50.0, 35.0), xytext=(80, 27), fontsize=8, color=INK2,
                    arrowprops=dict(arrowstyle="-", color=INK2, lw=0.6))
    axs[3].axhline(6.0, color=INK2, lw=0.8, ls=(0, (1, 2)))
    axs[3].annotate("6 g limit", (10, 6.0), xytext=(0, 3), textcoords="offset points", fontsize=8, color=INK2)
    axs[-1].set_xlabel("Time from liftoff [s]")
    axs[-1].set_xlim(0, T.t_s.max() + 10)
    fig.suptitle("Baseline ascent, 6 April 2033 (C3 8.43 km²/s², i = 54.6°):\nliftoff to parking-orbit insertion",
                 x=0.02, y=0.995, ha="left", fontsize=10, color=INK)
    fig.tight_layout(rect=(0, 0.03, 1, 0.97))
    fig.text(0.02, 0.005, textwrap.fill("Stage 1 to T+156.5 s, 4 s coast, stage 2 to SECO-1 at T+517.9 s. Dynamic pressure "
             "shown for stage 1 (stage-2 drag neglected). TMI burn (T+24:22 to T+25:43) not shown.", 110),
             fontsize=7.5, color=INK2)
    out = FIGS / "fig_report_ascent_profile.png"
    fig.savefig(out); plt.close(fig)
    return out


def margin_vs_date(sigma3):
    d = pd.read_csv(RES / "AE443_LaunchPeriod_daily.csv")
    p = d[d.in_period].copy()
    p["day"] = pd.to_datetime(p.date)
    fig, ax = plt.subplots(figsize=(6.5, 3.2))
    ax.plot(p.day, p.margin_beyond_TMI_ms, color=BLUE, marker="o", ms=3)
    allow = Mission().loss_allow_ms
    for y, lab in ((allow, f"{allow:.0f} m/s allowance"), (allow + sigma3, f"allowance + 3σ ({allow + sigma3:.0f} m/s)")):
        ax.axhline(y, color=INK2, lw=0.8, ls=(0, (3, 3)))
        ax.annotate(lab, (p.day.iloc[0], y), xytext=(2, 3), textcoords="offset points", fontsize=8, color=INK2)
    w, b = p.loc[p.margin_beyond_TMI_ms.idxmin()], p.loc[p.margin_beyond_TMI_ms.idxmax()]
    for r, va, dy in ((w, "top", -6), (b, "bottom", 6)):
        ax.annotate(f"{r.day:%d %b}: {r.margin_beyond_TMI_ms:.0f}", (r.day, r.margin_beyond_TMI_ms), xytext=(0, dy),
                    textcoords="offset points", ha="center", va=va, fontsize=8, color=INK)
    ax.set_ylim(0, p.margin_beyond_TMI_ms.max() * 1.15)
    ax.set_ylabel("Margin after TMI [m/s]")
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
    ax.set_title("Margin after TMI by launch date, 2033 launch period (48 days)", loc="left", fontsize=10, color=INK)
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    fig.text(0.01, 0.0, textwrap.fill("Baseline vehicle; each day at its own C3 and parking inclination. The low point near "
             "28 April follows the rising C3 at high inclination; mid-May days launch due east (i = 28.4°).", 110),
             fontsize=7.5, color=INK2)
    out = FIGS / "fig_report_margin_vs_date.png"
    fig.savefig(out); plt.close(fig)
    return out


def payload_vs_c3(sigma3):
    paf = pd.read_csv(RES / "AE443_PAF_summary.csv").set_index("case")
    slope = -float(paf.loc["Apr 6", "slope_ms_per_100kg"]) / 100.0          # [m/s per kg] of stage-2 mass
    allow = Mission().loss_allow_ms
    rows = []
    for c3 in (8.43, 9.0, 9.5, 10.0, 10.5, 11.0):
        F = flight.baseline(mis=Mission(c3_km2s2=c3))
        m = float(F["mrg"])
        rows.append(dict(C3_km2s2=c3, margin_after_TMI_ms=m, beyond_allowance_ms=m - allow,
                         beyond_allowance_3sigma_ms=m - allow - sigma3,
                         payload_max_kg_allowance=4312.65 + (m - allow) / slope,
                         payload_max_kg_allowance_3sigma=4312.65 + (m - allow - sigma3) / slope))
    df = pd.DataFrame(rows)
    df.to_csv(RES / "AE443_Payload_vs_C3.csv", index=False)
    md = ["<!-- generated by scripts/report_figures.py; Apr 6 geometry (i = 54.6 deg); payload linear in the PAF-sweep "
          f"slope {slope * 100:.1f} m/s per 100 kg -->", "",
          "| C3 [km²/s²] | Margin after TMI [m/s] | Beyond allowance [m/s] | Beyond allowance + 3σ [m/s] | "
          "Max payload, keeping allowance [kg] | Max payload, keeping allowance + 3σ [kg] |",
          "|---|---|---|---|---|---|"]
    for r in df.itertuples():
        md.append(f"| {r.C3_km2s2:.2f} | {r.margin_after_TMI_ms:,.0f} | {r.beyond_allowance_ms:,.0f} | "
                  f"{r.beyond_allowance_3sigma_ms:,.0f} | {r.payload_max_kg_allowance:,.0f} | "
                  f"{r.payload_max_kg_allowance_3sigma:,.0f} |")
    (RES / "AE443_Payload_vs_C3.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    return df, slope


ORANGE, AQUA, GREY = "#f47230", "#00b894", "#9a9a9a"      # dataviz reference palette slots 2, 3; neutral grey
CASES = [("6 Apr (baseline)", "2033-04-06"), ("28 Apr (worst)", "2033-04-28"),
         ("16 May (best)", "2033-05-16"), ("23 May (last day)", "2033-05-23")]


def case_budgets():
    """Delta-V budget (kairos.losses.budget) for the period days in CASES, each at its own C3 and inclination."""
    from kairos import losses
    d = pd.read_csv(RES / "AE443_LaunchPeriod_daily.csv").set_index("date")
    rows = []
    for name, date in CASES:
        r = d.loc[date]
        F = flight.baseline(mis=Mission(inc_deg=float(r.inc_deg), c3_km2s2=float(r.C3_km2s2)))
        b = losses.budget(F)
        rows.append(dict(case=name, date=date, C3=float(r.C3_km2s2), inc_deg=float(r.inc_deg),
                         capability=b["dv_vehicle"], speed=b["v_ins"] - b["v_rot"], gravity=b["gravity"],
                         steering=b["steering"], drag=b["drag"], yaw=b["yaw"], tmi=b["tmi_dv"], chill=b["closing"],
                         margin=b["left_ms"]))
    df = pd.DataFrame(rows)
    df["to_orbit"] = df.speed + df.gravity + df.steering + df.drag + df.yaw
    df.to_csv(RES / "AE443_DV_budget_cases.csv", index=False)
    return df


def ascent_profile_wide():
    """2 x 3 landscape version: altitude, velocity, q, axial acceleration, flight-path angle, stage-1 throttle."""
    T = pd.read_csv(RES / "AE443_Nominal_trajectory.csv")
    T = T[T.phase != "TMI burn"]
    ev = pd.read_csv(RES / "AE443_Nominal_events.csv").dropna(subset=["t_s"]).set_index("event")
    t_meco, t_seco = ev.loc["MECO", "t_s"], ev.loc["SECO-1 / parking-orbit insertion", "t_s"]
    marks = [("Max q", ev.loc["max q", "t_s"]), ("MECO", t_meco), ("Fairing", ev.loc["fairing jettison", "t_s"]),
             ("SECO-1", t_seco)]
    from kairos.vehicle import baseline_vehicle
    veh = baseline_vehicle()
    s1 = T[T.phase == "stage 1"]
    thr = -np.gradient(s1.mass_kg.values, s1.t_s.values) * veh.s1.engine.c_ms / veh.s1.engine.thrust_N
    panels = [("alt_km", "Altitude [km]", T), ("v_inertial_ms", "Inertial velocity [km/s]", T),
              ("q_kPa", "Dynamic pressure [kPa]", s1), ("axial_load_g", "Axial acceleration [g]", T),
              ("gamma_inertial_deg", "Flight-path angle [deg]", T), ("throttle", "Stage-1 throttle [%]", s1)]
    fig, axs = plt.subplots(2, 3, figsize=(12, 6.2), sharex="col")
    for ax, (col, lab, d) in zip(axs.flat, panels):
        if col == "throttle":
            ax.plot(s1.t_s, 100 * np.clip(thr, 0, 1.0), color=BLUE); ax.set_ylim(0, 110); ax.set_xlim(0, t_meco + 10)
            ax.annotate("35 kPa bucket\nT+42 to 58 s, min 80 %", (50, 80), xytext=(75, 40), fontsize=8, color=INK2,
                        arrowprops=dict(arrowstyle="-", color=INK2, lw=0.6))
        elif col == "axial_load_g":
            for _, g in d.groupby("phase", sort=False):
                ax.plot(g.t_s, g[col], color=BLUE)
            ax.axhline(6.0, color=INK2, lw=0.8, ls=(0, (1, 2)))
            ax.annotate("6 g limit", (300, 6.0), xytext=(0, 3), textcoords="offset points", ha="center",
                        fontsize=8, color=INK2)
        elif col == "v_inertial_ms":
            ax.plot(d.t_s, d[col] / 1e3, color=BLUE)
        else:
            ax.plot(d.t_s, d[col], color=BLUE)
        if col in ("q_kPa", "throttle"):
            ax.set_xlim(0, t_meco + 10)
        else:
            ax.set_xlim(0, t_seco + 10)
        ax.set_title(lab, loc="left", fontsize=9.5, color=INK)
        if col == "throttle":
            ax.set_ylim(0, 135)
        else:                                                    # headroom at the top for the event labels
            y0, y1 = ax.get_ylim()
            ax.set_ylim(y0, y1 + 0.30 * (y1 - y0))
        for name, t in marks:                                    # every event line labelled in every panel
            if t <= ax.get_xlim()[1]:
                ax.axvline(t, color=INK2, lw=0.7, ls=(0, (3, 3)), zorder=0)
                left = name in ("SECO-1", "MECO")
                ax.annotate(name, (t, 0.985), xycoords=ax.get_xaxis_transform(), xytext=(-2 if left else 2, 0),
                            textcoords="offset points", fontsize=7, color=INK2, rotation=90, va="top",
                            ha="right" if left else "left")
    axs[1, 2].set_xlabel("Time from liftoff [s]"); axs[1, 0].set_xlabel("Time from liftoff [s]")
    axs[1, 1].set_xlabel("Time from liftoff [s]")
    axs[0, 2].tick_params(labelbottom=True)
    fig.suptitle("Baseline ascent, 6 April 2033: liftoff to parking-orbit insertion (stage-1 panels end at MECO)",
                 x=0.01, ha="left", fontsize=10.5, color=INK)
    fig.tight_layout(rect=(0, 0.03, 1, 0.96))
    fig.text(0.01, 0.0, "Stage 1 to MECO T+156.5 s, 4 s coast, stage 2 to SECO-1 T+517.9 s (250 km circular). "
             "Dynamic pressure and throttle: stage 1 only (stage-2 drag neglected).", fontsize=7.5, color=INK2)
    out = FIGS / "fig_report_ascent_profile.png"
    fig.savefig(out); plt.close(fig)
    return out


def dv_figure(df, sigma3):
    """Left: baseline waterfall capability -> margin, allowance and 3 sigma inside it. Right: margin split by case."""
    allow = Mission().loss_allow_ms
    b = df.iloc[0]
    steps = [("Vehicle capability\n(rocket equation)", b.capability, "total"),
             ("Orbital speed gain", -b.speed, BLUE), ("Gravity loss", -b.gravity, GREY),
             ("Steering loss", -b.steering, GREY), ("Drag + yaw", -(b.drag + b.yaw), GREY),
             ("TMI burn", -(b.tmi + b.chill), BLUE), ("Allowance", -allow, ORANGE),
             ("Dispersion (3σ)", -sigma3, ORANGE), ("Margin", None, AQUA)]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.8), gridspec_kw={"width_ratios": [1.35, 1], "wspace": 0.55})
    level, ys = 0.0, []
    for i, (lab, v, col) in enumerate(steps):
        if col == "total":
            a1.barh(i, v, color=INK, height=0.62); level = v; txt, x = f"{v:,.0f}", v
        elif v is None:
            a1.barh(i, level, color=col, height=0.62); txt, x = f"{level:,.0f}", level
        else:
            a1.barh(i, v, left=level, color=col, height=0.62, edgecolor="white", linewidth=0.5)
            txt, x = f"{v:,.0f}", level; level += v
        a1.text(x + 120, i, txt, va="center", fontsize=8.5, color=INK)
    a1.set_yticks(range(len(steps)), [s[0] for s in steps]); a1.invert_yaxis()
    a1.set_xlim(0, b.capability * 1.12); a1.set_xlabel("ΔV [m/s]"); a1.grid(axis="y", visible=False)
    a1.set_title(f"ΔV budget, baseline day (6 Apr, C3 {b.C3:.2f})", loc="left", fontsize=10, color=INK)

    y = np.arange(len(df))
    spare = df.margin - allow - sigma3
    a2.barh(y, [allow] * len(df), color=ORANGE, height=0.55, label="Allowance (100)")
    a2.barh(y, [sigma3] * len(df), left=allow, color="#f9a77c", height=0.55, label=f"Dispersion 3σ ({sigma3:.0f})")
    a2.barh(y, spare, left=allow + sigma3, color=AQUA, height=0.55, label="Spare")
    for yi, (m, sp) in enumerate(zip(df.margin, spare)):
        a2.text(m + 8, yi, f"{sp:+.0f} spare\n({m:.0f} after TMI)", va="center", fontsize=8, color=INK)
    a2.set_yticks(y, [f"{r.case}\nC3 {r.C3:.2f}, i {r.inc_deg:.1f}°" for r in df.itertuples()], fontsize=8.5)
    a2.invert_yaxis(); a2.set_xlim(0, df.margin.max() * 1.45); a2.set_xlabel("Margin after TMI [m/s]")
    a2.grid(axis="y", visible=False)
    a2.legend(loc="upper center", bbox_to_anchor=(0.45, -0.16), ncol=3, fontsize=7.5, frameon=False)
    a2.set_title("Margin after TMI, by launch day", loc="left", fontsize=10, color=INK)
    fig.text(0.01, -0.08, "Capability is the same vehicle every day; days differ through C3 (TMI) and parking inclination "
             "(Earth-rotation gain and losses). Margin = propellant left at TMI cutoff, expressed as ΔV.",
             fontsize=7.5, color=INK2)
    out = FIGS / "fig_report_dv_budget.png"
    fig.savefig(out); plt.close(fig)
    return out


def case_table_md(df, sigma3):
    allow = Mission().loss_allow_ms
    md = ["<!-- generated by scripts/report_figures.py (results/AE443_DV_budget_cases.csv) -->", "",
          "| Case | C3 [km²/s²] | i [deg] | To parking orbit [m/s] | of which losses [m/s] | TMI [m/s] | "
          "Margin after TMI [m/s] | Beyond allowance + 3σ [m/s] |", "|---|---|---|---|---|---|---|---|"]
    for r in df.itertuples():
        md.append(f"| {r.case} | {r.C3:.2f} | {r.inc_deg:.1f} | {r.to_orbit:,.0f} | "
                  f"{r.gravity + r.steering + r.drag + r.yaw:,.0f} | {r.tmi:,.0f} | {r.margin:,.0f} | "
                  f"{r.margin - allow - sigma3:+,.0f} |")
    (RES / "AE443_DV_budget_cases.md").write_text("\n".join(md) + "\n", encoding="utf-8")


MAP_DAYS = [("Baseline, 6 Apr", "2033-04-06", "#257de0"), ("Worst case, 28 Apr", "2033-04-28", "#f47230"),
            ("End of window, 23 May", "2033-05-23", "#00b894")]   # dataviz categorical slots 1-3


def azimuth_map():
    """Launch azimuth from LC-48: Eastern Range limits, the azimuth span used by the launch period (shaded) and the
    launch azimuth on three days (baseline, worst margin, end of window)."""
    sys.path.insert(0, str(ROOT / "scripts"))
    import slide_figs_launchperiod as L
    import textwrap
    plt.rcParams.update({"axes.grid": False})
    d = pd.read_csv(RES / "AE443_LaunchPeriod_daily.csv")
    p = d[d.in_period]
    az_lo, az_hi = float(p.flight_azimuth_deg.min()), float(p.flight_azimuth_deg.max())
    d = d.set_index("date")
    R = 1500.0
    fig, ax = plt.subplots(figsize=(8.0, 6.0))
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_xticks([]); ax.set_yticks([])
    sec = [L.ray(a, R, 2) for a in np.linspace(az_lo, az_hi, 60)]
    ax.fill([L.PAD_LON_DEG] + [s_[1][-1] for s_ in sec], [L.PAD_LAT_DEG] + [s_[0][-1] for s_ in sec],
            color="#e3eefb", zorder=0, lw=0)
    for seg in L.coastline():
        seg = np.array(seg)
        ax.plot(seg[:, 0], seg[:, 1], color="#c4c9d0", lw=0.7, zorder=1)
    for az, lab, rl, off, ha in ((L.AZ_LIMIT_DEG, "37° range limit", 1.12 * R, (-4, 4), "right"),
                                 (L.AZ_MAX_DEG, "114° range limit", 0.8 * R, (6, 4), "left")):
        la, lo = L.ray(az, 1.12 * R)
        ax.plot(lo, la, color="#cf222e", lw=1.0, ls=(0, (4, 3)), zorder=2)
        la_l, lo_l = L.ray(az, rl)
        ax.annotate(lab, (lo_l[-1], la_l[-1]), xytext=off, textcoords="offset points", fontsize=8.5, color="#cf222e",
                    ha=ha, va="bottom")
    for lab, date, col in MAP_DAYS:
        az = float(d.loc[date, "flight_azimuth_deg"])
        la, lo = L.ray(az, R)
        ax.plot(lo, la, color=col, lw=2.4, zorder=4)
        ax.annotate(f"{lab}: {az:.0f}°", (lo[-1], la[-1]), xytext=(5, 0), textcoords="offset points", fontsize=9,
                    color=INK, va="center")
    la, lo = L.ray(0.5 * (az_lo + az_hi), 0.62 * R)
    ax.annotate(f"launch period\n{az_lo:.0f}°–{az_hi:.0f}°", (lo[-1], la[-1]), ha="center", va="center", fontsize=9,
                color="#1757ac")
    for name, (lat, lon) in L.LANDMARKS.items():
        ax.plot(lon, lat, "o", color=INK2, ms=3.5, zorder=3)
        ax.annotate(name, (lon, lat), xytext=(-5, 0) if name == "Cape Hatteras" else (5, 0), textcoords="offset points",
                    ha="right" if name == "Cape Hatteras" else "left", va="center", fontsize=8.5, color=INK2)
    ax.plot(L.PAD_LON_DEG, L.PAD_LAT_DEG, marker="*", ms=15, color="#f2b705", mec=INK, zorder=6)
    ax.annotate("KSC LC-48", (L.PAD_LON_DEG, L.PAD_LAT_DEG), xytext=(-8, 0), textcoords="offset points", ha="right",
                va="center", fontsize=9, color=INK)
    ax.set_xlim(-83, -58); ax.set_ylim(22.5, 41.5)
    ax.set_aspect(1 / np.cos(np.radians(32)))
    ax.set_title("Launch azimuth from KSC LC-48 over the 2033 launch period", loc="left", fontsize=10.5, color=INK)
    fig.text(0.02, 0.02, textwrap.fill(
             f"Shaded: azimuths flown over the period ({az_lo:.1f}°–{az_hi:.0f}°), inside the Eastern Range limits "
             f"(37°–114°, dashed). The period opens when the azimuth clears 37° + 1.5° and closes on C3 ≤ 11. Lines: "
             f"launch azimuth on the baseline day, the worst-margin day and the last day.", 120), fontsize=7.5,
             color=INK2)
    out = FIGS / "fig_report_azimuth_map.png"
    fig.savefig(out); plt.close(fig)
    plt.rcParams.update({"axes.grid": True})
    return out

def disposal_map():
    """Stage-1 disposal: nominal impact point for every day of the period (light -> dark by date) and the 6 Apr
    dispersed footprint (open-loop policy), with the closest sample to land marked."""
    sys.path.insert(0, str(ROOT / "scripts"))
    import slide_figs_launchperiod as L
    import textwrap
    from matplotlib.colors import LinearSegmentedColormap
    plt.rcParams.update({"axes.grid": False})
    S = pd.read_csv(RES / "AE443_S1Footprint_summary.csv")
    S = S[S["mode"] == "fixed"].sort_values("date").reset_index(drop=True)
    fp = pd.read_csv(RES / "AE443_S1Footprint_samples.csv")
    fp = fp[(fp["mode"] == "fixed") & (fp.date == "2033-04-06") & (~fp.s1_failed.astype(bool))]
    near = fp.loc[fp.dist_to_land_km.idxmin()]
    cmap = LinearSegmentedColormap.from_list("ramp", ["#84b9f3", "#2370cd", "#0e3d7e"])
    fig, ax = plt.subplots(figsize=(7.6, 6.4))
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_xticks([]); ax.set_yticks([])
    for seg in L.coastline():
        seg = np.array(seg)
        ax.plot(seg[:, 0], seg[:, 1], color="#c4c9d0", lw=0.7, zorder=1)
    # Dispersed impacts banded by empirical central coverage of the along-track miss (dr_km dominates: cross-track
    # SD ~6 km vs hundreds of km along track). The footprint is skewed (long short tail from the S1 thrust cliff), so
    # bands are coverage levels (68.3 / 95.4 / 99.7 %), not +/- k*SD.
    cover = (2.0 * (fp.dr_km.rank(pct=True) - 0.5)).abs()
    bands = [(0.683, 0.954, "#f9b48f", "2σ (95.4 %)"), (0.954, 0.997, "#fcd9c4", "3σ (99.7 %)")]
    for lo, hi, col, lab in bands[::-1]:
        m = (cover > lo) & (cover <= hi)
        ax.scatter(fp.lon_deg[m], fp.lat_gd_deg[m], s=9, color=col, lw=0, zorder=2, label=lab)
    m = cover <= 0.683
    ax.scatter(fp.lon_deg[m], fp.lat_gd_deg[m], s=9, color="#e76624", lw=0, zorder=2.2, label="1σ (68.3 %)")
    m = cover > 0.997
    ax.scatter(fp.lon_deg[m], fp.lat_gd_deg[m], s=14, facecolor="none", edgecolor="#e76624", lw=0.8, zorder=2.1,
               label="outside 3σ")
    h, l = ax.get_legend_handles_labels()
    order = [l.index(x) for x in ("1σ (68.3 %)", "2σ (95.4 %)", "3σ (99.7 %)", "outside 3σ") if x in l]
    ax.legend([h[i] for i in order], [l[i] for i in order], title="6 Apr dispersed impacts", loc="upper right",
              fontsize=8, title_fontsize=8.5, frameon=False, markerscale=1.6)
    c = cmap(np.linspace(0, 1, len(S)))
    ax.scatter(S.nom_lon_deg, S.nom_lat_gd_deg, s=34, c=c, edgecolor="white", linewidth=0.8, zorder=4)
    first, last = S.iloc[0], S.iloc[-1]
    ax.annotate("6 Apr", (first.nom_lon_deg, first.nom_lat_gd_deg), xytext=(16, 10), textcoords="offset points",
                fontsize=9, color=INK)
    ax.annotate("16–23 May\n(due east)", (last.nom_lon_deg, last.nom_lat_gd_deg), xytext=(8, -4),
                textcoords="offset points", fontsize=9, color=INK, va="top")
    ax.plot(near.lon_deg, near.lat_gd_deg, "o", ms=9, mfc="none", mec="#cf222e", mew=1.4, zorder=5)
    ax.annotate(f"closest dispersed impact:\n{near.dist_to_land_km:.0f} km from the US coast", (near.lon_deg, near.lat_gd_deg),
                xytext=(-20, -50), textcoords="offset points", ha="right", fontsize=8.5, color="#cf222e",
                arrowprops=dict(arrowstyle="-", color="#cf222e", lw=0.6))
    for name, (lat, lon) in L.LANDMARKS.items():
        ax.plot(lon, lat, "o", color=INK2, ms=3.5, zorder=3)
        ax.annotate(name, (lon, lat), xytext=(-5, 0) if name == "Cape Hatteras" else (5, 0), textcoords="offset points",
                    ha="right" if name == "Cape Hatteras" else "left", va="center", fontsize=8.5, color=INK2)
    ax.plot(L.PAD_LON_DEG, L.PAD_LAT_DEG, marker="*", ms=15, color="#f2b705", mec=INK, zorder=6)
    ax.annotate("KSC LC-48", (L.PAD_LON_DEG, L.PAD_LAT_DEG), xytext=(-8, 0), textcoords="offset points", ha="right",
                va="center", fontsize=9, color=INK)
    ax.set_xlim(-82, -61); ax.set_ylim(25.5, 41)
    ax.set_aspect(1 / np.cos(np.radians(33)))
    ax.set_title("Stage-1 impact: at sea on every day of the period", loc="left", fontsize=10.5, color=INK)
    fig.text(0.02, 0.02, textwrap.fill(
             f"Coloured dots: nominal stage-1 impact for each of the {len(S)} launch days (light to dark by date), "
             f"{S.nom_downrange_km.min():,.0f}–{S.nom_downrange_km.max():,.0f} km downrange and at least "
             f"{S.nom_dist_to_land_km.min():.0f} km from land. Orange: 6 April dispersed impacts (open-loop policy), shaded by empirical coverage of the "
             f"along-track miss (1σ/2σ/3σ = central 68.3/95.4/99.7 %; the footprint is skewed short); none "
             f"on land across all {int(S.n.sum()):,} samples of the period.", 115), fontsize=7.5, color=INK2)
    out = FIGS / "fig_report_disposal_map.png"
    fig.savefig(out); plt.close(fig)
    plt.rcParams.update({"axes.grid": True})
    return out


def dispersion_hist(sigma3):
    """Margin after TMI across the dispersion Monte Carlo (6 Apr): re-optimised and open-loop policies, two panels on
    one x axis, with the allowance and allowance + 3 sigma levels; no-orbit samples counted in the open-loop label."""
    import textwrap
    allow = Mission().loss_allow_ms
    d = pd.read_csv(RES / "AE443_DispersionsPO_samples.csv")
    d = d[(d.case == "Apr 6") & (d.k_sigma == 3)]
    fig, axs = plt.subplots(2, 1, figsize=(7.5, 5.8), sharex=True)
    bins = np.arange(-600, 820, 20)
    for ax, mode, lab, col in ((axs[0], "reopt", "Re-optimised stage-1 steering", BLUE),
                               (axs[1], "fixed", "Open-loop stage-1 steering", ORANGE)):
        g = d[d["mode"] == mode]
        m = g.margin_after_TMI_ms.dropna()
        n, n_no = len(g), int(g.margin_after_TMI_ms.isna().sum())
        ax.hist(m, bins=bins, color=col, edgecolor="white", linewidth=0.5)
        below = (m < allow).sum() + n_no
        ax.set_title(f"{lab}: {n:,} samples, mean {m.mean():.0f} m/s, SD {m.std():.0f} m/s\n"
                     + (f"{n_no} reach no orbit ({100 * n_no / n:.0f} %); " if n_no else "")
                     + f"{100 * below / n:.0f} % below the allowance", loc="left", fontsize=9, color=INK)
        for x, t, off, ha in ((allow, "100 m/s\nallowance", (-4, -3), "right"),
                              (allow + sigma3, f"allowance + 3σ\n({allow + sigma3:.0f} m/s)", (-4, -3), "right")):
            ax.axvline(x, color=INK2, lw=0.8, ls=(0, (3, 3)))
            ax.annotate(t, (x, ax.get_ylim()[1]), xytext=off, textcoords="offset points", fontsize=7.5,
                        color=INK2, va="top", ha=ha)
        ax.set_ylabel("samples")
    axs[1].set_xlabel("Margin after TMI [m/s]")
    fig.suptitle("Dispersion Monte Carlo, 6 April 2033: margin after TMI", x=0.01, ha="left", fontsize=10.5,
                 color=INK)
    fig.tight_layout(rect=(0, 0.05, 1, 0.96))
    fig.text(0.01, 0.0, textwrap.fill("Inputs: stage-1 and stage-2 Isp (σ 0.67 %), thrust (σ 1.67 %), dry mass (σ 3.3 %), "
             "drag coefficient (σ 6.7 %), independent normals. The 3σ allowance (232 m/s) is 3 × the re-optimised SD.",
             120), fontsize=7.5, color=INK2)
    out = FIGS / "fig_report_dispersion_hist.png"
    fig.savefig(out); plt.close(fig)
    return out


def pp_probability():
    """Upper-stage Mars-impact probability per checked day: first encounter (n-body) stacked with the 50-year
    later-return term, against the 1e-4 requirement (TRAJ-DSP-002). From results/AE443_PP_longterm_post.csv."""
    d = pd.read_csv(RES / "AE443_PP_longterm_post.csv")
    d = d[d.date != "POOLED"].reset_index(drop=True)
    lab = pd.to_datetime(d.date).dt.strftime("%-d %b" if os.name != "nt" else "%#d %b")
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    x = np.arange(len(d))
    a, b = 1e4 * d.first_P_nbody, 1e4 * d.p_flux_50k
    ax.bar(x, a, 0.55, color=BLUE, label="First Mars encounter", edgecolor="white", linewidth=1)
    ax.bar(x, b, 0.55, bottom=a, color=ORANGE, label="Later returns (50 years)", edgecolor="white", linewidth=1)
    for xi, t in zip(x, a + b):
        ax.text(xi, t + 0.03, f"{t:.2f}", ha="center", va="bottom", fontsize=8.5, color=INK)
    ax.axhline(1.0, color=INK, ls="--", lw=1)
    ax.text(len(d) - 0.5, 1.02, "requirement 1×10⁻⁴", ha="right", va="bottom", fontsize=8.5, color=INK)
    ax.set_xticks(x, lab)
    ax.set_ylabel("P(Mars impact) [×10⁻⁴]")
    ax.set_ylim(0, 1.4)
    ax.set_title("Upper-stage Mars-impact probability, checked days", loc="left", fontsize=10.5, color=INK)
    ax.legend(frameon=False, fontsize=8.5, loc="upper left")
    out = FIGS / "fig_report_pp_probability.png"
    fig.savefig(out); plt.close(fig)
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sigma3 = Mission().disp_3sigma_ms
    print("wrote", azimuth_map().relative_to(ROOT))
    print("wrote", disposal_map().relative_to(ROOT))
    print("wrote", dispersion_hist(sigma3).relative_to(ROOT))
    print("wrote", ascent_profile_wide().relative_to(ROOT))
    cb = case_budgets()
    print("wrote", dv_figure(cb, sigma3).relative_to(ROOT)); case_table_md(cb, sigma3)
    print(cb.round(1).to_string(index=False))
    print("wrote", margin_vs_date(sigma3).relative_to(ROOT))
    df, slope = payload_vs_c3(sigma3)
    print(df.round(1).to_string(index=False))
    print(f"slope {slope * 100:.2f} m/s per 100 kg; wrote results/AE443_Payload_vs_C3.csv/.md")


if __name__ == "__main__":
    main()
