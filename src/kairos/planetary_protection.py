"""Stage-2 planetary protection, first-encounter B-plane mapping (option B, decided 2026-11-28).

Method source: NASA Planetary Protection Handbook, NASA/SP-20240016475 (2024), Appendix 5 (pp. 112-115): the upper
stage must have P(Mars impact) < 1e-4 within 50 years; the injection covariance is mapped to closest approach and
projected into the Mars B-plane. This module does the linear first-encounter mapping only; the 50-year term (resonant
returns, later flybys) is NOT modelled here.

Steps (docs to come with the study):
  1. nominal(): heliocentric states for one launch day - Earth at departure, Lambert v1/v2, Mars at arrival, v-infinity.
  2. kepler(): two-body propagation, universal variables (Curtis, Orbital Mechanics for Engineering Students,
     Alg. 3.3 universal anomaly + Alg. 3.4 f and g). Checked against the Lambert solution (closure).
  3. bplane_frame(): S along the arrival v-infinity, T = S x k / |S x k|, R = S x T.
  4. sensitivity(): K = dB/dv1 [km per m/s] by central finite differences on the departure velocity.
  Plus b_capture(): effective impact radius with gravitational focusing, b = R sqrt(1 + 2 mu / (R vinf^2)).

Assumptions (state these when quoting results):
  * Sun-only two-body heliocentric conic after departure (as in the porkchop / LaunchPeriod), departing from Earth's
    centre at the launch instant (ascent + coast to TMI, ~25 min, not modelled). Mars gravity enters only through b.
  * Type I arrival given (tof_d from results/AE443_LaunchPeriod_daily.csv).
  * Linear mapping; the perturbation is applied to the heliocentric departure velocity, i.e. to v-infinity at departure,
    not to the TMI burn itself (see tmi_to_vinf_factor()).
  * B is the position offset at the NOMINAL arrival time projected onto the plane normal to S; the along-S (timing)
    component is dropped. The nominal Lambert arc aims at Mars's centre, so nominal B = 0.
  * Frame: ICRF equatorial (DE440s). k defaults to the ecliptic pole (IAU 2006 obliquity at J2000, 84381.406");
    |B| and impact probability do not depend on this choice, only the T/R split does.
Units: km, km/s, s internally; K reported in km per (m/s).
"""
import datetime as dtm

import numpy as np

from kairos.constants import EARTH, MU_MARS_KM3S2, R_MARS_KM
from kairos.lambert import lambert, stumpff_C, stumpff_S
from kairos.transfer import DAY, MU_SUN, jd_utc, state

OBLIQUITY_J2000_DEG = 84381.406 / 3600.0      # IAU 2006 mean obliquity at J2000 [deg]
POLES = {
    "icrf": np.array([0.0, 0.0, 1.0]),
    "ecliptic": np.array([0.0, -np.sin(np.radians(OBLIQUITY_J2000_DEG)), np.cos(np.radians(OBLIQUITY_J2000_DEG))]),
}


# ---- step 1 ---------------------------------------------------------------------------------------------------------
def nominal(launch_utc, tof_d):
    """Heliocentric nominal for a launch at launch_utc (naive datetime, UTC) and TOF tof_d [days].

    Returns dict: jd_dep, jd_arr (TDB), rE, vE, v1 (departure), rM, vM, v2 (arrival), vinf_dep, vinf_arr [km, km/s].
    Same epochs and calls as kairos.launch_period.solution (traj(jd_utc(t_l), tof)).
    """
    jd_dep = jd_utc(launch_utc)
    jd_arr = jd_dep + tof_d
    rE, vE = state("earth", jd_dep)
    rM, vM = state("mars", jd_arr)
    v1, v2 = lambert(rE, rM, tof_d * DAY, MU_SUN)
    return dict(jd_dep=jd_dep, jd_arr=jd_arr, tof_s=tof_d * DAY, rE=rE, vE=vE, v1=v1, rM=rM, vM=vM, v2=v2,
                vinf_dep=v1 - vE, vinf_arr=v2 - vM)


