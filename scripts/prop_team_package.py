"""Nominal-flight data for the propulsion team (request of 2026-12-11), baseline vehicle and mission (12-10 budget,
pressurant gas booked, chilldown 5 + 5 kg, reserve 0, 35 kPa stage-1 throttle, stage-2 floor 0.65).
Days: Apr 6 (baseline) and Apr 28 (worst-margin day, tied with Apr 26), each at its own C3 and inclination.

Bookkeeping notes (also written into the output):
  * Propellant "burned" = liquid through the engines. Autogenous gas is tapped off the tanks on top of it:
    gas_tank = f_tank x liquid burned from that tank (kairos.prop_effects.fractions; collapse factor 1.0).
  * S2 burn 1 propellant includes the yaw-penalty propellant (out-of-plane pad velocity, charged as an equivalent mass
    at insertion, kairos.ascent).
  * Propellant left after TMI cutoff = stage-2 mass at TECO minus burnout mass (burnout mass already contains the gas
    for the whole load), i.e. usable propellant; the liquid physically in the tanks is that plus the gas it would still
    generate (factor 1 + f, about +0.4 %).
  * Liquid per S2 tank at TMI ignition = loaded mass (load biased so both tanks deplete together) - liquid drained
    for burn 1 (engine + tap-off) - chilldown dump (5 kg per tank).
Outputs: results/AE443_PropTeam_nominal.csv and .md
Usage (repo root): python scripts/prop_team_package.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from kairos import flight, prop_effects as pe                     # noqa: E402
from kairos.constants import G0                                   # noqa: E402
from kairos.mission import Mission                                # noqa: E402
from kairos.vehicle import bare_vehicle                           # noqa: E402

DAYS = {"Apr 6": "2033-04-06", "Apr 28": "2033-04-28"}
RES = ROOT / "results"


def day(date):
    d = pd.read_csv(RES / "AE443_LaunchPeriod_daily.csv").set_index("date").loc[date]
    mis = Mission(inc_deg=float(d.inc_deg), c3_km2s2=float(d.C3_km2s2))
    F = flight.baseline(mis=mis)
    veh, H, B = F["veh"], F["H"], F["B"]
    hc = pe.HandCalc()
    f = pe.fractions(hc)
    T1, c1, T2, c2 = veh.s1.engine.thrust_N, veh.s1.engine.c_ms, veh.s2.engine.thrust_N, veh.s2.engine.c_ms
    # stage 1
    s1_burn = float(H["t"][-1])
    s1_used = float(veh.s1.prop_kg)
    s1_ox, s1_f = s1_used * hc.mr1 / (1 + hc.mr1), s1_used / (1 + hc.mr1)
    thr = -np.gradient(H["m"], H["t"]) * c1 / T1
    k = (H["t"] > 1) & (H["t"] < H["t"][-1] - 1)
    iq = int(np.argmax(H["q"]))
    # stage 2 burn 1
    m0_2 = veh.m0_2
    m_ins = float(B["m_ins"])
    b1_used = m0_2 - veh.fairing_kg - m_ins
    b1_ox, b1_f = b1_used * hc.mr2 / (1 + hc.mr2), b1_used / (1 + hc.mr2)
    m_seco_traj = float(B["hist"][-1, 5])
    thr_b1_end = min(T2, veh.a_cap * m_seco_traj) / T2
    # TMI
    m_ign, m_teco = float(F["y_tmi_ign"][4]), float(F["y_end"][4])
    tmi_used = m_ign - m_teco
    t_ox, t_f = tmi_used * hc.mr2 / (1 + hc.mr2), tmi_used / (1 + hc.mr2)
    # liquid per S2 tank at TMI ignition (bare load, biased so both tanks deplete together)
    load2 = bare_vehicle().s2.prop_kg
    sp = pe.stage_split(load2, hc.mr2, *f["S2"])
    lox_ign = sp["load_ox"] - b1_ox * (1 + f["S2"][0]) - hc.chill_lox_kg
    ch4_ign = sp["load_f"] - b1_f * (1 + f["S2"][1]) - hc.chill_ch4_kg
    return {
        "C3 [km²/s²]": float(d.C3_km2s2), "Parking inclination [deg]": float(d.inc_deg),
        "GLOM [kg]": veh.m0_1, "Liftoff T/W": T1 / (veh.m0_1 * G0),
        "ΔV remaining after TMI cutoff [m/s]": float(F["mrg"]),
        "Propellant remaining after TMI cutoff (usable) [kg]": float(F["left"]),
        "S1 burn time [s]": s1_burn, "S2 burn 1 time [s]": float(B["t_burn"]), "TMI burn time [s]": float(F["t_tmi"]),
        "S1 propellant burned [kg]": s1_used, "S2 burn 1 propellant burned [kg]": b1_used,
        "TMI propellant burned [kg]": tmi_used, "Pre-TMI chilldown dump [kg]": veh.s2_coast_dump_kg,
        "S1 autogenous GOX [kg]": f["S1"][0] * s1_ox, "S1 autogenous GCH4 [kg]": f["S1"][1] * s1_f,
        "S2 burn 1 autogenous GOX [kg]": f["S2"][0] * b1_ox, "S2 burn 1 autogenous GCH4 [kg]": f["S2"][1] * b1_f,
        "TMI autogenous GOX [kg]": f["S2"][0] * t_ox, "TMI autogenous GCH4 [kg]": f["S2"][1] * t_f,
        "S1 minimum throttle (max-q bucket) [%]": 100 * float(thr[k].min()),
        "S1 throttle at max q [%]": 100 * float(thr[iq]),
        "S2 throttle at end of burn 1 [%]": 100 * thr_b1_end,
        "S2 throttle at TMI cutoff [%]": 100 * float(F["throttle_end"]),
        "S1 peak axial acceleration [g]": float(T1 / H["m"][-1] / G0),
        "S2 peak axial acceleration [g]": float(F["a_end"]),
        "Max q [kPa]": float(H["q"][iq]) / 1e3, "Time of max q [s]": float(H["t"][iq]),
        "S2 mass at parking-orbit insertion [kg]": m_ins, "S2 mass at TMI ignition [kg]": m_ign,
        "S2 mass at TMI cutoff [kg]": m_teco,
        "S2 LOX liquid at TMI ignition [kg]": lox_ign, "S2 LCH4 liquid at TMI ignition [kg]": ch4_ign,
        "Coast, insertion to TMI ignition [s]": float(F["t_coast"]),
        "MECO / SECO-1 / TMI ignition / TECO [T+ s]": f"{s1_burn:.1f} / {F['t_seco']:.1f} / {F['t_tmi_ign']:.1f} / "
                                                       f"{F['t_teco']:.1f}",
    }


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    cols = {name: day(date) for name, date in DAYS.items()}
    df = pd.DataFrame(cols)
    df.to_csv(RES / "AE443_PropTeam_nominal.csv")
    def fmt(v):
        if isinstance(v, str):
            return v
        return f"{v:,.2f}" if abs(v) < 10 else f"{v:,.1f}" if abs(v) < 1000 else f"{v:,.0f}"
    md = ["| Quantity | " + " | ".join(df.columns) + " |", "|---|" + "---|" * len(df.columns)]
    md += [f"| {i} | " + " | ".join(fmt(v) for v in r) + " |" for i, r in df.iterrows()]
    (RES / "AE443_PropTeam_nominal.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
