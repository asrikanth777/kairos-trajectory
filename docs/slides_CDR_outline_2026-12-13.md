# CDR slides: trajectory, performance and GNC: outline (final structure 2026-12-13: 6 main slides + backup)

Supersedes `slides_R4_outline.md`. Basis: final vehicle (fairing 472.2 kg, 12-10 budget, LC-48, 250 km, reserve 0,
35 kPa throttle, policy (a)). The CDR report keeps 175 kg; the slides use the regenerated 472.2 kg numbers.
Every number comes from a generated file named on its slide. Rerun before quoting if the code has changed.

- **Framing (Adi 2026-12-13):** self-contained trajectory/GNC work. No other subsystem is named, and nothing is a
  request to another team. What another subsystem would supply appears as **our assumption** or as a **derived value
  our results need**.
- **NEW / CHANGED** tags mark differences from Thursday's (12-10) analysis as printed in the report. Risk assessment
  and Q&A prep: `docs/new_since_1210_presentation_risk_2026-12-13.md`.
- **Probabilistic detail** per slide: `docs/slide_notes_probabilistic_2026-12-13.md`.

## The story in four sentences

1. The trajectory closes every day of a 48-day period with ≥ 344 m/s beyond the 100 m/s allowance.
2. With stage-1 guidance that adapts to sensed thrust, it stays above the allowance in 2,500 of 2,500 dispersed flights
   per day, and its worst flight still reaches Mars in a bounding wind and density case.
3. The margin depends on two things that must be managed, mass growth and stage-2 mixture ratio; we derived the
   limits for both.
4. Each has a lever: a lower parking orbit (+79 m/s) and a fuel bias.

## Deck principles

- Short titles that state the finding; ≤ 3 bullets; details in the speaker notes.
- Margins as the triple (after TMI / beyond the 100 m/s allowance / beyond allowance + 3σ) or as a probability.
- Footer on every probabilistic slide: σ = sensitivity range / 3 (assumed); target 99.865 %/day [TBR].
- Main deck = findings and decisions; trades and detail in backup.

---

## Main deck (6 slides, 6 minutes)

PDR format: header "TRAJECTORY | …", figure plus short bullets or a table, "Link" footer to the source. Engine-out is not
part of this section. Lecture 7 (CDR overview) entrance criteria are covered as noted per slide; the four gaps found on
12-13 (limitations, consistency, closed trades, requirements) are closed by one line each, built in below.
The section title slide (Trajectory, Performance & GNC · Adi Srikanth) is not timed.

| Time | # | Slide |
|---|---|---|
| 0:00–0:45 | 1 | Key decisions from PDR |
| 0:45–1:45 | 2 | Launch window and CONOPS |
| 1:45–2:45 | 3 | Margin and loss budget |
| 2:45–3:45 | 4 | Dispersions |
| 3:45–5:00 | 5 | Margin conditions |
| 5:00–6:00 | 6 | Risks and path forward |

### 1. TRAJECTORY | KEY DECISIONS FROM PDR [PDR 16 + 17]

Opening line (replaces the overview slide): "LC-48 · Apr 6 – May 23, 2033 · 250 km parking orbit + Type I transfer ·
arrival Oct 1, 2033 for the Apr 6 launch."
**Consistency line** (Lecture 7: assumptions consistent across the design): "Trajectory flies the final mass budget
(12-10) and engine data; fairing 472.2 kg (updated since the report, −7.5 m/s)."

| Item | PDR Treatment | CDR Treatment | Why it changed |
|---|---|---|---|
| Vehicle basis | PDR sizing, GLOM 512,446 kg | final mass budget, GLOW 474,645 kg incl. 472.2 kg fairing | final vehicle |
| Stage-1 turn | 1.36° instant pitch kick | finite pitch-over, 1.1656 °/s | realistic turn; rate optimised |
| Max q | 35.8 kPa at T+62 s | 35.0 kPa at T+57.6 s, held by a stage-1 throttle | q limit |
| Ascent losses | 1,530 m/s | 1,551 m/s (+ 11 yaw) | finite turn, throttle |
| Margin policy | 250 m/s reserve + 100 m/s allowance | reserve removed: pressurant gas and chilldown modelled; allowance kept; probabilistic criteria | margin on modelled physics |
| Margin after TMI (Apr 6) | +568 m/s | +476.7 m/s | gas, chilldown, fairing booked |
| SECO-1 / TECO | T+471 s / T+1,516 s | T+518 s / T+1,544 s | final vehicle masses and stage-1 turn; coast set by launch geometry |
| Dispersions | one-at-a-time sensitivities | full-mission Monte Carlo, adaptive stage-1 guidance | CDR robustness |

