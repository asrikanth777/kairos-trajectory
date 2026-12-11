# Report §"Trajectory and Vehicle Performance": gap map (2026-12-10)

> Update later 12-10: reserve removed, collapse 1.0; current numbers in `docs/status_2026-12-10.md` §2. Nominal trajectory data now in `results/AE443_Nominal_trajectory.csv` / `_events.csv`.

Working doc for the final-report section. For each subsection, the left column lists what already exists and where it
comes from; the right column lists what is missing. Adi writes the prose; this doc is the checklist. Tags: **[have]**
the repo produces it today; **[gen]** the code can produce it but no table or figure exists yet; **[open]** needs a
decision or input from another team; **[stale]** exists but carries old wording or numbers.

Numbers below are from `results/` as of 2026-12-10 (mass-budget baseline, CDR geometry, finite pitch-over, LC-48).
Verify each against `results/` before it goes in the report.

---

## Cross-cutting gaps (affect several subsections)

1. **Reserve bookkeeping changed today.** The 250 m/s reserve now holds the propellant effects (pressurant gas,
   chilldown: 266 m/s), not dispersions (Adi 2026-12-10). The report must say so wherever the triple appears, and
   TRAJ-PERF-001 must be revised to match. Dispersions then fall on the 100 m/s allowance and margin (C3 11 −60 m/s
   after a 3σ low; §6).
2. **Requirements sheet is stale.** Last generated 2026-12-06 (`results/Trajectory_GNC_Requirements_2026-12-06.xlsx`):
   before the CDR geometry and the reserve decision. Regenerate before quoting verification columns.
3. **No independent validation of the ascent sim.** What exists is internal: RK4 order check, atmosphere check,
   golden regression against our own earlier notebook, legacy-model comparison, unit tests (222 pass). Nothing
   compares against an outside tool or published trajectory (§3).
4. **Structures allowables missing.** Max q and q·α have no limit to compare against: TRAJ-ASC-005 and -006 are [TBD].
5. **Stale plot titles** (§4) and stale R4/PDR numbers (`docs/deck_stale_numbers_2026-12-05.md`).

---

## 1. Subsection Requirements

Prompt: target C3, payload, max q, max axial accel, range safety; allocation; source and verification method.

| Have | Gap |
|---|---|
| [have] Requirements sheet: 50 rows with ID, tier, verification method, parent RFP ID (TRAJ-T0-001…009 → LV-001…009, LV-022; TRAJ-MSN, -ASC, -ORB, -TMI, -PERF, -DSP, GNC) | [stale] Regenerate (cross-cutting 2). TRAJ-PERF-001 wording vs today's reserve decision |
| [have] C3 8–11 km²/s², sized at 11 (LV-004); payload 4,313 kg (budget PAY-ITEM-006) | [gen] A one-page **summary table for the report**: ~8 key rows (C3, payload, max q, axial g, lateral g, azimuth, IIP/land, margin) with value, source, method, status. The sheet is too long to paste |
| [have] 6.0 g axial / 2.0 g lateral (RFP App. A3); peak axial 5.47 g at MECO | [open] Max q (TRAJ-ASC-005) and q·α (-006) allowables from structures. Report as "computed 40.5 kPa windless / 48.1 in a 95 % headwind; allowable TBD" |
| [have] Range: azimuth 37–114° (TRAJ-ASC-001), IIP over land (Hatteras/Newfoundland/Bermuda), stage-1 impact in ocean (TRAJ-DSP-001) | [open] Range ruling on the 37° convention (Apr 1–5) |
| [have] Allocation: 250 m/s reserve, 100 m/s allowance, 12.3 m/s yaw penalty | [gen] Show the allocation explicitly as a Δv stack (§5 table does this) |
| | [open] Lateral 2 g: we only state nominal body-lateral load = 0 (point mass). Needs a wind/gust or controls number to verify |

## 2. Launch Site, Azimuth, and Launch Window

