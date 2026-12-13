"""Payload-fairing halves: ballistic fall from the jettison state to the sea surface (drop zone), 2026-12-11.

Plan: docs/plan_fairing_impact_2026-12-11.md; write-up: docs/fairing_impact_2026-12-11.md.

Model (state these with any result):
  * Jettison state = the stage-2 history row at veh.fairing_jettison_s after stage-2 ignition (stage2.fly puts a sample
    exactly there), mapped to ECI with kairos.iip.plane_to_eci (planar ascent, no yaw). Time since liftoff =
    MECO + t_stage + veh.fairing_jettison_s.
  * Each half: point mass, constant ballistic coefficient beta = m / (C_D A) [kg/m^2], no lift, no tumbling dynamics,
    no break-up. The two halves start from the same state +/- a separation delta-v along the orbit normal (ASSUMED split
    direction).
  * Gravity: point mass, WGS-84 mu (Mission.earth). Spherical impact surface r = R_E, as kairos.iip. ECI axes = ECEF at
    liftoff; the impact point is rotated by -omega * t_impact into ECEF.
  * Drag: a = -rho |v_air| v_air / (2 beta), with v_air = v - (omega x r) - wind (atmosphere co-rotating with the Earth,
    plus an optional horizontal wind). Density kairos.atmosphere.rho_heat: US76 below 86 km, tabulated US76 above.
  * Wind (optional): horizontal, from one fixed direction at every altitude, speed = a scalar profile w(h) [m/s]. With
    kairos.wind.envelope (95th percentile at every altitude at once) this is a conservative bound, not a profile.
    The envelope is KSC data (NASA/TM-2008-215633 Table 2-72); applying it ~1,100 km downrange is an ASSUMPTION.
  * beta = None: drag and wind off (vacuum), which must reproduce kairos.iip.impact_point.

Units: SI internally (m, s, m/s, kg, kg/m^2); km and deg only in output keys whose names say so. No module-level state.
"""
import numpy as np
from scipy.integrate import solve_ivp

from kairos import iip
from kairos.atmosphere import rho_heat
from kairos.constants import G0

# ASSUMED tumbling half-shell beta: 1.5 / 3 / 30 kg/m^2 for 87.5 kg halves (Adi 2026-12-11; plan §4.4), scaled by the
# half mass for the 472.2 kg fairing (236.1 kg halves, same shells and drag area; 2026-12-12)
_HALF_SCALE = (472.2 / 2) / 87.5
BETA_NOMINAL_KGM2 = round(3.0 * _HALF_SCALE, 3)                           # 8.095
BETA_CASES_KGM2 = tuple(round(b * _HALF_SCALE, 3) for b in (1.5, 3.0, 30.0))  # low / central / high: 4.047 / 8.095 / 80.949
DV_SEP_MS = 2.0                          # ASSUMED separation delta-v per half, along the orbit normal; range 1-5 m/s
WIND_PCT = 95                            # NASA/TM-2008-215633 Table 2-72 percentile used for the drift bound


def jettison_state(R, mis, veh):
    """(t_s, r_eci [m], v_eci [m/s]) of the fairing jettison for an ascent dict R (kairos.ascent.fly: R["H"] stage-1
    history, R["hist"] stage-2 history rows [t since S2 ignition, r, phi, v_r, v_t, m, pitch]). t_s = time since
    liftoff. Raises ValueError if the history has no row at veh.fairing_jettison_s (to 1 ms)."""
    hist = R["hist"]
    t2 = float(veh.fairing_jettison_s)
    k = int(np.argmin(np.abs(hist[:, 0] - t2)))
    if abs(hist[k, 0] - t2) > 1e-3:
        raise ValueError(f"no stage-2 history row at the jettison time {t2:.3f} s (closest {hist[k, 0]:.3f} s)")
    t_s = float(R["H"]["t"][-1]) + mis.t_stage_s + float(hist[k, 0])
    r, v = iip.plane_to_eci(hist[k, 1], hist[k, 2], hist[k, 3], hist[k, 4], mis.beta, *iip.PAD_GD)
    return t_s, r, v


def separation_dv(r_eci, v_eci, dv_ms=DV_SEP_MS):
    """Delta-v vectors [m/s] (+half, -half): +/- dv_ms along the orbit normal h = r x v (crossrange split, ASSUMED)."""
    n = np.cross(r_eci, v_eci)
    n = n / np.linalg.norm(n)
    return dv_ms * n, -dv_ms * n


def enu_basis(r_eci):
    """Local (east, north, up) unit vectors [ECI components] at ECI position r (geocentric up; spin axis = z)."""
    up = r_eci / np.linalg.norm(r_eci)
    east = np.cross([0.0, 0.0, 1.0], up)
    east = east / np.linalg.norm(east)
    return east, np.cross(up, east), up


def wind_from(speed_fn, from_az_deg):
    """Horizontal wind blowing FROM azimuth from_az_deg (deg from north, clockwise; meteorological convention) with speed
    speed_fn(h_m) [m/s] at every altitude. Returns a function (r_eci) -> wind velocity [m/s, ECI components], relative to
    the rotating Earth."""
    a = np.radians(from_az_deg)
    ce, cn = -np.sin(a), -np.cos(a)          # the air moves toward from_az + 180 deg

    def w(r_eci, r_surf):
        e, n, _ = enu_basis(r_eci)
        return float(speed_fn(np.linalg.norm(r_eci) - r_surf)) * (ce * e + cn * n)
    w.from_az_deg = float(from_az_deg)
    return w