- Speaker note: PDR's third margin (+218, beyond reserve + allowance) and the CDR's (+144, beyond allowance + 3σ) are
  different quantities.
- Backup: BA1 (overview), B1.

### 2. TRAJECTORY | LAUNCH WINDOW AND CONOPS [PDR 18 + 19]

**CHANGED since PDR (event times).** Left: `slide_launchperiod_1_margin.png`; right: CONOPS table.

- **Launch period:** Apr 6 – May 23 (48 days); opens on the 37° + 1.5° azimuth hold, closes when C3 exceeds 11.
  Margin **beyond the allowance** every day: +344 (worst, Apr 26–28) to +484 (best, May 16), +378 on Apr 6 (the
  numbers on the figure).
- **Daily window:** 138–181 min (Apr 6 liftoff 13:51 EDT); the 100 m/s buffer holds anywhere in the window.

| Phase | Event | CDR | PDR |
|---|---|---|---|
| Ascent | Liftoff, LC-48 | T+0 (13:51 EDT) | T+0 |
| | Pitch-over start | T+10 s | T+10 s (kick) |
| | Max q (35.0 kPa, 11.0 km) | T+57.6 s | T+62 s |
| | MECO + staging (82.2 km) | T+156.5 s | T+178.7 s |
| | Stage-2 ignition | T+160.5 s | T+182.7 s |
| | Fairing jettison (112.1 km) | T+185.1 s | T+201 s |
| Parking orbit | SECO-1, 250 km | T+8:38 | T+7:51 |
| | Coast + checkout | 15.7 min | ~16 min |
| TMI and separation | TMI burn (C3 8.43) | T+24:23 – 25:44 | to T+25:16 |
| | Spacecraft separation | T+26:44 (TECO + 60 s) | — |

- Caption: "If TMI is missed, the next opportunity is one orbit later (~90 min); each orbit costs < 1 m/s."
- Backup: B2, B3, BA2 (ascent profile), B20 (window), B30.

### 3. TRAJECTORY | MARGIN AND LOSS BUDGET [PDR 21]

Figure: `slide_dv_waterfall.png`.

- **Budget (Apr 6):** 13,116 m/s → 7,486 orbital speed + 1,562 losses + 3,591 TMI → 477 left (1,408 kg).
- **Margin (after TMI / beyond allowance / beyond allowance + 3σ, m/s):** Apr 6 +477 / +377 / +144; worst day
  +444 / +344 / +112.
- **Reserve removed:** replaced by modelled pressurant gas and chilldown plus the 3σ dispersion (232.5 m/s); the
  100 m/s allowance covers unmodelled losses on every flight. PDR gap "gas not booked": closed.
- **Footer (model limitations, Lecture 7):** "3-DOF point mass, windless baseline, constant Isp, optimised guidance;
  not cross-checked against an external tool (GMAT/POST)." Detail: BA5.
- Backup: B4, B18 (tornado), BA5.

### 4. TRAJECTORY | DISPERSIONS [PDR 22]

Figures: `slide_variance.png` (and `slide_dispersion_margin.png` if built).

- **Adaptive stage-1 guidance:** pitch rate set from thrust sensed at T+10 s; removes the 9 % no-orbit cliff of a fixed
  program.
- **Every day passes:** 0 of 2,500 dispersed flights per day below the allowance; worst-day P(fail) 5.4×10⁻⁵ (target
  99.865 %/day).
- **Weather:** winds and density use ≤ 52 m/s of the allowance; the worst of 2,500 flights in a 99 % headwind and 20 %
  denser air still has +58 m/s.
- **Sensitivities (Lecture 7):** stage 2 drives the spread (Isp 38 %, dry mass 27 %, mixture ratio 15 %); tornado in
  backup.
