# Slide notes: probabilistic performance + TMI accuracy (2026-12-13)

Pick-up doc for when the CDR slides get made: no slides yet (Adi 2026-12-13). Every number below comes from a
generated file (listed per slide); rerun the script before quoting if the code has changed since. Decisions behind
the framing: `docs/status_2026-12-12.md` §11 (D2, D3, D6, TMI-003) and CLAUDE.md baseline rows.

## Story in one paragraph

On the final vehicle (fairing 472.2 kg), with stage-1 pitch rate re-solved from the thrust sensed at T+10 s (policy
(a), estimator 1σ 0.25 %), the 100 m/s design buffer holds at 99.865 %/day on every day of the period as flown, and
with up to ~52 % of the booked MGA realised. Mission success (margin ≥ 0 and injection in TMI-003) holds at
99.865 %/day even with the full booked MGA. Without the thrust update (open loop) the vehicle has a thrust cliff
and only meets the target if Raptor thrust is known to 0.52 % 1σ. TMI-003 as derived (1 m/s planning value) fails
once cutoff error is included; relaxed to 0.092 km²/s² / 0.145° it holds, across the whole daily window.
**All of the above holds only if stage-2 mixture ratio is controlled** (added 2026-12-13): with no propellant-utilisation
system, stage-2 engine and loading O/F must each be within ~0.17 % 1σ (requirement 0.16 %; 0.25 % with a fuel bias
costing ~45 m/s), a derived value our margins need (TRAJ-PERF-007, no in-flight O/F control assumed). Winds and density use at most about half of the 100 m/s allowance.

## Standing caveats (put on every probabilistic slide, footer size)

- σ = sensitivity range / 3 (ranges read as 3σ): **unsourced assumption** (Adi 2026-12-12). Isp ±2 %, thrust ±5 %,
  dry mass ±10 %, C_D ±20 %.
- Target 99.865 %/day is provisional (citation open); worst day governs (Apr 26 ≈ Apr 28 ≈ 444 m/s nominal margin after TMI).
- Windless ascent in the margin MC; winds and density are left to the allowance (checked: ≤ 52 m/s bounding,
  `docs/winds_density_2026-12-13.md`). Mixture-ratio / loading errors are an allocation scan, not a sourced σ.
- Mixture-ratio results use Apr 26 as the worst day: the stored Apr 28 policy-(a) MC samples carry the old ±6 %
  rate-table artefact (one sample at 84 m/s). The Apr 28 tail-model numbers below used the ±9 % table and stand.
- Probabilities below ~1e-4 come from a fitted tail model (margin = g(thrust) − L(estimate error) + linear rest),
  validated against 800-sample MCs at 300 / 200 m/s, not from counted failures.

## Candidate slide 1: Success criteria

- C1 mission success: margin after TMI ≥ 0 AND injection within TRAJ-TMI-003.
- C2 design compliance: margin after TMI ≥ 100 m/s (unmodelled-loss allowance).
- 99.865 %/day per criterion, every day, worst governs; P(success | no hardware failure).
- Source: `docs/success_criteria_2026-12-12.md`.

## Candidate slide 2: Why stage 1 needs a thrust update (the cliff)

| Worst day (Apr 28), thrust 1σ 1.667 % | Mean / SD [m/s] | P(C2 fail) |
|---|---|---|
| Open loop (fixed pitch rate) | 309.7 / 171.8, 62/800 no orbit | 0.20 |
| (c) velocity-indexed pitch (no sensor) | 427.9 / 91.4 | 1.05e-3 |
| (a) thrust-adaptive, σ_e 0.25 % (**adopted**) | 438.3 / 87.3 | 5.4e-5 |
| Reopt (perfect knowledge, bound) | 439.2 / 77.5 | ~6e-6 |

- Message: open loop meets the target only if Raptor thrust 1σ ≤ 0.52 % (90 % CI 0.48–0.55); policy (a) turns that
  into a requirement on our own estimate (σ_e ≤ 0.52 %; we set 0.25 %).
- Cliff is two-sided: high thrust also fails (pitching too slow), not only low thrust.
- Figures: `results/figs/fig_mc_2_sigma_scan.png` (open-loop σ crossing), `results/figs/fig_s1_policy_tail_Apr28.png`
  (policies vs σ). Data: `results/AE443_MC_sigma_crossing.csv`, `results/AE443_S1Policy_Apr28_summary.csv`.

