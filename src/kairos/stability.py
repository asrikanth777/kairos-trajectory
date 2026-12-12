"""Rigid-body pitch-plane stability and controllability (docs/stability_controllability_2026-12-11.md).

Tier A (static gimbal authority, D5 / GNC-008): gimbal budget = aero trim + engine-out thrust offset (kairos.trim, not
re-derived) + thrust misalignment (ASSUMED), against the 5.8 deg stage-1 limit.
Tier B (rigid-body short period, frozen coefficients): pitch inertia from the kairos.geometry station model, aero
moment derivative M_alpha, gimbal control derivative M_delta, static margin, time-to-double, a PD attitude loop with a
first-order gimbal actuator and a pure time delay, its gain / phase margins, and a time-domain wind + gust response.

Sign conventions: x measured aft from the nose [m] (kairos.geometry); M_alpha > 0 = destabilising (CP forward of the
CG); pitch-plane linear model (attitude-only short period, drift and aerodynamic damping M_q neglected):

    I theta'' = M_alpha * (theta + alpha_w) + M_delta * delta,     delta = -(Kp theta + Kd theta')  (delayed, lagged)

mu_alpha = M_alpha / I [1/s^2], mu_delta = M_delta / I [1/s^2]. Units SI, angles in rad unless the name says _deg.
Slosh and bending are excluded (Adi 2026-12-11); the liquid is a rigid slug in the inertia.
"""
from dataclasses import dataclass
from functools import lru_cache

import numpy as np

from kairos import geometry as geo
from kairos import trim

MIX = (3.6, 3.0)                     # engine O/F stage 1, 2 (as geometry.cg_stage1_burn)
MISALIGN_DEG = 0.25                  # thrust misalignment, ASSUMED (no source; status 2026-12-10 §3.5 proposal)
GIMBAL_LIMIT_S1_DEG = trim.GIMBAL_LIMIT_DEG          # 5.8 (team sim / layout limit)
GIMBAL_LIMIT_S2_DEG = 8.0                            # CDR config effective_config.json (possibly a Merlin Vac copy)
X_PIVOT_S1_M = trim.X_PIVOT_M                        # top of the 3.1 m stage-1 engine section, 59.47 m (assumed)
X_PIVOT_S2_M = float(geo.x_from_y(geo.S2_BASE_Y_M + geo.ENGINE_SECTION_M[1]))   # top of the S2 engine section (ASSUMED)


# -- mass properties -------------------------------------------------------------------------------------------------
@lru_cache(maxsize=None)
def _liquid_moments(tank, n=8001):
    """Cumulative (z, V, int A z, int A z^2, int A^2/(4 pi)) from the tank bottom [m, m^3, m^4, m^5, m^5]."""
    z = np.linspace(0.0, geo.tank_height_m(tank), n)
    A = geo._area(tank, z)
    ct = lambda f: np.r_[0.0, np.cumsum(0.5 * (f[1:] + f[:-1]) * np.diff(z))]
    return z, ct(A), ct(A * z), ct(A * z * z), ct(A * A / (4 * np.pi))


def liquid_slug(tank, m_kg, rho_kgm3):
    """(mass [kg], CG [m above the vehicle base], pitch inertia about its own CG [kg m^2]) of m_kg of settled liquid
    treated as a rigid slug (thin-disc slices: transverse own inertia r^2/4 per unit mass, r^2 = A/pi)."""
    if m_kg <= 0:
        return 0.0, 0.0, 0.0
    z, V, M1, M2, J = _liquid_moments(tank)
    Vq = m_kg / rho_kgm3
    h = np.interp(Vq, V, z)
    m1, m2, j = (np.interp(h, z, a) for a in (M1, M2, J))
    zc = m1 / Vq
    I_own = rho_kgm3 * (m2 - Vq * zc * zc + j)
    return m_kg, geo.tank_bottom_y_m(tank) + zc, I_own


def _thin_cyl(m, L):
    """Pitch inertia of a thin-walled cylinder of radius R_M and length L about its own centre [kg m^2]."""
    return m * (geo.R_M**2 / 2 + L**2 / 12)


