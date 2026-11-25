"""Missed-pass TMI for every day of the launch period (kairos.missed_pass). TRAJ-RISK-008, entrance criterion T12.

For each in-period day of results/AE443_LaunchPeriod_daily.csv and each launch time (optimal, window open, window
close): build the parking plane at liftoff from the pad and the asymptote (as LaunchPeriod §4b), insert at
T_INS_S / ASCENT_ARC_DEG, coast with J2 node and argument-of-latitude drift, and find the minimum-Δv TMI burn on
orbit N = 0..N_MAX. The asymptote (RLA, DLA) and C3 follow the departure epoch: Lambert at each burn epoch with the
day's TOF held (kairos.transfer), ICRF -> true-of-date with astropy. A second pass with linear interpolation between
daily CSV rows (the first version of this script) is kept as a column for comparison.

Margins are anchored to the daily CSV (LaunchPeriod) and moved by increments computed here:
    margin(case, N) = margin_csv(optimal) + [dv_avail(i_case) - dv_avail(i_opt)] - [TMI(case, N) - TMI(opt, 0)]
with TMI = impulsive Δv + finite-burn loss (kairos.tmi.fb_loss). Boil-off is not modelled: the output gives the
propellant mass that would use up the remaining margin (kairos.missed_pass.dv_per_kg) for fluids to compare against.

Outputs: results/AE443_MissedPass.csv (one row per day x launch time x N).
Usage (repo root):  python scripts/missed_pass.py
"""
import sys
import time
import datetime as dtm
import multiprocessing as mproc
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
N_WORKERS = int(__import__('os').environ.get('KAIROS_WORKERS', 8))   # each worker holds a full model; 32 at once ran the machine out of memory
sys.path.insert(0, str(ROOT / "src"))
from kairos import missed_pass as mp  # noqa: E402
from kairos.constants import E2_WGS84  # noqa: E402
from kairos.tmi import fb_loss, dv_avail  # noqa: E402
from kairos import transfer  # noqa: E402

DAILY_CSV = ROOT / "results" / "AE443_LaunchPeriod_daily.csv"
OUT_CSV = ROOT / "results" / "AE443_MissedPass.csv"

H_PARK_M = 250e3
A_M = mp.R_E + H_PARK_M
PAD_LAT_GD, PAD_LON = 28.60833, -80.60444
PAD_LAT_GC = np.degrees(np.arctan((1 - E2_WGS84) * np.tan(np.radians(PAD_LAT_GD))))
SID_DEG_S = 360.98564736629 / 86400.0
T_INS_S = 470.6          # SECO-1 [s after liftoff]: Stage2Sim 470.6 s at i 54.6, 465.0 s due east (run 2026-11-13)
ASCENT_ARC_DEG = 15.5    # inertial arc pad -> insertion [deg] = LaunchPeriod ASCENT_ARC; Stage2Sim 15.50 / 15.74 (due east)
N_MAX = 3
M_DRY_KG, ISP2_S = 10173.72, 365.0   # S2 dry incl. payload + adapter (Charlie), S2 Isp (propulsion 2026-11-03)
RESERVE_MS, ALLOW_MS = 250.0, 100.0


def _icrf_to_tod_matrix(t_utc):
    """Rotation ICRF -> true equator and equinox of date at t_utc (astropy TETE; fixed over a day to < 1e-6 rad)."""
    import warnings
    from erfa import ErfaWarning
    warnings.simplefilter("ignore", ErfaWarning)
    from astropy.utils import iers
    iers.conf.auto_download = False
    iers.conf.iers_degraded_accuracy = "ignore"
    iers.conf.auto_max_age = None   # as kairos.launch_geometry: bundled table, downloads off
    from astropy.time import Time
    from astropy.coordinates import SkyCoord, TETE
    import astropy.units as u
    T = Time(t_utc, scale="utc")
    cols = []
    for v in np.eye(3):
        c = SkyCoord(x=v[0], y=v[1], z=v[2], representation_type="cartesian", frame="icrs").transform_to(TETE(obstime=T))
        c.representation_type = "cartesian"
        cols.append([c.x.value, c.y.value, c.z.value])
    return np.array(cols).T


