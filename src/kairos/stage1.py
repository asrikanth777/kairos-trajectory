"""Stage 1: liftoff to MECO, inertial planar polar EOM with drag (AE443_Stage2Sim §1b).

One integrator for every stage-1 case; the variants are arguments, not copies:
  * nominal                  fly(veh, mis, kick)
  * engine-out at t_fail     fly(veh, mis, kick, t_fail=60.0)            (frac of the thrust survives)
  * steered after a failure  fly(veh, mis, kick, t_fail=60.0, steering=Steering("knots", (10, 10, 10)))
Replaces Stage2Sim simulate_s1i, kairos.engine_out.simulate_s1i_eo and kairos.engine_out_steer.simulate_s1_steer
(identical step for step; tests/test_golden.py).

State y = [r, φ, v_r, v_θ, m] (inertial). Vertical rise (thrust radial) to t_kick, then either an instantaneous
rotation of the air-relative velocity by kick_deg (Mission.pitchover None, the original Stage2Sim model) or a finite
pitch-over (Mission.pitchover = steering.PitchOver; kick_deg unused), then gravity turn (thrust along the air-relative
velocity) unless a steering law adds α. Thrust T = min(T_max, a_cap·m) (throttle to hold the acceleration cap), constant exhaust velocity.
Optional max-q throttle (Mission.q_limit_Pa, off by default; added 2026-12-10): throttle_q holds q at the limit, floor
Mission.throttle_min; burnout is then found on mass (the full-thrust t_bo of event_times is only a lower bound).
"""
from dataclasses import replace
from functools import lru_cache

import numpy as np

from kairos.integrate import rk4
from kairos.steering import alpha_limit_deg, make_program

NOMINAL = float("inf")
ENGINES_OUT_FRAC = 2.0 / 3.0


def throttle_q(T, T_max, mis, y, w_in, gr, rho, Va, dr, dt_, cos_al):
    """Thrust [N] after the max-q throttle (Mission.q_limit_Pa; T unchanged when it is None).

    Commands the thrust that gives dq/dt = (q_lim - q) / tau, q = ½ρVa² (air-relative): with
    dq/dt = ½ ρ'(h) v_r Va² + ρ Va dVa/dt and dVa/dt affine in T (thrust component along the air-relative velocity
    T cos α / m), solved for T and clipped to [throttle_min·T_max, T] (T already holds the 6 g cap). Far below the
    limit the commanded thrust exceeds T (full thrust); approaching it the law throttles back so q settles on q_lim
    with time constant tau. dr, dt_: drag (and normal-force) acceleration components [m/s²] already in the EOM.
    Assumptions: instantaneous throttle response; density gradient by central difference (±1 m); thrust and Isp
    independent of throttle (constant c)."""
    q_lim = mis.q_limit_Pa
    if q_lim is None or T <= 0.0 or Va < 1.0 or rho <= 0.0 or cos_al < 1e-3:
        return T
    r, ph, vr, vt, m = y
    h = r - mis.earth.r_m
    drho = (mis.atmosphere(h + 1.0)[0] - mis.atmosphere(h - 1.0)[0]) / 2.0
    vta = vt - w_in * r
    dvr0 = vt * vt / r - gr - dr                     # accelerations without thrust
    dvta0 = -vr * vt / r - dt_ - w_in * vr
    dVa0 = (vr * dvr0 + vta * dvta0) / Va
    q = 0.5 * rho * Va**2
    T_q = m / cos_al * ((q_lim - q) / mis.q_hold_tau_s - 0.5 * drho * vr * Va**2) / (rho * Va) - m / cos_al * dVa0
    return min(T, max(mis.throttle_min * T_max, T_q))