def mass_items(veh, phase="S1", f=0.0, fairing_on=True, mr=MIX, rho=None):
    """List of (name, mass [kg], y [m above base], own pitch inertia [kg m^2]).
    phase "S1": stage-1 burn, f = fraction of stage-1 propellant used, stage 2 full, fairing on (as
    geometry.cg_stage1_burn). phase "S2": stage 2 alone, f = fraction of stage-2 propellant used.
    Dry stages: thin-walled cylinders over their body length centred at the CDR mid-body station (ASSUMED shape);
    payload a point mass (ASSUMED); PAF a ring; fairing a thin cylinder of its length at its shell centroid (approx.)."""
    from kairos.tanks import RHO
    rho = rho or RHO
    own = {"S1 dry": _thin_cyl(1.0, geo.S1_BODY_M), "S2 hardware": _thin_cyl(1.0, geo.S2_BODY_M),
           "PAF": geo.R_M**2 / 2, "payload": 0.0, "fairing": _thin_cyl(1.0, geo.FAIRING_LEN_M)}
    out = [(i.name, i.mass_kg, i.y_m, i.mass_kg * own[i.name])
           for i in geo.fixed_items(veh, fairing_on=fairing_on) if not (phase == "S2" and i.name == "S1 dry")]
    for st, frac, k in (("S1", f if phase == "S1" else None, 0), ("S2", f if phase == "S2" else 0.0, 1)):
        if frac is None:                 # stage 2 phase: no stage-1 liquid
            continue
        prop = (veh.s1 if st == "S1" else veh.s2).prop_kg * (1 - frac)
        fu, ox = prop / (1 + mr[k]), prop * mr[k] / (1 + mr[k])
        for tank, m in ((f"{st}_CH4", fu), (f"{st}_LOX", ox)):
            mm, y, I = liquid_slug(tank, m, rho[tank])
            if mm > 0:
                out.append((tank, mm, y, I))
    return out


def mass_props(items):
    """(mass [kg], x_cg [m from the nose], I_yy about the CG [kg m^2]) of mass_items."""
    m = sum(i[1] for i in items)
    y = sum(i[1] * i[2] for i in items) / m
    I = sum(i[3] + i[1] * (i[2] - y) ** 2 for i in items)
    return m, float(geo.x_from_y(y)), I


def mass_props_curve(veh, phase="S1", n=101, fairing_on=True):
    """(f, m, x_cg, I_yy) arrays on n points of propellant fraction used for the stage of `phase`."""
    f = np.linspace(0.0, 1.0, n)
    P = np.array([mass_props(mass_items(veh, phase, fi, fairing_on)) for fi in f])
    return f, P[:, 0], P[:, 1], P[:, 2]


# -- aero and control derivatives ------------------------------------------------------------------------------------
def m_alpha(q_Pa, s_ref_m2, x_cg_m, alpha_deg=0.0, x_cp=trim.X_CP_NOSE_M, x_body=trim.X_BODY_M,
            cn_nose=trim.CN_NOSE_PER_RAD, cn_body=trim.CN_BODY_PER_RAD2):
    """dM/dalpha [N m/rad] about the CG at trim alpha (local slope of trim.aero_moment; > 0 destabilising)."""
    a = np.radians(np.abs(alpha_deg))
    return q_Pa * s_ref_m2 * (cn_nose * (x_cg_m - x_cp) + 2 * cn_body * a * (x_cg_m - x_body))


def cn_alpha_eff(alpha_deg=0.0, cn_nose=trim.CN_NOSE_PER_RAD, cn_body=trim.CN_BODY_PER_RAD2):
    """Local normal-force slope [1/rad] at alpha (C_N = cn_nose a + cn_body a|a|)."""
    return cn_nose + 2 * cn_body * np.radians(np.abs(alpha_deg))


def x_cp_eff(alpha_deg=0.0, x_cp=trim.X_CP_NOSE_M, x_body=trim.X_BODY_M, cn_nose=trim.CN_NOSE_PER_RAD,
             cn_body=trim.CN_BODY_PER_RAD2):
    """Station [m from the nose] of the incremental normal force at alpha (slope-weighted CP)."""
    a = np.radians(np.abs(alpha_deg))
    return (cn_nose * x_cp + 2 * cn_body * a * x_body) / (cn_nose + 2 * cn_body * a)


