# Plan: stability and controllability analysis (scoping only, no code yet) — 2026-12-11

**Status:** proposal for Adi to approve, change or cut. Nothing in `src/`, `tests/`, notebooks or `data/` has been
touched. A few hand estimates are given below to size the problem. They are marked *(hand est.)*, are order-of-magnitude
only, and must not be quoted.

Tags used throughout: **SOURCED** (file or citation given), **DERIVED** (computed from sourced inputs by a stated
formula), **ASSUMED** (my choice, needs Adi's or a team's say-so), **INFERRED** (read between the lines, check it).

---

## 0. Scope conflict to settle first

There are three statements of the scope, and they do not agree:

| Source | Says |
|---|---|
| CLAUDE.md "To build" | stability/controllability notebook: disturbance recovery, pitch-kick gimbal, max-q α |
| `docs/status_2026-12-10.md` D5 (Adi, 2026-12-10) | **"static gimbal authority only (5.8° limit), simplest approach, time-limited. No aero input will come"** |
| Team report template, GNC subsection (relayed 2026-12-11) | "Present rigid-body stability margins and the effects of propellant slosh and structural bending, using the modal results from the structures section" |

In addition, `scripts/requirements_sheet.py` `REMOVE` drops **GNC-013** (loop rate). The reason given (Adi,
2026-12-11) is "loop rate needs bending-mode frequencies, not available". Yet structures' quick-look does quote a 1.9 Hz
first bending mode (see §4).

The plan below is therefore tiered so that Adi can choose where to stop:

- **Tier A (= D5, required by GNC-008):** static gimbal authority through max-q, in the design wind, with and without
  one engine out, plus the pitch-over onset gimbal. Most inputs exist. This is the minimum deliverable.
- **Tier B (report template, rigid body):** pitch-plane short-period dynamics: aerodynamic time-to-double, the control
  ratio, and a PD attitude loop with gain/phase margins at key times. It also covers attitude error and gimbal angle/rate
  in the design gust, checked against the ±2° example from the Tiers sheet. This needs a pitch inertia (derivable) and
  an actuator model (ASSUMED).
- **Tier C (report template, slosh and bending):** slosh frequencies and pendulum parameters vs time from the CDR
  tanks, and a bending placeholder with gain-/phase-stabilisation screening. This feeds a proposed GNC-013 loop rate.
  The slosh side can be derived. The bending side depends on structures (§4) and stays a placeholder until they deliver.

**Decision needed (Q1):** does the report template override D5? Recommendation: do Tier A fully, Tier B, and Tier C
as *screening* (frequency separation and margins with placeholder modes), and state clearly that it is screening.

---

## 1. Questions the analysis answers, and the requirements behind them

