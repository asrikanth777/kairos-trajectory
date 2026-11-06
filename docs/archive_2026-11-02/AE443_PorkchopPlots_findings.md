# AE443_PorkchopPlots — review findings (2026-11-02, reviewer: porkchop)

Source: `AE443_PorkchopPlots_typeI_v2.ipynb`. Ran end to end (~25 s) with the **DE421 fallback** (DE440s download blocked here).

## Validation
| Key number | Notebook (DE421 run) | Independent check / source | Status |
|---|---|---|---|
| Horizons check | Earth Δr 0.20 km, Mars Δr 0.92 km, Δv < 1e-3 m/s | DE440s: 3.4e-5 / 4.2e-8 km (prior run) | OK (DE421 level) |
| Lambert tests (Curtis Ex 5.2, Hohmann) | pass; 2.946 km/s | book / Hohmann 2.94 | OK |
| Baseline 04-06/178 d @00:00 | C3 8.413, DLA −54.92°, RLA 270.0°, v∞,arr 3.956 | Burke handbook 8.412 / −54.9 / 271 / 3.956; brief list | OK (RLA −1°, gap #1 open) |
| Baseline @17:52:33 TDB | C3 8.430, DLA −54.601°, RLA 269.243° | brief list | OK |
| Calendar 2034 best C3 | Type I 186.7, Type II 58.0 | brief: none in band | OK |
| Best per window | 2033 I 04-03/176 8.41; 2033 II 05-01/272 7.75; 2035 I 06-24/196 10.26 | brief: Type II 7.75 | OK |
| Type II vs I (exact, 250 km parking) | LV −171 m/s (TMI −29, rotation −141); capture +276 m/s; +94 d | hand calc v_p=√(v∞²+2μ♂/r_p): 6.257 vs 6.532 km/s | OK |
| C3/Δθ period (§9–10) | Mar 15 – May 23 (70 d); 165° cap: May 20 | — | OK as C3 envelope; **operational period Apr 1 – May 23 (53 d)** per LaunchPeriod — wording now explicit |
| Gap-4 sign-flip check | 0 flips | must print 0 | OK |

## Bugs and issues
- **Medium – runs here are DE421.** All printed values matched the DE440s text to the shown precision, but final numbers must be re-run with `de440s.bsp`.
- **Medium – stale period wording.** Header/§7/§9/§10 presented Mar 15 – May 23 as "the launch period". Fixed: labelled as the C3/Δθ envelope; operational Apr 1 – May 23 (FAA 37° limit, LaunchPeriod) stated in header, §7, §9 scope note, §10 reading. No numbers changed.
- **Low – §7 decision table uses TMI Δv from a 200 km parking orbit** (3.600/3.571); baseline is now 250 km (3.589/3.560 at 00:00, Δ −29 unchanged). Flagged in the table, not rewritten.
- **Low – rotation credit "≈ 420 m/s" for due-east** in the decision table vs 409 m/s from 465.1·cos 28.5°; "LV saves ≈ 180 m/s" vs 171 m/s computed. Conclusion unchanged; quote the AscentSim number with its source.
- **Low – Type I overview curve has a notch near May 13** (unconstrained min-C3 TOF at Δθ ≈ 177°, near the ridge); handled by §9 cap, visible only in Figure 1.
- RLA 270.0° vs handbook 271° still unexplained (gap #1, ~4 min launch time/deg).

## Figures
| Old | New | Message |
|---|---|---|
| `fig_overview_typeI_II.png` | `fig_porkchop_1_overview.png` | Only spring 2033 serves a "2034" mission; calendar 2034 best C3 187/58; 2035 labelled contingency |
| `fig_porkchop_2033_typeI.png` | `fig_porkchop_2_2033_typeI.png` | C3 ≤ 11 mid-March→late May; baseline at the minimum; Apr 1 operational start marked |
| (table only) | `fig_porkchop_3_typeI_vs_II.png` | Type II saves the LV 171 m/s but costs the spacecraft 276 m/s and 94 days |
| `fig_porkchop_2035_typeI.png` | behind `detail=True` (+ 2033 detail porkchop) | appendix only |

## Open items for the author
1. Re-run with DE440s before quoting numbers.
2. **Apply the Oct-23 citation edits** (`claude/AE443_Porkchop_Edits_2026-10-23.md`) — not applied (not readable from this session).
3. Replace the 200 km TMI row and the 420 m/s rotation figure in the §7 table.
4. Resolve RLA 270.0° vs 271° (handbook frame); confirm Burke as the handbook.
5. Draft the synodic-period (2033 vs "2034") justification for LV-001/LV-005 using Figure 1.
