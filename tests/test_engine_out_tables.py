"""Engine-out tables (src/kairos/engine_out_tables.py): survivability logic and the envelope over limit settings."""
from pathlib import Path

import numpy as np
import pandas as pd

# The stored engine-out artifacts (results/AE443_EngineOut*) predate the 2026-12-10 headline change (q·α 200 -> 400).
OLD_HEADLINE = ("200", 20.0)
import pytest

from kairos import engine_out_steer as es
from kairos import engine_out_tables as eot

ROOT = Path(__file__).resolve().parents[1]
SWEEP, REFINED = ROOT / "results" / "AE443_EngineOutSteered_sweep.csv", ROOT / "results" / "AE443_EngineOutSteered_refined.csv"
T, T_BO = [10.0, 20.0, 40.0], 178.7
nan = np.nan


def test_programs_match_steer_module():
    assert eot.PROGRAMS == es.PROGRAMS


def test_latest_fatal_interpolates_across_bracket():
    r = eot.latest_fatal(T, [-100.0, 100.0, 300.0], T_BO, 500.0, 0.0)
    assert (r["cons"], r["lo"], r["hi"]) == (20.0, 10.0, 20.0)
    assert r["est"] == pytest.approx(15.0) and not r["nonmono"]


def test_latest_fatal_no_orbit_lower_point():
    r = eot.latest_fatal(T, [nan, nan, 300.0], T_BO, 500.0, 0.0)
    assert r["cons"] == 40.0 and np.isnan(r["est"]) and "no orbit" in r["note"]


def test_latest_fatal_all_survive_and_nominal_fails():
    r = eot.latest_fatal(T, [10.0, 20.0, 30.0], T_BO, 50.0, 0.0)
    assert r["cons"] == 10.0 and np.isnan(r["est"]) and r["lo"] == 0.0
    r = eot.latest_fatal(T, [10.0, 20.0, 30.0], T_BO, 50.0, 100.0)
    assert r["cons"] == T_BO and "nominal" in r["note"]


def test_latest_fatal_runs_to_meco_and_flags_non_monotonic():
    r = eot.latest_fatal(T, [5.0, -5.0, -1.0], T_BO, 99.0, 0.0)
    assert (r["lo"], r["hi"]) == (40.0, T_BO) and r["nonmono"] and "monotonic" in r["note"]
    assert r["est"] == pytest.approx(40.0 + 1.0 / 100.0 * (T_BO - 40.0))


def test_margin_map_interpolates_and_masks():
    m = eot.margin_map([500.0, 600.0], T, [700.0, 500.0, 300.0], 100.0, [5.0, 10.0, 30.0, 70.0, 100.0, 120.0])
    np.testing.assert_allclose(m[0], [nan, -200.0, 100.0, 350.0, 500.0, nan])
    np.testing.assert_allclose(m[1] - m[0], [nan, 100, 100, 100, 100, nan])
    with pytest.raises(ValueError):
        eot.margin_map([500.0], T, [nan, 500.0, 300.0], 100.0, [20.0])
    m2 = eot.margin_map([500.0, 600.0], T, [[700.0, 500.0, 300.0], [600.0, 400.0, 200.0]], 100.0, [10.0, 30.0])
    np.testing.assert_allclose(m2, [[-200.0, 100.0], [0.0, 300.0]])


def test_loss_by_inclination_linear():
    L = eot.loss_by_inclination([50.0, 30.0, 40.0], 50.0, [100.0, 50.0], 30.0, [80.0, 40.0])
    np.testing.assert_allclose(L, [[100.0, 50.0], [80.0, 40.0], [90.0, 45.0]])


GAP = ROOT / "results" / "AE443_EngineOutSteered_gapruns.csv"


@pytest.mark.skipif(not (SWEEP.exists() and REFINED.exists() and GAP.exists()), reason="engine-out run CSVs not present")
def test_inclination_interpolation_predicts_apr28():
    """The per-day map interpolates the loss in inclination between Apr 6 (54.6°) and May 16 (28.45°); Apr 28 (51.2°, simulated) is predicted to within 0.5 m/s."""
    old = pd.read_csv(ROOT / "results" / "AE443_EngineOut_sweep.csv")
    nominal = old[old.policy == "nominal"].set_index("case").margin_after_TMI_ms.to_dict()
    _, _, RAW = eot.load_runs(SWEEP, REFINED)
    L = eot.engine_out_loss(RAW, nominal, setting=OLD_HEADLINE, cases=["Apr 6", "Apr 28"])
    G = eot.load_gapruns(GAP)
    Z = G[(G.t_detect == 0) & (G.alpha_rate == 0)]
    nom16 = float(Z[Z.job == "nominal"].margin.iloc[0])
    L16 = [nom16 - eot.best(Z, "May 16", tf, *OLD_HEADLINE).margin for tf in eot.T_FAILS]
    inc = {d: float(Z[Z.case == d].inc_deg.iloc[0]) for d in ("Apr 6", "May 16")}
    daily = pd.read_csv(ROOT / "results" / "AE443_LaunchPeriod_daily.csv").set_index("date")
    pred = eot.loss_by_inclination([daily.loc["2033-04-28", "inc_deg"]], inc["Apr 6"], L.loc["Apr 6"], inc["May 16"], L16)
    assert np.abs(pred[0] - L.loc["Apr 28"].to_numpy()).max() < 0.5


