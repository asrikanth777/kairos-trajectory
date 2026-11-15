# Engine-out work: status and handoff (2026-11-08)

Pick-up file for the stage-1 engine-out study and everything around it. Slide plan: `docs/slides_R4_outline.md`.
Nothing committed. pytest: **44 passed** (2026-11-08, after all changes below).

## Results

Margins after TMI [m/s]; times in s after liftoff; headline setting q·α ≤ 200 kPa·deg, α ≤ 20°.

### Per-day map (notebook §6b, Figure 3, `results/AE443_EngineOut_daily.csv`)

Loss = nominal − steered margin. It does not depend on C3, and depends weakly on inclination: May 16 (28.45°) loses
4–9 m/s less than Apr 6 (54.6°). The map interpolates the loss linearly in inclination (checked at Apr 28 to 0.2 m/s)
and uses the dense failure-time grid on Apr 6.

| Criterion | Steered: fatal before (48 days) | Held gravity turn (no re-plan) |
|---|---|---|
| TMI ≥ 0 | T+12–22 s | T+108–112 s |
| Beyond reserve (250 m/s) | T+32–52 s | T+115–119 s |
| Beyond reserve + allowance (+100 m/s) | T+45–76 s | T+118–133 s |

Latest on Apr 26, earliest on May 16. Apr 6 headline loss: 712 / 562 / 357 / 251 / 138 / 60 m/s at
T+10 / 20 / 40 / 60 / 90 / 120.

### Gap checks (notebook §6c; `results/AE443_EngineOutSteered_gapruns.csv`, `_lookup.csv`)

| Check | Result |
|---|---|
| Detection delay 1–2 s, α rate limit 2–5 °/s (re-optimised) | costs ≤ 0.63 m/s; boundaries move < 0.25 s |
| Dense failure times (T+15, 25, 30, 35, 50, 75) | straight lines between the coarse times overstated the loss by up to 15 m/s (T+30); boundaries 1–2 s earlier |
| Lookup table of optima, sweep times only | fails: up to ~90 m/s lost; lintan no orbit at T+25–35 |
| Lookup table, entries every 5–15 s, program scheduled by entry | within ~6 m/s from T+25 s; lintan ill-conditioned before T+20 s (all programs are fatal there anyway) |

### Model variants (`results/AE443_EngineOutSteered_variants.csv`, `--variants`; not yet in the notebook)

Apr 6, applied to every day with the inclination correction.

| Engine-out at | T+10 | T+20 | T+30 | T+35 | T+40 | T+45 | T+50 | T+60 | T+90 | T+120 |
|---|---|---|---|---|---|---|---|---|---|---|
| Headline q·α ≤ 200 | −143 | +6 | ~+124 | ~+171 | +212 | ~+242 | ~+272 | +318 | +431 | +508 |
| Normal force in the EOM | −126 | +23 | | | +220 | | | +318 | +431 | +508 |
| q·α ≤ 100 | −188 | −37 | +90 | **no orbit** | **no orbit** | +219 | +264 | +317 | +431 | +508 |

(~ = from the dense gap runs, except T+45, which is interpolated between T+40 and T+50; not simulated at the headline.)

| Criterion | Headline | Normal force | q·α ≤ 100 |
|---|---|---|---|
| TMI ≥ 0 | T+12–22 s | T+11–21 s | **T+45 s** (conservative): fatal before ~T+23 s and in a band from T+30–35 to T+40–45 s |
| Beyond reserve | T+32–53 s | T+31–52 s | T+46–54 s |
| Beyond reserve + allowance | T+45–76 s | T+44–76 s | T+48–78 s |

- **Normal force** (C_N = 2α + 13α²: slender-body nose plus body crossflow, estimate ±30 %): lift outweighs the extra
  drag, so leaving it out was slightly *conservative*.
- **q·α ≤ 100:** the T+35–40 gap is physical. At q ≈ 20–25 kPa the limit allows only ~4° of α, not enough to loft on two
  engines; ~300 trajectories across all three programs all crash. The TMI boundary roughly doubles. The reserve-based
  boundaries barely move on the worst days. **The structural q·α limit is the top data ask.**
- The variant runs used the faster optimiser (one α cap of 20°, seeded, 2 restarts × 100 iterations), so their margins
  are lower bounds.

### Gimbal trim (not done: Adi's piece)

Check against **5.8°**, the limit the team applies in sims and the engine layout; 15° is the Raptor 3 capability
(published figure).

