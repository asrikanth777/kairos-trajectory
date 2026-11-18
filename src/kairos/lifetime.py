"""Parking-orbit lifetime after a failed TMI restart, with solar-activity-dependent density (ORB-002, TRAJ-RISK-008).

Why: 250 km costs ~98 m/s vs 200 km; the stated reason is lifetime if the restart fails. Until 2026-11-18 the lifetime
numbers were hand estimates (docs/AE443_Overnight_2026-11-03.md) with no code and no solar activity.

Model (SI units; altitudes h above the EARTH sphere, kairos.constants):
  * Circular-orbit decay, da/dt = -rho(a) sqrt(mu a) / beta, beta = m / (C_D A) [kg/m^2] (Vallado §9.6). Lifetime is
    the quadrature t = ∫ beta / (rho sqrt(mu a)) da from a_end = R + H_REENTRY_M to a_0 (no ODE needed).
  * rho(a) = density averaged over one circular orbit (uniform in argument of latitude u, latitude asin(sin i sin u))
    and over all local times (uniform longitude at fixed UT). J2 precession sweeps local time within days, so this is
    the right average for lifetimes of a week or more; shorter decays see whatever local time they start in.
  * Density: NRLMSIS 2.1 (pymsis) with constant F10.7 = F10.7a and Ap (``Solar``); season fixed at ``date``.
    Check: Harris-Priester (Montenbruck & Gill, Satellite Orbits, Table 3.8, mean solar activity), same averaging.
  * Mass constant (no venting / boil-off); no lift; attitude enters only through the area.

Do not use kairos.atmosphere.us76 here: it is isothermal above 86 km and ~1e7 too thin at 250 km.
"""
from dataclasses import dataclass

import numpy as np

from kairos.constants import EARTH

CD_FM = 2.2                  # free-molecular drag coefficient [-] (standard value for LEO bodies)
H_REENTRY_M = 120e3          # decay end point used as "re-entry" [m]


@dataclass(frozen=True)
class Solar:
    """Solar / geomagnetic activity held constant over the decay: F10.7 (daily = 81-day mean) [sfu], daily Ap [-]."""
    name: str
    f107: float
    ap: float


# Spring 2033 is 0.25-4.3 yr after the Cycle 25/26 minimum (SWPC: Cycle 26 starts Jan 2029 - Dec 2032; no Cycle 26
# forecast exists). F10.7 = monthly values at that phase in Cycles 24 and 25, pooled (SWPC observed-solar-cycle-indices,
# fetched 2026-11-18): p10 70, median 102, p90 155, max 182. Ap values are ASSUMED (typical for those flux levels).
SOLAR_2033 = (Solar("low", 70.0, 4.0), Solar("median", 100.0, 7.0), Solar("high", 155.0, 12.0),
              Solar("max_observed", 180.0, 15.0))


# ------------------------------------------------------------------------------------------------- geometry
def areas_m2(d_m, length_m):
    """Projected areas [m^2] of a cylinder (diameter d_m, length length_m): end-on, broadside, tumbling.
    Tumbling = total surface area / 4 (Cauchy: mean projected area of a convex body over random orientations)."""
    end = np.pi * d_m**2 / 4
    side = d_m * length_m
    tumble = (2 * end + np.pi * d_m * length_m) / 4
    return dict(end_on=end, broadside=side, tumbling=tumble)


def beta_kg_m2(m_kg, area_m2, cd=CD_FM):
    """Ballistic coefficient m / (C_D A) [kg/m^2]."""
    return m_kg / (cd * area_m2)


# ------------------------------------------------------------------------------------------------- orbit sampling
def orbit_points(inc_deg, n_u=36, n_lon=24):
    """(lat_deg, lon_deg) samples, shape (n_u * n_lon,): uniform in argument of latitude (= uniform in time on a
    circular orbit) times uniform longitude (= uniform local time). Midpoint grids, so no endpoint double counting."""
    u = (np.arange(n_u) + 0.5) * 2 * np.pi / n_u
    lat = np.degrees(np.arcsin(np.sin(np.radians(inc_deg)) * np.sin(u)))
    lon = (np.arange(n_lon) + 0.5) * 360.0 / n_lon - 180.0
    LAT, LON = np.meshgrid(lat, lon, indexing="ij")
    return LAT.ravel(), LON.ravel()


# ------------------------------------------------------------------------------------------------- NRLMSIS
def mean_density_msis(h_m, inc_deg, date, solar, n_u=36, n_lon=24, version=2.1):
    """Orbit- and local-time-averaged NRLMSIS mass density [kg/m^3] at each altitude in h_m [m].
    date: numpy datetime64 (UTC); solar: Solar."""
    import pymsis   # optional dependency, only needed here
    h = np.atleast_1d(np.asarray(h_m, float))
    lat, lon = orbit_points(inc_deg, n_u, n_lon)
    k = lat.size
    LAT, LON, H = np.tile(lat, h.size), np.tile(lon, h.size), np.repeat(h / 1e3, k)
    n = H.size
    out = pymsis.calculate(np.full(n, np.datetime64(date, "m")), LON, LAT, H,
                           f107s=np.full(n, solar.f107), f107as=np.full(n, solar.f107),
                           aps=np.full((n, 7), solar.ap), version=version)
    rho = out[:, pymsis.Variable.MASS_DENSITY].reshape(h.size, k)
    return rho.mean(axis=1)


