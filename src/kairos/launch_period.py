"""Daily launch solution and daily window (AE443_LaunchPeriod §3 day_solution, §5 window_scan / window_bounds).

Moved from the notebook on 2026-11-16 so the minimum-coast study (scripts/min_coast.py) can call the same code with a
different minimum coast. The logic and constants are copied unchanged; tests/test_launch_period.py checks that the
defaults reproduce results/AE443_LaunchPeriod_daily.csv. The notebook still carries its own copy (follow-up: import
from here).

Conventions (as in the notebook):
  * coast_min is the parking-orbit coast from insertion to the IMPULSIVE TMI point [min], from the inertial ascent arc
    ASCENT_ARC_DEG. The finite burn ignites earlier by TMI_LEAD_MIN (≈ 0.74 min, kairos.flight: phi_imp - phi_ign),
    so SECO-1 -> TMI ignition = coast_min - TMI_LEAD_MIN.
  * Earth constants: kairos.constants.EARTH (WGS-84 sphere) everywhere, as in the flight model (2026-11-18). The
    notebook mixed WGS-84 (period, insertion speed) with HW7 (TMI Δv); that was gap #9 in
    docs/sim_gaps_plan_2026-11-15.md.
  * Azimuths in degrees; "flight" azimuth is the Earth-relative insertion azimuth (velocity triangle, Lecture 6).
"""
import datetime as dtm

import numpy as np
from astropy.time import Time

from kairos.ascent import tmi_dv as _tmi_dv_r
from kairos.constants import EARTH
from kairos.launch_geometry import (PAD_LAT, PAD_LON, asymptote_unit, asymptote_of_date, gast_deg,
                                    launch_opportunities, primary_opportunity)
from kairos.mission import Mission
from kairos.tmi import dv_avail, fb_loss
from kairos.transfer import best_tof, jd_tdb, jd_utc, traj

MU_E_KM, R_E_KM = EARTH.mu / 1e9, EARTH.r_m / 1e3   # [km^3/s^2], [km]
H_PARK_KM = 250.0
ASCENT_ARC_DEG = 16.76         # = flight.baseline()["phi_ins"] (472.2 kg fairing 2026-12-12; 16.77 deg with 175 kg on the 12-10 basis; 17.14 on 12-04, 15.50 Charlie)
T_INS_S = 518.1                # SECO-1 = flight.baseline()["t_seco"] [s after liftoff] (472.2 kg fairing; 517.9 with 175 kg on 12-10; 525.1 on 12-04, 470.6 Charlie)
MIN_COAST_MIN = 5.0            # minimum insertion -> impulsive-TMI coast used for the 2026-11-03 period [min]
AZ_MIN, AZ_MAX = 37.0, 114.0   # range limits on the flight azimuth [deg]
AZ_HOLD = 1.5                  # hold above AZ_MIN [deg]
INC_MAX = 57.0                 # [deg]
C3_MAX, DTH_MAX = 11.0, 170.0  # [km²/s²], transfer angle [deg]
RESERVE_MS, ALLOW_MS = 0.0, 100.0      # reserve removed 2026-12-10 (Mission.reserve_ms); was 250
WINDOW_BUDGET_MS = 10.0
SID_DEG_PER_S = 360.98564736629 / 86400.0
TMI_LEAD_MIN = 0.723           # impulsive point - ignition, 0.715 / 0.723 / 0.730 min at C3 8.43 / 9.7 / 10.955
                               # (12-10 basis; 0.744 on 12-04, 0.76 on Charlie's sizing)

R_P_KM = R_E_KM + H_PARK_KM
P_MIN = 2 * np.pi * np.sqrt(R_P_KM**3 / MU_E_KM) / 60          # parking-orbit period [min]
V_ORB = np.sqrt(MU_E_KM / R_P_KM) * 1e3
V_E = EARTH.omega * EARTH.r_m * np.cos(np.radians(Mission().lat_deg))   # pad rotation speed [m/s] (geocentric lat)


def tmi_dv(c3):
    """Impulsive TMI Δv from the circular parking orbit [m/s] at C3 [km²/s²] (kairos.ascent.tmi_dv, EARTH)."""
    return _tmi_dv_r(R_P_KM * 1e3, c3, EARTH.mu)


