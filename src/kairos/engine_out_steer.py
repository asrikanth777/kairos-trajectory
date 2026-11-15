"""Stage-1 engine-out with a causal post-failure pitch program (separate from kairos.engine_out, which is unchanged)."""
import numpy as np

from kairos import engine_out as eo

PROGRAMS = ("knots", "lintan", "rate")
ALPHA_MAX_DEG = 10.0
CN_NOSE_PER_RAD = 2.0
CN_BODY_PER_RAD2 = 13.0


def cn_estimate(al_rad):
    """Normal-force coefficient on S_REF at angle of attack al [rad]: linear nose term + quadratic body crossflow term (Allen-Perkins). Estimate (+-30 %) until aero data replace it; Mach-independent."""
    return CN_NOSE_PER_RAD * al_rad + CN_BODY_PER_RAD2 * al_rad * abs(al_rad)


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


def _derivs_steer(g, t, y, T_max, c, a_cap, w_in, alpha_cmd, qa_max, alpha_max, grav="mu", normal_force=False):
    """Stage2Sim derivs_s1i with the thrust rotated by alpha from the air-relative velocity. normal_force: body normal force cn_estimate(alpha) on the axial C_D (lift perpendicular to the velocity, toward the thrust side, plus C_N sin alpha of drag)."""
    mu, Rp, g0 = g["mu"], g["Rp"], g["g0"]
    r, ph, vr, vt, m = y
    gr = mu / r**2 if grav == "mu" else g0 * (Rp / r)**2
    rho, a_snd = g["ATM"](r - Rp)
    vta = vt - w_in * r
    Va = np.hypot(vr, vta)
    D = 0.5 * g["CD_FN"](Va / a_snd) * g["S_REF"] * rho * Va**2
    T = min(T_max, a_cap * m)
    ur, ut = (vr / Va, vta / Va) if Va > 1e-9 else (1.0, 0.0)
    gam = np.degrees(np.arctan2(vr, vta)) if Va > 1e-9 else 90.0
    lim = alpha_limit_deg(0.5 * rho * Va**2, qa_max, alpha_max)
    al = np.radians(np.clip(alpha_cmd(t, gam), -lim, lim))
    tr, tt = ur * np.cos(al) + ut * np.sin(al), ut * np.cos(al) - ur * np.sin(al)
    dr, dt_ = (D / m * ur, D / m * ut) if Va > 1e-9 else (0.0, 0.0)
    if normal_force and Va > 1e-9 and al != 0.0:
        qS, CA = 0.5 * rho * Va**2 * g["S_REF"], g["CD_FN"](Va / a_snd)
        CN = cn_estimate(al)
        Dn, Ln = qS * (CA * np.cos(al) + CN * np.sin(al)), qS * (CN * np.cos(al) - CA * np.sin(al))
        nr, nt = ut, -ur
        dr, dt_ = (Dn * ur - Ln * nr) / m, (Dn * ut - Ln * nt) / m
    a = T / m
    return np.array([vr, vt / r, vt * vt / r - gr + a * tr - dr, -vr * vt / r + a * tt - dt_, -T / c])


