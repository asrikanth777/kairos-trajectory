"""Stage-2 planetary protection: 50-year Monte Carlo (kairos.pp_longterm), 2026-12-03.

Days (Adi, 2026-12-03): Apr 6 (baseline), Apr 28 (worst margin), May 4 (closest to the 5:7 Mars resonance), May 8
(largest bias cost), May 23 (period end). N = 1,000 samples per day.
Per day: the DSP-003 bias (results/AE443_PP_allocation.csv: |B|, direction) is re-targeted in the n-body model
(target_start); each sample adds an isotropic Gaussian error of SIGMA_MS per axis to the start velocity, then is
propagated to launch + 50 years with SRP (tumbling area, stage hardware + adapter mass, Cr assumed).

Outputs: results/AE443_PP_longterm_encounters.csv (one row per Mars approach inside the SOI, every sample),
         results/AE443_PP_longterm_summary.csv (one row per day).
Usage (repo root): python scripts/pp_longterm.py [--n 1000] [--days 2033-04-06,...] [--tag _smoke]
"""
import argparse
import os
import sys
import time
import multiprocessing as mp
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import beta as beta_dist

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from kairos import planetary_protection as pp, pp_longterm as lt  # noqa: E402
from kairos import geometry as G  # noqa: E402
from kairos.lifetime import areas_m2 as lifetime_areas  # noqa: E402
from kairos.sizing import CH  # noqa: E402
from kairos.vehicle import baseline_vehicle  # noqa: E402

RES = ROOT / "results"
DAYS = ["2033-04-06", "2033-04-28", "2033-05-04", "2033-05-08", "2033-05-23"]
SIGMA_MS = 1.0             # injection error per axis [m/s] (Adi 2026-12-02, TBR on TMI-003)
YEARS = 50.0
CR = 1.3                   # SRP reflectivity coefficient (assumption)
# tumbling projected area of the upper stage + payload envelope (kairos.lifetime, kairos.geometry CDR stack 2026-12-09:
# 24.94 m -> 96.1 m^2; 90.3 m^2 with the Charlie-era 23.3 m until then)
AREA_M2 = float(lifetime_areas(G.D_M, G.UPPER_STACK_LEN_M)["tumbling"])
B_MAX_KM = (50_000.0, 100_000.0)   # flux-estimator radii (sensitivity)
SEED = 20261203
N_WORKERS = int(os.environ.get("KAIROS_WORKERS", 16))
CHUNK = 10

_DAY = {}


def setup_day(date, daily, alloc):
    """Nominal, bias vector and re-targeted n-body start for one day."""
    d, a = daily.loc[date], alloc.loc[date]
    nom = pp.nominal(pp.launch_datetime(date, d.launch_UTC), int(d.tof_d))
    K = pp.sensitivity(nom)
    phi = np.radians(a.phi_deg)
    mu_B = a.bias_km * np.array([np.cos(phi), np.sin(phi)])
    dv_bias_kms = np.linalg.pinv(K) @ mu_B / 1e3          # K is km per (m/s)
    veh = baseline_vehicle()
    mass = veh.s2_hardware_kg + veh.adapter_kg   # stage + the whole PAF left on it (assumed; budget PAF 1,433 kg, 2026-12-05;
                                                 # was Charlie's 389 kg adapter: 5,860.7 kg total on the 2026-12-03 run)
    k_srp = lt.srp_k(CR, AREA_M2, mass)
    y0, jd0, f = lt.target_start(nom, mu_B, dv_bias_kms, k_srp)
    return dict(date=date, nom=nom, frame=pp.bplane_frame(nom["vinf_arr"]), y0=y0, jd0=jd0, k_srp=k_srp,
                mass_kg=mass, bias_km=float(a.bias_km), first_nbody=f, b_km=float(a.b_km))


def init(days):
    global _DAY
    _DAY = days


