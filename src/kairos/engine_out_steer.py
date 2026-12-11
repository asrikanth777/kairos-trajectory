"""Stage-1 engine-out with a causal post-failure pitch program: optimisation, loss budget and batch jobs.

The physics is kairos.stage1.fly with a kairos.steering.Steering; this module chooses the program parameters
(maximise Δv available after insertion) and summarises results.
"""
import numpy as np

from kairos import ascent, flight
from kairos import engine_out as eo
from kairos.mission import Mission
from kairos.stage1 import ENGINES_OUT_FRAC
from kairos.stage1 import fly as _fly_s1
from kairos.steering import ALPHA_MAX_DEG, PROGRAMS, Steering, alpha_limit_deg, make_program, start_grid  # noqa: F401
from kairos.vehicle import baseline_vehicle


def cn_estimate(al_rad, aero=None):
    """Normal-force coefficient (kairos.aero.Aero.cn of the given or default aero)."""
    from kairos.aero import Aero
    return (aero or Aero()).cn(al_rad)


def steering_from(spec, alpha_max=None):
    """Steering from a batch spec dict (kind None -> None, i.e. gravity turn)."""
    if spec.get("kind") is None:
        return None
    return Steering(spec["kind"], tuple(spec["params"]), spec.get("qa_max"),
                    alpha_max if alpha_max is not None else spec.get("alpha_max", ALPHA_MAX_DEG),
                    spec.get("t_detect", 0.0), spec.get("alpha_rate"), spec.get("normal_force", False))


def simulate_s1_steer(veh, mis, kick_deg, t_fail, steering=None, frac=ENGINES_OUT_FRAC, dt=0.1):
    """Stage-1 history with an engine-out at t_fail and the steering law from t_fail + t_detect."""
    return _fly_s1(veh, mis, kick_deg, t_fail=t_fail, frac=frac, steering=steering, dt=dt)


def fly(veh, mis, kick_deg, t_fail, steering=None, guess=None):
    """Full ascent (stage 2 re-solved) with the steered stage 1. Returns (ascent dict or None, stage-1 dict or None)."""
    try:
        H = simulate_s1_steer(veh, mis, kick_deg, t_fail, steering)
    except RuntimeError:
        return None, None
    R = ascent.try_fly(veh, mis, kick_deg, guess=guess or flight.baseline_guess(), H=H)
    return R, H


def _score(veh, mis, kick, t_fail, steering, guess):
    R, H = fly(veh, mis, kick, t_fail, steering, guess)
    if R is not None:
        return R["dv_avail"]
    if H is None:
        return -2e4
    v2 = H["vr"][-1] ** 2 + H["vt"][-1] ** 2
    return -1e4 + 1e-4 * (0.5 * v2 - mis.earth.mu / H["r"][-1])


def optimise_restarts(veh, mis, kick, t_fail, base, guess=None, seeds=(), n_starts=3, maxiter=150):
    """Best params for base.kind (other Steering fields as in base): Nelder-Mead from the best n_starts points of
    start_grid + seeds. Objective: Δv available; no orbit scores -1e4 plus burnout specific energy (gradient toward
    feasibility). Returns (params, ascent dict, stage-1 dict, score)."""
    from dataclasses import replace
    from scipy.optimize import minimize
    score = lambda p: _score(veh, mis, kick, t_fail, replace(base, params=tuple(p)), guess)
    pts = [np.asarray(p, float) for p in list(start_grid(base.kind, base.alpha_max)) + list(seeds)]
    scored = sorted(((score(p), i) for i, p in enumerate(pts)), reverse=True)
    best_s, best_p = scored[0][0], pts[scored[0][1]]
    for s0, i in scored[:n_starts]:
        o = minimize(lambda p: -score(p), pts[i], method="Nelder-Mead",
                     options=dict(maxiter=maxiter, xatol=1e-3, fatol=0.05))
        if -o.fun > best_s:
            best_s, best_p = -o.fun, o.x
    R, H = fly(veh, mis, kick, t_fail, replace(base, params=tuple(best_p)), guess)
    return best_p, R, H, best_s


def optimise(veh, mis, kick, t_fail, base, guess=None, maxiter=150):
    """Best params for one program: scan start_grid, then Nelder-Mead from the best start. Returns (params, R, H)."""
    from dataclasses import replace
    from scipy.optimize import minimize
    score = lambda p: _score(veh, mis, kick, t_fail, replace(base, params=tuple(p)), guess)
    best = max(((score(p), p) for p in start_grid(base.kind, base.alpha_max)), key=lambda s: s[0])
    o = minimize(lambda p: -score(p), np.asarray(best[1], float), method="Nelder-Mead",
                 options=dict(maxiter=maxiter, xatol=1e-3, fatol=0.05))
    p = o.x if -o.fun >= best[0] else np.asarray(best[1], float)
    R, H = fly(veh, mis, kick, t_fail, replace(base, params=tuple(p)), guess)
    return p, R, H


