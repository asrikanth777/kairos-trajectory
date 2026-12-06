"""Stage-2 planetary protection: the 50-year term (2026-12-03, decided by Adi: 5 days x 1,000 samples, SRP on).

Method source: NASA Planetary Protection Handbook, NASA/SP-20240016475 (2024), App. 5 (pp. 112-115): propagate the
upper stage's injection dispersion for 50 years and count Mars impacts. The first encounter is the linear B-plane
model in kairos.planetary_protection; this module adds the later encounters (resonant returns, later flybys).

Dynamics (heliocentric, ICRF, km / s):
  * Sun (repo MU_SUN) + Mercury, Venus, Earth, Moon, Mars system, Jupiter, Saturn, Uranus, Neptune systems as point
    masses at their DE440s positions (indirect term included). GM values: kairos.constants for Earth and Mars, the
    published DE440 values for the others (GM_KM3S2 below).
  * Solar radiation pressure, cannonball: a = P_1AU * Cr * (A/m) * (1 AU / r)^2 along the Sun line.
  * Not modelled (below the handbook's minimum model, state as a limit): Pluto, Phobos/Deimos, Earth/Mars harmonics,
    relativity, outgassing.
Integrator: scipy DOP853, rtol 1e-10, atol 1e-3 km / 1e-9 km/s. Mars close approaches are events
(d/dt |r - r_Mars| = 0, minima only); an approach inside the Mars surface ends the run.

Start: 5 days after launch on the Sun-only departure arc (outside the Earth's sphere of influence is ~5.3 d at
v-inf 2.9 km/s; Earth's pull from there on is in the dynamics). Because the Sun-only arc ignores the Earth's pull before
t0, the start velocity is re-targeted (target_start) so the n-body trajectory hits the same biased B-plane point as the
linear model. Dispersions are then applied to that start velocity (sigma per axis, as in the linear model).

B-plane at an encounter: from the Mars-relative osculating hyperbola at closest approach, B = (S x h) / v_inf with the
incoming asymptote S = (e_hat + sqrt(e^2 - 1) (h_hat x e_hat)) / e; T, R from planetary_protection.bplane_frame of the
day's nominal arrival v-infinity. Impact if |B| < b = R sqrt(1 + 2 mu / (R v_inf^2)) (same capture radius as the
first-encounter model; R = Mars surface).
"""
import numpy as np
from scipy.integrate import solve_ivp

from kairos.constants import EARTH, MU_MARS_KM3S2, R_MARS_KM
from kairos.planetary_protection import b_capture, bplane_frame, kepler
from kairos.transfer import AU, DAY, MU_SUN, _kernel, state

# GM [km^3/s^2]. Earth, Mars: kairos.constants (repo values). Others: DE440 (Park et al. 2021, AJ 161:105, Table 8).
GM_KM3S2 = {"mercury": 22031.868551, "venus": 324858.592000, "earth": EARTH.mu / 1e9, "moon": 4902.800118,
            "mars": MU_MARS_KM3S2, "jupiter": 126712764.100000, "saturn": 37940584.841800,
            "uranus": 5794556.400000, "neptune": 6836527.100580}
# SPK chains from the solar-system barycentre (0) to each body
_CHAIN = {"mercury": [(0, 1)], "venus": [(0, 2)], "earth": [(0, 3), (3, 399)], "moon": [(0, 3), (3, 301)],
          "mars": [(0, 4)], "jupiter": [(0, 5)], "saturn": [(0, 6)], "uranus": [(0, 7)], "neptune": [(0, 8)]}
P_SRP_1AU = 4.56e-6          # solar radiation pressure at 1 AU [N/m^2] (absorbing surface; Cr carries reflection)
SOI_MARS_KM = 577_000.0      # Mars sphere of influence (Laplace), as in planetary_protection
YEAR = 365.25 * DAY


def srp_k(cr, area_m2, mass_kg):
    """SRP acceleration at 1 AU [km/s^2] for a cannonball of reflectivity cr, area [m^2], mass [kg]."""
    return P_SRP_1AU * cr * area_m2 / mass_kg / 1e3


def body_positions(jd, bodies=None):
    """Heliocentric positions [km] of the perturbing bodies at TDB Julian date jd (DE440s)."""
    k = _kernel()
    sun = k[0, 10].compute(jd)
    out = {}
    for b in (_CHAIN if bodies is None else bodies):
        out[b] = sum(k[c, t].compute(jd) for c, t in _CHAIN[b]) - sun
    return out


def mars_state(jd):
    """Heliocentric Mars-system position [km] and velocity [km/s] (barycentre 4)."""
    k = _kernel()
    ps, vs = k[0, 10].compute_and_differentiate(jd)
    pm, vm = k[0, 4].compute_and_differentiate(jd)
    return pm - ps, (vm - vs) / DAY


