# CDR slides: trajectory, performance and GNC: outline (revamped 2026-12-13; PDR format, 12 slides + backup)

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

## Main deck: PDR format (12 slides)

Matches the PDR REV2 trajectory section (slides 15–25): same header style "TRAJECTORY | …", same layouts (figure(s) on
top or left, short bullet columns, tables for comparisons), "Link" footer to the source on each slide. PDR slide in
brackets. One slide is new (9: margin conditions). PDR values: `docs/deck_stale_numbers_2026-12-05.md`; CDR values:
the files named per slide.

### 1. Section title [PDR 15]

- "Trajectory, Performance & GNC" · Adi Srikanth.
- Subtitle: Launch Period, Ascent and Margins, Dispersions, Engine-Out, Path Forward.

### 2. TRAJECTORY | OVERVIEW [PDR 16]

Layout: bullet list left, Earth–Mars transfer illustration right (reuse the PDR picture).

- Launch Location: LC-48, Kennedy Space Center, Florida
- Launch Period: April 6 – May 23, 2033 (48 days); baseline April 6
- Trajectory Architecture: 250 km parking orbit + Type I transfer
- Kairos-Mars Arrival Date: October 1, 2033 (T+178 days) for the April 6 launch
- Navigation Method: nav-grade IMU + GNSS
- Requirements: 47 → **59**. Breakdown: 30 Performance / Operational, 12 Functional, 10 Interface, 6 Constraint,
  1 Environmental (`results/Trajectory_GNC_Requirements_2026-12-13.xlsx`).

### 3. TRAJECTORY | KEY DECISIONS FROM PDR [PDR 17]

**CHANGED since PDR.** Table, PDR columns: Item | PDR Treatment | CDR Treatment | Why it changed.

| Item | PDR Treatment | CDR Treatment | Why it changed |
|---|---|---|---|
| Vehicle basis | PDR sizing, GLOM 512,446 kg | final mass budget, GLOW 474,645 kg incl. 472.2 kg fairing | final vehicle |
| Stage-1 turn | 1.36° instant pitch kick | finite pitch-over, 1.1656 °/s | realistic turn; rate optimised |
| Max q | 35.8 kPa at T+62 s | 35.0 kPa at T+57.6 s, held by a stage-1 throttle | q limit |
| Ascent losses | 1,530 m/s | 1,551 m/s (+ 11 yaw) | finite turn, throttle |
| Margin policy | 250 m/s reserve + 100 m/s allowance | reserve removed: pressurant gas and chilldown modelled; allowance kept; probabilistic criteria | margin on modelled physics |
| Margin after TMI (Apr 6) | +568 m/s | +476.7 m/s | gas, chilldown, fairing booked |
| SECO-1 / TECO | T+471 s / T+1,516 s | T+518 s / T+1,544 s | final vehicle masses and stage-1 turn; coast set by launch geometry |
| Engine-out | after T+31 s | after T+35.1 s (worst day) | finite turn, steering limits |
| Dispersions | one-at-a-time sensitivities | full-mission Monte Carlo, adaptive stage-1 guidance | CDR robustness |

- Speaker note: PDR's third margin (+218, beyond reserve + allowance) and the CDR's (+144, beyond allowance + 3σ) are
  different quantities.

### 4. TRAJECTORY | LAUNCH WINDOW [PDR 18]

Layout as PDR: two figures on top, two bullet columns below.
Figures: `slide_launchperiod_1_margin.png` (left), `slide_launchperiod_2_window.png` (right), regenerated 12-13.

- **Launch Period:** opens Apr 6 (azimuth 37° + 1.5°; Apr 1–5 depend on the azimuth ruling); closes May 23 (C3 > 11
  after). Margin after TMI 444 (Apr 26) – 584 (May 16) m/s; ≥ 344 m/s beyond the allowance every day. Flight time
  178–258 days.
- **Daily Window:** Apr 6 liftoff 13:51 EDT; windows 138–181 min across the period; set by azimuth and a 10 m/s loss
  cap.
- Takeaway: launching anywhere in the window keeps the 100 m/s buffer at 99.865 % on every day (B20).
- Source: `results/AE443_LaunchPeriod_daily.csv`, `AE443_Window_probabilistic.csv`.

