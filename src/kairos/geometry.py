"""Vehicle geometry: stack stations, tank shapes, mass properties (CG) of the flown vehicle.

Source: the team CDR sizing run 2026-12-10 16:35 ("CDR LV Sizing Final", copied read-only to
data/inputs/CDR_geometry_2026-12-10/; tests/test_geometry.py re-reads the files; replaces the 2026-12-09 preliminary run,
which differed only in the tank barrels). Adi 2026-12-09/10: the trajectory model and the mass budget stay ours;
geometry and tank details come from this run. Lengths [m], masses [kg], volumes [m^3].

Stack (y measured up from the vehicle base, x aft from the nose tip, x = STACK_M - y):
  stage 1: engine section 3.1 | tank stack 27.063 | forward skirt 2.0       (body 32.163)
  interstage 1.0
  stage 2: engine section 4.5 | tank stack  9.804 | forward skirt 2.0       (body 16.304)
  fairing 13.1 (cylinder 8.515 + cone nose 4.585)                            total 62.566
Tanks (both stages): 4.5 m diameter, 2:1 ellipsoidal domes (depth 1.125), common bulkhead bulging aft into the fuel
tank, LOX forward, fuel aft. Fuel tank volume = barrel (aft dome in, bulkhead dome out); LOX tank = bulkhead dome +
barrel + forward dome. Liquid settles aft: heights are from the lowest point of each tank (the CDR fluid-column
convention), so the tables replace Charlie's V-h tables in kairos.tanks with no barrel stretch.

Mass properties for the budget vehicle (CG): component stations as the CDR run places them (dry mass at mid-body of
each stage, payload at 0.45 of the fairing length; CDR "dry_cg_fraction", "payload_fairing_cg_fraction", assumed by
the CDR run, not CAD), budget masses (kairos.sizing). Items the CDR mass model does not have, placed here (assumed):
PAF at the top of the stage-2 forward skirt (fairing base), fairing shell at its own surface centroid (5.59 m above
the fairing base, derived from the cone-cylinder shell). Ullage and autogenous gas are not modelled (kairos model).
"""
from dataclasses import dataclass
from functools import lru_cache

import numpy as np

# -- stations (CDR run: tank_selected.json, stability_results.json, effective_config.json) ------------------------------
D_M = 4.5
R_M = D_M / 2
A_M2 = np.pi * R_M**2                     # 15.9043 (CDR cross_section_area)
HEAD_M = 1.125                            # 2:1 ellipsoidal dome depth
ENGINE_SECTION_M = (3.1, 4.5)             # effective_config engines.*.engine_section_length_m
FWD_SKIRT_M = (2.0, 2.0)
INTERSTAGE_M = 1.0
FAIRING_LEN_M = 13.1
NOSE_LEN_M = 4.585                        # stability_results nose_length_m (0.35 x fairing length)
BARREL_M = {"S1_CH4": 10.80948087382894, "S1_LOX": 14.003278962265222,    # tank_selected.json fuel_/oxidizer_
            "S2_CH4": 4.12439967514442, "S2_LOX": 3.429290542413076}      # barrel_length (re-read by the test)
RING_R_M = 1.1661863238566508             # engine_locations.json, stage-1 engines 1-3
X_CP_NOSE_M = 3.0566666666666666          # stability_results cp_x_from_nose_m (cone, 2/3 nose length)
PAYLOAD_FAIRING_FRAC = 0.45               # effective_config mass_properties.payload_fairing_cg_fraction
DRY_CG_FRAC = (0.5, 0.5)                  # effective_config mass_properties.dry_cg_fraction


def tank_stack_m(st):
    return 2 * HEAD_M + BARREL_M[f"{st}_CH4"] + BARREL_M[f"{st}_LOX"]


S1_BODY_M = ENGINE_SECTION_M[0] + tank_stack_m("S1") + FWD_SKIRT_M[0]
S2_BASE_Y_M = S1_BODY_M + INTERSTAGE_M
S2_BODY_M = ENGINE_SECTION_M[1] + tank_stack_m("S2") + FWD_SKIRT_M[1]
FAIRING_BASE_Y_M = S2_BASE_Y_M + S2_BODY_M
STACK_M = FAIRING_BASE_Y_M + FAIRING_LEN_M                 # 62.566
STAGE_BASE_Y_M = {"S1": 0.0, "S2": S2_BASE_Y_M}
X_BODY_M = 0.5 * (NOSE_LEN_M + STACK_M)                    # planform centroid of the cylinder (body crossflow)
UPPER_STACK_LEN_M = S2_BODY_M + FAIRING_LEN_M - NOSE_LEN_M  # stage 2 + payload envelope (fairing cylinder) [m]


