"""Vehicle sizing inputs (CLAUDE.md: never edit without asking).

BUDGET (below) is the baseline since 2026-12-04; CH, Charlie's sizing, is kept for the regression tests and as the
source of the engine thrust and Isp.

Charlie Pluth's vehicle sizing, used unchanged.

Source: CODE_VS_EXCEL_NUMBERSAnalysis.csv (received 2026-10-23; values were hard-coded in AE443_Stage2Sim cell 2 and
moved here on the refactor). Masses [kg], Δv [m/s], thrust-to-weight [-] at stage ignition, burn times [s].
S2_dry includes payload (4,313 kg) and adapter (389 kg) — confirmed by Charlie 2026-10-23.
"""
CH = dict(S1_LCH4=85245.260, S1_LOX=306882.920, S2_wet=104240.160, S2_LCH4=23516.610, S2_LOX=70549.830,
          S2_dry=10173.720, S1_dV=4857.120, S2_dV=8328.930, S1_TWR0=1.464, S2_TWR0=0.871, GLOM=512445.960)
CH_TB1_S, CH_TB2_S = 178.723, 382.529      # Charlie's burn times (6 g, all propellant, one S2 burn)

PAYLOAD_KG = 4313.0
ADAPTER_KG = 389.0

# ---------------------------------------------------------------------------------------------------------------------
# Team bottom-up mass budget: the sizing basis since 2026-12-04 (Adi's decision). 12-10 sheet adopted 2026-12-10 (Adi:
# "12-10 vehicle set"); the 12-04 values are kept below as BUDGET_1204 for comparison.
# Source: data/inputs/LV_Mass_Costs_Budget_2026-12-10.xlsx (read-only; tests/test_sizing.py re-reads it). Masses [kg].
# Mapping to the model (as 2026-12-04, with the 12-10 sheet's changes):
#   * the fairing (PAY-ITEM-004, 2 x 87.5 kg, booked on stage-2 dry in the 12-10 sheet, "remove from dry mass when
#     jettison") is moved out of stage-2 dry and flown as the jettisoned fairing (Vehicle.fairing_kg);
#   * stage-2 helium (PRP-ITEM-011, "Propellant / Consumable") is not burned, so it is stage-2 dry mass;
#   * S2_dry includes payload (PAY-ITEM-006) and PAF (PAY-ITEM-001..003);
#   * stage-1 load = PRP-ITEM-035 (the 12-10 sheet leaves PRP-ITEM-012 blank and books the load on a new row);
#     the loads equal the CDR final sizing run's (449,997 kg), sized there with 4 % / 6 % ullage;
#   * GLOW is the sheet's total (Mass Summary I13); MGA computed in the sheet but not applied (B24), none added.
# Engines are not in the sheet's scope: thrust and Isp stay Charlie's (Vehicle.from_budget).
BUDGET_XLSX = "data/inputs/LV_Mass_Costs_Budget_2026-12-10.xlsx"
_B_S1_DRY = 14675.621739999999        # Mass Summary B13 (no fairing on stage 1 in the 12-10 sheet)
_B_S2_DRY_NO_PL = 5307.0877959        # Mass Summary C13 (incl. PAF and fairing, excl. payload and helium)
B_FAIRING_SHEET_KG = 2 * 87.5         # PAY-ITEM-004 as booked in the 12-10 sheet (qty 2 on stage 2): removed from S2 dry
B_FAIRING_KG = 472.2                  # fairing FLOWN (jettisoned): updated fairing mass, Adi 2026-12-12 (vehicle final);
                                      # the sheet still books 175 kg, so GLOW below = sheet total + (472.2 - 175)
B_PAYLOAD_KG = 4312.65                # PAY-ITEM-006
B_ADAPTER_KG = 801.2869000499999 + 461.84157064499993 + 169.91202520500002   # PAY-ITEM-001..003 (lower + upper PAFs)
B_HELIUM_KG = 55.5                    # PRP-ITEM-011
BUDGET = dict(S1_prop=339660.301543344,                                 # PRP-ITEM-035
              S1_dry=_B_S1_DRY,
              S2_prop=110336.732469267,                                 # PRP-ITEM-013
              S2_dry=_B_S2_DRY_NO_PL - B_FAIRING_SHEET_KG + B_PAYLOAD_KG + B_HELIUM_KG,
              GLOW=474347.89354851097 + B_FAIRING_KG - B_FAIRING_SHEET_KG)  # Mass Summary I13 + fairing update
B_GLOW_SHEET = 474347.89354851097     # Mass Summary I13 (12-10 sheet, 175 kg fairing)

# 12-04 sheet (data/inputs/LV_Mass_Costs_Budget_2026-12-04.xlsx), the baseline 2026-12-04 .. 2026-12-10.
BUDGET_1204 = dict(S1_prop=347274.4, S1_dry=15022.06994 - 2 * 308.3616, S2_prop=112520.1,
                   S2_dry=5283.5498959 + 4312.65 + 42.0, GLOW=484454.7698359, fairing=2 * 308.3616)