def static_margin_cal(x_cg_m, x_cp_m, d_m=geo.D_M):
    """(x_cp - x_cg) / d [calibers]; > 0 stable (CP aft of the CG), < 0 unstable."""
    return (np.asarray(x_cp_m) - np.asarray(x_cg_m)) / d_m


def m_delta(T_N, x_cg_m, x_pivot_m=X_PIVOT_S1_M, delta0_deg=0.0):
    """Gimbal control derivative [N m/rad]: T (x_pivot - x_cg) cos(delta0)."""
    return T_N * (x_pivot_m - np.asarray(x_cg_m)) * np.cos(np.radians(delta0_deg))


def time_to_double_s(mu_alpha):
    """ln 2 / sqrt(mu_alpha) [s] for mu_alpha > 0 (aerodynamic divergence, uncontrolled); inf otherwise."""
    mu = np.asarray(mu_alpha, float)
    return np.where(mu > 0, np.log(2) / np.sqrt(np.where(mu > 0, mu, 1.0)), np.inf)


# -- Tier A: gimbal budget -------------------------------------------------------------------------------------------
def gimbal_budget(T_N, q_Pa, alpha_deg, x_cg_m, s_ref_m2, offset_m=0.0, misalign_deg=MISALIGN_DEG,
                  x_pivot=X_PIVOT_S1_M, limit_deg=GIMBAL_LIMIT_S1_DEG, **aero):
    """Gimbal budget [deg] (arrays broadcast). Components: aero trim and engine-out offset (each asin(M_i / (T L))),
    their combined trim (kairos.trim.gimbal_required_deg, worst case: they add), thrust misalignment (added linearly),
    total = trim + misalignment, margin = limit - total."""
    T, L = np.asarray(T_N, float), x_pivot - np.asarray(x_cg_m, float)
    asind = lambda s: np.degrees(np.arcsin(np.where(np.abs(s) <= 1, s, np.nan)))
    d_aero = asind(trim.aero_moment(q_Pa, alpha_deg, x_cg_m, s_ref_m2, **aero) / (T * L))
    d_off = asind(offset_m / L)
    d_trim = trim.gimbal_required_deg(T, q_Pa, alpha_deg, x_cg_m, s_ref_m2, offset_m, x_pivot=x_pivot, **aero)
    total = d_trim + misalign_deg
    return dict(aero_deg=d_aero, offset_deg=d_off * np.ones_like(d_aero), trim_deg=d_trim,
                misalign_deg=misalign_deg * np.ones_like(d_aero), total_deg=total, margin_deg=limit_deg - total)


def wind_superpose(H, wind_fn, sign=-1.0, gust_ms=0.0):
    """(q [Pa], alpha [deg]) of a stage-1 history H (stage1.fly keys v, gam [deg], q, h, alpha_deg) in the in-plane
    horizontal wind sign*wind_fn(h) [m/s, + = tailwind], holding H's attitude; the trajectory is NOT re-flown
    (quasi-static superposition; checked against kairos.maxqalpha.fly_wind in the script). Gust: + sign(alpha) atan(G/V)
    at every altitude (envelope convention of maxqalpha.peak with h_gust None)."""
    V, g = np.asarray(H["v"], float), np.radians(H["gam"])
    W = sign * np.asarray(wind_fn(H["h"]), float)
    vr, vt = V * np.sin(g), V * np.cos(g) - W
    V2 = np.hypot(vr, vt)
    al = np.asarray(H["alpha_deg"], float) + np.degrees(g - np.arctan2(vr, vt))
    q = np.where(V > 1e-6, H["q"] * (V2 / np.maximum(V, 1e-6)) ** 2, 0.0)
    if gust_ms:
        al = al + np.sign(al) * np.degrees(np.arctan2(gust_ms, np.maximum(V2, 1e-6)))
    return q, al


