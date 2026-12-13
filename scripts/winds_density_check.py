"""Winds and density vs the 100 m/s unmodelled-loss allowance (2026-12-13; Adi: check, not a margin-MC input).

The CDR report (§C dispersions) says winds and density are not dispersed because the 100 m/s allowance covers them.
This script measures their margin-after-TMI effect so that sentence has a number behind it.

Assumptions (stated; Adi reviews after the run):
  * Winds: KSC NASA/TM-2008-215633 (kairos.wind): scalar envelope (Table 2-72) applied at every altitude at once
    (not a physical profile: an upper bound on the integrated effect), percentiles 50/75/90/95/99, and the 95 %
    synthetic profiles (§2.4.5, h_ref 6–16 km). In-plane head- or tailwind only; no crosswind (yaw), no gust (a
    loads item, negligible for performance). Wind acts in stage 1 only (above ~80 km at MECO; the 4 s coast ignores it).
  * Stage 1 in wind: kairos.maxqalpha.fly_wind: open-loop no-wind attitude program AND throttle schedule, point mass,
    no load relief. Stage 2 re-solves its guidance from the wind-changed burnout state (as in the dispersion MC).
  * Density: US76 density times (1 + d) at every altitude (speed of sound unchanged). d scanned ±5/10/15/20 %: no
    sourced KSC density dispersion in the repo (a TM-2008-215633 / Range Reference Atmosphere percentile would pin it:
    open). Density runs fly stage1.fly: the 35 kPa max-q throttle re-throttles closed-loop on the actual q; attitude =
    the nominal pitch-over rate (policy (a) knows thrust only, not density).
  * Each effect is measured against the same integrator with no perturbation (fly_wind with zero wind; stage1.fly with
    d = 0), so integrator differences cancel.
  * Days: Apr 6 (baseline) and Apr 26 (worst day). Nominal pitch rate from eo.best_kick.
Outputs: results/AE443_WindDensity_cases.csv. Usage (repo root): python scripts/winds_density_check.py (~5 min).
"""
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from kairos import ascent, atmosphere, engine_out as eo, maxqalpha as mq, stage1, wind   # noqa: E402
from kairos.mission import Mission                                                         # noqa: E402
from kairos.vehicle import baseline_vehicle                                                # noqa: E402
from kairos.tmi import fb_loss                                                             # noqa: E402

RES = ROOT / "results"
DAYS = {"Apr 6": "2033-04-06", "Apr 26": "2033-04-26"}
DIRS = {"headwind": -1.0, "tailwind": +1.0}
PCTS = (50, 75, 90, 95, 99)
H_REF_KM = np.arange(6.0, 16.01, 2.0)
DENS = (-0.20, -0.15, -0.10, -0.05, 0.05, 0.10, 0.15, 0.20)
COMBO = ((95, -0.10), (95, 0.10), (99, -0.20), (99, 0.20))   # (envelope pct, density d), headwind and tailwind


def density_model(d):
    """Register and return the name of US76 with density x (1 + d)."""
    name = f"us76_rho{d:+.2f}"
    if name not in atmosphere.MODELS:
        base = atmosphere.MODELS["us76"]

        def f(h, base=base, k=1.0 + d):
            rho, a = base(h)
            return rho * k, a
        atmosphere.MODELS[name] = f
    return name


def margin(R, mis, c3):
    if R is None:
        return np.nan
    return float(R["dv_avail"] - eo.ascent.tmi_dv(R["r_t"], c3, mis.earth.mu) - fb_loss(c3))


def from_burnout(veh, mis, rate, H0, y_bo, c3):
    """Margin after TMI when stage 1 ends at y_bo instead of H0's burnout state."""
    H = dict(H0)
    H["y"] = np.asarray(y_bo, float)
    try:
        R = ascent.fly(veh, mis, rate, H=H, guess=eo.flight.baseline_guess())
    except RuntimeError:
        R = None
    return margin(R, mis, c3), (None if R is None else R)


