"""Slide versions of the performance figures: short titles, large text, no captions or footnotes."""
import re
import sys
from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Patch

ROOT = Path(__file__).resolve().parents[1]
DAILY_EO = ROOT / "results" / "AE443_EngineOut_daily.csv"
OUT = ROOT / "results" / "figs" / "slides"
sys.path.insert(0, str(ROOT / "src"))

FIGSIZE_IN = (12, 6.3)
from kairos.mission import Mission as _M
RESERVE_MS, ALLOWANCE_MS = 0.0, _M().loss_allow_ms        # reserve removed 2026-12-10
SIGMA3_MS = _M().disp_3sigma_ms                           # 3 x SD of the dispersion MC (232 m/s, 2026-12-10)
REQ_EO_S = 25.0
REQ_STEP_S = 5.0

INK, MUTED, GREY, BLUE, GREEN, ORANGE, RED = "#1f2328", "#59636e", "#8c959f", "#2f5bd3", "#1a7f37", "#d9822b", "#cf222e"
plt.rcParams.update({
    "font.size": 15, "axes.titlesize": 20, "axes.titleweight": "bold", "axes.titlelocation": "left",
    "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": MUTED,
    "axes.grid": True, "grid.color": "#e6e8eb", "axes.axisbelow": True,
    "savefig.dpi": 200, "savefig.bbox": "tight",
})


TORNADO_CSV = ROOT / "results" / "AE443_Sensitivity_tornado.csv"


def fig_ascent():
    from kairos import flight
    g = flight.baseline()
    H, B, h_tmi = g["H"], g["B"], g["h_tmi"]
    r_e_m = H["r"][0] - H["h"][0]
    t1, h1 = H["t"], H["h"] / 1e3
    t2, h2 = g["t_ign_s2"] + B["hist"][:, 0], (B["hist"][:, 1] - r_e_m) / 1e3
    t3, h3 = g["t_tmi_ign"] + h_tmi[:, 0], (h_tmi[:, 1] - r_e_m) / 1e3
    h_park = h2[-1]
    i_q = int(np.argmax(H["q"]))

    fig, ax = plt.subplots(figsize=FIGSIZE_IN)
    m = 60.0
    ax.plot(t1 / m, h1, color=GREY, lw=3.5)
    ax.plot(t2 / m, h2, color=BLUE, lw=3.5)
    ax.plot([t2[-1] / m, t3[0] / m], [h_park, h_park], color=GREY, lw=2, ls="--")
    ax.plot(t3 / m, h3, color=BLUE, lw=3.5)

    def mark(t_s, h_km, text, dx, dy, ha="center"):
        ax.plot(t_s / m, h_km, "o", color=INK, ms=7, zorder=5)
        ax.annotate(text, (t_s / m, h_km), (t_s / m + dx, h_km + dy), ha=ha, fontsize=14, color=INK,
                    arrowprops=dict(arrowstyle="-", color=MUTED, lw=1))

    mark(t1[i_q], h1[i_q], "Max-q", 1.2, 45, ha="left")
    mark(t1[-1], h1[-1], "MECO", 1.4, -20, ha="left")
    mark(t2[-1], h2[-1], "Orbit", 0, 35)
    mark(t3[0], h3[0], "TMI", -1.5, -45)
    ax.text((t2[-1] + t3[0]) / 2 / m, h_park + 12, f"{(t3[0] - t2[-1]) / m:.0f} min coast", ha="center",
            fontsize=15, color=MUTED)
    ax.set_xlim(0, 27); ax.set_ylim(0, 300)
    ax.set_xlabel("time from liftoff [min]"); ax.set_ylabel("altitude [km]")
    ax.set_title(f"Liftoff to TMI in {t3[-1] / m:.0f} minutes")
    ax.legend(handles=[plt.Line2D([], [], color=GREY, lw=3.5, label="stage 1"),
                       plt.Line2D([], [], color=BLUE, lw=3.5, label="stage 2")],
              loc="lower right", frameon=False)
    fig.savefig(OUT / "slide_ascent_profile.png")
    plt.close(fig)


