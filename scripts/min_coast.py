"""Minimum parking-orbit coast study: what a SECO-1 -> TMI-ignition minimum does to the launch period and daily windows.

Why: the PDR propulsion ConOps (slide 31) needs ~5 min for the RCS to turn the stack to TMI attitude after SECO-1 and
starts the TMI sequence (settle, helium top-up, chill-down, start) at TMI-5:00, i.e. ~10 min SECO-1 -> ignition if the
two are sequential. The 2026-11-03 period used a 5 min minimum to the IMPULSIVE TMI point (= 4.24 min to ignition).

Threshold T [min] is SECO-1 -> finite-burn ignition; the geometry code works to the impulsive point, so it is called
with T + TMI_LEAD_MIN (kairos.launch_period). Two strategies per day and threshold:

  A  orbit-0 only: re-run the day solution with the new minimum (it may pick another plane / pass, i.e. another
     launch time and inclination); daily window = 10 m/s budget window with coast >= T at every instant.
  B  orbit 0 or orbit 1: keep the 2026-11-03 day solution; any launch instant whose orbit-0 coast is < T burns on the
     next orbit instead (coast + one period). Window = 10 m/s budget window with no coast test. The orbit-1 Δv
     penalty is 0.1-0.8 m/s (results/AE443_MissedPass.csv, d_tmi_vs_N0_ms), not applied here: it is below the
     rounding of the margin column. Orbit 1 as the planned burn uses up the one extra orbit the avionics batteries
     are sized for (PDR slide 70), and the missed-pass contingency then becomes orbit 2.

Outputs: results/AE443_MinCoast_days.csv (day x threshold), results/AE443_MinCoast_summary.csv (per threshold).
Usage (repo root):  python scripts/min_coast.py      (~2 min on 8 workers; KAIROS_WORKERS)
"""
import datetime as dtm
import multiprocessing as mp
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from kairos import launch_period as lp  # noqa: E402
from kairos.ephemeris import ensure_kernel  # noqa: E402
from kairos.transfer import EPHEMERIS  # noqa: E402

OUT_DAYS = ROOT / "results" / "AE443_MinCoast_days.csv"
OUT_SUM = ROOT / "results" / "AE443_MinCoast_summary.csv"
N_WORKERS = int(os.environ.get("KAIROS_WORKERS", 8))

T_BASE_IGN = lp.MIN_COAST_MIN - lp.TMI_LEAD_MIN                      # 4.24 min: the 2026-11-03 rule
THRESHOLDS_IGN = (round(T_BASE_IGN, 2), 5.0, 6.0, 7.0, 8.0, 9.0, 10.0, 11.0, 12.0)
DAYS = [dtm.date(2033, 3, 10) + dtm.timedelta(days=k) for k in range(80)]   # same span as the notebook


def _window(r, min_coast_imp):
    """Scan, window bounds [min] (budget, coast test = min_coast_imp or None) and coast at open / optimal / close."""
    sc, _ = lp.window_scan(r)
    ok = lp.window_ok(sc, lp.WINDOW_BUDGET_MS, min_coast_imp)
    lo, hi = lp.contiguous(sc, ok)
    dt, coast = sc[:, 0] / 60, sc[:, 4]
    inwin = (dt >= lo) & (dt <= hi) & ok
    return sc, lo, hi, inwin, coast