def simulate_s1_steer(g, kick_deg, veh, t_fail, kind=None, params=None, qa_max=None, alpha_max=ALPHA_MAX_DEG,
                      frac=eo.ENGINES_OUT_FRAC, dt=0.1, w_in=None, t_detect=0.0, alpha_rate=None, normal_force=False):
    """Stage 1 with an engine-out at t_fail and, from t_fail + t_detect, the pitch program (kind, params). kind None = gravity turn (then identical, step for step, to kairos.engine_out.simulate_s1i_eo). Returns the simulate_s1i keys plus alpha_deg and qalpha_kPa_deg histories."""
    derivs, rk4_step, ATM, Rp = g["derivs_s1i"], g["rk4_step"], g["ATM"], g["Rp"]
    T1, c1 = g["T1"], g["c1"]
    t_kick = g["T_KICK"]
    w_in = g["W_IN"] if w_in is None else w_in
    t_sw, t_bo = eo.s1_event_times(g, veh, t_fail, frac)
    t_steer = t_fail + max(t_detect, 0.0)
    y, t = np.array([Rp, 0.0, 0.0, w_in * Rp, veh["m0_1"]]), 0.0
    rows = [(0.0, *y, 0.0, 0.0, np.pi / 2, np.pi / 2, 0.0, 0.0)]
    prog = None
    a_prev = [0.0, 0.0]

    def limited(prog_):
        """prog_ with the rate limit about a_prev (the rate-limited alpha at the start of the step)."""
        if alpha_rate is None:
            return prog_
        return lambda tt, gam: float(np.clip(prog_(tt, gam), a_prev[0] - alpha_rate * (tt - a_prev[1]),
                                             a_prev[0] + alpha_rate * (tt - a_prev[1])))

    def air(y):
        rho, a = ATM(y[0] - Rp)
        vta = y[3] - w_in * y[0]; Va = np.hypot(y[2], vta)
        ga = np.arctan2(y[2], vta) if Va > 1e-9 else np.pi / 2
        return rho, a, Va, ga

    def rec(t, y, vertical, al_deg=0.0):
        rho, a, Va, ga = air(y)
        th = np.pi / 2 if vertical else ga + np.radians(al_deg)
        rows.append((t, *y, 0.5 * rho * Va**2, Va / a, th, ga, Va, al_deg))

    bounds = sorted({t_kick, t_sw, t_bo} | ({t_fail} if t_fail < t_bo else set())
                    | ({t_steer} if t_fail < t_steer < t_bo else set()))
    for t_end in bounds:
        vertical = t_end <= t_kick + 1e-9
        failed = t_end > t_fail + 1e-9
        T_max = frac * T1 if failed else T1
        steer = t_end > t_steer + 1e-9 and kind is not None and not vertical
        if steer and prog is None:
            prog = limited(make_program(kind, params, t_steer, t_bo, np.degrees(air(y)[3])))
            a_prev[:] = [0.0, t]
        while t < t_end - 1e-9:
            dt_ = min(dt, t_end - t)
            if steer:
                f = lambda tt, yy: _derivs_steer(g, tt, yy, T_max, c1, veh["a_cap"], w_in, prog, qa_max, alpha_max,
                                                 normal_force=normal_force)
                k1 = f(t, y); k2 = f(t + dt_ / 2, y + dt_ / 2 * k1)
                k3 = f(t + dt_ / 2, y + dt_ / 2 * k2); k4 = f(t + dt_, y + dt_ * k3)
                y = y + dt_ / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
            else:
                y = rk4_step(derivs, y, dt_, T_max, c1, veh["a_cap"], vertical, True, w_in, "mu")
            t += dt_
            if y[0] < Rp:
                raise RuntimeError(f"hit the ground (engine out at T+{t_fail:g} s, {kind})")
            if steer:
                rho, a, Va, ga = air(y)
                lim = alpha_limit_deg(0.5 * rho * Va**2, qa_max, alpha_max)
                al = float(np.clip(prog(t, np.degrees(ga)), -lim, lim))
                a_prev[:] = [al, t]
            else:
                al = 0.0
            rec(t, y, vertical, al)
        if abs(t_end - t_kick) < 1e-9:
            vta = y[3] - w_in * y[0]; Va = np.hypot(y[2], vta); ga = np.radians(90.0 - kick_deg)
            y[2], y[3] = Va * np.sin(ga), Va * np.cos(ga) + w_in * y[0]
            rec(t, y, False)
    A = np.array(rows)
    return dict(t=A[:, 0], r=A[:, 1], phi=A[:, 2], vr=A[:, 3], vt=A[:, 4], m=A[:, 5], q=A[:, 6], mach=A[:, 7],
                theta=A[:, 8], v=A[:, 10], gam=np.degrees(A[:, 9]), h=A[:, 1] - Rp, x=A[:, 2] * Rp,
                v_i=np.hypot(A[:, 3], A[:, 4]), t_sw=t_sw, t_bo=t_bo, y=y.copy(), w_in=w_in,
                t_fail=t_fail, frac=frac, alpha_deg=A[:, 11], qalpha_kPa_deg=A[:, 6] / 1e3 * np.abs(A[:, 11]),
                t_kick=t_kick, t_steer=t_steer, alpha_rate=alpha_rate, normal_force=normal_force)


def fly(g, t_fail, kind=None, params=None, qa_max=None, guess=None, alpha_max=ALPHA_MAX_DEG, t_detect=0.0,
        alpha_rate=None, normal_force=False):
    """Full ascent (stage 2 re-solved) with the steered stage 1. Returns (ascent dict or None, stage-1 dict or None)."""
    kick = g["KICK_CASE"] if "KICK_CASE" in g else g["KICK"]
    veh = g["vehicle"]()
    try:
        H = simulate_s1_steer(g, kick, veh, t_fail, kind, params, qa_max, alpha_max, t_detect=t_detect,
                              alpha_rate=alpha_rate, normal_force=normal_force)
    except RuntimeError:
        return None, None
    orig = g["simulate_s1i"]
    g["simulate_s1i"] = lambda kk, vv, **kw: H
    try:
        R = g["ascent"](kick, veh=veh, guess=guess or (g["B"]["th0"], g["B"]["k"]))
    except (RuntimeError, TypeError):
        R = None
    finally:
        g["simulate_s1i"] = orig
    return R, H