- Footer: σ = sensitivity range / 3 (assumed); 99.865 %/day [TBR].
- Backup: B5–B8, B18, B23–B25.

### 5. TRAJECTORY | MARGIN CONDITIONS [new]

Left: 250 vs 200 km table (or `slide_mga_lever.png`); right: `slide_mr_allowable.png`.

- **Mass growth:** full booked growth costs 146 m/s. Mission success holds at 99.865 %/day; the 100 m/s buffer holds
  with up to ~52 % of it. **Contingency:** a 200 km parking orbit recovers +79 m/s (worst flight −36 → +35 m/s).
- **Stage-2 mixture ratio:** with no in-flight O/F control (our assumption), engine and loading O/F must each be
  ≤ 0.17 % 1σ. Levers: fuel bias → 0.25 % (−44 m/s); 200 km → 0.27 %.

| Worst day (Apr 26) | 250 km (baseline) | 200 km (contingency) |
|---|---|---|
| Nominal margin, full growth | 298 m/s | 377 m/s |
| Worst of 2,500 flights, full growth | −36 m/s | +35 m/s |
| P(buffer used), full growth | 1.4 % | ≈ 0.11 % |

- Backup: B9–B11, B22, B23, B26, B27.

### 6. TRAJECTORY | RISKS AND PATH FORWARD [PDR 24 + 25]

One merged table; full tables in BA3 and BA4.

| Item | Status | Mitigation / next step |
|---|---|---|
| Mass budget not closed (PDR risk) | **Closed** | Gas and chilldown modelled; reserve removed |
| Mass growth realised | High | 250 km selected; 200 km contingency (+79 m/s) |
| Stage-2 O/F above 0.17 % 1σ | High | Fuel bias at loading (0.25 %) |
| TMI restart fails or pass missed | High | Next opportunity one orbit later (< 1 m/s) |
| Dispersion size assumed (range/3) | Open | Replace with measured dispersions |
| Staging gap and separation timing | Open (placeholders) | Sweep gap and separation timing |

- **Requirements line (Lecture 7):** "59 requirements, verified by analysis; compliance matrix in backup (B31)."
- Backup: BA3, BA4, B31, B12 (TMI accuracy), B14 (stage-1 and fairing disposal).

---

## Backup

Part 0: the PDR-format slides cut from the 6-minute deck (BA1–BA5). Then the 15 detailed slides of the full
version, in story order (B1–B15), and further detail (B16–B31).

### Backup part 0: PDR-format slides not in the 6-minute deck

### BA1. TRAJECTORY | OVERVIEW [PDR 16]

Layout: bullet list left, Earth–Mars transfer illustration right (reuse the PDR picture).

- Launch Location: LC-48, Kennedy Space Center, Florida
- Launch Period: April 6 – May 23, 2033 (48 days); baseline April 6
- Trajectory Architecture: 250 km parking orbit + Type I transfer
- Kairos-Mars Arrival Date: October 1, 2033 (T+178 days) for the April 6 launch
- Navigation Method: nav-grade IMU + GNSS
- Requirements: 47 → **59**. Breakdown: 30 Performance / Operational, 12 Functional, 10 Interface, 6 Constraint,
  1 Environmental. Requirement detail is in backup (B31), not in the main deck.

### BA2. TRAJECTORY | ASCENT PROFILE [PDR 20]

Layout as PDR: two figures on top, "Key Highlights" bullets below.
Figures: `slide_ascent_profile.png` (left), **new `slide_acceleration.png`** (right; to build). Don't use
`fig_stage2sim_5_load_factors.png`: notebook style, and it marks an "S1 throttle-down (6 g)" that no longer happens.

- **Lift-off to max-q:** T/W 1.58 off the pad, vertical rise to T+10 s, finite pitch-over at 1.1656 °/s; Mach 1 at
  T+42.1 s; max q 35.0 kPa at T+57.6 s (11.0 km), held by the stage-1 throttle.
- **Stage 1 end:** no throttle-down (stage 1 ends at 5.5 g, under the 6 g cap); MECO T+156.5 s at 82.2 km; stage 2
  ignites 4 s later.
- **Stage 2 to orbit:** fairing (472.2 kg) jettisoned at T+185.1 s (112.1 km) once heating falls below 1,135 W/m²;
  insertion at T+518 s (8:38) into a 250 km circular orbit, i = 54.6°.
