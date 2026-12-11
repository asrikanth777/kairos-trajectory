"""Mission and environment settings for one flight: target orbit, departure C3, pad, event timing, margin bookkeeping.

Every simulation function takes a Mission argument. A different launch day is ``Mission(inc_deg=57.3)``; a different
parking orbit is ``mission.replace(h_target_m=200e3)``.

Frame (AE443_Stage2Sim §1b): planar, inertial, in the launch plane. The atmosphere rotates in-plane at
w_in = ω cos φ sin β; the pad's out-of-plane speed v_perp = ω R cos φ cos β is charged as a yaw penalty.
"""
from dataclasses import dataclass, replace

import numpy as np

from kairos import atmosphere
from kairos.constants import EARTH, Earth
from kairos.pad import PAD_LAT_GC
from kairos.steering import PitchOver


@dataclass(frozen=True)
class Mission:
    inc_deg: float = 54.6                # parking-orbit inclination (OrbitCalcs §8, baseline day)
    h_target_m: float = 250e3            # circular parking altitude (team baseline)
    c3_km2s2: float = 8.430              # departure C3 at the baseline launch time
    lat_deg: float = PAD_LAT_GC          # pad geocentric latitude (kairos.pad: LC-48 since 2026-11-24, was LC-39A 28.447)
    t_kick_s: float = 10.0               # end of the vertical rise (start of the kick / pitch-over)
    pitchover: PitchOver | None = PitchOver()  # finite pitch-over (baseline since 2026-11-24, docs/pitchover_2026-11-24.md);
                                         # None = the original instantaneous kick (golden regression, engine-out studies)
    t_stage_s: float = 4.0               # MECO -> stage-2 ignition coast (placeholder)
    reserve_ms: float = 250.0            # Charlie's reserve, held in the propellant left at TECO
    loss_allow_ms: float = 100.0         # unmodelled-loss allowance
    yaw_basis: str = "stage2"            # yaw-penalty denominator: "stage2" (stage-2 speed gain) or "full"
    frame: str = "inertial"              # "inertial" (baseline) or "earth" (old Earth-relative stage 1, comparison)
    atm: str = "us76"                    # key into kairos.atmosphere.MODELS
    q_fm_jettison_Wm2: float = 1135.0    # fairing jettison when ½ρV³ drops below this (assumed criterion)
    q_limit_Pa: float | None = None      # stage-1 max-q throttle (kairos.stage1.throttle_q); None = off (baseline)
    throttle_min: float = 0.4            # throttle floor, fraction of stage max thrust (Raptor 3 minimum, CDR config)
    q_hold_tau_s: float = 1.0            # q-hold law: commanded dq/dt = (q_limit - q) / tau (assumed)
    t_sep_delay_s: float = 60.0          # spacecraft separation after TECO (placeholder)
    earth: Earth = EARTH                 # WGS-84 sphere (kairos.constants); HW7 for the golden regression only

    @property
    def lat(self):
        """Pad geocentric latitude [rad]."""
        return np.radians(self.lat_deg)

    @property
    def beta(self):
        """Inertial launch azimuth [rad]: sin β = cos i / cos φ (Lecture 6 slide 24)."""
        return np.arcsin(np.cos(np.radians(self.inc_deg)) / np.cos(self.lat))

    @property
    def w_in(self):
        """In-plane rotation rate of the atmosphere [rad/s]."""
        return self.earth.omega * np.cos(self.lat) * np.sin(self.beta)

    @property
    def v_rot(self):
        """In-plane pad speed [m/s]."""
        return self.w_in * self.earth.r_m

    @property
    def v_perp(self):
        """Out-of-plane pad speed [m/s] (yaw penalty)."""
        return self.earth.omega * self.earth.r_m * np.cos(self.lat) * np.cos(self.beta)

    @property
    def r_target(self):
        return self.earth.r_m + self.h_target_m

    @property
    def atmosphere(self):
        """(rho, a) = f(h) for the selected model."""
        return atmosphere.MODELS[self.atm]

    def replace(self, **kw):
        return replace(self, **kw)
