"""Tank head (src/kairos/tanks.py): Charlie's tank tables and the head history built from Stage2Sim."""
from pathlib import Path

import numpy as np
import pytest

from kairos import tanks

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "inputs"
CH = dict(S1_LCH4=85245.260, S1_LOX=306882.920, S2_LCH4=23516.610, S2_LOX=70549.830)


@pytest.fixture(scope="module")
def tables():
    return tanks.load_tables(DATA)


def test_tables_monotonic_and_joined(tables):
    for k, (V, h) in tables.items():
        assert (np.diff(V) > 0).all() and (np.diff(h) > 0).all(), k
    assert tables["S1_CH4"][0][0] == 0.0 and tables["S1_LOX"][1][0] == 0.0
    assert tables["S2_CH4"][0][0] == pytest.approx(0.41125, abs=1e-4)


def test_densities_round_trip(tables):
    """m0 / rho reproduces each table's full volume (per-stage LOX density)."""
    res = tanks.check_densities(CH, tables, tol_m3=1e-4)
    assert res["S1_LOX"][0] == pytest.approx(1123.0, abs=0.01)
    assert res["S2_LOX"][0] == pytest.approx(1122.9, abs=0.01)
    for k in ("S1_CH4", "S2_CH4"):
        assert res[k][0] == pytest.approx(447.4, abs=0.01)


def test_h_of_V_bounds(tables):
    V, h = tables["S2_LOX"]
    assert tanks.h_of_V(tables["S2_LOX"], V[-1]) == pytest.approx(h[-1])
    with pytest.raises(ValueError):
        tanks.h_of_V(tables["S2_LOX"], V[0] * 0.5, "S2_LOX")
    with pytest.raises(ValueError):
        tanks.h_of_V(tables["S2_LOX"], V[-1] * 1.01, "S2_LOX")


def test_history_against_flight(tables):
    from kairos import flight
    from kairos.mission import Mission
    from kairos.sizing import CH
    from kairos.vehicle import charlie_vehicle
    g = flight.baseline(charlie_vehicle(), Mission())   # kairos.tanks is still built on Charlie's loads (CH)
    df = tanks.history(g, tables, dt=0.5)
    s1, asc, tmi = (df[df.phase == p] for p in ("S1 burn", "S2 ascent", "TMI"))
    assert s1.n_axial.iloc[0] == pytest.approx(CH["S1_TWR0"], abs=1e-3)
    for k in tanks.TANKS:
        assert s1[f"{k}_h_m"].iloc[0] == pytest.approx(tables[k][1][-1], rel=1e-6)
    assert s1.S1_CH4_V_m3.iloc[-1] == pytest.approx(0.0, abs=1e-6)
    assert np.allclose(s1.S2_LOX_h_m, tables["S2_LOX"][1][-1])
    assert df.n_axial.max() == pytest.approx(6.0, abs=1e-6)
    left = tmi.S2_CH4_V_m3.iloc[-1] * tanks.RHO["S2_CH4"] + tmi.S2_LOX_V_m3.iloc[-1] * tanks.RHO["S2_LOX"]
    assert left == pytest.approx(g["y_end"][4] - g["veh"].mf_2, rel=1e-9)
    assert asc.t_s.iloc[0] == pytest.approx(g["t_ign_s2"]) and tmi.t_s.iloc[0] == pytest.approx(g["t_tmi_ign"])
    assert np.allclose(np.diff(asc.t_phase_s.values[:-1]), 0.5)
