"""Vehicle aerodynamics: axial (drag) coefficient vs Mach and normal-force coefficient vs angle of attack.

Generic models until aero supplies Kairos data:
  * C_D(Mach) read off AE 442 Lecture 5 slide 57 (±0.005), linear interpolation, end values held outside M 0–8.
  * C_N = 2 α (nose) + 13 α|α| (body crossflow, Allen-Perkins), α in rad, on S_ref, Mach-independent, ±30 %.
Reference area S_ref = π (d/2)², d = 4.5 m.

To change the aero model, build a different Aero (dataclasses.replace or a new table); nothing else needs editing.
"""
from dataclasses import dataclass, field

import numpy as np

CD_MACH = (0.0, 0.5, 0.8, 0.95, 1.0, 1.3, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0, 6.0, 8.0)
CD_VAL = (0.187, 0.190, 0.196, 0.205, 0.345, 0.420, 0.400, 0.347, 0.303, 0.269, 0.229, 0.204, 0.188, 0.175)


@dataclass(frozen=True)
class Aero:
    """d_ref_m: reference diameter [m]. cd_scale multiplies the whole C_D curve (sensitivities, dispersions);
    area_scale multiplies S_ref.
    cd_const: if set, a constant C_D replaces the table (old Lecture 11 rule-of-thumb model, regression only)."""
    d_ref_m: float = 4.5
    cd_mach: tuple = CD_MACH
    cd_val: tuple = CD_VAL
    cd_scale: float = 1.0
    cd_const: float | None = None
    area_scale: float = 1.0                  # multiplies S_ref (e.g. a tumbling spent stage); 0 = no drag
    cn_nose_per_rad: float = 2.0
    cn_body_per_rad2: float = 13.0
    _xp: np.ndarray = field(init=False, repr=False, compare=False)
    _fp: np.ndarray = field(init=False, repr=False, compare=False)

    def __post_init__(self):
        object.__setattr__(self, "_xp", np.array(self.cd_mach, float))
        object.__setattr__(self, "_fp", np.array(self.cd_val, float))

    @property
    def s_ref(self):
        """Reference area [m^2]."""
        s = np.pi * (self.d_ref_m / 2)**2
        return s if self.area_scale == 1.0 else s * self.area_scale

    def cd(self, mach):
        """Axial / drag coefficient at Mach (scalar or array)."""
        if self.cd_const is not None:
            base = np.full_like(np.asarray(mach, float), self.cd_const) if np.ndim(mach) else self.cd_const
        else:
            base = np.interp(mach, self._xp, self._fp)
        return base if self.cd_scale == 1.0 else self.cd_scale * base

    def cn(self, alpha_rad):
        """Normal-force coefficient on S_ref at angle of attack alpha [rad]."""
        return self.cn_nose_per_rad * alpha_rad + self.cn_body_per_rad2 * alpha_rad * abs(alpha_rad)
