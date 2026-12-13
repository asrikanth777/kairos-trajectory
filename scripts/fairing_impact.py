"""Payload-fairing impact (drop zone) for every day of the launch period (kairos.fairing_impact), 2026-12-11.

Per in-period day of results/AE443_IIP_daily.csv: fly the day's nominal ascent with the stored pitch-over rate ("turn",
the kairos.engine_out.best_kick optimum written by scripts/iip_trace.py; no re-optimisation), take the jettison state
(stage 2 + veh.fairing_jettison_s), and drop:
  * the vacuum IIP at jettison (kairos.iip.impact_point, reference),
  * both halves (+/- DV_SEP_MS along the orbit normal), no wind, at beta in BETA_CASES_KGM2,
  * the centre state (no separation) in the 95 % KSC scalar wind envelope blowing from N_WIND_DIR directions, per beta.
Stage-1 comparison: nominal fixed-policy impact per day from results/AE443_S1Footprint_summary.csv.

Outputs:
  results/AE443_FairingImpact_daily.csv  one row per day x case (vacuum, beta) x half: impact, fall, land distance
  results/AE443_FairingImpact_wind.csv   one row per day x beta x wind direction: impact, shift from no wind
  results/AE443_FairingImpact_summary.json
  results/AE443_FairingImpact_table.md    tables for docs/fairing_impact_2026-12-11.md
  results/figs/fig_fairingimpact_1_map.png
Usage (repo root): python scripts/fairing_impact.py          (~4 min on 24 workers; KAIROS_WORKERS to change)
                   python scripts/fairing_impact.py --post   (summary, table and map from the stored CSVs)
Variant (added 2026-12-12): --fairing-kg M --tag NAME flies the vehicle with fairing mass M (jettison time unchanged) and
scales every ballistic coefficient by the half mass (M/2 over the baseline half; same shells, same drag area). The stored per-day
pitch-over rate of the 175 kg baseline is kept (no re-optimisation). Outputs get the suffix _NAME.
"""
import json
import os
import sys
import time
import multiprocessing as mp
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from kairos import ascent, iip, wind, fairing_impact as fi  # noqa: E402
from kairos.mission import Mission  # noqa: E402
from kairos.vehicle import FAIRING_JETTISON_S2_S, baseline_vehicle as _baseline_vehicle  # noqa: E402
from kairos.sizing import B_FAIRING_KG  # noqa: E402

FAIRING_KG = float(sys.argv[sys.argv.index("--fairing-kg") + 1]) if "--fairing-kg" in sys.argv else None
TAG = sys.argv[sys.argv.index("--tag") + 1] if "--tag" in sys.argv else None
HALF_KG_BASE = B_FAIRING_KG / 2       # baseline half mass; module betas are set for it
HALF_KG = HALF_KG_BASE if FAIRING_KG is None else FAIRING_KG / 2
if FAIRING_KG is not None:                 # same shells and drag area: beta scales with the half mass
    _k = HALF_KG / HALF_KG_BASE
    fi.BETA_CASES_KGM2 = tuple(round(b * _k, 3) for b in fi.BETA_CASES_KGM2)
    fi.BETA_NOMINAL_KGM2 = round(fi.BETA_NOMINAL_KGM2 * _k, 3)


def baseline_vehicle():
    v = _baseline_vehicle()
    return v if FAIRING_KG is None else v.with_fairing(FAIRING_KG, FAIRING_JETTISON_S2_S)


RES = ROOT / "results"
LAND_JSON = ROOT / "data" / "reference" / "land_ne50m_atlantic.json"
_S = f"_{TAG}" if TAG else ""
OUT_DAILY = RES / f"AE443_FairingImpact_daily{_S}.csv"
OUT_WIND = RES / f"AE443_FairingImpact_wind{_S}.csv"
OUT_JSON = RES / f"AE443_FairingImpact_summary{_S}.json"
OUT_MD = RES / f"AE443_FairingImpact_table{_S}.md"
OUT_FIG = RES / "figs" / f"fig_fairingimpact_1_map{_S}.png"
INC_SNAP_DEG = 0.005           # as scripts/iip_trace.py
N_WIND_DIR = 16                # wind "from" directions, every 22.5 deg
DV_SENS_MS = (1.0, 5.0)        # separation delta-v sensitivity (Apr 6, beta nominal)
APR6 = "2033-04-06"

