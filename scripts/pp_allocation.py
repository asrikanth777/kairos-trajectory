"""Stage-2 planetary protection: allocation of the 1e-4 budget and the aim-point bias it sets (2026-12-02).

Budget (NASA/SP-20240016475 App. 5: upper stage P(Mars impact) < 1e-4 within 50 years), split as an ASSUMPTION
(trajectory proposal, for Adi / systems to accept):
  first encounter, met by the injection bias alone (CCAM and blowdown not credited)  P_FIRST = 5e-5
  50-year term (not modelled; resonance flag only)                                    P_50YR  = 3e-5  (held)
  separation fails AND the stack goes on to hit Mars (conservative reading)           P_SEP   = 2e-5
The separation allocation gives the required separation reliability P(s) >= 1 - P_SEP under the conservative reading.
If a separation failure leaves the stack on the biased path (baseline modelling choice), it is already covered by the
first-encounter bias and needs no allocation.

Injection error sigma = SIGMA_MS per axis in departure v-infinity (planning value, Adi 2026-12-02; TBR on TMI-003).
Also reports the bias needed if CCAM were credited (CCAM_MS at reliability REL_C_CREDIT) for comparison.

Outputs: results/AE443_PP_allocation.csv (one row per in-period day).
    python scripts/pp_allocation.py
"""
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from kairos import planetary_protection as pp  # noqa: E402

P_TOTAL, P_FIRST, P_50YR, P_SEP = 1e-4, 5e-5, 3e-5, 2e-5
SIGMA_MS = 1.0
CCAM_MS, REL_C_CREDIT = 3.0, 0.99     # comparison only: CCAM credited, reliability placeholder
OUT = ROOT / "results" / "AE443_PP_allocation.csv"
assert abs(P_FIRST + P_50YR + P_SEP - P_TOTAL) < 1e-15


def task(d):
    s = pp.day_summary(pp.launch_datetime(d["date"], d["launch_UTC"]), int(d["tof_d"]))
    K, b, nom = s["K_km_per_ms"], s["b_km"], s["nom"]
    r = pp.bias_for_tree(K, SIGMA_MS, b, P_FIRST)
    phi = np.radians(r["phi_deg"]) if np.isfinite(r["phi_deg"]) else 0.0
    res = pp.resonance(nom, r["bias_km"] * np.array([np.cos(phi), np.sin(phi)]))
    c = pp.bias_for_tree(K, SIGMA_MS, b, P_FIRST, dv_ccam_ms=CCAM_MS, dv_blow_ms=0.0,
                         rel=dict(s=1.0, c=REL_C_CREDIT, b=1.0))
    return dict(date=d["date"], sigma_ms=SIGMA_MS, b_km=b, P_unbiased=r["P_unbiased"], p_first_target=P_FIRST,
                bias_km=r["bias_km"], dv_bias_ms=r["dv_bias_ms"], phi_deg=r["phi_deg"],
                bias_ccam_credit_km=c["bias_km"], dv_bias_ccam_credit_ms=c["dv_bias_ms"],
                p_sep_required=1.0 - P_SEP, p_50yr_held=P_50YR, **res)


def main():
    daily = pd.read_csv(ROOT / "results" / "AE443_LaunchPeriod_daily.csv")
    days = daily[daily.in_period][["date", "launch_UTC", "tof_d"]].to_dict("records")
    with Pool() as pool:
        df = pd.DataFrame(pool.map(task, days))
    df.to_csv(OUT, index=False, float_format="%.6g")
    print(df[["date", "b_km", "P_unbiased", "bias_km", "dv_bias_ms", "bias_ccam_credit_km", "dv_bias_ccam_credit_ms",
              "period_ratio", "res_p", "res_q", "res_dist"]].to_string(index=False, float_format=lambda x: f"{x:.4g}"))
    print(f"\nbias {df.bias_km.min():,.0f}-{df.bias_km.max():,.0f} km; spacecraft cost {df.dv_bias_ms.min():.2f}-"
          f"{df.dv_bias_ms.max():.2f} m/s; resonance flagged (within 1 %) on {(df.res_dist < 0.01).sum()} of {len(df)} days")


if __name__ == "__main__":
    main()
