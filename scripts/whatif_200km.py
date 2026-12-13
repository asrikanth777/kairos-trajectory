"""What-if: 200 km parking orbit instead of 250 km (2026-12-13; baseline NOT changed).

Question (Adi): can a trajectory choice recover the probabilistic margin lost to MGA and stage-2 O/F errors?
The 200 km parking orbit (+~98 m/s, CLAUDE.md) is the one large lever. This script re-scores the 2026-12-13
probabilistic results at 200 km.

Steps, per day (Apr 6, Apr 26):
  1. nominal margin after TMI at 250 and 200 km (rate re-optimised), with and without the full booked MGA
     (977.93 kg stage 1, 350.67 kg stage 2, no fairing MGA: D3) -> MGA shift at 200 km;
  2. policy-(a) rate table at 200 km (stage-1 thrust grid +-9 %, as s1_policy_mc);
  3. O/F penalty curves g_s(dU) at 200 km (as mr_loading_scan.curves);
  4. flown MC: 2,500 samples, the SAME draws as mr_flown_mc (seeds 20261215/16/17), O/F errors at 0.17 % 1-sigma;
  5. scoring: counted C1/C2 as flown, base estimate (flown - g1 - g2) with and without the MGA shift, and the
     allowable O/F sigma (mixture over base samples, as mr_loading_scan.scan) as flown and with full MGA.

Assumptions (in addition to those of the scripts it reuses): each day keeps its 250 km inclination and C3 (the
shorter coast moves them slightly); the fairing jettison time after stage-2 ignition is unchanged; the finite-burn TMI
loss is the tabled 250 km value (~0.8 m/s); MGA as a fixed mean shift at the nominal flight (as s1_policy_mga).
Outputs: results/AE443_WhatIf200_{nominal,table,curves,samples_<day>,summary,allowable}.csv.
Usage (repo root): KAIROS_WORKERS=16 python scripts/whatif_200km.py
"""
import os
import sys
import time
import multiprocessing as mp
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from kairos import engine_out as eo, dispersions as dp, mc_stats as ms   # noqa: E402
from kairos.mission import Mission                                    # noqa: E402
from kairos.vehicle import baseline_vehicle                           # noqa: E402
from kairos.tmi import fb_loss                                        # noqa: E402
import mr_loading_scan as mrs                                         # noqa: E402
from s1_policy_mc import sensed_fraction, THR_GRID, RATE_GRID         # noqa: E402

RES = ROOT / "results"
N_WORKERS = int(os.environ.get("KAIROS_WORKERS", 16))
DAYS = {"Apr 6": "2033-04-06", "Apr 26": "2033-04-26"}
ALTS = {"250 km": 250e3, "200 km": 200e3}
MGA_KG = (977.93, 350.67)
N, SIG_MR = 2500, 0.17
SEED, SEED_EST, SEED_MR = 20261215, 20261216, 20261217
SIGMA_EST, TARGET = 0.25, 0.99865
_G = {}


def init():
    eo.init_worker()
    _G["base"] = baseline_vehicle()
    _G["daily"] = pd.read_csv(RES / "AE443_LaunchPeriod_daily.csv").set_index("date")


def mission(case, h_m):
    d = _G["daily"].loc[DAYS[case]]
    return Mission(inc_deg=float(d.inc_deg), h_target_m=h_m), float(d.C3_km2s2)


def margin(R, mis, c3):
    if R is None:
        return np.nan
    return float(R["dv_avail"] - eo.ascent.tmi_dv(R["r_t"], c3, mis.earth.mu) - fb_loss(c3))


def nominal_job(spec):
    mis, c3 = mission(spec["case"], ALTS[spec["alt"]])
    v = _G["base"].with_mass(*MGA_KG) if spec["mga"] else _G["base"]
    R, rate = eo.best_kick(v, mis)
    return dict(case=spec["case"], alt=spec["alt"], mga=spec["mga"], rate_deg_s=float(rate), margin_ms=margin(R, mis, c3))


def table_job(spec):
    mis, c3 = mission(spec["case"], ALTS["200 km"])
    R, rate = eo.best_kick(_G["base"].scaled(thr1=1 + spec["x"]), mis, grid=RATE_GRID)
    return dict(case=spec["case"], thr1=spec["x"], rate_deg_s=np.nan if rate is None else float(rate),
                margin_ms=margin(R, mis, c3))