def fig_waterfall():
    from kairos import flight, losses
    b = losses.budget(flight.baseline())
    # Start from the rocket-equation Δv (team mass budget 12-10). ∫T/m in the planar sim (dv_ideal_integrated) already excludes
    # the out-of-plane thrust component, so starting there and subtracting the yaw penalty would count it twice.
    ideal, v_ins, v_rot = b["dv_vehicle"], b["v_ins"], b["v_rot"]
    grav, drag, steer, yaw = b["gravity"], b["drag"], b["steering"], b["yaw"]
    tmi, tmi_ideal = b["tmi_dv"], b["tmi_ideal"]
    kg_left, left, kg_res = b["left_kg"], b["left_ms"], b["reserve_kg"]
    beyond_res, final = b["beyond_res"], b["beyond_allow"]
    # (label, value, colour); labels carry the detail so the bars stay readable
    steps = [("Vehicle Δv\n(team mass budget)", ideal, INK),
             (f"Orbital speed\n{v_ins:,.0f} − {v_rot:.0f} Earth rotation", -(v_ins - v_rot), BLUE),
             ("Gravity loss", -grav, GREY),
             ("Steering loss\n(inertial frame)", -steer, GREY),
             ("Drag loss", -drag, GREY),
             ("Yaw penalty\n(out-of-plane pad speed)", -yaw, GREY),
             (f"TMI burn\n{tmi_ideal:,.0f} ideal + {tmi - tmi_ideal:.0f} finite-burn", -tmi, BLUE)]
    closure = sum(v for _, v, _ in steps)
    assert abs(closure - left) < 2, f"waterfall does not close: {closure:.1f} vs {left}"
    assert abs(left - RESERVE_MS - beyond_res) < 1.5 and abs(beyond_res - ALLOWANCE_MS - final) < 1.5

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(16, 6.6),
                                 gridspec_kw={"width_ratios": [5, 3], "wspace": 0.55})
    rows = steps + [(f"Left after TMI\n{kg_left:,.0f} kg propellant", None, GREEN)]
    level = 0.0
    for i, (lab, v, col) in enumerate(rows):
        if v is None:
            a1.barh(i, left, color=col); txt_v, x_end = f"{left:,.0f}", left
        elif i == 0:
            a1.barh(i, v, color=col); level = v; txt_v, x_end = f"{v:,.0f}", v
        else:
            a1.barh(i, v, left=level, color=col)
            txt_v, x_end = f"{v:,.0f}", max(level, level + v); level += v
        a1.text(x_end + 150, i, txt_v, va="center", fontsize=13, color=INK)
    a1.set_yticks(range(len(rows)), [r[0] for r in rows], fontsize=12); a1.invert_yaxis()
    a1.set_xlim(0, ideal * 1.14); a1.grid(axis="y", visible=False)
    a1.set_xlabel("Δv [m/s]")
    lp = pd.read_csv(ROOT / "results" / "AE443_LaunchPeriod_daily.csv")
    final = final - SIGMA3_MS                          # beyond allowance + 3 sigma
    worst = lp.loc[lp["in_period"], "margin_beyond_reserve_allowance_ms"].min() - SIGMA3_MS
    a1.set_title(f"Apr 6 baseline: {final:.0f} m/s beyond allowance + 3σ · worst day {worst:.0f}")

    zoom = [(f"Left after TMI\n{kg_left:,.0f} kg", left, 0, GREEN),
            ("Allowance\nunmodelled losses", -ALLOWANCE_MS, left, ORANGE),
            (f"Dispersions (3σ)\nMonte Carlo", -SIGMA3_MS, left - ALLOWANCE_MS, ORANGE),
            ("Margin\ntrue spare", final, 0, GREEN)]
    for i, (lab, v, x0, col) in enumerate(zoom):
        a2.barh(i, v, left=x0, color=col)
        a2.text(max(x0, x0 + v) + 8, i, f"{v:+,.0f}" if 0 < i < 3 else f"{v:,.0f}", va="center", fontsize=13,
                color=INK, fontweight="bold" if i == 3 else "normal")
    a2.set_yticks(range(4), [z[0] for z in zoom], fontsize=12); a2.invert_yaxis()
    a2.set_xlim(0, left * 1.15); a2.grid(axis="y", visible=False)
    a2.set_xlabel("Δv [m/s]")
    fig.savefig(OUT / "slide_dv_waterfall.png")
    plt.close(fig)