def _gast_deg(t_utc):
    from astropy.time import Time
    import astropy.units as u
    return Time(t_utc, scale="utc").sidereal_time("apparent", model="IAU2006A", longitude=0 * u.deg).deg


class Asymptote:
    """Departure asymptote (ICRF unit vector) and C3 [m^2/s^2] vs UTC, linear between daily-CSV launch times."""

    def __init__(self, daily):
        t = [dtm.datetime.fromisoformat(f"{d}T{u}") for d, u in zip(daily.date, daily.launch_UTC)]
        self.t0 = t[0]
        self.ts = np.array([(x - self.t0).total_seconds() for x in t])
        a, d = np.radians(daily.RLA_deg.to_numpy()), np.radians(daily.DLA_deg.to_numpy())
        self.s = np.c_[np.cos(d) * np.cos(a), np.cos(d) * np.sin(a), np.sin(d)]
        self.c3 = daily.C3_km2s2.to_numpy() * 1e6

    def at(self, t_utc):
        x = (t_utc - self.t0).total_seconds()
        s = np.array([np.interp(x, self.ts, self.s[:, k]) for k in range(3)])
        return s / np.linalg.norm(s), float(np.interp(x, self.ts, self.c3))


class LambertAsymptote:
    """Departure asymptote (ICRF unit vector) and C3 [m^2/s^2] by Lambert at the burn epoch, TOF held at the day's
    value (kairos.transfer.traj): what a missed pass actually targets (arrival slips with the departure)."""

    def __init__(self, tof_d):
        self.tof = int(tof_d)

    def at(self, t_utc):
        tr = transfer.traj(transfer.jd_utc(t_utc), self.tof)
        a, d = np.radians(tr["RLA"]), np.radians(tr["DLA"])
        return np.array([np.cos(d) * np.cos(a), np.cos(d) * np.sin(a), np.sin(d)]), float(tr["C3"]) * 1e6


def solve_case(t_launch, asym, M, gast0_deg, t_gast0):
    """Parking plane at liftoff t_launch and the best TMI burn on orbits N = 0..N_MAX."""
    gast = gast0_deg + SID_DEG_S * (t_launch - t_gast0).total_seconds()
    L = np.radians(gast + PAD_LON)
    la = np.radians(PAD_LAT_GC)
    p_hat = np.array([np.cos(la) * np.cos(L), np.cos(la) * np.sin(L), np.sin(la)])
    s0, c30 = asym.at(t_launch)
    s0 = M @ s0
    i, raan0, u_pad = mp.plane_through(p_hat, s0)
    raan_dot, u_dot = mp.j2_rates(A_M, i)
    u_ins = u_pad + np.radians(ASCENT_ARC_DEG)
    t_ins = t_launch + dtm.timedelta(seconds=T_INS_S)

    def t_at(u):
        return (u - u_ins) / u_dot      # s after insertion

    def geom(u):
        dt = t_at(u)
        tt = t_ins + dtm.timedelta(seconds=dt)
        s, c3 = asym.at(tt)
        return raan0 + raan_dot * (T_INS_S + dt), M @ s, c3

    nu = mp.nu_inf(c30, A_M)
    u_burn0 = u_ins + (mp.u_of(raan0, i, s0) - nu - u_ins) % (2 * np.pi)   # first in-plane perigee point after insertion
    out = []
    for N in range(N_MAX + 1):
        u_c = u_burn0 + 2 * np.pi * N
        b = mp.best_burn(geom, i, A_M, u_c - 0.35, u_c + 0.35)
        dt = t_at(b["u"])
        out.append(dict(N=N, inc_deg=np.degrees(i), coast_min=dt / 60, t_tmi_s=T_INS_S + dt,
                        raan_drift_deg=np.degrees(raan_dot * (T_INS_S + dt)), oop_deg=np.degrees(b["oop"]),
                        c3_km2s2=b["c3"] / 1e6, dv_imp_ms=b["dv"], fb_ms=float(fb_loss(b["c3"] / 1e6))))
    return out


