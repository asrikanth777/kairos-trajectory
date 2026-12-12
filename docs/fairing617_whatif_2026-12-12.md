# Fairing 617 kg what-if: margin, engine-out boundary, parking-altitude offset (2026-12-12)

Status: **what-if only; baseline unchanged** (175 kg fairing, 250 km). Kept for a backup answer if the payload
section's fairing mass is confirmed. Baseline frozen at the CDR report numbers for the CDR slides (Adi 2026-12-12).

## Why

The CDR report carries two fairing masses: the budget / trajectory / range sections use **175 kg** (2 × 87.5 kg,
PAY-ITEM-004, 12-10 sheet); the payload section (§D.4.5, Table 38 and text) gives **2 × 308.36 = 616.72 kg**. Hand
check *(estimate)*: shell area ≈ 110 m² → 1.6 kg/m² at 175 kg vs 5.6 kg/m² at 617 kg; 175 kg looks light. Open with
payloads / mass.

## Results (worst day 2033-04-26, i = 51.81°, C3 = 9.679 km²/s²)

Nominal (finite pitch-over, rate re-optimised per point; `flight.fly`, run 2026-12-12):

| Fairing / parking altitude | Margin after TMI [m/s] | Beyond allowance [m/s] |
|---|---|---|
| 175 kg / 250 km (baseline) | 450.8 | 350.8 |
| 617 kg / 250 km | 439.7 | 339.7 |
| 617 kg / 245 km | 448.2 | 348.2 |
| 617 kg / 240 km | 456.6 | 356.6 |
| 617 kg / 230 km | 472.9 | 372.9 |

Parking-altitude partial ≈ **1.7 m/s per km** (250 → 245 km). Fairing partial −2.5 m/s per 100 kg (also from
`results/AE443_Fairing_sweep.csv`: −11.1 m/s at 617 kg on Apr 6, Apr 28 and C3 11).

Engine-out boundary (`scripts/engine_out_boundary.py --worst-only --programs lintan`, q·α ≤ 300, α ≤ 20°; survivable
= margin after TMI ≥ 100 m/s):

| Case | Margin after TMI at T+30 / 32.5 / 35 / 37.5 s [m/s] | Boundary | Max gimbal |
|---|---|---|---|
| Check: 175 kg / 250 km (tag `check_f175_h250`) | +73.9 / — / +108.5 / — | T+33.8 s (published T+33.7; no 32.5 s point) | 4.96° |
| 617 kg / 250 km (`f617_h250`) | — / +78.8 / +95.1 / +109.4 | **T+35.9 s** | 4.96° |
| 617 kg / 243.5 km (`f617_h243p5`) | +75.2 / +93.6 / +109.9 / — | **T+33.5 s** | 4.96° |

- The check run reproduces the published margins exactly: the variant options reach the engine-out jobs.
- Engine-out loses ≈ 13 m/s to the heavier fairing vs 11 m/s nominal (stage 1 burns longer with one engine out).
- ≈ **244 km** restores T+33.7 s *(interpolated between the two runs)*.
- Stage-1 reliability (report §D.1.4 equation, R = 0.985): 617 kg at 250 km → P 0.785 → 0.771, R1 0.990 → 0.989.

## Recommendation

Keep 250 km. A 617 kg fairing passes every criterion (worst day ≈ +340 beyond allowance; engine-out survivable from
T+36 s). Nudging to ≈ 244 km would shift the whole timeline, coast, TMI times, windows, lifetime rationale and disposal
inputs for 11 m/s. If 617 kg is confirmed: quote "margin −11 m/s, engine-out boundary T+33.7 → T+36 s", and rerun
the fairing impact (`scripts/fairing_impact.py`): the 3 kg/m² ballistic coefficient was set for 87.5 kg halves.

## Limits

- TMI finite-burn loss (`kairos.tmi.fb_loss`) from the 250 km tables at 243.5 km (expected < 1 m/s, not checked).
- Worst day only; lintan program only (it was the best program in the published runs).
- Fairing jettison time held at 24.64 s after stage-2 ignition (heating criterion; not re-solved for mass).

## Files

