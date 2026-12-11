"""IIP trace for every day of the launch period (kairos.iip on Stage2Sim ascents).

For each in-period day of results/AE443_LaunchPeriod_daily.csv: set that day's parking inclination, re-optimise the
pitch kick (kairos.engine_out.best_kick, nominal: same method as Stage1Impact and LaunchPeriod §4), concatenate the
stage-1 and stage-2 powered histories, and compute the drag-free IIP at every sample.

The Earth-fixed IIP track depends only on the inclination (launch azimuth), not on the launch time of day: ECI is
aligned with ECEF at each day's liftoff.

Outputs:
    results/AE443_IIP_traces.csv  one row per sample (stage 1 thinned to 0.5 s): IIP lat/lon, fall time, land below
    results/AE443_IIP_daily.csv   one row per day: feet-wet time, overflights, near misses, IIP at MECO, IIP end

Usage (repo root):  python scripts/iip_trace.py            # all 48 days, multiprocessing (~4 min on 32 cores)
                    python scripts/iip_trace.py 2033-04-06 # selected dates
"""
import sys
import time
import multiprocessing as mp
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from kairos import ascent, engine_out as eo  # noqa: E402
from kairos.mission import Mission  # noqa: E402
from kairos.vehicle import baseline_vehicle  # noqa: E402
from kairos import iip  # noqa: E402

DAILY_CSV = ROOT / "results" / "AE443_LaunchPeriod_daily.csv"
LAND_JSON = ROOT / "data" / "reference" / "land_ne50m_atlantic.json"
OUT_TRACES = ROOT / "results" / "AE443_IIP_traces.csv"
OUT_DAILY = ROOT / "results" / "AE443_IIP_daily.csv"

PAD = iip.PAD_GD
S1_THIN_S = 0.5          # stage-1 history is at 0.1 s; keep every 0.5 s in the trace file
NEAR_MISS_KM = 200.0     # report at-sea closest approaches to countries within this distance
FEET_WET_PAD_S = 5.0     # a first land run starting within this time of liftoff is the launch site
INC_SNAP_DEG = 0.005     # daily-CSV inclination rounding; within this of the pad latitude = due east
LAUNCH_AREA_KM = 150.0   # IIP points closer than this to the pad are the launch area: excluded from closest-approach
PAD_COUNTRY = "United States of America"   # land of the launch site (Natural Earth name)


def summarize_day(date, inc_deg, turn, turn_unit, dv_avail_ms, beta_rad, tr, names, d_land, d_name, t_meco_s):
    t = tr["t_s"]
    finite = np.isfinite(tr["lat_gd_deg"])
    runs = iip.overflights(t, names)
    downrange = iip.gc_distance_km(*PAD, tr["lat_gd_deg"], tr["lon_deg"])
    # Launch-site land: leading land runs that start at the pad, or stay on the pad's own country inside the launch
    # area. The second case exists because the 1:50m coastline puts LC-48 ~0.5 km offshore, so on some days the IIP
    # starts "at sea" and then crosses Cape Canaveral itself (2026-11-24); that is the launch site, not an overflight.
    feet_wet, site = 0.0, None
    while runs and (runs[0]["t_in_s"] <= FEET_WET_PAD_S or (
            runs[0]["name"] == PAD_COUNTRY
            and np.nanmax(downrange[(t >= runs[0]["t_in_s"]) & (t <= runs[0]["t_out_s"])]) <= LAUNCH_AREA_KM)):
        site = runs.pop(0)
    if site is not None:
        later = t[(t > site["t_out_s"]) & finite]
        feet_wet = float(later[0]) if len(later) else np.nan
    over = {r["name"] for r in runs}

    at_sea = finite & (names == "") & (t >= feet_wet) & (downrange > LAUNCH_AREA_KM)
    speed = np.gradient(np.c_[downrange], t, axis=0)[:, 0]   # IIP ground speed along the track [km/s]
    near = []
    for c in sorted(set(d_name[at_sea])):
        if c in over:
            continue
        m = at_sea & (d_name == c)
        k = np.where(m)[0][np.argmin(d_land[m])]
        if d_land[k] <= NEAR_MISS_KM:
            near.append((d_land[k], c, t[k]))
    near.sort()

    s1 = at_sea & (t <= t_meco_s)
    k1 = np.where(s1)[0][np.argmin(d_land[s1])] if s1.any() else None
    k_m = int(np.argmin(np.abs(t - t_meco_s)))
    k_end = np.where(finite)[0][-1]
    return dict(
        date=date, inc_deg=inc_deg, beta_inertial_deg=float(np.degrees(beta_rad)), turn=turn, turn_unit=turn_unit,
        dv_avail_ms=dv_avail_ms, feet_wet_s=feet_wet,
        s1_closest_land_km=float(d_land[k1]) if k1 is not None else np.nan,
        s1_closest_land_name=d_name[k1] if k1 is not None else "",
        s1_closest_land_t_s=float(t[k1]) if k1 is not None else np.nan,
        s1_closest_iip_lat_deg=float(tr["lat_gd_deg"][k1]) if k1 is not None else np.nan,
        s1_closest_iip_lon_deg=float(tr["lon_deg"][k1]) if k1 is not None else np.nan,
        n_overflights=len(runs),
        overflights="; ".join(
            f"{r['name']} T+{r['t_in_s']:.1f}-{r['t_out_s']:.1f} s "
            f"({r['t_out_s'] - r['t_in_s']:.1f} s, IIP {np.nanmean(speed[(t >= r['t_in_s']) & (t <= r['t_out_s'])]):.0f} km/s)"
            for r in runs),
        first_overflight_t_s=runs[0]["t_in_s"] if runs else np.nan,
        near_misses="; ".join(f"{c} {d:.0f} km T+{tt:.1f} s" for d, c, tt in near),
        meco_t_s=float(t_meco_s), meco_iip_lat_deg=float(tr["lat_gd_deg"][k_m]), meco_iip_lon_deg=float(tr["lon_deg"][k_m]),
        meco_iip_downrange_km=float(iip.gc_distance_km(*PAD, tr["lat_gd_deg"][k_m], tr["lon_deg"][k_m])),
        iip_end_t_s=float(t[k_end]), seco_t_s=float(t[-1]),
    )


