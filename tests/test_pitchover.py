"""Finite pitch-over (steering.PitchOver via Mission.pitchover; stage1._pitchover). The instantaneous kick is still the
default and is pinned by test_golden.py."""
import numpy as np
import pytest

from kairos import ascent, flight, stage1
from kairos.mission import Mission, legacy_mission
from kairos.steering import FREEZE_BLEND_S, PSF_PA, PitchOver, Steering, make_program
from kairos.vehicle import charlie_vehicle

VEH = charlie_vehicle()
RATE = 0.5948          # [deg/s] optimum of the Ares I sequence on the baseline (results/AE443_Pitchover_cases.csv)


@pytest.fixture(scope="module")
def H():
    return stage1.fly(VEH, legacy_mission(pitchover=PitchOver(rate_deg_s=RATE)), None)


def test_default_is_finite_pitchover():
    """Baseline since 2026-11-24: Ares I sequence (150 psf, 6 s blend)."""
    assert legacy_mission().pitchover == PitchOver()


def test_turn_parameter_is_the_rate():
    """stage1.fly's kick_deg argument overrides the rate in pitch-over mode."""
    H = stage1.fly(VEH, legacy_mission(), 0.7)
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
    H = stage1.fly(VEH, legacy_mission(pitchover=PitchOver(end_q_Pa=None, duration_s=6.6, blend_s=0.0)), 0.93)
    assert H["t_po_trig"] == pytest.approx(H["t_kick"] + 6.6, abs=1e-9)
    assert H["t_po_end"] == pytest.approx(H["t_po_trig"])


# ------------------------------------------------ engine-out during the rise / pitch-over (docs/engine_out_pitchover)
LINTAN = Steering("lintan", (81.3862, 2.55774), 200.0, 20.0)     # Apr 6, T+20 s optimum of the stored refined run
FRAC = 0.97   # mild thrust loss for the sequencing tests: an unsteered gravity turn crashes even at 0.9 (either turn model)


def test_failure_below_thrust_equals_weight_is_refused():
    """Two Raptors are below the liftoff weight: a failure at T+3 s is not flown (vehicle loss near the pad)."""
    with pytest.raises(RuntimeError, match="below weight"):
        stage1.fly(VEH, legacy_mission(), RATE, t_fail=3.0, steering=LINTAN)


def test_failure_in_pitchover_without_steering_keeps_the_sequence(H):
    """No steering law: the pitch-over keeps its attitude rate after the failure, and mass flow drops to frac at t_fail."""
    Hf = stage1.fly(VEH, legacy_mission(), RATE, t_fail=15.0, frac=FRAC)
    k = (Hf["t"] > Hf["t_kick"] + 1e-9) & (Hf["t"] <= Hf["t_po_trig"] + 1e-9)
    np.testing.assert_allclose(np.degrees(Hf["theta"][k]), 90.0 - RATE * (Hf["t"][k] - Hf["t_kick"]), atol=1e-9)
    assert Hf["t_po_trig"] > H["t_po_trig"]            # slower vehicle reaches 150 psf later
    mdot = lambda a, b: -np.diff(Hf["m"][[a, b]])[0] / np.diff(Hf["t"][[a, b]])[0]
    i14, i15, i16 = (int(np.argmin(np.abs(Hf["t"] - x))) for x in (14.0, 15.0, 16.0))
    assert Hf["t"][i15] == pytest.approx(15.0, abs=1e-9)                 # steps are split at t_fail
    assert mdot(i15, i16) == pytest.approx(mdot(i14, i15) * FRAC, rel=1e-9)
    assert mdot(i14, i15) == pytest.approx(VEH.s1.engine.thrust_N / VEH.s1.engine.c_ms, rel=1e-9)


def test_handover_to_steering_after_detection():
    """D2: nominal pitch-over law until t_fail + t_detect, then the steering law (α may jump: decision (a))."""
    st = Steering("lintan", LINTAN.params, 200.0, 20.0, t_detect=2.0)
    Hf = stage1.fly(VEH, legacy_mission(), RATE, t_fail=15.0, steering=st, frac=FRAC)
    assert Hf["t_po_stop"] == pytest.approx(17.0, abs=1e-9) and "t_po_end" not in Hf
    k = (Hf["t"] > Hf["t_kick"] + 1e-9) & (Hf["t"] <= 17.0 + 1e-9)
    np.testing.assert_allclose(np.degrees(Hf["theta"][k]), 90.0 - RATE * (Hf["t"][k] - Hf["t_kick"]), atol=1e-9)
    later = Hf["t"] > 17.0 + 1e-9
    th = np.degrees(np.arctan(np.tan(np.radians(81.3862)) - 2.55774e-2 * (Hf["t"][later] - 17.0)))
    lim = np.minimum(20.0, 200.0 / (Hf["q"][later] / 1e3))
    np.testing.assert_allclose(Hf["alpha_deg"][later], np.clip(th - Hf["gam"][later], -lim, lim), atol=1e-6)


