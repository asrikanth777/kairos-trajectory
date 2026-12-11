"""Whole flight liftoff -> spacecraft separation, with the event timeline and the final margin (Stage2Sim §6–7b).

    from kairos import flight
    F = flight.baseline()            # team baseline: Charlie's vehicle, Mission(), baseline kick (cached)
    F["mrg"], F["mrg_res"]           # margin after TMI / beyond the reserve [m/s]
    F = flight.fly(veh, mis, kick)   # any vehicle, mission, kick

The returned dict carries the ascent dict (B) and the names Stage2Sim used for the timeline, so plotting and batch
code read the same keys: t_ign_s2, t_jett, h_jett, t_seco, phi_ins, phi_imp, phi_ign, t_coast, t_tmi_ign, t_tmi_thr,
t_teco, t_sep, t_tmi, y_tmi_ign, y_end, h_tmi, loss_fb, mrg, mrg_res, mrg_allow, reserve, a_end, FAIR_T2_BASE, KICK,
s2_floor_bound (stage-2 throttle floor reached by TECO), throttle_end.
"""
from functools import lru_cache

import numpy as np

from kairos import ascent, tmi_burn
from kairos.atmosphere import rho_heat
from kairos.constants import G0
from kairos.mission import Mission
from kairos.vehicle import baseline_vehicle


def fairing_jettison(B, mis):
    """(T+ [s], altitude [km], time after stage-2 ignition [s]) when ½ρV³ (air-relative) drops below
    mis.q_fm_jettison_Wm2 during the stage-2 burn."""
    H, Rp = B["H"], mis.earth.r_m
    t_ign_s2 = H["t"][-1] + mis.t_stage_s
    w_in_ = H["w_in"]
    t_s2 = t_ign_s2 + B["hist"][:, 0]
    r2, vr2, vt2 = B["hist"][:, 1], B["hist"][:, 3], B["hist"][:, 4]
    va2 = np.hypot(vr2, vt2 - w_in_ * r2)
    qfm2 = np.array([0.5 * rho_heat(rr - Rp) * vv**3 for rr, vv in zip(r2, va2)])
    Q = mis.q_fm_jettison_Wm2
    above = np.where(qfm2 >= Q)[0]
    if above.size == 0:          # already below the criterion at stage-2 ignition (e.g. a badly lofted trajectory)
        return float(t_ign_s2), float(r2[0] - Rp) / 1e3, 0.0
    j = above[-1] + 1
    t_jett = float(np.interp(np.log(Q), np.log(qfm2[[j, j - 1]]), t_s2[[j, j - 1]]))
    h_jett = float(np.interp(t_jett, t_s2, r2 - Rp)) / 1e3
    return t_jett, h_jett, t_jett - t_ign_s2


def fly(veh, mis, kick_deg, guess=(10.0, 1.0), B=None):
    """Ascent (or the given ascent dict B), coast, finite TMI, fairing and separation times, margin triple."""
    B = B or ascent.fly(veh, mis, kick_deg, guess=guess)
    H, mu = B["H"], mis.earth.mu
    T2, c2, a_cap = veh.s2.engine.thrust_N, veh.s2.engine.c_ms, veh.a_cap
    r_t, m_ins = B["r_t"], B["m_ins"]
    n_orb = np.sqrt(mu / r_t**3)
    phi_ins = B["y"][1]
    phi_imp = np.radians(tmi_burn.pad_to_burn_arc(r_t, mis))
    m_dump = veh.s2_coast_dump_kg                  # chilldown / vented boil-off, lost before TMI ignition
    phi_ign, _ = tmi_burn.solve_ignition(r_t, m_ins - m_dump, phi_imp, veh, mis)
    t_coast = (phi_ign - phi_ins) / n_orb
    y = tmi_burn.coast(B["y"], t_coast, veh, mis)
    y[4] -= m_dump
    t_tmi, y_end, h_tmi = tmi_burn.fly(y, veh, mis, record=True)
    loss_fb = c2 * np.log(y[4] / y_end[4]) - B["dv_req"]

    t_ign_s2 = H["t"][-1] + mis.t_stage_s
    t_seco = t_ign_s2 + B["t_burn"]
    t_tmi_ign = t_seco + t_coast
    t_teco = t_tmi_ign + t_tmi
    m_sw = T2 / a_cap
    t_tmi_thr = t_tmi_ign + max(y[4] - m_sw, 0) * c2 / T2
    mrg = c2 * np.log(y_end[4] / veh.mf_2)
    mrg_res = mrg - mis.reserve_ms
    reserve = veh.mf_2 * (np.exp(mis.reserve_ms / c2) - 1)
    T2_min = veh.s2.engine.min_throttle * T2
    a_end = max(min(T2, a_cap * y_end[4]), T2_min) / y_end[4] / G0   # peak stage-2 acceleration (end of TMI) [g]
    s2_floor_bound = bool(T2_min > a_cap * y_end[4])             # throttle floor reached: a_end above the cap
    t_jett, h_jett, fair_t2 = fairing_jettison(B, mis)
    return dict(B=B, H=H, veh=veh, mis=mis, KICK=B["kick"], r_t=r_t, n_orb=n_orb, phi_ins=phi_ins, phi_imp=phi_imp,
                phi_ign=phi_ign, t_coast=t_coast, y_tmi_ign=y, t_tmi=t_tmi, y_end=y_end, h_tmi=h_tmi,
                loss_fb=loss_fb, t_ign_s2=t_ign_s2, t_seco=t_seco, t_tmi_ign=t_tmi_ign, t_tmi_thr=t_tmi_thr,
                t_teco=t_teco, t_sep=t_teco + mis.t_sep_delay_s, mrg=mrg, mrg_res=mrg_res,
                mrg_allow=mrg_res - mis.loss_allow_ms, mrg_3s=mrg_res - mis.loss_allow_ms - mis.disp_3sigma_ms, reserve=reserve, left=y_end[4] - veh.mf_2, a_end=a_end,
                s2_floor_bound=s2_floor_bound, throttle_end=max(min(T2, a_cap * y_end[4]), T2_min) / T2,
                t_jett=t_jett, h_jett=h_jett, FAIR_T2_BASE=fair_t2)


@lru_cache(maxsize=None)
def baseline(veh=None, mis=None):
    """Team baseline flight (cached per vehicle and mission): turn parameter from ascent.baseline_kick (pitch-over
    rate [deg/s] by default, kick [deg] with Mission(pitchover=None)), ascent from the default guidance guess, then
    fly(). F["KICK"] holds the turn parameter. Vehicle and Mission are frozen dataclasses, so they are valid cache keys."""
    veh = veh or baseline_vehicle()
    mis = mis or Mission()
    kick, _ = ascent.baseline_kick(veh, mis)
    return fly(veh, mis, kick)


def baseline_guess(veh=None, mis=None):
    """(θ0, k) of the baseline stage-2 guidance: the warm start the batch code uses (defaults as baseline())."""
    B = baseline(veh, mis)["B"]
    return B["th0"], B["k"]
