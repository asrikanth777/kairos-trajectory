"""Single-revolution prograde Lambert solver, universal variables (Curtis Alg. 5.2).

Moved from AE443_PorkchopPlots §3 / AE443_LaunchPeriod §1 (same algorithm in both) on 2026-11-13. Units are the
caller's: r [km], dt [s], mu [km^3/s^2] -> v [km/s] in the notebooks.
"""
import numpy as np
from scipy.optimize import brentq


def transfer_angle(r1, r2):
    """Prograde transfer angle [rad], 0..2pi (Curtis Eq. 5.26)."""
    c = np.dot(r1, r2) / (np.linalg.norm(r1) * np.linalg.norm(r2))
    d = np.arccos(np.clip(c, -1.0, 1.0))
    return d if np.cross(r1, r2)[2] >= 0 else 2 * np.pi - d


def stumpff_C(z):
    if z > 0:
        s = np.sqrt(z); return (1 - np.cos(s)) / z
    if z < 0:
        s = np.sqrt(-z); return (np.cosh(s) - 1) / (-z)
    return 0.5


def stumpff_S(z):
    if z > 0:
        s = np.sqrt(z); return (s - np.sin(s)) / s**3
    if z < 0:
        s = np.sqrt(-z); return (np.sinh(s) - s) / s**3
    return 1 / 6


def lambert(r1, r2, dt, mu):
    """Single-rev prograde Lambert -> (v1, v2)."""
    r1n, r2n = np.linalg.norm(r1), np.linalg.norm(r2)
    dth = transfer_angle(r1, r2)
    A = np.sin(dth) * np.sqrt(r1n * r2n / (1 - np.cos(dth)))

    def y(z):
        return r1n + r2n + A * (z * stumpff_S(z) - 1) / np.sqrt(stumpff_C(z))

    def F(z):
        return (y(z) / stumpff_C(z))**1.5 * stumpff_S(z) + A * np.sqrt(y(z)) - np.sqrt(mu) * dt

    z_hi, z_lo = 4 * np.pi**2 * (1 - 1e-6), -100.0
    if y(z_lo) <= 0:
        z_lo = brentq(y, z_lo, z_hi) + 1e-9
    z = brentq(F, z_lo, z_hi)
    yz = y(z)
    f, g, gdot = 1 - yz / r1n, A * np.sqrt(yz / mu), 1 - yz / r2n
    return (r2 - f * r1) / g, (gdot * r2 - r1) / g
