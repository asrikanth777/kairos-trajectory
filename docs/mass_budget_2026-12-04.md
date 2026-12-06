# Sizing basis: team mass budget (2026-12-04)

**Decision (Adi, 2026-12-04):** the team's bottom-up `LV Mass Costs Budget.xlsx` replaces Charlie's PDR sizing as
the final sizing basis. Design decisions close 2026-12-06; analysis continues after. Stored read-only as
`data/inputs/LV_Mass_Costs_Budget_2026-12-04.xlsx`; code in `kairos.sizing.BUDGET`, `Vehicle.from_budget`,
`baseline_vehicle()`. Charlie's sizing stays as `charlie_vehicle()` for the regression tests (golden etc.).

**Stage split:** final for now (Adi 2026-12-05; was "Charlie not signed off" on 12-04). The propellant rows in the
workbook are still marked "tbu — mass budget/sim updates".

## Mapping (sourced = workbook cell; inferred = my reading, agreed with Adi)

| Model quantity | Value [kg] | Source |
|---|---|---|
| S1 propellant | 347,274.4 | PRP-ITEM-012 (sourced) |
| S1 dry | 14,405.35 | Mass Summary B13 15,022.07 − fairing (inferred: fairing moved, Adi 2026-12-04) |
| Fairing | 616.72 | PAY-ITEM-004 + 005; flown as `fairing_kg`, dropped 23.86 s after S2 ignition |
| S2 propellant | 112,520.1 | PRP-ITEM-013 (sourced) |
| S2 dry incl. payload, PAF, helium | 9,638.20 | C13 5,283.55 + payload 4,312.65 + helium 42 (helium as dry: inferred, it is not burned) |
| Payload / PAF | 4,312.65 / 1,433.04 | PAY-ITEM-006 / 001–003 (sourced) |
| GLOW | 484,454.77 | Mass Summary I13 (sourced); bookkeeping moved, no mass added |

Compared with Charlie: S1 propellant −11.4 %, S2 propellant +19.7 %, GLOW −5.5 %.

## Held unchanged (assumptions)

- Engines: Charlie's thrust (S1 7.357 MN, S2 0.890 MN) and Isp 341.8 / 365.0 s. The workbook lists the stage-2 engine
  as "Archimedes Vacuum, 900 kg (guessed)". Adi 2026-12-05: stage 2 is the Archimedes, and our S2 thrust / Isp are
  meant to be its values (closed).
- Liftoff T/W is now 1.549 (was 1.464); stage-2 ignition T/W 0.743 (was 0.871). Stage 1 no longer reaches the 6 g
  cap (burnout ≈ 5.5 g): full thrust to burnout.
- No system mass margin: the workbook's margin cell (Mass Summary B15) is blank. Several lines are 0 kg or "guess"
  (S1 thrust frame, S1 base heat shield, S1/S2 "dry tank" lines; LOx filters 4 × 100 kg; no S2 harness).
- Reserve 250 m/s, allowance 100 m/s, pad, launch period, parking orbit: unchanged.
- Fairing jettison time fixed at 23.86 s after S2 ignition for all days and variants (the 1,135 W/m² point on the
  Apr 6 baseline; `tests/test_sizing.py`).
- Dispersion MC dry-mass row: stage-2 "hardware" is S2 dry − payload − PAF = 3,892.5 kg (was 5,471.7), so the
  ±10 % stage-2 dry row is smaller in kg than before. PAF growth is not in the MC; see the PAF sweep (to redo).

## Code changes

- Pitch-over optimiser window: the old `baseline_kick` window (0.52–0.68 °/s) clipped the new optimum and returned
  87 m/s instead of 682 m/s. It now scans 0.50–1.40 °/s; Charlie's vehicle still gives 0.5948 °/s. `RATE_GRID`,
  `kick_bounded`'s default, the MC grid and the Stage1Impact / Stage2Sim notebook grids are widened to match.

## Status (2026-12-04 evening)

- run_all 16/17 ok (EngineOutSteered fails: compares with the old engine-out sweep, rerun Sunday). pytest 197 passed,
  2 failed (`test_engine_out_tables`, same reason).
