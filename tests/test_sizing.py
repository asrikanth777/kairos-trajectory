"""The mass-budget baseline (sizing.BUDGET, vehicle.from_budget) traces to the team workbook and maps as documented
(docs/mass_budget_2026-12-04.md; 12-10 sheet since 2026-12-10); the fixed fairing jettison time matches the ½ρV³ criterion on the baseline flight."""
from pathlib import Path

import pytest

from kairos import sizing
from kairos.vehicle import bare_vehicle, baseline_vehicle, charlie_vehicle, FAIRING_JETTISON_S2_S

ROOT = Path(__file__).resolve().parents[1]


def test_budget_traces_to_the_workbook():
    openpyxl = pytest.importorskip("openpyxl")
    wb = openpyxl.load_workbook(ROOT / sizing.BUDGET_XLSX, data_only=True)
    ms = wb["Mass Summary"]
    items = {}
    for tab in ("Payload", "Propulsion"):
        for r in wb[tab].iter_rows(min_row=5, values_only=True):
            if r[0] and r[10] is not None:
                items[r[0]] = r[10]
    b = sizing.BUDGET
    assert b["S1_prop"] == pytest.approx(items["PRP-ITEM-035"], abs=1e-6)   # 12-10 sheet: PRP-ITEM-012 left blank
    assert not items.get("PRP-ITEM-012")
    assert b["S2_prop"] == pytest.approx(items["PRP-ITEM-013"], abs=1e-6)
    assert sizing.B_HELIUM_KG == pytest.approx(items["PRP-ITEM-011"], abs=1e-6)
    assert sizing.B_FAIRING_SHEET_KG == pytest.approx(items["PAY-ITEM-004"], abs=1e-6)  # 2 x 87.5 on stage 2 (sheet)
    assert sizing.B_FAIRING_KG == pytest.approx(472.2)                                  # flown, Adi 2026-12-12
    assert sizing.B_ADAPTER_KG == pytest.approx(sum(items[f"PAY-ITEM-00{i}"] for i in (1, 2, 3)), abs=1e-6)
    assert sizing.B_PAYLOAD_KG == pytest.approx(items["PAY-ITEM-006"], abs=1e-6)
    assert b["S1_dry"] == pytest.approx(ms["B13"].value, abs=1e-6)
    assert b["S2_dry"] == pytest.approx(ms["C13"].value - sizing.B_FAIRING_SHEET_KG + ms["D13"].value + sizing.B_HELIUM_KG,
                                        abs=1e-6)
    assert sizing.B_GLOW_SHEET == pytest.approx(ms["I13"].value, abs=1e-6)
    assert b["GLOW"] == pytest.approx(ms["I13"].value + sizing.B_FAIRING_KG - sizing.B_FAIRING_SHEET_KG, abs=1e-6)
    assert not ms["B15"].value            # system margin blank in the workbook; none added (if filled, revisit)


def test_budget_vehicle_mass_closure_and_engines():
    v, c = baseline_vehicle(), charlie_vehicle()
    assert v.m0_1 == pytest.approx(sizing.BUDGET["GLOW"], abs=1e-6)      # sheet + fairing update, nothing else added
    assert v.fairing_kg == pytest.approx(sizing.B_FAIRING_KG)
    assert v.s1.engine == c.s1.engine                                    # engines are Charlie's (thrust, Isp)
    assert (v.s2.engine.thrust_N, v.s2.engine.c_ms) == (c.s2.engine.thrust_N, c.s2.engine.c_ms)
    assert v.s2.engine.min_throttle == 0.65                              # Archimedes floor (CDR config, 2026-12-10)
    assert bare_vehicle().s2_hardware_kg == pytest.approx(sizing.BUDGET["S2_dry"] - sizing.B_PAYLOAD_KG - sizing.B_ADAPTER_KG)
    assert c.s2_hardware_kg == pytest.approx(sizing.CH["S2_dry"] - sizing.PAYLOAD_KG - sizing.ADAPTER_KG)


@pytest.mark.slow
def test_fairing_jettison_time_matches_criterion_on_baseline():
    from kairos import flight
    F = flight.baseline()
    assert F["FAIR_T2_BASE"] == pytest.approx(FAIRING_JETTISON_S2_S, abs=0.1)
