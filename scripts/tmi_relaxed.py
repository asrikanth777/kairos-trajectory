"""Relaxed TRAJ-TMI-003 tolerance from a stated error basis (Adi 2026-12-13; docs/tmi_accuracy_2026-12-13.md).

Basis (assumptions, Adi 2026-12-13): navigation velocity 1 m/s 1-sigma per RSW axis (the report's §C.8.4 planning value),
navigation position 100 m per axis (assumed, GNSS-aided; negligible), cutoff timing uniform over a 25 Hz cycle (assumption,
NOT a requirement: cutoff timing is on hold), Archimedes shutdown impulse 0.25 m/s 1-sigma along the velocity.

Proposed relaxed values (Adi 2026-12-13): |dC3| <= 0.092 km^2/s^2, angle <= 0.145 deg (sizing "C1 full MGA, 10 m/s
window edge" rounded up). Sizing rows: (|dC3|, angle) = k x (0.07 km^2/s^2, 0.11 deg); k solved so that P(both within) = p_req on each day,
worst day governs. Two sizings:
  target : P(within) = 99.865 %/day (the success target applied to injection alone);
  C1 full: P(within) = (1 - 0.00135) / (1 - P(margin < 0)) with the booked MGA flown, policy (a), sigma_e 0.25 %, so that
           C1 = P(margin >= 0) x P(within) still meets 99.865 % with the full MGA (decisions D2/D6 2026-12-13).
Also the marginal 99.865 % quantiles of |dC3| and angle (each alone).

Output: results/AE443_TMI_relaxed.csv. Usage (repo root): python scripts/tmi_relaxed.py  (~1 min)
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import brentq

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from kairos import injection as inj                         # noqa: E402
import tmi_accuracy_mc as tm                                # noqa: E402

SIG_V, SIG_P, RATE, SIG_I = 1.0, 100.0, 25.0, 0.25
SIG_E = 0.25                                                # estimator 1-sigma [%] (D6)
N = 2_000_000
TOL_RELAXED = (0.092, 0.145)    # proposed relaxed TMI-003 [km^2/s^2, deg]: covers the 10 m/s window edge with the
                                # full booked MGA on every day (Adi 2026-12-13; was 1.3 x (0.07, 0.11) = 0.091 / 0.143)
WINDOW_BUDGET_MS = 10.0         # kairos.launch_period.WINDOW_BUDGET_MS


def injection_samples(date, n=N, seed=tm.SEED):
    """(|dC3| [km^2/s^2], angle [deg]) samples at TECO on `date` for the stated error basis."""
    rng = np.random.default_rng(seed)
    zp, zv, zu, zi = rng.normal(size=(n, 3)), rng.normal(size=(n, 3)), rng.random(n), rng.normal(size=n)
    F, mis = tm.teco(date)
    y = F["y_end"]
    J, u_v, a = inj.jacobian(y, mis.earth.mu), inj.along_velocity_unit_rsw(y), F["a_end"] * tm.G0
    d = np.zeros((n, 6))
    d[:, :3] = -SIG_P * zp
    d[:, 3:] = -SIG_V * zv + (a / RATE * (zu - 0.5) + SIG_I * zi)[:, None] * u_v[None, :]
    dc, ang = inj.errors(J, d)
    return np.abs(dc), ang


def p_within(dc, ang, k=None):
    """P(both within): the proposed relaxed TMI-003 (k None) or k x the original (0.07, 0.11)."""
    c3, d = TOL_RELAXED if k is None else (k * tm.TOL_C3, k * tm.TOL_DIR)
    return float(((dc <= c3) & (ang <= d)).mean())


def main():
    rows = []
    import s1_policy_mga as mg
    MGA = pd.read_csv(tm.RES / "AE443_S1Policy_MGA.csv")   # scripts/s1_policy_mga.py
    for date in tm.DATES:
        case = f"{pd.Timestamp(date):%b} {pd.Timestamp(date).day}"
        dc, ang = injection_samples(date)

        p_in = lambda k: p_within(dc, ang, k)              # noqa: E731

        # P(margin < 0) with the full booked MGA, no fairing MGA (D3), policy (a), sigma_e 0.25 % (D6)
        p_m = float(MGA[(MGA.case == case) & (MGA.policy == "est") & (MGA.sigma_est_pct == SIG_E)
                        & (MGA.scenario == "MGA booked, no fairing MGA")].p_C1.iloc[0])
        s_mga = float(MGA[(MGA.case == case) & (MGA.policy == "est") & (MGA.sigma_est_pct == SIG_E)
                          & (MGA.scenario == "MGA booked, no fairing MGA")].shift_ms.iloc[0])
        p_edge = mg.p_fail(mg.day_model(date)[0]["est"], s_mga - WINDOW_BUDGET_MS, 0.0, SIG_E / 100)
        p_req = {"target": tm.TARGET, "C1 full MGA": tm.TARGET / (1 - p_m),        # (1 - p_m) * P(within) = target
                 "C1 full MGA, 10 m/s window edge": tm.TARGET / (1 - p_edge)}
        for name, pr in p_req.items():
            k = brentq(lambda k: p_in(k) - pr, 0.1, 20.0, xtol=1e-4)
            rows.append(dict(case=case, sizing=name, p_margin_fail_fullMGA=p_edge if "edge" in name else p_m,
                             p_within_req=pr, k=k,
                             tol_C3_km2s2=k * tm.TOL_C3, tol_dir_deg=k * tm.TOL_DIR,
                             p_within_current=p_in(1.0)))
        rows.append(dict(case=case, sizing="proposed relaxed (0.092, 0.145)", p_margin_fail_fullMGA=p_edge,
                         p_within_req=p_req["C1 full MGA, 10 m/s window edge"], k=np.nan,
                         tol_C3_km2s2=TOL_RELAXED[0], tol_dir_deg=TOL_RELAXED[1], p_within_current=p_in(1.0),
                         p_within_proposed=p_within(dc, ang),
                         C1_ok_at_window_edge=(1 - p_edge) * p_within(dc, ang) >= tm.TARGET))
        rows.append(dict(case=case, sizing="marginal q99.865", p_margin_fail_fullMGA=p_m, p_within_req=tm.TARGET,
                         k=np.nan, tol_C3_km2s2=float(np.quantile(dc, tm.TARGET)),
                         tol_dir_deg=float(np.quantile(ang, tm.TARGET)), p_within_current=p_in(1.0)))
        print(case, "done", flush=True)
    R = pd.DataFrame(rows)
    R.to_csv(tm.RES / "AE443_TMI_relaxed.csv", index=False, float_format="%.5g")
    pd.set_option("display.width", 200)
    print(R.to_string(index=False, float_format=lambda v: f"{v:.4g}"))


if __name__ == "__main__":
    main()
