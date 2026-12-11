"""Gimbal trim moment balance (src/kairos/trim.py)."""
import numpy as np
import pytest

from kairos import trim

S = 15.904312808798327   # Stage2Sim S_REF (D = 4.5 m)
T2 = 2 / 3 * 7357153.646200175


def test_cg_from_geometry_curve():
    """x_cg looks up kairos.geometry.cg_curve by fraction of stage-1 propellant used (CDR geometry, budget masses)."""
    from kairos import geometry
    f, x = geometry.cg_curve()
    assert trim.x_cg(512446.0, 512446.0, 120318.0) == pytest.approx(trim.X_CG_IGN_M) == pytest.approx(x[0])
    assert trim.x_cg(120318.0, 512446.0, 120318.0) == pytest.approx(trim.X_CG_BO_M) == pytest.approx(x[-1])
    assert trim.x_cg(0.5 * (512446.0 + 120318.0), 512446.0, 120318.0) == pytest.approx(np.interp(0.5, f, x))
    assert trim.x_cg(1.0, 0.0, -1.0, curve=([0.0, 1.0], [10.0, 20.0])) == pytest.approx(10.0)   # clipped at f = 0


def test_geometry_constants():
    assert trim.STACK_M == pytest.approx(62.566, abs=1e-3)       # CDR final run 2026-12-10 (64.198 on the 12-09 run)
    assert trim.X_PIVOT_M == pytest.approx(62.566 - 3.1, abs=1e-3)
    assert trim.RING_R_M == pytest.approx(1.1662, abs=1e-4)
    assert trim.X_BODY_M == pytest.approx(33.58, abs=0.01)


def test_engine_out_offset_only():
    """No aero: sin(delta) = (r/2) / (x_pivot - x_cg). At ignition r/2 = 0.583 m over 21.97 m -> 1.52 deg."""
    d = trim.gimbal_required_deg(T2, 0.0, 0.0, trim.X_CG_IGN_M, S, offset_m=trim.RING_R_M / 2)
    assert d == pytest.approx(np.degrees(np.arcsin(trim.RING_R_M / 2 / (trim.X_PIVOT_M - trim.X_CG_IGN_M))), abs=1e-9)
    assert d == pytest.approx(1.52, abs=0.01)
    assert trim.gimbal_required_deg(T2, 0.0, 0.0, 30.0, S) == 0.0


def test_aero_moment_hand_value():
    """q alpha = 200 kPa deg at CG 33.5 m: nose term q S 2 alpha (x_cg - x_cp) ~ 3.38 MN m."""
    M = trim.aero_moment(10e3, 20.0, 33.5, S, cn_body=0.0)
    assert M == pytest.approx(10e3 * S * 2 * np.radians(20.0) * (33.5 - trim.X_CP_NOSE_M), rel=1e-12)
    assert M / 1e6 == pytest.approx(3.38, abs=0.01)
    # body crossflow behind the CG (CG forward of 35 m) reduces the destabilising moment
    assert trim.aero_moment(10e3, 20.0, 30.0, S) < trim.aero_moment(10e3, 20.0, 30.0, S, cn_body=0.0)


def test_qalpha_allowable_inverts_gimbal_required():
    xcg = 33.0
    qa = trim.qalpha_allowable_kPa_deg(T2, xcg, S, offset_m=0.585)
    q = 20e3
    d = trim.gimbal_required_deg(T2, q, qa / (q / 1e3), xcg, S, offset_m=0.585, cn_body=0.0)
    assert d == pytest.approx(trim.GIMBAL_LIMIT_DEG, abs=1e-9)


def test_untrimmable_is_nan():
    assert np.isnan(trim.gimbal_required_deg(1.0, 1e6, 30.0, 30.0, S))