def derivs(y, veh, mis, T_max, c, vertical, thrust_on=True, w_in=None, grav="mu"):
    """Gravity-turn EOM (thrust along the air-relative velocity, or radial when vertical). grav "mu": μ/r²;
    "g0": g0 (R/r)² (regression against the Earth-relative model). Thrust: min(T_max, a_cap·m), then the max-q
    throttle when Mission.q_limit_Pa is set (not in the vertical rise)."""
    e = mis.earth
    w_in = mis.w_in if w_in is None else w_in
    r, ph, vr, vt, m = y
    gr = e.mu / r**2 if grav == "mu" else 9.80665 * (e.r_m / r)**2
    rho, a_snd = mis.atmosphere(r - e.r_m)
    vta = vt - w_in * r
    Va = np.hypot(vr, vta)
    D = 0.5 * veh.aero.cd(Va / a_snd) * veh.aero.s_ref * rho * Va**2
    T = min(T_max, veh.a_cap * m) if thrust_on else 0.0
    ur, ut = (1.0, 0.0) if (vertical or Va < 1e-9) else (vr / Va, vta / Va)
    dr, dt_ = (D / m * vr / Va, D / m * vta / Va) if Va > 1e-9 else (0.0, 0.0)
    if not vertical:
        T = throttle_q(T, T_max, mis, y, w_in, gr, rho, Va, dr, dt_, 1.0)
    a = T / m
    return np.array([vr, vt / r, vt * vt / r - gr + a * ur - dr, -vr * vt / r + a * ut - dt_, -T / c])


def derivs_steered(t, y, veh, mis, T_max, c, w_in, alpha_cmd, qa_max, alpha_max, grav="mu", normal_force=False):
    """As derivs, with the thrust rotated by α from the air-relative velocity. normal_force: body normal force
    Aero.cn(α) on top of the axial C_D (lift perpendicular to the velocity toward the thrust side, plus C_N sin α of
    drag)."""
    e, aero = mis.earth, veh.aero
    r, ph, vr, vt, m = y
    gr = e.mu / r**2 if grav == "mu" else 9.80665 * (e.r_m / r)**2
    rho, a_snd = mis.atmosphere(r - e.r_m)
    vta = vt - w_in * r
    Va = np.hypot(vr, vta)
    D = 0.5 * aero.cd(Va / a_snd) * aero.s_ref * rho * Va**2
    T = min(T_max, veh.a_cap * m)
    ur, ut = (vr / Va, vta / Va) if Va > 1e-9 else (1.0, 0.0)
    gam = np.degrees(np.arctan2(vr, vta)) if Va > 1e-9 else 90.0
    lim = alpha_limit_deg(0.5 * rho * Va**2, qa_max, alpha_max)
    al = np.radians(np.clip(alpha_cmd(t, gam), -lim, lim))
    tr, tt = ur * np.cos(al) + ut * np.sin(al), ut * np.cos(al) - ur * np.sin(al)
    dr, dt_ = (D / m * ur, D / m * ut) if Va > 1e-9 else (0.0, 0.0)
    if normal_force and Va > 1e-9 and al != 0.0:
        qS, CA = 0.5 * rho * Va**2 * aero.s_ref, aero.cd(Va / a_snd)
        CN = aero.cn(al)
        Dn, Ln = qS * (CA * np.cos(al) + CN * np.sin(al)), qS * (CN * np.cos(al) - CA * np.sin(al))
        nr, nt = ut, -ur
        dr, dt_ = (Dn * ur - Ln * nr) / m, (Dn * ut - Ln * nt) / m
    T = throttle_q(T, T_max, mis, y, w_in, gr, rho, Va, dr, dt_, float(np.cos(al)))
    a = T / m
    return np.array([vr, vt / r, vt * vt / r - gr + a * tr - dr, -vr * vt / r + a * tt - dt_, -T / c])


def event_times(veh, t_fail=NOMINAL, frac=ENGINES_OUT_FRAC):
    """(t_sw, t_bo) [s]: time the acceleration cap is reached (= t_bo if never) and burnout, for full thrust before
    t_fail and frac of it after. Constant Isp, so mass flow scales with thrust."""
    T1, c1, a_cap = veh.s1.engine.thrust_N, veh.s1.engine.c_ms, veh.a_cap
    m0, mf = veh.m0_1, veh.mf_1
    m_sw = T1 / a_cap
    # Cap never reached (m_sw <= mf: heavy upper stack / fairing, or low thrust): full thrust to burnout, t_sw = t_bo.
    # Before 2026-11-28 this case returned t_sw > t_bo and fly() integrated to t_sw, burning propellant below mf_1.
    t_sw = (m0 - max(m_sw, mf)) * c1 / T1
    if not np.isfinite(t_fail) or t_fail >= t_sw:
        if np.isfinite(t_fail):
            raise ValueError("failure after the stage-1 throttle-down is not modelled")
        if m_sw <= mf:
            return t_sw, t_sw
        return t_sw, t_sw + c1 / a_cap * np.log(m_sw / mf)
    Tb = frac * T1
    m_f = m0 - T1 * t_fail / c1
    m_sw2 = Tb / a_cap
    if m_sw2 > mf:
        t_sw2 = t_fail + (m_f - m_sw2) * c1 / Tb
        return t_sw2, t_sw2 + c1 / a_cap * np.log(m_sw2 / mf)
    t_bo = t_fail + (m_f - mf) * c1 / Tb
    return t_bo, t_bo