# -- Tier B: PD attitude loop ----------------------------------------------------------------------------------------
@dataclass(frozen=True)
class Loop:
    """Attitude-loop design rule and hardware model (all ASSUMED, no TVC / avionics data):
    closed-loop rigid-body poles at omega_n = max(k_lambda * lambda, wn_min), damping zeta (lambda = sqrt(mu_alpha));
    gimbal actuator first order, bandwidth actuator_bw_rad_s; pure delay delay_s (computation + half a sample)."""
    zeta: float = 0.7
    k_lambda: float = 3.0
    wn_min_rad_s: float = 2 * np.pi * 0.25
    actuator_bw_rad_s: float = 2 * np.pi * 5.0
    delay_s: float = 0.02


def design_wn(mu_alpha, loop=Loop()):
    return np.maximum(loop.k_lambda * np.sqrt(np.maximum(mu_alpha, 0.0)), loop.wn_min_rad_s)


def pd_gains(mu_alpha, mu_delta, wn, zeta):
    """(Kp [rad/rad], Kd [rad s/rad]) placing the lag-free loop's poles at s^2 + 2 zeta wn s + wn^2:
    characteristic s^2 + mu_delta Kd s + (mu_delta Kp - mu_alpha)."""
    return (wn**2 + mu_alpha) / mu_delta, 2 * zeta * wn / mu_delta


def open_loop(w, mu_alpha, mu_delta, Kp, Kd, wa=np.inf, tau=0.0):
    """L(jw) of the loop broken at the gimbal command: mu_delta (Kp + Kd s) A(s) e^{-s tau} / (s^2 - mu_alpha)."""
    s = 1j * np.asarray(w, float)
    A = 1.0 if np.isinf(wa) else wa / (s + wa)
    return mu_delta * (Kp + Kd * s) * A * np.exp(-s * tau) / (s * s - mu_alpha)


def _mag_phase(w, mu_alpha, mu_delta, Kp, Kd, wa, tau):
    """|L| and continuous phase [rad] of open_loop (mu_alpha >= 0: plant phase -pi for all w > 0)."""
    act = 1.0 if np.isinf(wa) else 1.0 / np.sqrt(1 + (w / wa) ** 2)
    mag = mu_delta * np.hypot(Kp, Kd * w) * act / np.abs(w * w + mu_alpha)
    ph = np.arctan2(Kd * w, Kp) - (0.0 if np.isinf(wa) else np.arctan(w / wa)) - w * tau - np.pi
    return mag, ph


def margins(mu_alpha, mu_delta, Kp, Kd, wa=np.inf, tau=0.0, w=None):
    """Classical margins of open_loop (requires mu_alpha >= 0, i.e. CP not aft of the CG).
    Returns dict: pm_deg (smallest phase margin over gain crossovers), wc_rad_s (that crossover), gm_low_dB (factor by
    which the loop gain may DROP before the aerodynamically unstable plant diverges: 20 log10(Kp mu_delta / mu_alpha);
    inf if mu_alpha = 0), gm_high_dB (factor by which it may RISE, at the -180 deg phase crossover w180_rad_s)."""
    if mu_alpha < -1e-12:
        raise ValueError("margins(): aerodynamically stable plant (mu_alpha < 0) not handled")
    w = np.logspace(-3, 3, 60001) if w is None else w
    mag, ph = _mag_phase(w, mu_alpha, mu_delta, Kp, Kd, wa, tau)
    crit = []                                              # (w, critical gain factor 1/|L|) at phase = -pi - 2 pi n
    for n in range(0, 6):
        g = ph + np.pi + 2 * np.pi * n
        k = np.flatnonzero(np.sign(g[1:]) != np.sign(g[:-1]))
        for i in k:
            wi = w[i] - g[i] * (w[i + 1] - w[i]) / (g[i + 1] - g[i])
            mi, _ = _mag_phase(np.array([wi]), mu_alpha, mu_delta, Kp, Kd, wa, tau)
            crit.append((float(wi), 1.0 / float(mi[0])))
    hi = [c for c in crit if c[1] > 1.0]
    w180, k_hi = min(hi, key=lambda c: c[1]) if hi else (np.nan, np.inf)
    gm_low = np.inf if mu_alpha <= 0 else 20 * np.log10(Kp * mu_delta / mu_alpha)
    lo = [c[1] for c in crit if c[1] < 1.0]                 # interior low-gain crossings, if any, tighten gm_low
    if lo:
        gm_low = min(gm_low, -20 * np.log10(max(lo)))
    lm = np.log(mag)
    k = np.flatnonzero(np.sign(lm[1:]) != np.sign(lm[:-1]))
    pms, wcs = [], []
    for i in k:
        wi = w[i] - lm[i] * (w[i + 1] - w[i]) / (lm[i + 1] - lm[i])
        _, pi_ = _mag_phase(np.array([wi]), mu_alpha, mu_delta, Kp, Kd, wa, tau)
        pms.append(np.degrees(pi_[0] + np.pi)); wcs.append(wi)
    j = int(np.argmin(pms)) if pms else None
    return dict(pm_deg=float(pms[j]) if pms else np.nan, wc_rad_s=float(wcs[j]) if pms else np.nan,
                gm_low_dB=float(gm_low), gm_high_dB=float(20 * np.log10(k_hi)), w180_rad_s=float(w180))


