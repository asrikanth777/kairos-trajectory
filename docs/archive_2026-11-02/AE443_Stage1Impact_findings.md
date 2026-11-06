# AE443_Stage1Impact — review findings (2026-11-02)

Ran end to end (nbconvert, ~1.5 min, no errors) against the unchanged original `AE443_Stage2Sim.ipynb` and
`AE443_LaunchPeriod_daily.csv`. All existing checks (I1, I2 asserts) pass. **No result changed.** Independent checks: `work/stage1impact/checks/indep.py`.

## Validation
| Key number | Notebook | Independent check / source | Status |
|---|---|---|---|
| MECO state consumed | T+180.2 s, 94.6 km, 3,664 m/s air-rel., γ 16.9°, 3,926 m/s inertial | Stage2Sim cell 17 `B = ascent(KICK)` → `B["H"]` read directly; matches baseline list | OK |
| I1 Kepler arc (drag off) | 12.1534° vs 12.1534° | Own conic from (r, v, γ) form: arc 12.1534°, **TOF 367.12 s Kepler vs 367.12 s numerical**, apogee 173.23 km | OK |
| Impact time | T+9.5 min (568 s) | 180.2 + 388 s fall | OK |
| Apr 6 impact | 38.77° N, 71.02° W | Own Rodrigues rotation (pad, β = 41.21°, φ, Earth turn −Ωt): 38.766 N 71.021 W; haversine range 1,434.1 km on a **35.6° bearing**; destination-point formula back from (pad, 35.6°, 1,434 km) returns the same point | OK |
| Downrange | ≈1,430 km (1,434) | Earth-fixed great-circle range; inertial arc is 1,580 km | OK |
| Distance to land | Apr 6 262 km; min May 13 121 km | Segment-distance on same polygons: ≤ 4 km diff; independent 1 km GLOBE land mask (`global-land-mask`): ≤ 2.6 km diff on all 53 days | OK |
| Days inside 200 nmi | 35 of 53 | Same count with segment and land-mask methods (Apr 1–29 US coast, May 10–15 Bermuda) | OK |
| May 12–14 vs Bermuda | 120–190 km | 121 / 125 / 190 km to nearest Bermuda vertex (130–195 km to island centre) | OK |
| Drag sensitivity | ≤ 39 km | reproduced | OK |
| Re-entry q | 1,002 kPa nominal, 103 kPa tumbling | computed in `fall()` (peak at 11 km altitude, ≈ 28× ascent max-q 35.8 kPa) | OK (breakup itself inferred, not modelled) |

## Bugs and issues
1. **Low — pad latitude inconsistency.** Stage2Sim dynamics use LAT 28.447° (KSC generic); `ground_point` places the plane at LC-39A 28.608°. ≈ 18 km at the pad, < 20 km at impact. Not fixed (would touch Stage2Sim); added to Gaps table.
2. **Low — distance is to coastline vertices**, not segments (Natural Earth 1:50m, median vertex spacing 8 km, Bermuda is one 8-vertex ring). Checked: ≤ 3 km error. Bermuda and Sable Island are included. Added to Gaps.
3. **Note — range ≠ launch azimuth.** The 1,434 km lies on a 35.6° bearing; laying it along the 41.2° inertial azimuth (or 38.9° flight azimuth) misses by 140 / 83 km because the Earth turns 2.4° in 9.5 min. Added a sentence to Reading so hand checks are done correctly.
4. **Note — I1 is an integrator check**, not a physics check of the drag model; drag effect on arc is only +1 km, so the impact is set by the MECO state. The "breaks up" claim rests on q only — no structural limit, breakup altitude or fragment β is modelled.
5. **Limitations stand (correctly stated):** planar (no out-of-plane), no winds/dispersions → each point is the centre of an unknown-size footprint; days between grid inclinations are interpolated (I2: 0.1 km). May 16–23 all give the same point (inc clamped at 28.45°, az 90°; CSV az 90.0 vs 89.57 from `launch_azimuth_inertial` — negligible).
6. Wording: "south-east of Montauk" → "south-south-east" (bearing ≈ 164°). No stale period text found (uses Apr 1 – May 23).

## Figures
- Old: one dense map (all tracks, legend with 5 entries, colourbar, viridis). Replaced by:
1. `fig_stage1impact_1_map.png` — "Stage 1 falls ≈1,430 km downrange, in the open Atlantic on every day": coast, LC-39A, powered + coasting track for Apr 6, impact dots shaded by date, gold star, 200 nmi line, May 12–14 ringed.
2. `fig_stage1impact_2_distance_to_land.png` — "April launches drop the stage inside 200 nmi of the US coast; May 12–14 near Bermuda": distance to nearest land vs date, 200 nmi line, 35/53 call-out, baseline star.
3. `fig_stage1impact_3_fall_profile.png` — "After MECO the spent stage coasts to 173 km and hits dense air at ~1 MPa": altitude vs ground range, MECO / apogee / peak-q / impact.
- `detail = True` adds drag-sensitivity curves (Fig. 3) and the ground-track closest-approach line (Fig. 2). `fall()` gained an optional `hist` list argument (results unchanged).

## Open items for the author
- Decide May 12–14 (and 10–15) treatment: drop from the backup list, dogleg, or waiver — currently only flagged.
- Compute the powered-flight instantaneous impact point (April tracks pass ≈ 10 km from Cape Hatteras).
- Footprint: breakup altitude + fragment ballistic coefficients + Monte Carlo; 200 nmi is an EEZ proxy, not a range-safety criterion — replace with a hazard-area/Ec argument if available.
- Use one pad latitude constant across notebooks.
- Provenance: `AE443_LaunchPeriod_daily.csv` used here was the copy in the LaunchPeriod reviewer's work dir (identical to their regenerated file); I had no project-read tool. Re-run against your project copy.
