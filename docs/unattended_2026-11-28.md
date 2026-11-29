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

PENDING (running).

## 4. Not done / open

- Docs and slides still quote −41.6 m/s / RSS 272 and "±40 m/s model error"; left for Adi to decide (CLAUDE.md
  snapshot included).
- Old instant-kick MC files kept unchanged for comparison; they predate the fix.