def _accels(H, veh, mis, frac=ENGINES_OUT_FRAC):
    """Per sample: thrust T [N], drag D [N], unit thrust (tr, tt), unit air-relative velocity (ur, ut), unit inertial
    velocity (vr_i, vt_i), gravity gr [m/s^2], in the polar frame, reconstructed from the history."""
    T1 = veh.s1.engine.thrust_N
    r, vr, vt, m = H["r"], H["vr"], H["vt"], H["m"]
    from kairos.stage1 import thrust_history
    T = thrust_history(H, veh, mis, frac)               # flown thrust (max-q throttle included)
    D = H["q"] * veh.aero.s_ref * veh.aero.cd(H["mach"])
    vta = vt - H["w_in"] * r
    Va = np.hypot(vr, vta)
    ok = Va > 1e-9
    ur = np.where(ok, vr / np.where(ok, Va, 1), 1.0); ut = np.where(ok, vta / np.where(ok, Va, 1), 0.0)
    al = np.radians(H["alpha_deg"])
    k = int(np.argmax(H["t"] >= H.get("t_kick", mis.t_kick_s) - 1e-9))
    vertical = np.arange(len(H["t"])) <= k
    tr = np.where(vertical, 1.0, ur * np.cos(al) + ut * np.sin(al))
    tt = np.where(vertical, 0.0, ut * np.cos(al) - ur * np.sin(al))
    V = np.hypot(vr, vt)
    return dict(T=T, D=D, tr=tr, tt=tt, ur=ur, ut=ut, vr_i=vr / V, vt_i=vt / V, gr=mis.earth.mu / r**2, m=m)


def loss_budget(H, veh, mis, frac=ENGINES_OUT_FRAC):
    """Stage-1 inertial speed budget [m/s]: ideal = ∫T/m dt; gravity = ∫g sin(gamma_i) dt; drag = ∫(D/m) cos(air,
    inertial) dt; steering = ∫(T/m)(1 - cos(thrust, inertial velocity)) dt; kick = speed change at the instantaneous
    kick. closure = ideal - (|v_end| - |v_0| - kick) - gravity - drag - steering (~0; trapezoid error)."""
    A = _accels(H, veh, mis, frac)
    t = H["t"]
    cos_ti = A["tr"] * A["vr_i"] + A["tt"] * A["vt_i"]
    cos_ai = A["ur"] * A["vr_i"] + A["ut"] * A["vt_i"]
    V = np.hypot(H["vr"], H["vt"])
    dt = np.diff(t)
    seg = dt > 0
    trap = lambda y: float(np.sum(0.5 * (y[1:] + y[:-1]) * dt * seg))
    if mis.q_limit_Pa is None:
        lvl = np.where(t[:-1] < H["t_fail"] - 1e-9, 1.0, frac) * veh.s1.engine.thrust_N
        aT0 = np.minimum(lvl, veh.a_cap * A["m"][:-1]) / A["m"][:-1]
        aT1 = np.minimum(lvl, veh.a_cap * A["m"][1:]) / A["m"][1:]
    else:                                               # flown thrust (max-q throttle), sample values
        aT0, aT1 = A["T"][:-1] / A["m"][:-1], A["T"][1:] / A["m"][1:]
    trap2 = lambda y0, y1: float(np.sum(0.5 * (y0 + y1) * dt * seg))
    out = dict(ideal=trap2(aT0, aT1), gravity=trap(A["gr"] * A["vr_i"]), drag=trap(A["D"] / A["m"] * cos_ai),
               steering=trap2(aT0 * (1.0 - cos_ti[:-1]), aT1 * (1.0 - cos_ti[1:])),
               kick=float(np.sum(np.diff(V)[~seg])), dV=float(V[-1] - V[0]))
    out["closure"] = out["ideal"] - (out["dV"] - out["kick"]) - out["gravity"] - out["drag"] - out["steering"]
    out["rocket_eq"] = float(veh.s1.engine.c_ms * np.log(H["m"][0] / H["m"][-1]))
    return out


def normal_force_g(H, veh, cna_per_rad):
    """Neglected aerodynamic normal force N/(m g0) = q S C_Nα α / (m g0) along the history, for an assumed C_Nα."""
    return H["q"] * veh.aero.s_ref * cna_per_rad * np.radians(np.abs(H["alpha_deg"])) / (H["m"] * 9.80665)