# ---- step 2 ---------------------------------------------------------------------------------------------------------
def kepler(r0, v0, dt, mu, tol=1e-12, itmax=100):
    """Propagate (r0, v0) by dt [s] on a two-body conic -> (r, v). Curtis Alg. 3.3 (Newton on the universal anomaly
    chi) and Alg. 3.4 (Lagrange f, g, fdot, gdot). Units: km, km/s, km^3/s^2."""
    r0 = np.asarray(r0, float); v0 = np.asarray(v0, float)
    r0n, vr0 = np.linalg.norm(r0), np.dot(r0, v0) / np.linalg.norm(r0)
    alpha = 2.0 / r0n - np.dot(v0, v0) / mu            # 1/a [1/km]
    smu = np.sqrt(mu)
    chi = smu * abs(alpha) * dt                         # Curtis's starting guess
    for _ in range(itmax):
        z = alpha * chi**2
        C, S = stumpff_C(z), stumpff_S(z)
        F = r0n * vr0 / smu * chi**2 * C + (1 - alpha * r0n) * chi**3 * S + r0n * chi - smu * dt
        dF = r0n * vr0 / smu * chi * (1 - alpha * chi**2 * S) + (1 - alpha * r0n) * chi**2 * C + r0n
        step = F / dF
        chi -= step
        if abs(step) < tol * max(1.0, abs(chi)):
            break
    else:
        raise RuntimeError("kepler: universal anomaly did not converge")
    z = alpha * chi**2
    C, S = stumpff_C(z), stumpff_S(z)
    f = 1 - chi**2 / r0n * C
    g = dt - chi**3 / smu * S
    r = f * r0 + g * v0
    rn = np.linalg.norm(r)
    fdot = smu / (rn * r0n) * (alpha * chi**3 * S - chi)
    gdot = 1 - chi**2 / rn * C
    return r, fdot * r0 + gdot * v0


def closure_km(nom):
    """|kepler(rE, v1, TOF) - rM| [km]: checks the propagator and the Lambert solution together."""
    r, _ = kepler(nom["rE"], nom["v1"], nom["tof_s"], MU_SUN)
    return float(np.linalg.norm(r - nom["rM"]))


# ---- step 3 ---------------------------------------------------------------------------------------------------------
def bplane_frame(vinf_arr, pole="ecliptic"):
    """B-plane unit vectors (S, T, R): S along the incoming v-infinity, T = S x k normalised, R = S x T."""
    k = POLES[pole] if isinstance(pole, str) else np.asarray(pole, float)
    S = vinf_arr / np.linalg.norm(vinf_arr)
    T = np.cross(S, k); T /= np.linalg.norm(T)
    return S, T, np.cross(S, T)


def b_capture(vinf_kms, mu=MU_MARS_KM3S2, r_km=R_MARS_KM):
    """Impact radius in the B-plane [km]: b = R sqrt(1 + 2 mu / (R vinf^2)) (hyperbolic periapsis = R)."""
    return r_km * np.sqrt(1.0 + 2.0 * mu / (r_km * vinf_kms**2))


# ---- step 4 ---------------------------------------------------------------------------------------------------------
def bplane_point(nom, dv1_kms, frame):
    """(B.T, B.R) [km] of an arc leaving Earth with v1 + dv1, evaluated at the nominal arrival time."""
    r, _ = kepler(nom["rE"], nom["v1"] + dv1_kms, nom["tof_s"], MU_SUN)
    d = r - nom["rM"]
    _, T, R = frame
    return np.array([d @ T, d @ R])


def sensitivity(nom, eps_ms=1.0, pole="ecliptic"):
    """K = dB/dv1, 2x3 [km per m/s], central differences with step eps_ms [m/s] on each ICRF axis."""
    frame = bplane_frame(nom["vinf_arr"], pole)
    eps = eps_ms / 1e3
    K = np.empty((2, 3))
    for j in range(3):
        e = np.zeros(3); e[j] = eps
        K[:, j] = (bplane_point(nom, e, frame) - bplane_point(nom, -e, frame)) / (2 * eps_ms)
    return K


