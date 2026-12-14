# Kairos Mars Launch Service — AE443 Trajectory & GNC

Repo for Adi Srikanth's trajectory, ascent, launch-period and GNC analysis for the AE442/443 senior design
launch vehicle (Kairos Mars Launch Service RFP). Sizing basis since 2026-12-04: the team bottom-up mass budget
(`data/inputs/LV_Mass_Costs_Budget_2026-12-04.xlsx`); Charlie Pluth's PDR sizing is kept for regression tests. This
repo consumes sizing; it does not set it.

## How to work with me (read first)

- I do the work; you check it. Default to guiding, posing sub-tasks and reviewing — not producing finished notebooks.
- For a new section: discuss the approach and list assumptions **before** writing code.
- List every assumption explicitly (units, frames, epochs, models). Flag anything you inferred rather than read.
- Distinguish derived numbers from sourced numbers. Cite the RFP requirement ID (LV-xxx) or lecture when a choice
  rests on one. RFP "shall" language overrides convenience and source-study figures.
- Challenge my assumptions. Don't agree by default.
- Never change a number in `data/inputs/` (mass budget, Charlie's sizing, propulsion values) without asking. If a result
  disagrees with an input, report it; don't "fix" the input.
- After any change to `src/`, run `pytest` and say what passed or failed. Don't report a number from code that
  hasn't been run.

## Mission and governing constraints

- Governing document: `docs/rfp/AE443_Fall2026_SLV_RFP.pdf`. Key requirements: LV-001, LV-005, LV-009.
- Payload: ~4,313 kg combined, delivered to TMI. RFP C3 band 8–11 km²/s²; vehicle sized at C3 = 11.
- Launch site: KSC LC-48 (ground operations' decision, final; Adi 2026-11-24). Pad latitude 28.437° geocentric for orbit
  geometry, 28.599° geodetic for maps; defined once in `src/kairos/pad.py`. LC-39A (28.447° geocentric) was used until
  2026-11-24 and is kept only for the golden regression test.
- "2034 opportunity" = the Earth–Mars departure season opening spring 2033 (synodic period ≈ 780 d). Instructor
  accepted the 2033 season (Adi, confirmed 2026-12-12): closed, don't re-raise.
- The RFP sets no reliability / success-probability number and no TMI accuracy; ICD App. A4 is payload attach and
  separation (provider justifies sequence, velocity, tip-off, timing, recontact). TRAJ-TMI-003 is derived (read 2026-12-12).
- Ephemeris: **DE440s is the baseline** (decided 2026-11-06; replaces the 2026-11-02 DE421 decision). PorkchopPlots
  and LaunchPeriod set `EPHEMERIS = "DE440s"` and get `notebooks/de440s.bsp` (gitignored) through
  `kairos.ephemeris.ensure_kernel`: downloads if missing, checks size (32,726,016 bytes), raises on failure or a
  partial file. No DE421 fallback. DE421 vs DE440s: identical to the printed digits in the daily CSV
  except RLA on two days (0.001°); see `docs/ephemeris_DE421_vs_DE440s_2026-11-06.md`.

## Baseline decisions (change only with Adi's say-so)

| Item | Value | Note |
|---|---|---|
| Launch site | KSC LC-48 | Decided 2026-11-24 (ground ops); `kairos.pad`; clean pad, no fixed tower (NASA FS-2021-03-218-KSC); `docs/pad_lc48_2026-11-24.md` |
| Transfer | Type I | |
| Launch period | Apr 6 – May 23, 2033 (48 d) | `AZ_HOLD = 1.5°` above FAA 37° limit; Apr 1–5 conditional on range ruling |
| Parking orbit | 250 km circular | Restart-failure lifetime argument (tumbling 13–32 d vs 3–5 d at 200 km, `docs/lifetime_solar_2026-11-18.md`, CDR stack 2026-12-09; no required lifetime yet). **250 km decided** (Adi 2026-12-13); 200 km is a contingency lever only: +78.6 m/s on the final vehicle (not +98), full MGA then meets C2 at ≈ the target (`docs/whatif_200km_2026-12-13.md`); not in the requirements |
| Stage-1 turn | finite pitch-over, Ares I sequence (150 psf, 6 s blend), rate optimised | Decided 2026-11-24, `docs/pitchover_2026-11-24.md`; instant kick only in engine-out studies |
| Dispersion MC for slides | pitch-over run (`AE443_DispersionsPO_*`) | Decided 2026-11-29 (Adi); replaces the 2026-11-13 instant-kick run in slides and reports; `docs/unattended_2026-11-28.md` §3 |
| Engine-out steering limit | q·α ≤ 300 kPa·deg, α ≤ 20° (headline) | Adi 2026-12-10. Inside structures' provisional limit 550 kPa·deg (440 with their 1.25 gust factor; `MaxQ_Alpha_Limit_Assumptions.md`) and the 5.8° gimbal limit (two-engine trim 5.0°, 0.8° margin; q·α 400 needed 6.0–6.3°, q·α 200 3.8°). Apr 26 allowance boundary ≈ T+33.7 s (200: T+34.6, 400: T+33.5 not flyable). Structural results bound the sims only: they never change the vehicle |
| Thrust-accel cap / throttles | 6 g; stage-1 max-q throttle 35 kPa; stage-2 throttle floor 0.65 | RFP App. A3 (6.0 g axial / 2.0 g lateral); transients LV-021 open. Stage 1 never reaches 6 g (5.52 g at MECO). Max-q throttle `Mission.q_limit_Pa = 35e3` (baseline 2026-12-10, floor 40 %, open-loop schedule in wind runs; structures accept it). Stage 2 held at 6 g in TMI; Archimedes floor 0.65 (`vehicle.S2_MIN_THROTTLE`, CDR config) never binds (floor mass 9,832 < burnout 9,880 kg) |
| Engines | S1 7.357 MN, Isp 341.8 s; S2 0.890 MN, Isp 365.0 s | S1 Isp trajectory-averaged effective (propulsion 2026-11-03). Stage 2 is the Archimedes; these S2 values are meant to be its (Adi 2026-12-05). Engines are outside the mass budget: values from Charlie's sizing (`Vehicle.from_budget`) |
| Sizing | Team mass budget 12-10: GLOW 474,348 kg; S1 prop 339,660 / dry 14,676; S2 prop 110,337 / dry 9,500 (incl. payload 4,312.65, PAF 1,433.04, He 55.5) | Adopted 2026-12-10 (Adi: "12-10 vehicle set"; loads = CDR final run's); `kairos.sizing.BUDGET` (12-04 values in `BUDGET_1204`), `bare_vehicle()` (no effects), `baseline_vehicle()` (effects booked). Charlie's sizing (GLOM 512,446) = `charlie_vehicle()`, tests only |
| PAF / fairing | 1,433.04 kg / **472.2 kg** (Adi 2026-12-12, final; code baseline switched and all results regenerated 2026-12-12) | `sizing.B_FAIRING_KG` (flown) vs `B_FAIRING_SHEET_KG` (175, as booked); GLOW 474,645 kg. The CDR report keeps 175 kg (discrepancy accepted). | Fairing moved out of S2 dry and flown as the jettisoned fairing. 472.2 kg what-if results (margin −7.5 m/s, engine-out T+35.1 s, impact stand-off 113 km): `docs/fairing617_whatif_2026-12-12.md` |
| Stage 1 | 3× Raptor 3, expendable; gimbal 15° engine capability (published figure), 5.8° limit applied in team sims and the engine layout | Ring radius 1.166 m; layouts `docs/figures/*_cdr_2026-12-09.png` (CDR run: 64.20 m stack; CG markers there are for the CDR masses) |
| Reserve | **Removed** (`Mission.reserve_ms = 0`, switched 2026-12-10) | Propellant effects booked in `baseline_vehicle()` (`kairos.prop_effects`: autogenous gas S1 1,243 / S2 380 kg, collapse factors 1.0; chilldown 5 + 5 kg, Adi 2026-12-10; 178 m/s on the 12-10 basis). Margin triple: after TMI / beyond allowance (100) / beyond allowance + 3σ (232.5 = 3 × SD of the 2026-12-12 reopt MC; 232 on 12-10, `Mission.disp_3sigma_ms`, `F["mrg_3s"]`; fixed policy 9 % no orbit). Regression tests on the old basis use `legacy_mission()` (reserve 250, no throttle). Residuals still inert mass on top (2026-11-18) |
| Unmodelled-loss allowance | 100 m/s | Mandatory in every case, engine-out included: survivable = margin after TMI ≥ 100 m/s (Adi 2026-12-10; source to cite) |
| Yaw penalty | stage-2 basis, 12.3 m/s | |
| Fairing jettison | Fairing (see PAF / fairing row) dropped 24.648 s after S2 ignition on every day (re-solved for 472.2 kg) | ½ρV³ = 1,135 W/m² on the Apr 6 baseline (throttled); `vehicle.FAIRING_JETTISON_S2_S` |
| Geometry and tanks | CDR sizing run 2026-12-10, final (`kairos.geometry`, `data/inputs/CDR_geometry_2026-12-10/`): 62.57 m stack, 4.5 m, common-bulkhead tanks (LOX fwd), 2:1 domes; 12-10 loads fill 96 % / 94 % | Adi 2026-12-10: geometry from our CDR runs, not structures' CAD stations (55.7 m). Only the barrels changed from the 12-09 run. CG: budget masses at CDR component stations; pivot at S1 engine-section top (assumed) |
| Separation | TECO + 60 s (placeholder) | Ours to justify (RFP ICD A4); stage separation is COLD staging (propulsion 2026-12-12; report §D.2.6: 6.7 s to 10 m + ullage burn), so the 4 s `Mission.t_stage_s` is short: deferred |
| Vehicle status | **FINAL** (Adi 2026-12-12): no further vehicle adjustments; deep-analysis phase on this vehicle | `docs/status_2026-12-12.md` |
| Success criteria | C1 mission success (margin after TMI ≥ 0 + TMI-003), C2 design compliance (≥ 100 m/s); 99.865 %/day provisional; probabilities from samples | `docs/success_criteria_2026-12-12.md` |
| Engine-out runs | Lean: one program (lintan), two bracketing failure times per day (`--day-tfails`) | Adi 2026-12-12: only find the threshold |
| Sensitivity ranges | Isp ±2 %, dry mass ±10 %, thrust ±5 %, C_D ±20 % | Bounding, not 1σ |
| Probabilistic σ basis / stage-1 policy | σ = range/3 (ranges read as 3σ); stage-1 policy (a) thrust-adaptive pitch rate | Adi 2026-12-12: σ unsourced (assumption, state it); (c) velocity-indexed = fallback, open loop = bound; `docs/status_2026-12-12.md` §9, `scripts/s1_policy_{mc,tail}.py` |
| Estimator / MGA / TMI-003 | σ_e 0.25 % (derived GNC req.); report as-flown + full-MGA + affordable share (~52 %); fairing MGA 0 kg; TMI-003 relaxed to ΔC3 ≤ 0.092 km²/s², ≤ 0.145° (proposed) | Adi 2026-12-13; basis nav 1 m/s, 25 Hz cutoff (assumption; cutoff req. on hold), impulse 0.25 m/s; `docs/status_2026-12-12.md` §11 |

## Conventions

- SI units internally (m, s, kg, m/s). km and km²/s² only at I/O and in plots; label units in every variable name
  or docstring.
- Times: UTC internally; EDT only in presentation output.
- Margins are always reported as the triple **after TMI / beyond reserve / beyond reserve + allowance**.
- Results go to `results/` and are generated by code. Don't hand-type numbers into docs that the code can produce.

## Known model limits (state these when quoting results)

- Ascent: stage 1 flies a finite pitch-over (Ares I sequence: constant rate from T+10 s to q = 150 psf, 6 s blend to
  α = 0; rate optimised, baseline 1.1656 °/s with the 472.2 kg fairing (1.1789 with 175 kg on 12-10, 1.0391 on 12-05, 0.5948 on Charlie's)), then a gravity turn; stage 2 linear tangent. The "kick" argument and
  `F["KICK"]` are the pitch rate [deg/s]; `Mission(pitchover=None)` is the old instantaneous kick [deg]. Engine-out
  studies still use the instant kick (`docs/pitchover_2026-11-24.md` §6); the dispersion MC flies the pitch-over since
  2026-11-28 (`scripts/dispersions_mc.py --turn pitchover`). Stage-2 rows are robust. The old "S1-thrust rows carry
  ≈ ±40 m/s model error" note predates the 2026-11-28 stage-1 burnout fix, which moved the −5 % row by −47 m/s; not
  re-derived since.
- Stage 1 burns at full thrust to burnout when the 6 g cap is never reached: always on the mass-budget baseline
  (≈ 5.47 g at MECO); on Charlie's vehicle only below ≈ −3.8 % S1 thrust or with > 4.7 t extra on stage 1. Before the
  2026-11-28 fix (`stage1.event_times`, `tests/test_stage1_cap.py`) it burned
  propellant below m_f,1 in that case. `legacy_earth` still has the old formula (comparison only).
- Dispersion MC: two stage-1 policies bracket reality. Fixed (open-loop rate) has a thrust cliff: no orbit for every
  sample below ≈ −3 % S1 thrust (both vehicles). Reopt (rate re-optimised, perfect knowledge) is
  optimistic. Which bracket applies depends on the real Raptor 3 thrust dispersion and a stage-1 thrust update (open).
- Winds: only the max-qα study (`kairos.wind`, in-plane, point mass); the baseline ascent is still windless.
- Not modelled: winds in the baseline (dispersions only in the MC), boil-off / chill-down on a missed pass, stage-2 engine-out. Engine-out (stage 1),
  IIP trace (Hatteras, Newfoundland, Bermuda), missed-pass TMI and gimbal trim are modelled (2026-11-13): see
  `AE443_EngineOutSteered`, `AE443_IIP`, `AE443_MissedPass`, `AE443_GimbalTrim`.
- Tank head (`kairos.tanks`): quasi-static axial only (no slosh, lateral load, transients); stage propellant split by
  mixture ratios (S1 3.6, S2 3.0; the budget gives stage totals only); tank geometry from the CDR run
  (`kairos.geometry.tables`, h(V) matches its fluid-column tables to < 0.1 mm).
- CG / trim (`kairos.geometry`, `kairos.trim`): dry masses at the CDR run's allocated stations (mid-body, not CAD),
  PAF at the fairing base and fairing at its shell centroid (assumed), settled liquid, no ullage gas; CP = cone only.
- Engine-out: rerun on the mass budget 2026-12-05 (sweep, refine, overnight, lookup, variants, PO compare). The
  detection-delay / α-rate checks (< 1 m/s) are still from Charlie's vehicle (not rerun).
- Orbit lifetime (`kairos.lifetime`): NRLMSIS 2.1, orbit- and local-time-averaged, F10.7 70/100/155/180 (SWPC Cycle
  24/25 at the same phase; Ap assumed), constant mass, circular decay to 120 km. `atmosphere.us76` is ascent-only
  (isothermal above 86 km).

## Current state 2026-12-13 (READ FIRST): CDR slides

Slide work starts from `docs/slides_CDR_outline_2026-12-13.md`: 6 main slides for a 6-minute talk, in the PDR
trajectory-section format, plus backup (BA1–BA5, B1–B31). Supporting docs:
- `docs/new_since_1210_presentation_risk_2026-12-13.md`: what is new since the report, Q&A prep;
- `docs/slide_notes_probabilistic_2026-12-13.md`: detail for the probabilistic slides;
- CDR criteria: `docs/AE443-SLV Lecture 7_CDR_Overview.pdf`.
Slide figures: `scripts/slide_figs_*.py` → `results/figs/slides/`. Adi builds the slides himself; don't build a deck.

Results of 12-13:
- stage-2 O/F allocation 0.166 % 1σ, 0.251 % with fuel bias (`docs/mr_loading_2026-12-13.md`);
- flown MC 0 / 2,500 per day;
- winds/density ≤ 52 m/s of the allowance (`docs/winds_density_2026-12-13.md`);
- 200 km what-if;
- stack check (`results/AE443_StackCheck.csv`).

Requirements sheet `results/Trajectory_GNC_Requirements_2026-12-13.xlsx` was sent to systems (no other team named in
generated text). Handoffs sent: `docs/handoff_propulsion_2026-12-13.md`, `docs/handoff_payload_2026-12-13.md`.

Framing rules for slides:
- Engine-out belongs to propulsion, not Adi's section; the requirements sheet keeps its engine-out rows.
- Slides name no other team; another subsystem's unknowns appear as our assumptions.
- Requirements go in backup.

## Previous state 2026-12-12: `docs/status_2026-12-12.md`

Vehicle final (fairing 472.2 kg, 250 km). Code baseline switched to 472.2 kg and ALL results regenerated 2026-12-12
(status doc §7; pytest 272 passed). The CDR report keeps 175 kg; discrepancy report vs slides accepted (Adi).
Probabilistic read-out of the existing MC: `scripts/mc_postprocess.py` (Raptor thrust 1σ ≤ 0.51 % for the open-loop
policy; MGA as booked misses 99.865 %; open-loop cliff two-sided).

## Previous state 2026-12-10: `docs/status_2026-12-10.md`

**Baseline switched 2026-12-10** (12-10 budget, CDR final geometry, effects booked, chilldown 10 kg, reserve 0, 35 kPa throttle, stage-2 floor 0.65, engine-out headline q·α ≤ 300). Launch period unchanged (Apr 6 – May 23: azimuth hold and C3 ≤ 11, not vehicle-dependent); C3 11 dropped from reporting (period days only). Pre-switch new-basis results: Apr 6 +484 / +384 / +121 (after TMI / beyond allowance / beyond + 3σ); engine-out allowance boundary ≈ T+33.7 s (Apr 26, q·α ≤ 300, gimbal 5.0° of 5.8°), design wind 347 kPa·deg (`docs/maxqalpha_structures_2026-12-10.md`). Reruns in progress: verify against `results/` before quoting. The snapshot below is the OLD basis.

## Snapshot of results — 2026-12-05, mass-budget baseline, finite pitch-over, pad LC-48 (verify against `results/` before quoting)

- Pitch-over 1.0391 °/s (Ares I sequence); peak α 3.43°, pitch-over q·α 24.7 kPa·deg, onset gimbal 1.09° (CDR geometry). Every
  sequence studied (q100/q200, 3/9 s blend, VEGA, instant kick) within 1 m/s (`AE443_Pitchover_cases.csv`).
- Margin +682 / +432 / +332 m/s on Apr 6 (C3 8.43); at C3 11 +569 / +319 / +219 (617 kg fairing included).
- Worst day Apr 26 (+299 beyond allowance); best May 16 (+440); daily windows 138–180 min; period Apr 6 – May 23 (48 d).
- Max-q 40.5 kPa at T+58 s; MECO T+158.2 s (83.5 km); fairing T+186.1 s; SECO-1 T+8:45 (525.1 s); TMI T+24:23 to
  T+25:46. Liftoff T/W 1.549, S2 ignition T/W 0.743.
- Fairing sweep: −2.6 m/s per 100 kg; no zero beyond allowance up to 6 t (C3 11 +81 at 6 t). PAF sweep: −37.4 m/s per
  100 kg; C3 11 beyond allowance reaches 0 at a 2,045 kg PAF (budget 1,433).
- Max q·α in a 95 % KSC design wind (NASA/TM-2008-215633), no load relief: 367 kPa·deg (headwind, T+56.8 s, 10.4 km);
  max q rises to 48.1 kPa — the design number for structures (no allowable yet).
- Tornado RSS of adverse rows 265 m/s (< worst-day beyond reserve 399, < C3 11 beyond reserve 319). Largest rows: S2 Isp
  ±2 % ∓180, S2 hardware ±10 % −141/+147, S1 Isp ±2 % −91/+90, S1 thrust ±5 % −90/+76 (max-q 46.0 kPa at +5 %).
- Dispersion MC, pitch-over, k = 3 (bound = 3σ, assumed), margin after TMI: reopt mean 682.0 / SD 87.6 / −3σ 440.0
  (Apr 6); P(< reserve + allowance) 0.0 % Apr 6 and Apr 28, 0.5 % C3 11. Fixed: 7.0 % no orbit (15.7 % at k = 2);
  P(< reserve + allowance) 18 / 20 / 28 %.
- Stage-1 impact: nominal 1,121 km downrange; fixed-policy spread −694 / +164 km; closest sample 38 km off the US coast
  (Apr 6); no samples on land.
- Tank head (CDR tanks): p_hydro,max S1 CH4 74.6 / S1 LOX 265.9 kPa (liftoff, n 1.549); S2 CH4 104.5 /
  S2 LOX 309.3 kPa (MECO, n 5.469) (`AE443_tank_pressure_history.xlsx`).
- Gimbal trim (CDR geometry, CG 38.19 → 21.77 m, non-linear): engine-out worst 3.80° of 5.8° (C_N +30 % 4.51°, CG +2 m
  4.56°); trimmable q·α at max-q 919 kPa·deg (3 engines) / 463 (one out) vs 367 in the 95 % design wind.
- Engine-out (steered, headline q·α ≤ 200, α ≤ 20°), latest fatal failure time over the period (estimate): TMI
  T+10–13 s; beyond reserve T+21–36 s; beyond reserve + allowance T+30–52 s (latest Apr 26). Apr 6 margin after TMI:
  T+10 −17, T+20 +124, T+40 +315, T+60 +420, T+120 +627 m/s. Held gravity turn: TMI fatal to T+60–90 s. Two-engine
  liftoff T/W 1.03 (Charlie's 0.98). `AE443_EngineOut_survivability.csv`, `_daily.csv`, `_summary.xlsx`.

## Open items

- TRAJ-PERF-004 statement says "at or after T+25 s [TBR q·α limit]": at q·α ≤ 200, TMI ≥ 0 holds after T+13 s on
  every day, but at q·α ≤ 100 (Apr 6) T+30/35 s failures reach no orbit and TMI ≥ 0 holds only after T+35 s. The
  structures q·α allowable decides the number. Engine-out boundary to propulsion (PDR slides 27/38 still say T+32 s).
- Structures: q / q·α allowable (40.5 kPa windless, 48.1 in a 95 % headwind, 46.0 at +5 % S1 thrust; the CDR ascent
  throttles to 32 kPa: an allowable?); tank mass (budget dry-tank lines are 0 kg); the CDR S2 load history misses the
  full-tanks-at-MECO case (use 104.5 / 309.3 kPa, not its 38.6). Gimbal pivot station; dry-mass stations (CAD).
- Range: 37° azimuth convention (Apr 1–5). Customer: TMI accuracy (TMI-003).
- Propulsion: Raptor 3 thrust dispersion (3σ) and whether stage 1 gets a measured-thrust guidance update (decides the
  MC bracket).
- Planetary protection: allocation/bias/B-plane unchanged by the budget (inputs identical); 50-yr MC rerun 2026-12-06
  with the stage + whole budget PAF left on it (5,325.5 kg, assumed): 0 impacts, 50-yr term ≈ its 3×10⁻⁵ share, not
  demonstrated per day (May 8 3.5×10⁻⁵, May 23 3.1×10⁻⁵ at 50,000 km). PP budget split 5/2/3×10⁻⁵ is a proposal.
- Stale numbers in R4/PDR material: everything on Charlie's basis (margins +568/+318/+218, RSS 272/284, max-q 35.8 kPa,
  MECO T+178.7 s, 0.5948 °/s or "1.36° pitch kick", PAF ≤ 880 kg message to payloads, now superseded by 2,045 kg).
- To build: stability/controllability notebook (disturbance recovery, pitch-kick gimbal, max-q α); Summary
  notebook update; `worstcase.py` as a proper script.

## Layout

- `src/kairos/` — all physics (refactored 2026-11-15; no module-level state, every function takes its inputs):
  - Inputs as data: `vehicle` (`Vehicle`/`Stage`/`Engine`: masses, thrust, Isp, aero, 6 g cap, fairing; variants via
    `veh.scaled(...)`, `veh.with_mass(...)`), `mission` (`Mission`: inclination, altitude, C3, pad, kick and staging
    times, reserve, allowance, atmosphere, Earth constants), `aero` (`Aero`: C_D(Mach), C_N(α), S_ref), `sizing`
    (mass budget `BUDGET`; Charlie's `CH`), `geometry` (CDR stack, tank shapes, CG), `constants`, `atmosphere`.
  - Flight: `stage1` (one integrator: nominal, engine-out, steered via `steering.Steering`), `stage2` (linear-tangent
    guidance), `ascent` (`fly`, kick optimisers), `tmi_burn` (coast, finite TMI), `flight` (liftoff → separation,
    timeline, margin triple; `flight.baseline()` is the cached team baseline), `losses` (loss integrals, Δv budget),
    `sensitivity` (tornado), `legacy_earth` (old Earth-relative stage 1, comparison only).
  - Studies: engine_out(_steer, _tables), dispersions, iip, missed_pass, trim, tanks (head on `geometry.tables()`;
    Charlie's tables and `fit_tables` kept for the regression tests). Mission design: ephemeris,
    lambert, transfer, launch_geometry. `tmi` reads the generated tables in `results/AE443_tables.json`.
  - To change the model, edit the relevant module (or build a variant `Vehicle`/`Mission`), then
    `python scripts/run_all.py`. Never patch numbers inside a notebook.
- `notebooks/` — thin: import from `src/`, plot, explain. No physics defined only in a notebook.
- `scripts/` — batch runs. `python scripts/run_all.py` regenerates everything in dependency order (generator scripts
  `gen_tables`, `ascent_arc`, `iip_trace`, `missed_pass`, `engine_out_iip`, then the notebooks). Long sweeps
  (`engine_out_steer_run`, `dispersions_mc`, `fairing_sweep`) and the workbooks/slide figures are run by hand. Parallelize with
  `multiprocessing`, not with more agents.
- `tests/` — regression and sanity checks (see `tests/README.md`). `tests/test_golden.py` pins the ascent to the
  pre-refactor notebook numbers (`tests/golden/stage2sim_golden.json`); a physics change that is meant to move numbers
  must update that file deliberately.
- `data/inputs/` — sizing, propulsion and requirements sheets from teammates. Read-only.
- `results/` — generated CSV/JSON/figures. `docs/` — RFP, lectures, decision log.
