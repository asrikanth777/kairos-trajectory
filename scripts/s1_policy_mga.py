"""Mass growth allowance (MGA) under the adopted stage-1 policy (a), with (c) for comparison (2026-12-12; open items
D2 / D3, docs/status_2026-12-12.md §10). The earlier MGA table (scripts/mc_postprocess.py) used the reopt policy.

Per day (Apr 6, Apr 26, Apr 28):
  1. Fly the nominal vehicle with each MGA scenario added (stage-1 dry, stage-2 carried to TMI, fairing; masses from
     the 12-10 sheet as in mc_postprocess.MGA_CASES) under policy (a) (sensed T/m at T+10 s -> rate table; the extra
     mass is sensed, so the rate drops) and (c) (velocity-indexed). Shift = margin - nominal margin.
  2. Apply the shift as a mean shift to the day's tail model (scripts/s1_policy_tail.py: g(t), L(e), other-input fit),
     and give P(C1), P(C2) per estimator sigma, the estimator 1-sigma still allowed by the target, and the largest
     mean shift the target allows ("affordable MGA" as a fraction of the booked shift).
Assumptions: MGA is a deterministic mass (its uncertainty is not sampled); its effect is a mean shift (the margin is
linear in the dry masses, R^2 0.9998 on the reopt samples); fairing growth jettisoned at the baseline time
(vehicle.FAIRING_JETTISON_S2_S, not re-solved for the heavier fairing); thrust 1-sigma 5 %/3, other inputs bound/3.
Outputs: results/AE443_S1Policy_MGA.csv. ~2 min.
Usage (repo root): python scripts/s1_policy_mga.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import optimize

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
import s1_policy_mc as pm                                   # noqa: E402
import s1_policy_tail as tl                                 # noqa: E402
from kairos import dispersions as dp                         # noqa: E402
from kairos.mc_stats import crossing                         # noqa: E402
from kairos.mission import Mission                           # noqa: E402
from kairos.sizing import B_FAIRING_KG                       # noqa: E402

DATES = ["2033-04-06", "2033-04-26", "2033-04-28"]
S1_MGA, S2_MGA, FAIR_MGA, E1_EXTRA = 977.93, 350.67, 15.75, 198.9   # 12-10 sheet (mc_postprocess.MGA_CASES)
SCENARIOS = {  # (stage-1 dry kg, stage-2 kg carried through TMI, fairing kg)
    "none (as flown)": (0.0, 0.0, 0.0),
    "MGA as booked (12-10 sheet)": (S1_MGA, S2_MGA, FAIR_MGA),
    "MGA booked, no fairing MGA": (S1_MGA, S2_MGA, 0.0),
    f"MGA booked, fairing MGA 9 % of {B_FAIRING_KG:.1f} kg": (S1_MGA, S2_MGA, 0.09 * B_FAIRING_KG),
    "MGA, Archimedes in E1": (S1_MGA, S2_MGA + E1_EXTRA, FAIR_MGA),
}
SIG_EST = [0.0, 0.25, 0.5]
TARGET = 0.99865
ALLOW = float(Mission().loss_allow_ms)
SIG_THR = dp.BOUNDS["thr1"] / dp.K_SIGMA


def day_model(date):
    """(fits of the tail model for policies est / vel, nominal setup) for one day."""
    P = pm.paths(date)
    S = pd.read_csv(P["sweeps"])
    g_est, g_vel = tl.curve(S, "g_est"), tl.curve(S, "g_vel")
    Lraw = tl.curve(S, "L_est"); L0 = float(Lraw(0.0))
    L_est = lambda e: L0 - Lraw(e)
    zero = lambda e: np.zeros_like(np.asarray(e, float))
    d = pd.read_csv(P["samples"])
    est0 = d[(d.policy == "est") & (d.sigma_est_pct == 0)]
    vel = d[d.policy == "vel"]
    return {"est": (g_est, L_est, *tl.fit_others(est0, g_est, L_est)),
            "vel": (g_vel, zero, *tl.fit_others(vel, g_vel, zero))}, P


def p_fail(fit, shift, thr, sig_e):
    g, L, c0, b, s = fit
    return tl.prob(g, L, c0 + shift, b, s, thr, SIG_THR, sig_e)


def main():
    rows = []
    for date in DATES:
        case, _ = pm.case_of(date)
        fits, P = day_model(date)
        daily = pd.read_csv(pm.RES / "AE443_LaunchPeriod_daily.csv").set_index("date")
        inc, c3 = float(daily.loc[date, "inc_deg"]), float(daily.loc[date, "C3_km2s2"])
        mis = Mission(inc_deg=inc)
        R0, rate0 = pm.eo.best_kick(pm.baseline_vehicle(), mis)
        pm.init(inc, c3, pm.stage1.theta_v_table(R0["H"]))
        base = pm._G["base"]
        T = pd.read_csv(P["table_ext"]).dropna()
        m_nom = {}
        for name, (s1, s2, fr) in SCENARIOS.items():
            veh = base.with_mass(s1_kg=s1, s2_kg=s2)
            if fr:
                veh = veh.with_fairing(veh.fairing_kg + fr, veh.fairing_jettison_s)
            x = pm.sensed_fraction(veh, base, mis.t_kick_s)
            rate = float(np.interp(x, T.thr1, T.rate_deg_s))
            m = {"est": pm.margin(pm.eo.run(veh, mis, rate)), "vel": pm.margin(pm.eo.run(veh, pm._G["misv"], rate0))}
            if not m_nom:
                m_nom = m
            for pol in ("est", "vel"):
                shift = m[pol] - m_nom[pol]
                for se in (SIG_EST if pol == "est" else [np.nan]):
                    sig_e = 0.0 if pol == "vel" else se / 100
                    r = dict(case=case, policy=pol, sigma_est_pct=se, scenario=name, s1_kg=s1, s2_kg=s2, fairing_kg=fr,
                             sensed_x_pct=100 * x, rate_deg_s=rate if pol == "est" else rate0,
                             margin_nominal_ms=m[pol], shift_ms=shift,
                             p_C1=p_fail(fits[pol], shift, 0.0, sig_e), p_C2=p_fail(fits[pol], shift, ALLOW, sig_e))
                    r["meets_target_C2"] = r["p_C2"] <= 1 - TARGET
                    if pol == "est":
                        grid = np.round(np.arange(0.0, 1.5001, 0.01), 3)
                        r["est_sigma_allowed_pct"] = crossing(grid, [p_fail(fits[pol], shift, ALLOW, g / 100) for g in grid], 1 - TARGET)
                    # largest negative mean shift that still meets the target (C2), this estimator sigma
                    f = lambda sh: np.log10(max(p_fail(fits[pol], sh, ALLOW, sig_e), 1e-15)) - np.log10(1 - TARGET)
                    r["max_shift_at_target_ms"] = optimize.brentq(f, -600.0, 0.0) if f(0.0) < 0 < f(-600.0) else np.nan
                    rows.append(r)
        print(f"{case} done", flush=True)
    D = pd.DataFrame(rows)
    booked = D[D.scenario == "MGA as booked (12-10 sheet)"][["case", "policy", "sigma_est_pct", "shift_ms"]]
    D = D.merge(booked.rename(columns={"shift_ms": "booked_shift_ms"}), on=["case", "policy", "sigma_est_pct"], how="left")
    D["booked_fraction_affordable"] = D.max_shift_at_target_ms / D.booked_shift_ms
    D.to_csv(pm.RES / "AE443_S1Policy_MGA.csv", index=False, float_format="%.6g")
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
    cols = ["case", "policy", "sigma_est_pct", "scenario", "shift_ms", "p_C2", "meets_target_C2", "est_sigma_allowed_pct",
            "max_shift_at_target_ms", "booked_fraction_affordable"]
    print(D[cols].to_string(index=False, float_format=lambda v: f"{v:.4g}"))


if __name__ == "__main__":
    main()
