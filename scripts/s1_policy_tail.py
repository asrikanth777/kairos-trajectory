"""Tail probabilities for the stage-1 guidance policies (2026-12-12; docs/status_2026-12-12.md §9). Companion of
scripts/s1_policy_mc.py: its 800 samples cannot resolve P ~ 1e-3, and the velocity-indexed policy is not normal in
its tail, so the failure probability is computed semi-analytically from 1-D sweeps and checked against the MC.

Model (per policy, Apr 28):
    margin = g(t) - L(e) + b . u + eps
  t   stage-1 thrust fraction (the cliff input), g(t) from a 1-D sweep with every other input nominal;
  e   estimator error (policy est only), L(e) = g_est(0) - margin at t = 0 flying rate*(e) (1-D sweep);
  u   the other six inputs (isp1, isp2, thr2, cd, dry1, dry2), b fitted on the MC residual m - g(t) + L(e);
  eps normal residual of that fit.
  P(margin < threshold) = E_{t, e}[ Phi((threshold - g(t) + L(e) - b.mu_u) / s) ],  s^2 = sum b_k^2 sigma_k^2 + var(eps),
  integrated on a grid for any thrust 1-sigma and estimator 1-sigma (both zero-mean normal).
Validation: model mean / SD / P(margin < 200, 300 m/s) against the MC samples at the sampled sigmas.

Sweeps: rate table extended to +-9 % thrust (the MC table stopped at +-6 %: the 4.5-sigma sample 560 was clamped);
g(t) on -9..+9 % every 0.5 %; L(e) on -3..+3 % every 0.25 %. ~5 min on 8 workers.
Outputs: results/AE443_S1Policy_<Mon><dd>_table_ext.csv, _sweeps.csv, _tail.csv, _validation.csv;
results/figs/fig_s1_policy_tail_<Mon><dd>.png
Usage (repo root): python scripts/s1_policy_tail.py [--date 2033-04-28] [--reuse-sweeps]
"""
import argparse
import os
import sys
import multiprocessing as mp
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
import s1_policy_mc as pm                                   # noqa: E402
from kairos import dispersions as dp                         # noqa: E402
from kairos.mission import Mission                           # noqa: E402

import matplotlib                                            # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt                              # noqa: E402

RES, FIG = ROOT / "results", ROOT / "results" / "figs"
N_WORKERS = int(os.environ.get("KAIROS_WORKERS", 8))
T_SWEEP = np.round(np.arange(-0.09, 0.09 + 1e-9, 0.005), 4)
E_SWEEP = np.round(np.arange(-0.03, 0.03 + 1e-9, 0.0025), 4)
TABLE_EXT = np.round(np.r_[-0.09, -0.08, -0.07, 0.07, 0.08, 0.09], 4)
OTHERS = ["isp1", "isp2", "thr2", "cd", "dry1", "dry2"]
TARGET = 0.99865
ALLOW = float(Mission().loss_allow_ms)
SIG_THR_GRID = np.round(np.arange(0.25, 2.51, 0.05), 3)      # stage-1 thrust 1-sigma [%]
SIG_EST_LIST = [0.0, 0.1, 0.25, 0.5, 1.0]                     # estimator 1-sigma [%]

_TAB = {}


def init(inc, c3, vel_table, tab_x, tab_rate):
    pm.init(inc, c3, vel_table)
    _TAB.update(x=tab_x, rate=tab_rate)


def sweep_job(spec):
    kind, v = spec
    base, mis = pm._G["base"], pm._G["mis"]
    if kind == "g_vel":
        veh = base.scaled(thr1=1 + v)
        R = pm.eo.run(veh, pm._G["misv"], 1.0)
    elif kind == "g_est":
        veh = base.scaled(thr1=1 + v)
        R = pm.eo.run(veh, mis, float(np.interp(pm.sensed_fraction(veh, base, mis.t_kick_s), _TAB["x"], _TAB["rate"])))
    else:   # L_est: nominal vehicle, estimator error v
        R = pm.eo.run(base, mis, float(np.interp(v, _TAB["x"], _TAB["rate"])))
    return dict(kind=kind, x=v, margin_after_TMI_ms=pm.margin(R))


