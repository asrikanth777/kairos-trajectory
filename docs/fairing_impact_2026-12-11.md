# Payload-fairing impact (drop zone), 2026-12-11

Dec 11, 2026 · Adi. Builds the analysis planned in `docs/plan_fairing_impact_2026-12-11.md` with the decisions below.
Numbers in §4 are **copied from the generated file** `results/AE443_FairingImpact_table.md` (made by
`scripts/fairing_impact.py` from `results/AE443_FairingImpact_summary.json`); regenerate, don't retype.

Files:
- `src/kairos/fairing_impact.py`: jettison state, separation, ballistic fall with drag and wind, land distance.
- `scripts/fairing_impact.py`: all 48 days of the period, 3 β, both halves, 16 wind directions (≈ 4 min on 24 workers;
  **not** in `scripts/run_all.py`, since it takes more than 1 min). `--post` regenerates the summary, table and map from
  the stored CSVs in seconds.
- `tests/test_fairing_impact.py`.
- Outputs: `results/AE443_FairingImpact_daily.csv`, `_wind.csv`, `_summary.json`, `_table.md`,
  `results/figs/fig_fairingimpact_1_map.png`.

## 1. Decisions (Adi, 2026-12-11)

| # | Item | Choice |
|---|---|---|
| F1 | Fairing mass | As booked: 175 kg, 2 × 87.5 kg (budget PAY-ITEM-004). Not questioned further |
| F2 | Ballistic coefficient of a tumbling half | β = 3 kg/m² nominal; cases 1.5 and 30 kg/m² |
| F3 | Separation Δv | 2 m/s per half nominal (1–5 m/s range) |
| F4 | Jettison point | Ours: ½ρV³ = 1,135 W/m², S2 + 24.636 s (`vehicle.FAIRING_JETTISON_S2_S`), ≈ 112 km |
| F5 | Wind | Included: 95 % KSC envelope blowing from 16 directions; impact without wind plus the drift envelope |

The CDR sizing tool's `fairing_jettison_altitude_m` = 120 km (`data/inputs/CDR_geometry_2026-12-10/effective_config.json`)
is a legacy setting of that tool: the fairing mass is 0 in the same block. We do not use it.

## 2. Method

1. **Jettison state, per day.** For each in-period day of `results/AE443_IIP_daily.csv`, the ascent is re-flown with
   `kairos.ascent.fly(baseline_vehicle(), Mission(inc_deg), turn)`. The turn is the day's stored optimal pitch-over rate,
   which `scripts/iip_trace.py` gets from `engine_out.best_kick`, so there is no re-optimisation here. The state is the
   stage-2 history row at `veh.fairing_jettison_s`, mapped to ECI with `iip.plane_to_eci`. On Apr 6 this gives
   T+185.14 s, 112.15 km, 3,439.7 m/s and γ 16.61°. That matches `results/AE443_Nominal_events.csv` and `flight.baseline()`.
2. **The fall.** Each half is a point mass in ECI.
   - Gravity: WGS-84 μ.
   - Drag: a = −ρ|v_air|v_air/(2β), where v_air = v − ω×r − wind.
   - Density: `atmosphere.rho_heat`, which is US76 below 86 km and the tabulated US76 density above.
   - The fall ends at the spherical surface r = R_E (the `kairos.iip` convention). The impact point is rotated into
     ECEF and reported as geodetic latitude and longitude.
   - With β = None the drag is off, and the fall reproduces `iip.impact_point` (test).
3. **Halves.** The two halves start from the same state with ±Δv along the orbit normal (a crossrange split).
4. **Wind.** The wind is horizontal and blows from one azimuth at all altitudes. Its speed is `kairos.wind.envelope(h, 95)`:
   NASA/TM-2008-215633 Table 2-72, the KSC scalar 95th percentile. It ramps linearly to 0 at the ground below 1 km and
   holds the 80 km value above. The fall is run for 16 azimuths (every 22.5°), starting from the centre state with no
   separation, for each β and day.
   - "Drift" is the distance from the no-wind impact.
   - "Toward land" is the drop in distance to the nearest land.
5. **Land and comparisons.**
   - Distance to land: `iip.Land.nearest`, the nearest Natural Earth 1:50 m vertex.
   - Downrange is measured from LC-48 (`kairos.pad`).
   - The comparison points are the vacuum IIP at jettison and the stage-1 nominal impact: the fixed-policy nominal
     from `results/AE443_S1Footprint_summary.csv`, which is drag-free.

