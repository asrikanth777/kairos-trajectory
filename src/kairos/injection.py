"""TMI injection accuracy: map a state error at TMI cutoff (TECO) to departure C3 and outgoing-asymptote direction errors
(TRAJ-TMI-003; 2026-12-13, docs/tmi_accuracy_2026-12-13.md).

Frames and conventions:
  * The planar TECO state y = [r, φ, v_r, v_t, m] (kairos.stage1/2 polar, inertial) is lifted to 3-D with the orbit plane
    as x-y: position along +x, velocity (v_r, v_t, 0). The asymptote direction error is measured as the angle between
    perturbed and nominal unit asymptote vectors (two-body hyperbola), split into in-plane and out-of-plane parts.
  * Errors are given in the local RSW frame at TECO: R radial, S transverse (in plane, ⟂ R; ≈ along-track at TECO,
    flight-path angle ≈ 0), W orbit normal. SI units: m, m/s; outputs C3 in km²/s², angles in deg.
  * Linear model: Jacobian by central differences (step 0.01 m/s, 1 m); checked against the full two-body map in
    tests/test_injection.py.
Cutoff on estimated C3: the vehicle steers its *estimated* state to the target, so the true injection error is minus the
navigation error at TECO; the cutoff execution error (timing, shutdown impulse) adds a velocity error along the thrust,
which is along the velocity (TMI steering, kairos.tmi_burn).
"""
import numpy as np


def lift(y):
    """3-D (r, v) [m, m/s] of a planar polar state y, orbit plane = x-y, position on +x."""
    return np.array([y[0], 0.0, 0.0]), np.array([y[2], y[3], 0.0])


def c3_asymptote(r, v, mu):
    """(C3 [m²/s²], unit outgoing asymptote vector) of the two-body hyperbola through (r, v)."""
    rn = np.linalg.norm(r)
    h = np.cross(r, v)
    e = np.cross(v, h) / mu - r / rn
    en = np.linalg.norm(e)
    P = e / en
    nu = np.arccos(-1.0 / en)
    S = np.cos(nu) * P + np.sin(nu) * np.cross(h / np.linalg.norm(h), P)
    return float(v @ v - 2 * mu / rn), S


def jacobian(y, mu, dv=0.01, dr=1.0):
    """3 × 6 Jacobian of (ΔC3 [km²/s²], in-plane asymptote angle [deg], out-of-plane angle [deg]) with respect to
    (δr_R, δr_S, δr_W [m], δv_R, δv_S, δv_W [m/s]) at the planar state y."""
    r0, v0 = lift(y)
    c0, S0 = c3_asymptote(r0, v0, mu)
    n = np.array([0.0, 0.0, 1.0])
    ip = np.cross(n, S0)                       # in-plane direction ⟂ S0 (positive = prograde rotation)
    R = r0 / np.linalg.norm(r0)
    Sdir = np.cross(n, R)
    basis = (R, Sdir, n)

    def out(r, v):
        c, S = c3_asymptote(r, v, mu)
        return np.array([(c - c0) / 1e6, np.degrees(S @ ip), np.degrees(S @ n)])

    J = np.zeros((3, 6))
    for k, b in enumerate(basis):
        J[:, k] = (out(r0 + dr * b, v0) - out(r0 - dr * b, v0)) / (2 * dr)
        J[:, 3 + k] = (out(r0, v0 + dv * b) - out(r0, v0 - dv * b)) / (2 * dv)
    return J


def along_velocity_unit_rsw(y):
    """Unit velocity direction in RSW components at the planar state y (the TMI thrust direction at cutoff)."""
    v = np.array([y[2], y[3], 0.0])
    return v / np.linalg.norm(v)


def errors(J, d):
    """(ΔC3 [km²/s²], total asymptote angle [deg]) for state errors d (N × 6, RSW)."""
    o = np.asarray(d) @ J.T
    return o[:, 0], np.hypot(o[:, 1], o[:, 2])
