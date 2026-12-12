# Stability and controllability, rigid body (Tier A + Tier B) — 2026-12-11

**Scope (Adi 2026-12-11):** Tier A = static gimbal authority against the 5.8° stage-1 limit (D5, GNC-008).
Tier B = linearised rigid-body pitch-plane loop with stability margins. **Slosh and structural bending are excluded**
(deferred, possibly beyond class scope; see §6). GNC-013 stays removed.

**Code:** `src/kairos/stability.py` (physics; reuses `kairos.trim`, `kairos.geometry`, `kairos.maxqalpha`,
`kairos.wind`), `scripts/stability_run.py` (run in 20 s), `tests/test_stability.py` (15 tests).
**Outputs:** `results/AE443_Stability_*.csv/.json`, `notebooks/figs/fig_stability_{1..4}_*.png`.
Every number below is copied from those outputs (run 2026-12-11 on the 12-10 baseline). Re-run the script before
quoting them.

Tags: **SOURCED** (file or citation), **DERIVED** (computed from sourced inputs), **ASSUMED** (my choice; needs
Adi's or a team's agreement).

---

## 1. Answers

| Question | Answer |
|---|---|
| 3 engines, 95 % design wind + gust, inside 5.8°? | **Yes.** 3.28° incl. 0.25° misalignment (headwind, T+47 s), **margin 2.52°** (43 %). Tailwind 2.98°. 99 % headwind 3.86°. Worst sensitivity: C_N +30 % gives 4.19°. |
| Engine-out (headline steering q·α ≤ 300, α ≤ 20°), no wind | Fits: worst 5.37° (May 23, failure T+20 s, at T+55 s), **margin 0.43°**. Apr 26 runs 5.09–5.21°. Not robust: C_N +30 % or CG 2 m aft gives 6.46° (exceeds). |
| **Engine-out in the 95 % design wind** | **Depends on the steering law, and the plan's hand estimate (≈ 4.9°) was low.** (a) Engine fails at the design-wind max-q·α instant (frozen state, 2 engines, offset r/2): **5.45°, margin 0.35°**. (b) Steered engine-out run with the wind added, if the steering's q·α / α limiter acts on the **air-relative** α (wind included): **5.55°, margin 0.25°** (tightest trimmable case). (c) If the post-failure pitch program is open loop and the wind simply adds to its α: **9.94° (q·α 633)**, **not trimmable**. |
| Tightest point | Engine-out + 95 % headwind, limiter on air-relative α, May 23 failure T+20 s, at T+38 s (q·α 300, α 20°): 5.55° of 5.8°. Engine-out cases sit at about 5.1–5.6° from T+35 to T+120 s. They are bounded by the q·α 300 / α 20° limits, not by max q. |
| Aerodynamic stability | Unstable all through stage 1 (finless; CP at the nose cone). Static margin −7.65 cal at liftoff → −7.52 at max q → −4.3 at MECO (cone-only CP). With the body term at the design-wind α 8.4°: −3.09 cal. |
| Time-to-double at max q | **0.94 s** (T+57.6 s, μ_α 0.54 s⁻², I_yy 69.9×10⁶ kg·m²). Shortest over the flight: 0.94 s at T+57 s. At max q·α in the design wind: 0.80 s. |
| Control vs aero authority (μ_δ/μ_α) | Max q 4.2, max q·α 2.7, engine-out at its max q·α 4.1. T+30 s 7.5. T+120 s 114. |
| PD margins at max q (5 Hz actuator, 20 ms delay, ASSUMED) | **PM 52.3°, GM −20.0 dB (low-frequency, aero) / +24.4 dB (high-frequency)**, crossover 0.53 Hz. Max q·α: PM 50.5°, GM −20.0 / +22.8 dB. Over the whole stage-1 flight: PM ≥ 52.3°, high-frequency GM ≥ 24.4 dB. |
| Margin robustness | Lowest at max q·α: actuator 2 Hz + delay 50 ms → PM 33.7°, GM +13.6 dB. Delay 100 ms → PM 32.6°, GM +9.6 dB. All still above the ASSUMED 30° / 6 dB targets. |
| Design wind response (95 % headwind + 9 m/s gust, gain-scheduled PD, rigid body) | Peak attitude error **1.21°** (within the ±2° EXAMPLE). Peak gimbal 3.33° (+0.25° misalignment = 3.58°). Peak gimbal rate 1.27 °/s. Note: the attitude error raises α, so **q·α reaches 396 kPa·deg** vs 347 in the point-mass study (§5). |
| Pivot station | The code uses **59.466 m from the nose** (`trim.X_PIVOT_M = STACK_M − 3.1`, 62.566 m CDR stack). The 61.10 m in the `trim.py` docstring, `docs/status_2026-12-10.md` §3.5 and `docs/assumptions_open_2026-12-09.md` G1 is from the 64.20 m stack (12-09 run). Only the `trim.py` docstring was corrected (it also said x_body 34.39 m; code 33.58 m). No code or number changed; the two docs are still stale. |

