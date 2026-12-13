"""Tracking / telemetry coverage, liftoff to spacecraft separation (2026-12-13; docs/tracking_coverage_2026-12-13.md).

Days: Apr 6 (first), Apr 28 (worst margin), May 23 (last), optimal launch time, nominal pass (N = 0).
Trajectory: scripts/coast_sunlight.day_positions (the same liftoff -> separation timeline as the sunlight and
missed-pass studies: nominal Apr 6 ascent profile laid along each day's plane, 250 km circular coast, nominal TMI
burn from the day's ignition point, two-body to separation at TECO + 60 s).
Stations and mask: kairos.tracking (453-NENUG Rev 4; mask 10 deg baseline, 5 deg sensitivity). Ground stations only:
no TDRS / space relay, no Eastern Range sites, no ships or aircraft.

Outputs: results/AE443_Tracking_events.csv, _passes.csv, _coverage.csv, _groundtrack.csv;
results/figs/fig_tracking_groundtrack.png, fig_tracking_timeline_Apr28.png.
Usage (repo root): python scripts/tracking_coverage.py
"""
import sys
import json
import datetime as dtm
import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from kairos import tracking as tk                            # noqa: E402

_spec = importlib.util.spec_from_file_location("coast_sunlight_script", ROOT / "scripts" / "coast_sunlight.py")
CS = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(CS)

RES, FIG = ROOT / "results", ROOT / "results" / "figs"
DAYS = ["2033-04-06", "2033-04-28", "2033-05-23"]
MASKS = (tk.MASK_BASE_DEG, tk.MASK_SENS_DEG)
LAND = ROOT / "data" / "reference" / "land_ne110m_world.json"


def trajectory(row, mrows, ev, prof):
    """(t [s], Earth-fixed r (3, n) [m], events {name: t}, launch UTC) for the nominal pass N = 0."""
    P = CS.day_positions(row, mrows, ev, prof)
    t0 = P["t_ign"][0]
    keep = P["t"] < t0
    b = P["burn"][0]
    t = np.r_[P["t"][keep], b["t"]]
    r = np.c_[P["r"][:, keep], b["r"]]
    events = {"liftoff": 0.0, "MECO": ev["t_meco"], "fairing jettison": ev["t_jett"],
              "SECO-1 (insertion)": CS.T_INS_S, "TMI ignition": t0, "TECO": t0 + ev["burn_s"],
              "separation": P["t_sep"][0]}
    return t, tk.tod_to_ecef(r, t, P["g0"]), events, P["t_l"]


def phases(ev):
    return [("ascent", 0.0, ev["SECO-1 (insertion)"]), ("coast", ev["SECO-1 (insertion)"], ev["TMI ignition"]),
            ("TMI burn", ev["TMI ignition"], ev["TECO"]), ("TECO to separation", ev["TECO"], ev["separation"])]


def merge(ivs):
    out = []
    for a, b in sorted(ivs):
        if out and a <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], b))
        else:
            out.append((a, b))
    return out


def covered(ivs, t0, t1):
    return sum(max(0.0, min(b, t1) - max(a, t0)) for a, b in merge(ivs))