# ------------------------------------------------------------------------------------------------- Harris-Priester
# Montenbruck & Gill, Satellite Orbits (2000), Table 3.8: h [km], rho_min, rho_max [g/km^3 = 1e-12 kg/m^3],
# mean solar activity. (Transcribed; spot-check against the book.)
_HP = np.array([
    (100, 497400.0, 497400.0), (120, 24900.0, 24900.0), (130, 8377.0, 8710.0), (140, 3899.0, 4059.0),
    (150, 2122.0, 2215.0), (160, 1263.0, 1344.0), (170, 800.8, 875.8), (180, 528.3, 601.0), (190, 361.7, 429.7),
    (200, 255.7, 316.2), (210, 183.9, 239.6), (220, 134.1, 185.3), (230, 99.49, 145.5), (240, 74.88, 115.7),
    (250, 57.09, 93.10), (260, 44.03, 75.55), (270, 34.30, 61.82), (280, 26.97, 50.95), (290, 21.39, 42.26),
    (300, 17.08, 35.26), (320, 10.99, 25.11), (340, 7.214, 18.19), (360, 4.824, 13.37), (380, 3.274, 9.955),
    (400, 2.249, 7.492)])


def _hp_minmax(h_m):
    """(rho_min, rho_max) [kg/m^3] at h_m [m], log-linear between table rows (as M&G)."""
    hk = np.asarray(h_m, float) / 1e3
    if np.any(hk < _HP[0, 0]) or np.any(hk > _HP[-1, 0]):
        raise ValueError(f"Harris-Priester table covers {_HP[0, 0]:.0f}-{_HP[-1, 0]:.0f} km")
    lo = np.exp(np.interp(hk, _HP[:, 0], np.log(_HP[:, 1]))) * 1e-12
    hi = np.exp(np.interp(hk, _HP[:, 0], np.log(_HP[:, 2]))) * 1e-12
    return lo, hi


def sun_declination_deg(date):
    """Approximate solar declination [deg] (±0.5 deg; enough for the bulge position): -23.44 cos(360/365 (doy + 10))."""
    doy = (np.datetime64(date, "D") - np.datetime64(str(np.datetime64(date, "Y")) + "-01-01")).astype(int) + 1
    return -23.44 * np.cos(np.radians(360.0 / 365.0 * (doy + 10)))


def mean_density_hp(h_m, inc_deg, date, n_exp=4, lag_deg=30.0, n_u=36, n_lon=24):
    """Orbit- and local-time-averaged Harris-Priester density [kg/m^3]: rho = rho_min + (rho_max - rho_min)
    cos^n(psi/2), psi = angle to the bulge apex (sun RA + lag_deg, sun declination). n_exp 2 (equatorial) .. 6 (polar)."""
    h = np.atleast_1d(np.asarray(h_m, float))
    lat, lon = orbit_points(inc_deg, n_u, n_lon)            # lon here = RA relative to the sun
    dec = np.radians(sun_declination_deg(date))
    apex = np.array([np.cos(dec) * np.cos(np.radians(lag_deg)), np.cos(dec) * np.sin(np.radians(lag_deg)), np.sin(dec)])
    la, lo = np.radians(lat), np.radians(lon)
    cpsi = np.cos(la) * np.cos(lo) * apex[0] + np.cos(la) * np.sin(lo) * apex[1] + np.sin(la) * apex[2]
    w = np.mean(((1 + cpsi) / 2) ** (n_exp / 2))             # orbit/local-time mean of cos^n(psi/2)
    rmin, rmax = _hp_minmax(h)
    return rmin + (rmax - rmin) * w


# ------------------------------------------------------------------------------------------------- decay
def lifetime_days(h0_m, beta, h_grid_m, rho_grid, h_end_m=H_REENTRY_M, mu=EARTH.mu, r_e=EARTH.r_m, dh_m=500.0):
    """Days to decay from circular altitude h0_m to h_end_m [m] for ballistic coefficient beta [kg/m^2], density
    tabulated as rho_grid [kg/m^3] on h_grid_m [m] (log-linear interpolation; must span h_end_m..h0_m).
    t = ∫ beta / (rho sqrt(mu a)) da, trapezoid on a dh_m grid."""
    hg, rg = np.asarray(h_grid_m, float), np.asarray(rho_grid, float)
    if h0_m <= h_end_m:
        return 0.0
    if hg.min() > h_end_m + 1e-6 or hg.max() < h0_m - 1e-6:
        raise ValueError("density grid does not span h_end_m..h0_m")
    n = max(int(np.ceil((h0_m - h_end_m) / dh_m)), 2)
    h = np.linspace(h_end_m, h0_m, n + 1)
    rho = np.exp(np.interp(h, hg, np.log(rg)))
    a = r_e + h
    return float(np.trapezoid(beta / (rho * np.sqrt(mu * a)), a) / 86400.0)