---

## 2. Assumptions

| # | Assumption | Tag | Note / sensitivity |
|---|---|---|---|
| 1 | Vehicle `baseline_vehicle()` (12-10 budget, effects booked), `Mission()` (Apr 6, 35 kPa throttle, finite pitch-over 1.1789 °/s) | SOURCED | CLAUDE.md baseline |
| 2 | Geometry: CDR final run, 62.566 m stack, d 4.5 m, S_ref 15.90 m² | SOURCED | `kairos.geometry` |
| 3 | CG: `kairos.geometry` station model (dry masses at mid-body, settled liquid, no ullage gas) | DERIVED | 37.49 → 22.02 m |
| 4 | Stage-1 gimbal pivot 59.466 m from the nose (top of the 3.1 m engine section) | ASSUMED (as `kairos.trim`) | pivot ±1 m: ±0.1–0.25° on the budgets |
| 5 | Stage-2 pivot 24.904 m from the nose (top of the 4.5 m S2 engine section) | ASSUMED | same convention as stage 1 |
| 6 | C_N = 2α (cone CP 3.057 m) + 13α\|α\| (body crossflow at 33.58 m), Mach-independent; no aero data will come (D5) | SOURCED as a model (`kairos.aero`) / ASSUMED values | ±30 % on the budgets; CP is cone-only for the linear term (no Mach or body-lift dependence) |
| 7 | Gimbal limit 5.8° (stage 1), 8° (stage 2) | SOURCED (CLAUDE.md; CDR `effective_config.json`) | S2 8° may be copied from Merlin Vac |
| 8 | Thrust misalignment **0.25°**, added linearly | ASSUMED | no source found in `docs/`; ask propulsion |
| 9 | Engine-out: thrust 2/3, centroid offset r/2 = 0.583 m, flown thrust (`stage1.thrust_history`) | SOURCED / DERIVED (`kairos.trim`) | surviving-engine throttle-up unknown |
| 10 | Design wind: NASA/TM-2008-215633 KSC envelope (Table 2-72), 95 %, + 9 m/s gust at every altitude (envelope convention) | SOURCED (`kairos.wind`) | 99 % row as sensitivity |
| 11 | 3-engine wind cases re-flown with `maxqalpha.fly_wind` (open-loop attitude and throttle). Engine-out + wind: the wind is **superposed** on the windless steered run (air velocity recomputed, trajectory not re-flown; `stability.wind_superpose`) | DERIVED / ASSUMED | superposition gives 356.5 vs 347.1 kPa·deg flown on the 3-engine case (+2.7 %, conservative) |
| 12 | Engine-out + wind, case (b): the steering's q·α ≤ 300 / α ≤ 20° limiter acts on the air-relative α after the failure | ASSUMED | the trajectory (performance) cost of flying lower α in the wind is **not** computed |
| 13 | Pitch inertia I_yy: dry stages as thin-walled cylinders over their body length (at the CDR mid-body station); payload a point; PAF a ring; fairing a thin cylinder; liquid a rigid slug (exact domed-tank column, thin-disc slices) | DERIVED / ASSUMED | 75.1×10⁶ kg·m² at liftoff, 69.9 at max q, 15.6 at MECO; S2 1.54 (ignition) → 0.60 (TMI cutoff). A rigid slug overstates the effective liquid inertia (slosh excluded). ±30 % sensitivity |
| 14 | Pitch plane only, attitude-only short period: no drift (lateral translation), no aerodynamic damping M_q, no gimbal (tail-wags-dog) inertia | ASSUMED | drift would turn part of the attitude error into lateral velocity |
| 15 | Control law PD on attitude and rate, **gains rescheduled on the no-wind plant** at each point: ω_n = max(3·λ, 2π·0.25 rad/s), ζ = 0.7 (λ = √μ_α). This rule makes the low-frequency GM exactly 20 log10(1 + 9) = 20 dB wherever 3λ governs | ASSUMED design rule | gains from this rule, then margins on the full loop |
| 16 | Gimbal actuator first order, **5 Hz** bandwidth (range 2–10 Hz); no rate or position limit in the loop (peaks reported as requirements) | ASSUMED | no TVC data |
| 17 | Flight-computer delay **20 ms** (computation + half a sample; range 10–100 ms) | ASSUMED | |
| 18 | Margin targets 6 dB gain, 30° phase | ASSUMED (typical practice; no source in `docs/`) | |
| 19 | ±2° attitude error | **EXAMPLE only** (requirements sheet, Tiers tab: "E.g. (GNC) … within ±2 degrees during ascent"), not a requirement | |
| 20 | Wind response: time-varying coefficients along the 95 % headwind run, nonlinear aero moment (as `trim.aero_moment`), 9 m/s 1−cos quasi-square gust (30 m edges, widths 60/120/300 m) centred on the max-q·α altitude | SOURCED shape (NASA/TM-2008-215633 §2.3.7.1) / ASSUMED placement | worst width reported (300 m) |
| 21 | Results bound only: no change to vehicle mass, geometry or limits from this analysis | SOURCED (Adi 2026-12-10) | |

