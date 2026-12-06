# Unattended run, 2026-11-28: stage-1 burnout fix, fairing sweep, clean rerun, Monte Carlo on the pitch-over

Branch `unattended-2026-11-28`, not merged. Adi approved three items before leaving: resume the dispersion Monte Carlo
on the pitch-over, a fairing-mass sweep for payloads, and a clean rerun. The 200 km parking-orbit refresh was dropped
(250 km stays: restart-failure lifetime argument). Every number below comes from code run on this branch.

## 1. Bug found and fixed: stage 1 burned propellant it does not have when the 6 g cap is never reached

**Where:** `src/kairos/stage1.event_times` (nominal branch).

**What:** the stage-1 throttle-down point is m_sw = T1 / (6 g) = 125,037 kg. The baseline burnout mass is
m_f,1 = 120,318 kg (stage-1 dry + full stage 2), so the baseline throttles down and is unaffected. When m_sw ≤ m_f,1,
the cap is never reached, but the code still returned t_sw = (m0 − m_sw)·c/T (later than true burnout) and
t_bo = t_sw + (c/a)·ln(m_sw/m_f,1) (with a negative log). `stage1.fly` integrates to the last event time, t_sw, at full
thrust, so the mass fell below m_f,1 and stage 1 gained Δv from propellant that does not exist. The engine-out branch
already had the guard (`m_sw2 > mf`); the nominal one did not. The docstring ("= t_bo if never") shows the intent.

**When it triggers:** S1 thrust below about −3.8 % at nominal masses, or extra mass carried by stage 1 above about
4.7 t (fairing, dry-mass growth), or a mix.

**Fix:** if m_sw ≤ m_f,1, then t_sw = t_bo = (m0 − m_f,1)·c/T (full thrust to burnout). Test
`tests/test_stage1_cap.py` (fails on the old code, passes on the new): a 6 t fairing and −5 % S1 thrust both end at
exactly m_f,1 and the analytic burnout time; the baseline still throttles. `pytest`: 186 passed (183 + 3 new); the
golden test is unchanged because the baseline vehicle reaches the cap.

**What it changed (clean `run_all`, all 17 steps ok):**

| Output | Before | After |
|---|---|---|
| Tornado, Stage-1 thrust −5 % (adverse) | −41.6 m/s (5th bar) | **−88.8 m/s (4th bar)**, rate 0.3366 °/s, max-q 31.2 kPa |
| Tornado, Stage-1 thrust +5 % | +75.1 m/s | +75.1 m/s (unaffected) |
| RSS of adverse sensitivities | 272.5 m/s | **283.6 m/s** |
| Everything else in `results/` (daily CSV, IIP, missed pass, engine-out, tables) | | byte-identical (tables.json: timestamp only) |

**Consequences to note:**
- The R4 outline compared the RSS with the margin beyond reserve: worst day "272 vs 284 (inside by 12)". It is now
  283.6 vs 283.6, **inside by about 0**. Baseline 283.6 vs 318 (inside by 34); C3 11 283.6 vs 206 (exceeds by 78).
- CLAUDE.md, the R4 outline/cheat-sheet and the reserve doc say the stage-1 thrust rows "carry ≈ ±40 m/s model error".
  The old −41.6 vs +75.1 asymmetry was at least partly this bug. Whether the ±40 m/s statement still stands needs
  re-examining; I have not changed those docs.
- The stored instant-kick Monte Carlo (`AE443_Dispersions_*`, 2026-11-13) has 13 of 1,000 samples per case in the
  bugged regime, all in the low-thrust (low-margin) tail; e.g. thr1 −6.45 % shows +638 m/s after TMI, above the
  nominal 568. Its tail statistics are optimistic. At k = 2 about 7.6 % of samples would be affected.
- Not checked: `legacy_earth` has the same formula (comparison-only module, not fixed).

## 2. Fairing-mass sweep (for payloads)

`scripts/fairing_sweep.py` → `results/AE443_Fairing_sweep.csv`, `AE443_Fairing_summary.csv`, `fig_fairing_sweep.png`.