def main():
    t0 = time.time()
    eo.init_worker()
    veh = baseline_vehicle()
    daily = pd.read_csv(RES / "AE443_LaunchPeriod_daily.csv").set_index("date")
    rows = []
    for day, date in DAYS.items():
        inc, c3 = float(daily.loc[date, "inc_deg"]), float(daily.loc[date, "C3_km2s2"])
        mis = Mission(inc_deg=inc)
        R0, rate = eo.best_kick(veh, mis)
        m_nom = margin(R0, mis, c3)

        def add(group, case, direction, pct, h_ref, dens, m, m_ref, Hw=None):
            r = dict(day=day, group=group, case=case, direction=direction, pct=pct, h_ref_km=h_ref, density_frac=dens,
                     margin_ms=m, dmargin_ms=m - m_ref, margin_nominal_ms=m_nom, rate_deg_s=rate)
            if Hw is not None:
                r.update(maxq_kPa=float(Hw["q"].max() / 1e3), meco_h_km=float(Hw["h"][-1] / 1e3))
            rows.append(r)

        def wind_set(mis_, H0_, m_ref_, group, dens):
            for d, sgn in DIRS.items():
                for pct in (PCTS if dens == 0 else [p for p, dd in COMBO if dd == dens]):
                    Hw = mq.fly_wind(veh, mis_, H0_, lambda h, p=pct: wind.envelope(h, p), sgn)
                    add(group, "envelope", d, pct, np.nan, dens, from_burnout(veh, mis_, rate, H0_, Hw["y"], c3)[0],
                        m_ref_, Hw)
                if dens != 0:
                    continue
                for h_ref in H_REF_KM:
                    sin_g = float(np.sin(np.radians(np.interp(h_ref * 1e3, H0_["h"], H0_["gam"]))))
                    Hw = mq.fly_wind(veh, mis_, H0_, wind.synthetic(h_ref * 1e3, sin_g), sgn)
                    add(group, "synthetic 95 %", d, 95, h_ref, dens,
                        from_burnout(veh, mis_, rate, H0_, Hw["y"], c3)[0], m_ref_, Hw)

        # --- winds (reference: fly_wind with zero wind)
        H0 = stage1.fly(veh, mis, rate)
        Z = mq.fly_wind(veh, mis, H0, lambda h: 0.0)
        m_ref = from_burnout(veh, mis, rate, H0, Z["y"], c3)[0]
        add("check", "fly_wind, no wind", "-", np.nan, np.nan, 0.0, m_ref, m_nom, Z)
        wind_set(mis, H0, m_ref, "wind", 0.0)
        print(f"{day}: winds done ({time.time() - t0:.0f} s)", flush=True)

        # --- density (closed-loop throttle, nominal rate; reference = the nominal flight)
        for dens in DENS:
            misd = Mission(inc_deg=inc, atm=density_model(dens))
            Rd = eo.run(veh, misd, rate)
            add("density", "US76 x (1+d)", "-", np.nan, np.nan, dens, margin(Rd, misd, c3), m_nom,
                None if Rd is None else dict(q=Rd["H"]["q"], h=Rd["H"]["h"]))
        print(f"{day}: density done ({time.time() - t0:.0f} s)", flush=True)

        # --- wind + density together (reference: zero wind on the nominal-density fly_wind)
        for dens in sorted({dd for _, dd in COMBO}):
            misd = Mission(inc_deg=inc, atm=density_model(dens))
            H0d = stage1.fly(veh, misd, rate)
            wind_set(misd, H0d, m_ref, "wind + density", dens)
        print(f"{day}: combined done ({time.time() - t0:.0f} s)", flush=True)

    df = pd.DataFrame(rows)
    df.to_csv(RES / "AE443_WindDensity_cases.csv", index=False, float_format="%.4f")
    pd.set_option("display.width", 220)
    show = ["day", "group", "case", "direction", "pct", "h_ref_km", "density_frac", "dmargin_ms", "maxq_kPa"]
    print(df[show].to_string(index=False, float_format=lambda v: f"{v:.2f}"))
    print(f"{time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
