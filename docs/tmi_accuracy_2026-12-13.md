# TMI injection accuracy vs TRAJ-TMI-003 (2026-12-13)

Item 1 of the post-§10 list (docs/status_2026-12-12.md). Closes the second half of C1 (mission success = margin after
TMI ≥ 0 **and** injection within TRAJ-TMI-003; docs/success_criteria_2026-12-12.md). Until now TMI-003 was derived from
an assumed 1 m/s (1σ per axis) cutoff error and no navigation or cutoff Monte Carlo had been run (report §C.8.4).

Code: `src/kairos/injection.py` (two-body Jacobian at TECO), `tests/test_injection.py` (3 tests: dC3/dv = 2v, linear map vs
full map, out-of-plane), `scripts/tmi_accuracy_mc.py` (~3 min). Outputs `results/AE443_TMI_accuracy_{jacobian,scan,
allocation,C1}.csv`, `results/figs/fig_tmi_accuracy.png`, log `results/tmi_accuracy_2026-12-13.log`.

## Inputs and assumptions

Team inputs taken verbatim (CDR report, non-trajectory sections; Adi 2026-12-13): navigation = 3 Honeywell HG9900 IMUs + 3
GNSS receivers, one per string; the filter uses GNSS when available and propagates inertially otherwise (§D.3.6, Table 96).
The report gives **no navigation accuracy** (avionics will do the error budget against AV-REQ-019) and **no Archimedes
shutdown-impulse dispersion**. Both are therefore scanned, and the result is the allocation they must meet. Cutoff timing is
ours (GNC-013 loop rate was removed for lack of bending-mode data), so it is scanned too.

| # | Assumption |
|---|---|
| A1 | Linear two-body map at the TECO state of each day's baseline flight (`flight.baseline`, 472.2 kg vehicle). Planar state lifted to 3-D, orbit plane = x-y. Errors in the local RSW frame at TECO. |
| A2 | Cutoff on *estimated* C3: the true injection error is minus the navigation error at TECO plus the cutoff execution error. |
| A3 | Navigation: position σ_p and velocity σ_v per RSW axis, zero-mean normal, independent of each other and of the cutoff. |
| A4 | Cutoff timing: uniform over one guidance cycle, ±a/(2f) along the velocity, a = 6.00 g at TECO (stage 2 held at the 6 g cap). |
| A5 | Shutdown impulse: zero-mean normal σ_i [m/s] along the velocity. |
| A6 | TMI-003 kept as written: \|ΔC3\| ≤ 0.07 km²/s² and asymptote direction ≤ 0.11°, "3σ" read as P(both within) ≥ 99.73 %; also shown against 99.865 %. |
| A7 | C1 = P(margin ≥ 0) × P(within TMI-003); independent because cutoff is on achieved C3. P(margin ≥ 0) from the policy-(a) tail model. |
| A8 | Linear-model MC, 400,000 samples per configuration (resolution ~3e-6). |

## Results

**Check:** with 1 m/s per axis velocity error only and the old per-quantity 3σ RSS, Apr 6 gives 0.0680 km²/s² and 0.1063°,
reproducing the TMI-003 derivation exactly.

**Sensitivities (worst day Apr 28; Apr 6 / 26 within 10 %):**

| Error at TECO | ΔC3 [km²/s²] | Asymptote [deg] |
|---|---|---|
| Along-track velocity, per m/s | 0.0228 | 0.031 |
| Radial velocity, per m/s | 0.0008 | 0.010 |
| Out-of-plane velocity, per m/s | 0 | 0.0028 |
| Radial position, per 100 m | 0.0018 | 0.0027 |

Along-track velocity dominates both: TMI-003 is essentially "along-track velocity error at cutoff ≤ ~1 m/s (1σ)". The C3
tolerance alone corresponds to 3.07 m/s of along-track error.

**What it takes to meet TMI-003 (worst day, nav position 100 m/axis): maximum navigation velocity error, 1σ per axis [m/s]**

| Cutoff cycle | Shutdown impulse 1σ 0 | 0.1 | 0.25 | 0.5 | 1.0 m/s |
|---|---|---|---|---|---|
| 10 Hz | 0.09 | none | none | none | none |
| 25 Hz | 0.83 | 0.82 | **0.79** | 0.66 | none |
| 50 Hz | 0.97 | 0.96 | 0.93 | 0.82 | none |
| 100 Hz | 1.0 | 1.0 | 0.97 | 0.87 | 0.10 |

(3σ reading; against 99.865 % about 0.06–0.07 m/s lower, e.g. 0.72 at 25 Hz / 0.25 m/s. `_allocation.csv`.)

Read-out:
- **The 1 m/s planning value does not meet TMI-003 once any cutoff error is added**: TMI-003 was set right at the edge of a
  1 m/s, zero-cutoff-error case. At 1 m/s navigation, 25 Hz and 0.25 m/s impulse, 1.2 % of injections fall outside (C1 would
  fail the 99.865 % target on that alone).
- **Cutoff execution is a large part of the budget.** At 6 g each 1 ms of cutoff timing is 0.059 m/s. A 10 Hz cycle (±2.9 m/s)
  breaks TMI-003 by itself; 25 Hz (±1.2 m/s) uses about half of the C3 tolerance with perfect navigation (99.73 % |ΔC3| =
  0.038 km²/s²). Our GNC needs a cutoff timed to ≲ 10 ms (1σ), i.e. ≥ 25 Hz or a timer-commanded cutoff.
