# AE443_LaunchPeriod — review findings (2026-11-02)

The notebook runs end to end on DE421 in 45 s with no errors. All checks pass: P1, P2 (within 1 s), M1, W1 and W2. Apart from the new figures, the regenerated printed output matches an unmodified re-run exactly. The headline numbers have not changed.

## Validation
| Key number | Notebook | Independent check / source | Status |
|---|---|---|---|
| Baseline T-0 | 17:51:24 UTC / 13:51:24 EDT | P2 (OrbitCalcs) 0 s; actual 17:51:24.96 (truncated, not rounded) | OK |
| C3 / DLA / RLA at T-0 | 8.430 / −54.601 / 269.243 | My own DE421 + Lambert: 8.4305 / −54.6014 / 269.2432; RLA within 0.5″ of DE440s, so about 0.04 s of launch time | OK (DE421 ≤ 1 s holds) |
| Asymptote at 00:00 TDB | 8.413 / −54.92 / 270.0 | 8.4131 / −54.917 / 270.027 | OK |
| Inertial → flight azimuth | 41.2° → 38.9° | Rotation vector v_in − ω×r at the pad: 38.85° (Δ 2.35°; Δ 2.41–2.45° near 37°) | OK (≈2.4°, not 2.5°) |
| Inclination | 54.60° | Of-date asymptote declination: 54.597°; cos i = cos φ sin Az gives 54.61° | OK |
| Daily window, Apr 6 | 12:34–14:58, 144 min (149 min if only the range limits apply) | My own scan with GAST at each step: −76.5/+67.0 min, 144 (149) | OK |
| Windows, Apr 1 / Apr 28 / May 16 | 26 / 145 / 175 min | 26 / 145 / 188 without the coast check; May 16 is cut short by the 5 min minimum-coast placeholder | OK |
| Period | Apr 1–May 23, 53 days | Days are contiguous; max i 56.02° (≤ 57); min flight az 37.05°; max C3 10.825; max Δθ 169.7° | OK |
| Margin | +573/+323/+223; worst Apr 28 +187; best May 16 +315 | TMI Δv recomputed at 3,590.0 (C3 8.43) and 3,702.7 (C3 11) | OK |
| Arrival date | launch + TOF | 0 mismatches, by date and by launch instant | OK |
| Mar 15–31 flight azimuth (§0, §4, §5) | "35.4°–36.9°" | Table: 35.4°–36.7° | STALE, fixed |
| Mar 15–31 margin (§4 Reading) | "+95 to +212" | +95 to +208 (+212 is Apr 1) | STALE, fixed |
| CSV vs the project copy | — | `project_read` was not available to this reviewer, so the project copy could not be diffed. Compared with the notebook's stored output instead: launch_UTC/EDT change by +1 s on Mar 14, Apr 5, Apr 28 and May 7, because those times sit within 0.03 s of a whole second and are truncated. No other column or row changes. | Note |
| §0 vs `AE443_LaunchWindow_Answers.md` | — | Not fetched (no project tool). §0 inside the notebook agrees with the regenerated numbers except for the stale 36.9° above. | Open |

## Bugs and issues
1. **(Medium, method) The period start depends on a convention.** Apr 1 is only 0.05° inside the 37° limit. The conversion uses the velocity triangle at orbital speed. Using a lower reference speed would move the start later: 5 km/s turns the baseline's 41.2° into 37.5°. The inertial basis gives Mar 15. The FAA wording does not settle which azimuth the limit applies to. Added as Gap 10; the result is not changed.
2. **(Low) The April ground tracks lie north of the straight 37° ray for most of the ascent** (the Earth turns under the vehicle). If the range defines a map corridor rather than a launch heading, Apr 1–5 are at risk. The Reading for §6 now says so.
3. **(Low) The 170° transfer-angle cap binds on every day from May 8 to 23** (Δθ 169.1°–169.7°), so those TOFs come from the cap rather than from the C3 minimum. Re-running at 175° and 179° moves C3 near May 23 by ≤ 0.03, so the period end does not change. Added as Gap 9.
4. **(Low, text) Stale or inaccurate wording, fixed:** the §4 table header said "58.05 (37° azimuth limit)", which is the inertial limit. The Apr 6 window edges were attributed to the range limit, but both edges come from the 10 m/s budget. The launch-time drift was described as "7–8 min/day", but it slows to about 0 by Apr 20. The waiver value in §5 said 35.3°; the correct value is 35.4° (and i up to 57.3°). The §6 note that the stage-1 impact still had to be computed was out of date (Stage1Impact now does it).
5. **(Info)** Launch times are truncated to the second and the solution converges only to < 1 s, so ±1 s jitter is inherent. The "margin at worst edge" column in §4b is m − 10 by construction, not the actual margin at the edge.

## Figures (old → new)
- The old 3-panel figure (C3 / three margin lines / launch time) is replaced by **Fig 1, `fig_launchperiod_1_margin_every_day.png`**: "Every day of the 53-day period closes: at least +187 m/s beyond reserve and allowance." It has one bar per day, the baseline marked with a star, the worst day labelled, and two small aligned panels showing that the 37° flight azimuth sets the start and C3 ≤ 11 sets the end. The old panels are behind `DETAIL=True`.
- **New Fig 2, `fig_launchperiod_2_daily_window.png`**: "Each day has a midday window of 127–188 min from Apr 5 on; Apr 1–4 are cut short by the range limit." It shows the 10 m/s window band, the range-limited band and the optimal T-0 line, with Apr 1 (26 min) and the May 16 switch to due east marked.
- The 2-panel map is replaced by **Fig 3, `fig_launchperiod_3_launch_direction.png`**: "Every launch heads north-east over open ocean." It shows the corridor, the 37°/114° rays, three ground tracks (Apr 1, the Apr 6 baseline, May 23) with direct labels, and a Cape inset. It is also saved as `fig_launch_direction.png`, the name the Q3 answer uses.

## Open items for the author
- Re-run with `de440s.bsp` before final numbers (DE421 agrees to about 0.04 s at the baseline).
- Confirm with the range how the 37° limit is applied: launch heading or map corridor, and which velocity is used for the conversion. Apr 1–5 depend on it.
- Check `AE443_LaunchWindow_Answers.md` for the stale "36.9°" (it could not be read here).
- The 5 min minimum coast (it sets the May 16 window) and the 10 m/s budget are still placeholders.