_LAND = None


def init():
    global _LAND
    eo.init_worker()
    _LAND = iip.Land.from_json(LAND_JSON)


def job(spec):
    date, inc = spec
    lat_gc = Mission().lat_deg
    if abs(inc - lat_gc) < INC_SNAP_DEG:    # CSV stores inc to 0.01 deg: 28.45 would fly 89.57 deg, not due east
        inc = lat_gc
    mis = Mission(inc_deg=inc)
    R, kick = eo.best_kick(baseline_vehicle(), mis)
    if R is None:
        return dict(date=date, inc_deg=inc, error="no orbit"), None
    t, r, phi, vr, vt = iip.stage2sim_powered_states(R, mis.t_stage_s)
    t_meco = float(R["H"]["t"][-1])
    keep = (t > t_meco) | (np.isclose(np.round(t / S1_THIN_S) * S1_THIN_S, t, atol=1e-6)) | (t == t_meco)
    keep &= np.r_[t[1:] != t[:-1], True]   # duplicate sample times (kick logged before and after): keep the last
    t, r, phi, vr, vt = t[keep], r[keep], phi[keep], vr[keep], vt[keep]
    tr = iip.trace(t, r, phi, vr, vt, mis.beta, *PAD, mu=mis.earth.mu, r_surf=mis.earth.r_m)
    names = _LAND.name_at(tr["lat_gd_deg"], tr["lon_deg"])
    d_land, d_name = _LAND.nearest(tr["lat_gd_deg"], tr["lon_deg"])
    summ = summarize_day(date, inc, float(kick), ascent.turn_unit(mis), float(R["dv_avail"]), mis.beta, tr, names, d_land, d_name, t_meco)
    df = pd.DataFrame(dict(date=date, t_s=tr["t_s"], alt_km=tr["alt_m"] / 1e3, iip_lat_gd_deg=tr["lat_gd_deg"],
                           iip_lon_deg=tr["lon_deg"], t_fall_s=tr["t_fall_s"],
                           downrange_km=iip.gc_distance_km(*PAD, tr["lat_gd_deg"], tr["lon_deg"]),
                           land=names, dist_to_land_km=d_land, nearest_land=d_name))
    return summ, df


def main(argv):
    daily = pd.read_csv(DAILY_CSV)
    daily = daily[daily.in_period]
    if argv:
        daily = daily[daily.date.isin(argv)]
    specs = [(r.date, float(r.inc_deg)) for r in daily.itertuples()]
    t0 = time.time()
    n = min(len(specs), int(__import__('os').environ.get('KAIROS_WORKERS', max(1, int(0.75 * mp.cpu_count())))))   # CPU cap 75 % (Adi 2026-12-10: stay under 80 %)
    with mp.get_context("spawn").Pool(n, initializer=init) as pool:
        out = pool.map(job, specs, chunksize=1)
    summ = pd.DataFrame([s for s, _ in out]).sort_values("date")
    traces = pd.concat([d for _, d in out if d is not None], ignore_index=True)
    # daily CSV azimuth (LaunchPeriod) vs the ascent's inertial azimuth: same formula, should agree
    summ = summ.merge(daily[["date", "azimuth_deg"]].rename(columns={"azimuth_deg": "launchperiod_azimuth_deg"}), on="date")
    if not argv:
        summ.to_csv(OUT_DAILY, index=False, float_format="%.4f")
        traces.to_csv(OUT_TRACES, index=False, float_format="%.4f")
        print(f"wrote {OUT_DAILY.name} ({len(summ)} days) and {OUT_TRACES.name} ({len(traces)} rows)")
    pd.set_option("display.width", 250, "display.max_colwidth", 120)
    print(summ[["date", "inc_deg", "feet_wet_s", "s1_closest_land_km", "s1_closest_land_name", "n_overflights",
                "overflights", "near_misses"]].to_string(index=False))
    print(f"done in {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main(sys.argv[1:])