def run_sweeps(date, P):
    daily = pd.read_csv(RES / "AE443_LaunchPeriod_daily.csv").set_index("date")
    inc, c3 = float(daily.loc[date, "inc_deg"]), float(daily.loc[date, "C3_km2s2"])
    mis = Mission(inc_deg=inc)
    R0, rate0 = pm.eo.best_kick(pm.baseline_vehicle(), mis)
    vel_table = pm.stage1.theta_v_table(R0["H"])
    T = pd.read_csv(P["table"])
    missing = [x for x in TABLE_EXT if not np.isclose(T.thr1, x).any()]
    if missing:
        with mp.get_context("spawn").Pool(N_WORKERS, initializer=pm.init, initargs=(inc, c3, vel_table)) as pool:
            T = pd.concat([T, pd.DataFrame(pool.map(pm.table_job, missing))])
    T = T.sort_values("thr1").reset_index(drop=True)
    T.to_csv(P["table_ext"], index=False, float_format="%.5f")
    Tok = T.dropna()
    specs = [("g_vel", v) for v in T_SWEEP] + [("g_est", v) for v in T_SWEEP] + [("L_est", v) for v in E_SWEEP]
    with mp.get_context("spawn").Pool(N_WORKERS, initializer=init,
                                      initargs=(inc, c3, vel_table, Tok.thr1.to_numpy(), Tok.rate_deg_s.to_numpy())) as pool:
        S = pd.DataFrame(pool.map(sweep_job, specs))
    S.to_csv(P["sweeps"], index=False, float_format="%.5f")
    return T, S


def curve(S, kind):
    g = S[S.kind == kind].sort_values("x")
    x, m = g.x.to_numpy(), g.margin_after_TMI_ms.to_numpy()
    m = np.where(np.isfinite(m), m, -1e4)          # no orbit = deep failure
    return lambda v: np.interp(v, x, m, left=m[0], right=m[-1])


def fit_others(d, gfun, Lfun):
    """b, intercept and residual SD of (margin - g(t) + L(e)) on the other inputs (MC samples of one policy)."""
    m = d.margin_after_TMI_ms.to_numpy()
    e = (d.sigma_est_pct.fillna(0).to_numpy() / 100) * d.z_est.to_numpy()
    gt = gfun(d.thr1.to_numpy())
    r = m - gt + Lfun(e)
    # samples whose thrust lies in the sweep's no-orbit region (g interpolated toward the -1e4 placeholder) are left out
    # of the fit: they fail in the model anyway, and the placeholder would inflate the residual (Apr 6, sample 560)
    ok = np.isfinite(r) & (gt > -1000.0)
    A = np.column_stack([np.ones(ok.sum()), d.loc[ok, OTHERS].to_numpy()])
    c, *_ = np.linalg.lstsq(A, r[ok], rcond=None)
    return c[0], c[1:], float(np.std(r[ok] - A @ c, ddof=A.shape[1]))


