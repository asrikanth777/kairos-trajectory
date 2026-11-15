"""Stage-1 gimbal trim: deflection needed to hold moment balance about the CG, nominal and with one engine out.

Moment balance about the CG (pitch plane, worst case: engine-out offset and aero moment add):

    T * L * sin(delta) = T * e + q * S * [C_N,nose(alpha) * (x_cg - x_cp,nose) + C_N,body(alpha) * (x_cg - x_body)]

x measured aft from the nose [m]. L = x_pivot - x_cg (gimbal arm), e = thrust-centroid offset: 0 nominal, r/2 with one
of three engines on a ring of radius r out (the two survivors' centroid sits r cos 60 deg off the axis).
Normal-force model as kairos.engine_out_steer.cn_estimate: C_N = 2 alpha (nose, at the cone CP) + 13 alpha |alpha|
(body crossflow, centroid ~35 m from the nose), alpha in rad, estimate +/-30 %.

Inputs (docs/engine_out_status_2026-11-08.md, docs/figures/engine_layout.png, vehicle_layout.png): stack 65.13 m;
CP 3.06 m (subsonic cone); CG 38.89 m at ignition -> 22.65 m at burnout, linear in stage-1 propellant used (assumed);
gimbal pivot ~3 m above the base (read off the plot; to confirm); ring radius ~1.17 m. Gimbal limit 5.8 deg (team sim and
layout limit), 15 deg engine capability.
"""
import numpy as np

STACK_M = 65.13
X_CP_NOSE_M = 3.06
X_BODY_M = 35.0
X_CG_IGN_M, X_CG_BO_M = 38.89, 22.65
X_PIVOT_M = STACK_M - 3.0
RING_R_M = 1.17
CN_NOSE_PER_RAD, CN_BODY_PER_RAD2 = 2.0, 13.0
GIMBAL_LIMIT_DEG, GIMBAL_CAPABILITY_DEG = 5.8, 15.0


def x_cg(m_kg, m0_kg, m_bo_kg, x_ign=X_CG_IGN_M, x_bo=X_CG_BO_M):
    """CG station [m from nose], linear in propellant used between ignition mass m0 and burnout mass m_bo."""
    f = np.clip((m0_kg - np.asarray(m_kg, float)) / (m0_kg - m_bo_kg), 0.0, 1.0)
    return x_ign + f * (x_bo - x_ign)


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