def flight_azimuth(az_inertial):
    """Earth-relative (ground) azimuth of the insertion velocity [deg], velocity triangle (Lecture 6 slides 28-33)."""
    b = np.radians(az_inertial)
    return np.degrees(np.arctan2(V_ORB * np.sin(b) - V_E, V_ORB * np.cos(b))) % 360


def range_ok(az_inertial):
    return AZ_MIN <= flight_azimuth(az_inertial) <= AZ_MAX


def nu_inf(c3):
    """True anomaly of the departure asymptote on the hyperbola from the parking radius [deg]."""
    return np.degrees(np.arccos(-1 / (1 + R_P_KM * c3 / MU_E_KM)))


def day_solution(day, min_coast_min=MIN_COAST_MIN, ascent_arc_deg=ASCENT_ARC_DEG):
    """Launch solution for one UTC date (datetime.date): the opportunity (plane, pass) with the shortest coast
    >= min_coast_min whose flight azimuth is in range, iterated on the launch epoch. Adds the margin triple and the
    period test. Returns None if no opportunity qualifies."""
    ds = day.isoformat()
    tof, _ = best_tof(jd_tdb(dtm.datetime(day.year, day.month, day.day)))
    t_l = dtm.datetime(day.year, day.month, day.day, 18)
    for _ in range(6):
        tr = traj(jd_utc(t_l), tof)
        ops = launch_opportunities(ds, tr["RLA"], tr["DLA"], nu_inf(tr["C3"]))
        primary_opportunity(ops, ascent_arc_deg, P_MIN)
        ok = [o for o in ops if range_ok(o["az"]) and o["coast_min"] >= min_coast_min]
        if not ok:
            ok = [o for o in ops if o["range_ok"] and o["coast_min"] >= min_coast_min]
        if not ok:
            return None
        p = min(ok, key=lambda o: o["coast_min"])
        t_new = dtm.datetime(day.year, day.month, day.day) + dtm.timedelta(hours=p["ut_h"])
        done = abs((t_new - t_l).total_seconds()) < 1
        t_l = t_new
        if done:
            break
    return solution(day, tof, t_l, p)


def solution(day, tof, t_l, p):
    """Day-solution dict (margins, period test) for opportunity p launched at UTC t_l with time of flight tof [d]."""
    ds = day.isoformat()
    tr = traj(jd_utc(t_l), tof)
    r = dict(date=ds, tof=tof, C3=tr["C3"], DLA=tr["DLA"], RLA=tr["RLA"], varr=tr["varr"], dth=tr["dth"],
             inc=p["i"], az=p["az"], faz=flight_azimuth(p["az"]), range_ok=range_ok(p["az"]), pass_=p["pass_"],
             utc=t_l, edt=t_l - dtm.timedelta(hours=4), coast=p["coast_min"], arrival=day + dtm.timedelta(days=tof))
    r["dv_avail"] = float(dv_avail(r["inc"]))
    r["tmi"] = float(tmi_dv(r["C3"]))
    r["m_tmi"] = r["dv_avail"] - r["tmi"] - float(fb_loss(r["C3"]))
    r["m_res"], r["m_all"] = r["m_tmi"] - RESERVE_MS, r["m_tmi"] - RESERVE_MS - ALLOW_MS
    r["az_clear"] = r["faz"] - AZ_MIN
    r["in_period"] = bool(r["C3"] <= C3_MAX and r["dth"] <= DTH_MAX and r["range_ok"]
                          and r["az_clear"] >= AZ_HOLD and r["inc"] <= INC_MAX)
    return r


def converged_opportunities(day, ascent_arc_deg=ASCENT_ARC_DEG):
    """Every launch opportunity of the UTC date (each plane x pass), each iterated on its own launch epoch so the
    asymptote is evaluated at that opportunity's time. Returns dicts with launch_opportunities' keys plus utc,
    coast_min, faz, flight_ok. day_solution iterates only on the currently shortest-coast candidate, which can stop
    early when a higher minimum coast rejects every candidate at the first-guess epoch; this does not."""
    ds = day.isoformat()
    midnight = dtm.datetime(day.year, day.month, day.day)
    tof, _ = best_tof(jd_tdb(midnight))
    t0 = midnight + dtm.timedelta(hours=18)
    tr = traj(jd_utc(t0), tof)
    n = len(launch_opportunities(ds, tr["RLA"], tr["DLA"], nu_inf(tr["C3"])))
    out = []
    for k in range(n):
        t_l = t0
        for _ in range(8):
            tr = traj(jd_utc(t_l), tof)
            ops = launch_opportunities(ds, tr["RLA"], tr["DLA"], nu_inf(tr["C3"]))
            primary_opportunity(ops, ascent_arc_deg, P_MIN)
            o = ops[k]
            t_new = midnight + dtm.timedelta(hours=o["ut_h"])
            done = abs((t_new - t_l).total_seconds()) < 1
            t_l = t_new
            if done:
                break
        o.update(utc=t_l, faz=flight_azimuth(o["az"]), flight_ok=range_ok(o["az"]), C3=tr["C3"], k=k, tof=tof)
        out.append(o)
    return out