- Script: `scripts/engine_out_boundary.py`, opt-in options `--fairing-kg --h-km --worst-only --tfails --programs --tag`
  (baseline outputs untouched without `--tag`).
- Outputs: `results/AE443_EngineOut_boundary[_runs]_{check_f175_h250,f617_h250,f617_h243p5}.csv`,
  `results/engine_out_boundary_{check,f617_h250,f617_h243p5}.log`.
- Nominal altitude table: run inline 2026-12-12 (not saved as a CSV; rerun with `flight.fly` and
  `vehicle.with_fairing(617, FAIRING_JETTISON_S2_S)` at `Mission(inc_deg=51.81, c3_km2s2=9.679, h_target_m=...)`).

## Update: fairing mass 472.2 kg (Adi, 2026-12-12) — values for propulsion

Everything else unchanged (250 km, jettison 24.64 s after stage-2 ignition, 12-10 vehicle). Baseline code not changed.

Nominal margin triple (pitch-over, rate re-optimised; after TMI / beyond allowance / beyond allowance + 3σ, m/s):

| Day | 175 kg (baseline) | 472.2 kg | Δ |
|---|---|---|---|
| Apr 26 (worst) | 450.8 / 350.8 / 118.8 | 443.3 / 343.3 / 111.3 | −7.5 |
| Apr 6 | 484.2 / 384.2 / 152.2 | 476.7 / 376.7 / 144.7 | −7.5 |
| May 23 | 547.0 / 447.0 / 215.0 | 539.6 / 439.6 / 207.6 | −7.4 |

Engine-out boundary (q·α ≤ 300, α ≤ 20°, lintan, two bracketing failure times per day; tag `f472`,
`results/AE443_EngineOut_boundary[_runs]_f472.csv`, 146 s):

| Day | Published (175 kg) | 472.2 kg | Margin after TMI at the bracket | Max gimbal |
|---|---|---|---|---|
| Apr 26 (worst, governing) | T+33.7 s | **T+35.1 s** | T+35 +99.5, T+37.5 +113.7 | 4.96° |
| Apr 6 | T+29.3 s | **T+30.4 s** | T+30 +97.0, T+32.5 +115.4 | 4.89° |
| May 23 | T+21.4 s | **T+22.4 s** | T+20 +75.9, T+25 +127.0 | 5.12° |

Stage-1 reliability (report §D.1.4, R = 0.985, f = 0): P = (156.5 − 35.1) / 156.5 = 0.776 → R1 = 0.9895 (0.990 rounded;
0.9899 at T+33.7 s). Parking orbit kept at 250 km.

### Fairing impact at 472.2 kg (tag `f472`, `scripts/fairing_impact.py --fairing-kg 472.2 --tag f472`, 238 s, 8 workers)

Halves 236.1 kg; every ballistic coefficient scaled by the half mass (×2.698: 1.5 / 3 / 30 → 4.05 / 8.09 / 80.9 kg/m²;
same shells and drag area, assumed). Stored per-day pitch-over rate of the 175 kg baseline kept. Outputs
`results/AE443_FairingImpact_{daily,wind,summary,table}_f472.*`, `results/figs/fig_fairingimpact_1_map_f472.png`.

| Report §F.6.3 statement (175 kg) | 472.2 kg |
|---|---|
| Two 87.5 kg halves, β 3 kg/m² | Two 236.1 kg halves, β 8.1 kg/m² |
| ~1,118 km downrange | 1,121–1,129 km |
| 42-minute descent | ≈ 27 min (fall 1,622–1,629 s) |
| Halves ~1 km apart | 1.2 km (unchanged) |
| Within ~20 km of the S1 impact point | 22–29 km |
| Closest 205 km off the US coast (Apr 6), up to ~640 km by May | 207–208 km (Apr 6), up to 632 km |
| Never closer than 317 km to Bermuda (wind incl.) | 362 km |
| Worst 95 % wind case 55 km from land | **113 km** (β 4.05, Apr 6, wind from 67.5°) |

Heavier halves fall faster and drift less: every stand-off improves. "Inside the stage-1 dispersed footprint" not
re-checked (22–29 km from the S1 nominal; the footprint spans hundreds of km along track).