Assumptions:
1. Fairing carried from liftoff and dropped at a fixed time after stage-2 ignition: the case's fairing-free jettison
   time (½ρV³ < 1,135 W/m², assumed criterion), 18.35 s after S2 ignition = T+201.0 s (Apr 28: 18.41 s, T+201.1 s).
2. ½ρV³ at that fixed time falls with fairing mass (1,138 → 1,101 W/m² at 0 → 6 t), so the heating criterion stays
   met; no re-timing needed. (The 0 kg point reads 1,138 rather than 1,135 because the check interpolates linearly on
   the 0.5 s history; 1 % tolerance used.)
3. Pitch-over rate re-optimised per point (scan 0.50–0.70 °/s + bounded refine), stage-2 guidance re-solved; finite TMI.
4. Fairing is on top of GLOM 512,446 kg; Charlie's sizing unchanged. Whether GLOM already holds a fairing is open.
5. Grid 0–3,000 kg / 250 kg (agreed) plus 3,500–6,000 kg / 500 kg to find the zero crossing.

Results (margin triple, m/s: after TMI / beyond reserve / beyond reserve + allowance):

| Case | 0 kg | 1,500 kg | 3,000 kg | 6,000 kg | Slope | Zero beyond allowance |
|---|---|---|---|---|---|---|
| Apr 6 (C3 8.43) | 568 / 318 / 218 | 526 / 276 / 176 | 485 / 235 / 135 | 403 / 153 / 53 | −2.78 m/s per 100 kg | not within 6 t |
| Apr 28 worst day (C3 9.78) | 534 / 284 / 184 | 492 / 242 / 142 | 450 / 200 / 100 | 369 / 119 / 19 | −2.77 | not within 6 t |
| C3 11 (sizing) | 456 / 206 / 106 | 414 / 164 / 64 | 372 / 122 / 22 | 291 / 41 / −59 | −2.78 | **3,812 kg** |

The zero-fairing points reproduce the baseline (568.32) and the daily CSV (Apr 28: 533.57 vs 533). The 1,500 kg cost
(−41.8 m/s) matches the 2026-11-12 estimate (−41.9). Linear to 6 t after the fix (before the fix, the curve went flat
above 4.7 t: that is how the bug was found). The pitch rate falls 0.595 → 0.52 °/s and max-q 35.8 → 34.6 kPa over 0–6 t.

For payloads, in one line: **each 100 kg of fairing costs 2.8 m/s; at the C3 11 sizing point the margin beyond reserve +
allowance is used up at about 3.8 t; on every day of the period it is not used up below 6 t.**

## 3. Dispersion Monte Carlo on the pitch-over

`python scripts/dispersions_mc.py` (defaults: fixed k = 3 and k = 2 × 5,000, reopt k = 3 × 1,000; seed 20261113, the
same unit draws as the 2026-11-13 run), on the fixed stage-1 code. 4,477 s on 10 workers. Outputs
`results/AE443_DispersionsPO_samples.csv`, `AE443_DispersionsPO_summary.csv`; the instant-kick files are kept.

Script changes: `--turn pitchover` (default) or `kick`; the nominal turn per case is re-optimised in the script
(0.5949 °/s Apr 6 and C3 11, 0.5976 °/s Apr 28) instead of read from the old engine-out sweep; reopt searches
0.30–1.10 °/s in 0.05 steps, then a bounded refine. Inputs and bounds unchanged (Isp ±2 %, thrust ±5 %, C_D ±20 %,
dry mass ±10 %, independent normals, σ = bound / k; k = 3 is an assumption, as before).

**Reopt (turn re-optimised per sample: perfect knowledge, the optimistic bracket), k = 3, margin after TMI [m/s]:**

| Case | Mean | SD | 0.135 % (−3σ) | 5 % | P(< reserve) | P(< reserve + allowance) | Old instant-kick run (same columns) |
|---|---|---|---|---|---|---|---|
| Apr 6 | 568.6 | 94.8 | 303.7 | 415.6 | 0.0 % | 0.8 % | 569.0 / 94.6 / 303.8 / 415.9 / 0.0 % / 0.8 % |
| Apr 28 | 533.8 | 94.7 | 269.0 | 380.9 | 0.1 % | 1.6 % | 534.2 / 94.6 / 269.1 / 381.3 / 0.1 % / 1.6 % |
| C3 11 | 455.8 | 94.8 | 190.9 | 302.8 | 1.0 % | 13.3 % | 456.2 / 94.6 / 191.0 / 303.1 / 1.0 % / 13.2 % |

