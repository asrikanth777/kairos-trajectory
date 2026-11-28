"""Stage-2 planetary protection, steps 1-4 (first-encounter B-plane mapping) for every in-period launch day.

Reads results/AE443_LaunchPeriod_daily.csv (date, launch_UTC, tof_d), writes results/AE443_PP_bplane.csv.
Model and assumptions: src/kairos/planetary_protection.py docstring.

    python scripts/pp_bplane.py            # all in-period days
    python scripts/pp_bplane.py 2033-04-06 # one day, printed in full
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from kairos import planetary_protection as pp  # noqa: E402

DAILY = ROOT / "results" / "AE443_LaunchPeriod_daily.csv"
OUT = ROOT / "results" / "AE443_PP_bplane.csv"


def run(days):
    rows = []
    for _, d in days.iterrows():
        s = pp.day_summary(pp.launch_datetime(d.date, d.launch_UTC), int(d.tof_d))
        K = s["K_km_per_ms"]
        rows.append(dict(date=d.date, launch_UTC=d.launch_UTC, tof_d=int(d.tof_d), arrival=d.arrival,
                         C3_km2s2=s["C3_km2s2"], C3_csv=d.C3_km2s2,
                         vinf_arr_kms=s["vinf_arr_kms"], vinf_arr_csv=d.vinf_arr_kms,
                         closure_km=s["closure_km"], b_km=s["b_km"],
                         **{f"K_{a}{x}_km_per_ms": K[ia, j] for ia, a in enumerate("TR") for j, x in enumerate("xyz")},
                         sv_max_km_per_ms=s["sv_max_km_per_ms"], sv_min_km_per_ms=s["sv_min_km_per_ms"],
                         dv_for_one_b_ms=s["dv_for_one_b_ms"], tmi_factor=s["tmi_factor"],
                         dv_tmi_for_one_b_ms=s["dv_for_one_b_ms"] / s["tmi_factor"]))
    return pd.DataFrame(rows)


def main(argv):
    daily = pd.read_csv(DAILY)
    if len(argv) > 1:
        r = run(daily[daily.date == argv[1]]).iloc[0]
        print(r.to_string())
        return
    df = run(daily[daily.in_period])
    df.to_csv(OUT, index=False, float_format="%.6g")
    print(f"wrote {OUT.name}: {len(df)} days")
    cols = ["date", "tof_d", "vinf_arr_kms", "closure_km", "b_km", "sv_max_km_per_ms", "sv_min_km_per_ms",
            "dv_for_one_b_ms", "dv_tmi_for_one_b_ms"]
    print(df[cols].iloc[[0, len(df) // 2, -1]].to_string(index=False, float_format=lambda x: f"{x:.4g}"))
    print("\nranges over the period:")
    for c in cols[2:]:
        print(f"  {c:22s} {df[c].min():.4g} .. {df[c].max():.4g}")
    print(f"  max |vinf - csv|       {np.abs(df.vinf_arr_kms - df.vinf_arr_csv).max():.2e} km/s")
    print(f"  max |C3 - csv|         {np.abs(df.C3_km2s2 - df.C3_csv).max():.2e} km^2/s^2")


if __name__ == "__main__":
    main(sys.argv)
