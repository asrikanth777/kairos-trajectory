"""Stage-1 guidance policy Monte Carlo (2026-12-12; docs/status_2026-12-12.md §9). Closes the fixed / reopt bracket
of scripts/dispersions_mc.py with two realistic stage-1 policies, one launch day per run (--date; default Apr 28).

Adopted 2026-12-12 (Adi, docs/status_2026-12-12.md §9 decision 5): policy (a) is the modelled stage-1 policy for the
probabilistic results, (c) the sensor-free fallback, open loop the bounding case.

Policies (stage 2 re-solves its guidance in every case, as in dispersions_mc):
  est_<s>  (a) thrust-adaptive rate: at the end of the vertical rise (Mission.t_kick_s) the vehicle knows its sensed
           acceleration; it reads it as a stage-1 thrust fraction x_meas = (T/m)_actual / (T/m)_nominal - 1 plus an
           estimator error N(0, s), and flies the pitch-over rate of a table rate*(x) (rate re-optimised on vehicles
           that differ from nominal in stage-1 thrust only). s = estimator 1-sigma [% of thrust].
  vel      (c) velocity-indexed pitch-over: theta read from air-relative speed (steering.PitchOver.theta_of_v), the
           table taken from the nominal Apr 28 flight at the nominal rate. No estimator.

Inputs: the first N rows of the stored MC's draws (dispersions.sample(2000, k = 3, seed 20261113)), so each sample
is paired with its open-loop (fixed) result in results/AE443_DispersionsPO_samples.csv. The stored reopt run drew its
own 200 samples (dispersions.sample(200, ...): only the first column matches), so it is a reference, not a pair. Estimator errors from a separate
stream (common z for every s).

Assumptions: sensed acceleration = thrust / mass (drag and the throttle are nil before T+10 s; mass from the stage's
own thrust and exhaust velocity, so stage-1 Isp, dry mass and stage-2 dry mass all enter x_meas); the estimator error
is zero-mean normal, independent of the inputs; the rate table knows thrust only (no mass, Isp or C_D knowledge);
rate applied from the start of the pitch-over (no transient).

Outputs: results/AE443_S1Policy_<Mon><dd>_samples.csv, _table.csv, _summary.csv (e.g. _Apr28_). ~8-10 min on 12
workers (KAIROS_WORKERS). Rate table: +-9 % thrust (the first Apr 28 run used +-6 %; extended in s1_policy_tail.py).
Usage (repo root): python scripts/s1_policy_mc.py [--date 2033-04-28] [--n 800] [--sigmas 0,0.25,0.5]
"""
import argparse
import os
import sys
import time
import multiprocessing as mp
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from kairos import engine_out as eo, dispersions as dp, stage1, mc_stats as ms   # noqa: E402
from kairos.mission import Mission                                            # noqa: E402
from kairos.vehicle import baseline_vehicle                                   # noqa: E402
from kairos.tmi import fb_loss                                                # noqa: E402

N_WORKERS = int(os.environ.get("KAIROS_WORKERS", 8))
SEED, SEED_EST = 20261113, 20261212
N_STORED = 2000                                         # size of the stored fixed run (same draws)
THR_GRID = np.round(np.arange(-0.09, 0.09 + 1e-9, 0.01), 4)   # rate table: stage-1 thrust fractions (3 sigma = 5 %)


def case_of(date):
    """('Apr 28', '_Apr28') for '2033-04-28'."""
    d = pd.Timestamp(date)
    return f"{d:%b} {d.day}", f"_{d:%b%d}"


def paths(date):
    tag = case_of(date)[1]
    return {k: RES / f"AE443_S1Policy{tag}_{k}.csv" for k in ("samples", "table", "summary", "table_ext", "sweeps",
                                                              "tail", "validation")}
RATE_GRID = np.round(np.arange(0.30, 2.50 + 1e-9, 0.05), 3)
RES = ROOT / "results"
TARGET = 0.99865

_G = {}


def init(inc, c3, vel_table):
    eo.init_worker()
    mis = Mission(inc_deg=inc)
    _G.update(inc=inc, c3=c3, mis=mis, misv=replace(mis, pitchover=replace(mis.pitchover, theta_of_v=vel_table)),
              base=baseline_vehicle())


def margin(R):
    if R is None:
        return np.nan
    mis = _G["mis"]
    return float(R["dv_avail"] - eo.ascent.tmi_dv(R["r_t"], _G["c3"], mis.earth.mu) - fb_loss(_G["c3"]))


def table_job(x):
    R, rate = eo.best_kick(_G["base"].scaled(thr1=1 + x), _G["mis"], grid=RATE_GRID)
    return dict(thr1=x, rate_deg_s=np.nan if rate is None else float(rate), margin_after_TMI_ms=margin(R))


def sensed_fraction(veh, base, t_s):
    """(T/m)(t_s) of veh over that of base, minus 1: what an accelerometer reads as a thrust fraction."""
    def acc(v):
        T, c = v.s1.engine.thrust_N, v.s1.engine.c_ms
        return T / (v.m0_1 - T * t_s / c)
    return acc(veh) / acc(base) - 1.0