| # | Question | Driving requirement (sheet `data/inputs/Trajectory_GNC_Requirements_1.xlsx` unless noted) | Tier |
|---|---|---|---|
| Q-a | Can the 3-engine stage 1 trim the aerodynamic moment through max-q in the 95 % KSC design wind, inside the 5.8° gimbal limit, with margin? | **GNC-008** (attitude control through max-q within the PROP-ENG-005 gimbal capability, design wind); TRAJ-ASC-006 (q·α in the design wind; parents LV-021, LV-023) | A |
| Q-b | Same with one engine out (thrust offset r/2, thrust ×2/3) at the engine-out boundary times, and is engine-out *in* the design wind a design case? | TRAJ-PERF-004 (engine-out, limits q·α ≤ 300, α ≤ 20°, 5.8°; CLAUDE.md, Adi 2026-12-10); GNC-008 | A |
| Q-c | Gimbal needed for the pitch-over onset and its trim | TRAJ-ASC-004 / GNC-002 (pitch program) | A (exists: `scripts/pitchover_study.py`, 1.09° on CDR geometry) |
| Q-d | How unstable is the vehicle aerodynamically (static margin vs time, time-to-double), and how strong is the control relative to it (C_δ/C_α)? | GNC-008; report template ("rigid-body stability margins") | B |
| Q-e | Does a simple PD attitude loop give adequate rigid-body gain and phase margins at liftoff, max-q, max-q·α, MECO−, and stage 2 (ignition and TMI)? | Report template; GNC-001 (closed-loop guidance, Tier 1) | B |
| Q-f | In the design wind and gust, what are the peak attitude error, gimbal angle and gimbal rate? Is the error within ±2°? | Tiers sheet example ("attitude error within ±2° during ascent"; an example, **not** an adopted requirement: Q4); TRAJ-T0-009 / LV-022, ICD App. A3 lateral 2.0 g (lateral side of the load factor) | B |
| Q-g | Where are the slosh frequencies relative to the control bandwidth over the burn, and do they need gain-stabilisation or baffles? | Report template | C |
| Q-h | What loop rate (GNC-013) and bending-filter strategy keep margins against the first bending mode? | **GNC-013** (removed 2026-12-11; reinstate? Q2); parent LV-023 | C |
| Q-i | Roll program and coast attitude: are they feasible, and what is needed from other teams? | **GNC-003** (roll to azimuth, LV-007), **GNC-006** (coast 3-axis control, RCS; LV-008, PROP-RCS-001/002), **GNC-010** (IMU primary sensor) | Scope note only (§2.6) |

The RFP PDF is **missing from `docs/rfp/`** (also flagged in `docs/report_references.md` §A and status §3 item 12). I
therefore cannot check the LV-021/022/023 wording against the source. The parent IDs above are as recorded in the
requirements sheet. There is also **no GNC/controls lecture material in the repo**: `docs/` cites only Lectures 5, 6,
11 and 12, and none of the lecture PDFs are present. If the course has a controls or TVC lecture, it should be the
primary method citation (Q3). Otherwise the standard references are Greensite, *Analysis and Design of Space Vehicle
Flight Control Systems* (NASA CR-820, 1967) and Abramson (ed.), *The Dynamic Behavior of Liquids in Moving
Containers* (NASA SP-106, 1966) for slosh. Both are **[confirm]**: they are from memory and not yet in
`docs/report_references.md`.

---

## 2. Proposed method

All of it is pitch plane, small perturbation about the nominal trajectory (frozen-coefficient at chosen times, except
the gust time sweep). The yaw plane is identical by axisymmetry, and roll is treated separately (§2.6).

### 2.1 Tier A: static authority (extends `kairos.trim`; no new physics)

Moment balance about the CG, as in `trim.gimbal_required_deg`:
T·L·sin δ = T·e + q·S·[C_N,nose(α)(x_cg − x_cp) + C_N,body(α)(x_cg − x_body)] + T·L·sin δ_mis.

- Flight states: `results/newbasis_2026-12-10/maxqalpha_history.csv` / `kairos.maxqalpha` (q, α, Mach, mass, thrust
  vs time in the 95 % head/tail wind + gust, throttled vehicle) and the engine-out boundary runs
  (`results/AE443_EngineOut_sweep_q300.csv` and the boundary CSVs).
- **Gimbal budget table** (one row per case, columns: aero trim, engine-out offset, thrust misalignment, CG/C_N
  uncertainty, total, limit 5.8°, margin). The contributions are added linearly (worst case). An RSS column is shown
  for comparison only.
- Cases: nominal no wind; 95 % headwind + gust (347 kPa·deg peak); 95 % tailwind + gust; 99 % headwind (sensitivity);
  pitch-over onset (existing); engine-out at the q·α-300 boundary (≈ T+33.7 s Apr 26, 5.0° of 5.8° per CLAUDE.md);
  **engine-out + 95 % design wind at max-q·α** (double event; whether it is a design case is Q5). Status §3.5 estimated
  ≈ 4.6° + misalignment ≈ 4.9° there *(hand est., not run)*.