def window_scan(r, half_s=4 * 3600, step_s=30, ascent_arc_deg=ASCENT_ARC_DEG):
    """Launch at r['utc'] + dt into the plane through the pad and the asymptote (asymptote and C3 frozen at the
    day's optimal instant). Returns (array of rows [dt_s, inc_deg, az_deg, margin beyond reserve+allowance m/s,
    coast_min], |DLA of date|)."""
    T0 = Time(r["utc"], scale="utc")
    a, d = asymptote_of_date(r["RLA"], r["DLA"], T0)
    s = asymptote_unit(a, d)
    g0, lat = gast_deg(T0), np.radians(PAD_LAT)
    nu = nu_inf(r["C3"])
    tmi, fb = tmi_dv(r["C3"]), fb_loss(r["C3"])
    out = []
    for dt in np.arange(-half_s, half_s + 1, step_s):
        L = np.radians(g0 + SID_DEG_PER_S * dt + PAD_LON)
        p = np.array([np.cos(lat) * np.cos(L), np.cos(lat) * np.sin(L), np.sin(lat)])
        h = np.cross(p, s); h /= np.linalg.norm(h)
        if h[2] < 0:
            h = -h
        inc = np.degrees(np.arccos(h[2]))
        v = np.cross(h, p); e = np.array([-np.sin(L), np.cos(L), 0.0]); n = np.cross(p, e)
        az = np.degrees(np.arctan2(v @ e, v @ n)) % 360
        m = dv_avail(inc) - tmi - fb - RESERVE_MS - ALLOW_MS
        nh = np.cross([0.0, 0.0, 1.0], h); nh /= np.linalg.norm(nh); w = np.cross(h, nh)
        uu = lambda x: np.degrees(np.arctan2(x @ w, x @ nh))
        coast = ((uu(s) - nu - uu(p) - ascent_arc_deg) % 360) / 360 * P_MIN
        out.append((dt, inc, az, m, coast))
    return np.array(out), abs(d)


def window_ok(scan, budget_ms=WINDOW_BUDGET_MS, min_coast_min=MIN_COAST_MIN):
    """Boolean mask over the scan: range, inclination, positive margin, coast >= min_coast_min (None: no coast
    test) and, if budget_ms is given, margin within budget_ms of the optimal instant."""
    dt, inc, az, m, coast = scan.T
    i0 = int(np.argmin(abs(dt)))
    azr = np.array([flight_azimuth(x) for x in az])
    ok = (azr >= AZ_MIN) & (azr <= AZ_MAX) & (inc <= INC_MAX) & np.isfinite(m) & (m > 0)
    if min_coast_min is not None:
        ok &= coast >= min_coast_min
    if budget_ms is not None:
        ok &= m >= m[i0] - budget_ms
    return ok


def contiguous(scan, ok, i_ref=None):
    """(lo, hi) offsets [min] of the run of True in ok containing index i_ref (default: the optimal instant);
    (0, 0) if ok[i_ref] is False."""
    dt = scan[:, 0]
    i0 = int(np.argmin(abs(dt))) if i_ref is None else i_ref
    if not ok[i0]:
        return 0.0, 0.0
    lo = hi = i0
    while lo > 0 and ok[lo - 1]: lo -= 1
    while hi < len(ok) - 1 and ok[hi + 1]: hi += 1
    return dt[lo] / 60, dt[hi] / 60


def window_bounds(scan, budget_ms, min_coast_min=MIN_COAST_MIN):
    """Notebook window_bounds: contiguous window around the optimal instant [min offsets]."""
    return contiguous(scan, window_ok(scan, budget_ms, min_coast_min))