def job(spec):
    date, idx, dvs = spec
    D = _DAY[date]
    out = []
    for i, dv in zip(idx, dvs):
        y0 = D["y0"].copy()
        y0[3:] += dv
        t = time.time()
        try:
            rows = lt.run_sample(y0, D["jd0"], YEARS, D["frame"], D["k_srp"], D["nom"]["jd_arr"])
            err = ""
        except Exception as e:      # recorded, not hidden
            rows, err = [], repr(e)[:200]
        dt = time.time() - t
        out.append(dict(date=date, i=i, n_enc=len(rows), error=err, cpu_s=dt, rows=rows))
    return out


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=1000)
    ap.add_argument("--days", default=",".join(DAYS))
    ap.add_argument("--tag", default="")
    a = ap.parse_args(argv)
    days = a.days.split(",")
    daily = pd.read_csv(RES / "AE443_LaunchPeriod_daily.csv").set_index("date")
    alloc = pd.read_csv(RES / "AE443_PP_allocation.csv").set_index("date")
    t0 = time.time()
    with mp.get_context("spawn").Pool(min(N_WORKERS, len(days))) as pool:
        setups = pool.starmap(setup_day, [(d, daily, alloc) for d in days])
    D = {s["date"]: s for s in setups}
    for s in setups:
        f = s["first_nbody"]
        print(f"{s['date']}: bias {s['bias_km']:,.0f} km re-targeted, n-body first |B| {f['B_km']:,.0f} km, "
              f"v_inf {f['vinf_kms']:.3f} km/s; A/m {AREA_M2 / s['mass_kg']:.4f} m^2/kg  ({time.time() - t0:.0f} s)",
              flush=True)
    rng = np.random.default_rng(SEED)
    specs = []
    for d in days:
        dv = rng.normal(0.0, SIGMA_MS / 1e3, (a.n, 3))     # same draws scheme per day, km/s
        for j in range(0, a.n, CHUNK):
            specs.append((d, list(range(j, min(j + CHUNK, a.n))), dv[j:j + CHUNK]))
    with mp.get_context("spawn").Pool(N_WORKERS, initializer=init, initargs=(D,)) as pool:
        res = [r for chunk in pool.imap_unordered(job, specs) for r in chunk]
    enc, samp = [], []
    for r in res:
        samp.append({k: r[k] for k in ("date", "i", "n_enc", "error", "cpu_s")})
        for e in r["rows"]:
            enc.append(dict(date=r["date"], i=r["i"], **e))
    E = pd.DataFrame(enc).sort_values(["date", "i", "jd"]) if enc else pd.DataFrame()
    Ssamp = pd.DataFrame(samp)
    summ = []
    for d in days:
        e = E[E.date == d] if len(E) else E
        n = a.n - int((Ssamp[Ssamp.date == d].error != "").sum())
        first = e[e.enc == 0]
        later = e[e.enc >= 1]
        imp_first = int(first.groupby("i").impact.any().sum()) if len(first) else 0
        imp_later = int(later.groupby("i").impact.any().sum()) if len(later) else 0
        row = dict(date=d, n=n, n_failed=a.n - n, bias_km=D[d]["bias_km"],
                   first_B_median_km=float(first.B_km.median()) if len(first) else np.nan,
                   first_B_min_km=float(first.B_km.min()) if len(first) else np.nan,
                   impacts_first=imp_first, impacts_later=imp_later,
                   samples_returning=int(later.i.nunique()) if len(later) else 0,
                   later_encounters=len(later),
                   later_B_min_km=float(later.B_km.min()) if len(later) else np.nan,
                   p_later_upper95=float(beta_dist.ppf(0.95, imp_later + 1, max(n - imp_later, 1))),
                   cpu_s_mean=float(Ssamp[Ssamp.date == d].cpu_s.mean()))
        rows = later.to_dict("records")
        for bm in B_MAX_KM:
            p, k = lt.flux_estimate(rows, n, bm)
            bb = max([r["b_km"] for r in rows if r["B_km"] < bm] or [D[d]["b_km"]])
            row[f"p_flux_{int(bm / 1e3)}k"], row[f"n_enc_lt_{int(bm / 1e3)}k"] = p, k
            row[f"p_flux_{int(bm / 1e3)}k_up95"] = lt.flux_upper95(k, n, bb, bm)
        summ.append(row)
    S = pd.DataFrame(summ)
    E.to_csv(RES / f"AE443_PP_longterm_encounters{a.tag}.csv", index=False, float_format="%.6g")
    S.to_csv(RES / f"AE443_PP_longterm_summary{a.tag}.csv", index=False, float_format="%.6g")
    pd.set_option("display.width", 250)
    print(S.to_string(index=False, float_format=lambda x: f"{x:.4g}"))
    print(f"done in {time.time() - t0:.0f} s; failed samples: {int((Ssamp.error != '').sum())}")


if __name__ == "__main__":
    main(sys.argv[1:])