- Sensitivities: C_N ±30 %, CG ±1 m and ±2 m, pivot ±1 m.

### 2.2 Tier B: rigid-body short period

Linear pitch-plane model about the CG (body attitude θ, drift neglected or included as a third state: Q6):

I·θ̈ = M_α·α + M_δ·δ, with α = θ − γ_air + α_w

- M_α = q·S·C_Nα,eff·(x_cg − x_cp,eff) (> 0 = destabilising). C_Nα,eff is the local slope of the repo C_N model at
  the trim α (2 + 26|α| per rad). At α = 0 the body term contributes no slope, so the linear static margin equals the
  cone-only value; at the 8.4° design-wind α the body term matters.
- M_δ = T_gimbaled·(x_pivot − x_cg)·cos δ₀.
- Outputs vs time on the nominal and design-wind trajectories:
  - static margin [cal] (cone-only for comparison with the CDR file, and with body term at trim α);
  - aerodynamic divergence rate λ = √(M_α/I) and **time-to-double** t₂ = ln 2/λ;
  - **control ratio** C_δ/C_α = M_δ/M_α (gimbal deflection per unit α to hold attitude);
  - "aero-to-control" ratio μ_α/μ_c.
- **Attitude loop:** δ = K_p·θ_err + K_d·θ̇ (PD; an integral term is optional). The actuator is first-order with
  bandwidth ω_a, rate limit and position limit 5.8°, and the computer adds a sample delay T_s/2 (ZOH). Gains are
  scheduled so the closed loop has ω_n ≈ k·λ (k ASSUMED, e.g. 2–3) and ζ ≈ 0.7, capped so that ω_n stays well below
  the first bending mode (§2.4).
- **Margins** at liftoff (T+0), pitch-over end, max-q, max-q·α (design wind), MECO−, and stage 2 at ignition and near
  TMI cutoff (M_α = 0, Archimedes only). The plant is open-loop unstable during ascent, so the loop is conditionally
  stable. The report should give both the **low-frequency (aero) gain margin** (gain reduction to instability) and the
  **high-frequency gain margin and the phase margin**. Targets 6 dB / 30° are ASSUMED (typical practice; cite: Q3).
- **Disturbance response:** time-domain run through the design-wind α history plus the 9 m/s 1−cos gust
  (`kairos.wind`; gust shape per NASA/TM-2008-215633 §2.3.7.1). Outputs: peak attitude error vs ±2°, peak δ, peak δ̇
  (reported as a *required* rate for propulsion, not compared with an invented capability), and the peak lateral
  acceleration at the payload station vs the 2.0 g App. A3 limit (a rigid-body share only).
- **Time-to-double, hand est.:** at max q (35 kPa, CG ≈ 37 m, x_cp 3.06 m) M_α ≈ 3.8×10⁷ N·m/rad. A rough
  I_yy ≈ m·L²/12 ≈ 1×10⁸ kg·m² gives λ ≈ 0.6 rad/s and t₂ ≈ 1 s. M_δ ≈ 7.0 MN × 22 m ≈ 1.6×10⁸ N·m/rad gives
  C_δ/C_α ≈ 4. These are only to show the problem is ordinary (Saturn-class unstable boosters): to be replaced by code.

### 2.3 Tier C-1: propellant slosh (derivable from repo inputs)

- **Model:** first lateral mode of each of the four tanks as an equivalent pendulum (or spring-mass), per Abramson /
  NASA SP-106 for an upright circular cylinder **[confirm formulas]**:
  - frequency ω₁² = (a_x/R)·ξ₁·tanh(ξ₁·h/R), with ξ₁ = 1.841, a_x = thrust acceleration along the axis;
  - sloshing mass m₁/m_L = (2R/h)·tanh(ξ₁·h/R) / (ξ₁(ξ₁² − 1));
  - pendulum length L₁ = g_eff/ω₁², hinge station from the SP-106 h₁ relation.
  - The dome bottom and the common bulkhead are replaced by a flat-bottom cylinder of equal liquid volume (ASSUMED).
    Equivalent depth h from `kairos.geometry.tables()` / `kairos.tanks.history` (liquid height vs time, both stages).
