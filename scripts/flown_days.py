"""Flown margin after TMI on the named launch-period days (report tables): each day flown at its own C3 and
parking inclination with flight.baseline(). The daily table (AE443_LaunchPeriod_daily.csv) interpolates capability in
inclination and reads about 1 m/s high; quote these values for named days.

    python scripts/flown_days.py   ->  results/AE443_LaunchPeriod_flown_days.csv
"""
import sys, time
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1] / "src"))
import pandas as pd
from multiprocessing import Pool
from kairos import flight
from kairos.mission import Mission

DAYS = ["2033-04-06", "2033-04-16", "2033-04-26", "2033-04-28", "2033-05-06", "2033-05-16", "2033-05-23"]

def fly(date):
    d = pd.read_csv("results/AE443_LaunchPeriod_daily.csv").set_index("date").loc[date]
    F = flight.baseline(mis=Mission(inc_deg=float(d.inc_deg), c3_km2s2=float(d.C3_km2s2)))
    return date, float(d.inc_deg), float(d.C3_km2s2), F["mrg"], F["left"], float(d.margin_beyond_TMI_ms)

if __name__ == "__main__":
    t0 = time.time()
    with Pool(4) as p:
        rows = p.map(fly, DAYS)
    df = pd.DataFrame(rows, columns=["date", "inc_deg", "C3", "margin_flown_ms", "left_kg", "margin_daily_interp_ms"])
    df.to_csv("results/AE443_LaunchPeriod_flown_days.csv", index=False)
    print(df.round(2).to_string(index=False)); print(f"{time.time() - t0:.0f} s")
