"""Steered stage-1 engine-out runs (kairos.engine_out_steer), separate from AE443_EngineOut.

    python scripts/engine_out_steer_run.py --checkpoint     # Apr 6, T+60 only: 3 programs x 3 load limits + turn
    python scripts/engine_out_steer_run.py --sweep          # full sweep -> results/AE443_EngineOutSteered_sweep.csv
    python scripts/engine_out_steer_run.py --refine         # T+10-60 re-optimised (continuation + restarts)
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
from kairos import engine_out as eo, engine_out_steer as es  # noqa: E402

NB_S2 = str(ROOT / "notebooks" / "AE443_Stage2Sim.ipynb")
WORKERS = max(1, (os.cpu_count() or 2) // 2)  # half the logical cores, leaving the machine usable
if "--workers" in sys.argv:                     # each worker holds a Stage2Sim namespace: lower this if RAM is short
    WORKERS = max(1, int(sys.argv[sys.argv.index("--workers") + 1]))
QA_LIMITS = (200.0, 400.0, None)          # kPa·deg; None = no load limit (alpha_max only)
FB = lambda c3: np.interp(c3, [8.43, 9.7, 10.955], [0.83, 0.87, 0.91])    # AE443_LaunchPeriod fb_loss


def specs_checkpoint():
    d = pd.read_csv(ROOT / "results" / "AE443_LaunchPeriod_daily.csv").set_index("date").loc["2033-04-06"]
    base = dict(case="Apr 6", inc_deg=float(d.inc_deg), c3=float(d.C3_km2s2), kick_deg=1.362, t_fail=60.0)
    out = [dict(base, kind=None, qa_max=0.0)]
    out += [dict(base, kind=k, qa_max=q) for k in es.PROGRAMS for q in QA_LIMITS]
    return out


def main():
    specs = specs_checkpoint()
    t0 = time.time()
    with mp.get_context("spawn").Pool(min(len(specs), WORKERS), initializer=es.init_worker,
                                      initargs=(NB_S2,)) as pool:
        res = pool.map(es.job, specs)
    print(f"{len(res)} runs in {time.time() - t0:.0f} s\n")
    old = pd.read_csv(ROOT / "results" / "AE443_EngineOut_sweep.csv")
    o = old[(old.case == "Apr 6") & (old.t_fail_s == 60.0)].set_index("policy")
    print("reference (AE443_EngineOut, Apr 6 T+60): kick held "
          + ("no orbit" if not o.loc["kick held", "orbit"] else f"{o.loc['kick held', 'margin_after_TMI_ms']:+.0f}")
          + f"; foreknowledge {o.loc['kick w/ foreknowledge', 'margin_after_TMI_ms']:+.0f} m/s after TMI\n")
    print(f"{'program':8s} {'qα max':>8s} {'params':>26s} {'margin after TMI / res / +allow':>34s} {'max α':>6s} "
          f"{'max qα':>7s} {'max-q':>6s} {'MECO h':>7s} {'S2 ign km':>9s} {'θ SECO':>7s}")
    for r in res:
        lab = "turn" if r["kind"] is None else r["kind"]
        qa = "-" if r["kind"] is None else ("none" if r["qa_max"] is None else f"{r['qa_max']:.0f}")
        par = "" if r["params"] is None else "(" + ", ".join(f"{v:.3g}" for v in r["params"]) + ")"
        if not r["orbit"]:
            print(f"{lab:8s} {qa:>8s} {par:>26s}   no orbit"); continue
        m = r["dv_avail_ms"] - r["tmi_dv_ms"] - FB(r["c3"])
        print(f"{lab:8s} {qa:>8s} {par:>26s}   {m:+7.0f} / {m - 250:+5.0f} / {m - 350:+5.0f}      "
              f"{r['max_alpha_deg']:5.1f} {r['max_qalpha_kPa_deg']:7.0f} {r['maxq_Pa'] / 1e3:6.1f} "
              f"{r['meco_h_m'] / 1e3:7.1f} {r['s2_ign_h_m'] / 1e3:9.1f} {r['pitch_seco_deg']:+7.2f}")


ALPHA_MAXES = (10.0, 20.0, 30.0)         # deg, validity-cap sensitivity
T_FAILS = (10.0, 20.0, 40.0, 60.0, 90.0, 120.0)
OUT_CSV = ROOT / "results" / "AE443_EngineOutSteered_sweep.csv"


def specs_sweep():
    """3 cases x 6 failure times x (gravity turn + 3 programs x 3 q·alpha limits x 3 alpha caps). Case geometry from
    the LaunchPeriod daily CSV; nominal kicks from AE443_EngineOut (read only)."""
    daily = pd.read_csv(ROOT / "results" / "AE443_LaunchPeriod_daily.csv").set_index("date")
    old = pd.read_csv(ROOT / "results" / "AE443_EngineOut_sweep.csv")
    kick = old[old.policy == "nominal"].set_index("case").kick_deg
    cases = {"Apr 6": ("2033-04-06", None), "Apr 28": ("2033-04-28", None), "C3 11": ("2033-04-06", 11.0)}
    out = []
    for name, (date, c3) in cases.items():
        base = dict(case=name, inc_deg=float(daily.loc[date, "inc_deg"]),
                    c3=float(daily.loc[date, "C3_km2s2"]) if c3 is None else c3, kick_deg=float(kick[name]))
        for tf in T_FAILS:
            out.append(dict(base, t_fail=tf, kind=None, qa_max=0.0, alpha_max=0.0))
            out += [dict(base, t_fail=tf, kind=k, qa_max=q, alpha_max=a)
                    for k in es.PROGRAMS for q in QA_LIMITS for a in ALPHA_MAXES]
    return out


def sweep():
    specs = specs_sweep()
    cols = ["case", "inc_deg", "c3", "kick_deg", "t_fail", "kind", "qa_max", "alpha_max", "params", "orbit",
            "margin_after_TMI_ms", "margin_beyond_reserve_ms", "margin_beyond_allowance_ms", "max_alpha_deg",
            "max_qalpha_kPa_deg", "maxq_Pa", "t_maxq_s", "t_bo_s", "meco_h_m", "meco_vi_ms", "s2_ign_h_m",
            "s2_burn_s", "pitch_seco_deg", "dv_avail_ms", "tmi_dv_ms"]
    t0, n = time.time(), 0
    with open(OUT_CSV, "w", encoding="utf-8", newline="") as fh:
        fh.write(",".join(cols) + "\n")
        with mp.get_context("spawn").Pool(WORKERS, initializer=es.init_worker,
                                          initargs=(NB_S2,)) as pool:
            for r in pool.imap_unordered(es.job, specs):
                if r["orbit"]:
                    m = r["dv_avail_ms"] - r["tmi_dv_ms"] - FB(r["c3"])
                    r.update(margin_after_TMI_ms=m, margin_beyond_reserve_ms=m - 250.0,
                             margin_beyond_allowance_ms=m - 350.0)
                r["kind"] = r["kind"] or "turn"
                r["qa_max"] = "none" if r["qa_max"] is None else r["qa_max"]
                r["params"] = "" if r["params"] is None else " ".join(f"{v:.6g}" for v in r["params"])
                fh.write(",".join("" if r.get(c) is None else str(r.get(c)) for c in cols) + "\n"); fh.flush()
                n += 1
                if n % 25 == 0:
                    print(f"{n}/{len(specs)} done, {time.time() - t0:.0f} s", flush=True)
    print(f"wrote {OUT_CSV.relative_to(ROOT)}: {n} runs in {time.time() - t0:.0f} s")


REFINE_T_FAILS = (10.0, 20.0, 40.0, 60.0)   # where the first sweep's optimiser was not converged
REFINED_CSV = ROOT / "results" / "AE443_EngineOutSteered_refined.csv"


def refine():
    """Re-optimise the early failure times with continuation over the alpha cap and Nelder-Mead restarts
    (kairos.engine_out_steer.job_chain). Same cases, programs and limits as the sweep."""
    daily = pd.read_csv(ROOT / "results" / "AE443_LaunchPeriod_daily.csv").set_index("date")
    old = pd.read_csv(ROOT / "results" / "AE443_EngineOut_sweep.csv")
    kick = old[old.policy == "nominal"].set_index("case").kick_deg
    cases = {"Apr 6": ("2033-04-06", None), "Apr 28": ("2033-04-28", None), "C3 11": ("2033-04-06", 11.0)}
    specs = []
    for name, (date, c3) in cases.items():
        base = dict(case=name, inc_deg=float(daily.loc[date, "inc_deg"]),
                    c3=float(daily.loc[date, "C3_km2s2"]) if c3 is None else c3, kick_deg=float(kick[name]))
        specs += [dict(base, t_fail=tf, kind=k, qa_max=q, alpha_maxes=ALPHA_MAXES)
                  for tf in REFINE_T_FAILS for k in es.PROGRAMS for q in QA_LIMITS]
    cols = ["case", "inc_deg", "c3", "kick_deg", "t_fail", "kind", "qa_max", "alpha_max", "params", "orbit",
            "margin_after_TMI_ms", "margin_beyond_reserve_ms", "margin_beyond_allowance_ms", "max_alpha_deg",
            "max_qalpha_kPa_deg", "maxq_Pa", "t_maxq_s", "t_bo_s", "meco_h_m", "meco_vi_ms", "s2_ign_h_m",
            "s2_burn_s", "pitch_seco_deg", "dv_avail_ms", "tmi_dv_ms", "optimiser"]
    # resume: keep chains already complete in the CSV (all alpha caps written), re-run the rest
    key = lambda c, tf, k, q: (c, float(tf), k, "none" if q is None or q == "none" else float(q))
    done = set()
    if REFINED_CSV.exists():
        prev = pd.read_csv(REFINED_CSV)
        for kk, grp in prev.groupby(["case", "t_fail", "kind", "qa_max"]):
            if len(grp) == len(ALPHA_MAXES):
                done.add(key(*kk))
        keep = prev[[key(r.case, r.t_fail, r.kind, r.qa_max) in done for r in prev.itertuples()]]
        keep.to_csv(REFINED_CSV, index=False)                      # drops any partial chain
    specs = [s for s in specs if key(s["case"], s["t_fail"], s["kind"], s["qa_max"]) not in done]
    print(f"resuming: {len(done)} chains already complete, {len(specs)} to run on {WORKERS} workers", flush=True)
    t0, n = time.time(), 0
    new_file = not REFINED_CSV.exists()
    with open(REFINED_CSV, "a", encoding="utf-8", newline="") as fh:
        if new_file:
            fh.write(",".join(cols) + "\n")
        with mp.get_context("spawn").Pool(WORKERS, initializer=es.init_worker,
                                          initargs=(NB_S2,)) as pool:
            for chain in pool.imap_unordered(es.job_chain, specs):
                for r in chain:
                    if r["orbit"]:
                        m = r["dv_avail_ms"] - r["tmi_dv_ms"] - FB(r["c3"])
                        r.update(margin_after_TMI_ms=m, margin_beyond_reserve_ms=m - 250.0,
                                 margin_beyond_allowance_ms=m - 350.0)
                    r["qa_max"] = "none" if r["qa_max"] is None else r["qa_max"]
                    r["params"] = " ".join(f"{v:.6g}" for v in r["params"])
                    fh.write(",".join("" if r.get(c) is None else str(r.get(c)) for c in cols) + "\n")
                fh.flush(); n += 1
                print(f"{n}/{len(specs)} chains done, {time.time() - t0:.0f} s", flush=True)
    print(f"wrote {REFINED_CSV.relative_to(ROOT)} in {time.time() - t0:.0f} s")


if __name__ == "__main__":
    if "--checkpoint" in sys.argv:
        main()
    elif "--sweep" in sys.argv:
        sweep()
    elif "--refine" in sys.argv:
        refine()
    else:
        print(__doc__)