## 3. Assumptions

| # | Assumption | Status |
|---|---|---|
| A1 | Half mass 87.5 kg, two halves | SOURCED (budget PAY-ITEM-004, `sizing.B_FAIRING_KG`) |
| A2 | Jettison at S2 + 24.636 s on every day (½ρV³ = 1,135 W/m²) | SOURCED (`vehicle.FAIRING_JETTISON_S2_S`); the criterion itself is assumed (`mission.py`) |
| A3 | Jettison state from the planar, windless baseline ascent (no yaw) | SOURCED (repo ascent model and its limits) |
| A4 | β = 3 kg/m² (tumbling half-shell), cases 1.5 / 30 | ASSUMED (plan §4.4; Adi F2) |
| A5 | β is constant: no Mach dependence, no lift or glide, no flat spin, no break-up | ASSUMED |
| A6 | Separation ±2 m/s along the orbit normal | ASSUMED (direction and size; Adi F3). The roll attitude at jettison is undefined (GNC-003) |
| A7 | Atmosphere: US76 plus the tabulated US76 density above 86 km, co-rotating with the Earth | SOURCED (`kairos.atmosphere`) |
| A8 | WGS-84 μ, R_E and ω; point-mass gravity; spherical impact surface | SOURCED (`kairos.constants`); the surface is a convention, as in `kairos.iip` |
| A9 | Wind profile = the KSC 95 % scalar envelope, applied at every altitude at once from one direction | SOURCED data (NASA/TM-2008-215633 Table 2-72). Using it as one profile is ASSUMED and conservative: the envelope is not a profile |
| A10 | KSC winds are representative at the drop zone (≈ 36–37° N, 73° W, 1,100 km downrange and 200 km off Virginia / North Carolina) | **ASSUMED**: no drop-zone wind data in the repo |
| A11 | Below 1 km the wind falls linearly to 0 at the surface; above 80 km it holds the 80 km value | ASSUMED (`kairos.wind.envelope`) |
| A12 | Land distance to the nearest 1:50 m vertex (overstates by ≤ 3–4 km) | SOURCED (`iip.Land`) |

## 4. Results (copied from `results/AE443_FairingImpact_table.md`)

**Apr 6, no wind.** These are centre-state results. "Halves apart" is the separation of the two halves at ±2 m/s
crossrange.

| Case | Impact | Downrange [km] | Fall [s] | Impact T+ [min] | Impact speed [m/s] | Short of vacuum IIP [km] | Halves apart [km] | Distance to land [km] | To S1 nominal impact [km] |
|---|---|---|---|---|---|---|---|---|---|
| vacuum IIP | 37.425 N 72.723 W | 1,224.1 | 340 | 8.8 | 3,510.1 | 0 | - | 228 (US) | 124 |
| beta 1.5 | 36.623 N 73.607 W | 1,105.5 | 3,424 | 60.1 | 4.9 | 119 | 1.2 | 194 (US) | 7 |
| beta 3 | 36.709 N 73.513 W | 1,118.2 | 2,499 | 44.7 | 6.9 | 106 | 1.2 | 205 (US) | 19 |
| beta 30 | 36.972 N 73.226 W | 1,157.0 | 979 | 19.4 | 21.9 | 67 | 1.2 | 212 (US) | 57 |

**Apr 6 wind drift** (95 % KSC envelope, 16 directions).

| beta [kg/m^2] | Max drift [km] | Max shift toward land [km] | Worst wind from [deg] | Min distance to land [km] |
|---|---|---|---|---|
| 1.5 | 140 | 139 | 67.5 | 55 |
| 3 | 98 | 97 | 67.5 | 108 |
| 30 | 29 | 29 | 112.5 | 183 |

**All 48 days** (2033-04-06 to 2033-05-23).

| beta [kg/m^2] | Downrange [km] | Fall [s] | Short of vacuum IIP [km] | To S1 nominal [km] | Min distance to land, no wind [km] (day) | Max drift [km] | Max toward land [km] (day, from) | Min distance to land, wind [km] (day) |
|---|---|---|---|---|---|---|---|---|
| 1.5 | 1,105-1,108 | 3,424-3,428 | 118-120 | 6-7 | 193 (04-06) | 140 | 139 (04-10, 67.5 deg) | 55 (04-06) |
| 3 | 1,118-1,120 | 2,499-2,504 | 106-107 | 19-19 | 205 (04-06) | 98 | 98 (04-08, 67.5 deg) | 108 (04-06) |
| 30 | 1,157-1,159 | 979-983 | 67-68 | 57-59 | 211 (04-06) | 29 | 29 (04-18, 67.5 deg) | 183 (04-06) |