---

## 3. Tier A: gimbal budget (`results/AE443_Stability_gimbal_budget.csv`, `_sens.csv`, `_engineout_runs.csv`)

Total = trim (`kairos.trim.gimbal_required_deg`: aero + engine-out offset combined) + 0.25° misalignment. The table
shows each case at its peak.

| Case | T+ [s] | q·α [kPa·deg] | α [°] | aero [°] | offset [°] | **total [°]** | **margin to 5.8° [°]** |
|---|---|---|---|---|---|---|---|
| Nominal, no wind (pitch-over) | 17.8 | 29 | −4.0 | 0.20 | 0 | 0.45 | 5.35 |
| 95 % headwind + gust | 47.2 | 337 | 8.4 | 3.03 | 0 | **3.28** | **2.52** |
| 95 % tailwind + gust | 46.4 | 299 | −9.5 | 2.73 | 0 | 2.98 | 2.82 |
| 99 % headwind + gust | 47.9 | 399 | 9.7 | 3.61 | 0 | 3.86 | 1.94 |
| Engine fails at design-wind max q·α (frozen, 2 engines) | 54.8 | 347 | 8.4 | 3.71 | 1.48 | **5.45** | **0.35** |
| Engine out May 23 T+20, no wind (worst of 11 runs) | 55.2 | 300 | 17.8 | 3.62 | 1.50 | 5.37 | 0.43 |
| same + 95 % headwind + gust, limiter on air-relative α | 37.9 | 300 | 20.0 | 3.78 | 1.51 | **5.55** | **0.25** |
| same + 95 % headwind + gust, open-loop program | 61.7 | 633 | 26.3 | 8.18 | 1.49 | 9.94 | −4.14 |

The peak gimbal is not at the peak q·α: the CG moves forward as propellant burns, so the gimbal arm grows faster than
the aero arm (3-engine headwind peak at T+47 s, peak q·α at T+55 s).

Sensitivities, total at peak [°] (gains not involved):

