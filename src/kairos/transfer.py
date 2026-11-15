"""Earth-Mars transfer: heliocentric states from the DE440s kernel and the departure asymptote from Lambert.

Moved from AE443_LaunchPeriod §1 on 2026-11-13 (same expressions); used by LaunchPeriod and scripts/missed_pass.py.
Units: km, km/s, days; Julian dates TDB. Frame: ICRF equatorial (the kernel's), so RLA/DLA are ICRF.
"""
import datetime as dtm

import numpy as np

from kairos.ephemeris import ensure_kernel
from kairos.lambert import lambert, transfer_angle

DAY, AU, MU_SUN = 86400.0, 1.495978707e8, 1.32712440018e11
TDB_MINUS_UTC = 69.184
EPHEMERIS = "DE440s"
_K = None


def _kernel():
    global _K
    if _K is None:
        from jplephem.spk import SPK
        _K = SPK.open(str(ensure_kernel(EPHEMERIS)))
    return _K


def _pv(a, b, jd):
    p, v = _kernel()[a, b].compute_and_differentiate(jd)
    return p, v / DAY


def state(body, jd):
    """Heliocentric position [km] and velocity [km/s] of "earth" or "mars" (barycentre 4) at TDB Julian date jd."""
    rs, vs = _pv(0, 10, jd)
    if body == "earth":
        ra, va = _pv(0, 3, jd)
        rb, vb = _pv(3, 399, jd)
        r, v = ra + rb, va + vb
    else:
        r, v = _pv(0, 4, jd)
    return r - rs, v - vs


def traj(jd, tof):
    """Departure asymptote and arrival v-infinity for departure at TDB Julian date jd and TOF [d]."""
    rE, vE = state("earth", jd)
    rM, vM = state("mars", jd + tof)
    v1, v2 = lambert(rE, rM, tof * DAY, MU_SUN)
    vi = v1 - vE
    return dict(C3=vi @ vi, DLA=np.degrees(np.arcsin(vi[2] / np.linalg.norm(vi))),
                RLA=np.degrees(np.arctan2(vi[1], vi[0])) % 360, varr=np.linalg.norm(v2 - vM),
                dth=np.degrees(transfer_angle(rE, rM)))


def best_tof(jd, lo=100, hi=400, cap=170.0):
    """TOF rule: Type I, minimum C3 over integer-day TOF with transfer angle <= cap."""
    best = None
    for tof in range(lo, hi + 1):
        try:
            t = traj(jd, tof)
        except Exception:
            continue
        if t["dth"] <= cap and (best is None or t["C3"] < best[1]["C3"]):
            best = (tof, t)
    return best


def jd_tdb(d):
    """TDB Julian date of a naive datetime read as TDB."""
    return 2451545.0 + (d - dtm.datetime(2000, 1, 1, 12)).total_seconds() / DAY


def jd_utc(d):
    """TDB Julian date of a naive datetime read as UTC (TDB - UTC = 69.184 s)."""
    return jd_tdb(d) + TDB_MINUS_UTC / DAY
