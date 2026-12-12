"""Stage-1 engine-out survivability boundary on the baseline (since 2026-12-10), computed lean: only the headline
steering setting and only failure times that bracket the boundary (Adi 2026-12-10: minimise computation).

Baseline: baseline_vehicle() / Mission() (12-10 budget, effects booked, reserve 0, 35 kPa throttle); engine-out
convention: instant kick (Mission(pitchover=None)), nominal kick re-optimised per day.
Steering: headline q·alpha <= 300 kPa·deg, alpha <= 20 deg (kairos.engine_out_tables.HEADLINE, Adi 2026-12-10): inside
structures' provisional limit 550 (440 with their 1.25 gust factor) and the 5.8 deg gimbal limit (400 needed 6.0-6.3 deg).
Each best run is re-flown for the gimbal trim it needs (kairos.trim, two engines, flown thrust). Programs: lintan and knots (rate trails by 60-70 m/s near the boundary;
knots kept as a cross-check of the optimiser). Method kairos.engine_out_steer.job (start grid + Nelder-Mead).
Survivable = margin after TMI >= 100 m/s (allowance mandatory, Adi 2026-12-10); boundary interpolated linearly
(kairos.engine_out_tables.latest_fatal). Margin after TMI = dv_avail - tmi_dv - fb_loss(C3) - chilldown cost (the
engine-out ascent path does not remove the coast dump; cost flown on the Apr 6 nominal).

Days: worst nominal margin of the launch period (results/AE443_LaunchPeriod_daily.csv), Apr 6 and May 23 (last day:
highest C3, low inclination). Failure times T_FAILS (extended automatically by +/-5 s if the boundary falls outside).

Outputs: results/AE443_EngineOut_boundary_runs.csv, results/AE443_EngineOut_boundary.csv
Usage (repo root): python scripts/engine_out_boundary.py [--workers N]

Variant runs (what-if, outputs tagged, baseline files untouched; added 2026-12-12):
  --fairing-kg M   fairing mass [kg] (jettison time unchanged, vehicle.FAIRING_JETTISON_S2_S)
  --h-km H         parking altitude [km] (Mission.h_target_m)
  --worst-only     worst nominal day only
  --tfails a,b,c   failure times [s]       --programs lintan[,knots]
  --day-tfails "2033-04-26:35,37.5;2033-04-06:30,32.5"   per-day failure times (lean bracket; overrides --tfails)
  --tag NAME       outputs results/AE443_EngineOut_boundary[_runs]_NAME.csv
  Limit: the finite-burn TMI loss (kairos.tmi.fb_loss) comes from the 250 km tables at any --h-km.
"""
import multiprocessing as mp
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from kairos import engine_out as eo, engine_out_steer as es, engine_out_tables as eot, flight, stage1, trim  # noqa: E402
from kairos.mission import Mission                                                      # noqa: E402
from kairos.tmi import fb_loss                                                          # noqa: E402
from functools import partial                                                           # noqa: E402

from kairos.vehicle import FAIRING_JETTISON_S2_S                                        # noqa: E402
from kairos.vehicle import baseline_vehicle as _baseline_vehicle                        # noqa: E402
from kairos import mission as _mission_mod                                              # noqa: E402


