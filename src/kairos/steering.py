"""Stage-1 steering laws: commanded angle of attack α (thrust off the air-relative velocity) after a trigger time.

Moved from kairos.engine_out_steer. A Steering object is passed to kairos.stage1.fly; None means a pure gravity turn
(α = 0). Programs (α in deg, t from the trigger):
  * "knots"  — α piecewise linear through (0, T/2, T), params (α0, α1, α2), T = trigger -> burnout;
  * "lintan" — linear-tangent pitch tan θ = tan θ0 − k·1e-2·t, params (θ0 [deg], k [1e-2/s]);
  * "rate"   — flight-path angle driven at a constant rate for a duration, params (rate [deg/s], duration [s]).
α is clipped to ±min(alpha_max, (q·α)_max / q) and optionally rate-limited.
"""
from dataclasses import dataclass

import numpy as np

PROGRAMS = ("knots", "lintan", "rate")
ALPHA_MAX_DEG = 10.0


@dataclass(frozen=True)
class Steering:
    kind: str
    params: tuple
    qa_max: float | None = None          # q·α limit [kPa deg]; None = no load limit
    alpha_max: float = ALPHA_MAX_DEG     # |α| cap [deg]
    t_detect: float = 0.0                # delay from the trigger (engine failure) to steering [s]
    alpha_rate: float | None = None      # |dα/dt| limit [deg/s]; None = unlimited
    normal_force: bool = False           # include the body normal force (Aero.cn) in the dynamics


def alpha_limit_deg(q_Pa, qa_max_kPa_deg, alpha_max_deg=ALPHA_MAX_DEG):
    """|alpha| cap [deg]: min(alpha_max, (q*alpha)_max / q). qa_max None = no load limit; 0 = gravity turn."""
    if qa_max_kPa_deg is None:
        return alpha_max_deg
    if q_Pa <= 1e-9:
        return alpha_max_deg
    return min(alpha_max_deg, qa_max_kPa_deg / (q_Pa / 1e3))


def make_program(kind, params, t_f, t_bo, gam_f_deg):
    """Commanded alpha [deg] as a function of (t, gamma_air [deg]). gam_f_deg: air-relative flight-path angle at t_f."""
    T = max(t_bo - t_f, 1e-6)
    if kind == "knots":
        a = np.asarray(params, float)
        return lambda t, gam: float(np.interp(t - t_f, [0.0, T / 2, T], a))
    if kind == "lintan":
        th0, k = params
        tan0 = np.tan(np.radians(th0))
        return lambda t, gam: np.degrees(np.arctan(tan0 - k * 1e-2 * (t - t_f))) - gam
    if kind == "rate":
        rate, dur = params
        dur = max(dur, 0.0)
        def f(t, gam):
            tau = t - t_f
            return (gam_f_deg + rate * tau) - gam if tau <= dur else 0.0
        return f
    raise ValueError(kind)


def start_grid(kind, alpha_max=ALPHA_MAX_DEG):
    """Coarse optimiser starting points per program, scaled with the alpha cap (deg; deg & 1e-2/s; deg/s & s)."""
    a = alpha_max
    if kind == "knots":
        lv = (0.0, a / 3, 2 * a / 3, a)
        return [(a0, a1, a2) for a0 in lv for a1 in lv for a2 in (-a / 2, 0.0, a / 2)]
    if kind == "lintan":
        return [(th0, k) for th0 in (30.0, 45.0, 60.0, 75.0, 85.0) for k in (0.5, 1.0, 2.0, 4.0)]
    if kind == "rate":
        return [(r, d) for r in (-0.5, 0.0, 0.25, 0.5, 1.0) for d in (10.0, 30.0, 60.0, 120.0, 250.0)]
    raise ValueError(kind)