def start_grid(kind, alpha_max=ALPHA_MAX_DEG):
    """Coarse starting points per program, scaled with the alpha cap (deg; deg & 1e-2/s; deg/s & s)."""
    a = alpha_max
    if kind == "knots":
        lv = (0.0, a / 3, 2 * a / 3, a)
        return [(a0, a1, a2) for a0 in lv for a1 in lv for a2 in (-a / 2, 0.0, a / 2)]
    if kind == "lintan":
        return [(th0, k) for th0 in (30.0, 45.0, 60.0, 75.0, 85.0) for k in (0.5, 1.0, 2.0, 4.0)]
    if kind == "rate":
        return [(r, d) for r in (-0.5, 0.0, 0.25, 0.5, 1.0) for d in (10.0, 30.0, 60.0, 120.0, 250.0)]
    raise ValueError(kind)


START = {k: start_grid(k) for k in PROGRAMS}


def optimise_restarts(g, t_fail, kind, qa_max, guess=None, alpha_max=ALPHA_MAX_DEG, seeds=(), n_starts=3,
                      maxiter=150, t_detect=0.0, alpha_rate=None, normal_force=False):
    """As optimise(), but Nelder-Mead from the best n_starts points of start_grid + seeds (e.g. the optimum at a tighter alpha cap, which stays feasible at a looser one). t_detect, alpha_rate: see simulate_s1_steer. Returns (params, ascent dict, stage-1 dict, score)."""
    from scipy.optimize import minimize
    mu = g["mu"]
    kw = dict(t_detect=t_detect, alpha_rate=alpha_rate, normal_force=normal_force)

    def score(p):
        R, H = fly(g, t_fail, kind, p, qa_max, guess, alpha_max, **kw)
        if R is not None:
            return R["dv_avail"]
        if H is None:
            return -2e4
        v2 = H["vr"][-1] ** 2 + H["vt"][-1] ** 2
        return -1e4 + 1e-4 * (0.5 * v2 - mu / H["r"][-1])
    pts = [np.asarray(p, float) for p in list(start_grid(kind, alpha_max)) + list(seeds)]
    scored = sorted(((score(p), i) for i, p in enumerate(pts)), reverse=True)
    best_s, best_p = scored[0][0], pts[scored[0][1]]
    for s0, i in scored[:n_starts]:
        o = minimize(lambda p: -score(p), pts[i], method="Nelder-Mead",
                     options=dict(maxiter=maxiter, xatol=1e-3, fatol=0.05))
        if -o.fun > best_s:
            best_s, best_p = -o.fun, o.x
    R, H = fly(g, t_fail, kind, best_p, qa_max, guess, alpha_max, **kw)
    return best_p, R, H, best_s


def job_chain(spec):
    """One (case, t_fail, program, q·alpha limit) chained over spec["alpha_maxes"] (ascending): each cap is seeded with the optima of the tighter caps. Returns a list of result dicts (one per cap), as job() does."""
    g = _G
    eo.set_case(g, spec["inc_deg"])
    g["KICK_CASE"] = spec["kick_deg"]
    out, seeds = [], [np.asarray(s, float) for s in spec.get("seeds", ())]
    kw = dict(t_detect=spec.get("t_detect", 0.0), alpha_rate=spec.get("alpha_rate"),
              normal_force=spec.get("normal_force", False))
    for am in spec["alpha_maxes"]:
        p, R, H, _ = optimise_restarts(g, spec["t_fail"], spec["kind"], spec["qa_max"], spec.get("guess"),
                                       alpha_max=am, seeds=seeds, n_starts=spec.get("n_starts", 3),
                                       maxiter=spec.get("maxiter", 150), **kw)
        seeds.append(p)
        r = {k: v for k, v in spec.items() if k not in ("alpha_maxes", "seeds", "n_starts", "maxiter")}
        r.update(alpha_max=am, params=[float(v) for v in p], orbit=R is not None,
                 optimiser=f"{'seeded' if spec.get('seeds') else 'chain'}+restarts, "
                           f"{spec.get('n_starts', 3)} x {spec.get('maxiter', 150)} it")
        if R is not None:
            r.update(_summary(g, R, spec["kick_deg"], spec["c3"]))
            r.update(max_alpha_deg=float(np.max(np.abs(H["alpha_deg"]))),
                     max_qalpha_kPa_deg=float(np.max(H["qalpha_kPa_deg"])))
        out.append(r)
    return out