def closed_loop_poles(mu_alpha, mu_delta, Kp, Kd, wa=np.inf, tau=0.0, gain=1.0):
    """Closed-loop poles with the delay as a 2nd-order Pade approximant (check of margins())."""
    mu_alpha, mu_delta, Kp, Kd, wa, tau, gain = (float(x) for x in (mu_alpha, mu_delta, Kp, Kd, wa, tau, gain))
    mul = np.polymul
    P = [1.0, 0.0, -mu_alpha]
    N, D = ([tau**2 / 12, -tau / 2, 1.0], [tau**2 / 12, tau / 2, 1.0]) if tau > 0 else ([1.0], [1.0])
    A_n, A_d = ([1.0], [1.0]) if np.isinf(wa) else ([wa], [1.0, wa])
    char = np.polyadd(mul(mul(P, A_d), D), mul(mul([gain * mu_delta * Kd, gain * mu_delta * Kp], A_n), N))
    return np.roots(char)


def simulate(t, a1, a2, mu_delta, Kp, Kd, alpha_w_deg, wa=np.inf, tau=0.0):
    """Time response of the attitude loop on a uniform grid t [s] with time-varying (array) coefficients:
    theta'' = a1 alpha + a2 alpha|alpha| + mu_delta delta, alpha = theta + alpha_w (rad); a1 = q S cn_nose (x_cg-x_cp)/I,
    a2 = q S cn_body (x_cg - x_body)/I (nonlinear aero moment as trim.aero_moment, signed). Control
    delta_c(t) = -(Kp theta + Kd theta')(t - tau); actuator delta' = wa (delta_c - delta) (instant if wa = inf).
    No position or rate limit (peaks are outputs). Semi-implicit Euler. Returns dict of arrays (deg, deg/s)."""
    t = np.asarray(t, float)
    dt = t[1] - t[0]
    n, nd = len(t), int(round(tau / dt))
    aw = np.radians(alpha_w_deg) * np.ones(n)
    a1, a2, mud, Kp, Kd = (np.broadcast_to(np.asarray(x, float), (n,)) for x in (a1, a2, mu_delta, Kp, Kd))
    th, om, de = np.zeros(n), np.zeros(n), np.zeros(n)
    cmd = np.zeros(n)
    for i in range(n - 1):
        cmd[i] = -(Kp[i] * th[i] + Kd[i] * om[i])
        dc = cmd[i - nd] if i >= nd else 0.0
        de[i + 1] = dc if np.isinf(wa) else de[i] + dt * wa * (dc - de[i])
        al = th[i] + aw[i]
        om[i + 1] = om[i] + dt * (a1[i] * al + a2[i] * al * abs(al) + mud[i] * de[i + 1])
        th[i + 1] = th[i] + dt * om[i + 1]
    return dict(t=t, theta_deg=np.degrees(th), delta_deg=np.degrees(de), alpha_deg=np.degrees(th + aw),
                delta_rate_deg_s=np.degrees(np.gradient(de, dt)))
