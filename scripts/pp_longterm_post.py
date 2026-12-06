"""Post-processing of the 50-year planetary-protection MC (scripts/pp_longterm.py), 2026-12-03.

Reads results/AE443_PP_longterm_encounters.csv and _summary.csv (no re-propagation) and writes
results/AE443_PP_longterm_post.csv: one row per day plus a POOLED row (all days, N summed).

Columns:
  p_flux_{50,100}k, n_enc_lt_*, p_flux_*_up95   later-encounter (50-year term) flux estimate, count of returns inside
                                                 B_max, and the Poisson 95 % upper bound (kairos.pp_longterm).
  first_P_nbody, first_P_boot05/95               first-encounter P(impact) from a Gaussian fitted to the n-body
                                                 first-encounter B points (check on the linear DSP-003 design), with a
                                                 200-draw bootstrap 5-95 % interval.
  first_P_linear                                 same, with the linear covariance K K^T sigma^2 (pp.sensitivity) about
                                                 the n-body mean: isolates the covariance difference.
  first_sd_minor/major_km_{nbody,linear}         B-plane 1-sigma axes.
  return_epochs_yr                               years after launch of the returns inside 100,000 km (clustering).
Usage (repo root): python scripts/pp_longterm_post.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import multivariate_normal as mvn

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from kairos import planetary_protection as pp, pp_longterm as lt  # noqa: E402

RES = ROOT / "results"
SIGMA_MS = 1.0
B_MAX_KM = (50_000.0, 100_000.0)
N_BOOT = 200
SEED = 20261203


def p_disk(mu, C, b_km, n_grid=201):
    """P(|B| < b) for B ~ N(mu, C) by a grid sum over the disk [km]."""
    g = np.linspace(-b_km, b_km, n_grid)
    X, Y = np.meshgrid(g, g)
    m = X**2 + Y**2 < b_km**2
    return float(mvn(mu, C).pdf(np.c_[X[m], Y[m]]).sum() * (g[1] - g[0]) ** 2)


def flux_cols(later, n, b_default_km):
    row = {}
    for bm in B_MAX_KM:
        p, k = lt.flux_estimate(later.to_dict("records"), n, bm)
        inside = later[later.B_km < bm]
        bb = float(inside.b_km.max()) if len(inside) else b_default_km
        tag = f"{int(bm / 1e3)}k"
        row[f"p_flux_{tag}"], row[f"n_enc_lt_{tag}"], row[f"p_flux_{tag}_up95"] = p, k, lt.flux_upper95(k, n, bb, bm)
    return row


def main():
    E = pd.read_csv(RES / "AE443_PP_longterm_encounters.csv")
    S = pd.read_csv(RES / "AE443_PP_longterm_summary.csv")
    A = pd.read_csv(RES / "AE443_PP_allocation.csv").set_index("date")
    daily = pd.read_csv(RES / "AE443_LaunchPeriod_daily.csv").set_index("date")
    rng = np.random.default_rng(SEED)
    rows = []
    for _, s in S.iterrows():
        d, n = s.date, int(s.n)
        e = E[E.date == d]
        first, later = e[e.enc == 0], e[e.enc >= 1]
        row = dict(date=d, n=n, bias_km=s.bias_km, samples_returning=int(s.samples_returning),
                   impacts=int(s.impacts_first + s.impacts_later))
        row.update(flux_cols(later, n, float(A.loc[d].b_km)))
        X = first[["BT_km", "BR_km"]].to_numpy()
        mu, Cn, b = X.mean(0), np.cov(X.T), float(first.b_km.mean())
        dd = daily.loc[d]
        K = pp.sensitivity(pp.nominal(pp.launch_datetime(d, dd.launch_UTC), int(dd.tof_d)))
        Cl = K @ K.T * SIGMA_MS**2
        boot = [p_disk(X[i].mean(0), np.cov(X[i].T), b) for i in rng.integers(0, len(X), (N_BOOT, len(X)))]
        sn, sl = np.sqrt(np.linalg.eigvalsh(Cn)), np.sqrt(np.linalg.eigvalsh(Cl))
        row.update(first_P_nbody=p_disk(mu, Cn, b), first_P_boot05=np.percentile(boot, 5),
                   first_P_boot95=np.percentile(boot, 95), first_P_linear=p_disk(mu, Cl, b),
                   first_sd_minor_km_nbody=sn[0], first_sd_major_km_nbody=sn[1],
                   first_sd_minor_km_linear=sl[0], first_sd_major_km_linear=sl[1],
                   return_epochs_yr=" ".join(f"{y:.1f}" for y in sorted(later[later.B_km < 1e5].years)))
        rows.append(row)
    D = pd.DataFrame(rows)
    pool = dict(date="POOLED", n=int(D.n.sum()), samples_returning=int(D.samples_returning.sum()),
                impacts=int(D.impacts.sum()))
    later_all = E[E.enc >= 1]
    for bm in B_MAX_KM:
        tag = f"{int(bm / 1e3)}k"
        k = int(D[f"n_enc_lt_{tag}"].sum())
        inside = later_all[later_all.B_km < bm]
        bb = float(inside.b_km.max()) if len(inside) else float(A.b_km.max())
        pool[f"p_flux_{tag}"] = float((D[f"p_flux_{tag}"] * D.n).sum() / D.n.sum())
        pool[f"n_enc_lt_{tag}"], pool[f"p_flux_{tag}_up95"] = k, lt.flux_upper95(k, pool["n"], bb, bm)
    D = pd.concat([D, pd.DataFrame([pool])], ignore_index=True)
    D.to_csv(RES / "AE443_PP_longterm_post.csv", index=False, float_format="%.6g")
    pd.set_option("display.width", 250)
    print(D.drop(columns="return_epochs_yr").to_string(index=False, float_format=lambda x: f"{x:.3g}"))
    print(D[["date", "return_epochs_yr"]].to_string(index=False))


if __name__ == "__main__":
    main()
