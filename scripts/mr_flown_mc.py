"""Flown Monte Carlo with the mixture-ratio / loading errors at the allocation (2026-12-13; docs/mr_loading_2026-12-13.md).

Confirms the semi-analytic scan of scripts/mr_loading_scan.py with flown trajectories, and enlarges the base sample
(2,500 per day; the zero-failure demonstration needs N >~ 2,200, docs/success_criteria_2026-12-12.md).

Per sample: the stored MC inputs (dispersions.sample, k = 3, FRESH draws, seed SEED) + policy (a) stage 1 (estimator
sigma 0.25 %, D6; the day's rate table results/AE443_S1Policy_<day>_table.csv, +-9 %) + the four O/F errors
(S1/S2 x engine/loading, independent normals, 1-sigma SIGMA_MR_PCT) booked as unusable mass (mr_loading_scan.unusable),
flown once. Also stored: the additive prediction (flown margin - g1(dU1) - g2(dU2) = base margin estimate).
Assumptions as mr_loading_scan (no PU, O/F error does not change Isp). Sensed acceleration at T+10 s is unchanged by
the O/F errors (unusable mass leaves liftoff mass unchanged).

Outputs: results/AE443_MRFlown_<day>_samples.csv, AE443_MRFlown_summary.csv, AE443_MRFlown_variance.csv
(variance breakdown; --shares-only reruns just that).
Usage (repo root): KAIROS_WORKERS=4 python scripts/mr_flown_mc.py [--days Apr06,Apr26] [--n 2500] [--sigma-mr 0.17]
"""
import argparse
import os
import sys
import time
import multiprocessing as mp
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from kairos import engine_out as eo, dispersions as dp, mc_stats as ms   # noqa: E402
from kairos.mission import Mission                                    # noqa: E402
from kairos.vehicle import baseline_vehicle                           # noqa: E402
from kairos.tmi import fb_loss                                        # noqa: E402
import mr_loading_scan as mrs                                         # noqa: E402
from s1_policy_mc import sensed_fraction                              # noqa: E402

RES = ROOT / "results"
N_WORKERS = int(os.environ.get("KAIROS_WORKERS", 4))
SEED, SEED_EST, SEED_MR = 20261215, 20261216, 20261217
SIGMA_EST = 0.25
TARGET = 0.99865
DATE = {"Apr06": "2033-04-06", "Apr26": "2033-04-26"}
CASE = {"Apr06": "Apr 6", "Apr26": "Apr 26"}
_G = {}


def init(date):
    eo.init_worker()
    d = pd.read_csv(RES / "AE443_LaunchPeriod_daily.csv").set_index("date").loc[date]
    _G.update(mis=Mission(inc_deg=float(d.inc_deg)), c3=float(d.C3_km2s2), base=baseline_vehicle())


def job(spec):
    out = []
    base, mis, c3 = _G["base"], _G["mis"], _G["c3"]
    for row in spec["rows"]:
        veh = dp.perturb(base, {k: row[k] for k in dp.BOUNDS})
        x_est = sensed_fraction(veh, base, mis.t_kick_s) + SIGMA_EST / 100 * row["z_est"]
        rate = float(np.interp(x_est, spec["tab_x"], spec["tab_rate"]))
        v = veh.with_unusable(s1_kg=row["dU1_kg"], s2_kg=row["dU2_kg"])
        R = eo.run(v, mis, rate)
        m = np.nan if R is None else float(R["dv_avail"] - eo.ascent.tmi_dv(R["r_t"], c3, mis.earth.mu) - fb_loss(c3))
        out.append(dict(row, x_est=x_est, rate_deg_s=rate, margin_after_TMI_ms=m))
    return out


def run_day(tag, n, sig_mr, pool_size):
    case, date = CASE[tag], DATE[tag]
    T = pd.read_csv(RES / f"AE443_S1Policy_{tag}_table.csv").dropna()
    S = dp.sample(n, k_sigma=dp.K_SIGMA, seed=SEED)
    z = np.random.default_rng(SEED_EST).normal(0, 1, n)
    rng = np.random.default_rng(SEED_MR)
    E = {k: rng.normal(0, sig_mr / 100, n) for k in ("eng1", "load1", "eng2", "load2")}
    dU1, dU2 = mrs.unusable(1, E["eng1"], E["load1"]), mrs.unusable(2, E["eng2"], E["load2"])
    rows = [dict(case=case, i=i, **{c: float(S.at[i, c]) for c in S.columns}, z_est=float(z[i]),
                 **{f"e_{k}": float(E[k][i]) for k in E}, dU1_kg=float(dU1[i]), dU2_kg=float(dU2[i]))
            for i in range(n)]
    specs = [dict(rows=rows[j:j + 20], tab_x=T.thr1.to_numpy(), tab_rate=T.rate_deg_s.to_numpy())
             for j in range(0, n, 20)]
    t0 = time.time()
    out = []
    with mp.get_context("spawn").Pool(pool_size, initializer=init, initargs=(date,)) as pool:
        for k, chunk in enumerate(pool.imap_unordered(job, specs), 1):
            out += chunk
            if k % 10 == 0:
                print(f"  {tag}: {len(out)}/{n} ({time.time() - t0:.0f} s)", flush=True)
    df = pd.DataFrame(out).sort_values("i")
    G = mrs.load_curves()
    df["mr_penalty_ms"] = G[(case, 1)](df.dU1_kg) + G[(case, 2)](df.dU2_kg)
    df["margin_base_est_ms"] = df.margin_after_TMI_ms - df.mr_penalty_ms
    df.to_csv(RES / f"AE443_MRFlown_{tag}_samples.csv", index=False, float_format="%.5f")
    return df