def derivs(t, y, jd0, k_srp, bodies):
    """State derivative; t [s] after jd0 (TDB)."""
    jd = jd0 + t / DAY
    r = y[:3]
    rn = np.linalg.norm(r)
    a = -MU_SUN * r / rn**3 + k_srp * (AU / rn) ** 2 * r / rn
    for b, p in body_positions(jd, bodies).items():
        d = p - r
        a += GM_KM3S2[b] * (d / np.linalg.norm(d) ** 3 - p / np.linalg.norm(p) ** 3)
    return np.r_[y[3:], a]


def bplane(r_rel, v_rel, frame, mu=MU_MARS_KM3S2):
    """B-plane of a Mars-relative state on a hyperbola: dict(B_km, BT_km, BR_km, vinf_kms, rp_km).
    frame = (S, T, R) of the nominal arrival (only T and R used). Elliptic (captured) states return NaN B."""
    h = np.cross(r_rel, v_rel)
    hn = np.linalg.norm(h)
    v2 = v_rel @ v_rel
    rn = np.linalg.norm(r_rel)
    e_vec = np.cross(v_rel, h) / mu - r_rel / rn
    e = np.linalg.norm(e_vec)
    energy = v2 / 2 - mu / rn
    rp = hn**2 / mu / (1 + e)
    if energy <= 0 or e <= 1:
        return dict(B_km=np.nan, BT_km=np.nan, BR_km=np.nan, vinf_kms=np.nan, rp_km=rp)
    vinf = np.sqrt(2 * energy)
    eh = e_vec / e
    S = (eh + np.sqrt(e**2 - 1) * np.cross(h / hn, eh)) / e
    B = np.cross(S, h) / vinf
    _, T, R = frame
    return dict(B_km=float(np.linalg.norm(B)), BT_km=float(B @ T), BR_km=float(B @ R), vinf_kms=float(vinf),
                rp_km=float(rp))


def propagate(y0, jd0, t_end_s, k_srp=0.0, bodies=None, max_step_s=np.inf, soi_km=SOI_MARS_KM):
    """Propagate from state y0 [km, km/s] at jd0 for t_end_s. Returns (solve_ivp result, list of Mars close approaches
    inside soi_km (default the SOI): dict(jd, dist_km, r_rel, v_rel)). Stops at a surface impact."""
    bodies = list(_CHAIN) if bodies is None else bodies

    def approach(t, y, *args):
        rm, vm = mars_state(jd0 + t / DAY)
        return (y[:3] - rm) @ (y[3:] - vm)
    approach.direction = 1.0

    def impact(t, y, *args):
        rm, _ = mars_state(jd0 + t / DAY)
        return np.linalg.norm(y[:3] - rm) - R_MARS_KM
    impact.terminal, impact.direction = True, -1.0

    events = [approach, impact] if "mars" in bodies else []
    sol = solve_ivp(derivs, (0.0, t_end_s), y0, method="DOP853", rtol=1e-10,
                    atol=np.r_[np.full(3, 1e-3), np.full(3, 1e-9)], args=(jd0, k_srp, bodies), events=events or None,
                    max_step=max_step_s)
    enc = []
    if events:
        for t, y in zip(sol.t_events[0], sol.y_events[0]):
            rm, vm = mars_state(jd0 + t / DAY)
            d = np.linalg.norm(y[:3] - rm)
            if d < soi_km:
                enc.append(dict(jd=jd0 + t / DAY, dist_km=float(d), r_rel=y[:3] - rm, v_rel=y[3:] - vm))
        for t, y in zip(sol.t_events[1], sol.y_events[1]):
            rm, vm = mars_state(jd0 + t / DAY)
            enc.append(dict(jd=jd0 + t / DAY, dist_km=float(np.linalg.norm(y[:3] - rm)), r_rel=y[:3] - rm,
                            v_rel=y[3:] - vm, surface=True))
    return sol, enc


def first_encounter(y0, jd0, jd_arr, frame, k_srp=0.0, window_d=60.0):
    """B-plane of the closest Mars approach within window_d of jd_arr (any distance: used for targeting, where the
    first guess can pass outside the SOI). None if there is no approach in the window."""
    _, enc = propagate(y0, jd0, (jd_arr + window_d - jd0) * DAY, k_srp, soi_km=np.inf)
    enc = [e for e in enc if abs(e["jd"] - jd_arr) < window_d]
    if not enc:
        return None
    e = min(enc, key=lambda x: x["dist_km"])
    return dict(bplane(e["r_rel"], e["v_rel"], frame), jd=e["jd"], dist_km=e["dist_km"])