- Outputs vs time (stage 1 burn; stage 2 burn and TMI): f_slosh per tank, m₁ (fraction of liquid), hinge station
  relative to the CG.
- **Screening:** compare f_slosh with the attitude-loop crossover. Rule (ASSUMED): if a slosh mode sits within
  ≈ 0.5–2× crossover and the pendulum hinge is forward of the CG, it is a phase-stabilisation case and needs baffles
  or a notch. Then add the pendulum states to the Tier B loop and give the slosh-mode margins. Baffle damping is not
  sized here; only the required damping ratio ζ_s for stability is output (requirement to structures/propulsion).
- *(hand est.)*: S1 LOX (R 2.25 m, deep fill) ≈ 0.55 Hz at liftoff (1.5 g), rising to ≈ 1 Hz near MECO (5.5 g). That
  is within a factor 2–4 of a 0.3 Hz bandwidth (structures' frequency reference), so slosh coupling is plausible and
  must be checked, not dismissed.

### 2.4 Tier C-2: structural bending (needs structures data; placeholder until then)

- **What exists (SOURCED):** `MaxQ_Alpha_Limit_Assumptions.md` (structures, 2026-12-10, repo root, gitignored; source
  `LV_MaxQ_Modal_QuickLook.m`) gives a **1.9 Hz first bending mode** (§4, quick-look, free-free beam, 55.7 m CAD
  stations, single state t = 62 s) and a **0.3 Hz "control bandwidth (frequency reference only)"** placeholder (§7). It
  also gives a payload-adapter stiffness of 100 Hz lateral / 125 Hz axial. No mode shapes, slopes, generalised masses
  or damping are in `data/inputs/`.
- **Data request to structures** (for each of the first 2–3 lateral bending modes, at liftoff, max-q, max-q·α, MECO−
  and stage-2 ignition, or as a function of stage-1 propellant used):
  1. natural frequency f_i [Hz];
  2. mode shape φ_i(x) normalised to a stated generalised mass M_i [kg] (or the table φ_i, φ'_i at stations);
  3. mode **slope** φ'_i at the IMU / rate-gyro station(s) (attitude and rate sensing) and deflection plus slope at the
     **gimbal pivot** (TVC excitation and tail-wags-dog);
  4. modal damping ζ_i (or "use 0.5 %");
  5. the stations they assume for the IMU and the pivot, and the 55.7 m vs 62.57 m stack question (§6 disagreement 1).
- **Placeholder until then (ASSUMED, labelled as such on every plot):** uniform free-free beam of the 62.57 m stack, with
  first-mode shape from the classical free-free solution (β₁L = 4.730). EI is calibrated so that f₁ = 1.9 Hz at the
  structures' state (t = 62 s), then scaled as f₁ ∝ √(EI/(m'L⁴)) with the current mass per length (EI held
  constant). Damping 0.5 % (ASSUMED). IMU in the stage-2 forward skirt / avionics bay at the fairing base (ASSUMED
  station from `kairos.geometry`).
- **Screening outputs:** frequency separation of the rigid-body crossover from f₁ (target ratio ≥ 5, ASSUMED). Sign of
  φ'(IMU)·φ(pivot) (phase- vs gain-stabilisation). Gain-stabilisation attenuation needed at f₁ with a 2nd-order
  low-pass or notch, and the phase that filter costs at crossover. The Tier B margins are then recomputed with the
  filter and the placeholder mode.