def tmi_to_vinf_factor(c3_km2s2, h_park_km=250.0, mu_e=EARTH.mu / 1e9, r_e=EARTH.r_m / 1e3):
    """d|vinf| / d|v_p| = v_p / vinf for an along-track error at perigee (from vinf^2 = v_p^2 - 2 mu / r_p).
    Impulsive-burn approximation; off-axis TMI errors do not map with this factor."""
    vinf = np.sqrt(c3_km2s2)
    vp = np.sqrt(c3_km2s2 + 2 * mu_e / (r_e + h_park_km))
    return vp / vinf


def day_summary(launch_utc, tof_d, pole="ecliptic", eps_ms=1.0):
    """Everything for one launch day: closure, v-infinity, b, K and its singular values."""
    nom = nominal(launch_utc, tof_d)
    K = sensitivity(nom, eps_ms, pole)
    sv = np.linalg.svd(K, compute_uv=False)
    vinf = float(np.linalg.norm(nom["vinf_arr"]))
    b = float(b_capture(vinf))
    c3 = float(nom["vinf_dep"] @ nom["vinf_dep"])
    return dict(closure_km=closure_km(nom), C3_km2s2=c3, vinf_arr_kms=vinf, b_km=b, K_km_per_ms=K,
                sv_max_km_per_ms=float(sv[0]), sv_min_km_per_ms=float(sv[1]),
                dv_for_one_b_ms=b / float(sv[0]), tmi_factor=float(tmi_to_vinf_factor(c3)), nom=nom)


def launch_datetime(date_str, launch_utc_str):
    """Daily-CSV date + launch_UTC strings -> naive UTC datetime."""
    return dtm.datetime.fromisoformat(f"{date_str}T{launch_utc_str}")


# =====================================================================================================================
# Option B, part 2: first-encounter impact probability, bias, CCAM / blowdown, event tree, resonance flag.
#
# Further assumptions (on top of the module docstring):
#  * Injection error: zero-mean Gaussian, ISOTROPIC in heliocentric departure velocity (= departure v-infinity),
#    sigma_ms per axis [m/s]. TMI accuracy is open (TMI-003), so sigma is swept, not known. The stage and the
#    spacecraft share this error (same TMI).
#  * Bias: a deliberate injection offset dv_bias (in the same departure-velocity space); the spacecraft removes it
#    later (its TCM-1, the customer's cost; approximated as the departure-velocity norm |dv_bias|), the stage keeps it.
#    For a target B-plane bias mu_B the minimum-norm dv_bias = pinv(K) mu_B.
#  * CCAM and blowdown: impulsive, at separation (taken as at departure, same K), along the direction that grows the
#    miss fastest along the bias direction; execution errors ignored (they add to the covariance).
#  * Linear mapping. Past the Mars sphere of influence (~577,000 km) "impact" is not credible anyway; the linear
#    numbers there are only an indication.
# =====================================================================================================================
from scipy import integrate, optimize
from scipy.special import ndtr


def _band(lo, hi):
    """P(lo < Z < hi) for standard normal Z, without cancellation in the tails."""
    if lo > 0:
        return ndtr(-lo) - ndtr(-hi)
    if hi < 0:
        return ndtr(hi) - ndtr(lo)
    return ndtr(hi) - ndtr(lo)


def p_disk(mu_B, P_B, b_km):
    """P(|B| < b) for B ~ N(mu_B, P_B) in the 2-D B-plane [km, km^2].

    Rotate into the covariance principal axes; integrate the x-marginal over the chord, inner y integral analytic:
    P = int_{-b}^{b} N(x; mx, sx) [Phi((h - my)/sy) - Phi((-h - my)/sy)] dx,  h = sqrt(b^2 - x^2).
    """
    w, V = np.linalg.eigh(P_B)
    sx, sy = np.sqrt(np.maximum(w, 1e-300))
    mx, my = V.T @ np.asarray(mu_B, float)

    def f(x):
        h = np.sqrt(max(b_km**2 - x**2, 0.0))
        gx = np.exp(-0.5 * ((x - mx) / sx)**2) / (sx * np.sqrt(2 * np.pi))
        return gx * _band((-h - my) / sy, (h - my) / sy)

    pts = [p for p in (mx, mx - 3 * sx, mx + 3 * sx) if -b_km < p < b_km]
    val, _ = integrate.quad(f, -b_km, b_km, points=pts or None, limit=200, epsabs=1e-12, epsrel=1e-6)
    return float(val)