def prob(gfun, Lfun, c0, b, s_eps, thr_ms, sig_thr, sig_est, n_t=801, n_e=201):
    """P(margin < thr_ms) for stage-1 thrust 1-sigma sig_thr and estimator 1-sigma sig_est (fractions)."""
    sig_u = np.array([dp.BOUNDS[k] / dp.K_SIGMA for k in OTHERS])
    s = np.sqrt(np.sum((b * sig_u) ** 2) + s_eps ** 2)
    t = np.linspace(-6 * sig_thr, 6 * sig_thr, n_t)
    wt = stats.norm.pdf(t, 0, sig_thr); wt /= wt.sum()
    if sig_est > 0:
        e = np.linspace(-6 * sig_est, 6 * sig_est, n_e)
        we = stats.norm.pdf(e, 0, sig_est); we /= we.sum()
    else:
        e, we = np.zeros(1), np.ones(1)
    mu = gfun(t)[:, None] - Lfun(e)[None, :] + c0
    return float(np.sum(wt[:, None] * we[None, :] * stats.norm.cdf((thr_ms - mu) / s)))


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default="2033-04-28")
    ap.add_argument("--reuse-sweeps", action="store_true")
    a = ap.parse_args(argv)
    case, tag = pm.case_of(a.date)
    P = pm.paths(a.date)
    if a.reuse_sweeps:
        S = pd.read_csv(P["sweeps"])
    else:
        _, S = run_sweeps(a.date, P)
    g_est, g_vel = curve(S, "g_est"), curve(S, "g_vel")
    Lraw = curve(S, "L_est")
    L0 = float(Lraw(0.0))
    L_est = lambda e: L0 - Lraw(e)                    # loss from the estimator error (>= 0 near 0)
    zero = lambda e: np.zeros_like(np.asarray(e, float))

    d = pd.read_csv(P["samples"])
    sig_thr0 = dp.BOUNDS["thr1"] / dp.K_SIGMA
    fits, val = {}, []
    for (pol, se), g in d.groupby(["policy", "sigma_est_pct"], dropna=False):
        gf, Lf = (g_vel, zero) if pol == "vel" else (g_est, L_est)
        c0, b, s_eps = fit_others(g, gf, Lf)
        key = "vel" if pol == "vel" else f"est {se:g}"
        fits[key] = (gf, Lf, c0, b, s_eps)
        m = g.margin_after_TMI_ms.to_numpy()
        sig_e = 0.0 if pol == "vel" else se / 100
        for thr in (200.0, 300.0, ALLOW):
            val.append(dict(policy=key, threshold_ms=thr, mc_fraction=float(np.mean(np.where(np.isfinite(m), m, -1e9) < thr)),
                            model_p=prob(gf, Lf, c0, b, s_eps, thr, sig_thr0, sig_e), n=len(m), resid_sd_ms=s_eps))
    V = pd.DataFrame(val)
    V.to_csv(P["validation"], index=False, float_format="%.6g")

    # P(C1), P(C2) vs stage-1 thrust sigma; est: estimator sigma list (fit of the sigma = 0 run, L(e) from the sweep)
    rows = []
    gf, Lf, c0, b, s_eps = fits["est 0"]
    for se in SIG_EST_LIST:
        for st in SIG_THR_GRID:
            for crit, thr in (("C1", 0.0), ("C2", ALLOW)):
                rows.append(dict(policy="est", sigma_est_pct=se, sigma_thr1_pct=st, criterion=crit,
                                 p_fail=prob(gf, Lf, c0, b, s_eps, thr, st / 100, se / 100)))
    gf, Lf, c0, b, s_eps = fits["vel"]
    for st in SIG_THR_GRID:
        for crit, thr in (("C1", 0.0), ("C2", ALLOW)):
            rows.append(dict(policy="vel", sigma_est_pct=np.nan, sigma_thr1_pct=st, criterion=crit,
                             p_fail=prob(gf, Lf, c0, b, s_eps, thr, st / 100, 0.0)))
    PT = P
    P = pd.DataFrame(rows)
    P.to_csv(PT["tail"], index=False, float_format="%.6g")

    # estimator sigma at which est meets the C2 target, at the sampled thrust sigma (5 %/3)
    se_grid = np.round(np.arange(0.0, 2.0001, 0.02), 3)
    p_se = [prob(*fits["est 0"][:2], *fits["est 0"][2:], ALLOW, sig_thr0, s / 100) for s in se_grid]
    from kairos.mc_stats import crossing
    se_cross = crossing(se_grid, p_se, 1 - TARGET)

    fig(P, case, FIG / f"fig_s1_policy_tail{tag}.png")
    pd.set_option("display.width", 220)
    print(V.to_string(index=False, float_format=lambda v: f"{v:.4g}"))
    at = P[np.isclose(P.sigma_thr1_pct, round(100 * sig_thr0, 2), atol=0.026) & (P.criterion == "C2")]
    print(at.to_string(index=False, float_format=lambda v: f"{v:.3g}"))
    print(f"est: estimator 1-sigma at which C2 meets the target (thrust 1-sigma {100 * sig_thr0:.3f} %): {se_cross}")
    for pol in ("vel",):
        q = P[(P.policy == pol) & (P.criterion == "C2")]
        print(pol, "C2 target crossing in thrust sigma [%]:", crossing(q.sigma_thr1_pct, q.p_fail, 1 - TARGET))
    for se in SIG_EST_LIST:
        q = P[(P.policy == "est") & (P.sigma_est_pct == se) & (P.criterion == "C2")]
        print(f"est {se}: C2 target crossing in thrust sigma [%]:", crossing(q.sigma_thr1_pct, q.p_fail, 1 - TARGET))


