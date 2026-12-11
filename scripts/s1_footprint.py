"""Stage-1 disposal: dispersed impact footprint for every day of the launch period (kairos.s1_footprint).

Samples: the 1,000 k = 3 perturbation draws of the pitch-over dispersion MC (results/AE443_DispersionsPO_samples.csv,
mode reopt, case Apr 6), so the footprint uses the same inputs as the margin MC.
  fixed - every in-period day, stage 1 flies the day's nominal pitch-over rate (results/AE443_IIP_daily.csv "turn"):
          open loop, the realistic case unless stage 1 gets a measured-thrust update.
  reopt - Apr 6 and Apr 28, the per-sample re-optimised rate stored in the MC (perfect knowledge), for comparison.
Distance to land per sample from the Natural Earth 1:50m set (kairos.iip.Land, nearest vertex).

Outputs: results/AE443_S1Footprint_samples.csv (one row per day x mode x sample),
         results/AE443_S1Footprint_summary.csv (one row per day x mode).
Usage (repo root): python scripts/s1_footprint.py      (~15 min on 8 workers; KAIROS_WORKERS to change)
                   python scripts/s1_footprint.py --summary-only   (re-summarise the stored samples)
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
from kairos import iip, s1_footprint as fp  # noqa: E402
from kairos.mission import Mission  # noqa: E402
from kairos.vehicle import baseline_vehicle  # noqa: E402

N_WORKERS = int(os.environ.get("KAIROS_WORKERS", 8))
N_FIXED = 1000                # samples per day, fixed (open-loop) mode
RES = ROOT / "results"
LAND_JSON = ROOT / "data" / "reference" / "land_ne50m_atlantic.json"
KEYS = ["isp1", "isp2", "thr1", "thr2", "cd", "dry1", "dry2"]
INC_SNAP_DEG = 0.005          # as scripts/iip_trace.py: CSV inclination within this of the pad latitude = due east
REOPT_CASES = {"2033-04-06": "Apr 6", "2033-04-28": "Apr 28"}

_LAND = None


def init():
    global _LAND
    _LAND = iip.Land.from_json(LAND_JSON)


def job(spec):
    date, inc, mode, turn0, rows = spec
    lat_gc = Mission().lat_deg
    if abs(inc - lat_gc) < INC_SNAP_DEG:
        inc = lat_gc
    mis, veh = Mission(inc_deg=inc), baseline_vehicle()
    nom = fp.meco_iip(veh, mis, turn0)
    out = []
    for i, s, turn in rows:
        try:
            r = fp.sample_iip(veh, mis, s, turn0 if mode == "fixed" else turn)
            r["s1_failed"] = False
        except RuntimeError:          # stage 1 comes back down before burnout (thrust cliff): a launch failure,
            r = dict(lat_gd_deg=np.nan, lon_deg=np.nan, t_meco_s=np.nan, t_fall_s=np.nan, h_meco_km=np.nan,
                     downrange_km=np.nan, s1_failed=True)    # not a disposal case; counted, kept out of the footprint
        out.append(dict(date=date, mode=mode, i=i, turn=turn0 if mode == "fixed" else turn,
                        nom_lat_gd_deg=nom["lat_gd_deg"], nom_lon_deg=nom["lon_deg"], **s, **r))
    df = pd.DataFrame(out)
    d, n = _LAND.nearest(df.lat_gd_deg.values, df.lon_deg.values)
    df["dist_to_land_km"], df["nearest_land"] = d, n
    df["on_land"] = _LAND.name_at(df.lat_gd_deg.values, df.lon_deg.values) != ""
    return df


def main():
    mc = pd.read_csv(RES / "AE443_DispersionsPO_samples.csv")
    mc = mc[mc.k_sigma == 3]
    fx, mc = mc[mc["mode"] == "fixed"], mc[mc["mode"] == "reopt"]
    iipd = pd.read_csv(RES / "AE443_IIP_daily.csv").set_index("date")
    specs = []
    # fixed mode: the first N_FIXED fixed-policy draws of Apr 6 (2026-12-10: the MC has 200 reopt / 2,000 fixed samples per
    # case; the perturbation draws are the same, only the stage-1 rate differs, which the fixed mode does not use)
    base = (fx if len(fx) else mc)[lambda d: d.case == "Apr 6"].sort_values("i").head(N_FIXED)
    rows_fixed = [(int(r.i), {k: float(getattr(r, k)) for k in KEYS}, np.nan) for r in base.itertuples()]
    for date, d in iipd.iterrows():
        for j in range(0, len(rows_fixed), 100):
            specs.append((date, float(d.inc_deg), "fixed", float(d.turn), rows_fixed[j:j + 100]))
    for date, case in REOPT_CASES.items():
        sub = mc[mc.case == case].sort_values("i")
        rows = [(int(r.i), {k: float(getattr(r, k)) for k in KEYS}, float(r.turn)) for r in sub.itertuples()]
        for j in range(0, len(rows), 100):
            specs.append((date, float(iipd.loc[date, "inc_deg"]), "reopt", float(iipd.loc[date, "turn"]), rows[j:j + 100]))
    t0 = time.time()
    if "--summary-only" in sys.argv:          # re-summarise the stored samples (no re-flying)
        df = pd.read_csv(RES / "AE443_S1Footprint_samples.csv")
    else:
        with mp.get_context("spawn").Pool(N_WORKERS, initializer=init) as pool:
            df = pd.concat(pool.imap_unordered(job, specs), ignore_index=True)
    df = df.sort_values(["mode", "date", "i"])
    df["dr_km"], df["cr_km"] = np.nan, np.nan
    summ = []
    for (mode, date), g in df.groupby(["mode", "date"]):
        okg = g[~g.s1_failed]
        dr, cr = fp.offsets_km(okg.lat_gd_deg.values, okg.lon_deg.values, g.nom_lat_gd_deg.iloc[0], g.nom_lon_deg.iloc[0])
        df.loc[okg.index, "dr_km"], df.loc[okg.index, "cr_km"] = dr, cr
        st = fp.footprint_stats(dr, cr)
        fail = int(g.s1_failed.sum())
        g = g[~g.s1_failed]
        k = g.dist_to_land_km.idxmin()
        nom_land = _nominal_land(g)
        thr_short = float(okg.thr1.values[dr < -200].max()) if (dr < -200).any() else np.nan
        summ.append(dict(date=date, mode=mode, frac_short_200km=float(np.mean(dr < -200)), thr1_max_short=thr_short, nom_lat_gd_deg=g.nom_lat_gd_deg.iloc[0], nom_lon_deg=g.nom_lon_deg.iloc[0],
                         nom_downrange_km=float(iip.gc_distance_km(*iip.PAD_GD, g.nom_lat_gd_deg.iloc[0], g.nom_lon_deg.iloc[0])),
                         nom_dist_to_land_km=nom_land[0], nom_nearest_land=nom_land[1], **st,
                         min_dist_to_land_km=float(g.dist_to_land_km.min()), min_land_name=g.nearest_land.loc[k],
                         p01_dist_to_land_km=float(np.percentile(g.dist_to_land_km, 0.135)),
                         n_on_land=int(g.on_land.sum()), n_s1_failed=fail, t_meco_min_s=float(g.t_meco_s.min()),
                         t_meco_max_s=float(g.t_meco_s.max())))
    S = pd.DataFrame(summ)
    df.to_csv(RES / "AE443_S1Footprint_samples.csv", index=False, float_format="%.5f")
    S.to_csv(RES / "AE443_S1Footprint_summary.csv", index=False, float_format="%.4f")
    pd.set_option("display.width", 250)
    print(S[["date", "mode", "nom_downrange_km", "dr_sd_km", "cr_absmax_km", "dr_p_lo_km", "dr_p_hi_km", "frac_short_200km", "nom_dist_to_land_km", "min_dist_to_land_km", "min_land_name", "n_on_land", "n_s1_failed"]]
          .round(1).to_string(index=False))
    print(f"{len(df)} samples in {time.time() - t0:.0f} s")


def _nominal_land(g):
    land = iip.Land.from_json(LAND_JSON) if _LAND is None else _LAND
    d, n = land.nearest(np.array([g.nom_lat_gd_deg.iloc[0]]), np.array([g.nom_lon_deg.iloc[0]]))
    return float(d[0]), n[0]


if __name__ == "__main__":
    main()