def optimise(g, t_fail, kind, qa_max, guess=None, maxiter=150, alpha_max=ALPHA_MAX_DEG):
    """Best params for one program, load limit and alpha cap: scan start_grid, then Nelder-Mead from the best start. Objective: Δv available after insertion (margin minus a C3-dependent constant). No orbit scores -1e4 plus stage-1 burnout specific energy as a gradient toward feasibility."""
    from scipy.optimize import minimize
    mu = g["mu"]

    def score(p):
        R, H = fly(g, t_fail, kind, p, qa_max, guess, alpha_max)
        if R is not None:
            return R["dv_avail"]
        if H is None:
            return -2e4
        v2 = H["vr"][-1] ** 2 + H["vt"][-1] ** 2
        return -1e4 + 1e-4 * (0.5 * v2 - mu / H["r"][-1])
    best = max(((score(p), p) for p in start_grid(kind, alpha_max)), key=lambda s: s[0])
    o = minimize(lambda p: -score(p), np.asarray(best[1], float), method="Nelder-Mead",
                 options=dict(maxiter=maxiter, xatol=1e-3, fatol=0.05))
    p = o.x if -o.fun >= best[0] else np.asarray(best[1], float)
    R, H = fly(g, t_fail, kind, p, qa_max, guess, alpha_max)
    return p, R, H


def _accels(g, H, veh, frac=eo.ENGINES_OUT_FRAC):
    """Per sample: thrust T [N], drag D [N], unit thrust (tr, tt), unit air-relative velocity (ur, ut), unit inertial velocity (vr_i, vt_i), gravity g_r [m/s^2], in the polar (r, theta) frame. Reconstructed from the history with the same expressions as the equations of motion (thrust level from t vs t_fail; alpha from the recorded history)."""
    r, vr, vt, m = H["r"], H["vr"], H["vt"], H["m"]
    T_max = np.where(H["t"] < H["t_fail"] - 1e-9, g["T1"], frac * g["T1"])
    T = np.minimum(T_max, veh["a_cap"] * m)
    D = H["q"] * g["S_REF"] * g["CD_FN"](H["mach"])
    vta = vt - H["w_in"] * r
    Va = np.hypot(vr, vta)
    ok = Va > 1e-9
    ur = np.where(ok, vr / np.where(ok, Va, 1), 1.0); ut = np.where(ok, vta / np.where(ok, Va, 1), 0.0)
    al = np.radians(H["alpha_deg"])
    k = int(np.argmax(H["t"] >= H.get("t_kick", g["T_KICK"]) - 1e-9))
    vertical = np.arange(len(H["t"])) <= k
    tr = np.where(vertical, 1.0, ur * np.cos(al) + ut * np.sin(al))
    tt = np.where(vertical, 0.0, ut * np.cos(al) - ur * np.sin(al))
    V = np.hypot(vr, vt)
    return dict(T=T, D=D, tr=tr, tt=tt, ur=ur, ut=ut, vr_i=vr / V, vt_i=vt / V, gr=g["mu"] / r**2, m=m)


def loss_budget(g, H, veh, frac=eo.ENGINES_OUT_FRAC):
    """Stage-1 inertial speed budget [m/s]: ideal = ∫T/m dt; gravity = ∫g sin(gamma_i) dt; drag = ∫(D/m) cos(air, inertial) dt; steering = ∫(T/m)(1 - cos(thrust, inertial velocity)) dt; kick = speed change at the instantaneous kick (not produced by thrust, so removed from the speed change). closure = ideal - (|v_end| - |v_0| - kick) - gravity - drag - steering (should be ~0; trapezoid error)."""
    A = _accels(g, H, veh, frac)
    t = H["t"]
    cos_ti = A["tr"] * A["vr_i"] + A["tt"] * A["vt_i"]
    cos_ai = A["ur"] * A["vr_i"] + A["ut"] * A["vt_i"]
    V = np.hypot(H["vr"], H["vt"])
    dt = np.diff(t)
    seg = dt > 0
    trap = lambda y: float(np.sum(0.5 * (y[1:] + y[:-1]) * dt * seg))
    lvl = np.where(t[:-1] < H["t_fail"] - 1e-9, 1.0, frac) * g["T1"]
    aT0 = np.minimum(lvl, veh["a_cap"] * A["m"][:-1]) / A["m"][:-1]
    aT1 = np.minimum(lvl, veh["a_cap"] * A["m"][1:]) / A["m"][1:]
    trap2 = lambda y0, y1: float(np.sum(0.5 * (y0 + y1) * dt * seg))
    ideal = trap2(aT0, aT1)
    out = dict(ideal=ideal, gravity=trap(A["gr"] * A["vr_i"]), drag=trap(A["D"] / A["m"] * cos_ai),
               steering=trap2(aT0 * (1.0 - cos_ti[:-1]), aT1 * (1.0 - cos_ti[1:])),
               kick=float(np.sum(np.diff(V)[~seg])), dV=float(V[-1] - V[0]))
    out["closure"] = out["ideal"] - (out["dV"] - out["kick"]) - out["gravity"] - out["drag"] - out["steering"]
    out["rocket_eq"] = float(g["c1"] * np.log(H["m"][0] / H["m"][-1]))
    return out