| Case | base | C_N +30 % | C_N −30 % | CG 2 m aft | CG 2 m fwd | pivot 1 m fwd | pivot 1 m aft |
|---|---|---|---|---|---|---|---|
| 95 % headwind + gust | 3.28 | 4.19 | 2.37 | 3.93 | 2.74 | 3.42 | 3.15 |
| 99 % headwind + gust | 3.86 | 4.95 | 2.78 | 4.66 | 3.20 | 4.03 | 3.71 |
| Engine out at design-wind max q·α (frozen) | 5.45 | **6.57** | 4.34 | **6.39** | 4.67 | 5.70 | 5.23 |
| Engine out, no wind (worst) | 5.37 | **6.46** | 4.28 | **6.46** | 4.46 | 5.61 | 5.15 |
| Engine out + wind, limiter | 5.55 | **6.69** | 4.41 | **6.71** | 4.58 | **5.80** | 5.32 |

Reading:
- **3 engines:** comfortable, even in the 99 % wind with C_N +30 %. The design-wind case uses 57 % of the limit.
- **Engine out:** the headline q·α ≤ 300 limit uses most of the gimbal on its own (5.1–5.4°). The two-engine thrust
  offset alone takes 1.5°. A ±30 % aero uncertainty or a 2 m CG error is enough to exceed 5.8°. The 2026-12-10 choice
  of q·α 300 ("400 needed 6.0–6.3°") therefore has about 0.4° of gimbal margin, and **none** under the standard
  sensitivities.
- **Engine out in the design wind** is trimmable only if the steering limits the total (air-relative) α. That needs
  α (or q·α) estimation in flight, which is not in the trajectory model. It also changes the post-failure trajectory,
  and that performance cost is not computed. With an open-loop post-failure program, the vehicle cannot trim the
  design wind (9.9°). This is a double event (engine failure plus 95 % wind). **Whether it is a design case is Adi's
  call (plan Q5).**
- The plan's hand estimate (4.6° + 0.25° ≈ 4.9°, "rough linear") is corrected to **5.45°** for the frozen-state case.
  The code result breaks down as 3.71° aero at 2/3 thrust (q 41.4 kPa, α 8.4° incl. gust, body term on), plus 1.48°
  thrust offset, plus 0.25° misalignment.

Pitch-over onset gimbal: unchanged from `scripts/pitchover_study.py` (1.09° on CDR geometry; not rerun here).

---

## 4. Tier B: rigid-body loop (`results/AE443_Stability_points.csv`, `_history.csv`, `_margin_sens.csv`)

Model (`kairos.stability`): I θ̈ = M_α (θ + α_w) + M_δ δ, with M_α = q S [2 (x_cg − x_cp) + 26|α| (x_cg − x_body)] (local
slope at the trim α) and M_δ = T (x_pivot − x_cg). The controller is δ = −(K_p θ + K_d θ̇), passed through a
first-order actuator and a pure delay. Margins come from the analytic frequency response. Closed-loop stability at
nominal gain is checked with a 2nd-order Padé delay.

