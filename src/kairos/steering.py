"""Stage-1 steering laws: commanded angle of attack α (thrust off the air-relative velocity) after a trigger time.

Moved from kairos.engine_out_steer. A Steering object is passed to kairos.stage1.fly; None means a pure gravity turn
(α = 0). Programs (α in deg, t from the trigger):
  * "knots"  — α piecewise linear through (0, T/2, T), params (α0, α1, α2), T = trigger -> burnout;
  * "lintan" — linear-tangent pitch tan θ = tan θ0 − k·1e-2·t, params (θ0 [deg], k [1e-2/s]);
  * "rate"   — flight-path angle driven at a constant rate for a duration, params (rate [deg/s], duration [s]);
  * "freeze" — chi-freeze (Saturn V, Boeing D5-15555-4 Fig. 2-16 and §2.3): thrust attitude held at its value at the
               trigger for a duration, then the nominal pitch-over program resumes, shifted later by the freeze
               (attitude falls at the nominal rate from the held value down to the nominal end-of-pitch-over
               attitude; skipped if already below it), then α ramps to 0 over FREEZE_BLEND_S. params (duration [s]);
               the resume target comes from stage1 (make_program resume=). Variant only
               (docs/engine_out_pitchover_2026-11-24.md D2, §7); not in PROGRAMS, so the stored sweeps are unchanged.
α is clipped to ±min(alpha_max, (q·α)_max / q) and optionally rate-limited.
"""
from dataclasses import dataclass

import numpy as np

PROGRAMS = ("knots", "lintan", "rate")
FREEZE_BLEND_S = 6.0                     # chi-freeze exit ramp [s]: the Ares I pitch-over blend (PitchOver.blend_s)
ALPHA_MAX_DEG = 10.0
PSF_PA = 47.880259                       # 1 lbf/ft^2 [Pa]


@dataclass(frozen=True)
class PitchOver:
    """Finite pitch-over after the vertical rise (replaces the instantaneous kick when set on Mission.pitchover).

    Sequence (Dukeman & Hill 2008, Ares I, NTRS 20080048217, §II): vertical rise to Mission.t_kick_s; the thrust
    attitude θ (above the local horizontal) then pitches down from 90° at a constant rate rate_deg_s until the dynamic
    pressure reaches end_q_Pa (Ares I: 150 psf); over the next blend_s seconds (Ares I: 6 s) the vehicle returns to
    the gravity turn (α = 0), here with α ramped linearly to zero (ramp shape assumed; the paper gives only the
    duration). Gravity turn after that. The rate is the free parameter, optimised like the old kick angle (Ares I:
    "only a very narrow range of pitch rates need be considered ... 0.5 deg/s to 1.5 deg/s").

    Alternative end condition (Benedikter et al. 2020, VEGA, AAS 20-647, Table 5 and §"First guess"): fixed pitch-over
    duration_s (VEGA: 6.6 s) with θ linear in time, chosen so α ≈ 0 at the end; use end_q_Pa=None, blend_s=0.

    Not modelled in the pitch-over: body normal force (lift) at α ≠ 0, attitude dynamics (rate reached instantly;
    see docs/pitchover_2026-11-24.md for the gimbal-authority check)."""
    rate_deg_s: float = 1.0
    end_q_Pa: float | None = 150.0 * PSF_PA
    duration_s: float | None = None
    blend_s: float = 6.0
    # Velocity-indexed phase A (added 2026-12-12, stage-1 policy study; docs/status_2026-12-12.md §9): None = θ linear
    # in time at rate_deg_s (baseline). Else ((V_air [m/s], ...), (θ [deg], ...)), increasing V: θ = min(90°, θ(V))
    # read from the current air-relative speed (linear extrapolation past the ends); rate_deg_s is then unused.
    # Built from a nominal flight with stage1.theta_v_table. The vertical rise still ends at Mission.t_kick_s.
    theta_of_v: tuple | None = None

    def __post_init__(self):
        if (self.end_q_Pa is None) == (self.duration_s is None):
            raise ValueError("set exactly one of end_q_Pa and duration_s")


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


def make_program(kind, params, t_f, t_bo, gam_f_deg, alpha_f_deg=0.0, resume=None):
    """Commanded alpha [deg] as a function of (t, gamma_air [deg]). gam_f_deg / alpha_f_deg: air-relative flight-path
    angle and angle of attack when the program starts (alpha_f is nonzero only after a pitch-over hand-off; only
    "freeze" uses it). resume ("freeze" only): (rate [deg/s], end attitude [deg]) of the nominal pitch-over to resume
    after the hold; None = no resume (hold, then ramp out)."""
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
    if kind == "freeze":
        dur = max(float(params[0]), 0.0)
        th_hold = gam_f_deg + alpha_f_deg
        rate, th_end = resume if resume is not None else (1.0, th_hold)
        th_end = min(th_end, th_hold)                     # never pitch back up
        t_r = dur + (th_hold - th_end) / rate             # end of the resumed pitch-over, from t_f [s]
        def f(t, gam):
            tau = t - t_f
            th = th_hold if tau <= dur else max(th_hold - rate * (tau - dur), th_end)
            return (th - gam) * float(np.clip(1.0 - (tau - t_r) / FREEZE_BLEND_S, 0.0, 1.0))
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
    if kind == "freeze":                  # Saturn V's suggested schedule spans 0-60 s
        return [(d,) for d in (0.0, 5.0, 10.0, 20.0, 30.0, 45.0, 60.0, 90.0)]
    raise ValueError(kind)
