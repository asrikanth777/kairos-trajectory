"""Stage-1 engine-out on the 2026-12-10 inputs (interim, before the baseline switch in src/):
budget 12-10 masses (S1 prop 339,660.30 / dry 14,675.62; S2 prop 110,336.73 / dry 9,500.24 incl. payload 4,312.65,
PAF 1,433.04, He 55.5), fairing 175 kg dropped 24.636 s after S2 ignition (½ρV³ point of the throttled nominal, Apr 6),
pressurant gas booked (kairos.prop_effects, collapse 1.0), chilldown 5 + 5 kg, reserve 0, allowance 100,
stage-1 max-q throttle 35 kPa (Mission.q_limit_Pa, floor 40 %).

Method as scripts/engine_out_steer_run.py --sweep (kairos.engine_out_steer.job: start grid + Nelder-Mead per
program; no refine/restarts, so margins are a slight lower bound), instant kick (engine-out convention), nominal kick
re-optimised per case on the new vehicle. Failure times denser than the old sweep to bracket the boundaries.
Margin after TMI = dv_avail - tmi_dv - fb_loss(C3) - chilldown cost (the engine-out ascent path does not remove the
coast dump; the cost is flown here on the Apr 6 pitch-over nominal).

Outputs: results/newbasis_2026-12-10/engine_out_runs.csv (one row per run, written as they finish; resumable),
         engine_out_margins.csv (best margin per case / failure time / setting), engine_out_survivability.csv
Usage (repo root): python scripts/engine_out_newbasis.py [--workers N]
"""
import csv
import functools
import multiprocessing as mp
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from kairos import engine_out_steer as es, engine_out_tables as eot, flight, prop_effects as pe  # noqa: E402
from kairos.mission import Mission                                                         # noqa: E402
from kairos.tmi import fb_loss                                                             # noqa: E402
from kairos.vehicle import baseline_vehicle, Stage                                          # noqa: E402

OUT = ROOT / "results" / "newbasis_2026-12-10"
RUNS, MARG, SURV = OUT / "engine_out_runs.csv", OUT / "engine_out_margins.csv", OUT / "engine_out_survivability.csv"
WORKERS = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else max(1, int(0.8 * os.cpu_count()))

S1P, S1D, S2P = 339660.301543344, 14675.621739999999, 110336.732469267
S2D = 5307.0877959 - 175.0 + 4312.65 + 55.5
FAIR_KG, FAIR_T2_S, CHILL_KG, Q_LIM_PA = 175.0, 24.636449142778133, 10.0, 35e3
T_FAILS = (10.0, 15.0, 20.0, 25.0, 30.0, 35.0, 40.0, 50.0, 60.0, 90.0, 120.0)
# Failure times per case (Adi 2026-12-10: only the survivability boundary matters, not late failures). Apr 6 ran the
# full list first; Apr 28 and C3 11 bracket their boundaries (C3 11 runs ~113 m/s below Apr 6, so T+10-35 are
# certainly fatal and were not flown).
CASE_TF = {"Apr 6": T_FAILS, "Apr 28": (10.0, 15.0, 20.0, 25.0, 30.0, 35.0, 40.0, 45.0, 50.0),
           }
# C3 11 dropped (Adi 2026-12-10: stay inside the launch period; C3 11 with Apr 6 geometry is not a period day).
# Apr 28 ties Apr 26 for the worst nominal margin of the period, so it sets the period's boundary.
QA_LIMITS, ALPHA_MAXES = (200.0, 400.0, None), (10.0, 20.0, 30.0)
MIS = functools.partial(Mission, q_limit_Pa=Q_LIM_PA, reserve_ms=0.0)
COLS = ["case", "inc_deg", "c3", "kick_deg", "t_fail", "kind", "qa_max", "alpha_max", "params", "orbit",
        "margin_after_TMI_ms", "max_alpha_deg", "max_qalpha_kPa_deg", "maxq_Pa", "t_maxq_s", "t_bo_s", "meco_h_m",
        "meco_vi_ms", "s2_ign_h_m", "s2_burn_s", "pitch_seco_deg", "dv_avail_ms", "tmi_dv_ms"]