def curve_job(spec):
    mis, c3 = mission(spec["case"], ALTS["200 km"])
    v = _G["base"].with_unusable(**{f"s{spec['stage']}_kg": spec["dU"]})
    return dict(case=spec["case"], stage=spec["stage"], dU_kg=spec["dU"],
                margin_ms=margin(eo.run(v, mis, spec["rate"]), mis, c3))


def mc_job(spec):
    mis, c3 = mission(spec["case"], ALTS["200 km"])
    base, out = _G["base"], []
    for row in spec["rows"]:
        veh = dp.perturb(base, {k: row[k] for k in dp.BOUNDS})
        x_est = sensed_fraction(veh, base, mis.t_kick_s) + SIGMA_EST / 100 * row["z_est"]
        rate = float(np.interp(x_est, spec["tab_x"], spec["tab_rate"]))
        R = eo.run(veh.with_unusable(s1_kg=row["dU1_kg"], s2_kg=row["dU2_kg"]), mis, rate)
        out.append(dict(row, x_est=x_est, rate_deg_s=rate, margin_after_TMI_ms=margin(R, mis, c3)))
    return out


def curve_fn(C, case, st):
    g = C[(C.case == case) & (C.stage == st)].sort_values("dU_kg")
    x, y = g.dU_kg.to_numpy(), g.dmargin_ms.to_numpy()
    s = (y[-1] - y[-2]) / (x[-1] - x[-2])
    return lambda d: np.where(d <= x[-1], np.interp(d, x, y), y[-1] + s * (d - x[-1]))


