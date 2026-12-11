"""kairos.prop_effects traces to the propulsion hand calcs and books mass consistently (docs/prop_effects_2026-12-07.md)."""
from dataclasses import replace
from pathlib import Path

import pytest

from kairos import flight, prop_effects as pe
from kairos.vehicle import bare_vehicle, baseline_vehicle

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def wb():
    openpyxl = pytest.importorskip("openpyxl")
    return openpyxl.load_workbook(ROOT / pe.HANDCALC_XLSX, data_only=True)


def test_inputs_trace_to_the_sheet(wb):
    i, p, b = wb["Inputs"], wb["Properties"], wb["Boiloff"]
    hc = pe.HandCalc()
    pairs = [(hc.rho_lox, p["B7"]), (hc.rho_ch4, p["B8"]), (hc.R_o2, i["B9"]), (hc.R_ch4, i["B10"]),
             (hc.p_s1_lox_Pa / 1e5, i["B64"]), (hc.p_s1_ch4_Pa / 1e5, i["B65"]),
             (hc.p_s2_lox_Pa / 1e5, i["B66"]), (hc.p_s2_ch4_Pa / 1e5, i["B67"]),
             (hc.T_ull_lox_K, i["B69"]), (hc.T_ull_ch4_K, i["B135"]),
             (pe.SHEET_COLLAPSE["collapse_lox"], i["B70"]), (pe.SHEET_COLLAPSE["collapse_ch4"], i["B71"]), (hc.mr1, i["B32"]), (hc.mr2, i["B33"]),
             (hc.cdT_steel_Jkg / 1e3, i["B17"]), (hc.m_hw_lox_kg, i["B96"]), (hc.m_hw_ch4_kg, i["B97"]),
             (hc.hfg_lox_Jkg / 1e3, p["B10"]), (hc.hfg_ch4_Jkg / 1e3, p["B11"]),
             (hc.q_orbit_lox_W / 1e3, b["E51"]), (hc.q_orbit_ch4_W / 1e3, b["D51"]), (hc.t_coast_s / 60, i["B44"])]
    for mine, cell in pairs:
        assert mine == pytest.approx(cell.value, rel=1e-12), cell.coordinate
    assert (hc.collapse_lox, hc.collapse_ch4) == (1.0, 1.0)   # team update 2026-12-10 overrides B70 / B71
    assert i["B68"].value == 0          # all-autogenous S2 burns; a helium share would need the sheet's E5 helium term


def test_reproduces_the_sheet_on_its_own_loads(wb):
    """The sheet refers the gas to the propellant burned (its Charlie-era loads); same equation here."""
    f, i, fl = pe.fractions(replace(pe.HandCalc(), **pe.SHEET_COLLAPSE)), wb["Inputs"], wb["Flow"]
    for st, m, mr, cells in (("S1", i["B36"].value, i["B32"].value, ("B17", "B18")),
                             ("S2", i["B41"].value + i["B42"].value, i["B33"].value, None)):
        gox, gch4 = f[st][0] * m * mr / (1 + mr), f[st][1] * m / (1 + mr)
        if cells:
            ref = fl[cells[0]].value, fl[cells[1]].value
        else:
            ref = fl["C17"].value + fl["D17"].value, fl["C18"].value + fl["D18"].value
        assert (gox, gch4) == pytest.approx(ref, rel=1e-9)
    sheet_chill = pe.HandCalc(chill_lox_kg=None, chill_ch4_kg=None)        # baseline uses 5 + 5 kg since 2026-12-10
    assert pe.chilldown_kg(sheet_chill) == pytest.approx(wb["Coast_Restart"]["B31"].value, rel=1e-12)
    assert pe.chilldown_kg() == 10.0
    assert pe.coast_boiloff_kg(vented=True) == pytest.approx(wb["Boiloff"]["D52"].value + wb["Boiloff"]["E52"].value,
                                                             rel=1e-12)
    assert pe.coast_boiloff_kg() == 0.0


@pytest.mark.parametrize("load_mr", [None, 3.6, 3.0, 4.0])
def test_stage_split_closes(load_mr):
    s = pe.stage_split(347274.4, 3.6, 0.004, 0.012, load_mr=load_mr)
    assert s["burned"] + s["gas"] + s["stranded"] == pytest.approx(347274.4, rel=1e-12)
    assert s["stranded"] >= -1e-6
    if load_mr is None:
        assert s["stranded"] == pytest.approx(0.0, abs=1e-6)


def test_booking_keeps_glow_and_defaults_change_nothing():
    v = bare_vehicle()
    assert baseline_vehicle() == pe.apply(v)          # the baseline is the bare vehicle with the effects booked
    assert v.s2_coast_dump_kg == 0.0
    w = pe.apply(v)
    e = pe.effects(v)
    assert w.m0_1 == pytest.approx(v.m0_1, abs=1e-6)
    assert w.mf_1 - v.mf_1 == pytest.approx(e["s1_unusable"], abs=1e-6)
    assert w.mf_2 - v.mf_2 == pytest.approx(e["s2_unusable"], abs=1e-6)
    assert w.s2_coast_dump_kg == pytest.approx(pe.chilldown_kg())
    assert w.s1.engine == v.s1.engine and w.s2.engine == v.s2.engine


def test_nominal_margin_with_effects():
    """Apr 6 (Mission() defaults, 12-10 basis with the 35 kPa throttle): booking the effects (collapse factors 1.0,
    chilldown 5 + 5 kg) costs 178.1 m/s after TMI (181.2 on the 12-04 basis with the sheet's 26.5 kg chilldown)."""
    F0 = flight.baseline(bare_vehicle())
    F1 = flight.baseline()
    assert F1["mrg"] - F0["mrg"] == pytest.approx(-178.1, abs=1.0)
    assert F1["mrg"] == pytest.approx(F1["mrg_res"])        # reserve 0 since 2026-12-10