_LAND = None


def init():
    global _LAND
    _LAND = iip.Land.from_json(LAND_JSON)


def _row(date, case, beta, half, res, ref):
    """Flatten one fall result; ref = (vacuum IIP lat, lon, S1 nominal lat, lon)."""
    return dict(date=date, case=case, beta_kgm2=beta, half=half, **res,
                short_of_vacuum_km=float(iip.gc_distance_km(ref[0], ref[1], res["lat_gd_deg"], res["lon_deg"])),
                dist_to_s1_nominal_km=float(iip.gc_distance_km(ref[2], ref[3], res["lat_gd_deg"], res["lon_deg"])))


def job(spec):
    date, inc, turn, s1_lat, s1_lon = spec
    lat_gc = Mission().lat_deg
    if abs(inc - lat_gc) < INC_SNAP_DEG:
        inc = lat_gc
    mis, veh = Mission(inc_deg=inc), baseline_vehicle()
    R = ascent.fly(veh, mis, turn)
    t0, r0, v0 = fi.jettison_state(R, mis, veh)
    jett = dict(t_jett_s=t0, h_jett_km=(np.linalg.norm(r0) - mis.earth.r_m) / 1e3, v_jett_ms=float(np.linalg.norm(v0)),
                gamma_jett_deg=float(np.degrees(np.arcsin(r0 @ v0 / np.linalg.norm(r0) / np.linalg.norm(v0)))),
                inc_deg=inc, turn=turn)
    vac = fi.with_land(fi.fall(r0, v0, t0, None, mis), _LAND)
    ref = (vac["lat_gd_deg"], vac["lon_deg"], s1_lat, s1_lon)
    rows = [dict(jett, **_row(date, "vacuum", np.nan, "centre", vac, ref))]
    wrows = []
    for b in fi.BETA_CASES_KGM2:
        c = fi.with_land(fi.fall(r0, v0, t0, b, mis), _LAND)
        rows.append(dict(jett, **_row(date, "drag", b, "centre", c, ref)))
        for h in fi.halves(r0, v0, t0, b, mis, land=_LAND):
            rows.append(dict(jett, **_row(date, "drag", b, h.pop("half"), h, ref)))
        for az in np.arange(N_WIND_DIR) * 360.0 / N_WIND_DIR:
            w = fi.wind_from(lambda hh: wind.envelope(hh, fi.WIND_PCT), az)
            x = fi.with_land(fi.fall(r0, v0, t0, b, mis, wind=w), _LAND)
            wrows.append(dict(date=date, beta_kgm2=b, wind_from_deg=az, lat_gd_deg=x["lat_gd_deg"], lon_deg=x["lon_deg"],
                              downrange_km=x["downrange_km"], t_fall_s=x["t_fall_s"], v_impact_ms=x["v_impact_ms"],
                              dist_to_land_km=x["dist_to_land_km"], nearest_land=x["nearest_land"],
                              nowind_lat_gd_deg=c["lat_gd_deg"], nowind_lon_deg=c["lon_deg"],
                              nowind_dist_to_land_km=c["dist_to_land_km"],
                              shift_km=float(iip.gc_distance_km(c["lat_gd_deg"], c["lon_deg"], x["lat_gd_deg"], x["lon_deg"])),
                              toward_land_km=c["dist_to_land_km"] - x["dist_to_land_km"]))
    if date == APR6:                       # separation delta-v sensitivity
        for dv in DV_SENS_MS:
            for h in fi.halves(r0, v0, t0, fi.BETA_NOMINAL_KGM2, mis, dv_ms=dv, land=_LAND):
                rows.append(dict(jett, **_row(date, f"dv{dv:g}", fi.BETA_NOMINAL_KGM2, h.pop("half"), h, ref)))
    return rows, wrows


