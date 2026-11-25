"""Stage-1 engine-out (gravity turn after the failure): thin layer over kairos.stage1 / kairos.ascent.

An engine-out is just arguments to the shared integrator: t_fail [s] and frac (thrust fraction that survives,
2/3 = one of three engines out). Assumptions (decided 2026-11-08): survivors at 100 % until the acceleration cap, no
throttle-up, clean shutdown, failure before the stage-1 throttle-down.
"""
import numpy as np

from kairos import ascent, flight
from kairos.ascent import KICK_GRID
from kairos.mission import Mission
from kairos.stage1 import ENGINES_OUT_FRAC, NOMINAL, event_times as s1_event_times
from kairos.stage1 import fly as _fly_s1
from kairos.vehicle import baseline_vehicle

__all__ = ["NOMINAL", "ENGINES_OUT_FRAC", "KICK_GRID", "s1_event_times", "simulate_s1i_eo", "run", "best_kick",
           "summarize", "init_worker", "job"]


def simulate_s1i_eo(veh, mis, kick_deg, t_fail=NOMINAL, frac=ENGINES_OUT_FRAC, dt=0.1):
    """Stage-1 history with an engine-out at t_fail (kairos.stage1.fly)."""
    return _fly_s1(veh, mis, kick_deg, t_fail=t_fail, frac=frac, dt=dt)


def run(veh, mis, kick_deg, t_fail=NOMINAL, guess=None, frac=ENGINES_OUT_FRAC):
    """One ascent with the engine-out stage 1 and stage 2 re-solved, or None if there is no orbit."""
    return ascent.try_fly(veh, mis, kick_deg, guess=guess or flight.baseline_guess(), t_fail=t_fail, frac=frac)


def best_kick(veh, mis, t_fail=NOMINAL, guess=None, frac=ENGINES_OUT_FRAC, grid=None):
    """Turn parameter maximising Δv available (kairos.ascent.kick_scan; grid None = by mode). Returns (ascent dict, kick) or
    (None, None)."""
    return ascent.kick_scan(veh, mis, grid=grid, guess=guess or flight.baseline_guess(), t_fail=t_fail, frac=frac)


def summarize(R, kick, c3, mis):
    """Plain-float summary of one ascent for tables (SI except where the key says otherwise). Max-q over the whole
    stage-1 burn (stage1.max_q_index ignores descending flight, which engine-out cases can have)."""
    if R is None:
        return dict(orbit=False, kick_deg=kick)
    H = R["H"]; iq = 1 + int(np.argmax(H["q"][1:]))
    return dict(orbit=True, kick_deg=float(kick), t_bo_s=float(H["t"][-1]), meco_h_m=float(H["h"][-1]),
                meco_vi_ms=float(H["v_i"][-1]), meco_gam_air_deg=float(H["gam"][-1]),
                s2_ign_h_m=float(R["y0"][0] - mis.earth.r_m), maxq_Pa=float(H["q"][iq]), t_maxq_s=float(H["t"][iq]),
                s2_burn_s=float(R["t_burn"]), pitch_seco_deg=float(np.degrees(R["hist"][-1, 6])),
                dv_avail_ms=float(R["dv_avail"]), tmi_dv_ms=float(ascent.tmi_dv(R["r_t"], c3, mis.earth.mu)),
                th0_deg=float(R["th0"]), k_1e3_s=float(R["k"]))


# --------------------------------------------------------------------------------------------- multiprocessing jobs
_VEH = None


def init_worker(*_):
    """Pool initializer: build the baseline vehicle and warm the baseline-flight cache (guidance warm start)."""
    global _VEH
    import matplotlib
    matplotlib.use("Agg")
    _VEH = baseline_vehicle()
    flight.baseline_guess()


def job(spec):
    """One sweep point. spec: case, inc_deg, c3, t_fail, policy in {"nominal", "held", "foreknown"}, kick_deg (used
    by "held"), guess (θ0, k) or None. Returns spec merged with summarize()."""
    veh = _VEH or baseline_vehicle()
    mis = Mission(inc_deg=spec["inc_deg"], pitchover=None)   # instant kick: the sweeps predate the pitch-over
    if spec["policy"] == "held":
        kick = spec["kick_deg"]
        R = run(veh, mis, kick, spec["t_fail"], spec.get("guess"))
    else:
        R, kick = best_kick(veh, mis, spec["t_fail"], spec.get("guess"))
    return {**spec, **summarize(R, kick, spec["c3"], mis)}
