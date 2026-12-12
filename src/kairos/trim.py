"""Stage-1 gimbal trim: deflection needed to hold moment balance about the CG, nominal and with one engine out.

Moment balance about the CG (pitch plane, worst case: engine-out offset and aero moment add):

    T * L * sin(delta) = T * e + q * S * [C_N,nose(alpha) * (x_cg - x_cp,nose) + C_N,body(alpha) * (x_cg - x_body)]

x measured aft from the nose [m]. L = x_pivot - x_cg (gimbal arm), e = thrust-centroid offset: 0 nominal, r/2 with one
of three engines on a ring of radius r out (the two survivors' centroid sits r cos 60 deg off the axis).
Normal-force model as kairos.engine_out_steer.cn_estimate: C_N = 2 alpha (nose, at the cone CP) + 13 alpha |alpha|
(body crossflow, centroid at mid-cylinder, X_BODY_M), alpha in rad, estimate +/-30 %.

Inputs: kairos.geometry (CDR sizing run 2026-12-10, final; 2026-12-09 preliminary until then): stack 62.566 m; CP
3.057 m (subsonic cone, 2/3 nose length); body-crossflow centroid at mid-cylinder (33.58 m); ring radius 1.166 m
(engine_locations.json); gimbal pivot at the top of the 3.1 m stage-1 engine section, 62.566 - 3.1 = 59.47 m from the
nose (assumed: pivot station not given by the CDR run; docstring said 61.10 m / 34.39 m, the 64.20 m-stack values of
the 12-09 run, corrected 2026-12-11; the code has always computed them from kairos.geometry). CG from kairos.geometry.cg_curve: the budget vehicle's masses at the
CDR component stations, settled liquid in the CDR tanks, as a function of stage-1 propellant used (no longer linear;
until 2026-12-09: 65.13 m stack, CG 38.89 -> 22.65 m linear, pivot 62.13 m, ring 1.17 m, Charlie-era layout figure).
Gimbal limit 5.8 deg (team sim and layout limit), 15 deg engine capability.
"""
import numpy as np

from kairos import geometry as _geo

STACK_M = _geo.STACK_M
X_CP_NOSE_M = _geo.X_CP_NOSE_M
X_BODY_M = _geo.X_BODY_M
X_PIVOT_M = STACK_M - _geo.ENGINE_SECTION_M[0]
RING_R_M = _geo.RING_R_M
_F_CG, _X_CG = _geo.cg_curve()                     # baseline vehicle
X_CG_IGN_M, X_CG_BO_M = float(_X_CG[0]), float(_X_CG[-1])
CN_NOSE_PER_RAD, CN_BODY_PER_RAD2 = 2.0, 13.0
GIMBAL_LIMIT_DEG, GIMBAL_CAPABILITY_DEG = 5.8, 15.0


def x_cg(m_kg, m0_kg, m_bo_kg, curve=None):
    """CG station [m from nose] at stage-1 mass m_kg between ignition mass m0 and burnout mass m_bo: the fraction of
    stage-1 propellant used, looked up in curve (f, x_cg) (default: geometry.cg_curve() of the baseline vehicle)."""
    f_c, x_c = curve if curve is not None else (_F_CG, _X_CG)
    f = np.clip((m0_kg - np.asarray(m_kg, float)) / (m0_kg - m_bo_kg), 0.0, 1.0)
    return np.interp(f, f_c, x_c)


def aero_moment(q_Pa, alpha_deg, xcg_m, s_ref_m2, x_cp=X_CP_NOSE_M, x_body=X_BODY_M,
                cn_nose=CN_NOSE_PER_RAD, cn_body=CN_BODY_PER_RAD2):
    """Aerodynamic pitching moment magnitude about the CG [N m], positive = destabilising (nose-up for +alpha)."""
    a = np.radians(np.abs(alpha_deg))
    return q_Pa * s_ref_m2 * (cn_nose * a * (xcg_m - x_cp) + cn_body * a * a * (xcg_m - x_body))


def gimbal_required_deg(T_N, q_Pa, alpha_deg, xcg_m, s_ref_m2, offset_m=0.0, x_pivot=X_PIVOT_M, **aero):
    """Gimbal deflection [deg] to trim offset thrust + aero moment (worst case: they add). NaN if not trimmable (> 90)."""
    M = T_N * offset_m + aero_moment(q_Pa, alpha_deg, xcg_m, s_ref_m2, **aero)
    s = M / (T_N * (x_pivot - xcg_m))
    return np.degrees(np.arcsin(np.where(np.abs(s) <= 1, s, np.nan)))


def qalpha_allowable_kPa_deg(T_N, xcg_m, s_ref_m2, offset_m=0.0, limit_deg=GIMBAL_LIMIT_DEG, x_pivot=X_PIVOT_M,
                             x_cp=X_CP_NOSE_M, cn_nose=CN_NOSE_PER_RAD):
    """q*alpha [kPa deg] the gimbal can trim at limit_deg, nose term only (linear; the body term is small at alpha < 10
    deg and changes sign as the CG moves forward past 35 m)."""
    M_avail = T_N * ((x_pivot - xcg_m) * np.sin(np.radians(limit_deg)) - offset_m)
    qa_rad = M_avail / (s_ref_m2 * cn_nose * (xcg_m - x_cp))
    return np.degrees(qa_rad) / 1e3