- **Cost of getting there:** 1,551 m/s of losses to orbit (gravity 1,085 · steering 438 · drag 28) + 11 yaw.
- Source: `results/AE443_Nominal_events.csv`, `losses.budget(flight.baseline())`.

### BA3. TRAJECTORY | PRIORITY RISKS, full table [PDR 24]

Table, PDR columns: ID | Risk | Impact | Probability | Priority | Mitigation / Response. Scores **proposed**, Adi to
set. New IDs to be assigned (xxx).

| ID | Risk | Impact | Probability | Priority | Mitigation / Response |
|---|---|---|---|---|---|
| TRAJ-RISK-013 | Mass budget not closed (PDR) | — | — | **Closed** | Pressurant gas and chilldown modelled; reserve removed |
| TRAJ-RISK-xxx | Mass growth realised: buffer met with only ~52 % of booked growth | 3 | 4 | High | 200 km parking orbit (+79 m/s); mission success holds with all of it |
| TRAJ-RISK-xxx | Stage-2 O/F error above 0.17 % 1σ (no in-flight control) | 4 | 3 | High | Fuel bias at loading (0.25 %), 200 km (0.27 %) |
| TRAJ-RISK-008 | TMI restart fails or first pass missed | 5 | 2 | High | Next opportunity one orbit later (< 1 m/s per orbit) |
| TRAJ-RISK-xxx | Stage-1 thrust estimate worse than 0.25 % 1σ | 4 | 2 | Medium | Velocity-indexed pitch-over fallback |
| TRAJ-RISK-xxx | TMI injection error above the refined model | 3 | 2 | Medium | Cutoff ≥ 25 Hz; injection tolerance re-derived (0.092 km²/s², 0.145°) |

### BA4. TRAJECTORY | PATH FORWARD, full table [PDR 25]

Table, PDR columns except the last: ID | Current Assumption | What it could change | **Next step** (PDR had
"Interface"; replaced to keep the slide self-contained).

| ID | Current Assumption | What it could change | Next step |
|---|---|---|---|
| Parking Altitude | 250 km selected (restart-failure lifetime 13–32 d) | 200 km held as a contingency: +79 m/s, covers full mass growth | Use only if mass growth is realised |
| Dispersion size | Sensitivity ranges read as 3σ (σ = range/3) | All probabilities scale with σ | Replace with measured dispersions when available |
| Mixture ratio | No in-flight O/F control | Allowable O/F 0.17 % → 0.25 % (bias) or more with control | Carry the O/F limit as a derived requirement (B31); choose bias |
| Staging and separation | 4 s gap; separation TECO + 60 s (placeholders) | A cold-staging sequence lengthens the gap (~3.5 m/s per s) | Sweep gap and separation timing |
| Success target | 99.865 %/day (one-sided 3σ) | Changes every pass/fail | Cite or confirm the target |
| Range Rulings | Azimuth 37° + 1.5° hold | If 35° allowed, the period opens Apr 1 | Range ruling |
| TMI accuracy | Nav 1 m/s, cutoff ≥ 25 Hz, 0.25 m/s impulse | TMI-003 tolerance | Refine with a downstream correction budget |

### BA5. TRAJECTORY | MODEL AND LIMITATIONS [new, Lecture 7]

- Model: 3-DOF point mass, inertial planar frame with yaw penalty; US76 atmosphere; C_D(Mach); finite pitch-over then
  gravity turn; stage-2 linear-tangent guidance; finite TMI burn; propellant effects booked (kairos package, Python).
- Limits: windless baseline (winds checked separately), constant Isp, instantaneous throttle, optimised (ideal)
  guidance, no attitude dynamics in the trajectory runs; staging gap and separation are placeholders.
- Validation: golden regression tests; loss integrals close the speed budget to 1.2 m/s; no comparison with an
  external tool (GMAT / POST) or flight data.
- Source: CLAUDE.md "Known model limits", report §C.3.


### Backup part 1: The mission and the nominal flight

### B1. Final vehicle and what changed since the report

**CHANGED since 12-10:** fairing 175 → 472.2 kg (−7.5 m/s); worst day now 26 April.