def summarize(D, Wd, s1):
    nom = D[(D.case == "drag") & (D.half != "centre")]
    cen = D[(D.case == "drag") & (D.half == "centre")]
    vac = D[D.case == "vacuum"].set_index("date")
    a6 = D[D.date == APR6]
    j = a6.iloc[0]
    out = dict(
        generated_by="scripts/fairing_impact.py", n_days=int(D.date.nunique()),
        days=f"{D.date.min()} .. {D.date.max()}",
        model=dict(beta_cases_kgm2=list(fi.BETA_CASES_KGM2), beta_nominal_kgm2=fi.BETA_NOMINAL_KGM2,
                   dv_sep_ms=fi.DV_SEP_MS, wind=f"KSC scalar {fi.WIND_PCT} % envelope (NASA/TM-2008-215633 Table 2-72) "
                   f"at every altitude, from {N_WIND_DIR} directions; ASSUMED valid at the drop zone",
                   half_mass_kg=HALF_KG),
        apr6_jettison=dict(t_s=float(j.t_jett_s), h_km=float(j.h_jett_km), v_inertial_ms=float(j.v_jett_ms),
                           gamma_inertial_deg=float(j.gamma_jett_deg)),
        apr6=[], per_beta=[], wind=[], dv_sensitivity_apr6=[])
    v6 = vac.loc[APR6]
    out["apr6"].append(dict(case="vacuum IIP", lat_gd_deg=v6.lat_gd_deg, lon_deg=v6.lon_deg, downrange_km=v6.downrange_km,
                            t_fall_s=v6.t_fall_s, t_impact_s=v6.t_impact_s, v_impact_ms=v6.v_impact_ms,
                            dist_to_land_km=v6.dist_to_land_km, nearest_land=v6.nearest_land,
                            dist_to_s1_nominal_km=v6.dist_to_s1_nominal_km))
    for b in fi.BETA_CASES_KGM2:
        c = a6[(a6.case == "drag") & (a6.beta_kgm2 == b) & (a6.half == "centre")].iloc[0]
        hh = a6[(a6.case == "drag") & (a6.beta_kgm2 == b) & (a6.half != "centre")]
        w6 = Wd[(Wd.date == APR6) & (Wd.beta_kgm2 == b)]
        out["apr6"].append(dict(
            case=f"beta {b:g}", lat_gd_deg=c.lat_gd_deg, lon_deg=c.lon_deg, downrange_km=c.downrange_km,
            t_fall_s=c.t_fall_s, t_impact_s=c.t_impact_s, v_impact_ms=c.v_impact_ms, q_max_Pa=c.q_max_Pa,
            t_below_30km_s=c.t_below_30km_s, apogee_km=c.apogee_km, short_of_vacuum_km=c.short_of_vacuum_km,
            dist_to_land_km=c.dist_to_land_km, nearest_land=c.nearest_land, dist_to_s1_nominal_km=c.dist_to_s1_nominal_km,
            halves_apart_km=float(iip.gc_distance_km(hh.lat_gd_deg.iloc[0], hh.lon_deg.iloc[0],
                                                     hh.lat_gd_deg.iloc[1], hh.lon_deg.iloc[1])),
            wind_max_shift_km=float(w6.shift_km.max()), wind_min_dist_to_land_km=float(w6.dist_to_land_km.min()),
            wind_max_toward_land_km=float(w6.toward_land_km.max()),
            wind_worst_from_deg=float(w6.loc[w6.toward_land_km.idxmax(), "wind_from_deg"])))
    for b in fi.BETA_CASES_KGM2:
        n = nom[nom.beta_kgm2 == b]
        k = n.dist_to_land_km.idxmin()
        c = cen[cen.beta_kgm2 == b]
        out["per_beta"].append(dict(
            beta_kgm2=b, downrange_km_min=float(n.downrange_km.min()), downrange_km_max=float(n.downrange_km.max()),
            t_fall_s_min=float(n.t_fall_s.min()), t_fall_s_max=float(n.t_fall_s.max()),
            v_impact_ms_max=float(n.v_impact_ms.max()),
            short_of_vacuum_km_min=float(c.short_of_vacuum_km.min()), short_of_vacuum_km_max=float(c.short_of_vacuum_km.max()),
            dist_to_s1_nominal_km_min=float(c.dist_to_s1_nominal_km.min()),
            dist_to_s1_nominal_km_max=float(c.dist_to_s1_nominal_km.max()),
            min_dist_to_land_km=float(n.loc[k, "dist_to_land_km"]), min_dist_land=n.loc[k, "nearest_land"],
            min_dist_date=n.loc[k, "date"]))
        w = Wd[Wd.beta_kgm2 == b]
        kw, kt = w.dist_to_land_km.idxmin(), w.toward_land_km.idxmax()
        out["wind"].append(dict(
            beta_kgm2=b, max_shift_km=float(w.shift_km.max()), mean_shift_km=float(w.shift_km.mean()),
            max_toward_land_km=float(w.loc[kt, "toward_land_km"]), max_toward_land_date=w.loc[kt, "date"],
            max_toward_land_from_deg=float(w.loc[kt, "wind_from_deg"]),
            min_dist_to_land_km=float(w.loc[kw, "dist_to_land_km"]), min_dist_land=w.loc[kw, "nearest_land"],
            min_dist_date=w.loc[kw, "date"], min_dist_from_deg=float(w.loc[kw, "wind_from_deg"])))
    allmin = min([(r["min_dist_to_land_km"], "no wind", r) for r in out["per_beta"]] +
                 [(r["min_dist_to_land_km"], "wind", r) for r in out["wind"]], key=lambda x: x[0])
    out["min_dist_to_land_all_cases"] = dict(km=allmin[0], kind=allmin[1], beta_kgm2=allmin[2]["beta_kgm2"],
                                             land=allmin[2]["min_dist_land"], date=allmin[2]["min_dist_date"])
    vv = D[D.case == "vacuum"]
    out["vacuum_iip_min_dist_to_land_km"] = float(vv.dist_to_land_km.min())
    for dv in DV_SENS_MS:
        hh = a6[a6.case == f"dv{dv:g}"]
        out["dv_sensitivity_apr6"].append(dict(dv_ms=dv, halves_apart_km=float(iip.gc_distance_km(
            hh.lat_gd_deg.iloc[0], hh.lon_deg.iloc[0], hh.lat_gd_deg.iloc[1], hh.lon_deg.iloc[1]))))
    out["s1_nominal_downrange_km"] = [float(s1.nom_downrange_km.min()), float(s1.nom_downrange_km.max())]
    return out