### 5. TRAJECTORY | CONOPS [PDR 19]

**CHANGED since PDR (all times).** Figure: `slide_conops_blocks.png` (same block format as PDR, regenerated 12-13).
Caption as PDR: "Nominal case (Apr 6). If TMI is missed after parking-orbit insertion, the vehicle waits one orbit
(~90 min); each orbit costs < 1 m/s."

Key time changes (speaker note or small table): MECO T+178.7 → **156.5 s**; fairing T+201 → **185.1 s**; SECO-1 7:51 →
**8:38**; TMI → **24:23–25:44**; separation **26:44** (TECO + 60 s placeholder). Source: `results/AE443_Nominal_events.csv`.

### 6. TRAJECTORY | ASCENT PROFILE [PDR 20]

Layout as PDR: two figures on top, "Key Highlights" bullets below.
Figures: `slide_ascent_profile.png` (left), `notebooks/figs/fig_stage2sim_5_load_factors.png` (right; check style).

- **Lift-off to max-q:** T/W 1.58 off the pad, vertical rise to T+10 s, finite pitch-over at 1.1656 °/s; Mach 1 at
  T+42.1 s; max q 35.0 kPa at T+57.6 s (11.0 km), held by the stage-1 throttle.
- **Stage 1 end:** no throttle-down (stage 1 ends at 5.5 g, under the 6 g cap); MECO T+156.5 s at 82.2 km; stage 2
  ignites 4 s later.
- **Stage 2 to orbit:** fairing (472.2 kg) jettisoned at T+185.1 s (112.1 km) once heating falls below 1,135 W/m²;
  insertion at T+518 s (8:38) into a 250 km circular orbit, i = 54.6°.
- **Cost of getting there:** 1,551 m/s of losses to orbit (gravity 1,085 · steering 438 · drag 28) + 11 yaw.
- Source: `results/AE443_Nominal_events.csv`, `losses.budget(flight.baseline())`.

### 7. TRAJECTORY | MARGIN AND LOSS BUDGET [PDR 21]

**CHANGED since PDR and 12-10.** Figure: `slide_dv_waterfall.png` (regenerated). Two bullet columns.

- **Budget (Apr 6):** 13,116 m/s → 7,486 orbital speed + 1,562 losses + 3,591 TMI → 477 left (1,408 kg).
- **Margin (after TMI / beyond allowance / beyond allowance + 3σ, m/s):** Apr 6 +477 / +377 / +144; worst day (Apr 26)
  +444 / +344 / +111; best (May 16) +584 / +484 / +251.
- **Reserve removed:** the 250 m/s reserve is replaced by modelled pressurant gas (1,243 / 380 kg) and chilldown
  (10 kg), plus the 3σ dispersion (232.5 m/s). **Allowance 100 m/s:** unmodelled losses, every flight and every case.
- PDR gap "autogenous gas not yet booked": **closed**.

### 8. TRAJECTORY | DISPERSIONS [PDR 22 "Sensitivities"]

**NEW since PDR.** Figure: `slide_variance.png` ("what drives the spread", replaces the PDR tornado; tornado in B18).

- **Adaptive stage-1 guidance:** pitch rate set from thrust sensed at T+10 s; removes the 9 % no-orbit cliff of a fixed
  program.
- **Every day passes:** 0 of 2,500 dispersed flights per day below the allowance; tail P(fail) 5.4×10⁻⁵ on the worst
  day (target 99.865 %/day).
- **Weather:** winds and density use ≤ 52 m/s of the allowance; the worst of 2,500 flights in a 99 % headwind and
  20 % denser air still has +58 m/s.
- **What drives the spread:** stage 2 (Isp 38 %, dry mass 27 %, mixture ratio 15 %); stage-1 thrust down to 4 %.
- Source: `results/AE443_MRFlown_*`, `AE443_StackCheck.csv`, `AE443_WindDensity_cases.csv`. Behind it: B5–B8, B24, B25.

### 9. TRAJECTORY | MARGIN CONDITIONS [new]

**NEW since 12-10 (adverse, owned).** Layout like PDR 23: two figures/tables on top, two bullet columns.
Left: 250 vs 200 km table (B10). Right: `slide_mr_allowable.png`.