- Final vehicle: mass budget 12-10 (GLOW 474,645 kg), CDR geometry, LC-48, 250 km parking orbit.
- Reserve removed; pressurant gas and chilldown modelled; 100 m/s unmodelled-loss allowance in every case.
- New since the report: probabilistic margins (C1/C2 at 99.865 %/day), and the numbers updated for the final fairing.
- Source: `docs/status_2026-12-12.md` §1, §7. No figure.

### B2. Launch period and daily windows

**CHANGED since 12-10:** worst day 28 Apr 451 → 26 Apr 444 m/s (28 Apr within 0.1); best 590 → 584.

- 2033 season, Type I: **Apr 6 – May 23 (48 days)**, C3 8.43–10.83 km²/s², TOF 178–258 d.
- Daily windows **138–181 min**; azimuth held 1.5° above the 37° limit.
- Margin after TMI **444 – 584 m/s** every day.
- Source: `results/AE443_LaunchPeriod_daily.csv`. Figures: `slide_launchperiod_1_margin.png` (main),
  `_2_window.png` / `_3_azimuth.png` (pick one or backup).

### B3. Flight sequence

**CHANGED since 12-10:** SECO-1 T+517.9 → 518.1 s.

- Liftoff → pitch-over T+10 s (1.1656 °/s) → max q 35.0 kPa T+57.6 s → MECO T+156.5 s (82.2 km) → fairing T+185.1 s →
  SECO-1 T+518.1 s (250 km) → coast → TMI T+1462.9–1543.6 s → separation T+1603.6 s.
- Stage 1 ends at 5.5 g (never reaches the 6 g cap); stage 2 holds 6 g during TMI.
- Speaker note: staging gap (4 s) and separation (TECO + 60 s) are our placeholders.
- Source: `results/AE443_Nominal_events.csv`. Figure: `slide_conops_blocks.png` (ascent profile: B17).

### B4. Δv budget and the deterministic margin

**CHANGED since 12-10:** 484 / 384 / 152 → 476.7 / 376.7 / 144.2 m/s.

- Apr 6: **+476.7 / +376.7 / +144.2 m/s** (after TMI / beyond allowance / beyond allowance + 3σ, 3σ = 232.5).
- Worst day Apr 26: 444 / 344 / 112.
- Source: `results/AE443_Nominal_events.csv`, `AE443_LaunchPeriod_daily.csv`. Figure: `slide_dv_waterfall.png`.


### Backup part 2: How robust is the margin?

### B5. Success criteria and how we test them

**NEW since 12-10.**

- C1 mission success: margin ≥ 0 and injection within TMI-003. C2 design compliance: margin ≥ 100 m/s. Target
  99.865 %/day [TBR], every day, worst governs.
- Monte Carlo: Isp ±2 %, thrust ±5 %, dry mass ±10 %, C_D ±20 % as 3σ (assumed); full mission per sample.
- Winds and density stay in the allowance (checked in B8).
- Source: `docs/success_criteria_2026-12-12.md`. No figure .

### B6. Stage-1 guidance adapts to sensed thrust

**NEW since 12-10:** policy (a) adopted; the cliff is two-sided (the report says low thrust only).

- A fixed pitch program has a thrust cliff: 9 % of flights reach no orbit, high or low thrust.
- Setting the pitch rate from thrust sensed at T+10 s (estimate ≤ 0.25 % 1σ: GNC-014/015) removes it: worst-day
  P(C2 fail) 0.20 → 5.4×10⁻⁵.
- Source: slide notes P2. Figures: `results/figs/fig_mc_2_sigma_scan.png` or `fig_s1_policy_tail_Apr26.png`.

### B7. Every day passes

**NEW since 12-10.**

- **0 of 2,500 flown dispersed flights per day** fall below the allowance (Apr 6, Apr 26); counted bound
  1.2×10⁻³ < 1.35×10⁻³.
- Tail model on Apr 6 / 26 / 28 (first, worst and near-worst days): worst-day P(C2 fail) 5.4×10⁻⁵; other days lie
  between these (margin and geometry vary smoothly).
- Source: `results/AE443_MRFlown_summary.csv` (base), slide notes P3. Figure: `fig_s1_policy_tail_Apr06/26.png`.