def x_from_y(y):
    return STACK_M - np.asarray(y, float)


# -- tank shapes ------------------------------------------------------------------------------------------------------
def _cap(w):
    """Volume of a 2:1 ellipsoidal dome filled to height w above its apex (0 <= w <= HEAD_M) [m^3]."""
    w = np.clip(w, 0.0, HEAD_M)
    return A_M2 * (w**2 / HEAD_M - w**3 / (3 * HEAD_M**2))


def _cap_moment(w):
    """First moment about the apex of the dome filled to height w [m^4]: integral of A(z) z dz, A = A0 (2z/a - z^2/a^2)."""
    w = np.clip(w, 0.0, HEAD_M)
    return A_M2 * (2 * w**3 / (3 * HEAD_M) - w**4 / (4 * HEAD_M**2))


def _area(tank, z):
    """Liquid cross-section [m^2] at height z above the tank's lowest point."""
    a, L = HEAD_M, BARREL_M[tank]
    z = np.asarray(z, float)
    dome = lambda w: A_M2 * np.clip(2 * w / a - (w / a) ** 2, 0.0, 1.0)
    if tank.endswith("CH4"):        # aft dome (0..a), barrel, bulkhead dome intruding from z = L (apex) to L + a
        return np.where(z < a, dome(z), A_M2) - np.where(z > L, dome(z - L), 0.0)
    # LOX: bulkhead dome (0..a), barrel (a..a+L), forward dome (a+L..2a+L), measured down from its apex at 2a+L
    return np.where(z < a, dome(z), np.where(z <= a + L, A_M2, dome(2 * a + L - z)))


def tank_height_m(tank):
    return BARREL_M[tank] + HEAD_M if tank.endswith("CH4") else BARREL_M[tank] + 2 * HEAD_M


def tank_volume_m3(tank):
    return A_M2 * BARREL_M[tank] + (2 * _cap(HEAD_M) if tank.endswith("LOX") else 0.0)


def tank_bottom_y_m(tank):
    """Station of the tank's lowest point [m above the vehicle base]."""
    st = tank[:2]
    y0 = STAGE_BASE_Y_M[st] + ENGINE_SECTION_M[0 if st == "S1" else 1]
    return y0 if tank.endswith("CH4") else y0 + BARREL_M[f"{st}_CH4"]   # LOX: apex of the bulkhead dome


def _vm(tank, z):
    """Exact volume [m^3] and first moment about the tank bottom [m^4] of the liquid below height z."""
    a, L, A = HEAD_M, BARREL_M[tank], A_M2
    z = np.asarray(z, float)
    if tank.endswith("CH4"):        # aft dome + barrel - intruding bulkhead dome (apex at z = L)
        w = np.clip(z - L, 0.0, a)
        V = _cap(z) + A * np.clip(z - a, 0.0, None) - _cap(w)
        M = _cap_moment(z) + A * 0.5 * (np.maximum(z, a) ** 2 - a**2) - (_cap_moment(w) + L * _cap(w))
        return V, M
    zb = np.clip(z, a, a + L)           # LOX: bulkhead dome, barrel, forward dome
    u = np.clip(z - a - L, 0.0, a)
    V = _cap(z) + A * (zb - a) + A * (u - u**3 / (3 * a**2))
    M = (_cap_moment(z) + A * 0.5 * (zb**2 - a**2)
         + (a + L) * A * (u - u**3 / (3 * a**2)) + A * (u**2 / 2 - u**4 / (4 * a**2)))
    return V, M


@lru_cache(maxsize=None)
def _profile(tank, n=4001):
    """(z, V(z), M(z)) on n points from the bottom to the top of the tank plus the dome/barrel junctions (exact
    formulas, _vm; the test checks them against quadrature of _area)."""
    a, L = HEAD_M, BARREL_M[tank]
    z = np.unique(np.r_[np.linspace(0.0, tank_height_m(tank), n), a, L, a + L])
    z = z[z <= tank_height_m(tank)]
    V, M = _vm(tank, z)
    return z, V, M


def table(tank):
    """V-h table (V ascending [m^3], h ascending [m]) in kairos.tanks format, 0 to the full tank."""
    z, V, _ = _profile(tank)
    return V.copy(), z.copy()


