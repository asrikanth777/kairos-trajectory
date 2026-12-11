# Vehicle geometry and tanks from the CDR sizing run — 2026-12-09

**Decision (Adi 2026-12-09):** "use our model, but the geometry and tank details use this [the CDR sizing run], these
are updated." The trajectory model and the mass budget (`kairos.sizing.BUDGET`) stay the baseline. Stack geometry,
tank shapes and the engine layout come from the CDR run (`CDR LV Sizing Preliminary/20261209_164850_222754_configured/`,
copied to `data/inputs/CDR_geometry_2026-12-09/`, read by `src/kairos/geometry.py`).

Tags: *(src)* read from the CDR files · *(derived)* computed here from them · *(assumed)* my choice, flagged ·
*(run)* code output.

## 1. What the CDR run gives (and what is not used)

| Item | Value | |
|---|---|---|
| Stack | 64.198 m at 4.5 m (L/D 14.3): S1 engine section 3.1, tanks 28.571, fwd skirt 2.0; interstage 1.0; S2 engine section 4.5, tanks 9.928, fwd skirt 2.0; fairing 13.1 (nose 4.585) | *(src)* |
| Tanks | 2:1 ellipsoidal domes (1.125 m), common bulkhead bulging aft, LOX forward. Barrels: S1 CH4 11.429 / LOX 14.892 m, S2 CH4 4.181 / LOX 3.496 m. Volumes S1 181.77 / 260.70, S2 66.50 / 79.46 m³ (4 % / 6 % ullage on the CDR loads) | *(src)* |
| Engine ring (S1) | 3 engines at r = 1.166 m | *(src)* |
| CP | 3.057 m from the nose (subsonic cone, 2/3 nose length; no body lift) | *(src)* |
| Not used | CDR masses (GLOW 496.8 t; dry 16,000 / 5,500 kg, no PAF or fairing line), its engine model (S1 SL/vac Isp), constant C_D 0.6, 32 kPa max-q throttle, Mar 20 – May 10 window, pad 28.5°, prescribed boil-off/chilldown, autogenous gas | Adi: our model |

## 2. What changed in the code

- **`kairos.geometry`** (new): stations, exact V(h) and liquid first moment for each tank, CG of a `Vehicle` during the
  stage-1 burn. Checks *(run, `tests/test_geometry.py`)*: h(V) reproduces the CDR fluid-column tables to < 0.04 mm
  (all three files, both propellants); liquid centroids match the CDR mass-property file to 10⁻⁴ m; with the CDR
  masses the stack CG is 38.282 m at ignition (CDR 38.282) and 22.503 m at burnout once the CDR's 1,447 kg of
  ullage/autogenous gas is added back (CDR 22.501).
- **`kairos.tanks` / `scripts/tank_pressure.py`**: tank tables from `geometry.tables()`. The budget loads fit both
  stages, so the stage-2 barrel stretch (assumed 2026-12-05) is gone. Charlie's tables stay for the regression tests.
- **`kairos.trim`**: stack, CP, ring radius, body-crossflow centroid from `geometry`; CG from `geometry.cg_curve()`
  (budget masses) instead of the linear 38.89 → 22.65 m; pivot at the top of the S1 engine section.
- **`scripts/lifetime.py`, `scripts/pp_longterm.py`**: upper-stack length 16.43 + 8.52 = 24.94 m (was 23.3 m read off
  the Charlie-era figure); tumbling area 96.1 m² (was 90.3).
- Figures: `docs/figures/vehicle_layout_cdr_2026-12-09.png`, `engine_layout_s1_/s2_cdr_2026-12-09.png` (CDR plots;
  their CG markers are for the CDR masses, not the budget). The old `vehicle_layout.png` / `engine_layout.png` are
  Charlie-era, kept for the record.

## 3. Assumptions for the budget vehicle's CG

1. Stage dry masses at mid-body of each stage, payload at 0.45 of the fairing length: the CDR run's allocations
   (`dry_cg_fraction` 0.5, `payload_fairing_cg_fraction` 0.45) *(src; assumed by the CDR run, not CAD)*.
