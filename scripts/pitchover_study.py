"""Finite pitch-over vs the instantaneous kick: margin, timeline, α and q·α, gimbal demand (docs/pitchover_2026-11-24.md).

Cases (all: baseline vehicle (team mass budget since 2026-12-04), Mission() baseline day, WGS-84, vertical rise to T+10 s):
  instant         original model: velocity rotated by the optimum kick (2.455 deg on the budget; 1.362 on Charlie's vehicle) at T+10 s
  aresI           Ares I sequence (Dukeman & Hill 2008, NTRS 20080048217 §II): constant pitch rate until q = 150 psf,
                  then α -> 0 over 6 s; rate optimised for margin
  q100 / q200     end trigger 100 / 200 psf (±50 psf about Ares I's, sensitivity; not sourced values)
  blend3 / blend9 transition 3 / 9 s (half / 1.5x Ares I's 6 s, sensitivity; not sourced values)
  vega            VEGA sequence (Benedikter et al. 2020, AAS 20-647, Table 5): attitude linear in time for 6.6 s, then
                  gravity turn directly (no blend); rate optimised
plus a rate scan for the aresI case (how flat the optimum is).

Gimbal checks (stage 1, pitch plane, kairos.trim geometry):
  * trim: gimbal angle to hold the aerodynamic moment at the flown α and q, max over the pitch-over;
  * onset: gimbal angle to reach the pitch rate within TAU_ONSET_S from rest, I θ'' = T L sin δ, with the pitch
    inertia of a uniform rod of the stack length about the ignition CG (order-of-magnitude: assumed mass
    distribution, no structural data). TAU_ONSET_S = 1 s is an assumption, not a sourced figure.

Outputs: results/AE443_Pitchover_cases.csv, results/AE443_Pitchover_ratescan.csv.
Usage (repo root):  python scripts/pitchover_study.py      (~1 min)
"""
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from kairos import ascent, flight, stage1, trim                      # noqa: E402
from kairos.mission import Mission                                   # noqa: E402
from kairos.steering import PSF_PA, PitchOver                        # noqa: E402
from kairos.vehicle import baseline_vehicle                          # noqa: E402

TAU_ONSET_S = 1.0    # [s] time to reach the commanded pitch rate (assumed)


def pitch_inertia_kg_m2(m_kg):
    """Uniform rod of length STACK_M about the ignition CG [kg m^2] (assumed mass distribution)."""
    L, d = trim.STACK_M, trim.X_CG_IGN_M - trim.STACK_M / 2
    return m_kg * (L**2 / 12 + d**2)


def gimbal_checks(F, veh):
    """(max trim gimbal over the pitch-over [deg], onset gimbal [deg]) for a flight dict F (finite pitch-over only)."""
    H = F["H"]
    po = H["pitchover"]
    k = (H["t"] > H["t_kick"] + 1e-9) & (H["t"] <= H["t_po_end"] + 1e-9)
    T = np.minimum(veh.s1.engine.thrust_N, veh.a_cap * H["m"][k])
    xcg = trim.x_cg(H["m"][k], veh.m0_1, veh.mf_1)
    trim_deg = trim.gimbal_required_deg(T, H["q"][k], H["alpha_deg"][k], xcg, veh.aero.s_ref)
    i0 = int(np.argmax(k))
    m0, x0 = H["m"][i0], float(trim.x_cg(H["m"][i0], veh.m0_1, veh.mf_1))
    M_need = pitch_inertia_kg_m2(m0) * np.radians(po.rate_deg_s) / TAU_ONSET_S
    T0 = min(veh.s1.engine.thrust_N, veh.a_cap * m0)
    onset_deg = np.degrees(np.arcsin(M_need / (T0 * (trim.X_PIVOT_M - x0))))
    return float(np.nanmax(trim_deg)), float(onset_deg)


def row(name, F, veh):
    H, B = F["H"], F["B"]
    imq = stage1.max_q_index(H)
    po = H.get("pitchover")
    r = dict(case=name, kick_deg=F["KICK"] if po is None else None, rate_deg_s=None if po is None else po.rate_deg_s,
             end_q_kPa=None if po is None or po.end_q_Pa is None else po.end_q_Pa / 1e3,
             blend_s=None if po is None else po.blend_s,
             t_pitch_end_s=H.get("t_po_trig", H["t_kick"]), t_gravity_turn_s=H.get("t_po_end", H["t_kick"]),
             theta_pitch_end_deg=H.get("theta_po_trig_deg"), alpha_pitch_end_deg=H.get("alpha_po_trig_deg"),
             gam_gravity_turn_deg=H.get("gam_po_end_deg", 90.0 - F["KICK"]),
             max_abs_alpha_deg=float(np.max(np.abs(H["alpha_deg"]))),
             max_qalpha_kPa_deg=float(np.max(H["qalpha_kPa_deg"])),
             maxq_kPa=H["q"][imq] / 1e3, t_maxq_s=H["t"][imq], t_meco_s=H["t"][-1], gam_meco_deg=H["gam"][-1],
             h_meco_km=H["h"][-1] / 1e3, t_seco_s=F["t_seco"], margin_ms=F["mrg"], margin_res_ms=F["mrg_res"],
             margin_allow_ms=F["mrg_allow"])
    if po is not None:
        r["trim_gimbal_max_deg"], r["onset_gimbal_deg"] = gimbal_checks(F, veh)
    return r


def main():
    veh, base = baseline_vehicle(), Mission()
    ares = PitchOver()
    cases = {"aresI": ares, "q100": replace(ares, end_q_Pa=100 * PSF_PA), "q200": replace(ares, end_q_Pa=200 * PSF_PA),
             "blend3": replace(ares, blend_s=3.0), "blend9": replace(ares, blend_s=9.0),
             "vega": PitchOver(end_q_Pa=None, duration_s=6.6, blend_s=0.0)}
    rows = [row("instant", flight.baseline(veh, base.replace(pitchover=None)), veh)]
    for name, po in cases.items():
        m = base.replace(pitchover=po)
        if name == "aresI":                  # the baseline itself (ascent.baseline_kick recipe)
            F = flight.baseline(veh, m)
        else:                                # robust wide search (grid scan on ascent.RATE_GRID 0.2-2.5 deg/s, then a
            # bounded refine): a bounded search over 0.1-1.5 clipped the budget VEGA optimum (1.60 deg/s), and wider
            # bounds land on the no-orbit plateau (2026-12-05)
            rate = round(float(ascent.kick_scan(veh, m, grid=ascent.RATE_GRID)[1]), 4)
            F = flight.fly(veh, m, rate)
        rows.append(row(name, F, veh))
        print(f"{name:8s} rate {F['KICK']:.4f} deg/s  margin {rows[-1]['margin_ms']:.2f} m/s")
    df = pd.DataFrame(rows)
    out = ROOT / "results"
    df.to_csv(out / "AE443_Pitchover_cases.csv", index=False, float_format="%.4f")

    scan = []
    for rate in np.round(np.arange(0.40, 1.601, 0.05), 3):
        R = ascent.try_fly(veh, base.replace(pitchover=replace(ares, rate_deg_s=float(rate))), None)
        scan.append(dict(rate_deg_s=rate, margin_impulsive_ms=None if R is None else R["margin"],
                         gam_meco_deg=None if R is None else R["H"]["gam"][-1]))
    pd.DataFrame(scan).to_csv(out / "AE443_Pitchover_ratescan.csv", index=False, float_format="%.4f")
    print(df.T.to_string())
    print(pd.DataFrame(scan).to_string(index=False))


if __name__ == "__main__":
    main()