def main():
    EV = CS.nominal_events()
    prof = CS.ascent_profile()
    daily = pd.read_csv(CS.DAILY_CSV).set_index("date")
    mpd = pd.read_csv(CS.MP_CSV)
    mpd = mpd[(mpd.case == "optimal") & (mpd.asym_model == "lambert")]
    st = {c: (site, tk.station_ecef(la, lo), la, lo, sec) for c, site, la, lo, sec in tk.STATIONS}
    ev_rows, pass_rows, cov_rows, gt_rows, keep = [], [], [], [], {}
    for ds in DAYS:
        row = daily.loc[ds].copy()
        row["date"] = ds
        m = mpd[mpd.date == ds].set_index("N")
        t, r, events, t_l = trajectory(row, m, EV, prof)
        lat, lon, alt = tk.subpoint(r)
        el = {c: tk.elevation_deg(r, v[1]) for c, v in st.items()}
        keep[ds] = (t, lat, lon, events, el, t_l)
        case = f"{pd.Timestamp(ds):%b} {pd.Timestamp(ds).day}"
        k = np.r_[np.arange(0, t.size, 10), t.size - 1]
        for j in k:
            gt_rows.append(dict(date=ds, t_s=t[j], lat_deg=lat[j], lon_deg=lon[j], alt_km=alt[j] / 1e3))
        for name, te in events.items():
            j = int(np.argmin(abs(t - te)))
            e = dict(date=ds, launch_UTC=t_l.strftime("%H:%M:%S"), event=name, t_s=te,
                     UTC=(t_l + dtm.timedelta(seconds=te)).strftime("%H:%M:%S"),
                     lat_deg=lat[j], lon_deg=lon[j], alt_km=alt[j] / 1e3)
            best = max(st, key=lambda c: el[c][j])
            e.update(best_station=best, best_el_deg=el[best][j])
            for mk in MASKS:
                e[f"visible_{mk:g}deg"] = " ".join(c for c in st if el[c][j] >= mk) or "none"
            ev_rows.append(e)
        for mk in MASKS:
            allv = []
            for c in st:
                for a, b in tk.intervals_above(t, el[c], mk):
                    sel = (t >= a) & (t <= b)
                    pass_rows.append(dict(date=ds, mask_deg=mk, station=c, site=st[c][0], aos_s=a, los_s=b,
                                          duration_s=b - a, max_el_deg=float(el[c][sel].max()) if sel.any() else mk))
                    allv.append((a, b))
            anyv = np.zeros(t.size, bool)
            for c in st:
                anyv |= el[c] >= mk
            for ph, a, b in phases(events):
                cv = covered(allv, a, b)
                sel = (t >= a) & (t <= b)
                runs, cur = [], 0.0
                tt, vv = t[sel], anyv[sel]
                for q in range(1, tt.size):
                    cur = cur + (tt[q] - tt[q - 1]) if not (vv[q] or vv[q - 1]) else 0.0
                    runs.append(cur)
                cov_rows.append(dict(date=ds, mask_deg=mk, phase=ph, t_start_s=a, t_end_s=b, duration_s=b - a,
                                     covered_s=cv, covered_frac=cv / (b - a) if b > a else np.nan,
                                     longest_gap_s=max(runs, default=0.0),
                                     stations=" ".join(sorted({p["station"] for p in pass_rows if p["date"] == ds
                                                               and p["mask_deg"] == mk and p["aos_s"] < b
                                                               and p["los_s"] > a}))))
        print(case, "done", flush=True)
    E, Pa, C = pd.DataFrame(ev_rows), pd.DataFrame(pass_rows), pd.DataFrame(cov_rows)
    E.to_csv(RES / "AE443_Tracking_events.csv", index=False, float_format="%.4g")
    Pa.to_csv(RES / "AE443_Tracking_passes.csv", index=False, float_format="%.5g")
    C.to_csv(RES / "AE443_Tracking_coverage.csv", index=False, float_format="%.4g")
    pd.DataFrame(gt_rows).to_csv(RES / "AE443_Tracking_groundtrack.csv", index=False, float_format="%.5g")
    fig_map(keep, st)
    fig_timeline(keep["2033-04-28"], st)
    pd.set_option("display.width", 250)
    print(E[["date", "event", "UTC", "lat_deg", "lon_deg", "alt_km", "best_station", "best_el_deg",
             "visible_10deg", "visible_5deg"]].to_string(index=False, float_format=lambda v: f"{v:.1f}"))
    print(C.to_string(index=False, float_format=lambda v: f"{v:.2f}"))
    print(Pa[Pa.mask_deg == 10].to_string(index=False, float_format=lambda v: f"{v:.1f}"))


