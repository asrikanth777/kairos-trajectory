"""KSC design winds (kairos.wind, NASA/TM-2008-215633) and the max q·α wind run (kairos.maxqalpha)."""
import numpy as np
import pytest

from kairos import maxqalpha as mq, stage1, wind
from kairos.mission import Mission
from kairos.vehicle import baseline_vehicle


def test_envelope_reproduces_table_2_72():
    np.testing.assert_allclose(wind.envelope(wind.KSC_ALT_KM * 1e3, 95), wind.KSC_ENVELOPE[95])
    assert float(wind.envelope(11e3)) == 73.0 and float(wind.envelope(12e3)) == 75.0
    assert float(wind.envelope(500.0)) == pytest.approx(19.0 / 2)      # linear to 0 below 1 km (assumption)
    assert float(wind.envelope(0.0)) == 0.0


def test_buildup_matches_the_handbook_example():
    """§2.4.5.1 (2): 73 m/s at 11 km, 1,000 m layer -> 31.7 m/s from Table 2-77 (interpolated)."""
    assert wind.buildup(73.0, 1000.0) == pytest.approx(31.65, abs=1e-9)
    assert wind.buildup(70.0, 5000.0) == 56.0 and wind.buildup(95.0, 100.0) == 6.8     # table point, >= 90 row
    assert wind.buildup(50.0, 0.0) == 0.0


def test_synthetic_profile_shape():
    f = wind.synthetic(11e3, sin_gam=0.84)
    assert float(f(11e3)) == 73.0                                       # peaks on the envelope
    h = np.linspace(0.0, 20e3, 2001)
    assert np.all(f(h) <= wind.envelope(h) + 1e-9)                      # never above the envelope
    assert float(f(0.0)) == 0.0
    assert float(f(10e3)) == pytest.approx(73.0 - 0.85 * 0.84 * 31.65, abs=1e-6)
    ht = f.h_tangent_m                                                  # tangent line continuous with the buildup
    assert 6e3 <= ht < 11e3
    assert float(f(ht - 1e-3)) == pytest.approx(float(f(ht)), abs=1e-3)
    hl = np.linspace(100.0, ht, 50)                                     # straight line from the origin below it
    np.testing.assert_allclose(f(hl) / hl, float(f(ht)) / ht, rtol=1e-9)


def test_zero_wind_reproduces_the_nominal_flight():
    veh, mis = baseline_vehicle(), Mission()
    H0 = stage1.fly(veh, mis, 0.5948)
    Z = mq.fly_wind(veh, mis, H0, lambda h: 0.0)
    np.testing.assert_allclose(Z["alpha"], np.interp(Z["t"], H0["t"], H0["alpha_deg"]), atol=0.05)
    assert Z["q"].max() == pytest.approx(H0["q"].max(), rel=1e-4)


def test_headwind_raises_alpha_and_q():
    """Headwind (sign -1): γ_air drops below the held attitude -> α > 0, air speed and q rise."""
    veh, mis = baseline_vehicle(), Mission()
    H0 = stage1.fly(veh, mis, 0.5948)
    Hw = mq.fly_wind(veh, mis, H0, lambda h: 20.0 * min(h / 10e3, 1.0), sign=-1.0)
    k = Hw["t"] > 40.0
    assert np.all(Hw["alpha"][k] > 0) and Hw["q"].max() > H0["q"].max()


def test_gust_increment():
    assert mq.gust_alpha_deg(442.0, 9.0) == pytest.approx(np.degrees(np.arctan(9.0 / 442.0)))