@pytest.mark.skipif(not (SWEEP.exists() and REFINED.exists()), reason="engine-out run CSVs not present")
def test_engine_out_loss_day_independent():
    """The per-day map rests on this: the loss is the same for Apr 6, Apr 28 and C3 11 to within 2 m/s."""
    old = pd.read_csv(ROOT / "results" / "AE443_EngineOut_sweep.csv")
    nominal = old[old.policy == "nominal"].set_index("case").margin_after_TMI_ms.to_dict()
    _, _, RAW = eot.load_runs(SWEEP, REFINED)
    L = eot.engine_out_loss(RAW, nominal)
    assert np.isfinite(L.to_numpy()).all() and (np.diff(L.to_numpy(), axis=1) < 0).all()
    assert (L.max() - L.min()).max() < 2.0


@pytest.mark.skipif(not (SWEEP.exists() and REFINED.exists()), reason="engine-out run CSVs not present")
def test_envelope_monotonic_and_merge_keeps_best():
    SW, RF, RAW = eot.load_runs(SWEEP, REFINED)
    assert len(RAW) == len(SW)
    m = SW.merge(RF, on=eot.KEY).merge(RAW, on=eot.KEY)
    assert (m.margin.fillna(-1e9) >= np.maximum(m.margin_x.fillna(-1e9), m.margin_y.fillna(-1e9)) - 1e-9).all()
    for c in SW.case.unique():
        for tf in eot.T_FAILS:
            for q in eot.QA_SET:
                ms = [eot.best(RAW, c, tf, q, a)["rank"] for a in eot.AM_SET]
                assert np.all(np.diff(ms) >= 0)
            ms = [eot.best(RAW, c, tf, q, 30.0)["rank"] for q in eot.QA_SET]
            assert np.all(np.diff(ms) >= 0)


@pytest.mark.skipif(not (SWEEP.exists() and REFINED.exists()), reason="engine-out run CSVs not present")
def test_survivability_csv_reproduced():
    """The committed survivability CSV (written by AE443_EngineOutSteered) follows from the run CSVs."""
    surv = pd.read_csv(ROOT / "results" / "AE443_EngineOut_survivability.csv")
    old = pd.read_csv(ROOT / "results" / "AE443_EngineOut_sweep.csv")
    _, _, RAW = eot.load_runs(SWEEP, REFINED)
    t_bo = float(surv.t_burn_nominal_s.iloc[0])
    cases = list(dict.fromkeys(surv.case))
    nominal = old[old.policy == "nominal"].set_index("case").margin_after_TMI_ms.to_dict()
    held = {c: [float(r.margin_after_TMI_ms) if r.orbit else nan
                for r in old[(old.case == c) & (old.policy == "kick held")].set_index("t_fail_s").loc[eot.T_FAILS].itertuples()]
            for c in cases}
    series = {p: (eot.set_lab(s), {c: [eot.best(RAW, c, tf, *s).margin for tf in eot.T_FAILS] for c in cases})
              for p, s in (("steered headline", OLD_HEADLINE), ("steered tightest", eot.LOW), ("steered loosest", eot.HIGH))}
    series["kick held (AE443_EngineOut)"] = ("gravity turn, nominal kick", held)
    crit = dict(zip(dict.fromkeys(surv.criterion), dict.fromkeys(surv.threshold_ms)))
    new = eot.survivability(series, {c: nominal[c] for c in cases}, crit, t_bo).round(4)
    for col in ("latest_fatal_conservative_s", "latest_fatal_estimate_s", "fatal_fraction_conservative"):
        np.testing.assert_allclose(new[col].to_numpy(float), surv[col].to_numpy(float), atol=1e-3, err_msg=col)
    assert list(new.policy) == list(surv.policy) and list(new.criterion) == list(surv.criterion)
