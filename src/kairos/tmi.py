"""TMI finite-burn loss, shared by AE443_LaunchPeriod, the engine-out notebooks and scripts (one definition)."""
import numpy as np

FB_C3_KM2S2 = (8.43, 9.7, 10.955)
FB_LOSS_MS = (0.83, 0.87, 0.91)


def fb_loss(c3_km2s2):
    """TMI finite-burn loss [m/s] at C3 [km²/s²] (scalar or array)."""
    return np.interp(c3_km2s2, FB_C3_KM2S2, FB_LOSS_MS)


# Stage-2 Δv available at insertion vs parking inclination [deg] -> [m/s]: Stage2Sim (6 g, 250 km, pitch kick re-optimised
# per inclination). AE443_LaunchPeriod §4 imports it (INC_G / DV_G); 28.447 = due east from LC-39A.
DV_AVAIL_INC_DEG = (28.447, 33.0, 38.0, 43.0, 48.0, 52.0, 54.6, 57.3, 58.05)
DV_AVAIL_MS = (4319.4, 4297.4, 4270.1, 4239.7, 4206.6, 4178.4, 4159.3, 4138.9, 4133.1)


def dv_avail(inc_deg):
    """Stage-2 Δv available at insertion [m/s] at parking inclination [deg]; NaN above the table."""
    return np.interp(inc_deg, DV_AVAIL_INC_DEG, DV_AVAIL_MS, right=np.nan)
