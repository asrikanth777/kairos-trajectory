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

## Allowable 1σ at 99.865 %/day (worst day Apr 26; 90 % bootstrap interval over base samples)

`results/AE443_MR_allowable.csv`, curves in `AE443_MR_scan.csv`.

| Errors carrying σ (others 0) | C2 as flown | C1 as flown | C1, full booked MGA |
|---|---|---|---|
| S2 engine O/F only | 0.25 % (0.23–0.27) | 0.41 % | 0.16 % (0.13–0.19) |
| S2 loading O/F only | 0.25 % (0.24–0.28) | 0.42 % | 0.16 % |
| S2 engine + loading, each | 0.18 % (0.17–0.19) | 0.29 % | 0.12 % (0.10–0.14) |
| S1 engine + loading, each | 0.68 % (0.63–0.74) | never fails to 1 % | 0.44 % |
| All four, each | **0.17 % (0.15–0.18)** | 0.27 % | **0.10 % (0.09–0.13)** |

C2 with the full MGA fails at σ = 0 (known, D2). Apr 6 allows about 20 % more (all four: 0.20 % C2, 0.15 % C1 + MGA).

P(C2 fail) on Apr 26 with all four at 0.25 / 0.5 / 1 %: 0.81 % / 8.4 % / 30 % (target 0.135 %).

## Reading

- Stage 2 decides it. Per kg stranded, stage 2 costs 12× what stage 1 does.
- With no in-flight O/F control, stage-2 engine and loading O/F must each be held to about 0.18 % 1σ (0.12 % with the
  full MGA) for the vehicle to meet 99.865 %/day. It is a derived requirement on propulsion / ground ops, or the case
  for a PU system or a fuel bias at loading. Whether 0.18 % is achievable is propulsion's to answer: no sourced value
  here.
- The 100 m/s allowance can't absorb this: at 0.5 % 1σ the mean stage-2 penalty alone is ~110 m/s.

## Fuel bias at loading (2026-12-13, `python scripts/mr_loading_scan.py bias`, ~20 min)

Loaded O/F = L0 · (1 + b) · (1 + e_load), b < 0: extra methane at the same total load. At zero error it strands fuel
(nominal cost); it protects against the expensive side (fuel out first, oxidiser stranded). Per σ and criterion the
stage-2 bias b2 minimises P(fail) on a 0.01 % grid (0 to −2 %); the stage-1 bias b1 minimises stage 1's own penalty
quantile (separable, approximation). `results/AE443_MR_bias.csv`, `AE443_MR_bias_allowable.csv`.

| Apr 26 (worst) | Allowable σ, no bias | With optimal bias | Bias at that σ (S2 / S1) | Nominal cost of the bias |
|---|---|---|---|---|
| S2 engine + loading, C2 | 0.18 % | **0.29 %** | −0.47 % / — | −47 m/s |
| All four, C2 | 0.17 % | **0.25 %** | −0.38 % / −0.62 % | −51 m/s |
| S2 engine + loading, C1 + full MGA | 0.12 % | 0.17 % | −0.21 % / — | −21 m/s |
| All four, C1 + full MGA | 0.10 % | 0.14 % | −0.17 % / −0.36 % | −25 m/s |

Apr 6: 0.22 → 0.36 % (S2, C2), 0.20 → 0.32 % (all four).

- A bias of about 1.5σ in loaded O/F raises the allowable stage-2 σ by ~60 %. It costs ~50 m/s of nominal margin, paid
  every flight.
- It doesn't remove the requirement: even biased, stage 2 needs O/F held to ~0.3 % 1σ (0.25 % for all four).
- Limits: the bias is optimised per σ and per criterion (one bias in practice, and it needs the σ to be known);
  optimised on the same draws and base samples it is scored on (slightly optimistic); σ grid 0.02 %.

## Open

1. Propulsion: engine O/F 1σ (Raptor 3, Archimedes), loading accuracy, PU system or fuel bias (bias trade above).
2. Flown MC ≥ 2,500 samples per governing day at the allocation, to confirm (step 3 of the plan).
3. Rerun Apr 28 policy (a) with the ±9 % table, or retire Apr 28 as the worst-day proxy in favour of Apr 26.
4. Winds / density vs the allowance (separate check).