def summarize(df, sig_mr):
    allow = float(Mission().loss_allow_ms)
    case = df.case.iloc[0]
    m = df.margin_after_TMI_ms.to_numpy()
    mm = np.where(np.isfinite(m), m, -np.inf)
    n = len(m)
    # scan prediction on THIS run's own base estimate (additive model) and on the stored 800-sample base
    pen = np.sort(df.mr_penalty_ms.to_numpy())
    base = df.margin_base_est_ms.to_numpy()
    r = dict(case=case, n=n, sigma_mr_pct=sig_mr, mean_ms=float(np.nanmean(m)), sd_ms=float(np.nanstd(m, ddof=1)),
             min_ms=float(np.nanmin(m)), no_orbit=int((~np.isfinite(m)).sum()))
    for c, thr in (("C1", 0.0), ("C2", allow)):
        k = int((mm < thr).sum())
        r[f"{c}_failures"], r[f"{c}_p"], r[f"{c}_upper95"] = k, k / n, ms.upper_bound(k, n)
    big = np.sort(mrs.penalty(mrs.load_curves(), case,
                              {kk: sig_mr / 100 * np.random.default_rng(mrs.SEED_PEN + j).normal(0, 1, mrs.N_PEN)
                               for j, kk in enumerate(("eng1", "load1", "eng2", "load2"))}))
    r["C2_p_scan_ownbase"] = float(mrs.surv(base[np.isfinite(base)], big, allow).mean())
    stored = mrs.base_samples(case).margin_after_TMI_ms.to_numpy()
    r["C2_p_scan_storedbase"] = float(mrs.surv(stored, big, allow).mean())
    r["C2_expected_failures_scan"] = r["C2_p_scan_storedbase"] * n
    r["target_p"] = 1 - TARGET
    return r


def shares(tags):
    """Variance breakdown of the flown margin after TMI (policy (a), MR errors in), per day: linear fit on the MC
    inputs, the estimator error and the two stage MR penalties (g_s(dU_s), which carries the one-sided O/F shape).
    Output results/AE443_MRFlown_variance.csv."""
    rows = []
    for tag in tags:
        df = pd.read_csv(RES / f"AE443_MRFlown_{tag}_samples.csv")
        df = df[np.isfinite(df.margin_after_TMI_ms)]
        G = mrs.load_curves()
        case = df.case.iloc[0]
        df["pen1"], df["pen2"] = G[(case, 1)](df.dU1_kg), G[(case, 2)](df.dU2_kg)
        cols = list(dp.BOUNDS) + ["z_est", "pen1", "pen2"]
        b, sh, r2 = ms.variance_shares(df[cols].to_numpy(), df.margin_after_TMI_ms.to_numpy())
        for c, bb, ss in zip(cols, b, sh):
            rows.append(dict(case=case, input=c, coef=bb, share=ss, r2=r2, sd_margin_ms=float(df.margin_after_TMI_ms.std())))
    V = pd.DataFrame(rows)
    V.to_csv(RES / "AE443_MRFlown_variance.csv", index=False, float_format="%.5g")
    print(V.pivot(index="input", columns="case", values="share").sort_values(V.case.iloc[0], ascending=False)
          .to_string(float_format=lambda v: f"{v:.3f}"))
    print(V.groupby("case")[["r2", "sd_margin_ms"]].first().to_string())


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", default="Apr06,Apr26")
    ap.add_argument("--n", type=int, default=2500)
    ap.add_argument("--sigma-mr", type=float, default=0.17, help="1-sigma of each of the four O/F errors [%]")
    ap.add_argument("--shares-only", action="store_true", help="only the variance breakdown of existing sample files")
    a = ap.parse_args(argv)
    if a.shares_only:
        return shares(a.days.split(","))
    t0 = time.time()
    rows = []
    for tag in a.days.split(","):
        print(f"{tag}: {a.n} samples, sigma_MR {a.sigma_mr} %, {N_WORKERS} workers", flush=True)
        df = run_day(tag, a.n, a.sigma_mr, N_WORKERS)
        rows.append(summarize(df, a.sigma_mr))
        print(pd.Series(rows[-1]).to_string(), flush=True)
    pd.DataFrame(rows).to_csv(RES / "AE443_MRFlown_summary.csv", index=False, float_format="%.6g")
    print(f"done in {time.time() - t0:.0f} s")
    shares(a.days.split(","))


if __name__ == "__main__":
    main(sys.argv[1:])