## Candidate slide 3: Every day of the period (policy (a))

| P(C2 fail), as flown | Apr 6 | Apr 26 | Apr 28 |
|---|---|---|---|
| σ_e 0.25 % | 9.5e-6 | 4.9e-5 | 5.4e-5 |
| σ_e 0.5 % | 5.2e-4 | 9.9e-4 | 1.0e-3 |
| Estimator 1σ allowed | 0.56 % | 0.52 % | 0.52 % |

- Source: `docs/status_2026-12-12.md` §9.1; `results/AE443_S1Policy_<Mon><dd>_tail.csv`;
  figures `fig_s1_policy_tail_Apr06.png`, `_Apr26.png`, `_Apr28.png`.

## Candidate slide 4: MGA (D2 framing, decided)

Statement: **"Meets C2 at 99.865 %/day as flown and with up to ~52 % of the booked MGA realised (σ_e ≤ 0.25 %);
C1 holds with the full MGA."**

| Policy (a), σ_e 0.25 %, booked MGA, no fairing MGA (−146.1 m/s) | Apr 6 | Apr 26 | Apr 28 |
|---|---|---|---|
| P(C2 fail) | 4.7e-3 | 1.35e-2 | 1.39e-2 |
| P(margin < 0) | 9.0e-5 | 3.9e-4 | 4.1e-4 |
| Share of booked MGA that fits C2 | 76 % | 53 % | 52 % |

- Plain words: with every kg of MGA, ~1 flight in 70 on the worst day eats into the 100 m/s buffer; ~1 in 2,400
  ends with negative margin. Headroom on the worst day ≈ 76 m/s.
- Estimator accuracy and MGA compete for the same margin (σ_e 0.5 %: only ~10 % of MGA fits, C1 fails).
- Fairing MGA 0 kg (D3): < 1 m/s effect. Archimedes in E1 (−214.6 m/s): P(C2) 7 % worst day (backup only).
- Data: `results/AE443_S1Policy_MGA.csv` (rows "MGA booked, no fairing MGA", policy est, σ 0.25). Share row is
  quoted for the booked-with-fairing row (52 / 53 / 76 %); the no-fairing row differs by < 1 point.

## Candidate slide 5: TMI injection accuracy

- Two-body map at TECO: along-track velocity dominates (0.0228 km²/s² and 0.031° per m/s). TMI-003 ≈ "along-track
  velocity error at cutoff ≤ ~1 m/s 1σ".
- At 6 g, 1 ms of cutoff timing = 0.059 m/s; a 10 Hz cycle breaks TMI-003 by itself.
- On the basis nav 1 m/s, 25 Hz cutoff (assumption), shutdown impulse 0.25 m/s: current TMI-003 (0.07 km²/s²,
  0.11°) holds 98.7–98.8 %: fails.
- **Relaxed TMI-003 (proposed): |ΔC3| ≤ 0.092 km²/s², direction ≤ 0.145°**, sized so C1 meets 99.865 % with the
  full MGA at the edge of the 10 m/s daily window on every day.
- Caveat: sized from our injection-error basis (assumed), not from a downstream correction budget. Cutoff-timing
  requirement on hold.
- Figure: `results/figs/fig_tmi_accuracy.png`. Data: `results/AE443_TMI_relaxed.csv`, `_TMI_accuracy_allocation.csv`.
  Doc: `docs/tmi_accuracy_2026-12-13.md`.

## Candidate slide 6: Launching anywhere in the daily window (added 2026-12-13)

- As flown, C2 at 99.865 % holds across the whole range-limited window on every day (worst-day headroom 76 m/s vs
  37 m/s largest penalty inside the range limits): the 10 m/s window budget is conservative (C2 would allow 149–388 min
  vs the 138–181 min baseline).
- With the full booked MGA, C1 sets the window and the 10 m/s baseline window still holds on every day (worst
  Apr 28: C1 allows 144 min vs 139.5 baseline; P(C1 fail) at the edge 1.33e-3).
- Figure `results/figs/fig_window_probabilistic.png`; data `results/AE443_Window_probabilistic.csv`; doc
  `docs/window_tracking_2026-12-13.md` §1.