| Point | T+ [s] | q [kPa] | α trim [°] | x_cg [m] | I_yy [10⁶ kg·m²] | SM cone / eff. [cal] | μ_α [s⁻²] | μ_δ [s⁻²] | μ_δ/μ_α | t₂ [s] | f_c [Hz] | PM [°] | GM low / high [dB] |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Liftoff | 0.1 | 0 | 0 | 37.49 | 75.1 | −7.65 | 0.000 | 2.15 | — | — | 0.39 | 57.9 | — / 27.5 |
| T+30 s | 30 | 19.9 | 0 | 37.39 | 72.5 | −7.63 | 0.299 | 2.24 | 7.5 | 1.27 | 0.39 | 54.9 | 20.0 / 27.1 |
| **Max q (no wind)** | 57.6 | 35.0 | 0 | 36.89 | 69.9 | −7.52 | 0.539 | 2.27 | **4.2** | **0.94** | 0.53 | **52.3** | **20.0 / 24.4** |
| Max q·α (95 % headwind + gust) | 54.8 | 41.4 | 8.4 | 36.96 | 70.2 | −7.53 / −3.09 | 0.757 | 2.07 | 2.7 | 0.80 | 0.62 | 50.5 | 20.0 / 22.8 |
| T+120 s | 120 | 1.9 | 0 | 32.03 | 52.4 | −6.44 | 0.034 | 3.86 | 114 | 3.76 | 0.38 | 57.6 | 37.4 / 27.5 |
| MECO − 1 s | 155.5 | 0.07 | 0 | 22.47 | 15.6 | −4.32 | 0.003 | 17.5 | — | 13.0 | 0.39 | 57.9 | 58.8 / 27.5 |
| Engine out (May 23 T+20) at its max q·α | 56.6 | 17.2 | 17.4 | 37.16 | 71.1 | −7.58 / −2.17 | 0.372 | 1.54 | 4.1 | 1.14 | 0.44 | 54.0 | 20.0 / 26.1 |
| S2 ignition (fairing on, vacuum) | — | 0 | 0 | 18.78 | 1.54 | — | 0 | 3.55 | — | — | 0.39 | 57.9 | — / 27.5 |
| S2 TMI cutoff (6 g) | — | 0 | 0 | 14.91 | 0.60 | — | 0 | 11.0 | — | — | 0.39 | 57.9 | — / 27.5 |

"GM low" is the factor by which the loop gain may **drop** before the aerodynamically unstable vehicle diverges
(conditionally stable loop). "GM high" is the factor by which it may **rise**. Stage 2 is a double integrator in vacuum
(M_α = 0), so its margins depend only on the actuator, the delay and the ω_n floor.

Margin sensitivity (gains fixed at the nominal design, plant or hardware perturbed), max q·α (the worst point):

| Variant | PM [°] | GM low [dB] | GM high [dB] |
|---|---|---|---|
| nominal | 50.5 | 20.0 | 22.8 |
| I −30 % / +30 % | 53.0 / 47.4 | 20.0 | 19.7 / 25.1 |
| C_N −30 % / +30 % | 50.7 / 50.4 | 23.1 / 17.7 | 22.8 |
| actuator 2 Hz / 10 Hz | 40.2 / 54.1 | 20.0 | 21.4 / 23.6 |
| delay 10 / 50 / 100 ms | 52.8 / 43.8 / 32.6 | 20.0 | 28.5 / 15.4 / 9.6 |
| actuator 2 Hz + delay 50 ms | 33.7 | 20.0 | 13.6 |

Max q gives the same picture, about 1–3° and 1–2 dB better. All variants are stable.

Frequency separation (context only, bending excluded): rigid-body crossover 0.38–0.62 Hz vs structures' quick-look
first bending mode 1.9 Hz (`MaxQ_Alpha_Limit_Assumptions.md`, 55.7 m CAD stack) is a ratio of about 3–5. This is below
the ≥ 5 separation usually wanted for gain stabilisation. A bending filter would therefore cost rigid-body phase.
Treat that as a flag for the deferred analysis, not a result.

---

## 5. Design-wind time response (`results/AE443_Stability_wind_response*.csv`, fig 4)

95 % headwind run (`maxqalpha.fly_wind`), T+15 s to MECO. Gains are scheduled on the no-wind plant. Nonlinear aero
moment. No load relief, no integrator, no rate or position limit.

| Run | Max attitude error [°] | Max α [°] | Max q·α [kPa·deg] | Max gimbal [°] (+0.25 mis.) | Max gimbal rate [°/s] |
|---|---|---|---|---|---|
| steady wind, no gust | 1.08 | 8.5 | 346 | 2.90 (3.15) | 1.21 |
| + 9 m/s gust, 60 m | 1.09 | 9.5 | 392 | 2.90 (3.15) | 1.21 |
| + 9 m/s gust, 120 m | 1.13 | 9.5 | 392 | 3.08 (3.33) | 1.25 |
| **+ 9 m/s gust, 300 m** | **1.21** | 9.6 | **396** | **3.33 (3.58)** | **1.27** |

