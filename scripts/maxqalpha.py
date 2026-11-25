"""Stage-1 max q·α in KSC design winds (docs/maxqalpha_2026-11-25.md). Baseline vehicle and mission (LC-48, finite
pitch-over); wind data and construction in kairos.wind (NASA/TM-2008-215633).

Cases, each as headwind (wind blowing toward the pad, sign -1) and tailwind (+1):
  envelope    Table 2-72 envelope at every altitude, percentiles 50/75/90/95/99; 9 m/s gust at the worst altitude
  synthetic   95 % envelope peak at a reference altitude 6-16 km, 0.85 × 99 % buildup below, envelope above;
              7.65 m/s gust with its base at the reference altitude (300 m wide)

Writes results/AE443_MaxQAlpha_cases.csv. Run: python scripts/maxqalpha.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from kairos import flight, maxqalpha as mq, wind  # noqa: E402
from kairos.mission import Mission  # noqa: E402
from kairos.vehicle import baseline_vehicle  # noqa: E402

OUT = ROOT / "results" / "AE443_MaxQAlpha_cases.csv"
H_REF_KM = np.arange(6.0, 16.01, 0.5)
GUST_WIDTH_M = 300.0          # widest classical gust; peak q·α does not depend on width in this point-mass model
DIRS = {"headwind": -1.0, "tailwind": +1.0}


def row(case, direction, pct, h_ref, Hw, gust, h_gust):
    s = mq.peak(Hw)
    g = mq.peak(Hw, gust, h_gust, GUST_WIDTH_M) if gust else s
    i = int(np.argmax(Hw["q"]))
    return dict(case=case, direction=direction, pct=pct, h_ref_km=h_ref, gust_ms=gust,
                qa_steady_kPa_deg=s["qa"], qa_kPa_deg=g["qa"], t_s=g["t"], h_km=g["h"] / 1e3, alpha_deg=g["alpha"],
                q_at_peak_kPa=g["q"] / 1e3, mach=g["mach"], maxq_kPa=Hw["q"][i] / 1e3, t_maxq_s=Hw["t"][i])


def main():
    veh, mis = baseline_vehicle(), Mission()
    F = flight.baseline(veh, mis)
    H0 = mq.nominal(veh, mis, F["KICK"])
    rows = []
    Z = mq.fly_wind(veh, mis, H0, lambda h: 0.0)
    rows.append(row("no wind", "-", np.nan, np.nan, Z, 0.0, None))
    for d, sgn in DIRS.items():
        for pct in wind.KSC_ENVELOPE:
            Hw = mq.fly_wind(veh, mis, H0, lambda h, p=pct: wind.envelope(h, p), sgn)
            rows.append(row("envelope", d, pct, np.nan, Hw, mq.ENVELOPE_GUST_MS, None))
        for h_ref in H_REF_KM:
            sin_g = float(np.sin(np.radians(np.interp(h_ref * 1e3, H0["h"], H0["gam"]))))
            Hw = mq.fly_wind(veh, mis, H0, wind.synthetic(h_ref * 1e3, sin_g), sgn)
            rows.append(row("synthetic", d, 95, h_ref, Hw, mq.SYNTHETIC_GUST_MS, h_ref * 1e3))
    df = pd.DataFrame(rows)
    df.to_csv(OUT, index=False)
    pd.set_option("display.width", 200)
    print(df.round(2).to_string(index=False))
    for case in ("envelope", "synthetic"):
        sub = df[(df.case == case) & ((df.pct == 95) | (case == "synthetic"))]
        w = sub.loc[sub.qa_kPa_deg.idxmax()]
        print(f"worst {case} (95 %): {w.qa_kPa_deg:.0f} kPa·deg ({w.direction}, h_ref {w.h_ref_km} km), "
              f"steady {w.qa_steady_kPa_deg:.0f}, α {w.alpha_deg:.2f}° at T+{w.t_s:.1f} s, {w.h_km:.2f} km, "
              f"Mach {w.mach:.2f}; max q {w.maxq_kPa:.1f} kPa")
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
