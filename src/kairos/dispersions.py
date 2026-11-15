"""Performance dispersions on the Stage2Sim ascent: sampling and applying input perturbations (Monte Carlo, T11).

Inputs and their bounding ranges are Stage2Sim §9b's tornado (CLAUDE.md "Sensitivity ranges ... Bounding, not 1σ"):
Isp ±2 % each stage, thrust ±5 % each stage, C_D(Mach) ±20 %, dry mass ±10 % (stage-1 dry; stage-2 hardware =
S2 dry − payload − adapter). For a Monte Carlo the bounds must become distributions: we take independent normals with
sigma = bound / K_SIGMA, K_SIGMA = 3 by default (bound read as 3 sigma). That reading is an assumption; the script also
runs K_SIGMA = 2.

`perturbed(g, s)` applies one sample to a Stage2Sim namespace (kairos.engine_out.load_stage2sim) the same way Stage2Sim's
run_case does (scale c1, c2, T1, T2 and C_D in place, add dry mass through the vehicle dict) and restores it on exit.
"""
import contextlib

import numpy as np
import pandas as pd

BOUNDS = dict(isp1=0.02, isp2=0.02, thr1=0.05, thr2=0.05, cd=0.20, dry1=0.10, dry2=0.10)
K_SIGMA = 3.0
M_PL_ADAPT_KG = 4313.0 + 389.0       # payload + adapter inside Charlie's S2 dry mass (Stage2Sim §9b)


def dry_masses(g):
    """(stage-1 dry [kg], stage-2 hardware dry [kg]) from Charlie's sizing in the Stage2Sim namespace."""
    CH = g["CH"]
    s1 = CH["GLOM"] - g["mp1"] - CH["S2_wet"]
    s2 = CH["S2_dry"] - M_PL_ADAPT_KG
    return s1, s2


def sample(n, k_sigma=K_SIGMA, seed=0, bounds=BOUNDS):
    """n samples of fractional perturbations (0 = nominal), independent normals with sigma = bound / k_sigma."""
    rng = np.random.default_rng(seed)
    return pd.DataFrame({k: rng.normal(0.0, b / k_sigma, n) for k, b in bounds.items()})


@contextlib.contextmanager
def perturbed(g, s):
    """Apply one sample s (mapping with the BOUNDS keys; missing keys = 0) to namespace g; yields the vehicle dict.
    Isp and thrust scale c and T (so mass flow scales by thr / isp); C_D scales the whole C_D(Mach) curve; dry mass is
    added to stage 1 (m0_1 and mf_1) and to stage 2 (m_extra, carried by stage 1 too)."""
    keys = ("c1", "c2", "T1", "T2", "CD_FN")
    saved = {k: g[k] for k in keys}
    get = lambda k: float(s.get(k, 0.0))
    try:
        g["c1"] = saved["c1"] * (1 + get("isp1"))
        g["c2"] = saved["c2"] * (1 + get("isp2"))
        g["T1"] = saved["T1"] * (1 + get("thr1"))
        g["T2"] = saved["T2"] * (1 + get("thr2"))
        k_cd = 1 + get("cd")
        base_cd = saved["CD_FN"]
        g["CD_FN"] = (lambda M, k=k_cd, f=base_cd: k * f(M)) if k_cd != 1.0 else base_cd
        s1_dry, s2_hw = dry_masses(g)
        veh = g["vehicle"](m_extra=get("dry2") * s2_hw)
        veh["m0_1"] += get("dry1") * s1_dry
        veh["mf_1"] += get("dry1") * s1_dry
        yield veh
    finally:
        for k in keys:
            g[k] = saved[k]


def summarize(margins_ms, reserve_ms, allow_ms):
    """Distribution summary of margin after TMI [m/s]: mean, sd, percentiles, P(beyond reserve < 0), P(beyond
    reserve + allowance < 0), counting no-orbit samples (NaN) as failures."""
    m = np.asarray(margins_ms, float)
    ok = np.isfinite(m)
    mm = np.where(ok, m, -np.inf)
    q = lambda pct: float(np.percentile(mm, pct, method="inverted_cdf"))   # picks a sample: no inf - inf -> NaN
    return dict(n=len(m), no_orbit=int((~ok).sum()), mean=float(np.mean(m[ok])), sd=float(np.std(m[ok], ddof=1)),
                p_3sigma_low=q(0.135), p05=q(5), p50=q(50),
                p_below_reserve=float(np.mean(mm < reserve_ms)),
                p_below_reserve_allow=float(np.mean(mm < reserve_ms + allow_ms)))
