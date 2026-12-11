"""Nominal trajectory as data: time history and event table for the report (§ Baseline Ascent Profile).

Two bases, Apr 6 2033 (baseline day, C3 and inclination from results/AE443_LaunchPeriod_daily.csv via Mission()):
  noreserve  propellant effects booked on the vehicle (kairos.prop_effects defaults), reserve 0, 100 m/s allowance
             (Adi 2026-12-10; the basis for the report)
  reserve    the code's current baseline_vehicle() / Mission() (250 m/s reserve, no effects), for comparison
Pitch-over rate re-optimised per basis (flight.baseline).

Outputs:
  results/AE443_Nominal_trajectory.csv  one row per integration step: liftoff → MECO (stage 1, 0.1 s), stage-2 burn to
      parking-orbit insertion, TMI burn. The 4 s staging coast and the parking-orbit coast are not recorded (gaps in t).
  results/AE443_Nominal_events.csv      key events with state, plus the margin.
Columns (SI unless the name says otherwise):
  alt_km                  altitude above the spherical Earth (mis.earth.r_m)
  v_inertial_ms           inertial speed;   gamma_inertial_deg  inertial flight-path angle
  v_air_ms, gamma_air_deg air-relative speed and flight-path angle (stage 1 only; atmosphere rotates in-plane)
  q_kPa, mach             stage 1 only (stage-2 drag is neglected in the model)
  thrust_accel_g          T/(m g0), T = min(T_max, 6 g · m)
  axial_load_g            (T − D)/(m g0) (stage 1); = thrust_accel_g in vacuum
  downrange_deg           central angle from the pad in the launch plane
Usage (repo root):  python scripts/nominal_trajectory.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from kairos import flight, prop_effects as pe            # noqa: E402
from kairos.constants import G0                          # noqa: E402
from kairos.mission import Mission                       # noqa: E402
from kairos.vehicle import baseline_vehicle              # noqa: E402

RES = ROOT / "results"
OUT_T = RES / "AE443_Nominal_trajectory.csv"
OUT_E = RES / "AE443_Nominal_events.csv"


def bases():
    return {"noreserve": (baseline_vehicle(), Mission())}    # baseline since 2026-12-10: effects booked, reserve 0,
                                                              # 35 kPa throttle (the old "reserve" basis is retired)


def history(F):
    veh, mis = F["veh"], F["mis"]
    R_e, H = mis.earth.r_m, F["H"]
    T1 = np.minimum(veh.s1.engine.thrust_N, veh.a_cap * H["m"])
    D = H["q"] * veh.aero.s_ref * np.array([veh.aero.cd(M) for M in H["mach"]])
    s1 = pd.DataFrame(dict(phase="stage 1", t_s=H["t"], alt_km=H["h"] / 1e3, v_inertial_ms=H["v_i"],
                           gamma_inertial_deg=np.degrees(np.arctan2(H["vr"], H["vt"])), v_air_ms=H["v"],
                           gamma_air_deg=H["gam"],
                           q_kPa=H["q"] / 1e3, mach=H["mach"], mass_kg=H["m"], thrust_accel_g=T1 / (H["m"] * G0),
                           axial_load_g=(T1 - D) / (H["m"] * G0), downrange_deg=np.degrees(H["phi"])))

    def vac(hist, t0, phase):
        t, r, ph, vr, vt, m = hist[:, 0], hist[:, 1], hist[:, 2], hist[:, 3], hist[:, 4], hist[:, 5]
        T2 = veh.s2.engine.thrust_N
        a = np.maximum(np.minimum(T2, veh.a_cap * m), veh.s2.engine.min_throttle * T2) / (m * G0)
        return pd.DataFrame(dict(phase=phase, t_s=t0 + t, alt_km=(r - R_e) / 1e3, v_inertial_ms=np.hypot(vr, vt),
                                 gamma_inertial_deg=np.degrees(np.arctan2(vr, vt)), mass_kg=m, thrust_accel_g=a,
                                 axial_load_g=a, downrange_deg=np.degrees(ph)))
    s2 = vac(F["B"]["hist"], F["t_ign_s2"], "stage 2 to parking orbit")
    tmi = vac(F["h_tmi"], F["t_tmi_ign"], "TMI burn")
    return pd.concat([s1, s2, tmi], ignore_index=True)


def events(F, T, basis):
    mis = F["mis"]
    s1 = T[T.phase == "stage 1"]
    iq = s1.q_kPa.idxmax()
    rows = [("liftoff", 0.0), ("pitch-over start", float(mis.t_kick_s)),
            ("max q", float(T.t_s[iq])), ("MECO", float(s1.t_s.iloc[-1])), ("stage-2 ignition", F["t_ign_s2"]),
            ("fairing jettison", F["t_jett"]), ("SECO-1 / parking-orbit insertion", F["t_seco"]),
            ("TMI ignition", F["t_tmi_ign"]), ("TMI cutoff (TECO)", F["t_teco"]), ("spacecraft separation", F["t_sep"])]
    out = []
    for name, t in rows:
        r = dict(basis=basis, event=name, t_s=t)
        if np.isfinite(t) and t <= T.t_s.max() + 1e-6 and name != "spacecraft separation":
            k = (T.t_s - t).abs().idxmin()
            if abs(T.t_s[k] - t) < 0.6:
                r.update(T.loc[k, ["phase", "alt_km", "v_inertial_ms", "gamma_inertial_deg", "v_air_ms", "q_kPa", "mach",
                                   "mass_kg", "axial_load_g"]].to_dict())
        out.append(r)
    allow = mis.loss_allow_ms
    out.append(dict(basis=basis, event=f"margin after TMI [m/s] = {F['mrg']:+.1f}; beyond reserve "
                                       f"({mis.reserve_ms:.0f}) {F['mrg_res']:+.1f}; beyond reserve + allowance "
                                       f"({allow:.0f}) {F['mrg_allow']:+.1f}"))
    return out


def main():
    hist, ev = [], []
    for b, (veh, mis) in bases().items():
        F = flight.baseline(veh, mis)
        if b == "noreserve":
            assert abs(F["mrg_res"] - F["mrg"]) < 1e-9          # reserve 0: middle of the triple = after TMI
        T = history(F)
        hist.append(T.assign(basis=b))
        ev += events(F, T, b)
        print(f"{b:9s}: pitch rate {F['KICK']:.4f} deg/s; margin {F['mrg']:+.1f} after TMI, {F['mrg_allow']:+.1f} "
              f"beyond {'allowance' if b == 'noreserve' else 'reserve + allowance'}; MECO T+{F['H']['t'][-1]:.1f} s; "
              f"max q {T.q_kPa.max():.1f} kPa; peak axial {T.axial_load_g.max():.2f} g")
    H = pd.concat(hist, ignore_index=True)
    cols = ["basis", "phase", "t_s", "alt_km", "v_inertial_ms", "gamma_inertial_deg", "v_air_ms", "gamma_air_deg",
            "q_kPa", "mach", "mass_kg", "thrust_accel_g", "axial_load_g", "downrange_deg"]
    H[cols].round(4).to_csv(OUT_T, index=False)
    pd.DataFrame(ev).round(3).to_csv(OUT_E, index=False)
    print(f"wrote {OUT_T.relative_to(ROOT)} ({len(H)} rows), {OUT_E.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