- A PD loop on an unstable vehicle carries a steady attitude error of θ = μ_α·α_w/ω_n² (≈ α_w/9 with the design rule)
  in the direction that *increases* α. This is about 1° here. It is within the ±2° EXAMPLE.
- **Consequence for structures:** that attitude error raises q·α from 347 (point mass, attitude held exactly) to about
  **396 kPa·deg**. This is still under their provisional 550, and 440 with their 1.25 gust factor, but it is a 14 %
  increase. It is model-dependent: with drift and/or load relief the number would fall. Report it to structures as a
  bound, not a design value.
- Required gimbal rate is only about 1.3 °/s for the wind. This is far below what the rate requirement will be set by
  (engine-out transient, gust edges with a faster loop). It is reported as a requirement figure, not compared with a
  capability.

---

## 6. Excluded (by decision) and the data each would need

| Item | Why it matters | Data needed |
|---|---|---|
| Propellant slosh | S1 LOX first mode is estimated at 0.5–1 Hz (plan, hand estimate). That sits close to the 0.4–0.6 Hz rigid-body crossover, so it could need baffles or phase stabilisation | Slosh pendulum parameters per tank vs fill (frequency, slosh mass, hinge station, damping/baffles). They can be derived from our CDR tanks (NASA SP-106 [confirm]) if scope reopens |
| Structural bending | Crossover/bending ratio about 3–5 (§4) | Structures modal data **on our 62.57 m stack** (they used 55.7 m CAD): first 2–3 lateral modes at liftoff, max q, max q·α, MECO−, S2 ignition: frequency, mode shape and generalised mass, **slope at the IMU/rate-gyro station**, deflection and slope at the gimbal pivot, modal damping |
| Loop rate (GNC-013) | Remains removed | needs the bending data above |
| Roll, yaw/crosswind, coast attitude (GNC-003/006) | not in scope | pad heading, RCS data |

## 7. Other limitations

- Frozen-coefficient (Tier B points) and quasi-static (Tier A) analyses. No 6-DOF; the trajectory is point-mass and
  does not feel the control.
- C_N and CP are Mach-independent and cone-only for the linear term. Real transonic CP shifts aft (body lift) or forward
  (shock) and are not captured; the ±30 % covers part of this. No aero data will come (D5).
- The inertia treats the liquid as rigid. Slosh would lower the effective inertia and add modes (excluded).
- Engine-out + wind uses superposition on the windless steered run (conservative by about 3 % on the 3-engine check).
  Case (b) assumes a limiter the trajectory model does not have, and its performance cost is not computed.
- Engine-out runs use the instant-kick convention (as the engine-out boundary study); the 3-engine cases use the
  finite pitch-over.
- The PD design rule makes the low-frequency GM a design choice (20 dB), not a vehicle property. The vehicle-dependent
  quantities are t₂ and μ_δ/μ_α.

## 8. Open items for Adi

1. Is **engine-out in the 95 % design wind** a design case (plan Q5)? If yes, the vehicle needs an α/q·α-limiting
   post-failure steering law (case b, 0.25° margin, zero margin under sensitivities). Alternatively, a lower engine-out
   q·α limit (e.g. 200) would buy gimbal margin at a cost in engine-out boundary time.
2. Engine-out gimbal margin (0.43° windless) disappears under C_N +30 % or CG 2 m aft. Accept, or revisit the
   q·α 300 headline?
3. Thrust misalignment 0.25°, actuator 5 Hz, delay 20 ms, 6 dB / 30° targets: all ASSUMED. Ask propulsion (TVC) and
   cite a source for the targets.
4. Send structures the attitude-error q·α (≈ 396 vs 347) as a sensitivity.
5. Stale 61.10 m pivot in `docs/status_2026-12-10.md` §3.5 and `docs/assumptions_open_2026-12-09.md` G1 (left as is:
   dated records). The CLAUDE.md "Gimbal trim" snapshot (CG 38.19 → 21.77 m) is also stale (12-09 basis).