2. PAF (1,433 kg) at the top of the stage-2 forward skirt (fairing base) *(assumed; CDR has no PAF line)*.
3. Fairing (617 kg) at its shell surface centroid, 5.59 m above its base *(derived from the cone-cylinder shell)*.
4. Stage-2 hardware = budget S2 dry − payload − PAF (3,892.5 kg incl. helium) at the CDR S2 dry station.
5. Propellant split at O/F 3.6 / 3.0, densities 447.4 / 1123.0 / 1122.9 kg/m³ (same in Charlie's and the CDR run);
   liquid settled aft, both tanks of a stage draining together; no ullage or autogenous gas (our model).
6. Gimbal pivot at the top of the 3.1 m S1 engine section, 61.10 m from the nose *(assumed; not in the CDR files)*.

## 4. Results that moved *(run)*

| Quantity | Before (Charlie-era geometry) | Now (CDR geometry) |
|---|---|---|
| Tank head, S1 CH4 / LOX (liftoff) | 74.6 / 265.9 kPa | 74.6 / 265.9 kPa (S1 tanks identical in shape) |
| Tank head, S2 CH4 / LOX (MECO, n 5.469) | 105.8 / 311.7 kPa (barrel stretch) | **104.5 / 309.3 kPa** |
| CG ignition → burnout | 38.89 → 22.65 m, linear | 38.19 → 21.77 m; 37.3 m at 40 % used (linear: 31.6) |
| Engine-out worst trim (headline steering) | 2.72° of 5.8° | **3.80°** (C_N +30 %: 4.51°; CG +2 m: 4.56°) |
| Gimbal-trimmable q·α at max-q, 3 engines / 1 out | 1,311 / 701 kPa·deg | **919 / 463 kPa·deg** |
| Pitch-over onset gimbal / peak trim | 1.06° / 0.15° | 1.09° / 0.17° |
| Lifetime tumbling, 250 km (MSIS F10.7 70 … 180) | 34.1 … 14.2 d (median 24.8) | 32.1 … 13.3 d (median 23.3) |
| Lifetime tumbling, 200 km | 5.1 … 3.1 d | 4.8 … 2.9 d |

Why the trim grows: with the real tank order the CG stays aft (≈ 38 m) for the first third of the burn, through
max-q, instead of moving forward linearly. That lengthens the aerodynamic lever (x_cg − x_cp) and shortens the gimbal
arm (x_pivot − x_cg). The 95 % KSC design-wind q·α (367 kPa·deg, `kairos.wind`) still fits inside both allowables, but
with one engine out the margin is now 463 vs 367 instead of 701 vs 367.

Unchanged: every trajectory number (margins, timeline, max-q, engine-out survivability, dispersions, IIP): S_ref was
already 4.5 m and the masses are the budget's. `pytest`: 222 passed before the PP rerun.

## 5. Flags from the CDR folder (not acted on)

- **S2 tank loads in the CDR run miss the worst case.** Its `stage2_load_history.csv` covers only the S2 burn
  (12.9 / 38.6 kPa). The design case is full S2 tanks under the stage-1 acceleration at MECO (104.5 / 309.3 kPa
  here). Structures should not take 38.6 kPa.
- **32 kPa max-q throttle** in the CDR ascent: if that is a structures allowable, it is the q limit we have been
  asking for; our baseline has none (40.5 kPa windless, 48.1 kPa in a 95 % headwind).
- **CDR masses have no PAF or fairing line**; its stability notes say "No new fairing mass added". If the CDR masses
  are ever adopted, settle that first (Apr 6 beyond reserve + allowance +106 vs −392 m/s, scratch run 2026-12-09).
- **Archimedes entry** (envelope 2.2 m, gimbal 8°, engine section 4.5 m) equals the Merlin Vac entry in the same config:
  possibly copied; ask propulsion.
- **Static margin** −7.8 to −2.7 cal is a cone-only screening (no body lift); the controllability notebook should
  use the C_N model with body crossflow (as `kairos.trim`), not the CDR CP.
- The pad-clearance statements in `docs/pitchover_2026-11-24.md` and `docs/engine_out_pitchover_2026-11-24.md` use the
  65.13 m stack (base passes it at T+5.3 s); with 64.20 m the base clears slightly earlier. Text only; no code uses it.
- PP / lifetime area keeps the old definition (upper stage + payload envelope). After separation the disposed object
  is the stage + PAF only (16.4 m, ≈ 66 m² tumbling): a smaller area, not changed here.

## 6. Open

- Pivot station (propulsion / layout). Dry-mass stations from mass properties (structures) instead of mid-body.
- Re-check `docs/figures` use in slides: replace the Charlie-era layout figures with the CDR ones.
