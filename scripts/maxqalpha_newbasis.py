"""Max q·alpha in KSC design winds on the 2026-12-10 inputs (interim, before the baseline switch in src/), for the
structures max-q·alpha check (MaxQ_Alpha_Limit_Assumptions.md, open item 6).

Vehicle: scripts/engine_out_newbasis.new_vehicle() (budget 12-10 masses, fairing 175 kg, pressurant gas, chilldown
10 kg); mission: finite pitch-over (rate re-optimised), reserve 0, stage-1 max-q throttle 35 kPa (floor 40 %).
Wind method as scripts/maxqalpha.py (kairos.maxqalpha, NASA/TM-2008-215633): open-loop attitude AND throttle schedule
of the no-wind flight, point mass, no load relief, in-plane wind, gust added as an alpha increment.
Days: Apr 6 (baseline) and Apr 28 (worst nominal margin). "unthrottled" rows: same vehicle without the throttle.

Outputs (results/newbasis_2026-12-10/):
  maxqalpha_cases.csv     every case: peak q·alpha and the flight state there (t, h, q, alpha, Mach, mass, thrust,
                          drag, n_x)
  maxqalpha_history.csv   q, alpha, q·alpha vs time for no wind and the worst headwind / tailwind cases
  maxqalpha_states.csv    no-wind max-q and MECO states (both days)
Usage (repo root): python scripts/maxqalpha_newbasis.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from kairos import flight, maxqalpha as mq, wind                  # noqa: E402
from kairos.constants import G0                                   # noqa: E402
from kairos.mission import Mission                                # noqa: E402
from engine_out_newbasis import new_vehicle, Q_LIM_PA, OUT        # noqa: E402

H_REF_KM = np.arange(6.0, 16.01, 0.5)
GUST_WIDTH_M = 300.0
DIRS = {"headwind": -1.0, "tailwind": +1.0}
DAYS = {"Apr 6": "2033-04-06", "Apr 28": "2033-04-28"}


def missions():
    daily = pd.read_csv(ROOT / "results" / "AE443_LaunchPeriod_daily.csv").set_index("date")
    return {d: (float(daily.loc[k, "inc_deg"]), float(daily.loc[k, "C3_km2s2"])) for d, k in DAYS.items()}


def thrust_of(H0, veh):
    tm = 0.5 * (H0["t"][1:] + H0["t"][:-1])
    T = -np.diff(H0["m"]) / np.maximum(np.diff(H0["t"]), 1e-12) * veh.s1.engine.c_ms
    return lambda t: float(np.interp(t, tm, T))


def state(H0, veh, Thr, t, q_Pa, mach, alpha=0.0):
    m = float(np.interp(t, H0["t"], H0["m"]))
    T = min(Thr(t), veh.s1.engine.thrust_N)
    D = q_Pa * veh.aero.s_ref * veh.aero.cd(mach)
    return dict(t_s=t, mass_t=m / 1e3, thrust_MN=T / 1e6, throttle=T / veh.s1.engine.thrust_N, drag_kN=D / 1e3,
                cd=veh.aero.cd(mach), n_x_g=(T - D) / (m * G0), mach=mach, q_kPa=q_Pa / 1e3, alpha_deg=alpha)


def run(day, inc, c3, throttled):
    veh = new_vehicle()
    mis = Mission(inc_deg=inc, c3_km2s2=c3, reserve_ms=0.0, q_limit_Pa=Q_LIM_PA if throttled else None)
    F = flight.baseline(veh, mis)
    H0 = mq.nominal(veh, mis, F["KICK"])
    Thr = thrust_of(H0, veh)
    basis = "throttled 35 kPa" if throttled else "unthrottled"
    rows, hist = [], {}

    def add(case, direction, pct, h_ref, Hw, gust, h_gust):
        s = mq.peak(Hw)
        g = mq.peak(Hw, gust, h_gust, GUST_WIDTH_M) if gust else s
        i = int(np.argmax(Hw["q"]))
        r = dict(day=day, basis=basis, case=case, direction=direction, pct=pct, h_ref_km=h_ref, gust_ms=gust,
                 qa_steady_kPa_deg=s["qa"], qa_kPa_deg=g["qa"], h_km=g["h"] / 1e3, maxq_kPa=Hw["q"][i] / 1e3,
                 t_maxq_s=Hw["t"][i])
        r.update(state(H0, veh, Thr, g["t"], g["q"], g["mach"], g["alpha"]))
        rows.append(r)
        return Hw, g

    Z = mq.fly_wind(veh, mis, H0, lambda h: 0.0)
    add("no wind", "-", np.nan, np.nan, Z, 0.0, None)
    hist["no wind"] = (Z, 0.0, None)
    for d, sgn in DIRS.items():
        for pct in wind.KSC_ENVELOPE:
            Hw = mq.fly_wind(veh, mis, H0, lambda h, p=pct: wind.envelope(h, p), sgn)
            add("envelope", d, pct, np.nan, Hw, mq.ENVELOPE_GUST_MS, None)
            if pct == 95:
                hist[f"envelope 95 % {d}"] = (Hw, mq.ENVELOPE_GUST_MS, None)
        best = None
        for h_ref in H_REF_KM:
            sin_g = float(np.sin(np.radians(np.interp(h_ref * 1e3, H0["h"], H0["gam"]))))
            Hw = mq.fly_wind(veh, mis, H0, wind.synthetic(h_ref * 1e3, sin_g), sgn)
            _, g = add("synthetic", d, 95, h_ref, Hw, mq.SYNTHETIC_GUST_MS, h_ref * 1e3)
            if best is None or g["qa"] > best[0]:
                best = (g["qa"], Hw, h_ref)
        hist[f"synthetic 95 % {d} (h_ref {best[2]:.1f} km)"] = (best[1], mq.SYNTHETIC_GUST_MS, best[2] * 1e3)

    # no-wind max-q and MECO states
    i = int(np.argmax(H0["q"]))
    st = [dict(day=day, basis=basis, event="max q (no wind)", h_km=H0["h"][i] / 1e3,
               **state(H0, veh, Thr, float(H0["t"][i]), float(H0["q"][i]), float(H0["mach"][i])))]
    mf = float(H0["m"][-1])
    T_bo = min(Thr(float(H0["t"][-2])), veh.s1.engine.thrust_N)
    st.append(dict(day=day, basis=basis, event="MECO", t_s=float(H0["t"][-1]), h_km=H0["h"][-1] / 1e3, mass_t=mf / 1e3,
                   thrust_MN=T_bo / 1e6, throttle=T_bo / veh.s1.engine.thrust_N, n_x_g=T_bo / (mf * G0),
                   s2_stack_t=veh.m0_2 / 1e3, interstage_P_MN=veh.m0_2 * T_bo / mf / 1e6,
                   interstage_N_mm=veh.m0_2 * T_bo / mf / (2 * np.pi * 2.25) / 1e3))
    H = []
    if day == "Apr 6":
        for name, (Hw, gust, h_g) in hist.items():
            al = Hw["alpha"].copy()
            if gust:
                k = np.ones_like(al, bool) if h_g is None else (Hw["h"] >= h_g) & (Hw["h"] <= h_g + GUST_WIDTH_M)
                al[k] += np.sign(al[k]) * mq.gust_alpha_deg(Hw["v"][k], gust)
            H.append(pd.DataFrame(dict(basis=basis, case=name, t_s=Hw["t"], h_km=Hw["h"] / 1e3, q_kPa=Hw["q"] / 1e3,
                                       alpha_deg=al, qa_kPa_deg=Hw["q"] / 1e3 * np.abs(al), mach=Hw["mach"])))
    print(f"{day} {basis}: rate {F['KICK']:.4f} deg/s, margin after TMI {F['mrg']:+.1f}", flush=True)
    return rows, st, H


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows, states, hist = [], [], []
    for day, (inc, c3) in missions().items():
        for thr in (True, False):
            r, s, h = run(day, inc, c3, thr)
            rows += r; states += s; hist += h
    df, S = pd.DataFrame(rows), pd.DataFrame(states)
    df.to_csv(OUT / "maxqalpha_cases.csv", index=False)
    S.to_csv(OUT / "maxqalpha_states.csv", index=False)
    pd.concat(hist, ignore_index=True).round(4).to_csv(OUT / "maxqalpha_history.csv", index=False)
    pd.set_option("display.width", 250)
    for (day, basis), g in df.groupby(["day", "basis"]):
        for case in ("envelope", "synthetic"):
            for d in DIRS:
                sub = g[(g.case == case) & (g.direction == d) & ((g.pct == 95) | (case == "synthetic"))]
                w = sub.loc[sub.qa_kPa_deg.idxmax()]
                print(f"{day:6s} {basis:16s} {case:9s} {d:8s}: {w.qa_kPa_deg:6.1f} kPa·deg (steady {w.qa_steady_kPa_deg:6.1f})"
                      f" at T+{w.t_s:.1f} s, {w.h_km:.1f} km, q {w.q_kPa:.1f} kPa, alpha {w.alpha_deg:+.2f} deg, "
                      f"Mach {w.mach:.2f}, max q {w.maxq_kPa:.1f} kPa, n_x {w.n_x_g:.2f} g, throttle {w.throttle:.2f}")
    print(S.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