- **Shutdown impulse σ must be ≤ ~0.5 m/s**; at 1 m/s nothing else can close the budget.
- **Navigation position**: 100 m per axis is negligible (P outside 5.3e-5 vs 4.8e-5 at 0 m); 1 km per axis is not
  (8.3e-3). GNSS-aided navigation (the team architecture) should be far below 100 m; an inertial-only solution after the
  ~25 min to TECO is the case to watch (avionics' AV-REQ-019 analysis).
- **C1 is then set by injection, not margin.** With policy (a), P(margin < 0) is ~1e-7 on the worst day; with navigation
  0.5 m/s, 25 Hz, 0.25 m/s impulse, P(outside TMI-003) is 5e-5, so P(C1 fail) ≈ 5e-5: meets the target. At navigation 1 m/s
  it is 1.2 %: fails.

## Proposed allocation (for Adi to decide; nothing in the requirements sheet changed)

Worst day, meeting 99.865 % with margin for the unknowns:

| Owner | Quantity (1σ) | Proposed |
|---|---|---|
| Avionics (AV-REQ-019 / GNC-007) | Navigation velocity at TECO, per axis | ≤ 0.5 m/s |
| Avionics | Navigation position at TECO, per axis | ≤ 100 m |
| Propulsion | Archimedes shutdown impulse | ≤ 0.25 m/s |
| Ours (GNC) | Cutoff timing | ≤ 10 ms (≥ 25 Hz cycle or timer cutoff) |

With these, P(outside TMI-003) ≈ 5e-5 per day and P(C1 fail) ≈ 5e-5 on the worst day.

## Decisions for Adi

1. Adopt the allocation above as derived requirements (TMI-003 numbers unchanged), or relax TMI-003 instead? Relaxing
   needs the customer's TCM budget (ask outstanding).
2. Cutoff timing requirement on our GNC (≤ 10 ms 1σ): add as a requirement (it replaces part of the removed GNC-013)?
3. Report text §C.8.4 says "the requirement amounts to about 1 m/s (1σ) of combined navigation and cutoff error". That
   holds for the combination, but it is the edge, not a budget: slides should say ≤ 0.5 m/s navigation + ≤ 10 ms cutoff
   timing + ≤ 0.25 m/s shutdown impulse.

## Limits

Linear two-body map (higher-order terms negligible at these sizes: test vs full map < 1e-4); no TCM modelling; no attitude
error during the burn beyond what ends up in the velocity error; independence of all sources assumed; injection error not
correlated with the performance dispersions (A7).

## Decisions (Adi 2026-12-13)

1. **Relax TMI-003** rather than impose the allocation. New tolerance values not set yet: they need a stated basis
   (navigation σ, cutoff timing, shutdown impulse), and cutoff timing is on hold (decision 2).
2. Cutoff-timing requirement: **on hold**.
3. Report/slide wording point: dropped.

## Relaxed TMI-003 values (Adi 2026-12-13, basis chosen; `scripts/tmi_relaxed.py`, `results/AE443_TMI_relaxed.csv`)

Basis (assumptions, stated as such): navigation velocity 1 m/s 1σ per RSW axis (report §C.8.4 planning value), navigation
position 100 m per axis, cutoff timing uniform over a 25 Hz cycle (an **assumption**, not a requirement: the cutoff-timing
requirement stays on hold), Archimedes shutdown impulse 0.25 m/s 1σ. Tolerance shape kept: (|ΔC3|, angle) = k × (0.07 km²/s²,
0.11°); 2,000,000 samples per day, worst day governs.

| Sizing | Requirement on P(within) | k (worst day) | |ΔC3| [km²/s²] | Angle [deg] |
|---|---|---|---|---|
| Current TMI-003 on this basis: P(within) 98.70 % (Apr 6) / 98.84 % (Apr 26, 28), fails | — | 1.0 | 0.07 | 0.11 |
| Injection alone at 99.865 %/day | 0.99865 | 1.262 (Apr 6) | 0.0883 | 0.139 |
| C1 at 99.865 % with the full booked MGA (D2/D6: σ_e 0.25 %, no fairing MGA) | 0.99865 / (1 − 4.1e-4) | 1.288 (Apr 28) | 0.0901 | 0.142 |
| C1 at 99.865 % with the full booked MGA at the 10 m/s daily-window edge | 0.99865 / (1 − 6.2e-4) | 1.312 (Apr 28) | 0.0919 | 0.144 |
| Marginal 99.865 % quantiles (each alone, worst day) | — | — | 0.0874 | 0.134 |

**Proposed relaxed TRAJ-TMI-003: |ΔC3| ≤ 0.092 km²/s² and asymptote direction ≤ 0.145° (about 31 % looser), 3σ read as
99.865 %/day** (Adi 2026-12-13; first proposed as 0.091 / 0.143 = k 1.3, moved so that C1 holds with the full MGA
across the whole 10 m/s daily window, `docs/window_tracking_2026-12-13.md` §1). P(within) on this basis 99.92–99.93 %. Without the customer's TCM budget this is
"what the system delivers on the stated basis", not "what the payload needs" (customer ask still outstanding).