def new_vehicle():
    v = baseline_vehicle()
    v = v.replace(s1=Stage(S1P, S1D, v.s1.engine), s2=Stage(S2P, S2D, v.s2.engine),
                  fairing_kg=FAIR_KG, fairing_jettison_s=FAIR_T2_S)
    v = pe.apply(v, chilldown=False)
    return v.replace(s2_coast_dump_kg=v.s2_coast_dump_kg + CHILL_KG)


def init_worker(*_):
    import matplotlib
    matplotlib.use("Agg")
    es.Mission = MIS                     # every worker Mission gets the throttle and reserve 0
    es._VEH = new_vehicle()
    flight.baseline_guess()              # stage-2 guidance warm start only


def cases():
    daily = pd.read_csv(ROOT / "results" / "AE443_LaunchPeriod_daily.csv").set_index("date")
    out = {}
    for name, (date, c3) in {"Apr 6": ("2033-04-06", None), "Apr 28": ("2033-04-28", None)}.items():
        out[name] = dict(case=name, inc_deg=float(daily.loc[date, "inc_deg"]),
                         c3=float(daily.loc[date, "C3_km2s2"]) if c3 is None else c3)
    return out


def chill_cost_ms():
    daily = pd.read_csv(ROOT / "results" / "AE443_LaunchPeriod_daily.csv").set_index("date").loc["2033-04-06"]
    mis = MIS(inc_deg=float(daily.inc_deg), c3_km2s2=float(daily.C3_km2s2))
    v = new_vehicle()
    return float(flight.baseline(v.replace(s2_coast_dump_kg=0.0), mis)["mrg"] - flight.baseline(v, mis)["mrg"])


def row(r, chill):
    if r.get("orbit") and "dv_avail_ms" in r:
        r["margin_after_TMI_ms"] = r["dv_avail_ms"] - r["tmi_dv_ms"] - float(fb_loss(r["c3"])) - chill
    r["kind"] = r.get("kind") or "turn"
    r["qa_max"] = "none" if r.get("qa_max") is None else r["qa_max"]
    r["params"] = "" if r.get("params") is None else " ".join(f"{v:.6g}" for v in r["params"])
    return ["" if r.get(c) is None else r.get(c) for c in COLS]