- **Mass growth:** full booked growth costs 146 m/s. Mission success holds at 99.865 %/day; the 100 m/s buffer holds
  with up to ~52 % of the growth. Lever: 200 km parking orbit, +79 m/s (worst flight −36 → +35 m/s).
- **Stage-2 mixture ratio:** with no in-flight O/F control (our assumption), engine and loading O/F must each be
  ≤ 0.17 % 1σ. Levers: fuel bias → 0.25 % (−44 m/s); 200 km → 0.27 %.
- Behind it: B9–B11, B22, B23, B26, B27.

### 10. TRAJECTORY | S1 ENGINE-OUT [PDR 23]

**CHANGED since PDR (T+31 s) and 12-10 (T+33.7 s).** Figure: `slide_engineout_boundary.png`. Two bullet columns,
PDR headings.

- **What the figure shows:** after **T+35.1 s** (worst day), losing 1 of 3 engines still reaches Mars with the 100 m/s
  allowance kept (Apr 6 T+30.4, May 23 T+22.4). Two-engine liftoff T/W 1.05 (PDR 0.98).
- **How, and what it means:** survivors at full thrust; stage 1 re-steers within q·α ≤ 300 kPa·deg and α ≤ 20°;
  trim gimbal ≤ 5.1° of the 5.8° limit; stage 2 re-targets the same orbit and TMI.
- **Caveat:** lean boundary run (first / worst / last day, two failure times each); full daily map not rerun on the
  final vehicle.
- Source: `results/AE443_EngineOut_boundary.csv`. Behind it: B13, B29.

### 11. TRAJECTORY | PRIORITY RISKS [PDR 24]

Table, PDR columns: ID | Risk | Impact | Probability | Priority | Mitigation / Response. Scores **proposed**, Adi to
set. New IDs to be assigned (xxx).

| ID | Risk | Impact | Probability | Priority | Mitigation / Response |
|---|---|---|---|---|---|
| TRAJ-RISK-013 | Mass budget not closed (PDR) | — | — | **Closed** | Pressurant gas and chilldown modelled; reserve removed |
| TRAJ-RISK-xxx | Mass growth realised: buffer met with only ~52 % of booked growth | 3 | 4 | High | 200 km parking orbit (+79 m/s); mission success holds with all of it |
| TRAJ-RISK-xxx | Stage-2 O/F error above 0.17 % 1σ (no in-flight control) | 4 | 3 | High | Fuel bias at loading (0.25 %), 200 km (0.27 %) |
| TRAJ-RISK-014 | Stage-1 engine-out before T+35.1 s | 5 | 2 | High | Re-steering after failure; trim checked (5.1° of 5.8°) |
| TRAJ-RISK-008 | TMI restart fails or first pass missed | 5 | 2 | High | Next opportunity one orbit later (< 1 m/s per orbit) |
| TRAJ-RISK-015 | q·α limit provisional | 3 | 2 | Medium | Engine-out steering held to 300; design wind 392–396 vs 550 provisional |
| TRAJ-RISK-xxx | Stage-1 thrust estimate worse than 0.25 % 1σ | 4 | 2 | Medium | Velocity-indexed pitch-over fallback |

### 12. TRAJECTORY | PATH FORWARD [PDR 25]

Table, PDR columns except the last: ID | Current Assumption | What it could change | **Next step** (PDR had
"Interface"; replaced to keep the slide self-contained).

| ID | Current Assumption | What it could change | Next step |
|---|---|---|---|
| Parking Altitude | 250 km (restart-failure lifetime 13–32 d) | 200 km gives +79 m/s; covers full mass growth | Decide before the final review |
| Dispersion size | Sensitivity ranges read as 3σ (σ = range/3) | All probabilities scale with σ | Replace with measured dispersions when available |
| Mixture ratio | No in-flight O/F control | Allowable O/F 0.17 % → 0.25 % (bias) or more with control | Carry TRAJ-PERF-007; choose bias |
| Staging and separation | 4 s gap; separation TECO + 60 s (placeholders) | A cold-staging sequence lengthens the gap (~3.5 m/s per s) | Sweep gap and separation timing |
| Success target | 99.865 %/day (one-sided 3σ) | Changes every pass/fail | Cite or confirm the target |
| Range Rulings | Azimuth 37° + 1.5° hold | If 35° allowed, the period opens Apr 1 | Range ruling |
| TMI accuracy | Nav 1 m/s, cutoff ≥ 25 Hz, 0.25 m/s impulse | TMI-003 tolerance | Refine with a downstream correction budget |

