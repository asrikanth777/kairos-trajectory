"""Propellant-system effects from the propulsion hand calcs, booked on a Vehicle (docs/prop_effects_2026-12-07.md).

Source: data/inputs/Kairos_Propulsion_HandCalcs_2026-12-07.xlsx (propulsion, received 2026-12-07; read-only).
tests/test_prop_effects.py re-reads the cells cited below.

Three effects reach the trajectory; the rest of the sheet is ground operations (fill, pad chill, hold) or mass the
team budget already books (S2 foam 132 kg = PRP-ITEM-006, COPVs 128.6 kg = PRP-ITEM-010, helium 42 kg = PRP-ITEM-011):

1. Autogenous pressurant (sheet E5). Hot GOX / GCH4 tapped off downstream of the pumps refills the drained ullage and
   stays in the tank: loaded propellant that never goes through the nozzle. Mass of gas per kg of liquid drained:
       f = C_collapse * p_tank / (rho_liq * R_gas * T_ullage)
   Booked like a residual (docs/reserve_vs_residuals_2026-11-18.md): GLOW fixed, usable propellant down, burnout mass
   up, engine thrust and Isp unchanged (rated values assumed to include the tap-off). Exact, not an approximation:
   the tank outflow above the engine flow returns to the vehicle as gas, so the mass history is the same and only
   burnout comes earlier.
   The gas O/F differs from the engine's (S1 ≈ 1.18 vs 3.6), so a load at the engine mixture ratio strands propellant.
   Default: the load is biased so both tanks deplete together (load_mr=None); a fixed load_mr gives the stranded mass.
2. Pre-TMI chilldown (sheet E27): propellant dumped to chill the S2 feed hardware, lost before TMI ignition.
3. Coast boil-off (sheet E30 with the foam orbit heat leak): zero with closed (unvented) tanks, the sheet's design
   (Boiloff!D35/E35 "OK": stays below boiling at flight pressure); coast_vented=True gives the vented bound.

SI units throughout (kg, m, s, Pa, K, J); the sheet's bar and kJ are converted here.
"""
from dataclasses import dataclass, replace

HANDCALC_XLSX = "data/inputs/Kairos_Propulsion_HandCalcs_2026-12-07.xlsx"


@dataclass(frozen=True)
class HandCalc:
    """Inputs from the hand-calc sheet (cell in brackets). All sourced from propulsion; their types per the sheet:
    design choice (pressures, temperatures), best guess (collapse factors, feed hardware mass, ∫c dT)."""
    rho_lox: float = 1122.2          # [kg/m^3] LOX at 94 K (Properties!B7)
    rho_ch4: float = 447.2           # [kg/m^3] LCH4 at 94 K (Properties!B8)
    R_o2: float = 259.8              # [J/(kg K)] (Inputs!B9)
    R_ch4: float = 518.3             # [J/(kg K)] (Inputs!B10)
    p_s1_lox_Pa: float = 5.5e5       # S1 LOX tank flight pressure, abs (Inputs!B64)
    p_s1_ch4_Pa: float = 5.0e5       # S1 LCH4 (Inputs!B65)
    p_s2_lox_Pa: float = 5.0e5       # S2 LOX (Inputs!B66)
    p_s2_ch4_Pa: float = 4.5e5       # S2 LCH4 (Inputs!B67)
    T_ull_lox_K: float = 700.0       # ullage gas temperature during burns, LOX: hot GOX tap-off (Inputs!B69)
    T_ull_ch4_K: float = 300.0       # LCH4: regen tap-off GCH4 (Inputs!B135)
    collapse_lox: float = 1.0        # pressurant collapse factor: team update 2026-12-10 (Adi), overrides the sheet's
    collapse_ch4: float = 1.0        # 1.4 / 1.6 (Inputs!B70 / B71, SHEET_COLLAPSE); 1.0 = no collapse (ideal lower bound)
    mr1: float = 3.6                 # engine O/F, stage 1 (Inputs!B32)
    mr2: float = 3.0                 # stage 2 (Inputs!B33, best guess)
    cdT_steel_Jkg: float = 80e3      # ∫c dT stainless 94 -> 300 K (Inputs!B17)
    m_hw_lox_kg: float = 50.0        # S2 LOX feed hardware to chill (Inputs!B96)
    m_hw_ch4_kg: float = 50.0        # S2 LCH4 feed hardware to chill (Inputs!B97)
    hfg_lox_Jkg: float = 209.2e3     # LOX heat of vaporisation at 94 K (Properties!B10)
    hfg_ch4_Jkg: float = 539.5e3     # LCH4 (Properties!B11)
    chill_lox_kg: float | None = 5.0  # pre-TMI chilldown dump, LOX / LCH4 [kg]: 5 + 5 (Adi 2026-12-10, the CDR final
    chill_ch4_kg: float | None = 5.0  # sizing run's values); None = the sheet formula E27 (26.5 kg)
    q_orbit_lox_W: float = 2797.371149590756   # S2 LOX tank orbit heat leak through foam (Boiloff!E51)
    q_orbit_ch4_W: float = 3332.285819033618   # S2 LCH4 (Boiloff!D51)
    t_coast_s: float = 16 * 60.0     # coast for the vented bound (Inputs!B44; the model's coast is ≈ 15.6 min)