def mc_job(spec):
    out = []
    base, mis = _G["base"], _G["mis"]
    for row in spec["rows"]:
        s = {k: row[k] for k in dp.BOUNDS}
        veh = dp.perturb(base, s)
        if spec["policy"] == "vel":
            R, rate, x_est = eo.run(veh, _G["misv"], spec["rate0"]), spec["rate0"], np.nan
        else:
            x_est = sensed_fraction(veh, base, mis.t_kick_s) + spec["sigma"] / 100 * row["z_est"]
            rate = float(np.interp(x_est, spec["tab_x"], spec["tab_rate"]))
            R = eo.run(veh, mis, rate)
        out.append(dict(case=spec["case"], policy=spec["policy"], sigma_est_pct=spec["sigma"], i=row["i"], **s,
                        z_est=row["z_est"], x_est=x_est, rate_deg_s=rate, margin_after_TMI_ms=margin(R)))
    return out


def summarize(df, allow):
    rows = []
    for (pol, sig), g in df.groupby(["policy", "sigma_est_pct"], sort=False, dropna=False):
        m = g.margin_after_TMI_ms.to_numpy()
        mm = np.where(np.isfinite(m), m, -np.inf)
        r = dict(policy=pol, sigma_est_pct=sig, n=len(g), mean_ms=float(np.nanmean(m)), sd_ms=float(np.nanstd(m, ddof=1)))
        for c, f in (("C0", ~np.isfinite(m)), ("C1", mm < 0), ("C2", mm < allow)):
            k = int(f.sum())
            r[f"{c}_failures"], r[f"{c}_upper95"] = k, ms.upper_bound(k, len(g))
        fin = m[np.isfinite(m)]
        r["C2_p_normal_fit"] = float(ms.stats.norm.cdf((allow - fin.mean()) / fin.std(ddof=1))) if r["C0_failures"] == 0 else np.nan
        r["C2_meets_target_at_95"] = r["C2_upper95"] <= 1 - TARGET
        rows.append(r)
    return pd.DataFrame(rows)


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default="2033-04-28")
    ap.add_argument("--n", type=int, default=800)
    ap.add_argument("--sigmas", default="0,0.25,0.5", help="estimator 1-sigma values [% of thrust]")
    ap.add_argument("--no-vel", action="store_true")
    ap.add_argument("--reuse-table", action="store_true", help="read the day's existing table file (same vehicle)")
    a = ap.parse_args(argv)
    sigmas = [float(x) for x in a.sigmas.split(",")]
    CASE, DATE, P = *case_of(a.date)[:1], a.date, paths(a.date)
    t0 = time.time()

    daily = pd.read_csv(RES / "AE443_LaunchPeriod_daily.csv").set_index("date")
    inc, c3 = float(daily.loc[DATE, "inc_deg"]), float(daily.loc[DATE, "C3_km2s2"])
    mis = Mission(inc_deg=inc)
    R0, rate0 = eo.best_kick(baseline_vehicle(), mis)
    vel_table = stage1.theta_v_table(R0["H"]) if "H" in R0 else stage1.theta_v_table(stage1.fly(baseline_vehicle(), mis, rate0))
    print(f"{CASE}: inc {inc:.4f} deg, C3 {c3:.4f}, nominal rate {rate0:.4f} deg/s", flush=True)

    with mp.get_context("spawn").Pool(N_WORKERS, initializer=init, initargs=(inc, c3, vel_table)) as pool:
        if a.reuse_table:
            T = pd.read_csv(P["table"])
        else:
            T = pd.DataFrame(pool.map(table_job, THR_GRID))
            T.to_csv(P["table"], index=False, float_format="%.5f")
        print(T.to_string(index=False), f"\ntable in {time.time() - t0:.0f} s", flush=True)
        Tok = T.dropna()
        tab_x, tab_rate = Tok.thr1.to_numpy(), Tok.rate_deg_s.to_numpy()

        S = dp.sample(N_STORED, k_sigma=dp.K_SIGMA, seed=SEED).iloc[:a.n]
        z = np.random.default_rng(SEED_EST).normal(0.0, 1.0, a.n)
        rows = [dict(i=i, z_est=float(z[i]), **{c: float(S.at[i, c]) for c in S.columns}) for i in range(a.n)]
        specs = []
        pols = [("est", s) for s in sigmas] + ([] if a.no_vel else [("vel", np.nan)])
        for pol, sig in pols:
            name = pol if pol == "vel" else "est"
            for j in range(0, a.n, 25):
                specs.append(dict(case=CASE, policy=name, sigma=sig, rows=rows[j:j + 25], rate0=float(rate0),
                                  tab_x=tab_x, tab_rate=tab_rate))
        out = [r for chunk in pool.imap_unordered(mc_job, specs) for r in chunk]
    df = pd.DataFrame(out).sort_values(["policy", "sigma_est_pct", "i"])
    df.to_csv(P["samples"], index=False, float_format="%.5f")

    allow = float(Mission().loss_allow_ms)
    summ = summarize(df, allow)
    # paired reference: the stored fixed / reopt results on the same draws (reopt has only its first 200)
    st = pd.read_csv(RES / "AE443_DispersionsPO_samples.csv")
    st = st[(st.case == CASE) & (st.k_sigma == dp.K_SIGMA) & (st.i < a.n)].rename(columns={"mode": "policy"})
    st["sigma_est_pct"] = np.nan
    ref = summarize(st[["policy", "sigma_est_pct", "margin_after_TMI_ms"]], allow)
    if len(ref):
        ref["policy"] = ref.policy.map({"fixed": "fixed (stored, paired)", "reopt": "reopt (stored, own draws)"})
    summ = pd.concat([summ, ref], ignore_index=True)
    summ.to_csv(P["summary"], index=False, float_format="%.6g")
    pd.set_option("display.width", 220)
    print(summ.to_string(index=False, float_format=lambda v: f"{v:.4g}"))
    print(f"wrote {P['samples'].name} ({len(df)} rows) in {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main(sys.argv[1:])
