"""Probabilistic read-out of the EXISTING dispersion Monte Carlo (no new trajectories; CDR baseline frozen, Adi
2026-12-12). Reads results/AE443_DispersionsPO_samples.csv (rerun 2026-12-12 on the final vehicle: 12-10 budget
with the 472.2 kg fairing flown; pitch-over, k = 3).

Success criteria (docs/success_criteria_2026-12-12.md): C0 reach orbit; C1 mission success = margin after TMI >= 0;
C2 design compliance = margin after TMI >= 100 m/s allowance. No-orbit samples fail C1 and C2. Target 99.865 % per day
(provisional).

1. Probabilities per day / policy with exact (Clopper-Pearson) bounds.
2. Stage-1 thrust sigma scan: samples re-weighted from sigma_thr1 = 5 %/3 to other sigmas (importance sampling,
   kairos.mc_stats); joint k scan (all bounds read as k sigma). Effective sample size and bootstrap interval reported.
3. Drivers: reopt margin variance shares (linear fit); fixed-policy C2 failure logistic fit (thr1 and thr1^2 terms,
   to test a two-sided cliff).
4. Mass growth allowance (MGA) as a mean shift on the reopt samples, using per-kg partials fitted on the same samples.
   Not done for the fixed policy: the cliff is non-linear and a 1.8-2.7 sigma mean shift leaves too few effective
   samples (reported).

Assumptions: inputs independent normals as sampled; Apr 28 stands in for the worst day Apr 26 (nominal margin after TMI 444 vs
444 m/s, AE443_LaunchPeriod_daily.csv, 472.2 kg basis); MGA from the 12-10 budget (Mass Summary rows 50-59): stage 1 977.93 kg, stage 2 350.67 kg carried to TMI +
15.75 kg fairing growth (9 % of 175 kg, jettisoned), alternative with the Archimedes in category E1 (+198.9 kg on
stage 2; hand calculation from the sheet's categories, docs: MGA discussion 2026-12-12).

Outputs: results/AE443_MC_probabilities.csv, _sigma_scan.csv, _kscan.csv, _drivers.csv, _mga.csv, _summary.json;
results/figs/fig_mc_{1_margin_cdf,2_sigma_scan,3_outcome_map}.png
Usage (repo root): python scripts/mc_postprocess.py
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import matplotlib                                     # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt                       # noqa: E402

from kairos import dispersions, mc_stats as ms        # noqa: E402
from kairos.mission import Mission                    # noqa: E402
from kairos.sizing import B_FAIRING_KG                # noqa: E402
from kairos.vehicle import baseline_vehicle           # noqa: E402

RES, FIG = ROOT / "results", ROOT / "results" / "figs"
INPUTS = list(dispersions.BOUNDS)
ALLOW, SIG3 = Mission().loss_allow_ms, Mission().disp_3sigma_ms
TARGET = 0.99865
WORST_PROXY = "Apr 28"
MGA_CASES = {  # (stage-1 dry kg, stage-2 kg carried through TMI, fairing kg)
    "MGA as booked (12-10 sheet)": (977.93, 350.67, 15.75),
    "MGA, Archimedes in E1": (977.93, 350.67 + 198.9, 15.75),
    # fairing-MGA variants (decision open: the flown fairing, 472.2 kg, is final)
    "MGA booked, no fairing MGA (472.2 kg final)": (977.93, 350.67, 0.0),
    f"MGA booked, fairing MGA 9 % of {B_FAIRING_KG:.1f} kg": (977.93, 350.67, 0.09 * B_FAIRING_KG),
}
SIG_GRID_PCT = np.unique(np.round(np.r_[np.arange(0.25, 2.51, 0.25), np.arange(0.30, 0.801, 0.05)], 2))

BLUE, ORANGE, GREY, INK, INK2, GRID = "#257de0", "#f47230", "#9a9a9a", "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.size": 9, "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2,
                     "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
                     "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True, "lines.linewidth": 2,
                     "savefig.dpi": 200, "savefig.bbox": "tight", "figure.facecolor": "white"})


def outcomes(g):
    m = g.margin_after_TMI_ms.to_numpy()
    no = ~np.isfinite(m)
    mm = np.where(no, -np.inf, m)
    return dict(C0=no, C1=mm < 0.0, C2=mm < ALLOW)


def table_probabilities(d):
    rows = []
    for (case, mode), g in d.groupby(["case", "mode"], sort=False):
        o, n = outcomes(g), len(g)
        m = g.margin_after_TMI_ms
        for c, f in o.items():
            k = int(f.sum())
            lo, hi = ms.clopper_pearson(k, n)
            rows.append(dict(case=case, mode=mode, n=n, criterion=c, failures=k, p_fail=k / n, ci95_lo=lo, ci95_hi=hi,
                             upper95_one_sided=ms.upper_bound(k, n), meets_target_at_95=ms.upper_bound(k, n) <= 1 - TARGET,
                             mean_ms=float(m.mean()), sd_ms=float(m.std(ddof=1))))
    return pd.DataFrame(rows)


def sigma_scan(d, sig_grid_pct):
    s0 = dispersions.BOUNDS["thr1"] / dispersions.K_SIGMA
    rows = []
    for (case, mode), g in d.groupby(["case", "mode"], sort=False):
        o = outcomes(g)
        for sp in sig_grid_pct:
            w = ms.normal_weights(g.thr1, s0, sp / 100)
            for c in ("C1", "C2"):
                p, ess = ms.weighted_prob(o[c], w)
                lo, hi = ms.bootstrap_ci(o[c], w, n_boot=1000, seed=int(sp * 100))
                rows.append(dict(case=case, mode=mode, sigma_thr1_pct=sp, criterion=c, p_fail=p, boot90_lo=lo,
                                 boot90_hi=hi, ess=ess, n=len(g)))
    return pd.DataFrame(rows)


def crossings(d):
    """Open-loop: stage-1 thrust 1-sigma at which P(fail) reaches the target, with a bootstrap 90 % interval."""
    s0 = dispersions.BOUNDS["thr1"] / dispersions.K_SIGMA
    grid = np.arange(0.20, 1.001, 0.01) / 100
    rows = []
    for case, g in d[d["mode"] == "fixed"].groupby("case", sort=False):
        o = outcomes(g)
        for c in ("C1", "C2"):
            est, lo, hi, frac = ms.sigma_crossing(o[c], g.thr1, s0, grid, 1 - TARGET, n_boot=2000, seed=7)
            rows.append(dict(case=case, mode="fixed", criterion=c, sigma_pct=100 * est, boot90_lo_pct=100 * lo,
                             boot90_hi_pct=100 * hi, boot_frac_crossed=frac, n=len(g)))
    return pd.DataFrame(rows)


def k_scan(d, ks):
    rows = []
    for (case, mode), g in d.groupby(["case", "mode"], sort=False):
        o = outcomes(g)
        for k in ks:
            w = np.ones(len(g))
            for x in INPUTS:
                b = dispersions.BOUNDS[x]
                w *= ms.normal_weights(g[x], b / dispersions.K_SIGMA, b / k)
            for c in ("C1", "C2"):
                p, ess = ms.weighted_prob(o[c], w)
                rows.append(dict(case=case, mode=mode, k_bound_as_k_sigma=k, criterion=c, p_fail=p, ess=ess, n=len(g)))
    return pd.DataFrame(rows)


def drivers(d, bases):
    rows = []
    for (case, mode), g in d.groupby(["case", "mode"], sort=False):
        X = g[INPUTS].to_numpy()
        if mode == "reopt":
            b, share, r2 = ms.variance_shares(X, g.margin_after_TMI_ms.to_numpy())
            for x, bi, si in zip(INPUTS, b, share):
                per_kg = bi / bases[x] if x in bases else np.nan
                rows.append(dict(case=case, mode=mode, input=x, kind="margin per unit fraction [m/s]", value=bi,
                                 share_of_variance=si, per_kg_ms=per_kg, r2=r2))
        else:
            f = outcomes(g)["C2"]
            Z = (X - X.mean(0)) / X.std(0)
            t1 = Z[:, INPUTS.index("thr1")]
            c0, c = ms.logistic_fit(np.column_stack([Z, t1 ** 2]), f)
            for name, ci in zip(INPUTS + ["thr1^2"], c):
                rows.append(dict(case=case, mode=mode, input=name, kind="logistic coef per 1 SD (C2 failure)", value=ci,
                                 share_of_variance=np.nan, per_kg_ms=np.nan, r2=np.nan))
            hi_thr = f & (g.thr1.to_numpy() > 0.02)
            rows.append(dict(case=case, mode=mode, input="C2 failures with thr1 > +2 %", kind="count", value=int(hi_thr.sum()),
                             share_of_variance=np.nan, per_kg_ms=np.nan, r2=np.nan))
    return pd.DataFrame(rows)


HEAD = []


def mga(d, D, bases, fair_ms_per_kg):
    rows = []
    for case, g in d[d["mode"] == "reopt"].groupby("case", sort=False):
        Dr = D[(D.case == case) & (D["mode"] == "reopt")].set_index("input")
        b1, b2 = Dr.loc["dry1", "per_kg_ms"], Dr.loc["dry2", "per_kg_ms"]
        m0 = g.margin_after_TMI_ms.to_numpy()
        for name, (s1, s2, fr) in {"none (as flown)": (0.0, 0.0, 0.0), **MGA_CASES}.items():
            shift = b1 * s1 + b2 * s2 + fair_ms_per_kg * fr
            m = m0 + shift
            mu, sd = m.mean(), m.std(ddof=1)
            r = dict(case=case, scenario=name, s1_kg=s1, s2_kg=s2, fairing_kg=fr, shift_ms=shift, mean_ms=mu, sd_ms=sd,
                     p00135_empirical_ms=float(np.percentile(m, 0.135)))
            for c, thr in (("C1", 0.0), ("C2", ALLOW)):
                k = int((m < thr).sum())
                r[f"{c}_failures"] = k
                r[f"{c}_upper95"] = ms.upper_bound(k, len(m))
                r[f"{c}_p_normal_fit"] = float(ms.stats.norm.cdf((thr - mu) / sd))
            rows.append(r)
        # affordable MGA: mean margin that still meets the target with this SD (normal tail, as fitted above)
        mu0, sd0 = m0.mean(), m0.std(ddof=1)
        booked = b1 * MGA_CASES["MGA as booked (12-10 sheet)"][0] + b2 * MGA_CASES["MGA as booked (12-10 sheet)"][1] \
            + fair_ms_per_kg * MGA_CASES["MGA as booked (12-10 sheet)"][2]
        for c, thr in (("C1", 0.0), ("C2", ALLOW)):
            req = ms.required_mean(thr, sd0, 1 - TARGET)
            head = mu0 - req
            HEAD.append(dict(case=case, criterion=c, mean_as_flown_ms=mu0, sd_ms=sd0, required_mean_ms=req,
                             headroom_ms=head, booked_mga_shift_ms=booked, booked_fraction_affordable=head / -booked,
                             s2_only_kg=head / -b2, s1_only_kg=head / -b1))
        # why the fixed policy is not shifted: effective samples left by a mean shift of that size
    ess = {}
    g = d[(d["mode"] == "fixed") & (d.case == WORST_PROXY)]
    for x, kg in (("dry1", MGA_CASES["MGA as booked (12-10 sheet)"][0]), ("dry2", MGA_CASES["MGA as booked (12-10 sheet)"][1])):
        s0 = dispersions.BOUNDS[x] / dispersions.K_SIGMA
        w = ms.normal_weights(g[x], s0, s0, mu_new=kg / bases[x])
        ess[x] = dict(shift_in_sigma=kg / bases[x] / s0, ess=ms.weighted_prob(np.zeros(len(g), bool), w)[1], n=len(g))
    return pd.DataFrame(rows), ess, pd.DataFrame(HEAD)


def fig_cdf(d, path):
    fig, ax = plt.subplots(figsize=(7.0, 3.6))
    for mode, col, lab in (("reopt", BLUE, "Re-optimised\nrate (n = 200)"), ("fixed", ORANGE, "Open-loop\nrate (n = 2,000)")):
        g = d[(d.case == WORST_PROXY) & (d["mode"] == mode)]
        m = np.sort(np.where(np.isfinite(g.margin_after_TMI_ms), g.margin_after_TMI_ms, -np.inf))
        y = np.arange(1, len(m) + 1) / len(m)
        ok = np.isfinite(m)
        ax.step(m[ok], y[ok], where="post", color=col, label=lab)
        no = (~ok).mean()
        if no > 0:
            ax.annotate(f"{100 * no:.1f} % reach no orbit (open loop)", (-390, no), xytext=(0, 4), textcoords="offset points",
                        fontsize=8, color=INK2, va="bottom")
    for x, lab in ((0, "C1: margin 0"), (ALLOW, "C2: 100 m/s allowance"), (ALLOW + SIG3, f"allowance + 3σ ({SIG3:.0f})")):
        ax.axvline(x, color=INK2, lw=0.8, ls=(0, (3, 3)), zorder=0)
        ax.annotate(lab, (x, 1.0), xytext=(3, -2), textcoords="offset points", fontsize=7.5, color=INK2, va="top", rotation=90)
    ax.set_xlabel("Margin after TMI [m/s]"); ax.set_ylabel("Fraction of samples at or below")
    ax.set_ylim(0, 1.02); ax.set_xlim(-400, 900)
    ax.legend(loc="lower right", frameon=False, fontsize=8)
    ax.set_title(f"Dispersion Monte Carlo, {WORST_PROXY} (worst-day proxy): margin after TMI", loc="left", fontsize=10, color=INK)
    fig.text(0.0, -0.04, "Final vehicle (472.2 kg fairing), 2026-12-12 runs; inputs = bounding ranges read as 3σ (assumed). No-orbit samples sit below the curve's start.",
             fontsize=7.5, color=INK2)
    fig.savefig(path); plt.close(fig)


def fig_sigma(S, X, M, path):
    fig, ax = plt.subplots(figsize=(7.0, 3.6))
    s0 = 100 * dispersions.BOUNDS["thr1"] / dispersions.K_SIGMA
    for crit, col, lab in (("C2", ORANGE, "C2: below 100 m/s allowance"), ("C1", BLUE, "C1: margin below 0 (mission loss)")):
        g = S[(S.case == WORST_PROXY) & (S["mode"] == "fixed") & (S.criterion == crit)]
        p = np.clip(g.p_fail, 1e-6, None)
        ax.plot(g.sigma_thr1_pct, p, color=col, marker="o", ms=4, label=lab)
        ax.fill_between(g.sigma_thr1_pct, np.clip(g.boot90_lo, 1e-6, None), np.clip(g.boot90_hi, 1e-6, None), color=col, alpha=0.15, lw=0)
    pr = M[(M.case == WORST_PROXY) & (M.scenario == "none (as flown)")].C2_p_normal_fit.iloc[0]
    ax.axhline(pr, color=BLUE, lw=1.0, ls=(0, (6, 3)), alpha=0.7)
    ax.annotate(f"re-optimised rate, C2 (normal fit): {pr:.0e}", (1.0, pr), xytext=(0, 3), textcoords="offset points",
                fontsize=7.5, color=BLUE, ha="left")
    xr = X[(X.case == WORST_PROXY) & (X.criterion == "C2")].iloc[0]
    ax.axvspan(xr.boot90_lo_pct, xr.boot90_hi_pct, color=ORANGE, alpha=0.08, lw=0)
    ax.annotate(f"C2 meets target if 1σ ≤ {xr.sigma_pct:.2f} %\n(90 %: {xr.boot90_lo_pct:.2f}–{xr.boot90_hi_pct:.2f} %)",
                (xr.boot90_hi_pct, 2.5e-4), xytext=(4, 0), textcoords="offset points", fontsize=7.5, color=ORANGE)
    ax.axhline(1 - TARGET, color=INK2, lw=0.8, ls=(0, (3, 3)))
    ax.annotate("target 0.135 %", (2.5, 1 - TARGET), xytext=(0, 3), textcoords="offset points", fontsize=8, color=INK2, ha="right")
    ax.axvline(s0, color=INK2, lw=0.8, ls=(0, (1, 2)))
    ax.annotate("as run (5 %/3)", (s0, 2e-3), xytext=(3, 0), textcoords="offset points", fontsize=8, color=INK2)
    ax.set_yscale("log"); ax.set_ylim(1e-6, 1)
    ax.set_xlabel("Raptor 3 stage-1 thrust dispersion, 1σ [%]"); ax.set_ylabel("Probability of failure")
    ax.legend(loc="upper left", frameon=False, fontsize=8)
    ax.set_title(f"Open-loop stage 1: failure probability vs thrust dispersion ({WORST_PROXY})", loc="left", fontsize=10, color=INK)
    fig.text(0.0, -0.09, "Re-weighted from the 2,000 existing samples (importance sampling); band = bootstrap 90 %. Values at 1e-6 are zero.\n"
             "Other six inputs held at bound/3 (assumed). Below about 0.4 % the estimate is tail extrapolation (P << 1/ESS).",
             fontsize=7.5, color=INK2)
    fig.savefig(path); plt.close(fig)


def fig_map(d, path):
    g = d[(d.case == WORST_PROXY) & (d["mode"] == "fixed")]
    o = outcomes(g)
    fig, ax = plt.subplots(figsize=(6.0, 4.2))
    ok = ~o["C2"]
    low = o["C2"] & ~o["C0"]
    ax.scatter(100 * g.thr1[ok], 100 * g.isp2[ok], s=9, color=GREY, alpha=0.5, lw=0, label="Meets C2 (≥ 100 m/s)")
    ax.scatter(100 * g.thr1[low], 100 * g.isp2[low], s=14, color=ORANGE, marker="^", lw=0, label="Orbit, but below 100 m/s")
    ax.scatter(100 * g.thr1[o["C0"]], 100 * g.isp2[o["C0"]], s=16, color=INK, marker="x", lw=1, label="No orbit")
    ax.set_xlabel("Stage-1 thrust perturbation [%]"); ax.set_ylabel("Stage-2 Isp perturbation [%]")
    ax.legend(loc="upper left", frameon=False, fontsize=8)
    ax.set_title(f"Open-loop stage 1, {WORST_PROXY}: outcome by input", loc="left", fontsize=10, color=INK)
    fig.savefig(path); plt.close(fig)


def main():
    d = pd.read_csv(RES / "AE443_DispersionsPO_samples.csv")
    d = d[d.k_sigma == dispersions.K_SIGMA].copy()
    veh = baseline_vehicle()
    s1_dry, s2_hw = dispersions.dry_masses(veh)
    bases = dict(dry1=s1_dry, dry2=s2_hw)
    fs = pd.read_csv(RES / "AE443_Fairing_sweep.csv")
    fsa = fs[fs.case == "Apr 6"].sort_values("fairing_kg")
    fair_ms_per_kg = float(np.polyfit(fsa.fairing_kg, fsa.margin_after_TMI_ms, 1)[0])

    P = table_probabilities(d)
    S = sigma_scan(d, SIG_GRID_PCT)
    K = k_scan(d, [2.0, 2.5, 3.0, 4.0, 5.0])
    D = drivers(d, bases)
    M, ess, H = mga(d, D, bases, fair_ms_per_kg)
    X = crossings(d)
    for df, name in ((P, "probabilities"), (S, "sigma_scan"), (K, "kscan"), (D, "drivers"), (M, "mga"),
                     (H, "mga_headroom"), (X, "sigma_crossing")):
        df.to_csv(RES / f"AE443_MC_{name}.csv", index=False)

    xr = X[(X.case == WORST_PROXY) & (X.criterion == "C2")].iloc[0]
    crossing = dict(estimate=xr.sigma_pct, boot90_lo=xr.boot90_lo_pct, boot90_hi=xr.boot90_hi_pct)
    summary = dict(source="results/AE443_DispersionsPO_samples.csv (final vehicle 2026-12-12: 12-10 budget, 472.2 kg fairing flown)", target=TARGET,
                   worst_day_proxy=WORST_PROXY, bases_kg=bases, fairing_ms_per_kg=fair_ms_per_kg,
                   open_loop_sigma_thr1_pct_at_target_C2=crossing, fixed_policy_mga_ess=ess)
    (RES / "AE443_MC_summary.json").write_text(json.dumps(summary, indent=2, default=float))

    FIG.mkdir(parents=True, exist_ok=True)
    fig_cdf(d, FIG / "fig_mc_1_margin_cdf.png")
    fig_sigma(S, X, M, FIG / "fig_mc_2_sigma_scan.png")
    fig_map(d, FIG / "fig_mc_3_outcome_map.png")

    pd.set_option("display.width", 220); pd.set_option("display.max_columns", 30)
    print(P.to_string(index=False, float_format=lambda v: f"{v:.4g}"))
    print(S[S.case == WORST_PROXY].to_string(index=False, float_format=lambda v: f"{v:.4g}"))
    print(K.to_string(index=False, float_format=lambda v: f"{v:.4g}"))
    print(D.to_string(index=False, float_format=lambda v: f"{v:.4g}"))
    print(M.to_string(index=False, float_format=lambda v: f"{v:.4g}"))
    print(H.to_string(index=False, float_format=lambda v: f"{v:.4g}"))
    print(X.to_string(index=False, float_format=lambda v: f"{v:.4g}"))
    print(json.dumps(summary, indent=2, default=float))


if __name__ == "__main__":
    main()