- **GNC-013 proposal (ASSUMED rule, cite pending):** the sample rate must be at least ≈ 10–20 × the highest mode that
  must be gain-stabilised or filtered (here f₁ ≈ 1.9 Hz → ≥ 20–40 Hz), with the ZOH delay costing < ≈ 5° of phase at
  crossover. **Proposed requirement value: ≥ 50 Hz for the attitude/rate loop** (guidance outer loop may run slower,
  e.g. 1–10 Hz). The phase cost and margins will be computed for 25 / 50 / 100 Hz so the number is DERIVED, not just
  quoted. Reinstating GNC-013 is Adi's call (Q2).

### 2.5 Stage 2 (vacuum)

M_α = 0 after fairing jettison, so the plant is a double integrator: margins depend only on actuator and delay. Static
trim covers CG offset and thrust misalignment only: δ = asin(e/L₂). Archimedes gimbal 8° from the CDR config
(SOURCED `effective_config.json`; possibly copied from the Merlin Vac entry, `docs/geometry_cdr_2026-12-09.md` §5).
Slosh matters more here (single engine, high fill at ignition, 6 g at TMI cutoff). Stage-2 roll control needs RCS
(single engine): out of scope, owned by propulsion.

### 2.6 Roll, coast attitude, IMU (scope notes; GNC-003, -006, -010)

- **GNC-003 roll program:** only a feasibility statement is proposed. Roll inertia I_xx comes from the same mass model
  (DERIVED). Roll authority comes from differential gimbal of 3 engines on r = 1.166 m. The roll angle is pad heading →
  41.2° inertial azimuth, done before T+10 s (pitch-over start). The LC-48 pad heading is unknown (missing input), and
  the roll rate is ASSUMED. Output: the required roll rate and differential gimbal. Optional (Q7).
- **GNC-006 coast attitude (RCS):** out of scope for this analysis. Needed from propulsion: RCS thrust, moment arms,
  impulse budget. A gravity-gradient disturbance estimate could be added later from I_yy of the stage-2 stack (DERIVED).
- **GNC-010 IMU:** nothing to compute. It enters only as the sensor station (bending slope, §2.4) and the sensor
  model. A rigid-body attitude sensor with no noise or bias is ASSUMED.

### 2.7 Explicitly out

Coupled 6-DOF simulation; load-relief control laws; nonlinear aero vs Mach (no aero data will come, D5); POGO; engine
inertia/tail-wags-dog beyond the pivot-slope screening; plume/base effects; detailed baffle design; navigation errors;
stage-2 engine-out; crosswind (out-of-plane) combined with in-plane wind beyond a stated RSS remark.

---

## 3. Assumptions (numbered)