def key(case, tf, kind, qa, am):
    qa = "none" if qa is None or str(qa).lower() in ("none", "nan", "") else f"{float(qa):.0f}"
    return (case, float(tf), kind or "turn", qa, float(am))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    chill = chill_cost_ms()
    print(f"chilldown cost {chill:.2f} m/s; {WORKERS} workers", flush=True)
    C = cases()
    with mp.get_context("spawn").Pool(min(3, WORKERS), initializer=init_worker) as pool:
        noms = pool.map(es.job_nominal, list(C.values()))
    nom = {}
    for n in noms:
        n["margin_after_TMI_ms"] = n["dv_avail_ms"] - n["tmi_dv_ms"] - float(fb_loss(n["c3"])) - chill
        nom[n["case"]] = n
        print(f"nominal {n['case']}: kick {n['kick_deg']:.4f} deg, margin after TMI {n['margin_after_TMI_ms']:+.1f}, "
              f"MECO T+{n['t_bo_s']:.1f} s, max q {n['maxq_Pa'] / 1e3:.1f} kPa", flush=True)
    pd.DataFrame(noms).to_csv(OUT / "engine_out_nominal.csv", index=False)

    specs = []
    for name, base in C.items():
        b = dict(base, kick_deg=float(nom[name]["kick_deg"]))
        for tf in CASE_TF[name]:
            specs.append(dict(b, t_fail=tf, kind=None, qa_max=0.0, alpha_max=0.0))
            specs += [dict(b, t_fail=tf, kind=k, qa_max=q, alpha_max=a)
                      for k in es.PROGRAMS for q in QA_LIMITS for a in ALPHA_MAXES]
    done = set()
    if RUNS.exists():
        prev = pd.read_csv(RUNS)
        done = {key(r.case, r.t_fail, None if r.kind == "turn" else r.kind, r.qa_max, r.alpha_max)
                for r in prev.itertuples()}
    specs = [s for s in specs if key(s["case"], s["t_fail"], s["kind"], s["qa_max"], s["alpha_max"]) not in done]
    print(f"{len(done)} runs already done, {len(specs)} to run", flush=True)
    specs.sort(key=lambda s: s["kind"] is None)          # long optimisations first, quick gravity turns last
    new = not RUNS.exists()
    n = 0
    with open(RUNS, "a", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(COLS)
        with mp.get_context("spawn").Pool(WORKERS, initializer=init_worker) as pool:
            for r in pool.imap_unordered(es.job, specs):
                w.writerow(row(r, chill)); fh.flush(); n += 1
                if n % 25 == 0 or n == len(specs):
                    print(f"{n}/{len(specs)} runs, {time.time() - t0:.0f} s", flush=True)
    tables(nom)
    print(f"done in {time.time() - t0:.0f} s", flush=True)


def tables(nom):
    RAW = eot.tidy(pd.read_csv(RUNS), "newbasis")
    RAW["rank"] = RAW.margin.fillna(-np.inf)
    RAW = RAW.sort_values("rank", ascending=False).drop_duplicates(eot.KEY).sort_values(eot.KEY).reset_index(drop=True)
    sets = {"steered headline (qa<=200, a<=20)": eot.HEADLINE, "steered tightest (qa<=200, a<=10)": eot.LOW,
            "steered loosest (no qa limit, a<=30)": eot.HIGH}
    rows, srows = [], []
    allsets = dict(sets, **{"kick held (gravity turn)": None})
    for c in nom:
        tfs = list(CASE_TF[c])
        for lab, s in allsets.items():
            ms = []
            for tf in tfs:
                if s is None:
                    t = RAW[(RAW.case == c) & (RAW.kind == "turn") & (RAW.t_fail == tf)]
                    m = float(t.margin.iloc[0]) if len(t) else np.nan
                    ms.append(m)
                    rows.append(dict(case=c, setting=lab, t_fail=tf, margin_after_TMI_ms=m,
                                     margin_beyond_allowance_ms=m - 100.0, kind="turn"))
                    continue
                b = eot.best(RAW, c, tf, *s)
                m = np.nan if b is None else float(b.margin)
                ms.append(m)
                rows.append(dict(case=c, setting=lab, t_fail=tf, margin_after_TMI_ms=m,
                                 margin_beyond_allowance_ms=m - 100.0,
                                 kind=None if b is None else b.kind, max_alpha_deg=None if b is None else b.max_alpha,
                                 max_qalpha=None if b is None else b.max_qa))
            for crit, thr in (("beyond allowance (governing)", 100.0), ("after TMI (reference)", 0.0)):
                r = eot.latest_fatal(tfs, ms, float(nom[c]["t_bo_s"]), float(nom[c]["margin_after_TMI_ms"]), thr)
                srows.append(dict(case=c, criterion=crit, policy=lab, latest_fatal_estimate_s=r["est"],
                                  bracket_lo_s=r["lo"], bracket_hi_s=r["hi"], non_monotonic=r["nonmono"],
                                  first_simulated_s=tfs[0], note=r["note"]))
    pd.DataFrame(rows).to_csv(MARG, index=False)
    S = pd.DataFrame(srows)
    S.to_csv(SURV, index=False)
    print(S[["case", "criterion", "policy", "latest_fatal_estimate_s", "bracket_lo_s", "bracket_hi_s"]]
          .to_string(index=False), flush=True)


if __name__ == "__main__":
    if "--tables" in sys.argv:
        tables({r.case: r._asdict() for r in pd.read_csv(OUT / "engine_out_nominal.csv").assign(
            margin_after_TMI_ms=lambda d: d.margin_after_TMI_ms).itertuples()})
    else:
        main()
