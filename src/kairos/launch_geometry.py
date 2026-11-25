"""Launch-time geometry: asymptote frames, sidereal time, planes containing the asymptote, launch opportunities.

Moved unchanged from AE443_OrbitCalcs §8 / AE443_LaunchPeriod §2 (the two notebook cells were identical) on 2026-11-13;
both notebooks now import it. Frames: RLA/DLA in ICRF from the ephemeris, converted to true equator and equinox of date
(astropy TETE); sidereal time IAU 2006/2000A apparent (ERFA). Angles in degrees at the interface.
"""
import numpy as np

import warnings
from erfa import ErfaWarning
warnings.simplefilter("ignore", ErfaWarning)
warnings.filterwarnings("ignore", message=".*polar motion.*")
from astropy.utils import iers
iers.conf.auto_download = False
iers.conf.iers_degraded_accuracy = "ignore"
# Downloads are off, so the bundled IERS-A table is always used; the 30-day age check can't trigger a refresh and only
# raises once that table is a month old (it did on 2026-11-24). 2033 epochs are extrapolated in any case.
iers.conf.auto_max_age = None
from astropy.time import Time
from astropy.coordinates import SkyCoord, TETE, GCRS, EarthLocation, CartesianRepresentation
import astropy.units as u

from kairos.constants import E2_WGS84  # noqa: F401  (re-exported for the notebooks)
from kairos.pad import PAD_NAME, PAD_LAT_GD, PAD_LON, PAD_LAT_GC as PAD_LAT   # noqa: F401  (pad: kairos.pad)

D, R = np.radians, np.degrees
SIDEREAL_DEG_PER_DAY = 360.98564736629
TDB_MINUS_UTC_S = 69.184
RANGE_AZ   = (37.0, 114.0)

def asymptote_unit(rla, dla):
    """Unit vector along the asymptote, in the frame RLA/DLA are given in."""
    a, d = D(rla), D(dla)
    return np.array([np.cos(d) * np.cos(a), np.cos(d) * np.sin(a), np.sin(d)])

def asymptote_of_date(rla, dla, t):
    """ICRF RLA/DLA -> true equator and equinox of date [deg]."""
    s = SkyCoord(ra=rla * u.deg, dec=dla * u.deg, frame="icrs").transform_to(TETE(obstime=t))
    return s.ra.deg, s.dec.deg

def gast_deg(t):
    """Greenwich apparent sidereal time [deg] (IAU 2006/2000A, via ERFA)."""
    return t.sidereal_time("apparent", model="IAU2006A", longitude=0 * u.deg).deg

def planes_containing(rla, dla, i):
    """Planes of inclination i containing the asymptote -> [(RAAN, u_asym)] [deg]. One if i = |DLA|, two if i > |DLA|."""
    s = np.sin(D(dla)) / np.sin(D(i))
    if abs(s) > 1 + 1e-12:
        raise ValueError(f"i = {i:.2f} deg < |DLA| = {abs(dla):.2f} deg: no plane contains the asymptote")
    u1 = R(np.arcsin(np.clip(s, -1, 1)))
    out = []
    for uu in sorted({round(u1 % 360, 9), round((180 - u1) % 360, 9)}):
        dra = R(np.arctan2(np.cos(D(i)) * np.sin(D(uu)), np.cos(D(uu))))
        out.append(((rla - dra) % 360, uu))
    return out

def launch_opportunities(date_str, rla_icrf, dla_icrf, nu_inf, i=None, lat=PAD_LAT, lon=PAD_LON):
    """All launch opportunities on UTC date `date_str` into a plane containing the asymptote (true-of-date frame). Returns dicts: pass (NE / SE / E), i, raan, u_asym, ut_h [h UTC], az, u_pad, u_burn, arc [deg]."""
    rla, dla = asymptote_of_date(rla_icrf, dla_icrf, Time(date_str, scale="utc") + 12 * u.hour)
    i = max(abs(dla), lat) if i is None else i
    if i < lat - 1e-9:
        raise ValueError("i below pad latitude: the pad never lies in the plane")
    u_pad = R(np.arcsin(np.clip(np.sin(D(lat)) / np.sin(D(i)), -1, 1)))
    lam   = R(np.arcsin(np.clip(np.tan(D(lat)) / np.tan(D(i)), -1, 1)))
    az    = R(np.arcsin(np.clip(np.cos(D(i)) / np.cos(D(lat)), -1, 1)))
    g0, rows = gast_deg(Time(date_str, scale="utc")), []
    for raan, u_asym in planes_containing(rla, dla, i):
        u_burn = (u_asym - nu_inf) % 360
        passes = [("NE", u_pad, lam, az), ("SE", 180 - u_pad, 180 - lam, 180 - az)]
        if abs(az - 90) < 1e-6:
            passes = [("E", u_pad, lam, az)]
        for name, u_p, dra, azi in passes:
            lst  = (raan + dra) % 360
            ut_h = ((lst - lon - g0) % 360) / SIDEREAL_DEG_PER_DAY * 24
            for _ in range(3):
                t = Time(date_str, scale="utc") + ut_h * u.hour
                ut_h -= ((gast_deg(t) + lon - lst + 180) % 360 - 180) / SIDEREAL_DEG_PER_DAY * 24
            rows.append(dict(pass_=name, i=i, raan=raan, u_asym=u_asym, lst=lst, ut_h=ut_h, az=azi,
                             u_pad=u_p % 360, u_burn=u_burn, arc=(u_burn - u_p) % 360))
    return rows

def primary_opportunity(rows, ascent_arc, period_min, az_lim=RANGE_AZ):
    """Adds coast_min / range_ok to every row; returns the in-limits opportunity with the shortest coast."""
    for r in rows:
        r["coast_min"] = ((r["arc"] - ascent_arc) % 360) / 360 * period_min
        r["range_ok"] = az_lim[0] <= r["az"] <= az_lim[1]
    ok = [r for r in rows if r["range_ok"]]
    return min(ok, key=lambda r: r["coast_min"]) if ok else None

def hhmm(h):
    h %= 24
    return f"{int(h):02d}:{(h % 1) * 60:04.1f}"
