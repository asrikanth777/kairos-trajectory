"""One-at-a-time sensitivities of the margin (Stage2Sim §9b tornado), stage-1 turn parameter re-optimised per case.

Ranges are bounding, not 1σ (CLAUDE.md): Isp ±2 %, dry mass ±10 % (stage-2 hardware = S2 dry − payload − adapter),
thrust ±5 %, C_D ±20 %. Margin = impulsive margin after TMI, before the reserve.
"""
import numpy as np
import pandas as pd

from kairos import ascent

D_ISP, D_DRY, D_THR, D_CD = 0.02, 0.10, 0.05, 0.20
SCAN_GRID = np.arange(0.3, 3.25, 0.1)


def run_case(veh, mis, guess, isp1=1.0, isp2=1.0, thr1=1.0, thr2=1.0, cd=1.0, dm_s1=0.0, dm_s2=0.0):
    """Ascent dict for one perturbed vehicle, turn parameter from kairos.ascent.kick_scan (kick 0.3–3.2°, or the
    pitch-over RATE_GRID)."""
    v = veh.scaled(isp1=isp1, isp2=isp2, thr1=thr1, thr2=thr2, cd=cd).with_mass(s1_kg=dm_s1, s2_kg=dm_s2)
    R, _ = ascent.kick_scan(v, mis, grid=SCAN_GRID if mis.pitchover is None else None, guess=guess)
    return R


def cases(veh):
    """[(label, adverse kwargs, favourable kwargs)] for the tornado."""
    s2_hw, s1_dry = veh.s2_hardware_kg, veh.s1.dry_kg
    return [
        (f"Stage-2 Isp ±{D_ISP:.0%} (±{veh.s2.engine.isp_s*D_ISP:.1f} s)", dict(isp2=1 - D_ISP), dict(isp2=1 + D_ISP)),
        (f"Stage-2 hardware dry mass ±{D_DRY:.0%} (±{s2_hw*D_DRY:,.0f} kg)", dict(dm_s2=+s2_hw*D_DRY), dict(dm_s2=-s2_hw*D_DRY)),
        (f"Stage-1 Isp ±{D_ISP:.0%} (±{veh.s1.engine.isp_s*D_ISP:.1f} s)", dict(isp1=1 - D_ISP), dict(isp1=1 + D_ISP)),
        (f"Stage-1 dry mass ±{D_DRY:.0%} (±{s1_dry*D_DRY:,.0f} kg)", dict(dm_s1=+s1_dry*D_DRY), dict(dm_s1=-s1_dry*D_DRY)),
        (f"Stage-1 thrust ±{D_THR:.0%}", dict(thr1=1 - D_THR), dict(thr1=1 + D_THR)),
        (f"Stage-2 thrust ±{D_THR:.0%}", dict(thr2=1 - D_THR), dict(thr2=1 + D_THR)),
        (f"Drag coefficient ±{D_CD:.0%}", dict(cd=1 + D_CD), dict(cd=1 - D_CD)),
    ]


def tornado(veh, mis, guess):
    """(baseline ascent dict, DataFrame label / adverse / favourable [m/s change] / turn parameter (turn_unit: pitch-over
    rate deg/s on the baseline, kick deg with Mission(pitchover=None)) / max-q [kPa]), sorted by |adverse|."""
    base = run_case(veh, mis, guess)
    rows = []
    for lab, kb, kg in cases(veh):
        rb, rg = run_case(veh, mis, guess, **kb), run_case(veh, mis, guess, **kg)
        rows.append(dict(input=lab, adverse_ms=rb["margin"] - base["margin"], favourable_ms=rg["margin"] - base["margin"],
                         turn_adverse=rb["kick"], turn_favourable=rg["kick"], turn_unit=ascent.turn_unit(mis),
                         maxq_adverse_kPa=rb["maxq"] / 1e3, maxq_favourable_kPa=rg["maxq"] / 1e3))
    df = pd.DataFrame(rows)
    return base, df.reindex(df.adverse_ms.abs().sort_values(ascending=False).index).reset_index(drop=True)