- Further model fixes found while regenerating (each was a window or constant tuned to Charlie's vehicle):
  - Pitch-rate searches widened to 2.5 °/s (`ascent.RATE_GRID`, `BASELINE_RATE_SCAN`, MC, notebooks): the tornado's
    S1 thrust +5 % optimum is 1.78 °/s (above the 0.5–1.5 °/s Ares I range cited in docs/pitchover_2026-11-24.md).
  - Instant-kick baseline (engine-out studies): wide-scan fallback when the Stage2Sim window clips; 2.455° (was 1.362°).
  - `losses.dv_vehicle`: stage-2 rocket equation split at the fairing drop (waterfall closed to 18.9 m/s before).
  - `launch_period`: `ASCENT_ARC_DEG` 15.5 → 17.14°, `T_INS_S` 470.6 → 525.1 s (new), `TMI_LEAD_MIN` 0.76 → 0.744
    min; `scripts/missed_pass.py` and the LaunchPeriod notebook now read them (and the S2 burnout mass) from the model.
  - Notebook checks that pinned Charlie-era numbers now compare with the live model, or run on `charlie_vehicle()`
    where they test code (legacy_earth keeps the pre-11-28 burnout formula, wrong when the 6 g cap is never reached).

## Results (run_all 2026-12-04; sources in results/)

| Quantity | Charlie basis (2026-11-28) | Mass budget | Source |
|---|---|---|---|
| Apr 6 margin after TMI / beyond reserve / + allowance | +568 / +318 / +218 | **+682 / +432 / +332** | LaunchPeriod_daily |
| C3 11 (Apr 6 geometry) | +456 / +206 / +106 | **+569 / +319 / +219** | flight.baseline |
| Worst / best day beyond allowance | +183 Apr 28 / +316 May 16 | **+299 Apr 26 / +440 May 16** | LaunchPeriod_daily |
| Launch period | Apr 6 – May 23 (48 d) | unchanged | LaunchPeriod_daily |
| Daily windows | 142–185 min | 138–180 min | LaunchPeriod_daily |
| Pitch-over rate | 0.5948 °/s | 1.0391 °/s | Stage2Sim |
| Max-q | 35.8 kPa at T+62 s | **40.5 kPa at T+58 s** | Stage2Sim |
| MECO / fairing jettison / SECO-1 | T+178.7 / 201 / 470.6 s | T+158.2 / 186.1 / 525.1 s | Stage2Sim |
| TMI ignition – TECO | T+23:52 – 25:16 | T+24:23 – 25:46 | Stage2Sim |
| Fairing cost (617 kg) | not in baseline | 14.5 m/s | Stage2Sim F2 |
| RSS of adverse tornado rows | 284 m/s | 265 m/s | Sensitivity_tornado |
| S1 impact, Apr 6 | 1,433 km, 38.75 N 71.02 W | 1,116 km, 36.73 N 73.58 W | Stage1Impact |
| Closest S1 impact to land (period) | 121 km (Bermuda, May 13) | 201 km (US coast, Apr 6) | Stage1Impact |
| Days with impact within 200 nmi of a coast | 29 / 48 | 31 / 48 | Stage1Impact |

Tornado (m/s, adverse / favourable): S2 Isp ±2 % −180 / +180; S2 hardware ±10 % (±389 kg) −141 / +147; S1 Isp ±2 %
−91 / +90; S1 thrust ±5 % −90 / +76 (max-q 46.0 kPa at +5 %); S1 dry ±10 % −35 / +35; S2 thrust ±5 % −20 / +14;
C_D ±20 % −10 / +10. RSS 265 < worst-day margin beyond reserve (399, Apr 26) and < C3 11 beyond reserve (319).

Open-loop sensitivity (single runs, not in results/): with the stage-1 rate held at nominal, S1 thrust −3 % gives no
orbit and +3 % costs 343 m/s; Charlie's vehicle was similar (−3 % no orbit, +3 % −564 m/s). The MC's fixed bracket
stays pessimistic for the same reason as before.

## Dispersion MC (2026-12-04, `scripts/dispersions_mc.py`, seed 20261113, 5527 s; results/AE443_DispersionsPO_summary.csv)

Same setup as the 2026-11-28 pitch-over run (k = bound/σ, assumed). Margin after TMI [m/s]; probabilities count
no-orbit samples as failures.

| Case | Charlie basis (11-28) | Mass budget |
|---|---|---|
| Reopt k=3, Apr 6: mean / SD / −3σ | 568.6 / 94.8 / 303.7 | **682.0 / 87.6 / 440.0** |
| Reopt k=3, Apr 28: mean / −3σ | 533.8 / 269.0 | 648.8 / 406.8 |
| Reopt k=3, C3 11: mean / −3σ | 455.8 / 190.9 | 569.2 / 327.2 |
| Reopt P(< reserve + allowance) Apr 6 / Apr 28 / C3 11 | 0.8 / 1.6 / 13.3 % | **0.0 / 0.0 / 0.5 %** |
| Fixed k=3 no orbit | 6.7 % | 7.0 % |
| Fixed k=2 no orbit | 15.1 % | 15.7 % |
| Fixed k=3 P(< reserve + allowance) Apr 6 / Apr 28 / C3 11 | 38 / 43 / 57 % | 18 / 20 / 28 % |

Reading: with the rate re-optimised, −3σ is above reserve + allowance (350) on every case, including C3 11. The
fixed-rate thrust cliff is unchanged (no orbit below ≈ −3 % S1 thrust, same as Charlie's vehicle), so the bracket
question (Raptor 3 thrust dispersion, guidance update) still decides which policy applies.

## Redo later (Sunday)

Engine-out (steered sweep, tables, IIP), fairing sweep, PAF sweep (its 389 kg reference is now 1,433 kg),
`kairos.tanks` / tank pressure (still on Charlie's loads), slide figures, S1 footprint, requirements sheet, PP/disposal
if they use vehicle numbers.