---

## Backup

The 15 detailed slides of the full version, in story order (B1–B15), then further detail (B16–B31).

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
- Worst day Apr 26: 444 / 344 / 111.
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

### B13. Stage-1 engine-out

**CHANGED since 12-10:** boundary T+33.7 → 35.1 s (Apr 6 29.3 → 30.4); R1 0.990 → 0.9895.

- An engine lost after **T+35.1 s** (worst day) still completes TMI with the allowance intact; Apr 6 T+30.4, May 23
  T+22.4.
- Steering q·α ≤ 300 kPa·deg, α ≤ 20°; trim gimbal ≤ 5.1° of 5.8°.
- Source: `results/AE443_EngineOut_boundary.csv`. Figure: `slide_engineout_boundary.png`.


### Backup part 4: Safety and summary

### B14. Range safety, disposal and tracking

**CHANGED since 12-10:** fairing stand-off 124 km with the heavier fairing; tracking NEW.

- Stage-1 impact: 0 dispersed samples on land; nominal 1,097 km downrange. Fairing: ≥ 124 km from land in a 95 % wind.
- Stage-2 IIP overflies Canada (≈ T+407 s) and Europe near SECO-1 in short passes; stage-1 IIP ≥ 21 km off the coast.
- No NEN ground site sees TMI or separation: cutoff is autonomous; data recorded on board or relayed.
- Planetary protection: biased trajectory, 50-yr MC 0 impacts (8 May total 1.2×10⁻⁴ vs 10⁻⁴ open).
- Source: `results/AE443_S1Footprint_summary.csv`, `AE443_IIP_daily.csv`, `AE443_PP_*`. Figures:
  `notebooks/figs/fig_report_disposal_map.png` or `fig_iip_1_trace_map.png`; tracking detail in B21.

### B15. Summary: what the design must hold, and the levers

**NEW since 12-10.**

| What must hold | Value | Lever if not met |
|---|---|---|
| Stage-1 thrust estimate (GNC-015) | ≤ 0.25 % 1σ | velocity-indexed pitch-over (fallback) |
| Stage-2 O/F, engine and loading (TRAJ-PERF-007) | ≤ 0.16 % 1σ each | fuel bias (0.25 %), 200 km (0.27 %) |
| Mass growth realised | ≤ ~52 % of booked for C2; all of it for C1 | 200 km parking orbit (+79 m/s) |
| TMI cutoff (TMI-003) | ≥ 25 Hz, ~1 m/s navigation | — |
| Engine-out | after T+35.1 s | — |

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
| B29 | Gimbal trim | Trim vs time, engine-out | `notebooks/figs/fig_trim_1_gimbal.png` |
| B30 | Tank head, coast sunlight | Hydrostatic heads; β angle | `docs/status_2026-12-12.md` §7; `results/figs/fig_coast_sunlight_*` |
| B31 | Requirements detail | Changed rows | `results/Trajectory_GNC_Requirements_2026-12-13.xlsx` |

## Figure status (2026-12-13)

| Status | Figures |
|---|---|
| **Current** | `results/figs/slides/` (regenerated + new 12-13: `slide_engineout_boundary`, `slide_mr_allowable`, `slide_winds_density`, `slide_variance`); `notebooks/figs/` dated 12-12; `results/figs/` dated 12-12/12-13; `results/fig_fairing_sweep.png`, `fig_paf_sweep.png` |
| **Do not use** | `slide_engineout_map.png` (12-06); engine-out figures in `notebooks/figs/` dated 12-09/12-11; `results/figs/` dated 11-05; `notebooks/figs/fig_report_*` dated 12-11 |
| **Native tables** | main 3 (PDR → CDR), main 9 (250 vs 200 km), main 11 (risks), main 12 (path forward) |

## Time

12 slides incl. the title (PDR had 11), ~15 min. If short: drop slide 6 (ascent profile → B17) or fold slide 2
into the title. TMI accuracy (B12) and range safety/tracking (B14) stay in backup; one line each could go on
slide 12.