def one_day(day):
    ensure_kernel(EPHEMERIS)
    base = lp.day_solution(day)
    ops = lp.converged_opportunities(day)
    rows = []
    sc_b, _ = lp.window_scan(base)
    for T in THRESHOLDS_IGN:
        t_imp = T + lp.TMI_LEAD_MIN
        # --- A: orbit-0 only, re-pick the opportunity (each opportunity converged on its own epoch)
        cand = [o for o in ops if o["flight_ok"] and o["coast_min"] >= t_imp]
        a = None
        if cand:
            p = min(cand, key=lambda o: o["coast_min"])
            a = lp.solution(day, p["tof"], p["utc"], p)
        if a is None:
            A = dict(A_found=False)
        else:
            _, lo, hi, inwin, coast = _window(a, t_imp)
            A = dict(A_found=True, A_in_period=a["in_period"], A_pass=a["pass_"], A_launch_UTC=a["utc"].strftime("%H:%M:%S"),
                     A_shift_min=(a["utc"] - base["utc"]).total_seconds() / 60, A_inc_deg=a["inc"],
                     A_flight_az_deg=a["faz"], A_coast_ign_min=a["coast"] - lp.TMI_LEAD_MIN,
                     A_margin_all_ms=a["m_all"], A_window_min=hi - lo)
        # --- B: keep the baseline solution, orbit 1 where orbit 0 is too short
        ok_nocoast = lp.window_ok(sc_b, lp.WINDOW_BUDGET_MS, None)
        lo, hi = lp.contiguous(sc_b, ok_nocoast)
        dt, coast = sc_b[:, 0] / 60, sc_b[:, 4]
        inwin = (dt >= lo) & (dt <= hi)
        short = inwin & (coast < t_imp)
        i0 = int(np.argmin(abs(sc_b[:, 0])))
        ok0 = ok_nocoast & (coast >= t_imp)
        lo0, hi0 = lp.contiguous(sc_b, ok0)
        B = dict(B_window_min=hi - lo, B_orbit1_min=float(short.sum()) * 0.5,   # 30 s scan step
                 B_optimal_needs_orbit1=bool(coast[i0] < t_imp),
                 B_orbit0_window_min=hi0 - lo0,
                 B_coast_ign_open_min=float(coast[np.argmin(abs(dt - lo))]) - lp.TMI_LEAD_MIN,
                 B_coast_ign_close_min=float(coast[np.argmin(abs(dt - hi))]) - lp.TMI_LEAD_MIN)
        rows.append(dict(date=base["date"], base_in_period=base["in_period"], T_ign_min=T,
                         base_coast_ign_min=base["coast"] - lp.TMI_LEAD_MIN, base_margin_all_ms=base["m_all"],
                         **A, **B))
    return rows


def summarise(df):
    out = []
    for T, g in df.groupby("T_ign_min"):
        gb = g[g.base_in_period]
        ga = g[g.A_found & g.A_in_period.fillna(False).astype(bool)]
        a_dates = sorted(ga.date)
        moved = gb[gb.A_found & (gb.A_shift_min.abs() > 1)]
        out.append(dict(
            T_ign_min=T,
            A_period_days=len(ga), A_first=a_dates[0] if a_dates else "", A_last=a_dates[-1] if a_dates else "",
            A_days_relaunched=len(moved),
            A_min_window_min=ga.A_window_min.min(), A_worst_margin_all_ms=ga.A_margin_all_ms.min(),
            B_period_days=len(gb), B_days_optimal_on_orbit1=int(gb.B_optimal_needs_orbit1.sum()),
            B_days_any_orbit1=int((gb.B_orbit1_min > 0).sum()),
            B_min_orbit0_window_min=gb.B_orbit0_window_min.min(),
            B_min_window_min=gb.B_window_min.min()))
    return pd.DataFrame(out)


def main():
    t0 = time.time()
    ensure_kernel(EPHEMERIS)
    with mp.get_context("spawn").Pool(N_WORKERS) as pool:
        rows = [r for day_rows in pool.map(one_day, DAYS) for r in day_rows]
    df = pd.DataFrame(rows)
    df.to_csv(OUT_DAYS, index=False, float_format="%.3f")
    s = summarise(df)
    s.to_csv(OUT_SUM, index=False, float_format="%.1f")
    pd.set_option("display.width", 250)
    print(s.to_string(index=False))
    print(f"wrote {OUT_DAYS.name}, {OUT_SUM.name} in {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
