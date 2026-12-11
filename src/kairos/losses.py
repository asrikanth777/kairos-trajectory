"""Inertial loss budget (Lecture 11 / Charlie definitions, AE443_Stage2Sim §8), against the inertial velocity:
gravity ∫(μ/r²) sin γᵢ dt, drag ∫(D/m) cos(air vs inertial velocity) dt, steering ∫(T/m)(1 − cos(θ − γᵢ)) dt.
Closure: ideal Δv = speed change + gravity + drag + steering (+ the instantaneous-kick residual on stage 1).
"""
import numpy as np


def trap(y_, x_):
    return float(np.sum(0.5 * (y_[1:] + y_[:-1]) * np.diff(x_)))


def stage1(H, veh, mis):
    """(ideal, gravity, drag, steering, closure residual) [m/s] for a nominal stage-1 history (kairos.stage1.fly)."""
    from kairos.stage1 import thrust_history
    mu = mis.earth.mu
    aT = thrust_history(H, veh, mis) / H["m"]      # flown thrust (max-q throttle included)
    gi = np.arctan2(H["vr"], H["vt"])
    vta = H["vt"] - H["w_in"] * H["r"]
    atm, aero = mis.atmosphere, veh.aero
    Dm = np.array([0.5 * aero.cd(M_) * aero.s_ref * atm(hh)[0] * Va**2
                   for hh, Va, M_ in zip(H["h"], H["v"], H["mach"])]) / H["m"]
    cosang = (H["vr"]**2 + vta * H["vt"]) / np.maximum(H["v"] * H["v_i"], 1e-9)
    ideal, grav = trap(aT, H["t"]), trap(mu / H["r"]**2 * np.sin(gi), H["t"])
    drag, steer = trap(Dm * cosang, H["t"]), trap(aT * (1 - np.cos(H["theta"] - gi)), H["t"])
    resid = ideal - grav - drag - steer - (H["v_i"][-1] - H["v_i"][0])
    return ideal, grav, drag, steer, resid


def powered(hst, veh, mis, T_max=None):
    """(ideal, gravity, steering, speed change) [m/s] for a vacuum burn history [t, r, phi, vr, vt, m, pitch]
    (stage-2 ascent or TMI). T_max defaults to the stage-2 thrust."""
    T_max = veh.s2.engine.thrust_N if T_max is None else T_max
    t_, r_, vr_, vt_, m_, th_ = hst[:, 0], hst[:, 1], hst[:, 3], hst[:, 4], hst[:, 5], hst[:, 6]
    aT = np.minimum(T_max, veh.a_cap * m_) / m_
    gi = np.arctan2(vr_, vt_)
    ideal = trap(aT, t_); grav = trap(mis.earth.mu / r_**2 * np.sin(gi), t_); steer = trap(aT * (1 - np.cos(th_ - gi)), t_)
    dV = np.hypot(vr_[-1], vt_[-1]) - np.hypot(vr_[0], vt_[0])
    return ideal, grav, steer, dV


def dv_vehicle(veh, hist):
    """Vehicle ideal Δv [m/s], both stages, rocket equation. With a fairing dropped during the stage-2 burn
    (veh.fairing_jettison_s), the stage-2 term is split at the drop: c2 ln(m0_2 / m_j⁻) + c2 ln(m_j⁺ / mf_2), with m_j⁺ the
    post-drop mass recorded in the stage-2 history hist [t, r, phi, vr, vt, m, pitch] and m_j⁻ = m_j⁺ + fairing."""
    c1, c2 = veh.s1.engine.c_ms, veh.s2.engine.c_ms
    dv1 = c1 * np.log(veh.m0_1 / veh.mf_1)
    if not (veh.fairing_kg > 0 and veh.fairing_jettison_s is not None):
        return dv1 + c2 * np.log(veh.m0_2 / veh.mf_2)
    m_after = float(hist[np.searchsorted(hist[:, 0], veh.fairing_jettison_s - 1e-9), 5])
    return dv1 + c2 * np.log(veh.m0_2 / (m_after + veh.fairing_kg)) + c2 * np.log(m_after / veh.mf_2)


def budget(F):
    """Δv budget liftoff -> TECO for a flight dict F (kairos.flight), inertial frame (Stage2Sim §8 and the waterfall).
    Returns a dict [m/s unless noted]: dv_vehicle (rocket equation, both stages), dv_ideal_integrated (∫T/m over the
    three burns + Δv left after TMI), v_ins, v_rot, gravity (incl. the staging coast), drag, steering, yaw,
    kick_resid (stage-1 closure: instantaneous kick), tmi_dv (used), tmi_ideal, loss_fb, left_ms, left_kg,
    reserve_kg, beyond_res, beyond_allow, closing (should be ~0)."""
    veh, mis, B, H = F["veh"], F["mis"], F["B"], F["H"]
    c1, c2 = veh.s1.engine.c_ms, veh.s2.engine.c_ms
    ideal1, grav1, drag1, steer1, res1 = stage1(H, veh, mis)
    i2, gr2, st2, _ = powered(B["hist"], veh, mis)
    i3, _, _, _ = powered(F["h_tmi"], veh, mis)
    coast = H["v_i"][-1] - np.hypot(B["y0"][2], B["y0"][3])
    v_ins = float(np.hypot(B["y"][2], B["y"][3]))
    tmi_used = c2 * np.log(F["y_tmi_ign"][4] / F["y_end"][4])
    out = dict(dv_vehicle=dv_vehicle(veh, B["hist"]),
               dv_ideal_integrated=ideal1 + i2 + i3 + F["mrg"], v_ins=v_ins, v_rot=mis.v_rot,
               gravity=grav1 + coast + gr2, drag=drag1, steering=steer1 + st2, yaw=B["oop"], kick_resid=res1,
               tmi_dv=tmi_used, tmi_ideal=B["dv_req"], loss_fb=F["loss_fb"], left_ms=F["mrg"], left_kg=F["left"],
               reserve_kg=F["reserve"], beyond_res=F["mrg_res"], beyond_allow=F["mrg_allow"])
    out["closing"] = (out["dv_vehicle"] - (v_ins - mis.v_rot) - out["gravity"] - out["drag"] - out["steering"]
                      - out["yaw"] - tmi_used - F["mrg"])
    return {k: float(v) for k, v in out.items()}
