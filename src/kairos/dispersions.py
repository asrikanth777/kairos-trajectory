"""Performance dispersions on the ascent: sampling and applying input perturbations (Monte Carlo, T11).

Inputs and their bounding ranges are Stage2Sim §9b's tornado (CLAUDE.md "Sensitivity ranges ... Bounding, not 1σ"):
Isp ±2 % each stage, thrust ±5 % each stage, C_D(Mach) ±20 %, dry mass ±10 % (stage-1 dry; stage-2 hardware =
S2 dry − payload − adapter). For a Monte Carlo the bounds must become distributions: we take independent normals with
sigma = bound / K_SIGMA, K_SIGMA = 3 by default (bound read as 3 sigma). That reading is an assumption; the script also
runs K_SIGMA = 2.

`perturb(veh, s)` returns the perturbed Vehicle (no state is modified).
"""
import numpy as np
import pandas as pd

BOUNDS = dict(isp1=0.02, isp2=0.02, thr1=0.05, thr2=0.05, cd=0.20, dry1=0.10, dry2=0.10)
K_SIGMA = 3.0


def dry_masses(veh):
    """(stage-1 dry [kg], stage-2 hardware dry [kg]) of the vehicle's sizing."""
    return veh.s1.dry_kg, veh.s2_hardware_kg


def sample(n, k_sigma=K_SIGMA, seed=0, bounds=BOUNDS):
    """n samples of fractional perturbations (0 = nominal), independent normals with sigma = bound / k_sigma."""
    rng = np.random.default_rng(seed)
    return pd.DataFrame({k: rng.normal(0.0, b / k_sigma, n) for k, b in bounds.items()})


def perturb(veh, s):
    """Vehicle with one sample s applied (mapping with the BOUNDS keys; missing keys = 0). Isp and thrust scale c and
    T (mass flow scales by thr / isp); C_D scales the whole curve; dry mass is added to stage 1 and to stage 2
    (carried by stage 1 too)."""
    get = lambda k: float(s.get(k, 0.0))
    s1_dry, s2_hw = dry_masses(veh)
    v = veh.scaled(isp1=1 + get("isp1"), isp2=1 + get("isp2"), thr1=1 + get("thr1"), thr2=1 + get("thr2"),
                   cd=1 + get("cd"))
    return v.with_mass(s1_kg=get("dry1") * s1_dry, s2_kg=get("dry2") * s2_hw)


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
