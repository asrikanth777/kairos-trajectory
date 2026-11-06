# AE443_OrbitCalcs — review findings (2026-11-02)

Ran end to end (numpy, astropy 8.0.2 / pyerfa 2.0.1.5, offline IERS). All existing asserts (A–K, 8-A to 8-E) pass. Two checks were added: the §7 burn-time cross-check and the §8 flight-azimuth check. Executed notebook: 394 KB.

## Validation
| Key number | Notebook | Independent check / source | Status |
|---|---|---|---|
| Curtis Ex 8.4 (300 km, v∞ 2.943) | 3.590 km/s | hand vis-viva 3.590; edition still not stated | OK (edition open) |
| ν∞, e at 250 km, C3 8.413 | 151.32°, 1.1399 | own calc 151.315°, 1.13990; at C3 8.430: 151.29° = Stage2Sim | OK |
| TMI Δv 250 km, C3 8.430 / 11 | 3.590 / 3.703 | own calc 3.5900 / 3.7027; Stage2Sim 3590 m/s | OK |
| Ideal slope | +37 m/s per 100 km | own calc 37.0 (200→300 km) | OK, but see issue 1 |
| §7 burn time | 74.8 s (6 g, burn to depletion) | Stage2Sim 88.5 s. Reproduced analytically: 5 g alone 80.8 s; 5 g + 1,765 kg left over 88.5 s / 57.9 s full thrust / 2.79 g | OK (explained) |
| Pad → TMI arc, coast | 82.95°, 16.8 min | Stage2Sim 82.95°; (82.95 − 15.5)/360 × 89.50 = 16.77 min | OK |
| Baseline launch time | 17:51:25.01 UTC / 13:51:25 EDT | CSV 17:51:24. This is a sub-second ERFA-version difference: the seconds are truncated and land on 25.013 here | OK (noted, not changed) |
| May 9 / May 23 launch times | 14:34:58 / 13:21:58 EDT | CSV 14:34:57 / 13:21:58 | OK (same sub-second effect) |
| Inertial → flight azimuth | 41.2 → 38.9 (Apr 6), 38.4 → 36.0 (Mar 15) | CSV 38.9 / 36.0 / 56.9 / 90.0 (new assert) | OK |
| Launch period in §8 text | Mar 15 – May 23 | LaunchPeriod: Apr 1 – May 23 | STALE → fixed with history kept |

## Bugs and issues
1. **(Medium, report wording) The ideal altitude model understates the cost of altitude by about 5×.** Going from 200 to 250 km costs +19 m/s in the ideal model but +98 m/s in the simulation (Stage2Sim §9). Going from 200 to 300 km costs +37 m/s ideal vs +211 m/s simulated. The 250 km choice should be justified with the Stage2Sim numbers, not the 37 m/s per 100 km slope. A note was added to §4, and Figure 2 shows the gap. The altitude constraint (decay, dispersion or heating) is still unsourced (Gap 6).
2. **(Medium, stale text, fixed) §8 used the C3-only / inertial-azimuth period.** The period bullet, the launch-time bullet, the margins bullet, assumption 7 and the case-label text now give **Apr 1 – May 23, 53 days**, which comes from the 37° flight-azimuth limit. The Mar 15 history is kept and marked superseded. The case labels "open" / "before open" were renamed "C3 opens" / "before C3". After the table, the code now prints a note that `Az` and `range_ok` are inertial. The new check cell converts to flight azimuth and shows that Mar 15 fails the limit (36.0°).
3. **(Low, watch item) The period opens on a 0.1° margin.** On Apr 1 the flight azimuth is 37.1° against a 37° limit. The opening day is therefore sensitive to the pad coordinates (secondary source), the RLA question (Gap 3) and the disputed range limits (Gap 5).
4. **(Low, fixed) Small stale numbers.** §3 said "90 s, ≈ 7°, ≈ 1 m/s"; it now says 88.5 s, 7.2°, 0.89 m/s. §6 said "ignition 47 s early"; it now says 46 s / 3.07° (Stage2Sim). §7 attributed the 75 → 90 s change to the 5 g cap alone. In fact about +6 s comes from the cap and about +8 s from the 1,765 kg of residual propellant, which keeps the stack heavier.
5. **Azimuth formula is consistent.** The text (cos i = sin Az cos φ), the code (`asin(cos i / cos φ)`, geocentric φ) and check B agree. This is the *inertial* (non-rotating) azimuth throughout §8. The rotating-Earth correction exists only in LaunchPeriod and the new check cell.

## Figures (none before; four new)
1. `fig_orbitcalcs_1_ellipse_moves_dv`: an elliptical parking orbit only moves Δv between burns (stacked bars; total 3.589 km/s for every apogee).
2. `fig_orbitcalcs_2_altitude_cost`: lower is better, and the simulation makes altitude about 5× costlier than the ideal model; 250 km costs +98 m/s vs 200 km.
3. `fig_orbitcalcs_3_c3_sets_tmi`: C3 sets the TMI Δv. Going from C3 8 to 11 adds 132 m/s, while altitudes from 185 to 400 km move it only 45 m/s. The baseline is starred at 3.590 and the sizing case is 3.703.
4. `fig_orbitcalcs_4_departure_geometry`: the baseline departure in the orbit plane, drawn to scale. Liftoff → 15.5° ascent → 16.8 min coast (67.5°) → TMI at 83.0° (finite burn shown) → hyperbola → outgoing asymptote 151.3° beyond the TMI point (big picture for #43).

## Open items for the author
- Name the constraint that sets 250 km and source it (Gap 6). The ~100 m/s cost against 200 km needs a stated reason.
- State the Curtis and Vallado editions (Ex 8.4, Ex 3-5).
- Treat the Apr 1 opening as provisional until the 45th SW range document, the NASA pad coordinates and the RLA-frame question are resolved.
- The §8 table still selects the primary opportunity on the inertial azimuth. That gives the same choice for every listed case, but a flight-azimuth `range_ok` would make the cell self-consistent. It was not changed because the period/opportunity logic is owned by LaunchPeriod.