def figure(D, Wd, s1):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from scipy.spatial import ConvexHull
    sys.path.insert(0, str(ROOT / "scripts"))
    import slide_figs_launchperiod as L
    INK, INK2 = "#191919", "#666666"
    COL = dict(zip(fi.BETA_CASES_KGM2, ("#257de0", "#f47230", "#00b894")))     # dataviz reference palette, slots 1-3
    MK = dict(zip(fi.BETA_CASES_KGM2, ("o", "s", "^")))
    plt.rcParams.update({"font.size": 9, "savefig.dpi": 200, "savefig.bbox": "tight", "figure.facecolor": "white"})
    fig, ax = plt.subplots(figsize=(8.0, 6.6))
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_xticks([]); ax.set_yticks([])
    for seg in L.coastline():
        seg = np.array(seg)
        ax.plot(seg[:, 0], seg[:, 1], color="#c4c9d0", lw=0.7, zorder=1)
    last = D.date.max()
    for b in fi.BETA_CASES_KGM2:                         # wind envelope (convex hull of the 16 directions): first, last day
        for day, ls in ((APR6, (0, (3, 2))), (last, (0, (1, 1.5)))):
            g = Wd[(Wd.beta_kgm2 == b) & (Wd.date == day)]
            p = g[["lon_deg", "lat_gd_deg"]].values
            v_ = ConvexHull(p).vertices
            ax.fill(np.r_[p[v_, 0], p[v_[0], 0]], np.r_[p[v_, 1], p[v_[0], 1]], fill=False, ec=COL[b], lw=1.0, ls=ls,
                    zorder=3)
    ax.scatter(s1.nom_lon_deg, s1.nom_lat_gd_deg, s=30, marker="x", color=INK, lw=0.8, zorder=4,
               label="Stage-1 nominal impact (drag-free)")
    v = D[D.case == "vacuum"]
    ax.scatter(v.lon_deg, v.lat_gd_deg, s=16, facecolor="none", edgecolor=INK2, lw=0.8, zorder=4,
               label="Vacuum IIP at jettison")
    for b in fi.BETA_CASES_KGM2:
        c = D[(D.case == "drag") & (D.beta_kgm2 == b) & (D.half == "centre")]
        ax.scatter(c.lon_deg, c.lat_gd_deg, s=18, marker=MK[b], color=COL[b], edgecolor="white", lw=0.5, zorder=5,
                   label=f"Fairing, β = {b:g} kg/m², no wind")
    for name, (lat, lon) in L.LANDMARKS.items():
        ax.plot(lon, lat, "o", color=INK2, ms=3.5, zorder=3)
        ax.annotate(name, (lon, lat), xytext=(-5, 0) if name == "Cape Hatteras" else (5, 0), textcoords="offset points",
                    ha="right" if name == "Cape Hatteras" else "left", va="center", fontsize=8.5, color=INK2)
    ax.plot(L.PAD_LON_DEG, L.PAD_LAT_DEG, marker="*", ms=15, color="#f2b705", mec=INK, zorder=6)
    ax.annotate("KSC LC-48", (L.PAD_LON_DEG, L.PAD_LAT_DEG), xytext=(-8, 0), textcoords="offset points", ha="right",
                va="center", fontsize=9, color=INK)
    ax.set_xlim(-82, -61); ax.set_ylim(25.5, 41)
    ax.set_aspect(1 / np.cos(np.radians(33)))
    ax.legend(loc="upper right", fontsize=8, frameon=False)
    ax.set_title("Payload-fairing halves: impact points over the launch period", loc="left", fontsize=10.5, color=INK)
    fig.text(0.02, 0.01, "Points: one per launch day (Apr 6 – May 23, 2033; north = Apr 6, south = the due-east days in May). Outlines: "
             "wind-drift envelope for each β, 95 % KSC scalar wind envelope at every altitude blowing from 16 directions "
             "(KSC winds ASSUMED at the drop zone); dashed Apr 6, dotted May 23. Halves ±2 m/s crossrange land ~1 km apart "
             "(not drawn).", fontsize=7.5, color=INK2, wrap=True)
    OUT_FIG.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT_FIG); plt.close(fig)