def main():
    t0 = time.time()
    with mp.get_context("spawn").Pool(N_WORKERS, initializer=init) as pool:
        # 1. nominal
        Nm = pd.DataFrame(pool.map(nominal_job, [dict(case=c, alt=a, mga=m) for c in DAYS for a in ALTS
                                                  for m in (False, True)]))
        Nm.to_csv(RES / "AE443_WhatIf200_nominal.csv", index=False, float_format="%.4f")
        print(Nm.to_string(index=False), f"\n({time.time() - t0:.0f} s)", flush=True)
        rate200 = {c: float(Nm[(Nm.case == c) & (Nm.alt == "200 km") & ~Nm.mga].rate_deg_s.iloc[0]) for c in DAYS}
        # 2. rate table, 3. curves
        T = pd.DataFrame(pool.map(table_job, [dict(case=c, x=float(x)) for c in DAYS for x in THR_GRID]))
        T.to_csv(RES / "AE443_WhatIf200_table.csv", index=False, float_format="%.5f")
        C = pd.DataFrame(pool.map(curve_job, [dict(case=c, stage=s, dU=float(du), rate=rate200[c]) for c in DAYS
                                              for s in (1, 2) for du in mrs.DU_GRID[s]]))
        m0 = C[C.dU_kg == 0].groupby("case").margin_ms.first()
        C["dmargin_ms"] = C.margin_ms - C.case.map(m0)
        C.to_csv(RES / "AE443_WhatIf200_curves.csv", index=False, float_format="%.5f")
        print(f"table + curves ({time.time() - t0:.0f} s)", flush=True)
        # 4. flown MC (same draws as mr_flown_mc)
        S = dp.sample(N, k_sigma=dp.K_SIGMA, seed=SEED)
        z = np.random.default_rng(SEED_EST).normal(0, 1, N)
        rng = np.random.default_rng(SEED_MR)
        E = {k: rng.normal(0, SIG_MR / 100, N) for k in ("eng1", "load1", "eng2", "load2")}
        dU1, dU2 = mrs.unusable(1, E["eng1"], E["load1"]), mrs.unusable(2, E["eng2"], E["load2"])
        samples = {}
        for case in DAYS:
            Tc = T[(T.case == case)].dropna()
            rows = [dict(case=case, i=i, **{c: float(S.at[i, c]) for c in S.columns}, z_est=float(z[i]),
                         **{f"e_{k}": float(E[k][i]) for k in E}, dU1_kg=float(dU1[i]), dU2_kg=float(dU2[i]))
                    for i in range(N)]
            specs = [dict(case=case, rows=rows[j:j + 20], tab_x=Tc.thr1.to_numpy(), tab_rate=Tc.rate_deg_s.to_numpy())
                     for j in range(0, N, 20)]
            out = [r for ch in pool.imap_unordered(mc_job, specs) for r in ch]
            df = pd.DataFrame(out).sort_values("i")
            g1, g2 = curve_fn(C, case, 1), curve_fn(C, case, 2)
            df["mr_penalty_ms"] = g1(df.dU1_kg) + g2(df.dU2_kg)
            df["margin_base_est_ms"] = df.margin_after_TMI_ms - df.mr_penalty_ms
            df.to_csv(RES / f"AE443_WhatIf200_samples_{case.replace(' ', '')}.csv", index=False, float_format="%.5f")
            samples[case] = df
            print(f"MC {case} ({time.time() - t0:.0f} s)", flush=True)

    # 5. scoring
    allow = float(Mission().loss_allow_ms)
    Z = {k: np.random.default_rng(mrs.SEED_PEN + j).normal(0, 1, mrs.N_PEN)
         for j, k in enumerate(("eng1", "load1", "eng2", "load2"))}
    summ, allw = [], []
    for case, df in samples.items():
        nm = Nm[Nm.case == case].set_index(["alt", "mga"]).margin_ms
        sh = nm[("200 km", True)] - nm[("200 km", False)]
        m = df.margin_after_TMI_ms.to_numpy()
        b = df.margin_base_est_ms.to_numpy()
        mm = np.where(np.isfinite(m), m, -np.inf)
        r = dict(case=case, nominal_250=nm[("250 km", False)], nominal_200=nm[("200 km", False)],
                 gain_ms=nm[("200 km", False)] - nm[("250 km", False)], mga_shift_200=sh,
                 nominal_200_mga=nm[("200 km", True)], n=len(m), no_orbit=int((~np.isfinite(m)).sum()),
                 C2_fail_flown_OF017=int((mm < allow).sum()), C1_fail_flown_OF017=int((mm < 0).sum()),
                 C2_fail_base=int((b < allow).sum()), C2_fail_base_mga=int((b + sh < allow).sum()),
                 C1_fail_base_mga=int((b + sh < 0).sum()), min_base=float(np.nanmin(b)),
                 min_base_mga=float(np.nanmin(b + sh)), sd_base=float(np.nanstd(b, ddof=1)))
        bf = b[np.isfinite(b)]
        for tag, shift in (("", 0.0), ("_mga", sh)):
            mu, sd = bf.mean() + shift, bf.std(ddof=1)
            r[f"C2_p_normal{tag}"] = float(ms.stats.norm.cdf((allow - mu) / sd))
            r[f"C1_p_normal{tag}"] = float(ms.stats.norm.cdf((0.0 - mu) / sd))
        summ.append(r)
        g1, g2 = curve_fn(C, case, 1), curve_fn(C, case, 2)
        for cfg, keys in (("S2 engine + loading", ("eng2", "load2")), ("all four", tuple(Z))):
            p = {c: [] for c in ("C2", "C1", "C2_mga", "C1_mga")}
            for s in mrs.SIG_GRID:
                e = {k: (s / 100 * Z[k] if k in keys else np.zeros(1)) for k in Z}
                pen = np.sort(np.broadcast_to(g1(mrs.unusable(1, e["eng1"], e["load1"]))
                                              + g2(mrs.unusable(2, e["eng2"], e["load2"])), (mrs.N_PEN,)))
                for c, thr, f in (("C2", allow, 0), ("C1", 0.0, 0), ("C2_mga", allow, 1), ("C1_mga", 0.0, 1)):
                    p[c].append(float(mrs.surv(bf + f * sh, pen, thr).mean()))
            a = dict(case=case, config=cfg)
            for c, pc in p.items():
                x = ms.crossing(mrs.SIG_GRID, pc, 1 - TARGET)
                a[f"sigma_allow_{c}_pct"] = np.inf if x is None else x
            allw.append(a)
    Sm, Al = pd.DataFrame(summ), pd.DataFrame(allw)
    Sm.to_csv(RES / "AE443_WhatIf200_summary.csv", index=False, float_format="%.6g")
    Al.to_csv(RES / "AE443_WhatIf200_allowable.csv", index=False, float_format="%.4f")
    pd.set_option("display.width", 250)
    print(Sm.T.to_string())
    print(Al.to_string(index=False, float_format=lambda v: f"{v:.3f}"))
    print(f"done in {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
