"""kairos.launch_period reproduces results/AE443_LaunchPeriod_daily.csv (written by the AE443_LaunchPeriod notebook)."""
import datetime as dtm
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from kairos import launch_period as lp
from kairos.ephemeris import ensure_kernel
from kairos.transfer import EPHEMERIS

DAILY = Path(__file__).resolve().parents[1] / "results" / "AE443_LaunchPeriod_daily.csv"


@pytest.fixture(scope="module")
def daily():
    ensure_kernel(EPHEMERIS)
    return pd.read_csv(DAILY)


def _row(day):
    r = lp.day_solution(day)
    sc, _ = lp.window_scan(r)
    lo, hi = lp.window_bounds(sc, lp.WINDOW_BUDGET_MS)
    rlo, rhi = lp.window_bounds(sc, None)
    return r, hi - lo, rhi - rlo


@pytest.mark.parametrize("ds", ["2033-04-06", "2033-04-28", "2033-05-16", "2033-05-23", "2033-03-20"])
def test_days_match_csv(daily, ds):
    c = daily.set_index("date").loc[ds]
    r, w, wr = _row(dtm.date.fromisoformat(ds))
    assert r["utc"].strftime("%H:%M:%S") == c.launch_UTC
    assert r["pass_"] == c["pass"]
    assert round(r["coast"], 1) == pytest.approx(c.coast_min, abs=1e-9)
    assert round(r["inc"], 2) == pytest.approx(c.inc_deg, abs=1e-9)
    assert round(r["m_all"]) == c.margin_beyond_reserve_allowance_ms
    assert r["in_period"] == bool(c.in_period)
    if c.in_period:
        assert round(w) == c.window_min and round(wr) == c.window_range_limited_min


@pytest.mark.slow
def test_all_days_match_csv(daily):
    for _, c in daily.iterrows():
        r, w, wr = _row(dtm.date.fromisoformat(c.date))
        assert r["utc"].strftime("%H:%M:%S") == c.launch_UTC, c.date
        assert round(r["coast"], 1) == pytest.approx(c.coast_min, abs=1e-9), c.date
        assert round(r["m_all"]) == c.margin_beyond_reserve_allowance_ms, c.date
        assert r["in_period"] == bool(c.in_period), c.date
        if c.in_period:
            assert round(w) == c.window_min and round(wr) == c.window_range_limited_min, c.date


@pytest.mark.slow
def test_converged_opportunities_reproduce_day_solution(daily):
    """Choosing the shortest coast >= 5 min (flight azimuth in range) among the separately converged opportunities
    gives the day_solution launch time on every in-period day."""
    for _, c in daily[daily.in_period].iterrows():
        ops = lp.converged_opportunities(dtm.date.fromisoformat(c.date))
        ok = [o for o in ops if o["flight_ok"] and o["coast_min"] >= lp.MIN_COAST_MIN]
        p = min(ok, key=lambda o: o["coast_min"])
        assert p["utc"].strftime("%H:%M:%S") == c.launch_UTC, c.date
        assert round(p["coast_min"], 1) == pytest.approx(c.coast_min, abs=1e-9), c.date


def test_tmi_lead_matches_flight():
    """TMI_LEAD_MIN = impulsive point - finite-burn ignition on the baseline flight, to 0.01 min."""
    from kairos import flight
    F = flight.baseline()
    lead_min = (F["phi_imp"] - F["phi_ign"]) / F["n_orb"] / 60
    assert lead_min == pytest.approx(lp.TMI_LEAD_MIN, abs=0.01)
    assert np.degrees(F["phi_ins"]) == pytest.approx(lp.ASCENT_ARC_DEG, abs=0.01)
    assert F["t_seco"] == pytest.approx(lp.T_INS_S, abs=0.1)