| # | Assumption | Tag | Source / note |
|---|---|---|---|
| 1 | Vehicle: 12-10 budget masses, `baseline_vehicle()` (effects booked), throttle to 35 kPa, Apr 6 nominal (Apr 26/28 for engine-out / worst day) | SOURCED | CLAUDE.md baseline table |
| 2 | Geometry: CDR final run 62.57 m stack, d 4.5 m, S_ref 15.90 m² | SOURCED | `kairos.geometry`, `data/inputs/CDR_geometry_2026-12-10/` |
| 3 | CG vs stage-1 propellant used: `geometry.cg_curve()` (37.49 → 22.02 m from nose, run 2026-12-11), settled liquid, no ullage/autogenous gas in the CG | DERIVED (G6 in `docs/assumptions_open_2026-12-09.md`) | dry masses at mid-body (CDR allocation, not CAD; G2) |
| 4 | Gimbal pivot at the top of the 3.1 m S1 engine section = **59.47 m** from nose on the 12-10 stack | ASSUMED (G1) | docs still say 61.10 m (64.20 m stack): stale text, see §6 |
| 5 | C_N = 2α (nose, at cone CP 3.057 m) + 13α\|α\| (body crossflow at mid-cylinder), Mach-independent, ±30 % | ASSUMED / SOURCED as model (`kairos.aero`, Allen–Perkins; CP from `stability_results.json`) | D5: no aero data will come |
| 6 | C_Nα,eff = local slope at the trim α | ASSUMED | method choice |
| 7 | Stage-1 thrust 7.357 MN (3 engines), throttle schedule from the trajectory; engine-out: thrust ×2/3, offset r/2 = 0.583 m | SOURCED (CLAUDE.md) / DERIVED (`trim`) | surviving-engine throttle-up unknown (status §3.10) |
| 8 | Gimbal limit 5.8° (S1), engine capability 15°; S2 8° | SOURCED (CLAUDE.md; `effective_config.json`) | 15° is a "published figure" [confirm]; S2 8° may be a copy |
| 9 | Thrust misalignment 0.25° | ASSUMED | status §3.5 proposal; ask propulsion |
| 10 | Gimbal margin kept: 20 % (≤ 4.64°) | ASSUMED | status §3.5 proposal; Q5 |
| 11 | Design wind: 95 % KSC envelope + 9 m/s gust, in-plane, NASA/TM-2008-215633 | SOURCED (`kairos.wind`) | open-loop throttle in wind (q to 41.9 kPa) |
| 12 | Pitch inertia I_yy(t) from point masses at the CDR stations + liquid as rigid slugs (parallel-axis only, no own-axis inertia of liquid) + shells as uniform thin cylinders | DERIVED / ASSUMED (liquid treatment) | no inertia anywhere in the repo or `data/inputs/` |
| 13 | Actuator: first-order, bandwidth ω_a (proposed 2·π·5 rad/s), no backlash; rate limit **not assumed**: required rate is an output | ASSUMED | no TVC data; ask propulsion |
| 14 | Control law PD (+ optional I), gains scheduled on frozen coefficients; ζ 0.7, ω_n = k·λ | ASSUMED | method choice |
| 15 | Margin targets 6 dB gain, 30° phase (rigid body); bending separation ≥ 5× crossover | ASSUMED | typical practice, cite pending (Q3) |
| 16 | Sample rates studied 25 / 50 / 100 Hz; ZOH delay T_s/2 | ASSUMED | for GNC-013 |
| 17 | Slosh: flat-bottom cylinder equivalent, first mode only, SP-106 pendulum, axial acceleration = thrust accel | ASSUMED (geometry simplification) / SOURCED formula [confirm] | fill from `kairos.tanks.history` |
| 18 | Bending: uniform free-free beam scaled to 1.9 Hz at t = 62 s, ζ 0.5 %, IMU at the fairing base | ASSUMED (placeholder) | 1.9 Hz SOURCED: `MaxQ_Alpha_Limit_Assumptions.md` |
| 19 | Attitude-error criterion ±2° (ascent) | ASSUMED (example in Tiers sheet only) | Q4 |
| 20 | Pitch plane only; yaw by symmetry; no crosswind | ASSUMED | |
| 21 | Rigid-body lateral acceleration at the payload compared with App. A3 2.0 g (rigid share only) | SOURCED limit (RFP App. A3 via CLAUDE.md) / DERIVED value | flex adds |
| 22 | Results bound only: no change to vehicle mass or geometry from this analysis | SOURCED (memory: structures = bounds only) | |

---

## 4. Inputs: available vs missing