def cov_B(K, sigma_ms):
    """B-plane covariance [km^2] for an isotropic departure-velocity error sigma_ms [m/s] per axis."""
    return sigma_ms**2 * (K @ K.T)


def bias_needed(K, sigma_ms, b_km, p_target=1e-4, n_dir=72):
    """Smallest injection bias that brings the passive (no CCAM) first-encounter P(impact) down to p_target.

    Scans the B-plane bias direction phi (angle from T toward R); for each, solves |mu_B| for P = p_target and
    costs it as |pinv(K) mu_B| [m/s]. Returns the cheapest: phi_deg, bias_km, dv_bias_ms, P0 (unbiased P).
    """
    PB = cov_B(K, sigma_ms)
    Kp = np.linalg.pinv(K)
    p0 = p_disk([0.0, 0.0], PB, b_km)
    if p0 <= p_target:
        return dict(phi_deg=np.nan, bias_km=0.0, dv_bias_ms=0.0, P0=p0)
    best = None
    for phi in np.linspace(0, np.pi, n_dir, endpoint=False):     # +u and -u are symmetric
        u = np.array([np.cos(phi), np.sin(phi)])
        g = lambda d: np.log(max(p_disk(d * u, PB, b_km), 1e-300)) - np.log(p_target)
        hi = b_km
        while g(hi) > 0:
            hi *= 2.0
        d = optimize.brentq(g, 0.0 if g(0.0) > 0 else hi / 2, hi, xtol=1e-3, rtol=1e-8)
        dv = d * np.linalg.norm(Kp @ u)
        if best is None or dv < best["dv_bias_ms"]:
            best = dict(phi_deg=float(np.degrees(phi)), bias_km=float(d), dv_bias_ms=float(dv), P0=p0)
    return best


def best_push(K, u):
    """Unit departure-velocity direction that moves B fastest along B-plane unit vector u, and the gain
    [km per m/s] = |K^T u|. Used for CCAM and blowdown."""
    g = K.T @ u
    return g / np.linalg.norm(g), float(np.linalg.norm(g))


def event_tree(p0, rel):
    """Handbook App. 5 Eq. 3, first-encounter terms only (P(I50) not modelled).

    p0: dict of first-encounter P(impact) for branches "sep_fail", "ccam_fail", "blow_fail", "nominal".
    rel: dict of success probabilities "s", "c", "b". Returns (total, dict of the four weighted terms).
    """
    s, c, b = rel["s"], rel["c"], rel["b"]
    terms = {"sep_fail": (1 - s) * p0["sep_fail"],
             "ccam_fail": s * (1 - c) * p0["ccam_fail"],
             "blow_fail": s * c * (1 - b) * p0["blow_fail"],
             "nominal": s * c * b * p0["nominal"]}
    return sum(terms.values()), terms


# ---- resonance flag (stand-in for the 50-year term) -----------------------------------------------------------------
def flyby_out(vinf_in, B_vec, mu=MU_MARS_KM3S2):
    """Outgoing v-infinity after a Mars flyby with B-plane vector B_vec [km, 3-D, normal to vinf_in] (patched conic).
    Turn angle delta: sin(delta/2) = 1 / (1 + r_p vinf^2 / mu), bent toward the planet (toward -B)."""
    v = np.linalg.norm(vinf_in)
    Bn = np.linalg.norm(B_vec)
    if Bn == 0:
        return vinf_in.copy(), 0.0
    rp = mu / v**2 * (np.sqrt(1 + (Bn * v**2 / mu)**2) - 1)
    delta = 2 * np.arcsin(1 / (1 + rp * v**2 / mu))
    S, Bh = vinf_in / v, B_vec / Bn
    return v * (np.cos(delta) * S - np.sin(delta) * Bh), float(delta)


def period_s(r, v, mu=MU_SUN):
    a = 1 / (2 / np.linalg.norm(r) - v @ v / mu)
    return 2 * np.pi * np.sqrt(a**3 / mu) if a > 0 else np.inf


def nearest_ratio(x, qmax=8):
    """Closest p/q to x with q <= qmax -> (p, q, relative distance)."""
    best = None
    for q in range(1, qmax + 1):
        p = max(1, round(x * q))
        d = abs(x - p / q) / (p / q)
        if best is None or d < best[2]:
            best = (p, q, d)
    return best