def tables():
    return {k: table(k) for k in BARREL_M}


def liquid_cg_y_m(tank, V_m3):
    """Station [m above the vehicle base] of the centroid of V_m3 of settled liquid in the tank."""
    z, V, M = _profile(tank)
    V_m3 = np.asarray(V_m3, float)
    Mv = np.interp(V_m3, V, M)
    return tank_bottom_y_m(tank) + np.where(V_m3 > 0, Mv / np.maximum(V_m3, 1e-12), 0.0)


# -- mass properties --------------------------------------------------------------------------------------------------
FAIRING_SHELL_CG_ABOVE_BASE_M = (
    (np.pi * D_M * (FAIRING_LEN_M - NOSE_LEN_M)) * 0.5 * (FAIRING_LEN_M - NOSE_LEN_M)
    + (np.pi * R_M * np.hypot(R_M, NOSE_LEN_M)) * (FAIRING_LEN_M - NOSE_LEN_M + NOSE_LEN_M / 3)
) / (np.pi * D_M * (FAIRING_LEN_M - NOSE_LEN_M) + np.pi * R_M * np.hypot(R_M, NOSE_LEN_M))


@dataclass(frozen=True)
class Item:
    name: str
    mass_kg: float
    y_m: float


def fixed_items(veh, fairing_on=True):
    """Non-propellant items of a kairos Vehicle at their stations. veh.payload_kg and veh.adapter_kg are inside veh.s2.dry_kg; the rest of s2.dry_kg is
    stage-2 hardware. m_extra_kg rides with the payload (assumed); s1_extra_dry_kg with stage-1 dry."""
    y_s1dry = STAGE_BASE_Y_M["S1"] + DRY_CG_FRAC[0] * S1_BODY_M
    y_s2dry = STAGE_BASE_Y_M["S2"] + DRY_CG_FRAC[1] * S2_BODY_M
    y_pl = FAIRING_BASE_Y_M + PAYLOAD_FAIRING_FRAC * FAIRING_LEN_M
    items = [Item("S1 dry", veh.s1.dry_kg + veh.s1_extra_dry_kg, y_s1dry),
             Item("S2 hardware", veh.s2.dry_kg - veh.payload_kg - veh.adapter_kg, y_s2dry),
             Item("PAF", veh.adapter_kg, FAIRING_BASE_Y_M),
             Item("payload", veh.payload_kg + veh.m_extra_kg, y_pl)]
    if fairing_on and veh.fairing_kg > 0:
        items.append(Item("fairing", veh.fairing_kg, FAIRING_BASE_Y_M + FAIRING_SHELL_CG_ABOVE_BASE_M))
    return items


def _split(m_kg, mr):
    return m_kg / (1 + mr), m_kg * mr / (1 + mr)


def cg_stage1_burn(veh, f, mr=(3.6, 3.0), rho=None):
    """Stack CG [m aft of the nose] during the stage-1 burn at fraction f (0..1) of stage-1 propellant used (both tanks
    drain at the engine O/F mr[0]; stage-2 tanks full; fairing on). Returns (x_cg, mass_kg) arrays."""
    from kairos.tanks import RHO
    rho = rho or RHO
    f = np.atleast_1d(np.asarray(f, float))
    items = fixed_items(veh)
    m_fix = sum(i.mass_kg for i in items)
    mom_fix = sum(i.mass_kg * i.y_m for i in items)
    f2, o2 = _split(veh.s2.prop_kg, mr[1])
    for tank, m in (("S2_CH4", f2), ("S2_LOX", o2)):
        m_fix += m
        mom_fix += m * float(liquid_cg_y_m(tank, m / rho[tank]))
    f1, o1 = _split(veh.s1.prop_kg, mr[0])
    mf, mo = f1 * (1 - f), o1 * (1 - f)
    mass = m_fix + mf + mo
    mom = mom_fix + mf * liquid_cg_y_m("S1_CH4", mf / rho["S1_CH4"]) + mo * liquid_cg_y_m("S1_LOX", mo / rho["S1_LOX"])
    return x_from_y(mom / mass), mass


@lru_cache(maxsize=None)
def cg_curve(veh=None, n=201):
    """(f, x_cg [m from the nose]) on n points of stage-1 propellant used, for the vehicle (default: the baseline)."""
    if veh is None:
        from kairos.vehicle import baseline_vehicle
        veh = baseline_vehicle()
    f = np.linspace(0.0, 1.0, n)
    x, _ = cg_stage1_burn(veh, f)
    return f, x