| Have | Gap |
|---|---|
| [have] LC-48, rationale and sources (`docs/pad_lc48_2026-11-24.md`); pad latitudes | — |
| [have] Azimuth limits 37–114°, held 1.5° above 37° (`AZ_HOLD`); launch azimuth per day (`fig_launchperiod_3_launch_direction.png`) | [open] Cite the source of the 37° limit precisely (FAA/Eastern Range document) in the report |
| [have] Period Apr 6 – May 23, 2033 (48 d); daily windows 138–180 min (`fig_launchperiod_2_daily_window.png`); margin every day (`fig_launchperiod_1_margin_every_day.png`, `AE443_LaunchPeriod_daily.csv`) | [open] TRAJ-MSN-006 minimum window [TBD]; instructor agreement on "2034 opportunity" = spring 2033 |
| [have] Porkchops, Type I choice (`fig_porkchop_*`) | — |
| [have] Sensitivity to date: worst Apr 26 (+299 beyond allowance), best May 16 (+440) | [gen] One sentence on *why* margin varies (C3 and DLA → inclination). The data is in the daily CSV |
| [have] Missed-pass TMI (`fig_missedpass_1_cost.png`) and parking-orbit lifetime | Optional for this section |

## 3. Ascent Trajectory Modeling

Prompt: DOF, atmosphere, gravity, aero and propulsion inputs, integration method, validation, assumptions.

| Have (from `src/kairos`) | Gap |
|---|---|
| Planar point mass (3-DOF in plane: r, φ, v_r, v_θ, plus mass), inertial polar EOM, air-relative velocity for drag | [gen] State plainly: no out-of-plane dynamics (yaw penalty 12.3 m/s added as a bookkeeping term), no attitude dynamics (gimbal trim is a separate quasi-static check) |
| Gravity μ/r², spherical; WGS-84 constants; J2 used only in orbit/lifetime work, not the ascent | State it as an assumption; estimate the J2 effect on ascent or argue it's small |
| Atmosphere US76 (`fig_ascentsim_2_atmosphere_error.png`); no winds in the baseline | — |
| Aero: C_D(Mach) read off AE 442 Lecture 5 slide 57 (generic, not Kairos); C_N = 2α + 13α\|α\| (Allen-Perkins), S_ref for 4.5 m | [open] **Generic aero is a real gap.** Ask aero for a Kairos C_D(Mach), or justify the lecture curve; C_D ±20 % covers it in the tornado (cost of the row is small) |
| Propulsion: constant thrust and Isp (S1 7.357 MN, 341.8 s trajectory-averaged effective; S2 0.890 MN, 365.0 s), throttle only to hold 6 g (never active on the budget vehicle) | [open] No altitude-dependent thrust/Isp for S1 (effective average instead). Propulsion questions open (Isp incl. tap-off?) |
| Integration: fixed-step RK4 (`fig_ascentsim_1_integrator_order.png` shows order) | [gen] Quote step size and convergence result in a sentence |
| Guidance: vertical rise to T+10 s, finite pitch-over (Ares I sequence, 1.0391 °/s optimised), gravity turn; S2 linear tangent (PEG form); finite TMI burn along velocity | — |
| Validation: golden regression, legacy Earth-relative model, unit tests, physics checks in engine-out | [gen/open] **Independent check missing.** Options: (a) ideal Δv vs rocket equation and an energy balance per stage (cheap, from our own outputs); (b) compare one case with GMAT or a published trajectory of a similar vehicle; (c) cross-check loss magnitudes against the lecture/textbook range (gravity ~1,000–1,500, drag ~50–150 m/s) |
| Assumption list | [gen] Consolidate one list for the report from CLAUDE.md "Known model limits" + `docs/assumptions_open_2026-12-09.md`, tagged sourced / derived / assumed |

## 4. Baseline Ascent Profile

Prompt: vertical rise, pitch-over, gravity turn, staging, coast, S2 burns; plots of altitude, velocity, q, axial
accel, flight-path angle vs time.

| Have | Gap |
|---|---|
| [have] Altitude vs time, liftoff → TECO (`fig_stage2sim_1_flight_profile.png`) | [gen] **Velocity vs time: no figure** |
| [have] q vs time and thrust accel vs time (`fig_stage2sim_3_loads_timeline.png`) | [gen] **Flight-path angle vs time: no figure** |
| [have] Axial/lateral load factors (`fig_stage2sim_5_*`) | [corrected 12-10: stage 2 does reach 6 g at TMI cutoff; only a 'stage 1 throttles' reading is wrong] Fig 3 title says "acceleration throttled to hold the 6 g Appendix A limit" and fig 5 says "axial load peaks at the 6 g throttle cap": wrong for the budget vehicle (never throttles, peaks 5.47 g at MECO). Check and fix the titles in `AE443_Stage2Sim` |
| [have] Stage-1 profile and max-q build-up (`fig_ascentsim_3/4`) | [gen] Suggest one 5-panel figure (h, V, q, a, γ vs t) matching the prompt, from the same run |
| [have] Event timeline: pitch-over T+10 s; max q 40.5 kPa T+58 s; MECO T+158.2 s, 83.5 km; fairing T+186.1 s; SECO-1 T+525.1 s; coast ≈ 15.6 min; TMI T+24:23–25:46 | [gen] **Staging-conditions table** (alt, V, γ, q, Mach at MECO, S2 ignition, SECO-1, TMI ignition/cutoff) generated by code, not hand-typed |
| | [open] Stage-separation coast is [TBD] (TRAJ-ASC-007); spacecraft separation TECO+60 s is a placeholder |