def _arg(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


FAIRING_KG = float(_arg("--fairing-kg")) if _arg("--fairing-kg") else None
H_KM = float(_arg("--h-km")) if _arg("--h-km") else None
WORST_ONLY = "--worst-only" in sys.argv
TAG = _arg("--tag")


def baseline_vehicle():
    """Baseline vehicle, or the --fairing-kg variant."""
    v = _baseline_vehicle()
    return v if FAIRING_KG is None else v.with_fairing(FAIRING_KG, FAIRING_JETTISON_S2_S)


Mission = _mission_mod.Mission if H_KM is None else partial(_mission_mod.Mission, h_target_m=H_KM * 1e3)

RES = ROOT / "results"
_sfx = f"_{TAG}" if TAG else ""
OUT_RUNS, OUT = RES / f"AE443_EngineOut_boundary_runs{_sfx}.csv", RES / f"AE443_EngineOut_boundary{_sfx}.csv"
WORKERS = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else max(1, int(0.8 * os.cpu_count()))
T_FAILS = tuple(float(x) for x in _arg("--tfails").split(",")) if _arg("--tfails") else (30.0, 32.5, 35.0)
PROGRAMS = tuple(_arg("--programs").split(",")) if _arg("--programs") else ("lintan", "knots")
DAY_TFAILS = ({k: [float(x) for x in v.split(",")] for k, v in (kv.split(":") for kv in _arg("--day-tfails").split(";"))}
              if _arg("--day-tfails") else {})
QA, AM = float(eot.HEADLINE[0]), eot.HEADLINE[1]
ALLOW = Mission().loss_allow_ms


def days():
    d = pd.read_csv(RES / "AE443_LaunchPeriod_daily.csv")
    p = d[d.in_period]
    worst = p.loc[p.margin_beyond_TMI_ms.idxmin(), "date"]
    out = {}
    for date in dict.fromkeys([worst] if WORST_ONLY else [worst, "2033-04-06", p.date.max()]):
        r = d.set_index("date").loc[date]
        out[date] = dict(case=date, inc_deg=float(r.inc_deg), c3=float(r.C3_km2s2))
    return out, worst


def chill_cost_ms():
    v = baseline_vehicle()
    return float(flight.baseline(v.replace(s2_coast_dump_kg=0.0))["mrg"] - flight.baseline(v)["mrg"])


def init(*_):
    import matplotlib
    matplotlib.use("Agg")
    es._VEH = baseline_vehicle()
    es.Mission = Mission                    # variant parking altitude reaches the engine-out jobs
    flight.baseline_guess()


def gimbal_deg(r, veh, M0, MBO):
    """(max gimbal [deg], alpha there [deg]) the two-engine trim needs along the run's stage 1 (kairos.trim)."""
    mis = Mission(inc_deg=r["inc_deg"], pitchover=None)
    p = r["params"]
    p = [float(x) for x in p.split()] if isinstance(p, str) else list(p)
    st = es.steering_from(dict(kind=r["kind"], params=p, qa_max=r["qa_max"]), r["alpha_max"])
    H = es.simulate_s1_steer(veh, mis, r["kick_deg"], r["t_fail"], st)
    off = np.where(H["t"] >= H["t_fail"], trim.RING_R_M / 2, 0.0)
    d = trim.gimbal_required_deg(stage1.thrust_history(H, veh, mis), H["q"], H["alpha_deg"],
                                 trim.x_cg(H["m"], M0, MBO), veh.aero.s_ref, off)
    i = int(np.nanargmax(d))
    return float(d[i]), float(H["alpha_deg"][i])


def margin(r, chill):
    if r.get("orbit") and "dv_avail_ms" in r:
        return r["dv_avail_ms"] - r["tmi_dv_ms"] - float(fb_loss(r["c3"])) - chill
    return np.nan


def main():
    t0 = time.time()
    D, worst = days()
    chill = chill_cost_ms()
    print(f"days {list(D)} (worst nominal {worst}); chilldown cost {chill:.2f} m/s; {WORKERS} workers", flush=True)
    with mp.get_context("spawn").Pool(min(WORKERS, len(D)), initializer=init) as pool:
        noms = pool.map(es.job_nominal, list(D.values()))
    nom = {}
    for n in noms:
        n["margin_after_TMI_ms"] = margin(n, chill)
        nom[n["case"]] = n
        print(f"nominal {n['case']}: kick {n['kick_deg']:.4f} deg, margin after TMI {n['margin_after_TMI_ms']:+.1f}, "
              f"MECO T+{n['t_bo_s']:.1f} s", flush=True)
    rows, tfs = [], {c: list(DAY_TFAILS.get(c, T_FAILS)) for c in D}
    with mp.get_context("spawn").Pool(WORKERS, initializer=init) as pool:
        todo = [(c, tf) for c in D for tf in tfs[c]]
        for _ in range(4):                                   # extend the bracket if the boundary is outside it
            specs = [dict(D[c], kick_deg=float(nom[c]["kick_deg"]), t_fail=tf, kind=k, qa_max=QA, alpha_max=AM)
                     for c, tf in todo for k in PROGRAMS]
            for r in pool.imap_unordered(es.job, specs):
                r["margin_after_TMI_ms"] = margin(r, chill)
                rows.append({k: (" ".join(f"{x:.6g}" for x in v) if k == "params" and v is not None else v)
                             for k, v in r.items() if k != "guess"})
            print(f"{len(rows)} runs, {time.time() - t0:.0f} s", flush=True)
            todo = []
            for c in D:
                best = pd.DataFrame([r for r in rows if r["case"] == c]).groupby("t_fail").margin_after_TMI_ms.max()
                b = best.reindex(sorted(tfs[c]))
                if not (b.iloc[0] < ALLOW):                   # first time already survives: go earlier
                    tfs[c].insert(0, tfs[c][0] - 5.0); todo.append((c, tfs[c][0]))
                if not (b.iloc[-1] >= ALLOW):                 # last time still fatal: go later
                    tfs[c].append(tfs[c][-1] + 5.0); todo.append((c, tfs[c][-1]))
            if not todo:
                break
    R = pd.DataFrame(rows)
    veh = baseline_vehicle()
    R["max_gimbal_deg"] = np.nan
    for c in D:                                               # gimbal check on the best run per failure time
        HN = es.simulate_s1_steer(veh, Mission(inc_deg=D[c]["inc_deg"], pitchover=None), float(nom[c]["kick_deg"]),
                                  eo.NOMINAL)
        sub_ = R[(R.case == c) & R.margin_after_TMI_ms.notna()]
        for i in sub_.groupby("t_fail").margin_after_TMI_ms.idxmax():
            R.loc[i, "max_gimbal_deg"], R.loc[i, "alpha_at_max_gimbal_deg"] = gimbal_deg(R.loc[i], veh, HN["m"][0], HN["m"][-1])
    R.to_csv(OUT_RUNS, index=False)
    out = []
    for c in D:
        best = R[R.case == c].groupby("t_fail").margin_after_TMI_ms.max().sort_index()
        for crit, thr in (("beyond allowance (governing)", ALLOW), ("after TMI (reference)", 0.0)):
            lf = eot.latest_fatal(list(best.index), list(best.values), float(nom[c]["t_bo_s"]),
                                  float(nom[c]["margin_after_TMI_ms"]), thr)
            out.append(dict(day=c, worst_nominal_day=c == worst, inc_deg=D[c]["inc_deg"], c3=D[c]["c3"],
                            criterion=crit, setting=f"qa<={QA:.0f}, a<={AM:.0f}",
                            nominal_margin_after_TMI_ms=nom[c]["margin_after_TMI_ms"],
                            latest_fatal_estimate_s=lf["est"], bracket_lo_s=lf["lo"], bracket_hi_s=lf["hi"],
                            margins_after_TMI=" ".join(f"T+{t:g}:{m:+.1f}" for t, m in best.items()),
                            max_gimbal_deg=float(R[R.case == c].max_gimbal_deg.max()),
                            gimbal_limit_deg=trim.GIMBAL_LIMIT_DEG, note=lf["note"]))
    S = pd.DataFrame(out)
    S.to_csv(OUT, index=False)
    pd.set_option("display.width", 250)
    print(S[["day", "criterion", "latest_fatal_estimate_s", "bracket_lo_s", "bracket_hi_s", "max_gimbal_deg", "margins_after_TMI"]]
          .to_string(index=False))
    print(f"done in {time.time() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    main()
