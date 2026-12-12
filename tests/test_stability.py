"""Rigid-body stability and controllability (src/kairos/stability.py)."""
import numpy as np
import pytest

from kairos import geometry as geo, stability as st, trim
from kairos.vehicle import baseline_vehicle

S = 15.904312808798327


@pytest.fixture(scope="module")
def veh():
    return baseline_vehicle()


def test_mass_props_match_geometry_cg(veh):
    """Mass and CG of the inertia model equal geometry.cg_stage1_burn (same items, same liquid model)."""
    for f in (0.0, 0.37, 1.0):
        m, x, _ = st.mass_props(st.mass_items(veh, "S1", f))
        xg, mg = geo.cg_stage1_burn(veh, f)
        assert m == pytest.approx(mg[0], rel=1e-12)
        assert x == pytest.approx(xg[0], abs=1e-4)


def test_stage2_mass(veh):
    m, _, _ = st.mass_props(st.mass_items(veh, "S2", 0.0, fairing_on=True))
    assert m == pytest.approx(veh.m0_2, rel=1e-12)
    m, _, _ = st.mass_props(st.mass_items(veh, "S2", 1.0, fairing_on=False))
    assert m == pytest.approx(veh.mf_2, rel=1e-12)


def test_parallel_axis_and_rod():
    """Two point masses: I = sum m d^2 about the CG; a thin cylinder of length L: m (R^2/2 + L^2/12)."""
    m, x, I = st.mass_props([("a", 2.0, 0.0, 0.0), ("b", 2.0, 10.0, 0.0)])
    assert I == pytest.approx(2 * 2.0 * 25.0) and x == pytest.approx(geo.STACK_M - 5.0)
    assert st._thin_cyl(3.0, 12.0) == pytest.approx(3.0 * (geo.R_M**2 / 2 + 12.0))


def test_liquid_slug_full_barrel_inertia():
    """A liquid column filling only cylindrical barrel would have I = m (h^2/12 + R^2/4); check the CG against
    geometry.liquid_cg_y_m for the real (domed) tank and that I lies between the bare-barrel bounds."""
    tank, rho = "S1_LOX", 1123.0
    m = 0.6 * geo.tank_volume_m3(tank) * rho
    mm, y, I = st.liquid_slug(tank, m, rho)
    assert y == pytest.approx(float(geo.liquid_cg_y_m(tank, m / rho)), abs=2e-3)
    h_eq = m / rho / geo.A_M2                                   # barrel-equivalent column height
    assert I == pytest.approx(m * (h_eq**2 / 12 + geo.R_M**2 / 4), rel=0.05)


def test_m_alpha_is_slope_of_trim_moment():
    q, x, a = 30e3, 36.0, 6.0
    da = 1e-4
    num = (trim.aero_moment(q, a + da, x, S) - trim.aero_moment(q, a - da, x, S)) / np.radians(2 * da)
    assert st.m_alpha(q, S, x, a) == pytest.approx(num, rel=1e-6)
    assert st.m_alpha(q, S, trim.X_CP_NOSE_M, 0.0) == 0.0         # CG at the CP: neutral


def test_static_margin_sign():
    """CP forward of the CG (finless vehicle) -> negative margin and M_alpha > 0 (destabilising)."""
    assert st.static_margin_cal(37.0, trim.X_CP_NOSE_M) < 0 and st.m_alpha(10e3, S, 37.0) > 0
    assert st.static_margin_cal(2.0, trim.X_CP_NOSE_M) > 0 and st.m_alpha(10e3, S, 2.0) < 0
    assert st.static_margin_cal(37.0, trim.X_CP_NOSE_M) == pytest.approx((trim.X_CP_NOSE_M - 37.0) / 4.5)


def test_time_to_double():
    mu = 0.49
    t2 = float(st.time_to_double_s(mu))
    assert t2 == pytest.approx(np.log(2) / 0.7)
    assert np.exp(np.sqrt(mu) * t2) == pytest.approx(2.0)
    assert np.isinf(st.time_to_double_s(0.0)) and np.isinf(st.time_to_double_s(-1.0))


def test_gimbal_budget_components():
    T, q, a, x = 2 / 3 * 7.357e6, 35e3, 6.0, 36.0
    b = st.gimbal_budget(T, q, a, x, S, offset_m=0.583)
    assert b["trim_deg"] == pytest.approx(trim.gimbal_required_deg(T, q, a, x, S, 0.583))
    assert b["aero_deg"] + b["offset_deg"] == pytest.approx(b["trim_deg"], abs=0.01)     # small-angle additivity
    assert b["total_deg"] == pytest.approx(b["trim_deg"] + st.MISALIGN_DEG)
    assert b["margin_deg"] == pytest.approx(st.GIMBAL_LIMIT_S1_DEG - b["total_deg"])
    z = st.gimbal_budget(T, 0.0, 0.0, x, S, misalign_deg=0.0)
    assert z["total_deg"] == 0.0


def test_wind_superpose_zero_wind_and_pure_headwind():
    H = dict(v=np.array([400.0]), gam=np.array([30.0]), q=np.array([20e3]), h=np.array([1e4]),
             alpha_deg=np.array([1.0]))
    q, a = st.wind_superpose(H, lambda h: 0.0 * h)
    assert q[0] == pytest.approx(20e3) and a[0] == pytest.approx(1.0)
    q, a = st.wind_superpose(H, lambda h: 50.0 + 0.0 * h, sign=-1.0)     # 50 m/s headwind
    vr, vt = 400 * np.sin(np.radians(30)), 400 * np.cos(np.radians(30)) + 50
    assert a[0] == pytest.approx(1.0 + 30.0 - np.degrees(np.arctan2(vr, vt)))
    assert q[0] == pytest.approx(20e3 * (vr**2 + vt**2) / 400**2)