def fly(veh, mis, kick_deg, t_fail=NOMINAL, frac=ENGINES_OUT_FRAC, steering=None, dt=0.1, w_in=None, grav="mu"):
    """Stage 1 from liftoff to burnout. kick_deg is the stage-1 turn parameter: the kick angle [deg] when
    mis.pitchover is None, the pitch-over rate [deg/s] otherwise (None: mis.pitchover.rate_deg_s).
    Returns a dict of histories (SI; angles noted):
    t, r, phi, vr, vt, m, q [Pa], mach, theta [rad, thrust above horizontal], v (air-relative speed),
    gam [deg, air-relative flight-path angle], h, x (in-plane arc × R), v_i (inertial speed), alpha_deg, qalpha_kPa_deg;
    scalars t_sw, t_bo, y (state at burnout), w_in, t_fail, frac, t_kick, t_steer, steering."""
    Rp = mis.earth.r_m
    T1, c1 = veh.s1.engine.thrust_N, veh.s1.engine.c_ms
    t_kick = mis.t_kick_s
    w_in = mis.w_in if w_in is None else w_in
    atm = mis.atmosphere
    t_sw, t_bo = event_times(veh, t_fail, frac)
    st = steering
    t_steer = t_fail + max(st.t_detect, 0.0) if st is not None else t_fail
    y, t = np.array([Rp, 0.0, 0.0, w_in * Rp, veh.m0_1]), 0.0
    rows = [(0.0, *y, 0.0, 0.0, np.pi / 2, np.pi / 2, 0.0, 0.0)]
    prog = None
    a_prev = [0.0, 0.0]
    po = mis.pitchover
    if po is not None and kick_deg is not None:      # turn parameter = pitch rate [deg/s] in pitch-over mode
        po = replace(po, rate_deg_s=float(kick_deg))
    po_out = {}
    if po is not None and np.isfinite(t_fail):
        # docs/engine_out_pitchover_2026-11-24.md §2.3: below thrust = weight at the failure the vehicle cannot climb
        # (two Raptors: before ~T+5.6 s). Not flown; counted as vehicle loss near the pad.
        m_f = veh.m0_1 - T1 * min(t_fail, t_sw) / c1
        if frac * T1 < m_f * mis.earth.mu / Rp**2:
            raise RuntimeError(f"engine out at T+{t_fail:g} s: thrust {frac * T1 / 1e6:.2f} MN below weight "
                               f"{m_f * mis.earth.mu / Rp**2 / 1e6:.2f} MN, vehicle cannot climb")
    # pitch-over hands over to the steering law at t_steer if that falls inside it (decision D2)
    t_handover = t_steer if (po is not None and st is not None and np.isfinite(t_fail)) else np.inf

    def limited(prog_):
        """prog_ with the rate limit about a_prev (the rate-limited alpha at the start of the step)."""
        if st.alpha_rate is None:
            return prog_
        rate = st.alpha_rate
        return lambda tt, gam: float(np.clip(prog_(tt, gam), a_prev[0] - rate * (tt - a_prev[1]),
                                             a_prev[0] + rate * (tt - a_prev[1])))

    def air(y):
        rho, a = atm(y[0] - Rp)
        vta = y[3] - w_in * y[0]; Va = np.hypot(y[2], vta)
        ga = np.arctan2(y[2], vta) if Va > 1e-9 else np.pi / 2
        return rho, a, Va, ga

    def rec(t, y, vertical, al_deg=0.0):
        rho, a, Va, ga = air(y)
        th = np.pi / 2 if vertical else ga + np.radians(al_deg)
        rows.append((t, *y, 0.5 * rho * Va**2, Va / a, th, ga, Va, al_deg))

    bounds = sorted({t_kick, t_sw, t_bo} | ({t_fail} if t_fail < t_bo else set())
                    | ({t_steer} if st is not None and t_fail < t_steer < t_bo else set()))
    for t_end in bounds:
        vertical = t_end <= t_kick + 1e-9
        failed = t_end > t_fail + 1e-9
        T_max = frac * T1 if failed else T1
        steer = st is not None and t_end > t_steer + 1e-9 and not vertical and t_end > t + 1e-9
        if steer and prog is None:
            al0 = rows[-1][11]                    # α at the handover (0 except after a pitch-over hand-off)
            resume = _freeze_resume(veh, mis, po, dt, w_in, grav) if st.kind == "freeze" and po is not None else None
            prog = limited(make_program(st.kind, st.params, t_steer, t_bo, np.degrees(air(y)[3]), al0, resume))
            a_prev[:] = [al0, t]
        if steer:
            f = lambda tt, yy: derivs_steered(tt, yy, veh, mis, T_max, c1, w_in, prog, st.qa_max, st.alpha_max,
                                              grav, st.normal_force)
        else:
            f = lambda tt, yy: derivs(yy, veh, mis, T_max, c1, vertical, True, w_in, grav)
        while t < t_end - 1e-9:
            dt_ = min(dt, t_end - t)
            y = rk4(f, t, y, dt_)
            t += dt_
            if y[0] < Rp:
                raise RuntimeError(f"hit the ground (kick {kick_deg} deg, engine out at T+{t_fail:g} s)")
            if steer:
                rho, a, Va, ga = air(y)
                lim = alpha_limit_deg(0.5 * rho * Va**2, st.qa_max, st.alpha_max)
                al = float(np.clip(prog(t, np.degrees(ga)), -lim, lim))
                a_prev[:] = [al, t]
            else:
                al = 0.0
            rec(t, y, vertical, al)
        if abs(t_end - t_kick) < 1e-9 and po is not None:
            if t_handover > t + 1e-9:             # else: failure detected during the rise, steering starts now (D1/D2)
                y, t, po_out = _pitchover(y, t, po, veh, mis, T1, c1, w_in, grav, dt, rec, air, t_sw,
                                          t_fail=t_fail, frac=frac, t_stop=t_handover)
        elif abs(t_end - t_kick) < 1e-9:
            vta = y[3] - w_in * y[0]; Va = np.hypot(y[2], vta); ga = np.radians(90.0 - kick_deg)
            y[2], y[3] = Va * np.sin(ga), Va * np.cos(ga) + w_in * y[0]
            rec(t, y, False)
    if mis.q_limit_Pa is not None:
        # The max-q throttle saved propellant, so burnout comes after the full-thrust t_bo of event_times: keep
        # flying the last segment's EOM until the stage-1 propellant is gone (last step cut on mass).
        mf1 = veh.mf_1
        while y[4] > mf1 + 1e-6:
            y_prev, t_prev = y.copy(), t
            y = rk4(f, t, y, dt); t += dt
            if y[4] < mf1:
                h_ = dt * (y_prev[4] - mf1) / (y_prev[4] - y[4])
                y = rk4(f, t_prev, y_prev, h_); t = t_prev + h_
            if steer:
                rho, a, Va, ga = air(y)
                lim = alpha_limit_deg(0.5 * rho * Va**2, st.qa_max, st.alpha_max)
                al = float(np.clip(prog(t, np.degrees(ga)), -lim, lim))
                a_prev[:] = [al, t]
            else:
                al = 0.0
            rec(t, y, False, al)
        t_bo = t
    A = np.array(rows)
    return dict(t=A[:, 0], r=A[:, 1], phi=A[:, 2], vr=A[:, 3], vt=A[:, 4], m=A[:, 5], q=A[:, 6], mach=A[:, 7],
                theta=A[:, 8], v=A[:, 10], gam=np.degrees(A[:, 9]), h=A[:, 1] - Rp, x=A[:, 2] * Rp,
                v_i=np.hypot(A[:, 3], A[:, 4]), alpha_deg=A[:, 11], qalpha_kPa_deg=A[:, 6] / 1e3 * np.abs(A[:, 11]),
                t_sw=t_sw, t_bo=t_bo, y=y.copy(), w_in=w_in, t_fail=t_fail, frac=frac, t_kick=t_kick,
                t_steer=t_steer, steering=st, alpha_rate=None if st is None else st.alpha_rate,
                normal_force=False if st is None else st.normal_force, pitchover=po, **po_out)