| Input | Status | Where / who |
|---|---|---|
| Mass, thrust, throttle, q, α, Mach vs time (nominal, wind, engine-out) | **Have** | `kairos.flight`, `kairos.maxqalpha`, `results/newbasis_2026-12-10/` |
| CG vs time | **Have** | `geometry.cg_curve`, `cg_stage1_burn` (stage 1 only: stage-2 CG history needs a small extension) |
| CP, C_N(α) | Have (generic, ±30 %) | `kairos.aero`, `trim`; no Mach dependence; no aero data coming (D5) |
| C_N_α and CP **vs Mach** | **Missing** | aero (won't come): sensitivity ±30 % instead |
| Pitch / roll moment of inertia | **Missing → derive** | from `geometry` stations + `mass_property_components.csv` (new function) |
| Gimbal pivot station | Missing (assumed 59.47 m) | propulsion / layout |
| Gimbal rate, actuator bandwidth, thrust misalignment | **Missing** | propulsion (TVC); report required rate instead |
| Engine gimbal inertia (tail-wags-dog) | Missing | propulsion: out of scope |
| Tank liquid heights vs time | **Have** | `kairos.tanks.history`, `geometry.tables()` |
| Baffle damping | Missing | output a required ζ_s instead |
| Bending frequencies vs time, mode shapes, slopes at IMU/pivot, generalised mass, damping | **Missing** (only 1.9 Hz at one state) | structures (§2.4 list) |
| IMU / rate-gyro stations | Missing | avionics |
| LC-48 pad heading, roll rate | Missing | ground ops / GNC choice |
| RCS thrust and arms (coast) | Missing | propulsion |
| GNC/controls lecture | Missing | course: Q3 |
| RFP PDF | Missing from `docs/rfp/` | Adi |

---

## 5. Proposed repo layout (conventions: physics in `src/kairos`, thin notebook, `results/` from code, pytest)

- `src/kairos/geometry.py`: add `pitch_inertia(veh, f)` (and `roll_inertia`) using the existing station model;
  stage-2 CG/inertia history for the stage-2 burn.
- `src/kairos/stability.py` (new). It reuses `trim.aero_moment` / `trim.gimbal_required_deg` and does not duplicate
  them:
  - `m_alpha`, `m_delta`, `static_margin_cal`, `time_to_double`, `control_ratio`;
  - `gimbal_budget(case)` → per-component table (Tier A);
  - `pd_gains(lam, m_delta, I, ...)`, `open_loop(...)` / `margins(...)` (frequency response with actuator, delay,
    optional slosh and bending states), `gust_response(...)` (scipy `solve_ivp` / `lsim`).
- `src/kairos/slosh.py` (new): SP-106 pendulum parameters from tank radius, fill height and axial acceleration.
- `src/kairos/bending.py` (new, placeholder): free-free uniform-beam mode, scaled frequency, slopes at stations. Its
  docstring states ASSUMED in its first line. Structures' data replaces it by table (same interface).
- `scripts/stability.py` → `results/AE443_Stability_history.csv` (t, q, Mach, m, x_cg, I_yy, M_α, M_δ, SM, t₂, C_δ/C_α,
  δ_trim, f_slosh per tank, f₁), `results/AE443_Stability_gimbal_budget.csv` (Tier A), `results/AE443_Stability_margins.csv`
  (GM/PM per time and sample rate), `results/AE443_Stability_gust.csv`. Add it to `scripts/run_all.py`.
- `notebooks/AE443_Stability.ipynb` (thin: load results, plots, reading). AE443_GimbalTrim §7 gaps 4–5 point to it.
  Alternatively, extend AE443_GimbalTrim (Q8).
- `tests/test_stability.py`, `tests/test_slosh.py`, `tests/test_bending.py`:
  - inertia of a uniform rod = mL²/12 and the parallel-axis point-mass case; total mass and first moment of the
    inertia model match `cg_curve`;
  - M_α = 0 when x_cg = x_cp; time-to-double for a hand case;
  - Tier A budget at zero wind, zero offset, zero misalignment = 0°; inverse consistency with `trim.qalpha_allowable`;
  - closed-loop roots of the PD loop match the analytic characteristic equation I s² + M_δK_d s + (M_δK_p − M_α) = 0;
  - double-integrator phase margin for a hand case;
  - slosh frequency vs an SP-106 worked value; m₁/m_L → limit for deep fill;
  - free-free beam β₁L = 4.730 and its slope at the ends;
  - golden test untouched (no trajectory change).
- Run `pytest` after each `src/` change and report the results.

---

## 6. Teammates' `stability_results.json` vs repo (checked 2026-12-11 by running `geometry.cg_curve()`; no files written)

| # | Item | CDR run (teammates) | Repo / other | Note |
|---|---|---|---|---|
| 1 | Stack length | 62.566 m | Structures' beam/CAD: **55.7 m** | Structures' trim, modes and loads are on a different stack: ask which is final (already open in the max-qα doc §7) |
| 2 | CG at S1 ignition | 37.497 m from nose | 37.493 m | agree (mass 474,397 vs 474,348 kg) |
| 3 | CG at S1 burnout | 22.163 m | **22.021 m** | 0.14 m; the CDR carries autogenous/ullage gas in the CG, our model does not (G6) |
| 4 | CP / C_N | cone only, C_Nα 2/rad, CP 3.057 m, "no body crossflow" | `trim`: + 13α\|α\| crossflow at 33.58 m; structures: Barrowman + η 0.6 · C_dc 1.2 crossflow | Linear static margin identical (−7.65 → −4.2 cal), but the body term changes trim at α ≈ 8°. Structures' crossflow ≈ 12 α² on S_ref *(hand est.)* vs our 13: consistent |
| 5 | Static margin | −7.65 (ign.) → −4.25 cal (burnout), "passively unstable" | same with cone CP | Expected for a finless vehicle; it is not a controllability verdict (their own caveat) |
| 6 | Stage-2 stack static margin −3.5 → −2.7 cal | "hypothetical stage-2 atmospheric response" | n/a | Meaningless in vacuum: do not report |
| 7 | Gimbal trim at q·α 200–228 | structures: ≈ 1.1–1.2° | `trim`: 919 kPa·deg trimmable at 5.8° → ≈ 1.3° at 200 *(linear, hand est.)* | consistent given different stacks |
| 8 | Pivot station | not given | code 59.47 m; `docs/status_2026-12-10.md` §3.5, `docs/assumptions_open_2026-12-09.md` G1, `kairos/trim.py` docstring say **61.10 m** | stale text (from the 64.20 m stack); the docstring also says x_body 34.39 (code 33.58) |
| 9 | CG range in CLAUDE.md snapshot | — | "38.19 → 21.77 m" | 12-09 basis, stale; today's 37.49 → 22.02 |
| 10 | S2 gimbal 8° | CDR config | — | equals the Merlin Vac entry: possibly copied (open) |

---

## 7. Open questions for Adi

1. **Scope:** does the report template (margins, slosh, bending) override D5 ("static authority only, time-limited")?
   Proposed: Tier A + B fully, Tier C as screening.
2. **GNC-013:** you removed it 2026-12-11 for lack of bending data. Structures' quick-look has 1.9 Hz. Reinstate it with
   a DERIVED value (proposal ≥ 50 Hz) flagged as resting on a pre-FEA mode, or keep it removed?
3. **Citation for the control method:** is there an AE442/443 controls/TVC lecture? If not, are Greensite (NASA CR-820)
   and NASA SP-106 acceptable (I still have to confirm them)? Also, the margin targets (6 dB / 30°) need a source you
   accept.
4. **±2° attitude error:** adopt as a requirement or treat as an example only? It conflicts with load relief, which we
   don't model.
5. **Gimbal budget policy:** misalignment 0.25°, 20 % kept margin, linear sum. And is **engine-out + 95 % design wind**
   a design case (≈ 4.9° *(hand est.)*, at the 4.64° kept-margin line)?
6. Include drift (lateral velocity) as a third state in the Tier B model, or attitude-only short period?
7. Roll program (GNC-003): include a feasibility check, or leave it to the pad heading answer?
8. New `AE443_Stability` notebook, or extend `AE443_GimbalTrim`?
9. Which stack do we freeze for this: CDR 62.57 m (our geometry baseline) or structures' 55.7 m (their modes)? Mixing
   them makes the bending placeholder inconsistent.
10. Send the §2.4 modal-data list and the TVC questions (rate, bandwidth, misalignment, pivot) to structures/propulsion
    now, as a team-request doc in `docs/team_requests_*`?