def table_md(S):
    """Markdown tables for docs/fairing_impact_2026-12-11.md, from the summary dict (generated, not hand-typed)."""
    L = ["<!-- generated by scripts/fairing_impact.py from results/AE443_FairingImpact_summary.json -->", "",
         "**Apr 6, no wind (centre state; 'Halves apart' = the two halves at +/-2 m/s crossrange)**", "",
         "| Case | Impact | Downrange [km] | Fall [s] | Impact T+ [min] | Impact speed [m/s] | Short of vacuum IIP [km] | "
         "Halves apart [km] | Distance to land [km] | To S1 nominal impact [km] |", "|---|---|---|---|---|---|---|---|---|---|"]
    for r in S["apr6"]:
        apart = f"{r['halves_apart_km']:.1f}" if "halves_apart_km" in r else "-"
        L.append(f"| {r['case']} | {r['lat_gd_deg']:.3f} N {-r['lon_deg']:.3f} W | {r['downrange_km']:,.1f} | "
                 f"{r['t_fall_s']:,.0f} | {r['t_impact_s'] / 60:.1f} | {r['v_impact_ms']:,.1f} | "
                 f"{r.get('short_of_vacuum_km', 0.0):.0f} | {apart} | "
                 f"{r['dist_to_land_km']:.0f} ({'US' if r['nearest_land'].startswith('United States') else r['nearest_land']}) | "
                 f"{r['dist_to_s1_nominal_km']:.0f} |")
    L += ["", "**Apr 6 wind drift (95 % KSC envelope, 16 directions)**", "",
          "| beta [kg/m^2] | Max drift [km] | Max shift toward land [km] | Worst wind from [deg] | Min distance to land [km] |",
          "|---|---|---|---|---|"]
    for r in S["apr6"][1:]:
        L.append(f"| {r['case'][5:]} | {r['wind_max_shift_km']:.0f} | {r['wind_max_toward_land_km']:.0f} | "
                 f"{r['wind_worst_from_deg']:.1f} | {r['wind_min_dist_to_land_km']:.0f} |")
    L += ["", f"**All {S['n_days']} days ({S['days']})**", "",
          "| beta [kg/m^2] | Downrange [km] | Fall [s] | Short of vacuum IIP [km] | To S1 nominal [km] | "
          "Min distance to land, no wind [km] (day) | Max drift [km] | Max toward land [km] (day, from) | "
          "Min distance to land, wind [km] (day) |", "|---|---|---|---|---|---|---|---|---|"]
    for p, w in zip(S["per_beta"], S["wind"]):
        L.append(f"| {p['beta_kgm2']:g} | {p['downrange_km_min']:,.0f}-{p['downrange_km_max']:,.0f} | "
                 f"{p['t_fall_s_min']:,.0f}-{p['t_fall_s_max']:,.0f} | {p['short_of_vacuum_km_min']:.0f}-"
                 f"{p['short_of_vacuum_km_max']:.0f} | {p['dist_to_s1_nominal_km_min']:.0f}-{p['dist_to_s1_nominal_km_max']:.0f} | "
                 f"{p['min_dist_to_land_km']:.0f} ({p['min_dist_date'][5:]}) | {w['max_shift_km']:.0f} | "
                 f"{w['max_toward_land_km']:.0f} ({w['max_toward_land_date'][5:]}, {w['max_toward_land_from_deg']:.1f} deg) | "
                 f"{w['min_dist_to_land_km']:.0f} ({w['min_dist_date'][5:]}) |")
    m = S["min_dist_to_land_all_cases"]
    L += ["", f"Minimum distance to land over all cases: {m['km']:.0f} km ({m['kind']}, beta {m['beta_kgm2']:g}, "
          f"{m['date']}, {m['land']}). Vacuum IIP at jettison: {S['vacuum_iip_min_dist_to_land_km']:.0f} km minimum. "
          f"Separation delta-v 1 / 5 m/s: halves {S['dv_sensitivity_apr6'][0]['halves_apart_km']:.1f} / "
          f"{S['dv_sensitivity_apr6'][1]['halves_apart_km']:.1f} km apart (Apr 6, beta {fi.BETA_NOMINAL_KGM2:g})."]
    return "\n".join(L) + "\n"


