"""Physical constants and Earth models. SI units.

One Earth for the whole project (decided 2026-11-18): ``EARTH = WGS84``. Every module imports from here; no local copies.
  * WGS-84 defining constants (NIMA TR8350.2, 3rd ed., Table 3.1): GM = 3.986004418e14 m^3/s^2 (incl. atmosphere),
    a = 6,378,137 m, 1/f = 298.257223563 -> e^2 = f (2 - f) = 6.69437999014e-3.
  * J2 = 1.08262668e-3 (EGM96, the gravity model paired with WGS-84; Vallado Table D-1). Used only by
    kairos.missed_pass (secular node drift); the ascent is two-body.
  * Rotation rate 7.2921159e-5 rad/s (IERS mean value, as used throughout the code). TR8350.2 gives 7.292115e-5;
    the 1.2e-7 relative difference is below anything we print.

Dynamics use a SPHERE of radius a (the WGS-84 equatorial radius), not the ellipsoid; altitude is measured above that
sphere. e^2 is used only to convert the pad's geodetic latitude to geocentric.

HW7 (mu = 3.986e14, R = 6,378 km: WGS-84 rounded to 4 s.f.) was the ascent/TMI baseline until 2026-11-18. It is kept
for the golden regression test (tests/test_golden.py pins the pre-refactor notebook numbers, which were made with it)
and for comparison runs only: ``Mission(earth=HW7)``.
"""
from dataclasses import dataclass

G0 = 9.80665                 # standard gravity [m/s^2]
OMEGA_E = 7.2921159e-5       # Earth rotation rate [rad/s]
E2_WGS84 = 6.69437999014e-3  # WGS-84 first eccentricity squared [-]
J2 = 1.08262668e-3           # EGM96 zonal harmonic [-]


@dataclass(frozen=True)
class Earth:
    """Spherical Earth: gravitational parameter mu [m^3/s^2], radius r_m [m], rotation rate omega [rad/s]."""
    mu: float
    r_m: float
    omega: float = OMEGA_E


WGS84 = Earth(mu=3.986004418e14, r_m=6378137.0)
EARTH = WGS84                                    # project baseline
HW7 = Earth(mu=3.986e14, r_m=6378e3)             # legacy: golden regression and comparison only

# Mars, for the arrival / planetary-protection B-plane (kairos.planetary_protection). Values copied unchanged from
# notebooks/AE443_PorkchopPlots.ipynb (MU_MARS, R_MARS, added 2026-11-28 at Adi's call). km units, as in the
# heliocentric code. R_MARS_KM is the impact radius (surface; the PP Handbook NASA/SP-20240016475 does not define one).
MU_MARS_KM3S2 = 42828.0      # [km^3/s^2]
R_MARS_KM = 3396.0           # [km]