### B8. Stress test: worst flight plus bounding weather

**NEW since 12-10:** the report asserted the allowance covers winds/density; now checked.

- Winds and density use at most 52 m/s of the 100 m/s allowance (99 % headwind at every altitude + 20 % denser air).
- The worst of 2,500 flights on the worst day, in that weather, still reaches Mars with **+58 m/s**.
- Speaker note: margin goes negative only if mass growth or mixture-ratio errors are added (B10–B11).
- Source: `results/AE443_StackCheck.csv`, `AE443_WindDensity_cases.csv`. Figure: `slide_winds_density.png` plus the
  three-row stack table (native).

| Worst of 2,500 flights, Apr 26 | No wind | 99 % headwind | 99 % headwind + 20 % density |
|---|---|---|---|
| Baseline vehicle | +110 | +103 | **+58** |


### Backup part 3: What the margin depends on, and the levers

### B9. What drives the spread

**NEW since 12-10.**

- Stage 2 dominates the margin variance: Isp 38 %, dry mass 27 %, mixture ratio 15 %. Stage-1 thrust is down to 4 %
  with the adaptive guidance.
- Two items are not random scatter but conditions to manage: mass growth and stage-2 mixture ratio.
- Source: `results/AE443_MRFlown_variance.csv`. Figure: `slide_variance.png`. 

### B10. Condition 1: mass growth

**NEW since 12-10 (adverse):** the report's margins fly basic mass.

- Full booked mass growth costs 146 m/s. Mission success (C1) still holds at 99.865 %/day. The 100 m/s buffer (C2)
  holds with up to ~52 % of the booked growth.
- **Lever: a 200 km parking orbit recovers +79 m/s.** With full growth: worst flight +35 m/s (was −36), C2 at about
  the target (≈ 0.11 %), C1 comfortable. Cost: restart-failure lifetime 13–32 d → 3–5 d.
- Source: `results/AE443_S1Policy_MGA.csv`, `AE443_WhatIf200_summary.csv`, `docs/whatif_200km_2026-12-13.md`.
  Table (native):

| Worst day (Apr 26) | 250 km (baseline) | 200 km (lever) |
|---|---|---|
| Nominal margin, full growth | 298 m/s | 377 m/s |
| Worst of 2,500 flights, full growth | −36 m/s | +35 m/s |
| P(C2 fail), full growth | 1.4 % | ≈ 0.11 % |
| P(C1 fail), full growth | 4×10⁻⁴ | 1×10⁻⁵ |

### B11. Condition 2: stage-2 mixture ratio

**NEW since 12-10 (adverse):** the report assumed no residuals beyond pressurant gas.

- With no in-flight O/F control (our assumption), an O/F error strands propellant: 1 % costs 97–287 m/s.
- Our margins need stage-2 engine and loading O/F each **≤ 0.17 % 1σ** (TRAJ-PERF-007: 0.16 %).
- **Levers:** a fuel bias at loading raises it to 0.25 % (−44 m/s nominal); the 200 km orbit raises it to 0.27 %.
- Source: `results/AE443_MR_allowable.csv`, `_MR_bias_allowable.csv`, `_WhatIf200_allowable.csv`,
  `_MRFlown_summary.csv` (flown check: 6 failures vs 5.0 predicted at 0.17 %). Figure: `slide_mr_allowable.png`.

### B12. TMI injection accuracy

**NEW since 12-10 (adverse):** TMI-003 0.07 / 0.11° fails with cutoff error → relaxed 0.092 / 0.145°.

- Along-track velocity at cutoff dominates; at 6 g, 1 ms of cutoff timing = 0.059 m/s.
- Refined error model (navigation 1 m/s, cutoff ≥ 25 Hz, shutdown impulse 0.25 m/s, assumed): TMI-003 re-derived as
  ±0.092 km²/s² / ±0.145°, met at 99.92 % even with full growth at the window edge.
- Source: slide notes P5, `results/AE443_TMI_relaxed.csv`. Figure: `results/figs/fig_tmi_accuracy.png`.

### B13. (removed: engine-out is not part of this section)

### Backup part 4: Safety and summary

### B14. TRAJECTORY | STAGE-1 AND FAIRING DISPOSAL (backup slide; Adi 2026-12-13)

