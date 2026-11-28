"""Stage-2 planetary protection, option B part 2: bias, CCAM / blowdown, event tree, resonance flag.

Writes
  results/AE443_PP_bias.csv       every in-period day x sigma: passive-stage bias for P(I0) = 1e-4, its spacecraft
                                  removal cost, and the resonance flag of the biased stage's post-encounter orbit.
  results/AE443_PP_eventtree.csv  start / middle / end of the period x sigma x CCAM dv x blowdown dv: bias needed with
                                  the handbook Eq. 3 tree (first-encounter terms), nominal and conservative sep-fail.
Model and assumptions: src/kairos/planetary_protection.py. Needs results/AE443_LaunchPeriod_daily.csv.

    python scripts/pp_bias.py
"""
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from kairos import planetary_protection as pp  # noqa: E402

DAILY = ROOT / "results" / "AE443_LaunchPeriod_daily.csv"
P_TARGET = 1e-4                       # NASA/SP-20240016475 App. 5: upper stage < 1e-4 within 50 years
SIGMAS_MS = [0.3, 1.0, 3.0, 10.0]     # injection error, 1-sigma per axis in departure v-infinity [m/s]; TMI-003 open
CCAM_MS = [1.0, 3.0, 10.0]            # RCS CCAM dv [m/s]; propulsion to supply the real value
BLOW_MS = [0.0, 10.0]                 # blowdown dv [m/s]; propulsion to supply (vent exhaust speed, mass left)
REL = dict(s=0.999, c=0.99, b=0.99)   # PLACEHOLDER success probabilities, NOT sourced; stage has no flight record
TREE_DAYS = ["2033-04-06", "2033-04-29", "2033-05-23"]   # start / middle / end (handbook p. 115 asks per day)


def _day(d):
    s = pp.day_summary(pp.launch_datetime(d["date"], d["launch_UTC"]), int(d["tof_d"]))
    return s["K_km_per_ms"], s["b_km"], s["nom"]


def passive_task(d):
    K, b, nom = _day(d)
    rows = []
    for sig in SIGMAS_MS:
        r = pp.bias_for_tree(K, sig, b, P_TARGET)
        phi = np.radians(r["phi_deg"]) if np.isfinite(r["phi_deg"]) else 0.0
        res = pp.resonance(nom, r["bias_km"] * np.array([np.cos(phi), np.sin(phi)]))
        rows.append(dict(date=d["date"], sigma_ms=sig, b_km=b, P_unbiased=r["P_unbiased"], phi_deg=r["phi_deg"],
                         bias_km=r["bias_km"], bias_over_b=r["bias_km"] / b, dv_bias_ms=r["dv_bias_ms"], **res))
    return rows


def tree_task(args):
    d, sig = args
    K, b, _ = _day(d)
    rows = []
    for cc in CCAM_MS:
        for bl in BLOW_MS:
            for case, sfp in (("stack_biased", None), ("sep_fail_impacts", 1.0)):
                r = pp.bias_for_tree(K, sig, b, P_TARGET, dv_ccam_ms=cc, dv_blow_ms=bl, rel=REL, sep_fail_p=sfp)
                _, gain = pp.best_push(K, np.array([np.cos(np.radians(r["phi_deg"])),
                                                    np.sin(np.radians(r["phi_deg"]))])) \
                    if np.isfinite(r["phi_deg"]) else (None, np.nan)
                rows.append(dict(date=d["date"], sigma_ms=sig, ccam_ms=cc, blow_ms=bl, sep_fail_case=case,
                                 b_km=b, push_gain_km_per_ms=gain, **r))
    return rows


def main():
    daily = pd.read_csv(DAILY)
    days = daily[daily.in_period][["date", "launch_UTC", "tof_d"]].to_dict("records")
    with Pool() as pool:
        passive = pd.DataFrame([r for rs in pool.map(passive_task, days) for r in rs])
        tdays = [d for d in days if d["date"] in TREE_DAYS]
        tree = pd.DataFrame([r for rs in pool.map(tree_task, [(d, s) for d in tdays for s in SIGMAS_MS])
                             for r in rs])
    passive.to_csv(ROOT / "results" / "AE443_PP_bias.csv", index=False, float_format="%.6g")
    tree.to_csv(ROOT / "results" / "AE443_PP_eventtree.csv", index=False, float_format="%.6g")

    print("PASSIVE STAGE (bias only), P(I0) = 1e-4 -- ranges over the 48 days")
    g = passive.groupby("sigma_ms")
    print(pd.DataFrame({"P_unbiased max": g.P_unbiased.max(), "bias_km min": g.bias_km.min(),
                        "bias_km max": g.bias_km.max(), "bias/b max": g.bias_over_b.max(),
                        "dv_bias_ms min": g.dv_bias_ms.min(), "dv_bias_ms max": g.dv_bias_ms.max(),
                        "res_dist min": g.res_dist.min()}).to_string(float_format=lambda x: f"{x:.4g}"))
    worst = passive.loc[passive.groupby("sigma_ms").dv_bias_ms.idxmax(), ["sigma_ms", "date", "dv_bias_ms"]]
    print("\nmost expensive day per sigma:\n" + worst.to_string(index=False))
    near = passive[passive.res_dist < 0.01]
    print(f"\nresonance flag (post-encounter period within 1 % of p:q, q <= 8): {len(near)} of {len(passive)} rows")
    if len(near):
        print(near[["date", "sigma_ms", "period_ratio", "res_p", "res_q", "res_dist"]].to_string(index=False))

    print("\nEVENT TREE (first encounter), placeholder reliabilities", REL)
    t = tree[tree.sep_fail_case == "stack_biased"]
    print(t.pivot_table(index=["date", "sigma_ms"], columns=["ccam_ms", "blow_ms"], values="dv_bias_ms")
          .to_string(float_format=lambda x: f"{x:.3g}"))
    c = tree[tree.sep_fail_case == "sep_fail_impacts"]
    print(f"\nconservative case (separation failure -> impact): target met in "
          f"{np.isfinite(c.dv_bias_ms).sum()} of {len(c)} rows (floor = 1 - P(s) = {1 - REL['s']:.0e})")


if __name__ == "__main__":
    main()