def start_state(nom, dv_dep_kms, t0_d=5.0):
    """Start state t0_d days after launch: position on the Sun-only departure arc (v1 + dv_dep from Earth's centre);
    velocity relative to the Earth scaled so its two-body Earth energy equals v_inf^2 / 2 (the Sun-only arc has no
    Earth well; without this the stage arrives ~0.1 km/s slow in v_inf). Returns (state [km, km/s], jd0)."""
    r0, v0 = kepler(nom["rE"], nom["v1"] + dv_dep_kms, t0_d * DAY, MU_SUN)
    jd0 = nom["jd_dep"] + t0_d
    rE, vE = state("earth", jd0)
    rr, vr = r0 - rE, v0 - vE
    vinf = np.linalg.norm(nom["v1"] + dv_dep_kms - nom["vE"])
    vr = vr / np.linalg.norm(vr) * np.sqrt(vinf**2 + 2 * GM_KM3S2["earth"] / np.linalg.norm(rr))
    return np.r_[r0, vE + vr], jd0


def target_start(nom, B_target_TR_km, dv_bias_kms, k_srp, t0_d=5.0, tol_km=1.0, itmax=8, eps_kms=1e-6):
    """Re-target the start velocity in the n-body model so the first encounter's (B_T, B_R) equals B_target_TR_km.
    Newton on the 3 velocity components with the minimum-norm step (2 targets). Returns (y0, jd0, achieved B dict)."""
    frame = bplane_frame(nom["vinf_arr"])
    y0, jd0 = start_state(nom, dv_bias_kms, t0_d)
    tgt = np.asarray(B_target_TR_km, float)

    def miss(y):
        f = first_encounter(y, jd0, nom["jd_arr"], frame, k_srp)
        return None if f is None else (np.array([f["BT_km"], f["BR_km"]]), f)

    for _ in range(itmax):
        m0 = miss(y0)
        if m0 is None:
            raise RuntimeError("no Mars approach near the arrival date on the start guess")
        err = m0[0] - tgt
        if np.linalg.norm(err) < tol_km:
            return y0, jd0, m0[1]
        J = np.zeros((2, 3))
        for j in range(3):
            dy = np.zeros(6); dy[3 + j] = eps_kms
            J[:, j] = (miss(y0 + dy)[0] - miss(y0 - dy)[0]) / (2 * eps_kms)
        y0 = y0.copy()
        y0[3:] -= np.linalg.pinv(J) @ err
    raise RuntimeError(f"start targeting did not converge (miss {np.linalg.norm(err):.1f} km)")


def run_sample(y0, jd0, years, frame, k_srp, jd_first):
    """Propagate one sample to launch + years; return its encounters with B-plane data and an index
    (0 = first encounter, i.e. within 60 d of the nominal arrival jd_first; 1, 2, ... later ones)."""
    jd_launch = jd0 - 5.0
    _, enc = propagate(y0, jd0, (jd_launch + years * 365.25 - jd0) * DAY, k_srp)
    rows, k = [], 1
    for e in sorted(enc, key=lambda x: x["jd"]):
        bp = bplane(e["r_rel"], e["v_rel"], frame)
        first = abs(e["jd"] - jd_first) < 60.0
        b = b_capture(bp["vinf_kms"]) if np.isfinite(bp["vinf_kms"]) else R_MARS_KM
        rows.append(dict(enc=0 if first else k, jd=e["jd"], years=(e["jd"] - jd_launch) / 365.25,
                         dist_km=e["dist_km"], b_km=b, surface=bool(e.get("surface", False)),
                         impact=bool(e.get("surface", False)) or (np.isfinite(bp["B_km"]) and bp["B_km"] < b), **bp))
        if not first:
            k += 1
    return rows


def flux_estimate(enc_later, n_samples, B_max_km):
    """Öpik-type estimate of P(impact) from later encounters: (1/N) * sum over encounters with |B| < B_max of
    (b / B_max)^2, assuming the B-plane density near Mars is uniform inside B_max. enc_later: rows of run_sample with
    enc >= 1 (all samples). Returns (P, number of encounters used)."""
    sel = [e for e in enc_later if np.isfinite(e["B_km"]) and e["B_km"] < B_max_km]
    return float(sum((e["b_km"] / B_max_km) ** 2 for e in sel) / n_samples), len(sel)


def flux_upper95(k, n_samples, b_km, B_max_km):
    """95 % upper bound on the flux estimate: Poisson upper limit on the encounter count k inside B_max
    (0.5 chi2_0.95(2k + 2)), times (b / B_max)^2 / N. b_km = the largest capture radius among the encounters (or the
    nominal arrival's). With k = 0 this is (3.0 / N) (b / B_max)^2."""
    from scipy.stats import chi2
    return float(0.5 * chi2.ppf(0.95, 2 * k + 2) / n_samples * (b_km / B_max_km) ** 2)