# Collapse factors as written in the hand-calc sheet (Inputs!B70, B71; 'best guess 1.2–2'), before the 2026-12-10 team
# update to 1.0 for both. Kept for traceability (tests) and the sensitivity case in scripts/prop_effects.py.
SHEET_COLLAPSE = dict(collapse_lox=1.4, collapse_ch4=1.6)


def gas_per_kg(p_Pa, T_K, R, rho, collapse):
    """Autogenous pressurant per kg of liquid drained [kg/kg] (sheet E5)."""
    return collapse * p_Pa / (rho * R * T_K)


def fractions(hc=HandCalc()):
    """(f_lox, f_ch4) per stage: {'S1': (..), 'S2': (..)} [kg gas / kg liquid drained]."""
    return {"S1": (gas_per_kg(hc.p_s1_lox_Pa, hc.T_ull_lox_K, hc.R_o2, hc.rho_lox, hc.collapse_lox),
                   gas_per_kg(hc.p_s1_ch4_Pa, hc.T_ull_ch4_K, hc.R_ch4, hc.rho_ch4, hc.collapse_ch4)),
            "S2": (gas_per_kg(hc.p_s2_lox_Pa, hc.T_ull_lox_K, hc.R_o2, hc.rho_lox, hc.collapse_lox),
                   gas_per_kg(hc.p_s2_ch4_Pa, hc.T_ull_ch4_K, hc.R_ch4, hc.rho_ch4, hc.collapse_ch4))}


def stage_split(m_load_kg, mr, f_ox, f_f, load_mr=None):
    """Split a stage load into burned propellant, pressurant gas and stranded liquid [kg].

    The engine burns at O/F mr; each tank also gives f kg of gas per kg burned from it (tap-off referred to the
    engine-consumed liquid, as the sheet's E4–E5). load_mr=None: load biased so both tanks run dry together; else the
    loaded O/F, and the tank that runs out first strands the other tank's liquid.
    Returns dict(burned, gas, stranded, load_ox, load_f, gas_ox, gas_f)."""
    L = mr * (1 + f_ox) / (1 + f_f) if load_mr is None else load_mr
    load_ox, load_f = m_load_kg * L / (1 + L), m_load_kg / (1 + L)
    b_f = min(load_f / (1 + f_f), load_ox / ((1 + f_ox) * mr))   # fuel burned (limited by the first tank to empty)
    b_ox = mr * b_f
    gas_ox, gas_f = f_ox * b_ox, f_f * b_f
    burned = b_ox + b_f
    return dict(burned=burned, gas=gas_ox + gas_f, stranded=m_load_kg - burned - gas_ox - gas_f,
                load_ox=load_ox, load_f=load_f, gas_ox=gas_ox, gas_f=gas_f)


def chilldown_kg(hc=HandCalc()):
    """Propellant dumped to chill the S2 feed hardware before TMI [kg]: hc.chill_lox_kg + hc.chill_ch4_kg (baseline
    5 + 5 kg since 2026-12-10), or the sheet formula E27 when they are None."""
    if hc.chill_lox_kg is not None and hc.chill_ch4_kg is not None:
        return hc.chill_lox_kg + hc.chill_ch4_kg
    return hc.cdT_steel_Jkg * (hc.m_hw_lox_kg / hc.hfg_lox_Jkg + hc.m_hw_ch4_kg / hc.hfg_ch4_Jkg)


def coast_boiloff_kg(hc=HandCalc(), vented=False):
    """S2 propellant boiled off and vented over the coast [kg]: 0 for closed tanks (baseline); E30 bound if vented."""
    if not vented:
        return 0.0
    return (hc.q_orbit_lox_W / hc.hfg_lox_Jkg + hc.q_orbit_ch4_W / hc.hfg_ch4_Jkg) * hc.t_coast_s


def effects(veh, hc=HandCalc(), load_mr1=None, load_mr2=None, coast_vented=False,
            pressurant=True, chilldown=True):
    """Booked masses for veh [kg]: s1_unusable, s2_unusable (gas + stranded, at burnout), s2_coast_dump (lost before
    TMI), and the parts. Gas and stranded mass come from the vehicle's own loads (veh.s1.prop_kg, veh.s2.prop_kg)."""
    fr = fractions(hc)
    out = {}
    for st, m, mr, lmr in (("S1", veh.s1.prop_kg, hc.mr1, load_mr1), ("S2", veh.s2.prop_kg, hc.mr2, load_mr2)):
        s = stage_split(m, mr, *fr[st], load_mr=lmr) if pressurant else dict(gas=0.0, stranded=0.0)
        out[f"{st}_gas"], out[f"{st}_stranded"] = s["gas"], s["stranded"]
    out["S2_chill"] = chilldown_kg(hc) if chilldown else 0.0
    out["S2_boiloff"] = coast_boiloff_kg(hc, coast_vented)
    out["s1_unusable"] = out["S1_gas"] + out["S1_stranded"]
    out["s2_unusable"] = out["S2_gas"] + out["S2_stranded"]
    out["s2_coast_dump"] = out["S2_chill"] + out["S2_boiloff"]
    return out


def apply(veh, **kw):
    """Copy of veh with the effects booked (kwargs as effects()). Liftoff mass unchanged: unusable mass moves from
    propellant to burnout mass on each stage; the coast dump leaves stage 2 just before TMI ignition."""
    e = effects(veh, **kw)
    return veh.with_unusable(e["s1_unusable"], e["s2_unusable"]).replace(
        s2_coast_dump_kg=veh.s2_coast_dump_kg + e["s2_coast_dump"])