@lru_cache(maxsize=64)
def _freeze_resume(veh, mis, po, dt, w_in, grav):
    """(rate [deg/s], end attitude [deg]) of the nominal pitch-over that the chi-freeze resumes. End attitude = θ at
    the nominal phase-A end (90° − rate × nominal duration), so the resumed program is the nominal one shifted later
    by the freeze (Saturn V: the time-based tilt program resumes, Boeing D5-15555-4 §2.3). Fixed-duration mode needs
    no flight; the q-trigger mode takes the trigger time from the nominal (no-failure) flight."""
    if po.duration_s is not None:
        return po.rate_deg_s, 90.0 - po.rate_deg_s * po.duration_s
    H0 = fly(veh, replace(mis, pitchover=po), po.rate_deg_s, dt=dt, w_in=w_in, grav=grav)
    return po.rate_deg_s, float(H0["theta_po_trig_deg"])


def _pitchover(y, t, po, veh, mis, T_max, c, w_in, grav, dt, rec, air, t_sw, t_fail=NOMINAL,
               frac=ENGINES_OUT_FRAC, t_stop=np.inf):
    """Finite pitch-over from t (= end of the vertical rise), see steering.PitchOver. Phase A: thrust attitude
    θ = 90° − rate·(t − t0) until q ≥ end_q_Pa (checked after each step, so the trigger is late by < dt) or for
    duration_s (exact). Phase B: α ramps linearly from its phase-A end value to 0 over blend_s. Advances y, t and
    records every step through rec. Returns (y, t, dict of pitch-over results).

    Engine-out (docs/engine_out_pitchover_2026-11-24.md D2): thrust is frac·T_max after t_fail (steps are split at
    t_fail), and the sequence stops at t_stop (failure + detection, when a steering law takes over); then the dict
    has t_po_stop and the keys of the phases not reached are absent."""
    t0 = t
    if po.theta_of_v is None:
        theta = lambda tt, yy: 90.0 - po.rate_deg_s * (tt - t0)
    else:
        vtab, thtab = (np.asarray(v, float) for v in po.theta_of_v)

        def theta(tt, yy):
            Va = np.hypot(yy[2], yy[3] - w_in * yy[0])
            return min(90.0, _interp_extrap(Va, vtab, thtab))
    thrust = lambda t_end_: frac * T_max if t_end_ > t_fail + 1e-9 else T_max
    step = lambda f, T_, t_, y_: derivs_steered(t_, y_, veh, mis, T_, c, w_in, lambda tt, gam: f(tt, gam, y_), None,
                                                90.0, grav)

    def advance(f, h):
        """One step of length ≤ h, cut at t_fail and t_stop; returns (y, t, stopped)."""
        nonlocal y, t
        for edge in (t_fail, t_stop):
            if t + 1e-9 < edge < t + h:
                h = edge - t
        y = rk4(lambda tt, yy: step(f, thrust(t + h), tt, yy), t, y, h); t += h
        return abs(t - t_stop) < 1e-9

    stop = lambda: (y, t, dict(t_po_stop=t, **out))
    out = {}
    cmd_a = lambda tt, gam, yy: theta(tt, yy) - gam
    while True:
        h = dt if po.duration_s is None else min(dt, t0 + po.duration_s - t)
        if h <= 1e-9:
            break
        stopped = advance(cmd_a, h)
        rho, a, Va, ga = air(y)
        al = theta(t, y) - np.degrees(ga)
        rec(t, y, False, al)
        if stopped:
            return stop()
        if po.end_q_Pa is not None and 0.5 * rho * Va**2 >= po.end_q_Pa:
            break
        if theta(t, y) <= 0.0 or t >= t_sw:
            raise RuntimeError("pitch-over did not reach its end condition before θ = 0 or the throttle-down")
    t_trig, al_trig, th_trig = t, theta(t, y) - np.degrees(air(y)[3]), theta(t, y)
    out = dict(t_po_trig=t_trig, theta_po_trig_deg=th_trig, alpha_po_trig_deg=al_trig)
    cmd_b = lambda tt, gam, yy=None: al_trig * max(0.0, 1.0 - (tt - t_trig) / po.blend_s) if po.blend_s > 0 else 0.0
    while t < t_trig + po.blend_s - 1e-9:
        stopped = advance(cmd_b, min(dt, t_trig + po.blend_s - t))
        rec(t, y, False, cmd_b(t, None))
        if stopped:
            return stop()
    return y, t, dict(out, t_po_end=t, gam_po_end_deg=float(np.degrees(air(y)[3])))