def fig_map(keep, st):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    INK, INK2, LANDC = "#1f1f1f", "#666666", "#e9e9e9"
    COL = {"2033-04-06": "#257de0", "2033-04-28": "#f47230", "2033-05-23": "#2a9d5c"}
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
    fig, ax = plt.subplots(figsize=(10, 5.2))
    for p in json.load(open(LAND, encoding="utf-8"))["polygons"]:
        ring = np.array(p["ring"])
        ax.fill(ring[:, 0], ring[:, 1], color=LANDC, lw=0, zorder=0)
    merged = {"AS1": "AS1, USAK01", "USAK01": None, "KUS": None, "PDL": "KUS, PDL"}   # co-located sites: one label
    for c, (site, _, la, lo, _) in st.items():
        ax.plot(lo, la, marker="^", color=INK, ms=5, zorder=3)
        lab = merged.get(c, c)
        if lab:
            off, ha = {"PDL": ((-4, -10), "right"), "WG1": ((-4, 3), "right")}.get(c, ((3, 3), "left"))
            ax.annotate(lab, (lo, la), xytext=off, textcoords="offset points", fontsize=6.5, color=INK2, ha=ha)
    for ds, (t, lat, lon, events, _, _) in keep.items():
        lo = np.array(lon, float)
        brk = np.where(np.abs(np.diff(lo)) > 180)[0] + 1
        for seg in np.split(np.arange(lo.size), brk):
            ax.plot(lo[seg], lat[seg], color=COL[ds], lw=1.8, zorder=2)
        ax.plot([], [], color=COL[ds], lw=1.8, label=f"{pd.Timestamp(ds):%b} {pd.Timestamp(ds).day}")
        for name, mk in (("SECO-1 (insertion)", "o"), ("TMI ignition", "s"), ("separation", "D")):
            j = int(np.argmin(abs(t - events[name])))
            ax.plot(lon[j], lat[j], marker=mk, color=COL[ds], ms=6, mec="white", mew=1, zorder=4)
    for name, mk in (("SECO-1", "o"), ("TMI ignition", "s"), ("separation", "D")):
        ax.plot([], [], marker=mk, color=INK2, ls="", ms=6, label=name)
    ax.plot([], [], marker="^", color=INK, ls="", ms=5, label="NEN ground station")
    ax.set_xlim(-180, 180); ax.set_ylim(-85, 85)
    ax.set_xticks(range(-180, 181, 60)); ax.set_yticks(range(-60, 61, 30))
    ax.grid(color="#e6e6e6", lw=0.6)
    ax.set_xlabel("Longitude [deg]"); ax.set_ylabel("Geodetic latitude [deg]")
    ax.legend(loc="lower left", frameon=False, fontsize=7.5, ncol=2)
    ax.set_title("Ground track, liftoff to spacecraft separation (optimal launch time, nominal pass)", loc="left",
                 fontsize=10)
    fig.text(0.0, -0.02, f"Stations: {tk.SOURCE}. Land: Natural Earth 1:110m (public domain).", fontsize=7, color=INK2)
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / "fig_tracking_groundtrack.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


def fig_timeline(day, st):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    t, lat, lon, events, el, t_l = day
    INK, INK2 = "#1f1f1f", "#666666"
    BASE, SENS = "#257de0", "#a9cbf2"
    vis = [c for c in st if any(e >= tk.MASK_SENS_DEG for e in el[c])]
    fig, ax = plt.subplots(figsize=(10, 0.45 * max(len(vis), 2) + 1.4))
    for y, c in enumerate(vis):
        for mk, col in ((tk.MASK_SENS_DEG, SENS), (tk.MASK_BASE_DEG, BASE)):
            for a, b in tk.intervals_above(t, el[c], mk):
                ax.barh(y, (b - a) / 60, left=a / 60, height=0.55, color=col, lw=0)
    for name, te in events.items():
        ax.axvline(te / 60, color=INK2, lw=0.8, ls=(0, (3, 3)))
        ax.annotate(name, (te / 60, len(vis) - 0.4), rotation=90, fontsize=7, color=INK2, va="bottom", ha="right")
    ax.set_yticks(range(len(vis)), [f"{c} ({st[c][0]})" for c in vis], fontsize=7.5)
    ax.set_xlabel("Time after liftoff [min]")
    ax.set_ylim(-0.6, len(vis) + 2.6)
    ax.spines[["top", "right"]].set_visible(False)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=BASE, label="elevation ≥ 10° (baseline)"),
                       Patch(color=SENS, label="5–10° (sensitivity)")], loc="lower right", frameon=False, fontsize=7.5)
    ax.set_title(f"Apr 28 2033, liftoff {t_l:%H:%M:%S} UTC: NEN station visibility, liftoff to separation",
                 loc="left", fontsize=10)
    fig.savefig(FIG / "fig_tracking_timeline_Apr28.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    main()
