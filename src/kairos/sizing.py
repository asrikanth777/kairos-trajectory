"""Charlie Pluth's vehicle sizing, used unchanged (CLAUDE.md: never edit without asking).

Source: CODE_VS_EXCEL_NUMBERSAnalysis.csv (received 2026-10-23; values were hard-coded in AE443_Stage2Sim cell 2 and
moved here on the refactor). Masses [kg], Δv [m/s], thrust-to-weight [-] at stage ignition, burn times [s].
S2_dry includes payload (4,313 kg) and adapter (389 kg) — confirmed by Charlie 2026-10-23.
"""
CH = dict(S1_LCH4=85245.260, S1_LOX=306882.920, S2_wet=104240.160, S2_LCH4=23516.610, S2_LOX=70549.830,
          S2_dry=10173.720, S1_dV=4857.120, S2_dV=8328.930, S1_TWR0=1.464, S2_TWR0=0.871, GLOM=512445.960)
CH_TB1_S, CH_TB2_S = 178.723, 382.529      # Charlie's burn times (6 g, all propellant, one S2 burn)

PAYLOAD_KG = 4313.0
ADAPTER_KG = 389.0