def _interp_extrap(x, xs, ys):
    """np.interp with linear extrapolation from the end segments."""
    if x < xs[0]:
        return float(ys[0] + (x - xs[0]) * (ys[1] - ys[0]) / (xs[1] - xs[0]))
    if x > xs[-1]:
        return float(ys[-1] + (x - xs[-1]) * (ys[-1] - ys[-2]) / (xs[-1] - xs[-2]))
    return float(np.interp(x, xs, ys))


def theta_v_table(H):
    """(V_air, θ [deg]) of a flown pitch-over's phase A (t_kick to the q trigger), for PitchOver.theta_of_v: the
    time-based program re-expressed against air-relative speed. H = fly(...) history of a pitch-over flight."""
    t = H["t"]
    k = (t >= H["t_kick"] - 1e-9) & (t <= H["t_po_trig"] + 1e-9)
    v, th = H["v"][k], np.degrees(H["theta"][k])
    if np.any(np.diff(v) <= 0):
        raise ValueError("air speed not increasing over the pitch-over: cannot index on it")
    return tuple(float(x) for x in v), tuple(float(x) for x in th)


def thrust_history(H, veh, mis, frac=ENGINES_OUT_FRAC):
    """Stage-1 thrust [N] at each sample of a stage-1 history H (stage1.fly). Without the max-q throttle
    (mis.q_limit_Pa None): min(T_max, a_cap·m) with T_max = frac·T1 after H["t_fail"] (the integrator's law, as before).
    With it: from the flown mass history, T = -dm/dt · c per step (exact step average of the RK4 integration), mapped to
    the samples by averaging the two adjacent steps (zero-length steps at an instantaneous kick are skipped)."""
    T1, c1, t, m = veh.s1.engine.thrust_N, veh.s1.engine.c_ms, H["t"], H["m"]
    if mis.q_limit_Pa is None:
        T_max = np.where(t < H.get("t_fail", NOMINAL) - 1e-9, T1, frac * T1)
        return np.minimum(T_max, veh.a_cap * m)
    dt = np.diff(t)
    seg = dt > 1e-12
    Ts = np.where(seg, -np.diff(m) / np.where(seg, dt, 1.0) * c1, np.nan)
    k = np.flatnonzero(seg)
    Ts = np.interp(np.arange(len(Ts)), k, Ts[k])                 # fill zero-length steps from their neighbours
    T = np.empty(len(t))
    T[0], T[-1] = Ts[0], Ts[-1]
    T[1:-1] = 0.5 * (Ts[:-1] + Ts[1:])
    return T


def staging_state(H, veh, mis, dt=0.1):
    """Unpowered coast of stage 2 alone for mis.t_stage_s after MECO (drag on); returns the stage-2 ignition state."""
    y = H["y"].copy(); y[4] = veh.m0_2; t = 0.0
    T2, c2 = veh.s2.engine.thrust_N, veh.s2.engine.c_ms
    f = lambda tt, yy: derivs(yy, veh, mis, T2, c2, False, False, H["w_in"])
    while t < mis.t_stage_s - 1e-9:
        dt_ = min(dt, mis.t_stage_s - t)
        y = rk4(f, t, y, dt_); t += dt_
    return y


def max_q_index(H):
    """Index of max-q over ascending flight (gam > 0), as Stage2Sim. Engine-out cases can descend: see summaries."""
    idx = np.where(H["gam"] > 0)[0]
    return idx[np.argmax(H["q"][idx])]