def _summary(R, kick, c3, mis):
    """kairos.engine_out.summarize plus the mission's reserve and allowance [m/s] (batch scripts form the margin
    triple from the model's values)."""
    return {**eo.summarize(R, kick, c3, mis), "reserve_ms": float(mis.reserve_ms), "allow_ms": float(mis.loss_allow_ms)}


def _loads(H):
    return dict(max_alpha_deg=float(np.max(np.abs(H["alpha_deg"]))), max_qalpha_kPa_deg=float(np.max(H["qalpha_kPa_deg"])))


# --------------------------------------------------------------------------------------------- multiprocessing jobs
_VEH = None


def init_worker(*_):
    global _VEH
    import matplotlib
    matplotlib.use("Agg")
    _VEH = baseline_vehicle()
    flight.baseline_guess()


def _ctx(spec):
    return _VEH or baseline_vehicle(), Mission(inc_deg=spec["inc_deg"], pitchover=None), spec["kick_deg"]


def job_chain(spec):
    """One (case, t_fail, program, q·α limit) chained over spec["alpha_maxes"] (ascending): each cap is seeded with the
    optima of the tighter caps. Returns a list of result dicts (one per cap)."""
    veh, mis, kick = _ctx(spec)
    out, seeds = [], [np.asarray(s, float) for s in spec.get("seeds", ())]
    for am in spec["alpha_maxes"]:
        base = Steering(spec["kind"], (), spec["qa_max"], am, spec.get("t_detect", 0.0), spec.get("alpha_rate"),
                        spec.get("normal_force", False))
        p, R, H, _ = optimise_restarts(veh, mis, kick, spec["t_fail"], base, spec.get("guess"), seeds=seeds,
                                       n_starts=spec.get("n_starts", 3), maxiter=spec.get("maxiter", 150))
        seeds.append(p)
        r = {k: v for k, v in spec.items() if k not in ("alpha_maxes", "seeds", "n_starts", "maxiter")}
        r.update(alpha_max=am, params=[float(v) for v in p], orbit=R is not None,
                 optimiser=f"{'seeded' if spec.get('seeds') else 'chain'}+restarts, "
                           f"{spec.get('n_starts', 3)} x {spec.get('maxiter', 150)} it")
        if R is not None:
            r.update(_summary(R, kick, spec["c3"], mis)); r.update(_loads(H))
        out.append(r)
    return out


def job(spec):
    """spec: case, inc_deg, c3, kick_deg, t_fail, kind (None = gravity turn), qa_max (None = no limit), alpha_max
    (deg), guess."""
    veh, mis, kick = _ctx(spec)
    if spec["kind"] is None:
        p, (R, H) = None, fly(veh, mis, kick, spec["t_fail"], None, spec.get("guess"))
    else:
        base = Steering(spec["kind"], (), spec["qa_max"], spec.get("alpha_max", ALPHA_MAX_DEG))
        p, R, H = optimise(veh, mis, kick, spec["t_fail"], base, spec.get("guess"))
    out = {**spec, "params": None if p is None else [float(v) for v in p], "orbit": R is not None}
    if R is not None:
        out.update(_summary(R, kick, spec["c3"], mis)); out.update(_loads(H))
    return out


def job_fixed(spec):
    """Fly given program parameters (no optimisation), e.g. interpolated from a lookup table of optima vs failure
    time. spec as job_chain plus params and alpha_max; returns one result dict."""
    veh, mis, kick = _ctx(spec)
    R, H = fly(veh, mis, kick, spec["t_fail"], steering_from(spec, spec["alpha_max"]), spec.get("guess"))
    out = {**spec, "params": [float(v) for v in spec["params"]], "orbit": R is not None, "optimiser": "fixed"}
    if R is not None:
        out.update(_summary(R, kick, spec["c3"], mis)); out.update(_loads(H))
    return out


def job_nominal(spec):
    """Nominal (no failure) ascent for a new day: best kick and its summary."""
    veh, mis = _VEH or baseline_vehicle(), Mission(inc_deg=spec["inc_deg"], pitchover=None)
    R, kick = eo.best_kick(veh, mis)
    return {**spec, **_summary(R, kick, spec["c3"], mis)}


def job_any(spec):
    """Dispatcher for mixed batches (scripts/engine_out_steer_run.py --overnight). spec["job"] in {"chain", "fixed",
    "single", "nominal"}; always returns a list of result dicts."""
    fn = {"chain": job_chain, "fixed": job_fixed, "single": job, "nominal": job_nominal}[spec["job"]]
    out = fn({k: v for k, v in spec.items() if k != "job"})
    return [dict(r, job=spec["job"]) for r in (out if isinstance(out, list) else [out])]