**CHANGED since 12-10:** fairing stand-off 124 km with the 472.2 kg fairing. Figure: `slide_disposal_map.png`.

- **Stage 1:** expended at sea about 1,100 km downrange on every day of the period; nominal impacts all ≥ 187 km from
  land. Apr 6 dispersed footprint with adaptive stage-1 guidance (re-optimised run as the proxy): closest impact
  **148 km** from land, none on land. With a fixed pitch program the footprint stretches short and its closest point
  is 37 km off the US coast (bounding case, say if asked).
- **Fairing halves:** fall near the stage-1 impact on every day; in the 95 % KSC wind from any of 16 directions the
  closest impact is **124 km** from land (Apr 6, lightest ballistic coefficient).
- One line: stage-1 IIP ≥ 21 km off the coast; the stage-2 IIP overflies Canada (≈ T+407 s) and Europe near SECO-1 in
  short passes (state it if asked).
- Source: `results/AE443_S1Footprint_summary.csv`, `AE443_S1Footprint_samples.csv`, `AE443_FairingImpact_daily.csv`,
  `AE443_FairingImpact_wind.csv`, `AE443_IIP_daily.csv`.
- Tracking and planetary protection (previously on this slide): tracking in B21; planetary protection: biased
  trajectory, 50-yr MC 0 impacts (8 May total 1.2×10⁻⁴ vs 10⁻⁴ open).

### B15. Summary: what the design must hold, and the levers

**NEW since 12-10.**

| What must hold | Value | Lever if not met |
|---|---|---|
| Stage-1 thrust estimate (GNC-015) | ≤ 0.25 % 1σ | velocity-indexed pitch-over (fallback) |
| Stage-2 O/F, engine and loading (TRAJ-PERF-007) | ≤ 0.16 % 1σ each | fuel bias (0.25 %), 200 km (0.27 %) |
| Mass growth realised | ≤ ~52 % of booked for C2; all of it for C1 | 200 km parking orbit (+79 m/s) |
| TMI cutoff (TMI-003) | ≥ 25 Hz, ~1 m/s navigation | — |

- Assumptions: σ = range/3; no in-flight O/F control; injection-error basis; q·α limit 550 kPa·deg provisional;
  staging/separation placeholders; density spread scanned.
- Open: 99.865 % citation; 250 vs 200 km decision before the final review.


### Backup part 5: further detail

| # | Slide | Content | Figure / data |
|---|---|---|---|
| B16 | Mission design | Porkchop, Type I vs II, 2033 season | `notebooks/figs/fig_porkchop_*` |
| B17 | Ascent profile | Altitude vs time, events | `slide_ascent_profile.png` |
| B18 | Sensitivities | Tornado (bounding ranges) | `slide_sensitivity.png` |
| B19 | Loads and control | Max q 35.0 kPa (41.9 in 95 % wind); stability with wind + gust q·α ≈ 392–396 kPa·deg vs 550 provisional | `notebooks/figs/fig_stability_4_wind_response.png`, `fig_stability_1_gimbal_budget.png` |
| B20 | Window flexibility and coast | C2 holds anywhere in the range-limited window; coast 5.8–17.6 min; missed pass < 1 m/s per orbit | `results/figs/fig_window_probabilistic.png`, `notebooks/figs/fig_missedpass_1_cost.png` |
| B21 | Tracking detail | NEN coverage per phase, three days | `results/figs/fig_tracking_groundtrack.png`, `fig_tracking_timeline_Apr28.png` |
| B22 | 200 km what-if | Full comparison table | `docs/whatif_200km_2026-12-13.md`, `results/AE443_WhatIf200_*` |
| B23 | Full stack table | Baseline / + O/F / + MGA / both × weather | `results/AE443_StackCheck.csv` |
| B24 | Margin distribution | Open loop vs adaptive | `results/figs/fig_mc_1_margin_cdf.png`, `fig_mc_3_outcome_map.png` |
| B25 | Tail model check | Validation vs MC | `results/AE443_S1Policy_<day>_validation.csv` |
| B26 | Mixture-ratio method | Penalty per kg, additivity, flown vs scan | `results/AE443_MR_curves.csv`, `_MR_additivity.csv`, `_MRFlown_summary.csv` |
| B27 | MGA framing detail | Per-day table, affordable share | slide notes P4, `results/AE443_S1Policy_MGA.csv` |
| B28 | Fairing / PAF sweeps | −2.6 m/s per 100 kg fairing; PAF limit | `results/fig_fairing_sweep.png`, `fig_paf_sweep.png` |
| B29 | Gimbal trim | Trim vs time (nominal flight) | `notebooks/figs/fig_trim_1_gimbal.png` |
| B30 | Tank head, coast sunlight | Hydrostatic heads; β angle | `docs/status_2026-12-12.md` §7; `results/figs/fig_coast_sunlight_*` |
| B31 | Requirements | Count by type and the rows new or changed since PDR (table below) | `results/Trajectory_GNC_Requirements_2026-12-13.xlsx` |