- Pitch-over vs instant kick, sample by sample (reopt, samples outside the bugged regime): −0.13 ± 0.11 m/s. The
  pitch-over changes nothing here, as in the engine-out comparison.
- The 13 samples per case that hit the stage-1 bug in the old run lose 3–102 m/s now (e.g. thr1 −6.45 %: 637.9 →
  535.6), but none sits in the extreme low tail, which is set by stage-2 dry mass and Isp. So the old reopt summary
  stands to within 0.4 m/s and 0.1 percentage point.
- No sample fails to reach orbit.

**Fixed (turn held at the nominal rate: open-loop stage 1, the pessimistic bracket):**

| Case | k | No orbit | Median | P(< reserve) | P(< reserve + allowance) |
|---|---|---|---|---|---|
| Apr 6 | 3 | 333 / 5,000 (6.7 %) | 424.7 | 27.4 % | 37.7 % |
| Apr 28 | 3 | 336 (6.7 %) | 389.6 | 30.7 % | 42.7 % |
| C3 11 | 3 | 333 (6.7 %) | 311.9 | 39.3 % | 57.4 % |
| Apr 6 | 2 | 753 (15.1 %) | 275.0 | 47.4 % | 57.1 % |
| Apr 28 | 2 | 754 (15.1 %) | 239.6 | 50.9 % | 61.2 % |
| C3 11 | 2 | 753 (15.1 %) | 162.2 | 58.7 % | 70.9 % |

(No-orbit samples count as failures in the probabilities; mean and SD of the survivors are in the CSV.)

The no-orbit cases are a cliff in stage-1 thrust (Apr 6, k = 3): **every** sample below −3 % fails, 37 % of those
between −2 % and −3 %, none above −2 %. Checked that it is physics, not the guidance solver: at thr1 −3.2 % with the
nominal 0.5949 °/s, MECO is at 48.0 km with γ = 1.5° (nominal 92.8 km, 17.0°); a rate continuation from 0.40 °/s
with warm starts reaches an orbit only up to 0.55 °/s. At −2.05 % MECO is 64.2 km, γ 6.9°, and it does reach orbit.
Mechanism (inferred, not isolated): the gravity turn after a fixed pitch-over is very sensitive to thrust; about
5° of MECO flight-path angle per 1 % of thrust here. The instant kick shows the same cliff (smoke test before the
fix: 6 of 25 no-orbit for the kick vs 4 of 25 for the pitch-over, same samples), so this is not new with the
pitch-over. The old fixed-mode results were not kept in `results/`, so there is no stored comparison.

**What this means (for Adi to judge):** the truth lies between the brackets, and the gap is entirely stage-1 thrust.
With σ(thr1) = 1.67 % (±5 % read as 3σ), a fixed open-loop stage-1 program is not viable; with a measured-thrust or
closed-loop stage-1 update it is the reopt column. Two levers: (a) ask propulsion for the real Raptor 3 thrust
dispersion (if 3σ is ~1–2 %, the cliff is outside it); (b) model a thrust-adaptive stage-1 program (e.g. pitch-over
end on velocity or a day-of-launch/measured-thrust rate update). Neither was done.

## 4. Not done / open

- Docs and slides still quote −41.6 m/s / RSS 272 and "±40 m/s model error"; left for Adi to decide (CLAUDE.md
  snapshot included).
- Old instant-kick MC files kept unchanged for comparison; they predate the fix.
- Decide whether `AE443_DispersionsPO_*` replaces the instant-kick MC in CLAUDE.md and the slides.
- Propulsion ask (not yet in the team request doc): Raptor 3 thrust dispersion (3σ) and whether stage 1 gets a
  measured-thrust guidance update; it decides which MC bracket is real.
- Fairing sweep → payloads: CSV + figure ready; the "on top of GLOM?" question to Charlie still applies.