def fig(P, case, path):
    BLUE, ORANGE, GREEN, GREY, INK2 = "#257de0", "#f47230", "#2a9d5c", "#9a9a9a", "#666666"
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
                         "grid.color": "#e6e6e6", "savefig.dpi": 200, "savefig.bbox": "tight"})
    fig, ax = plt.subplots(figsize=(7.0, 3.8))
    sc = pd.read_csv(RES / "AE443_MC_sigma_scan.csv")
    f = sc[(sc.case == case) & (sc["mode"] == "fixed") & (sc.criterion == "C2")]
    if len(f):
        ax.plot(f.sigma_thr1_pct, np.clip(f.p_fail, 1e-8, None), color=ORANGE, marker="o", ms=3, label="open loop (stored MC, re-weighted)")
    for se, ls in ((0.0, "-"), (0.25, "--"), (0.5, "-."), (1.0, ":")):
        q = P[(P.policy == "est") & (P.sigma_est_pct == se) & (P.criterion == "C2")]
        ax.plot(q.sigma_thr1_pct, np.clip(q.p_fail, 1e-8, None), color=BLUE, ls=ls, label=f"(a) thrust-adaptive, estimator 1σ {se:g} %")
    q = P[(P.policy == "vel") & (P.criterion == "C2")]
    ax.plot(q.sigma_thr1_pct, np.clip(q.p_fail, 1e-8, None), color=GREEN, label="(c) velocity-indexed pitch-over")
    ax.axhline(1 - TARGET, color=INK2, lw=0.8, ls=(0, (3, 3)))
    ax.annotate("target 0.135 %", (2.5, 1 - TARGET), xytext=(0, 3), textcoords="offset points", fontsize=8, color=INK2, ha="right")
    ax.axvline(100 * dp.BOUNDS["thr1"] / dp.K_SIGMA, color=INK2, lw=0.8, ls=(0, (1, 2)))
    ax.set_yscale("log"); ax.set_ylim(1e-8, 1)
    ax.set_xlabel("Raptor 3 stage-1 thrust dispersion, 1σ [%]"); ax.set_ylabel("P(margin after TMI < 100 m/s)")
    ax.legend(loc="lower right", frameon=False, fontsize=7.5)
    ax.set_title(f"Stage-1 guidance policy vs thrust dispersion ({case}, C2)", loc="left", fontsize=10)
    fig.text(0.0, -0.06, "(a), (c): semi-analytic from 1-D sweeps + MC fit of the other inputs (validated against 800 samples). "
             "Other inputs at bound/3 (assumed).", fontsize=7.5, color=INK2)
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(path); plt.close(fig)


if __name__ == "__main__":
    main(sys.argv[1:])