### B31. Requirements (backup)

59 requirements (PDR 47): 30 Performance / Operational, 12 Functional, 10 Interface, 6 Constraint, 1 Environmental.
New or changed since PDR (native table; source `results/Trajectory_GNC_Requirements_2026-12-13.xlsx`, Changes tab):

| ID | Statement (short) | Status |
|---|---|---|
| TRAJ-PERF-005 | P(margin after TMI ≥ 100 m/s) ≥ 99.865 % [TBR], every day | Met as flown (0 / 2,500 per day) |
| TRAJ-PERF-006 | P(margin ≥ 0 and injection within TMI-003) ≥ 99.865 % [TBR] | Met, including the full booked mass growth |
| TRAJ-PERF-007 | Stage-2 engine and loaded O/F each ≤ 0.16 % 1σ (no in-flight control), or a fuel bias | Derived value our margins need |
| TRAJ-TMI-003 | C3 ±0.092 km²/s², asymptote ±0.145° together at 99.865 % [TBR] | Re-derived (refined error model) |
| GNC-014 | Stage-1 pitch rate set from thrust sensed at T+10 s | Adopted |
| GNC-015 | Stage-1 thrust estimate ≤ 0.25 % 1σ | Derived GNC requirement |

## Figures per slide (6-minute deck)

| # | Slide | Figure | Status |
|---|---|---|---|
| 1 | Key decisions from PDR | table | native |
| 2 | Launch window + CONOPS | `slide_launchperiod_1_margin.png` + CONOPS table | current |
| 3 | Margin and loss budget | `slide_dv_waterfall.png` | current |
| 4 | Dispersions | `slide_dispersion_margin.png` (histogram: 0 of 2,500 below the allowance) + `slide_variance.png` | current |
| 5 | Margin conditions | `slide_mga_lever.png` (or the 250 vs 200 km table) + `slide_mr_allowable.png` | current |
| 6 | Risks and path forward | table | native |

Backup BA2 (ascent profile): `slide_ascent_profile.png` + `slide_acceleration.png`; don't use
`fig_stage2sim_5_load_factors.png` (marks a stage-1 throttle-down to 6 g that no longer happens). All slide figures:
`python scripts/slide_figs_launchperiod.py`, `slide_figs_performance.py`, `slide_figs_cdr.py`; no gray footnotes (context
goes in the slide text).

## Figure status (2026-12-13)

| Status | Figures |
|---|---|
| **Current** | `results/figs/slides/` (regenerated + new 12-13: `slide_disposal_map`, `slide_acceleration`, `slide_dispersion_margin`, `slide_mga_lever`, `slide_mr_allowable`, `slide_winds_density`, `slide_variance`); `notebooks/figs/` dated 12-12; `results/figs/` dated 12-12/12-13; `results/fig_fairing_sweep.png`, `fig_paf_sweep.png` |
| **Not in this section** | engine-out: `slide_engineout_boundary.png`, `slide_engineout_map.png`, `notebooks/figs/fig_engineout*` |
| **Do not use** | `results/figs/` dated 11-05 (pre-budget basis); `notebooks/figs/fig_report_*` dated 12-11 (175 kg) |
| **Native tables** | main 3 (PDR → CDR), main 4 (CONOPS), main 8 (250 vs 200 km), main 9 (risks), main 10 (path forward) |

## Time

6 main slides, 6 minutes (table at the top of the main deck). Everything else is backup.