def terminal_speed_ms(beta_kgm2, rho_kgm3, g_ms2=G0):
    """Vertical terminal speed [m/s] of a body with ballistic coefficient beta: sqrt(2 beta g / rho)."""
    return float(np.sqrt(2.0 * beta_kgm2 * g_ms2 / rho_kgm3))


def fall(r0_eci, v0_eci, t0_s, beta_kgm2, mis, wind=None, rtol=1e-9, atol=1e-6, max_step_s=2.0, t_max_s=3.0e4):
    """Ballistic fall of one half from ECI state (r0, v0) at t0_s [s since liftoff] to r = R_E.

    beta_kgm2: ballistic coefficient [kg/m^2]; None = vacuum (no drag, wind ignored). wind: None or wind_from(...).
    Returns dict: lat_gc_deg, lat_gd_deg, lon_deg, t_fall_s, t_impact_s (as kairos.iip.impact_point), downrange_km
    (great circle from the pad, kairos.pad via iip.PAD_GD), v_impact_ms (speed relative to the local air at impact),
    v_impact_ground_ms (relative to the rotating Earth), apogee_km, q_max_Pa, t_below_30km_s. NaN position if the arc
    does not reach the surface within t_max_s."""
    mu, Re, om = mis.earth.mu, mis.earth.r_m, mis.earth.omega
    W = np.array([0.0, 0.0, om])
    drag = beta_kgm2 is not None

    def v_air(r, v):
        va = v - np.cross(W, r)
        if wind is not None:
            va = va - wind(r, Re)
        return va

    def rhs(t, y):
        r, v = y[:3], y[3:]
        rn = np.linalg.norm(r)
        a = -mu * r / rn**3
        if drag:
            va = v_air(r, v)
            a = a - 0.5 * rho_heat(rn - Re) * np.linalg.norm(va) * va / beta_kgm2
        return np.r_[v, a]

    def ground(t, y):
        return np.linalg.norm(y[:3]) - Re
    ground.terminal, ground.direction = True, -1

    s = solve_ivp(rhs, [0.0, t_max_s], np.r_[r0_eci, v0_eci], events=ground, rtol=rtol, atol=atol,
                  max_step=max_step_s, dense_output=False)
    if not len(s.t_events[0]):
        return dict(lat_gc_deg=np.nan, lat_gd_deg=np.nan, lon_deg=np.nan, t_fall_s=np.nan, t_impact_s=np.nan,
                    downrange_km=np.nan, v_impact_ms=np.nan, v_impact_ground_ms=np.nan, apogee_km=np.nan,
                    q_max_Pa=np.nan, t_below_30km_s=np.nan)
    tf, yf = float(s.t_events[0][0]), s.y_events[0][0]
    t_imp = t0_s + tf
    p = iip._rot_z(-om * t_imp) @ yf[:3]
    lat_gc = float(np.degrees(np.arcsin(np.clip(p[2] / np.linalg.norm(p), -1.0, 1.0))))
    lat_gd = iip.geocentric_to_geodetic_lat(lat_gc)
    lon = float(np.degrees(np.arctan2(p[1], p[0])))
    h = np.linalg.norm(s.y[:3], axis=0) - Re
    vr = np.array([np.linalg.norm(v_air(rr, vv)) for rr, vv in zip(s.y[:3].T, s.y[3:].T)])
    q = np.array([0.5 * rho_heat(hh) * vv**2 for hh, vv in zip(h, vr)]) if drag else np.zeros_like(h)
    below = np.where(h < 30e3)[0]
    return dict(lat_gc_deg=lat_gc, lat_gd_deg=lat_gd, lon_deg=lon, t_fall_s=tf, t_impact_s=t_imp,
                downrange_km=float(iip.gc_distance_km(*iip.PAD_GD, lat_gd, lon)),
                v_impact_ms=float(np.linalg.norm(v_air(yf[:3], yf[3:]))),
                v_impact_ground_ms=float(np.linalg.norm(yf[3:] - np.cross(W, yf[:3]))),
                apogee_km=float(max(h.max(), np.linalg.norm(r0_eci) - Re)) / 1e3, q_max_Pa=float(q.max()),
                t_below_30km_s=float(tf - s.t[below[0]]) if len(below) else 0.0)


def with_land(res, land):
    """Add dist_to_land_km and nearest_land (kairos.iip.Land, nearest Natural Earth 1:50m vertex) to a fall() dict."""
    d, n = land.nearest(res["lat_gd_deg"], res["lon_deg"])
    return dict(res, dist_to_land_km=float(d[0]), nearest_land=str(n[0]))


def halves(r0_eci, v0_eci, t0_s, beta_kgm2, mis, dv_ms=DV_SEP_MS, wind=None, land=None):
    """fall() of both halves (+/- dv_ms along the orbit normal). Returns [res_plus, res_minus], each with key "half"
    ("+n" / "-n") and, if land is given, the distance to land."""
    out = []
    for name, dv in zip(("+n", "-n"), separation_dv(r0_eci, v0_eci, dv_ms)):
        res = fall(r0_eci, v0_eci + dv, t0_s, beta_kgm2, mis, wind=wind)
        if land is not None:
            res = with_land(res, land)
        out.append(dict(res, half=name))
    return out