def resonance(nom, B_TR_km, pole="ecliptic", qmax=8):
    """Stage heliocentric period after the first Mars encounter vs Mars's period.
    Returns dict: P_stage/P_mars, nearest p:q (q <= qmax), its relative distance, flyby turn angle [deg]."""
    S, T, R = bplane_frame(nom["vinf_arr"], pole)
    vout, delta = flyby_out(nom["vinf_arr"], B_TR_km[0] * T + B_TR_km[1] * R)
    ratio = period_s(nom["rM"], nom["vM"] + vout) / period_s(nom["rM"], nom["vM"])
    p, q, d = nearest_ratio(ratio, qmax)
    return dict(period_ratio=float(ratio), res_p=p, res_q=q, res_dist=float(d), turn_deg=float(np.degrees(delta)))


def tree_p(K, sigma_ms, b_km, mu_bias, u, dv_ccam_ms=0.0, dv_blow_ms=0.0, rel=None, sep_fail_p=None):
    """Event-tree first-encounter P(impact) for a B-plane bias mu_bias [km, 2-vector] along unit u.

    Branch means: separation fail and CCAM fail -> bias only (sep fail: the stack stays on the biased path unless
    sep_fail_p is given, e.g. 1.0 for the conservative case); blowdown fail -> bias + CCAM; nominal -> bias + CCAM +
    blowdown. CCAM and blowdown pushes along best_push(K, u). rel=None means a passive stage (bias only).
    """
    PB = cov_B(K, sigma_ms)
    p_b = p_disk(mu_bias, PB, b_km)
    if rel is None:
        return p_b, {"passive": p_b}
    _, gain = best_push(K, u)
    p_c = p_disk(mu_bias + gain * dv_ccam_ms * u, PB, b_km)
    p_n = p_disk(mu_bias + gain * (dv_ccam_ms + dv_blow_ms) * u, PB, b_km)
    p0 = {"sep_fail": p_b if sep_fail_p is None else sep_fail_p, "ccam_fail": p_b, "blow_fail": p_c, "nominal": p_n}
    return event_tree(p0, rel)


def bias_for_tree(K, sigma_ms, b_km, p_target=1e-4, n_dir=36, **tree_kw):
    """Cheapest injection bias (spacecraft-removal cost |pinv(K) mu|, m/s) that brings tree_p() to p_target.
    Scans the bias direction over [0, pi) in the B-plane. Returns dict with phi_deg, bias_km, dv_bias_ms, P_total,
    the branch terms, and P_unbiased; dv_bias_ms = inf if the target cannot be met (e.g. sep_fail_p = 1)."""
    Kp = np.linalg.pinv(K)
    best = None
    for phi in np.linspace(0, np.pi, n_dir, endpoint=False):
        u = np.array([np.cos(phi), np.sin(phi)])
        g = lambda d: np.log(max(tree_p(K, sigma_ms, b_km, d * u, u, **tree_kw)[0], 1e-300)) - np.log(p_target)
        if g(0.0) <= 0:
            d = 0.0
        else:
            hi, ok = b_km, True
            while g(hi) > 0:
                hi *= 2.0
                if hi > 1e9:          # floor set by a branch that bias cannot reach (sep_fail_p)
                    ok = False
                    break
            if not ok:
                continue
            d = optimize.brentq(g, 0.0, hi, xtol=1e-2, rtol=1e-6)
        dv = d * np.linalg.norm(Kp @ u)
        if best is None or dv < best["dv_bias_ms"]:
            tot, terms = tree_p(K, sigma_ms, b_km, d * u, u, **tree_kw)
            best = dict(phi_deg=float(np.degrees(phi)), bias_km=float(d), dv_bias_ms=float(dv), P_total=tot,
                        **{f"P_{k}": v for k, v in terms.items()})
    if best is None:
        best = dict(phi_deg=np.nan, bias_km=np.inf, dv_bias_ms=np.inf, P_total=np.nan)
    best["P_unbiased"] = tree_p(K, sigma_ms, b_km, np.zeros(2), np.array([1.0, 0.0]), **tree_kw)[0]
    return best
