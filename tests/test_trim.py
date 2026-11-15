"""Gimbal trim moment balance (src/kairos/trim.py)."""
import numpy as np
import pytest

from kairos import trim

S = 15.904312808798327   # Stage2Sim S_REF (D = 4.5 m)
T2 = 2 / 3 * 7357153.646200175


def test_cg_linear_in_propellant():
    assert trim.x_cg(512446.0, 512446.0, 120318.0) == pytest.approx(trim.X_CG_IGN_M)
    assert trim.x_cg(120318.0, 512446.0, 120318.0) == pytest.approx(trim.X_CG_BO_M)
    assert trim.x_cg(0.5 * (512446.0 + 120318.0), 512446.0, 120318.0) == pytest.approx(0.5 * (38.89 + 22.65))


def test_engine_out_offset_only():
    """No aero: sin(delta) = (r/2) / (x_pivot - x_cg). At ignition r/2 = 0.585 m over 23.24 m -> 1.44 deg."""
    d = trim.gimbal_required_deg(T2, 0.0, 0.0, trim.X_CG_IGN_M, S, offset_m=trim.RING_R_M / 2)
    assert d == pytest.approx(np.degrees(np.arcsin(0.585 / (62.13 - 38.89))), abs=1e-9)
    assert d == pytest.approx(1.44, abs=0.01)
    assert trim.gimbal_required_deg(T2, 0.0, 0.0, 30.0, S) == 0.0


def test_aero_moment_hand_value():
    """q alpha = 200 kPa deg at CG 33.5 m: nose term q S 2 alpha (x_cg - 3.06) ~ 3.38 MN m."""
    M = trim.aero_moment(10e3, 20.0, 33.5, S, cn_body=0.0)
    assert M == pytest.approx(10e3 * S * 2 * np.radians(20.0) * (33.5 - 3.06), rel=1e-12)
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
