"""TMI injection accuracy against TRAJ-TMI-003 (2026-12-13; docs/tmi_accuracy_2026-12-13.md). Closes the second half of
C1 (mission success = margin after TMI >= 0 AND injection within TMI-003, docs/success_criteria_2026-12-12.md).

Team inputs taken verbatim from the CDR report (non-trajectory sections; Adi 2026-12-13): navigation = 3 HG9900 IMUs +
3 GNSS receivers, filter IMU + GNSS when available, inertial otherwise (§D.3.6). No navigation accuracy is published
(avionics: error budget "will be performed" against AV-REQ-019) and no Archimedes shutdown-impulse dispersion: both are
SCANNED here and the result is the allocation they must meet. Ours: cutoff timing (loop rate; GNC-013 removed, so also
scanned), the mapping and the probabilities.

Model (linear, kairos.injection): true injection error at TECO = -(navigation error) + cutoff execution error.
  navigation: position sigma_p and velocity sigma_v per RSW axis, zero-mean normal, independent;
  cutoff timing: uniform over one guidance cycle, +-a_TECO / (2 f) along the velocity (cutoff predicted to the cycle);
  shutdown impulse: zero-mean normal sigma_i [m/s] along the velocity.
TRAJ-TMI-003 (kept as written): |dC3| <= 0.07 km^2/s^2 and asymptote direction <= 0.11 deg, "3 sigma": read here as
P(both within) >= 99.73 %; also reported against the 99.865 %/day target.
C1: P(C1) = P(margin >= 0) x P(within TMI-003) (independent: cutoff is on achieved C3, so performance dispersions change
the propellant left, not the accuracy). P(margin >= 0) from the policy-(a) tail model (scripts/s1_policy_tail.py).

Outputs: results/AE443_TMI_accuracy_jacobian.csv, _scan.csv, _allocation.csv, _C1.csv; results/figs/fig_tmi_accuracy.png
Usage (repo root): python scripts/tmi_accuracy_mc.py   (~3 min: one baseline flight per day)
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from kairos import flight, injection as inj                 # noqa: E402
from kairos.mission import Mission                          # noqa: E402
from kairos.vehicle import baseline_vehicle                 # noqa: E402
from kairos.mc_stats import crossing                        # noqa: E402

import matplotlib                                           # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt                             # noqa: E402

RES, FIG = ROOT / "results", ROOT / "results" / "figs"
G0 = 9.80665
DATES = ["2033-04-06", "2033-04-26", "2033-04-28"]
TOL_C3, TOL_DIR = 0.07, 0.11            # TRAJ-TMI-003 [km^2/s^2], [deg]
P3S, TARGET = 0.9973, 0.99865
N = 400_000
SIG_V = np.unique(np.round(np.r_[0.05, 0.25, np.arange(0.1, 2.01, 0.1)], 3))    # nav velocity 1-sigma per axis [m/s]
SIG_P = [0.0, 100.0, 1000.0]                                    # nav position 1-sigma per axis [m]
RATES = [10.0, 25.0, 50.0, 100.0]                               # guidance cycle [Hz]
SIG_I = [0.0, 0.1, 0.25, 0.5, 1.0]                              # shutdown impulse 1-sigma [m/s]
SEED = 20261213


def teco(date):
    daily = pd.read_csv(RES / "AE443_LaunchPeriod_daily.csv").set_index("date")
    mis = Mission(inc_deg=float(daily.loc[date, "inc_deg"]), c3_km2s2=float(daily.loc[date, "C3_km2s2"]))
    F = flight.baseline(baseline_vehicle(), mis)
    return F, mis


def evaluate(J, u_v, a_teco, sig_v, sig_p, rate, sig_i, Z):
    """(P(within TMI-003), 99.73 % |dC3|, 99.73 % angle) for one error configuration; Z = common unit draws."""
    zp, zv, zu, zi = Z
    d = np.zeros((N, 6))
    d[:, :3] = -sig_p * zp
    d[:, 3:] = -sig_v * zv
    dv_cut = a_teco / rate * (zu - 0.5) + sig_i * zi          # along the velocity [m/s]
    d[:, 3:] += dv_cut[:, None] * u_v[None, :]
    dc, ang = inj.errors(J, d)
    ok = (np.abs(dc) <= TOL_C3) & (ang <= TOL_DIR)
    return float(ok.mean()), float(np.quantile(np.abs(dc), P3S)), float(np.quantile(ang, P3S))


def main():
    rng = np.random.default_rng(SEED)
    Z = (rng.normal(size=(N, 3)), rng.normal(size=(N, 3)), rng.random(N), rng.normal(size=N))
    jac, scan, alloc, c1 = [], [], [], []
    import s1_policy_mga as mg
    for date in DATES:
        F, mis = teco(date)
        case = f"{pd.Timestamp(date):%b} {pd.Timestamp(date).day}"
        y, mu = F["y_end"], mis.earth.mu
        J = inj.jacobian(y, mu)
        u_v = inj.along_velocity_unit_rsw(y)
        a_teco = F["a_end"] * G0
        for k, name in enumerate(["dr_R", "dr_S", "dr_W", "dv_R", "dv_S", "dv_W"]):
            jac.append(dict(case=case, input=name, dC3_km2s2_per=J[0, k], dIn_deg_per=J[1, k], dOut_deg_per=J[2, k]))
        # check: velocity-only 1 m/s per axis, 3 sigma RSS (the TRAJ-TMI-003 derivation)
        c3_3s = 3 * np.hypot.reduce(J[0, 3:]); dir_3s = 3 * np.hypot.reduce(np.hypot(J[1, 3:], J[2, 3:]))
        print(f"{case}: TECO r {y[0] / 1e3:.1f} km, v {np.hypot(y[2], y[3]):.1f} m/s, a {F['a_end']:.2f} g; "
              f"1 m/s/axis 3-sigma RSS: C3 {c3_3s:.4f} km2/s2, dir {dir_3s:.4f} deg", flush=True)
        for sp in SIG_P:
            for rate in RATES:
                for si in SIG_I:
                    for sv in SIG_V:
                        p, c3q, dq = evaluate(J, u_v, a_teco, sv, sp, rate, si, Z)
                        scan.append(dict(case=case, sig_p_m=sp, rate_hz=rate, sig_i_ms=si, sig_v_ms=sv,
                                         p_within=p, p_outside=1 - p, c3_q9973=c3q, dir_q9973_deg=dq))
        S = pd.DataFrame([r for r in scan if r["case"] == case])
        for (sp, rate, si), g in S.groupby(["sig_p_m", "rate_hz", "sig_i_ms"]):
            g = g.sort_values("sig_v_ms")
            alloc.append(dict(case=case, sig_p_m=sp, rate_hz=rate, sig_i_ms=si,
                              sig_v_max_3sigma=crossing(g.sig_v_ms, g.p_outside, 1 - P3S),
                              sig_v_max_target=crossing(g.sig_v_ms, g.p_outside, 1 - TARGET)))
        # C1 = margin >= 0 (policy (a)) and within TMI-003, for a few navigation / cutoff cases
        fits, _ = mg.day_model(date)
        for se in (0.0, 0.25):
            p_m = mg.p_fail(fits["est"], 0.0, 0.0, se / 100)
            for sv in (0.1, 0.25, 0.5, 1.0):
                r = S[(S.sig_p_m == 100.0) & (S.rate_hz == 25.0) & (S.sig_i_ms == 0.25) & np.isclose(S.sig_v_ms, sv)].iloc[0]
                c1.append(dict(case=case, sigma_est_pct=se, sig_v_ms=sv, sig_p_m=100.0, rate_hz=25.0, sig_i_ms=0.25,
                               p_margin_fail=p_m, p_tmi_outside=r.p_outside,
                               p_C1_fail=1 - (1 - p_m) * r.p_within, meets_target=(1 - p_m) * r.p_within >= TARGET))
    pd.DataFrame(jac).to_csv(RES / "AE443_TMI_accuracy_jacobian.csv", index=False, float_format="%.6g")
    S = pd.DataFrame(scan); S.to_csv(RES / "AE443_TMI_accuracy_scan.csv", index=False, float_format="%.6g")
    A = pd.DataFrame(alloc); A.to_csv(RES / "AE443_TMI_accuracy_allocation.csv", index=False, float_format="%.4g")
    C = pd.DataFrame(c1); C.to_csv(RES / "AE443_TMI_accuracy_C1.csv", index=False, float_format="%.4g")
    fig(S)
    pd.set_option("display.width", 220)
    print(pd.DataFrame(jac).to_string(index=False, float_format=lambda v: f"{v:.4g}"))
    print(A[(A.sig_p_m == 100.0)].to_string(index=False, float_format=lambda v: f"{v:.3g}"))
    print(C.to_string(index=False, float_format=lambda v: f"{v:.3g}"))


def fig(S):
    BLUE, ORANGE, GREEN, INK2 = "#257de0", "#f47230", "#2a9d5c", "#666666"
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
                         "grid.color": "#e6e6e6", "savefig.dpi": 200, "savefig.bbox": "tight"})
    w = S.groupby(["sig_p_m", "rate_hz", "sig_i_ms", "sig_v_ms"]).p_outside.max().reset_index()   # worst day
    fig, ax = plt.subplots(figsize=(7.0, 3.8))
    for si, ls in ((0.0, ":"), (0.25, "-"), (0.5, "--"), (1.0, "-.")):
        g = w[(w.sig_p_m == 100.0) & (w.rate_hz == 25.0) & (w.sig_i_ms == si)]
        ax.plot(g.sig_v_ms, np.clip(g.p_outside, 1e-6, None), color=BLUE, ls=ls, label=f"shutdown impulse 1σ {si:g} m/s (25 Hz)")
    for rate, col in ((10.0, ORANGE), (100.0, GREEN)):
        g = w[(w.sig_p_m == 100.0) & (w.rate_hz == rate) & (w.sig_i_ms == 0.25)]
        ax.plot(g.sig_v_ms, np.clip(g.p_outside, 1e-6, None), color=col, label=f"{rate:g} Hz cutoff cycle (impulse 0.25 m/s)")
    for p, lab in ((1 - P3S, "3σ (0.27 %)"), (1 - TARGET, "target 0.135 %")):
        ax.axhline(p, color=INK2, lw=0.8, ls=(0, (3, 3)))
        ax.annotate(lab, (2.0, p), xytext=(0, 3), textcoords="offset points", fontsize=8, color=INK2, ha="right")
    ax.set_yscale("log"); ax.set_ylim(1e-6, 1)
    ax.set_xlabel("Navigation velocity error at TECO, 1σ per axis [m/s]")
    ax.set_ylabel("P(outside TRAJ-TMI-003)")
    ax.legend(loc="lower right", frameon=False, fontsize=7.5)
    ax.set_title("TMI injection accuracy vs navigation and cutoff errors (worst of Apr 6 / 26 / 28)", loc="left", fontsize=10)
    fig.text(0.0, -0.06, "Linear two-body map at TECO; nav position 1σ 100 m/axis. TRAJ-TMI-003: |ΔC3| ≤ 0.07 km²/s² and "
             "asymptote ≤ 0.11°.", fontsize=7.5, color=INK2)
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / "fig_tmi_accuracy.png"); plt.close(fig)


if __name__ == "__main__":
    main()