T₂·L·sin δ = T₂·(r/2) + q·S·[2α·(x_cg − 3.06) + 13α²·(x_cg − 35)]   (x measured from the nose, in m)

| Input | Value | Source |
|---|---|---|
| T₂ | (2/3) × 1.464 × 512,446 kg × g₀ ≈ 4.9 MN | Stage2Sim |
| r/2 | 0.58 m (ring radius ≈ 1.17 m) | `docs/figures/engine_layout.png` |
| S | 15.9 m² (D = 4.5 m) | Stage2Sim |
| CP | 3.06 m from the nose (subsonic cone only) | `docs/figures/vehicle_layout.png` |
| CG | 38.89 m (ignition) → 22.65 m (burnout) from the nose; stack 65.13 m | vehicle_layout |
| Gimbal pivot | ≈ 3 m from the base (read off the plot) | vehicle_layout; confirm |
| q·α(t) | headline engine-out histories (Figure 2) | notebook |

Evaluate along the trajectory, not only at max-q: early on the aero arm is longest (~36 m) and the gimbal arm shortest
(~23 m). If δ > 5.8° anywhere, derive the allowable q·α and feed it back into the runs.

## Decisions made (2026-11-08)

- Survivors run at 100 % up to the 6 g cap; no throttle above rated, so it's a design assumption, not a limitation.
- Clean shutdown assumed (no fratricide, no thrust transient).
- Gimbal rate not public; it doesn't matter for the trajectory. Assume ~10–20 °/s in a future stability notebook.
- Engine reliability set aside for now.
- CLAUDE.md Stage 1 row updated (15° capability, 5.8° sim limit, layouts in `docs/figures/`).

## Still needed from teammates

1. **Structures:** q·α limit (kPa·deg). This decides between the T+22 s and T+45 s TMI boundaries.
2. **Aero:** C_Nα and CP vs Mach (and C_D at α), to replace the estimates.
3. **Layout:** confirm the gimbal-pivot station (≈ 3 m from the base).

## Code changes (uncommitted)

- **src/kairos/engine_out_steer.py:**
  - `t_detect`, `alpha_rate` and `normal_force` options (all default off = the original model);
  - `cn_estimate`;
  - loss-budget per-interval thrust fix;
  - `job_fixed` / `job_nominal` / `job_any`;
  - safe optimiser label.
- **src/kairos/engine_out_tables.py:** `engine_out_loss`, `margin_map` (per-day rows), `load_gapruns`,
  `loss_by_inclination`.
- **src/kairos/engine_out.py:** kick search keeps the scan-best point.
- **src/kairos/tmi.py (new, untracked):** single finite-burn-loss definition. **Commit it with the rest.**
- **scripts/engine_out_steer_run.py:**
  - `--overnight`, `--lookup`, `--variants`;
  - CSV quoting via `csv.writer`;
  - the sweep writes a `.partial` file first.
- **scripts/engine_out_workbook.py:** Daily tab with per-day loss formulas and an Apr 28 check row; limitations text.
- **scripts/run_all.py:** includes EngineOutSteered, timeout handling. **scripts/tank_pressure.py:** derived note text.
- **tests:** new tests for the map, inclination interpolation, delay/rate limit, normal force, tmi.
- **Notebook AE443_EngineOutSteered:** §6b rewritten, §6c new, §7/§8 updated, re-run with no errors. EngineOut and
  LaunchPeriod notebooks were source-edited only (fb_loss import, core count), not re-run.

## To do before committing

1. Workbook limitations text: build the numbers from code instead of hand-typing them (review finding). Also one shared
   per-day-loss function for the notebook and the workbook.
2. Add the variants to the notebook (§6c) and the workbook, and update §8 rows (normal force → conservative; q·α
   sensitivity; throttle and clean shutdown → stated assumptions).
3. Re-run `python scripts/run_all.py` (also applies the EngineOut kick fix) and the workbook; open the xlsx in Excel once.
4. Stale CLAUDE.md text: "Not modelled: engine-out", src list, "six notebooks", Nov 3 snapshot.
5. Commit everything, including the untracked files above. Decide whether the R3 deck stays in the repo.

## Later / optional

- Mid-inclination check day (~40°); re-run the gap and variant cases with the full optimiser if a boundary hinges on them.
- Stability/controllability notebook (trim, winds at max-q); Monte Carlo; impact-point trace of engine-out trajectories.
- Smaller review items: `engine_out_loss` on missing rows, idle workers in `--overnight`, duplicated setup in `lookup()`.
