# Mixture-ratio and loading dispersions: allocation scan (2026-12-13)

Adi 2026-12-13: allocation scan (no sourced σ exists; propulsion's lane), no PU system; winds/density stay in the
allowance (separate check, not done yet); ≥ 2,500 flown samples per governing day as the follow-up.
Script `scripts/mr_loading_scan.py` (`curves` 48 s on 12 workers, `check` ~1 min, `scan` ~1 min). No `src/` change.

## Model (assumptions)

- No propellant-utilisation system: engine O/F error e_eng and loaded-O/F error e_load are constant over the burn.
- Loads biased as in the baseline (both tanks dry together at nominal, `kairos.prop_effects`); an error strands the
  other tank's liquid (`stage_split`). Penalty = change of stage unusable mass dU, moved from propellant to burnout
  mass at fixed GLOW (`Vehicle.with_unusable`).
- Margin change from flown curves g_s(dU) per stage and day (`results/AE443_MR_curves.csv`), nominal stage-1 rate
  (re-optimising the rate changes it by ≤ 1.2 m/s, scratch check Apr 28).
- O/F error does not change Isp (assumption; the Isp dispersion roughly covers it).
- Four errors (S1/S2 × engine/loading) independent zero-mean normals, independent of the stored MC inputs.
- Base: stored policy-(a) samples, σ_e 0.25 % (D6), 800 per day; margin = base + g₁ + g₂ (additive).
- Apr 28 not scanned: its stored run used the old ±6 % rate table and draw 560 (thrust −7.5 %) sits at 84 m/s
  (status doc §9). Apr 26 has the same draws with the ±9 % table and a nominal margin within 0.06 m/s of Apr 28, so it
  governs here.
- The base tail beyond 800 samples is not resolved: policy (a) alone gives P(C2) ≤ 5.4 × 10⁻⁵ (status doc §11).

## Checks

| Check | Result |
|---|---|
| Vectorised dU vs `prop_effects.stage_split` | exact (assert in `scan`) |
| Rerun of 50 stored samples | max 0.07 m/s from stored |
| Additivity, 50 dispersed samples, all four errors at 0.5 % 1σ, Apr 28 | additive − flown −0.1 ± 2.0 m/s, max 6.8 m/s, for penalties 18–402 m/s (`AE443_MR_additivity.csv`) |
| Curve linearity | S2 −0.358 m/s/kg at 250 kg → −0.335 at 1,650 kg; S1 −0.0293 → −0.0288; same on all days |

## Cost per 1 % O/F error (flown, Apr 26)

| | S1 | S2 |
|---|---|---|
| Engine O/F −1 % / +1 % | −77 / −21 m/s | −287 / −97 m/s |
| Loaded O/F −1 % / +1 % | −22 / −77 m/s | −99 / −285 m/s |

One-sided: any error costs margin. The penalty is skewed, so this part can't use a normal-tail fit.

## Flown MC (2,500 samples per day, `KAIROS_WORKERS=4 python scripts/mr_flown_mc.py`, 21 min)

Fresh draws (seed 20261215), policy (a) σ_e 0.25 % with the day's ±9 % rate table, all four O/F errors at 0.17 % 1σ
(the first scan's allocation), each sample flown once. `results/AE443_MRFlown_{Apr26,Apr06}_samples.csv`,
`_summary.csv`, `_variance.csv`, log `results/mr_flown_mc_2026-12-13.log`.

| | Apr 26 | Apr 6 |
|---|---|---|
| Mean / SD margin after TMI | 387.5 / 95.6 m/s | 420.9 / 95.6 m/s |
| C2 failures, flown | **6 / 2,500** (P 2.4e-3, upper 95 % 4.7e-3) | 3 / 2,500 (1.2e-3, upper 3.1e-3) |
| C1 failures, flown | 1 (−3.6 m/s) | 0 |
| Scan prediction on the stored 800-sample base | 3.8 | 1.2 |
| Scan prediction on this run's own base | 5.0 | 1.8 |
| **Base only (no O/F error): C2 failures** | **0 / 2,500** (min 110 m/s) | 0 / 2,500 (min 144 m/s) |

- The flown count agrees with the scan scored on the same base (6 vs 5.0, Poisson). The stored 800-sample base has a
  lighter tail than the 2,500 new draws, so the first scan was ~10 % optimistic on the allowable σ. The scan now uses
  the flown base (`mr_loading_scan.BASE = "flown"`; `--base-stored` for the old one).
- **Zero-failure demonstration, policy (a) as flown (no O/F errors):** 0 / 2,500 on both days. Counted 95 % upper
  bound 1.2e-3 < 1.35e-3, with no tail model. This is the base estimate (flown minus the additive O/F penalty, error
  −0.1 ± 2.0 m/s), and the lowest sample is 10 m/s from the limit, so the margin of the demonstration is thin.
- 0.17 % is beyond the corrected allocation (0.149 %), which is why Apr 26 misses: 2.4e-3 vs 1.35e-3.

### Variance of the margin (flown, linear fit R² 0.993, SD 95.6 m/s; same on both days)

| Input | Share |
|---|---|
| S2 Isp | 38 % |
| S2 dry mass | 27 % |
| **S2 O/F penalty (engine + loading at 0.17 %)** | **15 %** |
| S1 Isp | 10 % |
| S1 thrust (after policy (a)) | 4 % |
| S1 dry mass | 2 % |
| S1 O/F penalty | 1 % |
| S2 thrust, C_D, estimator error | < 0.5 % each |

Policy (a) leaves stage-1 thrust with 4 % of the variance (it was the cliff in open loop). Stage 2 is two thirds.

## Allowable 1σ at 99.865 %/day (worst day Apr 26; base = flown 2,500; 90 % bootstrap interval)

`results/AE443_MR_allowable.csv`, curves in `AE443_MR_scan.csv`. First-scan values (stored 800 base) in brackets.

| Errors carrying σ (others 0) | C2 as flown | C1 as flown | C1, full booked MGA |
|---|---|---|---|
| S2 engine O/F only | 0.23 % (0.18–0.26) [0.25] | 0.41 % | 0.11 % [0.16] |
| S2 loading O/F only | 0.24 % (0.18–0.27) [0.25] | 0.42 % | 0.11 % [0.16] |
| S2 engine + loading, each | **0.17 % (0.12–0.19)** [0.18] | 0.29 % | **0.08 %** [0.12] |
| S1 engine + loading, each | 0.64 % (0.50–0.71) [0.68] | never fails to 1 % | 0.31 % [0.44] |
| All four, each | **0.15 % (0.10–0.17)** [0.17] | 0.27 % | **0.07 %** [0.10] |

- C2 with the full MGA fails at σ = 0 (known, D2).
- C1 with MGA has no interval: in some bootstrap resamples it fails already at σ = 0, because the base tail with the
  full MGA sits near the target.
- Apr 6 allows about 30 % more (all four: 0.20 % C2, 0.13 % C1 + MGA).
- The intervals are wide on the low side: a few base samples near 110 m/s decide the crossing.

## Reading

- Stage 2 decides it. Per kg stranded, stage 2 costs 12× what stage 1 does.
- With no in-flight O/F control, stage-2 engine and loading O/F must each be held to about 0.17 % 1σ (0.08 % with the
  full MGA) for the vehicle to meet 99.865 %/day. It is a derived requirement on propulsion / ground ops, or the case
  for a PU system or a fuel bias at loading. Whether 0.17 % is achievable is propulsion's to answer: no sourced value
  here.
- The 100 m/s allowance can't absorb this: at 0.5 % 1σ the mean stage-2 penalty alone is ~110 m/s.

## Fuel bias at loading (2026-12-13, `python scripts/mr_loading_scan.py bias`, ~20 min)

Loaded O/F = L0 · (1 + b) · (1 + e_load), b < 0: extra methane at the same total load. At zero error it strands fuel
(nominal cost); it protects against the expensive side (fuel out first, oxidiser stranded). Per σ and criterion the
stage-2 bias b2 minimises P(fail) on a 0.01 % grid (0 to −2 %); the stage-1 bias b1 minimises stage 1's own penalty
quantile (separable, approximation). `results/AE443_MR_bias.csv`, `AE443_MR_bias_allowable.csv`.

Base = flown 2,500 samples (rerun 2026-12-13; first-run values on the stored 800 in brackets).

| Apr 26 (worst) | Allowable σ, no bias | With optimal bias | Bias at that σ (S2 / S1) | Nominal cost of the bias |
|---|---|---|---|---|
| S2 engine + loading, C2 | 0.166 % | **0.251 %** [0.29] | −0.44 % / — | −44 m/s |
| All four, C2 | 0.149 % | **0.212 %** [0.25] | −0.36 % / −0.57 % | −48 m/s |
| S2 engine + loading, C1 + full MGA | 0.078 % | 0.107 % [0.17] | −0.12 % / — | −12 m/s |
| All four, C1 + full MGA | 0.066 % | 0.085 % [0.14] | −0.10 % / −0.21 % | −14 m/s |

Apr 6: 0.21 → 0.34 % (S2, C2), 0.20 → 0.29 % (all four).

- A bias of about 1.7σ in loaded O/F raises the allowable stage-2 σ by ~50 %. It costs ~45 m/s of nominal margin,
  paid on every flight.
- It doesn't remove the requirement: even with the bias, stage 2 needs O/F held to ~0.25 % 1σ (0.21 % for all four).
- Limits: the bias is optimised separately for each σ and criterion (in practice one bias serves all, and choosing it
  needs the σ to be known). It is optimised on the same draws and base it is scored on, which is slightly optimistic.
  σ grid 0.02 %.

## Open

1. Propulsion: engine O/F 1σ (Raptor 3, Archimedes), loading accuracy, PU system or fuel bias (bias trade above).
2. ~~Flown MC~~ done (above). ~~Winds / density~~ done (`docs/winds_density_2026-12-13.md`).
3. Apr 28: its tail-model results stand (±9 % table); only the stored Apr 28 MC samples carry the ±6 % artefact.
   Apr 26 is the worst day for the O/F results.