## 5. Δv Budget and Losses

Prompt: stage-by-stage ideal Δv, gravity, drag, steering losses, reserve; required vs capability.

| Have | Gap |
|---|---|
| [have] Δv waterfall figure (`fig_stage2sim_2_dv_waterfall.png`, whole vehicle) | [gen] **No stage-by-stage loss table in `results/`.** `kairos.losses` computes the integrals; needs a script writing `results/AE443_DvBudget.csv` (S1: ideal, gravity, drag, steering; S2 ascent; TMI burn incl. finite-burn loss; yaw; reserve; allowance) |
| [have] TRAJ-TMI-001: ideal TMI Δv ≥ 3,703 m/s at C3 11; TRAJ-PERF-002 ascent-loss requirement | [gen] Define "required" vs "capability" columns for the template table: required = orbital/TMI Δv + losses + yaw + reserve + allowance; capability = Σ g0·Isp·ln(m0/mf) per stage |
| [have] Reserve 250, allowance 100 | Reserve line must read "propellant effects (266 m/s), overdrawn 16 m/s" (cross-cutting 1) |
| | [open] TRAJ-PERF-003: replace the 100 m/s allowance with computed values (pitch-over, transients). Partly done (pitch-over variants within 1 m/s) |

## 6. Payload Performance and Margins

Prompt: payload capability to target C3 vs requirement, margin, sensitivity to thrust, Isp, mass, drag dispersions.

| Have | Gap |
|---|---|
| [have] Margin triple: Apr 6 +682 / +432 / +332 m/s; Apr 26 +649 / +399 / +299; C3 11 +569 / +319 / +219 | — |
| [have/derived] Payload-equivalent: PAF sweep −37.4 m/s per 100 kg on S2; C3 11 beyond allowance reaches 0 at +612 kg → **capability ≈ 4,925 kg at C3 11 vs 4,313 required** (derived, PAF and payload are both S2 mass) | [gen] **Payload vs C3 curve (8–11 km²/s²)** generated by code, beyond reserve + allowance. The prompt asks for capability in kg; we only report m/s |
| [have] Tornado (Isp ±2 %, thrust ±5 %, dry ±10 %, C_D ±20 %), RSS 265 m/s (`fig_stage2sim_6_sensitivity_tornado.png`) | Bounds are bounding, not 1σ: say so |
| [have] Dispersion MC (pitch-over, reopt): SD 87.6 m/s; 3σ low = 263 m/s (3 × SD, assumed basis, 2026-12-10); fixed policy 7 % no orbit | [open] Raptor 3 thrust dispersion and stage-1 guidance update decide which policy applies. [open] "Bounds = 3σ" reading is assumed |
| [derived] After the 16 m/s reserve overdraw and a 3σ low: Apr 6 +53, Apr 26 +20, **C3 11 −60 m/s** (≈ −160 kg payload-equivalent) | Decide how the report frames C3 11: sizing case vs flown period (worst flown day C3 9.68 is positive) |
| [have] Engine-out survivability (TRAJ-PERF-004) | Optional here; [open] q·α allowable decides the T+ number |

---

## Suggested order of work

1. Generate the missing code products: Δv budget CSV, staging-conditions table, 5-panel profile figure, payload-vs-C3
   curve. Fix the two stale figure titles.
2. Regenerate the requirements sheet (CDR geometry, reserve decision); build the 8-row summary table.
3. Validation: rocket-equation/energy check per stage (cheap); decide whether an external comparison is worth it.
4. Write the assumption list for §3.
5. Chase the open inputs: structures allowables, Kairos aero, Raptor 3 thrust dispersion, range ruling.
