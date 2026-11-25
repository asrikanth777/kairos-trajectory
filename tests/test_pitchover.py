"""Finite pitch-over (steering.PitchOver via Mission.pitchover; stage1._pitchover). The instantaneous kick is still the
default and is pinned by test_golden.py."""
import numpy as np
import pytest

from kairos import ascent, flight, stage1
from kairos.mission import Mission
from kairos.steering import PSF_PA, PitchOver
from kairos.vehicle import baseline_vehicle

VEH = baseline_vehicle()
RATE = 0.5948          # [deg/s] optimum of the Ares I sequence on the baseline (results/AE443_Pitchover_cases.csv)


@pytest.fixture(scope="module")
def H():
    return stage1.fly(VEH, Mission(pitchover=PitchOver(rate_deg_s=RATE)), None)


def test_default_is_finite_pitchover():
    """Baseline since 2026-11-24: Ares I sequence (150 psf, 6 s blend)."""
    assert Mission().pitchover == PitchOver()


def test_turn_parameter_is_the_rate():
    """stage1.fly's kick_deg argument overrides the rate in pitch-over mode."""
    H = stage1.fly(VEH, Mission(), 0.7)
    assert H["pitchover"].rate_deg_s == 0.7


def test_end_condition_validation():
    with pytest.raises(ValueError):
        PitchOver(end_q_Pa=None, duration_s=None)
    with pytest.raises(ValueError):
        PitchOver(end_q_Pa=7e3, duration_s=6.6)


def test_constant_attitude_rate(H):
    """Phase A: thrust attitude above the local horizontal falls at the commanded rate from 90 deg."""
    k = (H["t"] > H["t_kick"] + 1e-9) & (H["t"] <= H["t_po_trig"] + 1e-9)
    th = np.degrees(H["theta"][k])
    np.testing.assert_allclose(th, 90.0 - RATE * (H["t"][k] - H["t_kick"]), atol=1e-9)


def test_q_trigger(H):
    """Phase A ends on the first step with q >= 150 psf."""
    i = int(np.argmin(np.abs(H["t"] - H["t_po_trig"])))
    assert H["q"][i] >= 150 * PSF_PA > H["q"][i - 1]


def test_blend_to_gravity_turn(H):
    """α ramps linearly to zero over 6 s, then stays zero (gravity turn)."""
    assert H["t_po_end"] == pytest.approx(H["t_po_trig"] + 6.0)
    k = (H["t"] > H["t_po_trig"] + 1e-9) & (H["t"] <= H["t_po_end"] + 1e-9)
    frac = 1.0 - (H["t"][k] - H["t_po_trig"]) / 6.0
    np.testing.assert_allclose(H["alpha_deg"][k], H["alpha_po_trig_deg"] * frac, atol=1e-9)
    assert np.all(H["alpha_deg"][H["t"] > H["t_po_end"] + 1e-9] == 0.0)


def test_fixed_duration_mode():
    H = stage1.fly(VEH, Mission(pitchover=PitchOver(end_q_Pa=None, duration_s=6.6, blend_s=0.0)), 0.93)
    assert H["t_po_trig"] == pytest.approx(H["t_kick"] + 6.6, abs=1e-9)
    assert H["t_po_end"] == pytest.approx(H["t_po_trig"])


def test_failure_during_pitchover_not_modelled():
    with pytest.raises(NotImplementedError):
        stage1.fly(VEH, Mission(pitchover=PitchOver(rate_deg_s=RATE)), None, t_fail=15.0)


@pytest.mark.slow
def test_optimum_in_ares_range_and_close_to_instant_kick():
    """Optimum rate inside Dukeman & Hill's 0.5-1.5 deg/s; finite-burn margin within 1 m/s of the instantaneous kick."""
    F, F0 = flight.baseline(VEH, Mission()), flight.baseline(VEH, Mission(pitchover=None))
    lo, hi = ascent.ARES_I_RATE_RANGE
    assert lo < F["KICK"] < hi
    assert F["KICK"] == pytest.approx(RATE, abs=2e-4)
    assert abs(F["mrg"] - F0["mrg"]) < 1.0


@pytest.mark.slow
def test_wide_search_finds_the_baseline_rate():
    """The wide 0.1-1.5 deg/s search lands on the baseline recipe's rate (no second optimum)."""
    R = ascent.kick_bounded(VEH, Mission(), bounds=ascent.PITCH_RATE_BOUNDS)
    assert R["kick"] == pytest.approx(RATE, abs=2e-3)
