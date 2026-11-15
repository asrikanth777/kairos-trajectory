"""Steered stage-1 engine-out runs (kairos.engine_out_steer), separate from AE443_EngineOut."""
import csv
import multiprocessing as mp
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from kairos import engine_out as eo, engine_out_steer as es
from kairos.tmi import fb_loss

NB_S2 = str(ROOT / "notebooks" / "AE443_Stage2Sim.ipynb")
WORKERS = max(1, (os.cpu_count() or 2) // 2)
if "--workers" in sys.argv:
    WORKERS = max(1, int(sys.argv[sys.argv.index("--workers") + 1]))
QA_LIMITS = (200.0, 400.0, None)


def add_margins(r):
    """Margin triple [m/s] on a result dict that reached orbit: after TMI (Δv available − impulsive TMI − finite-burn loss) / beyond Stage2Sim's reserve / beyond reserve + allowance (reserve_ms, allow_ms from the worker)."""
    if r.get("orbit") and "dv_avail_ms" in r:
        m = r["dv_avail_ms"] - r["tmi_dv_ms"] - float(fb_loss(r["c3"]))
        r.update(margin_after_TMI_ms=m, margin_beyond_reserve_ms=m - r["reserve_ms"],
                 margin_beyond_allowance_ms=m - r["reserve_ms"] - r["allow_ms"])
    return r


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
        add_margins(r)
        m, mr, ma = r["margin_after_TMI_ms"], r["margin_beyond_reserve_ms"], r["margin_beyond_allowance_ms"]
        print(f"{lab:8s} {qa:>8s} {par:>26s}   {m:+7.0f} / {mr:+5.0f} / {ma:+5.0f}      "
              f"{r['max_alpha_deg']:5.1f} {r['max_qalpha_kPa_deg']:7.0f} {r['maxq_Pa'] / 1e3:6.1f} "
              f"{r['meco_h_m'] / 1e3:7.1f} {r['s2_ign_h_m'] / 1e3:9.1f} {r['pitch_seco_deg']:+7.2f}")


ALPHA_MAXES = (10.0, 20.0, 30.0)
T_FAILS = (10.0, 20.0, 40.0, 60.0, 90.0, 120.0)
OUT_CSV = ROOT / "results" / "AE443_EngineOutSteered_sweep.csv"


def specs_sweep():
    """3 cases x 6 failure times x (gravity turn + 3 programs x 3 q·alpha limits x 3 alpha caps). Case geometry from the LaunchPeriod daily CSV; nominal kicks from AE443_EngineOut (read only)."""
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
    part = OUT_CSV.with_name(OUT_CSV.stem + ".partial.csv")
    with open(part, "w", encoding="utf-8", newline="") as fh:
        csv.writer(fh).writerow(cols)
        with mp.get_context("spawn").Pool(WORKERS, initializer=es.init_worker,
                                          initargs=(NB_S2,)) as pool:
            for r in pool.imap_unordered(es.job, specs):
                add_margins(r)
                r["kind"] = r["kind"] or "turn"
                r["qa_max"] = "none" if r["qa_max"] is None else r["qa_max"]
                r["params"] = "" if r["params"] is None else " ".join(f"{v:.6g}" for v in r["params"])
                csv.writer(fh).writerow(["" if r.get(c) is None else r.get(c) for c in cols]); fh.flush()
                n += 1
                if n % 25 == 0:
                    print(f"{n}/{len(specs)} done, {time.time() - t0:.0f} s", flush=True)
    if n != len(specs):
        raise RuntimeError(f"sweep incomplete ({n}/{len(specs)}): {part.name} kept, {OUT_CSV.name} unchanged")
    os.replace(part, OUT_CSV)
    print(f"wrote {OUT_CSV.relative_to(ROOT)}: {n} runs in {time.time() - t0:.0f} s")


REFINE_T_FAILS = (10.0, 20.0, 40.0, 60.0)
REFINED_CSV = ROOT / "results" / "AE443_EngineOutSteered_refined.csv"


def refine():
    """Re-optimise the early failure times with continuation over the alpha cap and Nelder-Mead restarts (kairos.engine_out_steer.job_chain). Same cases, programs and limits as the sweep."""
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
    key = lambda c, tf, k, q: (c, float(tf), k, "none" if q is None or q == "none" else float(q))
    done = set()
    if REFINED_CSV.exists():
        prev = pd.read_csv(REFINED_CSV)
        for kk, grp in prev.groupby(["case", "t_fail", "kind", "qa_max"]):
            if len(grp) == len(ALPHA_MAXES):
                done.add(key(*kk))
        keep = prev[[key(r.case, r.t_fail, r.kind, r.qa_max) in done for r in prev.itertuples()]]
        keep.to_csv(REFINED_CSV, index=False)
    specs = [s for s in specs if key(s["case"], s["t_fail"], s["kind"], s["qa_max"]) not in done]
    print(f"resuming: {len(done)} chains already complete, {len(specs)} to run on {WORKERS} workers", flush=True)
    t0, n = time.time(), 0
    new_file = not REFINED_CSV.exists()
    with open(REFINED_CSV, "a", encoding="utf-8", newline="") as fh:
        if new_file:
            csv.writer(fh).writerow(cols)
        with mp.get_context("spawn").Pool(WORKERS, initializer=es.init_worker,
                                          initargs=(NB_S2,)) as pool:
            for chain in pool.imap_unordered(es.job_chain, specs):
                for r in chain:
                    add_margins(r)
                    r["qa_max"] = "none" if r["qa_max"] is None else r["qa_max"]
                    r["params"] = " ".join(f"{v:.6g}" for v in r["params"])
                    csv.writer(fh).writerow(["" if r.get(c) is None else r.get(c) for c in cols])
                fh.flush(); n += 1
                print(f"{n}/{len(specs)} chains done, {time.time() - t0:.0f} s", flush=True)
    print(f"wrote {REFINED_CSV.relative_to(ROOT)} in {time.time() - t0:.0f} s")


OVERNIGHT_CSV = ROOT / "results" / "AE443_EngineOutSteered_gapruns.csv"
DENSE_T_FAILS = (15.0, 25.0, 30.0, 35.0, 50.0, 75.0)
LOW_INC_DAY = "2033-05-16"
CAUSAL = ((1.0, None), (2.0, None), (0.0, 5.0), (0.0, 2.0), (2.0, 5.0))
HEAD_QA, HEAD_CAPS = 200.0, (10.0, 20.0)
FAST = dict(alpha_maxes=(20.0,), n_starts=2, maxiter=100)


def overnight():
    """Runs that need no inputs from others, headline setting only (results/AE443_EngineOutSteered_gapruns.csv): A. Apr 6 at the denser failure times DENSE_T_FAILS, seeded with the optima at the two neighbouring sweep times; B. the lowest-inclination day LOW_INC_DAY: nominal kick and margin, then the six sweep failure times, seeded with the Apr 6 optima at the same time (checks the day-independent loss behind the per-day map); C. Apr 6 with a detection delay and/or alpha rate limit (CAUSAL), seeded with the zero-delay optima. Every program is optimised once at alpha <= 20 deg (FAST: the cap-10 optima are seeds, so the headline envelope is covered; 2 restarts, 100 iterations: ~5 min per job instead of ~25), plus the gravity turn for A and B. Seeds are in the restart pool, so each result is at least as good as its best seed. Resumes: groups already complete in the CSV are skipped."""
    from kairos import engine_out_tables as eot
    daily = pd.read_csv(ROOT / "results" / "AE443_LaunchPeriod_daily.csv").set_index("date")
    old = pd.read_csv(ROOT / "results" / "AE443_EngineOut_sweep.csv")
    kick = old[old.policy == "nominal"].set_index("case").kick_deg
    _, _, RAW = eot.load_runs(OUT_CSV, REFINED_CSV)
    apr6 = dict(case="Apr 6", date="2033-04-06", inc_deg=float(daily.loc["2033-04-06", "inc_deg"]),
                c3=float(daily.loc["2033-04-06", "C3_km2s2"]), kick_deg=float(kick["Apr 6"]))
    low = dict(case="May 16", date=LOW_INC_DAY, inc_deg=float(daily.loc[LOW_INC_DAY, "inc_deg"]),
               c3=float(daily.loc[LOW_INC_DAY, "C3_km2s2"]))

    def seeds(k, tfs):
        r = RAW[(RAW.case == "Apr 6") & RAW.t_fail.isin(tfs) & (RAW.kind == k) & (RAW.qa == "200") & RAW.am.isin(HEAD_CAPS)]
        return [[float(v) for v in p.split()] for p in r.params if p]

    def neighbours(tf):
        lo = max([t for t in T_FAILS if t < tf], default=T_FAILS[0]); hi = min([t for t in T_FAILS if t > tf], default=T_FAILS[-1])
        return [lo, hi]

    def chains(base, tfs, seed_tfs):
        out = []
        for tf in tfs:
            out.append(dict(base, job="single", t_fail=tf, kind=None, qa_max=0.0, alpha_max=0.0))
            out += [dict(base, job="chain", t_fail=tf, kind=k, qa_max=HEAD_QA, seeds=seeds(k, seed_tfs(tf)), **FAST)
                    for k in es.PROGRAMS]
        return out

    cols = ["job", "case", "date", "inc_deg", "c3", "kick_deg", "t_fail", "kind", "qa_max", "alpha_max", "t_detect",
            "alpha_rate", "params", "orbit", "margin_after_TMI_ms", "margin_beyond_reserve_ms",
            "margin_beyond_allowance_ms", "max_alpha_deg", "max_qalpha_kPa_deg", "maxq_Pa", "t_maxq_s", "t_bo_s",
            "meco_h_m", "meco_vi_ms", "s2_ign_h_m", "s2_burn_s", "pitch_seco_deg", "dv_avail_ms", "tmi_dv_ms",
            "optimiser"]
    gkey = lambda s: (s["case"], float(s.get("t_fail", np.inf)), str(s.get("kind")), float(s.get("t_detect", 0.0)),
                      "none" if s.get("alpha_rate") in (None, "", "none") or pd.isna(s.get("alpha_rate"))
                      else float(s["alpha_rate"]))
    done, prev = set(), None
    if OVERNIGHT_CSV.exists():
        prev = pd.read_csv(OVERNIGHT_CSV, keep_default_na=False)
        done = {gkey(dict(r, kind=None if r["kind"] in ("turn", "nominal") else r["kind"],
                          t_fail=float(r["t_fail"]), t_detect=float(r["t_detect"] or 0.0)))
                for r in prev.to_dict("records")}
    t0, n = time.time(), 0

    def write(fh, rows):
        for r in rows:
            add_margins(r)
            if r["job"] == "nominal":
                r["kind"] = "nominal"
            r["kind"] = r["kind"] or "turn"
            r["qa_max"] = "none" if r.get("qa_max") is None else r.get("qa_max")
            r["params"] = "" if r.get("params") is None else " ".join(f"{v:.6g}" for v in r["params"])
            csv.writer(fh).writerow(["" if r.get(c) is None else r.get(c) for c in cols])
        fh.flush()

    new_file = not OVERNIGHT_CSV.exists()
    with open(OVERNIGHT_CSV, "a", encoding="utf-8", newline="") as fh, \
            mp.get_context("spawn").Pool(WORKERS, initializer=es.init_worker, initargs=(NB_S2,)) as pool:
        if new_file:
            csv.writer(fh).writerow(cols)
        nom_spec = dict(low, job="nominal", t_fail=np.inf, kind=None)
        if gkey(nom_spec) in done:
            low["kick_deg"] = float(prev[(prev.case == "May 16") & (prev.kind == "nominal")].kick_deg.iloc[0])
        else:
            (r,) = pool.apply(es.job_any, (nom_spec,))
            low["kick_deg"] = r["kick_deg"]
            write(fh, [r]); print(f"May 16 nominal: kick {r['kick_deg']:.3f} deg, {time.time() - t0:.0f} s", flush=True)
        specs = chains(apr6, DENSE_T_FAILS, neighbours) + chains(low, T_FAILS, lambda tf: [tf])
        specs += [dict(apr6, job="chain", t_fail=tf, kind=k, qa_max=HEAD_QA, t_detect=td, alpha_rate=ar,
                       seeds=seeds(k, [tf]), **FAST) for td, ar in CAUSAL for tf in T_FAILS for k in es.PROGRAMS]
        specs = [s for s in specs if gkey(s) not in done]
        print(f"overnight: {len(done)} groups already done, {len(specs)} to run on {WORKERS} workers", flush=True)
        for rows in pool.imap_unordered(es.job_any, specs):
            write(fh, rows); n += 1
            r = rows[-1]
            print(f"{n}/{len(specs)} {r['case']} T+{r['t_fail']:g} {r.get('kind') or 'turn'} delay {r.get('t_detect', 0)} "
                  f"rate {r.get('alpha_rate')}: {'orbit' if r['orbit'] else 'no orbit'}, {time.time() - t0:.0f} s",
                  flush=True)
    print(f"wrote {OVERNIGHT_CSV.relative_to(ROOT)} in {time.time() - t0:.0f} s")


LOOKUP_CSV = ROOT / "results" / "AE443_EngineOutSteered_lookup.csv"


def lookup():
    """Causal lookup-table test (results/AE443_EngineOutSteered_lookup.csv), Apr 6, headline setting: for each program, the headline optimum (best of the alpha caps HEAD_CAPS at q·alpha <= HEAD_QA) at the sweep failure times T_FAILS is the table; at each DENSE_T_FAILS time the parameters are interpolated linearly in failure time between the two neighbouring table entries and flown without re-optimising (job_fixed, alpha cap 20 deg). Compare with the re-optimised margins in AE443_EngineOutSteered_gapruns.csv (table "sweep"). Second test (table "dense"): the table is T_FAILS plus the DENSE_T_FAILS optima (gapruns, zero delay), flown at the midpoints between its entries; the reference there is the linear interpolation of the neighbouring optima's margins. A program with no table entry at a neighbour is skipped at that time."""
    from kairos import engine_out_tables as eot
    daily = pd.read_csv(ROOT / "results" / "AE443_LaunchPeriod_daily.csv").set_index("date")
    old = pd.read_csv(ROOT / "results" / "AE443_EngineOut_sweep.csv")
    kick = old[old.policy == "nominal"].set_index("case").kick_deg
    _, _, RAW = eot.load_runs(OUT_CSV, REFINED_CSV)
    apr6 = dict(case="Apr 6", date="2033-04-06", inc_deg=float(daily.loc["2033-04-06", "inc_deg"]),
                c3=float(daily.loc["2033-04-06", "C3_km2s2"]), kick_deg=float(kick["Apr 6"]))
    table = {}
    for k in es.PROGRAMS:
        for tf in T_FAILS:
            r = eot.best(RAW, "Apr 6", tf, eot.HEADLINE[0], eot.HEADLINE[1], kinds=(k,))
            if r is not None and np.isfinite(r.margin) and r.params:
                table[k, tf] = np.array([float(v) for v in r.params.split()])
    dense = dict(table)
    G = pd.read_csv(OVERNIGHT_CSV)
    G = G[(G.case == "Apr 6") & G.t_detect.isna() & G.alpha_rate.isna() & G.orbit & G.kind.isin(es.PROGRAMS)]
    for r in G.itertuples():
        dense[r.kind, float(r.t_fail)] = np.array([float(v) for v in r.params.split()])
    t_dense = sorted(set(T_FAILS) | set(DENSE_T_FAILS))

    def specs_for(name, tab, t_tab, t_test):
        out = []
        for tf in t_test:
            lo, hi = max(t for t in t_tab if t < tf), min(t for t in t_tab if t > tf)
            w = (tf - lo) / (hi - lo)
            out += [dict(apr6, job="fixed", table=name, t_fail=tf, kind=k, qa_max=HEAD_QA, alpha_max=eot.HEADLINE[1],
                         params=list((1 - w) * tab[k, lo] + w * tab[k, hi]), table_lo=lo, table_hi=hi)
                    for k in es.PROGRAMS if (k, lo) in tab and (k, hi) in tab]
        return out
    specs = specs_for("sweep", table, T_FAILS, DENSE_T_FAILS)
    specs += specs_for("dense", dense, t_dense, [(a + b) / 2 for a, b in zip(t_dense[:-1], t_dense[1:])])
    cols = ["job", "table", "case", "date", "inc_deg", "c3", "kick_deg", "t_fail", "kind", "qa_max", "alpha_max", "table_lo",
            "table_hi", "params", "orbit", "margin_after_TMI_ms", "margin_beyond_reserve_ms",
            "margin_beyond_allowance_ms", "max_alpha_deg", "max_qalpha_kPa_deg", "t_bo_s", "dv_avail_ms", "optimiser"]
    t0 = time.time()
    with mp.get_context("spawn").Pool(WORKERS, initializer=es.init_worker, initargs=(NB_S2,)) as pool:
        rows = pool.map(es.job_any, specs)
    with open(LOOKUP_CSV, "w", encoding="utf-8", newline="") as fh:
        csv.writer(fh).writerow(cols)
        for (r,) in rows:
            add_margins(r)
            r["params"] = " ".join(f"{v:.6g}" for v in r["params"])
            csv.writer(fh).writerow(["" if r.get(c) is None else r.get(c) for c in cols])
    print(f"wrote {LOOKUP_CSV.relative_to(ROOT)}: {len(rows)} flights in {time.time() - t0:.0f} s")


VARIANTS_CSV = ROOT / "results" / "AE443_EngineOutSteered_variants.csv"
VARIANTS = (dict(variant="qa100", qa_max=100.0, normal_force=False),
            dict(variant="normal_force", qa_max=HEAD_QA, normal_force=True))
VARIANT_EXTRA_T = {"qa100": (30.0, 35.0, 45.0, 50.0)}
LOFT_SEEDS = {"knots": [(20.0, 20.0, a) for a in (-10.0, 0.0, 10.0, 20.0)]}


def variants():
    """Model variants against the headline (q*alpha <= 200, alpha <= 20 deg), Apr 6, sweep failure times T_FAILS, every program, FAST settings seeded with the headline optima (results/AE443_EngineOutSteered_variants.csv): qa100 = q*alpha <= 100 kPa*deg; normal_force = cn_estimate normal force (lift + drag at alpha) in the stage-1 EOM. The nominal (alpha = 0) and the gravity turn are unchanged by either, so the losses compare directly. Resumes: (variant, t_fail, kind) groups with an orbit are kept; groups without one are re-run with seeds from the neighbouring failure times (headline and this variant)."""
    from kairos import engine_out_tables as eot
    daily = pd.read_csv(ROOT / "results" / "AE443_LaunchPeriod_daily.csv").set_index("date")
    old = pd.read_csv(ROOT / "results" / "AE443_EngineOut_sweep.csv")
    kick = old[old.policy == "nominal"].set_index("case").kick_deg
    _, _, RAW = eot.load_runs(OUT_CSV, REFINED_CSV)
    apr6 = dict(case="Apr 6", date="2033-04-06", inc_deg=float(daily.loc["2033-04-06", "inc_deg"]),
                c3=float(daily.loc["2033-04-06", "C3_km2s2"]), kick_deg=float(kick["Apr 6"]))
    prev = pd.read_csv(VARIANTS_CSV) if VARIANTS_CSV.exists() else None

    def seeds(v, k, tf):
        """Headline optima at tf and the neighbouring sweep times, plus this variant's optima already found at the neighbouring times (a variant run that found no orbit is re-run with these)."""
        ts = sorted(set(T_FAILS) | set(VARIANT_EXTRA_T.get(v, ())))
        i = ts.index(tf)
        near = ts[max(i - 1, 0):i + 2]
        out = [[float(x) for x in p.split()] for p in
               RAW[(RAW.case == "Apr 6") & RAW.t_fail.isin(near) & (RAW.kind == k) & (RAW.qa == "200")
                   & RAW.am.isin(HEAD_CAPS)].params if p]
        if prev is not None:
            q = prev[(prev.variant == v) & prev.t_fail.isin(near) & (prev.kind == k) & prev.orbit]
            out += [[float(x) for x in p.split()] for p in q.params]
        return out + [list(p) for p in LOFT_SEEDS.get(k, [])]
    cols = ["variant", "job", "case", "date", "inc_deg", "c3", "kick_deg", "t_fail", "kind", "qa_max", "alpha_max",
            "normal_force", "params", "orbit", "margin_after_TMI_ms", "margin_beyond_reserve_ms",
            "margin_beyond_allowance_ms", "max_alpha_deg", "max_qalpha_kPa_deg", "maxq_Pa", "t_maxq_s", "t_bo_s",
            "meco_h_m", "meco_vi_ms", "s2_ign_h_m", "s2_burn_s", "pitch_seco_deg", "dv_avail_ms", "tmi_dv_ms",
            "optimiser"]
    done = set() if prev is None else {(r.variant, float(r.t_fail), r.kind) for r in prev.itertuples() if r.orbit}
    if prev is not None and len(done) < len(prev):
        prev[prev.orbit].to_csv(VARIANTS_CSV, index=False)
    specs = [dict(apr6, **v, job="chain", t_fail=tf, kind=k, seeds=seeds(v["variant"], k, tf), **FAST)
             for v in VARIANTS for tf in sorted(set(T_FAILS) | set(VARIANT_EXTRA_T.get(v["variant"], ())))
             for k in es.PROGRAMS]
    specs = [s for s in specs if (s["variant"], s["t_fail"], s["kind"]) not in done]
    print(f"variants: {len(done)} groups already done, {len(specs)} to run on {WORKERS} workers", flush=True)
    t0, n = time.time(), 0
    new_file = not VARIANTS_CSV.exists()
    with open(VARIANTS_CSV, "a", encoding="utf-8", newline="") as fh, \
            mp.get_context("spawn").Pool(WORKERS, initializer=es.init_worker, initargs=(NB_S2,)) as pool:
        w = csv.writer(fh)
        if new_file:
            w.writerow(cols)
        for rows in pool.imap_unordered(es.job_any, specs):
            for r in rows:
                add_margins(r)
                r["params"] = " ".join(f"{v:.6g}" for v in r["params"])
                w.writerow(["" if r.get(c) is None else r.get(c) for c in cols])
            fh.flush(); n += 1
            r = rows[-1]
            print(f"{n}/{len(specs)} {r['variant']} T+{r['t_fail']:g} {r['kind']}: "
                  f"{'orbit' if r['orbit'] else 'no orbit'}, {time.time() - t0:.0f} s", flush=True)
    print(f"wrote {VARIANTS_CSV.relative_to(ROOT)} in {time.time() - t0:.0f} s")


if __name__ == "__main__":
    if "--checkpoint" in sys.argv:
        main()
    elif "--sweep" in sys.argv:
        sweep()
    elif "--refine" in sys.argv:
        refine()
    elif "--overnight" in sys.argv:
        overnight()
    elif "--lookup" in sys.argv:
        lookup()
    elif "--variants" in sys.argv:
        variants()
    else:
        print(__doc__)