def fig_tornado():
    """Reads the tornado written by AE443_Stage2Sim §9b (kairos.sensitivity.tornado)."""
    d = pd.read_csv(TORNADO_CSV)
    rows = [("S2 dry mass ±10%", "Stage-2 hardware dry mass"), ("S2 Isp ±2%", "Stage-2 Isp"),
            ("S1 Isp ±2%", "Stage-1 Isp"), ("S1 dry mass ±10%", "Stage-1 dry mass"),
            ("S1 thrust ±5%", "Stage-1 thrust"), ("Drag ±20%", "Drag coefficient")]
    vals = []
    for lab, key in rows:
        r = d[d["input"].str.startswith(key)].iloc[0]
        vals.append((lab, float(r.adverse_ms), float(r.favourable_ms)))

    fig, ax = plt.subplots(figsize=(16, 5.6))
    for i, (lab, adv, fav) in enumerate(vals):
        ax.barh(i, adv, color=GREY); ax.barh(i, fav, color=BLUE)
        ax.text(adv - 6, i, f"{adv:.0f}", ha="right", va="center", fontsize=14)
        ax.text(fav + 6, i, f"+{fav:.0f}", ha="left", va="center", fontsize=14)
    ax.axvline(0, color=INK, lw=1)
    ax.set_yticks(range(len(vals)), [v[0] for v in vals]); ax.invert_yaxis()
    ax.set_xlim(-260, 260); ax.grid(axis="y", visible=False)
    ax.set_xlabel("change in margin [m/s]")
    ax.set_title("What moves the margin")
    ax.legend(handles=[Patch(color=GREY, label="adverse"), Patch(color=BLUE, label="favourable")],
              loc="lower right", frameon=False)
    fig.savefig(OUT / "slide_sensitivity.png")
    plt.close(fig)


def fig_engineout():
    d = pd.read_csv(DAILY_EO, parse_dates=["date"])
    cols = sorted((c for c in d.columns if re.fullmatch(r"steered_margin_after_TMI_tf\d+_ms", c)),
                  key=lambda c: int(re.search(r"tf(\d+)", c).group(1)))
    tf = np.array([int(re.search(r"tf(\d+)", c).group(1)) for c in cols], float)
    Z = d[cols].to_numpy().T
    X = mdates.date2num(d["date"])

    from kairos.engine_out_tables import latest_fatal
    floor = ALLOWANCE_MS
    levels = [-1e4, floor, RESERVE_MS + ALLOWANCE_MS, 1e4]
    colors = ["#e5898a", "#fbd27a", "#7cc576"]
    t_bo_nom = float(pd.read_csv(ROOT / "results" / "AE443_EngineOut_survivability.csv")["t_burn_nominal_s"].iloc[0])
    t_fatal = max(latest_fatal(tf, row[cols].to_numpy(float), t_bo_nom, row["nominal_margin_after_TMI_ms"],
                               floor)["est"] for _, row in d.iterrows())
    fig, ax = plt.subplots(figsize=(15, 6.3))
    ax.contourf(X, tf, Z, levels=levels, colors=colors)
    req_s = np.ceil(t_fatal / REQ_STEP_S) * REQ_STEP_S
    ax.axhline(req_s, color=INK, lw=1.5, ls=":")
    ax.text(X[-1] - 0.5, req_s + 1.5, f"requirement: T+{req_s:.0f} s (TBR)", ha="right", va="bottom", fontsize=14)
    ax.set_ylim(tf[0], tf[-1]); ax.grid(False)
    ax.xaxis.set_major_locator(mdates.WeekdayLocator(byweekday=mdates.MO))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
    ax.set_ylabel("engine fails at [s after liftoff]")
    ax.set_title(f"Engine-out after T+{t_fatal:.0f} s still reaches Mars")
    ax.legend(handles=[Patch(color=c, label=l) for c, l in
                       zip(colors[::-1], ["all margin kept", "uses reserve", f"mission lost (< {floor:.0f} m/s left)"])],
              loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=3, frameon=False, fontsize=14)
    fig.savefig(OUT / "slide_engineout_map.png")
    plt.close(fig)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    fig_waterfall()
    fig_tornado()
    # fig_engineout(): its daily data (AE443_EngineOut_daily.csv, 12-09) predates the 472.2 kg fairing; the CDR
    # slide uses slide_engineout_boundary.png (scripts/slide_figs_cdr.py, lean 12-12 boundary run).
    fig_ascent()
    print("wrote", *sorted(p.name for p in OUT.glob("slide_*.png") if not p.name.startswith("slide_launchperiod")))