def test_failure_in_rise_steers_from_end_of_rise():
    """D1 + zero detection delay: vertical to T+10 s after the failure, no pitch-over, steering from T+10 s."""
    Hf = stage1.fly(VEH, legacy_mission(), RATE, t_fail=8.0, steering=LINTAN, frac=FRAC)
    assert not any(k.startswith("t_po") for k in Hf)
    assert np.all(Hf["theta"][Hf["t"] <= 10.0 + 1e-9] == np.pi / 2)
    assert np.all(np.abs(Hf["alpha_deg"][Hf["t"] > 10.0 + 1e-9]) > 0)


def test_chi_freeze_holds_attitude_then_ramps_out():
    """'freeze': θ held at γ_f + α_f for the duration, then α ramps linearly to 0 over FREEZE_BLEND_S."""
    f = make_program("freeze", (20.0,), 15.0, 180.0, 70.0, -1.2)
    assert f(15.0, 70.0) == pytest.approx(-1.2)
    assert f(30.0, 60.0) == pytest.approx(68.8 - 60.0)                    # held attitude 68.8 deg
    assert f(35.0 + FREEZE_BLEND_S / 2, 50.0) == pytest.approx((68.8 - 50.0) / 2)
    assert f(35.0 + FREEZE_BLEND_S + 1.0, 40.0) == 0.0


def test_chi_freeze_resumes_the_pitchover_shifted_by_the_freeze():
    """Saturn V (D5-15555-4 §2.3): after the hold the nominal program resumes, shifted later. From 90 deg held 20 s,
    attitude falls at 0.6 deg/s to 83 deg (11.67 s), then α ramps out over FREEZE_BLEND_S."""
    f = make_program("freeze", (20.0,), 10.0, 180.0, 90.0, 0.0, resume=(0.6, 83.0))
    assert f(25.0, 89.0) == pytest.approx(1.0)                            # still held at 90
    assert f(35.0, 85.0) == pytest.approx((90.0 - 0.6 * 5.0) - 85.0)      # resumed at the nominal rate
    t_r = 10.0 + 20.0 + 7.0 / 0.6
    assert f(t_r + FREEZE_BLEND_S / 2, 80.0) == pytest.approx((83.0 - 80.0) / 2)
    assert f(t_r + FREEZE_BLEND_S + 0.1, 70.0) == 0.0
    g = make_program("freeze", (20.0,), 15.0, 180.0, 70.0, -1.2, resume=(0.6, 83.0))  # already below: no resume
    assert g(35.0 + FREEZE_BLEND_S / 2, 60.0) == pytest.approx((68.8 - 60.0) / 2)


def test_chi_freeze_after_rise_failure_pitches_over_late():
    """Rise failure at T+8 s + 5 s freeze: the hold is counted from detection (T+8), so vertical to T+13 s (the rise
    itself lasts to T+10 s), then the nominal rate down to the nominal end attitude."""
    st = Steering("freeze", (5.0,), 200.0, 20.0)
    Hf = stage1.fly(VEH, legacy_mission(), RATE, t_fail=8.0, steering=st, frac=FRAC)
    _, th_end = stage1._freeze_resume(VEH, legacy_mission(pitchover=PitchOver(rate_deg_s=RATE)),
                                      PitchOver(rate_deg_s=RATE), 0.1, legacy_mission().w_in, "mu")
    th = np.degrees(Hf["theta"]); t = Hf["t"]
    # held value = air-relative γ at T+10 s, 90.02 deg (the rise is vertical in the rotating frame, not in the air)
    hold = th[(t > 10.0 + 1e-9) & (t <= 13.0 + 1e-9)]
    assert hold == pytest.approx(90.0, abs=0.05) and np.ptp(hold) < 1e-9
    k = (t > 13.0 + 1e-9) & (t <= 13.0 + (hold[0] - th_end) / RATE - 0.1)
    np.testing.assert_allclose(th[k], hold[0] - RATE * (t[k] - 13.0), atol=1e-6)


@pytest.mark.slow
def test_optimum_in_ares_range_and_close_to_instant_kick():
    """Optimum rate inside Dukeman & Hill's 0.5-1.5 deg/s; finite-burn margin within 1 m/s of the instantaneous kick."""
    F, F0 = flight.baseline(VEH, legacy_mission()), flight.baseline(VEH, legacy_mission(pitchover=None))
    lo, hi = ascent.ARES_I_RATE_RANGE
    assert lo < F["KICK"] < hi
    assert F["KICK"] == pytest.approx(RATE, abs=2e-4)
    assert abs(F["mrg"] - F0["mrg"]) < 1.0


@pytest.mark.slow
def test_wide_search_finds_the_baseline_rate():
    """The wide 0.1-1.5 deg/s search lands on the baseline recipe's rate (no second optimum)."""
    R = ascent.kick_bounded(VEH, legacy_mission(), bounds=ascent.PITCH_RATE_BOUNDS)
    assert R["kick"] == pytest.approx(RATE, abs=2e-3)