def test_pd_design_places_poles():
    """Lag-free loop: closed-loop poles are the roots of s^2 + 2 zeta wn s + wn^2."""
    mua, mud, wn, z = 0.5, 2.0, 2.1, 0.7
    Kp, Kd = st.pd_gains(mua, mud, wn, z)
    p = np.sort_complex(st.closed_loop_poles(mua, mud, Kp, Kd))
    ref = np.sort_complex(np.roots([1, 2 * z * wn, wn**2]))
    assert np.allclose(p, ref)


def test_margins_analytic_lag_free():
    """L = mud (Kp + Kd s)/(s^2 - mua): crossover from |L| = 1 (quadratic in w^2), PM = atan(Kd wc / Kp),
    low-frequency GM = Kp mud / mua, no high-frequency phase crossover."""
    mua, mud = 0.5, 2.0
    Kp, Kd = st.pd_gains(mua, mud, 2.0, 0.7)
    # (w^2 + mua)^2 = mud^2 (Kp^2 + Kd^2 w^2)  ->  W^2 + (2 mua - mud^2 Kd^2) W + mua^2 - mud^2 Kp^2 = 0
    b, c = 2 * mua - mud**2 * Kd**2, mua**2 - mud**2 * Kp**2
    wc = np.sqrt((-b + np.sqrt(b * b - 4 * c)) / 2)
    M = st.margins(mua, mud, Kp, Kd)
    assert M["wc_rad_s"] == pytest.approx(wc, rel=1e-4)
    assert M["pm_deg"] == pytest.approx(np.degrees(np.arctan2(Kd * wc, Kp)), abs=0.01)
    assert M["gm_low_dB"] == pytest.approx(20 * np.log10(Kp * mud / mua))
    assert np.isinf(M["gm_high_dB"])


def test_margins_double_integrator_with_delay():
    """mua = 0: PM = atan(Kd wc / Kp) - wc tau; the gain margins bracket closed-loop stability (Pade check)."""
    mud, tau = 3.0, 0.05
    Kp, Kd = st.pd_gains(0.0, mud, 1.5, 0.7)
    M = st.margins(0.0, mud, Kp, Kd, tau=tau)
    wc = M["wc_rad_s"]
    assert np.hypot(Kp, Kd * wc) * mud / wc**2 == pytest.approx(1.0, rel=1e-4)
    assert M["pm_deg"] == pytest.approx(np.degrees(np.arctan2(Kd * wc, Kp) - wc * tau), abs=0.01)
    assert np.isinf(M["gm_low_dB"])
    k_hi = 10 ** (M["gm_high_dB"] / 20)
    stable = lambda g: np.all(st.closed_loop_poles(0.0, mud, Kp, Kd, tau=tau, gain=g).real < 0)
    assert stable(1.0) and stable(0.9 * k_hi) and not stable(1.15 * k_hi)   # 2nd-order Pade: a few % slack


def test_margins_unstable_plant_low_gain_bound():
    """Aerodynamically unstable plant with actuator + delay: stable at nominal gain, unstable below the low GM."""
    mua, mud, wa, tau = 0.6, 2.2, 2 * np.pi * 5, 0.02
    Kp, Kd = st.pd_gains(mua, mud, 2.3, 0.7)
    M = st.margins(mua, mud, Kp, Kd, wa, tau)
    k_lo, k_hi = 10 ** (-M["gm_low_dB"] / 20), 10 ** (M["gm_high_dB"] / 20)
    stable = lambda g: np.all(st.closed_loop_poles(mua, mud, Kp, Kd, wa, tau, gain=g).real < 0)
    assert stable(1.0) and stable(1.05 * k_lo) and not stable(0.95 * k_lo)
    assert stable(0.95 * k_hi) and not stable(1.1 * k_hi)
    assert 0 < M["pm_deg"] < 90


def test_simulate_steady_state_attitude_error():
    """Constant alpha_w, linear aero (a2 = 0), PD: theta_ss = mua alpha_w / (mud Kp - mua) = mua alpha_w / wn^2."""
    mua, mud = 0.5, 2.0
    wn = 2.0
    Kp, Kd = st.pd_gains(mua, mud, wn, 0.7)
    t = np.arange(0.0, 20.0, 0.001)
    r = st.simulate(t, mua, 0.0, mud, Kp, Kd, 4.0, wa=2 * np.pi * 5, tau=0.02)
    assert r["theta_deg"][-1] == pytest.approx(mua * 4.0 / wn**2, rel=1e-3)
    assert r["delta_deg"][-1] == pytest.approx(-mua * (4.0 + r["theta_deg"][-1]) / mud, rel=1e-3)


def test_pivot_station_used_by_code():
    """The code's stage-1 pivot is the top of the 3.1 m engine section of the 62.57 m CDR stack (59.47 m from the nose),
    not the 61.10 m in older docs (64.20 m stack)."""
    assert st.X_PIVOT_S1_M == trim.X_PIVOT_M == pytest.approx(59.466, abs=1e-3)