def job(row, model="lambert"):
    r = row
    t_opt = dtm.datetime.fromisoformat(f"{r['date']}T{r['launch_UTC']}")
    M = _icrf_to_tod_matrix(t_opt)
    g0 = _gast_deg(t_opt)
    asym = LambertAsymptote(r["tof_d"]) if model == "lambert" else Asymptote(_DAILY)
    cases = {"optimal": t_opt}
    for key, col in (("window_open", "window_open_EDT"), ("window_close", "window_close_EDT")):
        hh, mm = map(int, r[col].split(":"))
        cases[key] = dtm.datetime.fromisoformat(r["date"]) + dtm.timedelta(hours=hh + 4, minutes=mm)
    rows = []
    for name, tl in cases.items():
        for o in solve_case(tl, asym, M, g0, t_opt):
            rows.append(dict(date=r["date"], case=name, launch_UTC=tl.strftime("%H:%M:%S"), asym_model=model, **o))
    return rows


def job_interp(row):
    return job(row, "interp")


_DAILY = None


def init(daily):
    global _DAILY
    _DAILY = daily


def main():
    daily = pd.read_csv(DAILY_CSV)
    t0 = time.time()
    todo = daily[daily.in_period].to_dict("records")
    with mproc.get_context("spawn").Pool(min(len(todo), N_WORKERS), initializer=init, initargs=(daily,)) as pool:
        out = pool.map(job, todo, chunksize=1)
        out_i = pool.map(job_interp, todo, chunksize=1)
    df = pd.DataFrame([x for rows in out for x in rows])
    di = pd.DataFrame([x for rows in out_i for x in rows])
    df["tmi_ms"] = df.dv_imp_ms + df.fb_ms
    ref = df[(df.case == "optimal") & (df.N == 0)].set_index("date")
    d = daily.set_index("date")
    df["d_tmi_vs_opt0_ms"] = df.tmi_ms - df.date.map(ref.tmi_ms)
    df["d_tmi_vs_N0_ms"] = df.tmi_ms - df.set_index(["date", "case"]).index.map(
        df[df.N == 0].set_index(["date", "case"]).tmi_ms)
    di["tmi_ms"] = di.dv_imp_ms + di.fb_ms
    di["d_tmi_vs_N0_ms"] = di.tmi_ms - di.set_index(["date", "case"]).index.map(
        di[di.N == 0].set_index(["date", "case"]).tmi_ms)
    df["d_tmi_vs_N0_interp_ms"] = di.d_tmi_vs_N0_ms.to_numpy()     # same row order (date, case, N)
    df["d_dvavail_ms"] = dv_avail(df.inc_deg) - dv_avail(df.date.map(ref.inc_deg))
    df["margin_beyond_TMI_ms"] = df.date.map(d.margin_beyond_TMI_ms) + df.d_dvavail_ms - df.d_tmi_vs_opt0_ms
    df["margin_beyond_reserve_ms"] = df.margin_beyond_TMI_ms - RESERVE_MS
    df["margin_beyond_reserve_allowance_ms"] = df.margin_beyond_reserve_ms - ALLOW_MS
    k = mp.dv_per_kg(dv_avail(df.inc_deg), M_DRY_KG, ISP2_S)
    df["breakeven_boiloff_kg"] = df.margin_beyond_reserve_allowance_ms / k
    df["csv_coast_min"] = df.date.map(d.coast_min)
    df["csv_inc_deg"] = df.date.map(d.inc_deg)
    df.to_csv(OUT_CSV, index=False, float_format="%.4f")
    pd.set_option("display.width", 250)
    o = df[df.case == "optimal"].pivot(index="date", columns="N", values="d_tmi_vs_N0_ms")
    print(o.round(2).to_string())
    print(f"wrote {OUT_CSV.name} ({len(df)} rows) in {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
