# CDR slides: trajectory, performance and GNC: full outline (2026-12-13)

Supersedes `slides_R4_outline.md` (SDR R4, Charlie's sizing) for the CDR. The probabilistic slides are detailed in
`docs/slide_notes_probabilistic_2026-12-13.md` (P1–P9 below point to it). Basis: final vehicle (fairing 472.2 kg,
12-10 budget, LC-48, 250 km, reserve 0, 35 kPa throttle, policy (a)). The CDR report keeps 175 kg; the slides use the
regenerated 472.2 kg numbers (discrepancy accepted, Adi 2026-12-12).

Every number comes from a generated file (named per slide). Rerun before quoting if the code has changed.

## Deck principles (kept from R4)

- Tell it with the visuals: short titles, ≤ 3 bullets per slide, details in the speaker notes.
- Decisions only in the main deck; trades in backup.
- Margins always as the triple: after TMI / beyond the 100 m/s allowance / beyond allowance + 3σ (or as probability).
- Footer on every probabilistic slide: the standing caveats in the slide notes (σ = range/3 unsourced, 99.865 % [TBR]).

## Figure status (checked 2026-12-13)

| Status | Figures |
|---|---|
| **Current** (472.2 kg basis or later) | `notebooks/figs/` dated 12-12 (stage2sim 1–6, ascentsim, iip, missedpass, stability 1–4, trim, porkchop, report_disposal_map, report_pp_probability); `results/figs/` dated 12-12/12-13 (mc_1–3, s1_policy_tail_*, tmi_accuracy, window_probabilistic, tracking_*, coast_sunlight_*, fairingimpact_1_map); `results/fig_fairing_sweep.png`, `fig_paf_sweep.png` |
| **Regenerate** (175 kg basis, 12-11 or older) | all of `results/figs/slides/` (`python scripts/slide_figs_launchperiod.py`, `slide_figs_performance.py`, `slide_figs_conops.py`, `slide_figs_conops_blocks.py`); engine-out figures in `notebooks/figs/` dated 12-09/12-11 (`fig_engineout*`, `fig_engineoutsteered_*`, `fig_engineout_sweep_q300`); `slide_engineout_map.png` (12-06) |
| **Do not use** | `results/figs/` dated 11-05 (pre-budget basis: stage2sim, launchperiod, stage1impact, orbitcalcs, porkchop copies); `notebooks/figs/fig_report_*` dated 12-11 (report, 175 kg) |
| **To build** (no figure yet) | MR allowable σ vs P(fail) with and without fuel bias (P8); winds/density bar chart (P9); variance-share bar (P8 or backup); requirements summary table (slide 2) |

## Main deck

### 1. Title / what changed since PDR

- Final vehicle: team mass budget 12-10 (GLOW 474,645 kg incl. 472.2 kg fairing), CDR geometry, LC-48.
- Reserve removed; propellant effects modelled (pressurant gas, chilldown); 100 m/s allowance mandatory in every case.
- From deterministic to probabilistic margins: success criteria C1/C2 at 99.865 %/day [TBR].
- Source: `docs/status_2026-12-12.md` §1, §7. No figure (title).

### 2. Requirements and success criteria (= P1)

- C1 mission success (margin ≥ 0 and injection in TMI-003); C2 design compliance (margin ≥ 100 m/s); every day, worst
  governs.
- New and changed rows on one table: TRAJ-PERF-005/006/007, TRAJ-TMI-003, GNC-014/015.
- Source: `results/Trajectory_GNC_Requirements_2026-12-13.xlsx` (Changes tab); `docs/success_criteria_2026-12-12.md`.
- Figure: **to build** (requirements table).

### 3. Launch period and daily windows

- 2033 season, Type I: launch period **Apr 6 – May 23 (48 days)**, C3 8.43–10.83 km²/s², TOF 178–258 d.
- Daily windows **138–181 min** (10 m/s window budget); range-limited 149–388 min. Azimuth held 1.5° above the FAA 37°
  limit; Apr 1–5 conditional on a range ruling.
- Margin after TMI **444 (Apr 26) – 584 (May 16) m/s** every day.
- Source: `results/AE443_LaunchPeriod_daily.csv` (`in_period`). Figures: `slide_launchperiod_1_margin.png`,
  `_2_window.png`, `_3_azimuth.png` (**regenerate**).

### 4. CONOPS timeline (6 April)

- Liftoff → pitch-over T+10 s → max q 35.0 kPa T+57.6 s → MECO T+156.5 s (82.2 km) → stage-2 ignition T+160.5 s →
  fairing T+185.1 s (112.1 km) → SECO-1 T+518.1 s (250 km) → coast → TMI T+1462.9–1543.6 s → separation T+1603.6 s
  (TECO + 60 s placeholder).
- Source: `results/AE443_Nominal_events.csv`. Figure: `slide_conops_blocks.png` (**regenerate**).
- Speaker note: cold staging (propulsion 12-12) makes the 4 s staging gap short; placeholder review on hold.

### 5. Ascent profile

- Finite pitch-over (Ares I sequence), rate **1.1656 °/s** (optimised); gravity turn; stage-2 linear tangent.
- Liftoff T/W ≈ 1.58 g axial (events CSV); stage 1 ends at 5.5 g, never reaches the 6 g cap; stage 2 held at 6 g in TMI.
- Source: `flight.baseline()`, `results/AE443_Nominal_events.csv`. Figure: `slide_ascent_profile.png`
  (**regenerate**) or `notebooks/figs/fig_stage2sim_1_flight_profile.png` (current).

### 6. Δv budget and the deterministic margin

- Apr 6 margin triple **+476.7 / +376.7 / +144.2 m/s** (3σ = 232.5 m/s from the reopt MC).
- Loss budget (gravity, drag, steering, yaw) closes the speed budget; the allowance covers what is not modelled.
- Source: `results/AE443_Nominal_events.csv` (last row), `docs/status_2026-12-12.md` §7. Figure: `slide_dv_waterfall.png`
  (**regenerate**) or `notebooks/figs/fig_stage2sim_2_dv_waterfall.png` (current).

### 7. Why stage 1 needs a thrust update (= P2)

- Open loop: thrust cliff (9 % no orbit, two-sided); meets the target only if Raptor thrust 1σ ≤ 0.52 %.
- Policy (a): pitch rate from thrust sensed at T+10 s, estimator 0.25 % (GNC-014/015).
- Slide notes P2. Figures: `results/figs/fig_mc_2_sigma_scan.png`, `fig_s1_policy_tail_Apr26.png`.

### 8. Every day of the period (= P3)

- Policy (a), σ_e 0.25 %: worst-day P(C2 fail) 5.4e-5 (tail model); flown 2,500 samples per day: **0 failures**.
- Slide notes P3 (+ zero-failure line from P8). Figures: `fig_s1_policy_tail_Apr06/26.png`.

### 9. Mixture ratio and loading (= P8): **the new condition**

- With no PU system, stage-2 O/F (engine and loading) must each be ≤ ~0.17 % 1σ (TRAJ-PERF-007: 0.16 %), or 0.25 %
  with a fuel bias costing ~45 m/s. Propulsion's call.
- Variance: S2 Isp 38 %, S2 dry 27 %, S2 O/F 15 %.
- Slide notes P8. Figure: **to build** (allowable σ curve with/without bias).

### 10. MGA (= P4)

- "Meets C2 at 99.865 %/day as flown and with up to ~52 % of the booked MGA; C1 holds with the full MGA."
- Slide notes P4. Data `results/AE443_S1Policy_MGA.csv`. Figure: table only.

### 11. TMI injection accuracy (= P5)

- Relaxed TMI-003 ±0.092 km²/s² / ±0.145° (proposed); along-track error at cutoff dominates.
- Slide notes P5. Figure: `results/figs/fig_tmi_accuracy.png`.

### 12. Stage-1 engine-out

- Allowance boundary (margin after TMI ≥ 100 m/s, q·α ≤ 300 kPa·deg, α ≤ 20°): latest fatal failure **T+35.1 s on
  Apr 26** (Apr 6 T+30.4, May 23 T+22.4); max trim gimbal 4.95–5.11° of 5.8°.
- TRAJ-PERF-004 / TRAJ-ASC-010. Source: `results/AE443_EngineOut_boundary.csv` (lean run 12-12, 472.2 kg).
- Figure: `fig_engineoutsteered_3_daily_map.png` / `slide_engineout_map.png` (**regenerate**: both pre-switch).

### 13. Loads, control and winds

- Max q 35.0 kPa (throttled); in the 95 % design wind 41.9 kPa (open-loop throttle). Stability with wind + gust:
  peak q·α ≈ 392–396 kPa·deg vs structures' provisional 550 (440 with gust factor).
- Winds and density use ≤ 52 m/s of the 100 m/s allowance (= P9: could be a bullet here instead of its own slide).
- Source: `results/AE443_Stability_*.csv`, `results/AE443_WindDensity_cases.csv`. Figures:
  `notebooks/figs/fig_stability_4_wind_response.png`, `fig_stability_1_gimbal_budget.png` (current).

### 14. Launch window flexibility and coast (= P6 + coast)

- As flown, C2 holds anywhere in the range-limited window; with full MGA C1 sets it and the 10 m/s window still holds.
- Coast 5.8–17.6 min; missed pass costs < 1 m/s per orbit (one-orbit slip).
- Figures: `results/figs/fig_window_probabilistic.png`, `notebooks/figs/fig_missedpass_1_cost.png`,
  `results/figs/fig_coast_sunlight_timeline_apr06.png`.

### 15. Range safety and disposal

- Stage-1 impact: 0 samples on land; nominal 1,097 km downrange; closest open-loop sample 36.6 km (Apr 6). Under
  policy (a) the spread is near the reopt one (closest 148 km; the stored footprint is open loop).
- Fairing: worst 95 % wind 124 km from land (`fairing_impact`, 472.2 kg).
- IIP: stage-1 IIP closest 21 km to the US coast (every day). The stage-2 IIP **does overfly land**: Canada from
  ≈ T+407 s, then the UK and Europe near SECO-1, in 0.5–12.5 s passes at IIP speeds ≥ 14 km/s; 5–19 overflights per day
  (`results/AE443_IIP_daily.csv`). State it; reviewers will ask.
- Planetary protection: stage 2 + PAF on a biased trajectory; 50-yr MC 0 impacts. Open: 8 May total 1.2e-4 > 1e-4.
- Source: `results/AE443_S1Footprint_summary.csv`, `AE443_IIP_daily.csv`, `AE443_PP_*`, `docs/status_2026-12-12.md` §7. Figures:
  `notebooks/figs/fig_report_disposal_map.png`, `fig_iip_1_trace_map.png`, `results/figs/fig_fairingimpact_1_map.png`.

### 16. Tracking (= P7)

- NEN sees the ascent; TMI burn and separation seen by no NEN site → relay or record-and-playback.
- Slide notes P7. Figures: `results/figs/fig_tracking_groundtrack.png`, `fig_tracking_timeline_Apr28.png`.

### 17. Open items and asks of other teams

- Propulsion: O/F σ / PU / fuel bias (TRAJ-PERF-007); Raptor 3 thrust σ; PRP-REQ-007 vs our allowance; cold-staging
  durations.
- Mass: MGA carried or not; Archimedes category. Customer: TCM budget (TMI-003). Structures: q·α allowable (550 provisional).
- Ours: 99.865 % citation; 250 vs 200 km parking orbit before the final review; placeholder sweeps.
- Source: `docs/status_2026-12-12.md` §5, `docs/mr_loading_2026-12-13.md` Open.

## Backup

| Backup slide | Content | Figure / data |
|---|---|---|
| B1 Mission design | Porkchop, Type I vs II, 2033 season | `notebooks/figs/fig_porkchop_*` (12-12) |
| B2 Sensitivities | Tornado (bounding ranges) | `notebooks/figs/fig_stage2sim_6_sensitivity_tornado.png` / `slide_sensitivity.png` (regen) |
| B3 Margin CDF | Open loop vs reopt | `results/figs/fig_mc_1_margin_cdf.png` |
| B4 Failure drivers | Outcome map | `results/figs/fig_mc_3_outcome_map.png` |
| B5 Tail model | Validation vs MC | `results/AE443_S1Policy_<day>_validation.csv` |
| B6 MR curves / flown check | Penalty per kg, additivity, flown vs scan | `results/AE443_MR_curves.csv`, `_MR_additivity.csv`, `_MRFlown_summary.csv` |
| B7 Winds/density (if not main) | = P9 | `results/AE443_WindDensity_cases.csv` (figure to build) |
| B8 Fairing / PAF sweeps | −2.6 m/s per 100 kg fairing; PAF limit | `results/fig_fairing_sweep.png`, `fig_paf_sweep.png` |
| B9 Gimbal trim and stability | Trim, Bode at max q, margins vs time | `notebooks/figs/fig_trim_1_gimbal.png`, `fig_stability_2/3` |
| B10 Tank head | Max hydrostatic heads | `docs/status_2026-12-12.md` §7 table |
| B11 Coast sunlight | β angle, sunlit fraction | `results/figs/fig_coast_sunlight_*` |
| B12 Requirements detail | Full changed rows | requirements sheet 12-13 |

## Before building the deck

1. Regenerate the stale slide figures (four `slide_figs_*` scripts) and the engine-out figures on the 472.2 kg basis.
2. Build the four missing figures (MR curve, winds/density, variance, requirements table).
3. Check slide counts against the time slot (17 main slides is long for one section: P9 → slide 13 bullet, slide 14
   → backup are the first cuts).