Over all cases the minimum distance to land is 55 km: wind case, β 1.5, 2033-04-06, the United States. The vacuum IIP at
jettison is at least 228 km from land. With a separation Δv of 1 or 5 m/s the halves land 0.6 or 3.0 km apart (Apr 6,
β 3).

Map: `results/figs/fig_fairingimpact_1_map.png`.

**Reading.**
- **The worst day is Apr 6**, the most northerly launch azimuth, about 205 km from the US coast at β 3 with no wind. The
  distance grows through the period, to about 640 km on the due-east days (May 16–23). Bermuda is the nearest land on 13 days (≥ 317 km even with wind;
  per-day values are in `_daily.csv` and `_wind.csv`).
- **β sets the downrange point**, with a 1,105–1,159 km spread on a given day. Moving β from 1.5 to 30 moves the impact
  about 50 km downrange.
- **Wind drift is of the same order as the β effect, or larger, at low β.**
  - The drift is almost the same size in every direction, because the whole profile blows from one azimuth.
  - The worst direction toward land is wind from the ENE (67.5°), which pushes the halves WSW toward the
    Virginia–North Carolina coast. In that case the β 1.5 half comes within 55 km of land.
- **Separation hardly matters:** about 1 km between the halves.
- **Comparison with stage 1.**
  - The halves land 6–59 km from the stage-1 nominal impact, which is drag-free and 1,100 km downrange. At β 1.5–3 the
    distance is 6–19 km.
  - That is well inside the stage-1 open-loop dispersed footprint on Apr 6 (−844 / +147 km downrange, closest dispersed
    sample 37 km from the US coast; `AE443_S1Footprint_summary.csv`).
  - A stage-1 hazard area sized on that footprint therefore covers the windless fairing points. Whether it also covers
    the wind envelope depends on its crossrange width. The stage-1 footprint has about ±54 km crossrange and no wind.
    That is a question for range.

## 5. Limitations

- **The winds at the drop zone are KSC winds (A10).** The area is open ocean about 200 km off Virginia and North
  Carolina, under the jet stream at 36–37° N. KSC (28.6° N) upper winds may be weaker than the real ones there. A
  drop-zone climatology (e.g. Wallops or a reanalysis) would replace this.
- **The wind envelope is applied as a profile (A9).** It is the 95th percentile at every altitude at once, from one
  direction, so it bounds the drift from above rather than giving a 95 % drift. No directional or vector wind statistics
  are used.
- **There are no tumbling or lift dynamics (A5).** A half-shell can glide, flat-spin or trim at an angle. That can move it
  well beyond the β line, by an unknown amount. β is a single constant per case and is not sourced (A4).
- **The half-shell β is not anchored to test data.** It comes from an area and C_D estimate (plan §4.3–4.4). The 30 kg/m²
  case stands in for a stable, edge-on fall.
- **Only the nominal trajectory is used.** There is no dispersion footprint: the ascent dispersions are not re-flown for
  the fairing (plan §7 optional), so the jettison state is the nominal one each day.
- The fall ends on a spherical surface, not the ellipsoid, as in `kairos.iip`. The error is a few km at most, which is
  small next to β and wind.

## 6. Open items

1. **Range:** may the stage-1 hazard area cover the fairing halves? What drop-zone criterion should apply, such as a
   DSP-001-style stand-off ("DSP-00x" would be our proposal, not an RFP requirement)? The worst case is 55 km from land
   (β 1.5, 95 % wind toward the coast).
2. **Drop-zone winds:** find a climatology for about 37° N, 73° W to replace the KSC assumption.
3. **Range README vs code (not changed here).** `docs/range_package_2026-12-11/README_range.md` says the stage-1 fall is
   "with drag on a tumbling stage". `kairos.s1_footprint` uses the drag-free IIP; the old Stage1Impact notebook, on
   Charlie's basis, found a drag shift of ≤ 40 km. Either fix the README wording or rerun the stage-1 drag shift on the
   12-10 basis. With this module the rerun would be cheap: `fairing_impact.fall` with a stage-1 β.
4. Optional: a dispersed fairing footprint (re-fly the MC draws; plan §7).