def post(D, Wd, s1):
    """Summary JSON, markdown table and map from the daily / wind tables."""
    s1r = s1.loc[D.date.unique()].reset_index()
    S = summarize(D, Wd, s1r)
    OUT_JSON.write_text(json.dumps(S, indent=1, default=float), encoding="utf-8")
    OUT_MD.write_text(table_md(S), encoding="utf-8")
    figure(D, Wd, s1r)
    return S


def main():
    d = pd.read_csv(RES / "AE443_IIP_daily.csv")
    s1 = pd.read_csv(RES / "AE443_S1Footprint_summary.csv")
    s1 = s1[s1["mode"] == "fixed"].set_index("date")
    specs = [(r.date, float(r.inc_deg), float(r.turn), float(s1.loc[r.date, "nom_lat_gd_deg"]),
              float(s1.loc[r.date, "nom_lon_deg"])) for r in d.itertuples()]
    if "--post" in sys.argv[1:]:
        S = post(pd.read_csv(OUT_DAILY), pd.read_csv(OUT_WIND), s1)
        print(table_md(S))
        return
    t0 = time.time()
    n = min(len(specs), int(os.environ.get("KAIROS_WORKERS", max(1, int(0.75 * mp.cpu_count())))))
    with mp.get_context("spawn").Pool(n, initializer=init) as pool:
        out = pool.map(job, specs, chunksize=1)
    D = pd.DataFrame([r for rows, _ in out for r in rows])
    Wd = pd.DataFrame([r for _, w in out for r in w])
    cols = ["date", "case", "beta_kgm2", "half", "inc_deg", "turn", "t_jett_s", "h_jett_km", "v_jett_ms", "gamma_jett_deg",
            "lat_gd_deg", "lon_deg", "downrange_km", "t_fall_s", "t_impact_s", "v_impact_ms", "q_max_Pa", "apogee_km",
            "t_below_30km_s", "short_of_vacuum_km", "dist_to_s1_nominal_km", "dist_to_land_km", "nearest_land"]
    D = D.sort_values(["date", "case", "beta_kgm2", "half"], na_position="first")[cols]
    D.to_csv(OUT_DAILY, index=False, float_format="%.4f")
    Wd.to_csv(OUT_WIND, index=False, float_format="%.4f")
    S = post(D, Wd, s1)
    print(table_md(S))
    print(f"wrote {OUT_DAILY.name} ({len(D)} rows), {OUT_WIND.name} ({len(Wd)} rows), {OUT_JSON.name}, {OUT_FIG.name}; "
          f"done in {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