## Candidate slide 7: Tracking coverage (added 2026-12-13)

- NASA NEN ground sites (453-NENUG Rev 4), 10° mask: ascent 95 % covered (KUS, PDL, Wallops; 71 % on May 23);
  TMI burn, TECO and separation visible from no NEN site on any day (TMI over central Europe in April, Gulf of Guinea
  late May). Message: TMI / separation telemetry needs relay (TDRS-class) or on-board record and playback; cutoff is
  autonomous anyway.
- Figures `results/figs/fig_tracking_groundtrack.png`, `fig_tracking_timeline_Apr28.png`; data
  `results/AE443_Tracking_*.csv`; doc `docs/window_tracking_2026-12-13.md` §2.
- Caveats: ground stations only (no TDRS, no Eastern Range sites), geometric line of sight, 2019 station list.

## Candidate slide 8: Mixture ratio and loading (added 2026-12-13)

- With no PU system, every O/F error strands propellant. Stage 2, per 1 %: engine O/F low −287 m/s, high −97 m/s;
  loading mirror image. A stranded kg on stage 2 costs 12× one on stage 1.
- Allowable 1σ for C2 at 99.865 %/day, worst day Apr 26 (policy (a), σ_e 0.25 %; base = flown 2,500 samples):

| Errors carrying σ | No bias | With optimal fuel bias | Nominal cost of bias |
|---|---|---|---|
| S2 engine + loading, each | 0.166 % | 0.251 % | −44 m/s |
| All four (S1 and S2), each | 0.149 % | 0.212 % | −48 m/s |
| All four, C1 with full MGA | 0.066 % | 0.085 % | −14 m/s |

- Message: with no in-flight O/F control (our assumption), stage-2 O/F must be held to ~0.17 % 1σ (TRAJ-PERF-007:
  0.16 %), or ~0.25 % with a fuel bias. Stated as an assumption our margins rest on (no sourced O/F accuracy).
- Flown confirmation (`scripts/mr_flown_mc.py`, 2,500 per day at 0.17 %): Apr 26 6 C2 failures vs 5.0 predicted
  by the scan on the same base. The first scan on the stored 800 samples was ~10 % optimistic (lighter tail).
- Variance of the margin (flown, R² 0.993): S2 Isp 38 %, S2 dry 27 %, S2 O/F 15 %, S1 Isp 10 %, S1 thrust 4 %.
- **Zero-failure demonstration** (no O/F errors): 0 / 2,500 per day, counted upper bound 1.2e-3 < 1.35e-3
  (lowest sample 110 m/s on Apr 26: thin).
- Data `results/AE443_MR_allowable.csv`, `_MR_bias_allowable.csv`, `_MR_curves.csv`; doc `docs/mr_loading_2026-12-13.md`.

## Candidate slide 9 (or backup): Winds and density vs the allowance (added 2026-12-13)

- 99 % KSC headwind envelope at every altitude −7.5 m/s (max q 43.5 kPa); density −2.1 m/s per +1 % (35 kPa throttle);
  bound 99 % headwind + 20 % density −52 m/s = half the allowance.
- Data `results/AE443_WindDensity_cases.csv`; doc `docs/winds_density_2026-12-13.md`. Density σ unsourced (scan).

## Candidate backup slides

- Margin CDF (open loop vs reopt): `results/figs/fig_mc_1_margin_cdf.png`.
- Outcome map (which inputs drive failures): `results/figs/fig_mc_3_outcome_map.png`, `results/AE443_MC_drivers.csv`.
- Tail-model validation table: `results/AE443_S1Policy_<day>_validation.csv`.

## To regenerate

`python scripts/mc_postprocess.py` (~10 s) · `python scripts/s1_policy_tail.py --date <date> --reuse-sweeps` ·
`python scripts/s1_policy_mga.py` (~2 min) · `python scripts/tmi_accuracy_mc.py` (~3 min) ·
`python scripts/tmi_relaxed.py` (~1 min) · `python scripts/window_probabilistic.py` (~1 min) ·
`python scripts/tracking_coverage.py` (~10 s) · `python scripts/mr_loading_scan.py curves|check|scan|bias` ·
`KAIROS_WORKERS=4 python scripts/mr_flown_mc.py` (~1 h) · `python scripts/winds_density_check.py` (~2 min).
