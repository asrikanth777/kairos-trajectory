"""The launch vehicle as data: engines, stages, masses, aerodynamics, throttle cap, fairing.

Every simulation function takes a Vehicle argument; nothing reads module-level state. To study a variant, build a new
Vehicle (``veh.scaled(isp2=0.98)``, ``veh.with_mass(s2_kg=547)``, ``dataclasses.replace(veh, a_cap_g=5.0)``) and pass
it in. Upgrades to the physical model go here: e.g. an ambient-pressure thrust model belongs in Engine, booked mass
items (residuals, pressurant, ...) in Stage / Vehicle.

Mass conventions (as in AE443_Stage2Sim):
  * stage-2 dry mass includes payload and adapter (sizing.CH S2_dry);
  * m_extra_kg is extra stage-2 dry mass (payload growth, adapter outside the dry mass ...), carried by stage 1 too;
  * s1_extra_dry_kg is extra stage-1 dry mass (hardware growth);
  * the fairing is carried from liftoff and dropped fairing_jettison_s seconds after stage-2 ignition;
  * no residuals: all propellant is burned (open item, docs/unbooked_mass_fairing_s1residuals_2026-11-12.md).
"""
from dataclasses import dataclass, field, replace

import numpy as np

from kairos.aero import Aero
from kairos.constants import G0
from kairos.sizing import CH as CH_SIZING


@dataclass(frozen=True)
class Engine:
    """Stage propulsion, lumped over all engines: maximum thrust [N] (constant, no ambient-pressure term) and effective
    exhaust velocity c = g0 Isp [m/s] (constant, independent of throttle)."""
    thrust_N: float
    c_ms: float

    @property
    def isp_s(self):
        return self.c_ms / G0


@dataclass(frozen=True)
class Stage:
    """prop_kg: loaded propellant (all burned). dry_kg: mass left at burnout (stage 2: includes payload + adapter)."""
    prop_kg: float
    dry_kg: float
    engine: Engine


@dataclass(frozen=True)
class Vehicle:
    s1: Stage
    s2: Stage
    aero: Aero = field(default_factory=Aero)
    a_cap_g: float = 6.0                     # thrust-acceleration cap [g] (RFP App. A3); engines throttle to hold it
    m_extra_kg: float = 0.0
    s1_extra_dry_kg: float = 0.0
    fairing_kg: float = 0.0
    fairing_jettison_s: float | None = None  # [s after stage-2 ignition]; None = never dropped

    # -- masses [kg] -----------------------------------------------------------------------------------------------
    @property
    def m0_2(self):
        """Stage-2 mass at ignition (fairing still on)."""
        return self.s2.dry_kg + self.s2.prop_kg + self.m_extra_kg + self.fairing_kg

    @property
    def mf_2(self):
        """Stage-2 burnout mass (fairing gone)."""
        return self.s2.dry_kg + self.m_extra_kg

    @property
    def m0_1(self):
        """Liftoff mass."""
        return self.s1.dry_kg + self.s1_extra_dry_kg + self.s1.prop_kg + self.m0_2

    @property
    def mf_1(self):
        """Stage-1 burnout mass (stage 2 still attached)."""
        return self.m0_1 - self.s1.prop_kg

    @property
    def a_cap(self):
        """Thrust-acceleration cap [m/s^2]."""
        return self.a_cap_g * G0

    # -- variants --------------------------------------------------------------------------------------------------
    def scaled(self, isp1=1.0, isp2=1.0, thr1=1.0, thr2=1.0, cd=1.0):
        """Copy with Isp (exhaust velocity), thrust and the C_D curve multiplied by the given factors. Mass flow
        changes as thr / isp."""
        def eng(e, ki, kt):
            return Engine(e.thrust_N * kt if kt != 1.0 else e.thrust_N, e.c_ms * ki if ki != 1.0 else e.c_ms)
        return replace(self,
                       s1=replace(self.s1, engine=eng(self.s1.engine, isp1, thr1)),
                       s2=replace(self.s2, engine=eng(self.s2.engine, isp2, thr2)),
                       aero=replace(self.aero, cd_scale=self.aero.cd_scale * cd) if cd != 1.0 else self.aero)

    def with_mass(self, s1_kg=0.0, s2_kg=0.0):
        """Copy with extra dry mass on stage 1 (hardware) and on stage 2 (carried by stage 1 too)."""
        return replace(self, s1_extra_dry_kg=self.s1_extra_dry_kg + s1_kg, m_extra_kg=self.m_extra_kg + s2_kg)

    def with_fairing(self, mass_kg, jettison_s):
        return replace(self, fairing_kg=mass_kg, fairing_jettison_s=jettison_s)

    def replace(self, **kw):
        return replace(self, **kw)

    # -- derived reporting quantities ---------------------------------------------------------------------------
    @property
    def s2_hardware_kg(self):
        """Stage-2 dry mass without payload and adapter."""
        from kairos.sizing import PAYLOAD_KG, ADAPTER_KG
        return self.s2.dry_kg - PAYLOAD_KG - ADAPTER_KG

    @classmethod
    def from_sizing(cls, ch=CH_SIZING, aero=None, **kw):
        """Vehicle from Charlie's sizing dict. Isp back-solved from his stage Δv and mass ratio (effective,
        trajectory-averaged for stage 1); thrust from his ignition T/W."""
        mp1, mp2 = ch["S1_LCH4"] + ch["S1_LOX"], ch["S2_LCH4"] + ch["S2_LOX"]
        isp1 = ch["S1_dV"] / (G0 * np.log(ch["GLOM"] / (ch["GLOM"] - mp1)))
        isp2 = ch["S2_dV"] / (G0 * np.log(ch["S2_wet"] / ch["S2_dry"]))
        T1 = ch["S1_TWR0"] * ch["GLOM"] * G0
        T2 = ch["S2_TWR0"] * ch["S2_wet"] * G0
        s2 = Stage(prop_kg=ch["S2_wet"] - ch["S2_dry"], dry_kg=ch["S2_dry"], engine=Engine(T2, isp2 * G0))
        s1 = Stage(prop_kg=mp1, dry_kg=ch["GLOM"] - mp1 - ch["S2_wet"], engine=Engine(T1, isp1 * G0))
        return cls(s1=s1, s2=s2, aero=aero or Aero(), **kw)


def baseline_vehicle():
    """Charlie's sizing, generic aero, 6 g cap, no fairing mass: the team baseline."""
    return Vehicle.from_sizing()
