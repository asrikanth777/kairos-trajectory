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
# Team bottom-up mass budget: the sizing basis since 2026-12-04 (Adi's decision; docs/mass_budget_2026-12-04.md).
# Source: data/inputs/LV_Mass_Costs_Budget_2026-12-04.xlsx (read-only; tests/test_sizing.py re-reads it). Masses [kg].
# Mapping to the model (inferred, agreed with Adi 2026-12-04):
#   * the fairing (PAY-ITEM-004/005, booked on stage-1 dry in the sheet) is moved out of stage-1 dry and flown as the
#     jettisoned fairing (Vehicle.fairing_kg), dropped at the ½ρV³ point during the stage-2 burn;
#   * stage-2 helium (PRP-ITEM-011, "Propellant / Consumable" in the sheet) is not burned, so it is stage-2 dry mass;
#   * S2_dry includes payload (PAY-ITEM-006) and PAF (PAY-ITEM-001..003), as Charlie's S2_dry did;
#   * GLOW is the sheet's total (Mass Summary I13): only the bookkeeping moves, no mass is added or removed;
#   * the sheet's system mass margin (Mass Summary B15) is blank, i.e. 0 %; none is added here.
# Engines are not in the sheet's scope: thrust and Isp stay Charlie's (Vehicle.from_budget). The sheet names the stage-2
# engine "Archimedes Vacuum"; Adi 2026-12-05: stage 2 is the Archimedes, and the S2 thrust/Isp used here are meant to be
# its values. The stage split is final for now (Adi 2026-12-05), and the PAF rows are final as booked.
BUDGET_XLSX = "data/inputs/LV_Mass_Costs_Budget_2026-12-04.xlsx"
_B_S1_DRY_BOOKED = 15022.06994        # Mass Summary B13 (incl. fairing)
_B_S2_DRY_NO_PL = 5283.5498959        # Mass Summary C13 (incl. PAF, excl. payload and helium)
B_FAIRING_KG = 2 * 308.3616           # PAY-ITEM-004 + 005
B_PAYLOAD_KG = 4312.65                # PAY-ITEM-006
B_ADAPTER_KG = 801.2869000499999 + 461.84157064499993 + 169.91202520500002   # PAY-ITEM-001..003 (lower + upper PAFs)
B_HELIUM_KG = 42.0                    # PRP-ITEM-011
BUDGET = dict(S1_prop=347274.4,                                         # PRP-ITEM-012
              S1_dry=_B_S1_DRY_BOOKED - B_FAIRING_KG,
              S2_prop=112520.1,                                         # PRP-ITEM-013
              S2_dry=_B_S2_DRY_NO_PL + B_PAYLOAD_KG + B_HELIUM_KG,
              GLOW=484454.7698359)                                      # Mass Summary I13
