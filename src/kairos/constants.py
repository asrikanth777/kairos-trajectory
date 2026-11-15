"""Physical constants and Earth models. SI units.

Two Earth constant sets are in use and kept separate on purpose (unifying them changes numbers; do it as its own step):
  * HW7   — mu = 3.986e14, R = 6,378 km. The ascent, coast and TMI model (formerly Stage2Sim) uses it.
  * WGS84 — mu = 3.986004418e14, R = 6,378,137 m. kairos.iip and kairos.missed_pass use it.
"""
from dataclasses import dataclass

G0 = 9.80665                 # standard gravity [m/s^2]
OMEGA_E = 7.2921159e-5       # Earth rotation rate [rad/s]


@dataclass(frozen=True)
class Earth:
    """Spherical Earth: gravitational parameter mu [m^3/s^2], radius r_m [m], rotation rate omega [rad/s]."""
    mu: float
    r_m: float
    omega: float = OMEGA_E


HW7 = Earth(mu=3.986e14, r_m=6378e3)
WGS84 = Earth(mu=3.986004418e14, r_m=6378137.0)