def normal_force_g(g, H, cna_per_rad):
    """Neglected aerodynamic normal force N/(m g0) = q S C_Nalpha alpha / (m g0) along the history, for an assumed C_Nalpha [1/rad]. Returns the array (same length as H["t"])."""
    return H["q"] * g["S_REF"] * cna_per_rad * np.radians(np.abs(H["alpha_deg"])) / (H["m"] * g["g0"])


def _summary(g, R, kick, c3):
    """kairos.engine_out.summarize plus Stage2Sim's reserve and allowance [m/s], so the batch scripts form the margin triple from the model's values (no hand-typed 250 / 350)."""
    return {**eo.summarize(g, R, kick, c3), "reserve_ms": float(g["RESERVE_DV"]), "allow_ms": float(g["LOSS_ALLOW"])}


_G = None


def init_worker(nb_path):
    global _G
    import matplotlib
    matplotlib.use("Agg")
    _G = eo.load_stage2sim(nb_path)


def job(spec):
    """spec: case, inc_deg, c3, kick_deg, t_fail, kind (None = gravity turn), qa_max (None = no limit), alpha_max (deg), guess."""
    g = _G
    eo.set_case(g, spec["inc_deg"])
    g["KICK_CASE"] = spec["kick_deg"]
    am = spec.get("alpha_max", ALPHA_MAX_DEG)
    if spec["kind"] is None:
        p, (R, H) = None, fly(g, spec["t_fail"], None, None, None, spec.get("guess"))
    else:
        p, R, H = optimise(g, spec["t_fail"], spec["kind"], spec["qa_max"], spec.get("guess"), alpha_max=am)
    out = {**spec, "params": None if p is None else [float(v) for v in p], "orbit": R is not None}
    if R is not None:
        out.update(_summary(g, R, spec["kick_deg"], spec["c3"]))
        out.update(max_alpha_deg=float(np.max(np.abs(H["alpha_deg"]))),
                   max_qalpha_kPa_deg=float(np.max(H["qalpha_kPa_deg"])))
    return out


def job_fixed(spec):
    """Fly given program parameters (no optimisation), e.g. interpolated from a lookup table of optima vs failure time. spec as job_chain plus params and alpha_max; returns one result dict."""
    g = _G
    eo.set_case(g, spec["inc_deg"])
    g["KICK_CASE"] = spec["kick_deg"]
    R, H = fly(g, spec["t_fail"], spec["kind"], spec["params"], spec["qa_max"], spec.get("guess"), spec["alpha_max"],
               t_detect=spec.get("t_detect", 0.0), alpha_rate=spec.get("alpha_rate"),
               normal_force=spec.get("normal_force", False))
    out = {**spec, "params": [float(v) for v in spec["params"]], "orbit": R is not None, "optimiser": "fixed"}
    if R is not None:
        out.update(_summary(g, R, spec["kick_deg"], spec["c3"]))
        out.update(max_alpha_deg=float(np.max(np.abs(H["alpha_deg"]))),
                   max_qalpha_kPa_deg=float(np.max(H["qalpha_kPa_deg"])))
    return out


def job_nominal(spec):
    """Nominal (no failure) ascent for a new day: best kick (kairos.engine_out.best_kick) and its summary."""
    g = _G
    eo.set_case(g, spec["inc_deg"])
    R, kick = eo.best_kick(g)
    return {**spec, **_summary(g, R, kick, spec["c3"])}


def job_any(spec):
    """Dispatcher for mixed batches (scripts/engine_out_steer_run.py --overnight). spec["job"] in {"chain", "fixed", "single", "nominal"}; always returns a list of result dicts."""
    fn = {"chain": job_chain, "fixed": job_fixed, "single": job, "nominal": job_nominal}[spec["job"]]
    out = fn({k: v for k, v in spec.items() if k != "job"})
    return [dict(r, job=spec["job"]) for r in (out if isinstance(out, list) else [out])]
