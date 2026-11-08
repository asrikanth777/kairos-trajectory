"""Engine-out tables (src/kairos/engine_out_tables.py): survivability logic and the envelope over limit settings."""
from pathlib import Path

import numpy as np
import pandas as pd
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
    r = eot.latest_fatal(T, [5.0, -5.0, -1.0], T_BO, 99.0, 0.0)      # fails at the last simulated time
    assert (r["lo"], r["hi"]) == (40.0, T_BO) and r["nonmono"] and "monotonic" in r["note"]
    assert r["est"] == pytest.approx(40.0 + 1.0 / 100.0 * (T_BO - 40.0))


@pytest.mark.skipif(not (SWEEP.exists() and REFINED.exists()), reason="engine-out run CSVs not present")
def test_envelope_monotonic_and_merge_keeps_best():
    SW, RF, RAW = eot.load_runs(SWEEP, REFINED)
    assert len(RAW) == len(SW)                                    # refined settings are a subset of the sweep's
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
              for p, s in (("steered headline", eot.HEADLINE), ("steered tightest", eot.LOW), ("steered loosest", eot.HIGH))}
    series["kick held (AE443_EngineOut)"] = ("gravity turn, nominal kick", held)
    crit = dict(zip(dict.fromkeys(surv.criterion), dict.fromkeys(surv.threshold_ms)))
    new = eot.survivability(series, {c: nominal[c] for c in cases}, crit, t_bo).round(4)
    for col in ("latest_fatal_conservative_s", "latest_fatal_estimate_s", "fatal_fraction_conservative"):
        np.testing.assert_allclose(new[col].to_numpy(float), surv[col].to_numpy(float), atol=1e-3, err_msg=col)
    assert list(new.policy) == list(surv.policy) and list(new.criterion) == list(surv.criterion)
