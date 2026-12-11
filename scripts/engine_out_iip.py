"""IIP traces of the headline stage-1 engine-out trajectories (EngineOutSteered gap 13: no IIP / abort check).

For Apr 6 and Apr 28 and each failure time in kairos.engine_out_tables.T_FAILS: re-fly the headline steered trajectory
(q*alpha <= 200 kPa deg, alpha <= 20 deg; programs from the EngineOutSteered CSVs), compute the drag-free IIP along
stage 1 and stage 2 (kairos.iip), and summarise it the same way as scripts/iip_trace.py. Failures with no orbit at the
headline setting are flown as a gravity turn on two engines (stage 1 only) to show where the vehicle comes down.

Outputs: results/AE443_EngineOut_IIP.csv (one row per case and failure time), results/AE443_EngineOut_IIP_traces.csv.
Usage (repo root):  python scripts/engine_out_iip.py   (~2 min on 12 workers)
"""
import sys
import time
import multiprocessing as mp
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from kairos import ascent, engine_out_steer as es, engine_out_tables as eot, iip  # noqa: E402
from kairos.mission import Mission  # noqa: E402
from kairos.steering import Steering  # noqa: E402
from kairos.vehicle import baseline_vehicle  # noqa: E402
from iip_trace import summarize_day, LAND_JSON, PAD, S1_THIN_S  # noqa: E402

OUT = ROOT / "results" / "AE443_EngineOut_IIP.csv"
OUT_TR = ROOT / "results" / "AE443_EngineOut_IIP_traces.csv"
DATES = {"Apr 6": "2033-04-06", "Apr 28": "2033-04-28"}

_LAND = None


def init():
    global _LAND
    es.init_worker()
    _LAND = iip.Land.from_json(LAND_JSON)


def job(spec):
    veh, mis = baseline_vehicle(), Mission(inc_deg=spec["inc_deg"], pitchover=None)   # as the engine-out sweeps
    st = None if spec["kind"] is None else Steering(spec["kind"], tuple(spec["params"]), spec["qa"], spec["am"])
    R, H = es.fly(veh, mis, spec["kick_deg"], spec["t_fail"], st)
    flown = "headline"
    if R is None:      # no orbit: stage 1 only, gravity turn on two engines
        flown = "no orbit: stage-1 gravity turn"
        try:
            H = es.simulate_s1_steer(veh, mis, spec["kick_deg"], spec["t_fail"])
        except RuntimeError:
            return dict(spec, flown="hit the ground"), None
        t, r, phi, vr, vt = H["t"], H["r"], H["phi"], H["vr"], H["vt"]
        t_meco = float(H["t"][-1])
    else:
        t, r, phi, vr, vt = iip.stage2sim_powered_states(R, mis.t_stage_s)
        t_meco = float(R["H"]["t"][-1])
    keep = (t > t_meco) | np.isclose(np.round(t / S1_THIN_S) * S1_THIN_S, t, atol=1e-6) | (t == t_meco)
    keep &= np.r_[t[1:] != t[:-1], True]
    t, r, phi, vr, vt = t[keep], r[keep], phi[keep], vr[keep], vt[keep]
    tr = iip.trace(t, r, phi, vr, vt, mis.beta, *PAD, mu=mis.earth.mu, r_surf=mis.earth.r_m)
    names = _LAND.name_at(tr["lat_gd_deg"], tr["lon_deg"])
    d_land, d_name = _LAND.nearest(tr["lat_gd_deg"], tr["lon_deg"])
    s = summarize_day(spec["date"], spec["inc_deg"], spec["kick_deg"], ascent.turn_unit(mis),
                      float(R["dv_avail"]) if R is not None else np.nan,
                      mis.beta, tr, names, d_land, d_name, t_meco)
    k_end = np.where(np.isfinite(tr["lat_gd_deg"]))[0][-1]
    s.update(case=spec["case"], t_fail_s=spec["t_fail"], program=spec["kind"] or "turn", flown=flown,
             final_iip_lat_deg=float(tr["lat_gd_deg"][k_end]), final_iip_lon_deg=float(tr["lon_deg"][k_end]),
             final_iip_downrange_km=float(iip.gc_distance_km(*PAD, tr["lat_gd_deg"][k_end], tr["lon_deg"][k_end])),
             final_iip_land=names[k_end])
    df = pd.DataFrame(dict(case=spec["case"], t_fail_s=spec["t_fail"], t_s=tr["t_s"], iip_lat_gd_deg=tr["lat_gd_deg"],
                           iip_lon_deg=tr["lon_deg"], land=names, dist_to_land_km=d_land, nearest_land=d_name))
    return s, df


def main():
    SW, RF, RAW = eot.load_runs(ROOT / "results" / "AE443_EngineOutSteered_sweep.csv",
                                ROOT / "results" / "AE443_EngineOutSteered_refined.csv")
    daily = pd.read_csv(ROOT / "results" / "AE443_LaunchPeriod_daily.csv").set_index("date")
    old = pd.read_csv(ROOT / "results" / "AE443_EngineOut_sweep.csv")
    kick = old[old.policy == "nominal"].set_index("case").kick_deg.to_dict()
    specs = []
    for case, date in DATES.items():
        for tf in eot.T_FAILS:
            b = eot.best(RAW, case, tf, *eot.HEADLINE)
            kind = None if (not b.orbit or b.kind == "turn") else b.kind
            specs.append(dict(case=case, date=date, inc_deg=float(daily.loc[date, "inc_deg"]), kick_deg=kick[case],
                              t_fail=tf, kind=kind,
                              params=None if kind is None else tuple(float(v) for v in b.params.split()),
                              qa=None if (kind is None or b.qa == "none") else float(b.qa),
                              am=b.am if kind else es.ALPHA_MAX_DEG))
    t0 = time.time()
    with mp.get_context("spawn").Pool(min(len(specs), int(__import__('os').environ.get('KAIROS_WORKERS', max(1, int(0.75 * mp.cpu_count()))))), initializer=init) as pool:
        out = pool.map(job, specs, chunksize=1)
    S = pd.DataFrame([s for s, _ in out])
    S.to_csv(OUT, index=False, float_format="%.4f")
    pd.concat([d for _, d in out if d is not None], ignore_index=True).to_csv(OUT_TR, index=False, float_format="%.4f")
    pd.set_option("display.width", 250, "display.max_colwidth", 140)
    print(S[["case", "t_fail_s", "program", "flown", "feet_wet_s", "s1_closest_land_km", "s1_closest_land_name",
             "overflights", "near_misses", "final_iip_downrange_km", "final_iip_land"]].to_string(index=False))
    print(f"wrote {OUT.name}, {OUT_TR.name} in {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
