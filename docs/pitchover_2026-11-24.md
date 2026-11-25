# Finite pitch-over replaces the instantaneous S1 kick — 2026-11-24

Status: **baseline since 2026-11-24** (Adi's decision, §6). Closes gap #6 of `docs/sim_gaps_plan_2026-11-15.md` and the
"Fix instantaneous S1 kick" action item.

Tags: *(src)* = from a cited source, *(run)* = output of code in this repo, *(assumed)* = our choice, stated as such.

## 1. Result in one paragraph

Replacing the instantaneous 1.362° velocity rotation at T+10 s with an Ares I-style finite pitch-over gives
the following on the baseline day *(run)*:

- **Pitch-over:** a constant 0.595°/s pitch rate from T+10.0 to T+21.8 s, when q reaches 150 psf.
- **Blend:** a 6 s blend back to α = 0, so the gravity turn starts at T+27.8 s.
- **Margin:** costs 0.33 m/s (568.65 → 568.32 m/s after TMI, so +218.3 m/s beyond reserve + allowance).
- **Unchanged:** max-q (35.8 kPa at T+62 s), MECO (T+178.7 s) and SECO-1 (T+470.6 s), all to the digits quoted.

Four more end conditions plus the VEGA sequence all fall within 0.15–0.40 m/s of the instant kick. The physical gains:

- the vehicle now flies a real α during the pitch-over (peak 1.6°, q·α 10.6 kPa·deg at T+21.8 s);
- the rotation now takes a stated amount of time;
- the gimbal demand is shown to be far inside the 5.8° limit (≤ 1°).

Numbers: `results/AE443_Pitchover_cases.csv`, `results/AE443_Pitchover_ratescan.csv` from
`python scripts/pitchover_study.py`.

## 2. The model (`kairos.steering.PitchOver`, `kairos.stage1._pitchover`)

| Phase | Law | Ends | Source of the structure |
|---|---|---|---|
| Vertical rise | thrust radial | T+10 s (`Mission.t_kick_s`, unchanged) | §3.1 |
| A. Pitch-over | thrust attitude θ above local horizontal = 90° − ω·(t − 10 s), ω constant | q ≥ 150 psf (7.18 kPa) | Dukeman & Hill 2008 §II *(src)* |
| B. Transition | α ramps linearly from its phase-A end value to 0 | 6 s after phase A ends | Dukeman & Hill 2008 §II *(src)* for the 6 s; linear ramp *(assumed)* |
| Gravity turn | α = 0 (unchanged) | MECO | — |

The free parameter is the pitch rate ω. It is optimised for margin exactly as the kick angle was
(`ascent.pitch_rate_opt`, bounded Brent search). Dukeman & Hill do the same: "the design space can be reduced to just
two free parameters, the pitch rate after a short vertical rise phase to clear the launch pad, and initial launch
azimuth." The azimuth is fixed by the inclination here, as before.

How to use it: `Mission()` now carries `pitchover=PitchOver()`. The stage-1 "kick" argument everywhere
(`stage1.fly`, `ascent.fly`, the optimisers, `F["KICK"]`) is the turn parameter: the pitch rate [deg/s] in this mode,
the kick angle [deg] with `Mission(pitchover=None)`. `ascent.baseline_kick` picks it (continuation 0.50–0.70 °/s,
bounded search 0.52–0.68 °/s, rounded to 0.0001 °/s). `kick_scan` / `kick_bounded` choose grids and bounds by mode.

## 3. Where every number comes from

### 3.1 Vertical rise, T+10 s (unchanged; now checked)

The 10 s came over from Stage2Sim with no citation. It sits inside the range of real vehicles:

| Vehicle | Vertical rise | Source |
|---|---|---|
| VEGA | 4.1 s | Benedikter et al. 2020, Table 5 (phase 1) *(src)* |
| Ares I | "typically ... 6 seconds", "until the vehicle has cleared the launch tower" | Dukeman & Hill 2008, §II *(src)* |
| Saturn V (AS-506, Apollo 11) | tower-clearance yaw manoeuvre T+1.7 → 9.7 s, pitch and roll begins T+13.2 s | MPR-SAT-FE-69-9, Table 2-2 *(src)* |
| **Kairos** | **10 s** | Stage2Sim choice, inside the 4.1–13.2 s range |

Tower clearance. **The pad is LC-48, not LC-39A (Adi, 2026-11-24; the code switched the same day, `kairos.pad`).** LC-48 is a "clean pad": "The only fixed structures at the pad include the catch basin and wind
socks" (NASA fact sheet FS-2021-03-218-KSC) *(src)*. There is no fixed tower; each user brings its own erector. Without
an erector design, assume it is no taller than the stack, 65.13 m (`docs/figures/vehicle_layout`) *(assumption)*. The
vehicle base passes 65.13 m at T+5.3 s and is at 238.9 m, 48.8 m/s, q = 1.43 kPa at T+10.0 s *(run)*. For comparison,
the LC-39A fixed service structure is 105.7 m (347 ft, NASA KSC facility page, archived 2008) *(src)*, passed at T+6.7
s. Either way, T+10 s clears the structure by more than 130 m.

*Correction 2026-11-24: an earlier version gave 243.8 m, 49 m/s, 1.46 kPa. Those were the T+10.1 s sample (off by one
step), not T+10.0 s.*

### 3.2 Pitch-rate range, 0.5–1.5°/s

Dukeman & Hill 2008 §III *(src)*: "From experience, only a very narrow range of pitch rates need be considered in the
optimization, say, 0.5 deg/s to 1.5 deg/s." The Kairos optimum on the baseline sequence is **0.595°/s** *(run)*, inside
that range. The search itself runs over 0.1–1.5°/s (`ascent.PITCH_RATE_BOUNDS`) so that the cited range is a check on
the result, not a constraint that could hide a disagreement. The VEGA-style sequence (below) optimises to 0.93°/s,
also inside it.

### 3.3 End of pitch-over at 150 psf, and the 6 s transition

Dukeman & Hill 2008 §II *(src)*: "The vehicle pitches at a constant rate until the dynamic pressure builds up to 150
pounds per sq ft. Over the next 6 seconds, the vehicle transitions to the gravity turn condition, that is, total angle
of attack of zero." Ending the pitch on q rather than on time is the physically meaningful choice. The point of
handing over to a zero-α gravity turn is to keep the transverse load (q·α) low before q gets large.

Caveat: 150 psf and 6 s are **Ares I's** numbers, chosen for its bending loads. That is a different vehicle (single
solid first stage), so they are not derived for Kairos. That is why §4 brackets both (100/200 psf, 3/9 s). These
bracket values are sensitivity choices *(assumed)*, not sourced.

### 3.4 Cross-check: the VEGA sequence

Benedikter et al. 2020 *(src)*: "During the pitch-over, the elevation ... is prescribed to vary linearly from 90° to a
final value, commonly referred to as kick angle". They also "prescribe the pitch-over duration to a value that
guarantees that the angle of attack of the launcher is (almost) null at the beginning of the gravity turn". Table 5
gives 6.6 s for phase 2. Run here as `PitchOver(end_q_Pa=None, duration_s=6.6, blend_s=0)`. The gravity turn then
starts directly from the end of the ramp, with whatever α is left: 2.5° here *(run)*. The model does not force it to
zero.

### 3.5 Gimbal authority (physical check that a finite rate is flyable)

Two checks per case, stage-1 geometry from `kairos.trim` (pivot 62.13 m, CG 38.89 m at ignition, 5.8° limit):

- **Trim:** the gimbal needed to hold the aerodynamic moment at the flown α and q, over the whole pitch-over. Max
  0.06° *(run)*.
- **Onset:** the gimbal needed to go from zero to ω within τ = 1 s *(assumed)*, using I·θ̈ = T·L·sin δ. The pitch
  inertia is a uniform 65.13 m rod about the ignition CG (1.93 × 10⁸ kg m² at T+10 s, mass 490.5 t), which is order-of-magnitude
  only: no mass-distribution data *(assumed)*. Result 0.65° at 0.595°/s, 1.0° for the VEGA rate *(run)*.

Both are ≤ 1/5 of the 5.8° limit. The vehicle can fly the rate, and the rate is not set by control authority. That
leaves the trajectory optimum as the thing that sets it, which is what the model does. Treating the rate as reached
instantly (no attitude dynamics) is consistent with a < 1 s onset.

## 4. Results *(run)*, `results/AE443_Pitchover_cases.csv`

| Case | ω [°/s] | Pitch end / GT start [T+ s] | α at pitch end [°] | max q·α [kPa·deg] | Margin after TMI / beyond res. / beyond res.+allow. [m/s] | Δ vs instant [m/s] |
|---|---|---|---|---|---|---|
| instant (old) | kick 1.362° | 10.0 / 10.0 | 0 | 0 | 568.65 / 318.65 / 218.65 | — |
| **Ares I (150 psf, 6 s)** | **0.595** | **21.8 / 27.8** | **−1.48** | **10.6** | **568.32 / 318.32 / 218.32** | **−0.33** |
| 100 psf | 0.675 | 17.9 / 23.9 | −1.86 | 8.9 | 568.42 / 318.42 / 218.42 | −0.23 |
| 200 psf | 0.568 | 25.1 / 31.1 | −1.13 | 10.8 | 568.25 / 318.25 / 218.25 | −0.40 |
| 3 s blend | 0.617 | 21.8 / 24.8 | −1.53 | 11.0 | 568.36 / 318.36 / 218.36 | −0.29 |
| 9 s blend | 0.578 | 21.8 / 30.8 | −1.44 | 10.4 | 568.28 / 318.28 / 218.28 | −0.37 |
| VEGA (6.6 s ramp) | 0.932 | 16.6 / 16.6 | −2.52 | 10.4 | 568.50 / 318.50 / 218.50 | −0.15 |

The α is negative because the thrust leads the velocity downward, toward the horizontal. Max-q 35.77–35.78 kPa at
T+62.1–62.2 s, MECO T+178.69 s, MECO γ 17.02–17.03° and SECO-1 T+470.57–470.58 s in every case.

**Sensitivity to the rate** (`AE443_Pitchover_ratescan.csv`, impulsive margin): 0.55 / 0.60 / 0.65°/s → 525 / 569 /
501 m/s, and no orbit at 0.80°/s. That is as steep as the old kick: 1.362° ± 8 % → 519 m/s on both sides *(run)*. The
steepness belongs to the open-loop gravity turn, not to the new model. A real vehicle's rate is an I-load picked per
day, as Ares I did with day-of-launch winds.

## 5. Limitations (state these when quoting)

1. **Sequence borrowed from Ares I.** The structure (constant rate → q trigger → 6 s transition) and the two numbers
   are documented for Ares I, not derived for Kairos. The bracketing in §4 shows the margin doesn't care (≤ 0.4 m/s),
   but the α and q·α history does (q·α 8.9–11.0 kPa·deg).
2. **Linear α ramp in the transition** *(assumed)*. Dukeman & Hill give the duration, not the shape.
3. **No normal force during the pitch-over.** As in the gravity turn: the axial drag is kept, lift at α ≠ 0 is not.
   The steered engine-out model has `normal_force=True`; with |α| < 2.6° and q < 7.2 kPa the effect should be small,
   but it **has not been run** for the nominal pitch-over.
4. **No attitude dynamics.** The rate is reached instantly. §3.5 shows the onset takes ≲ 1 s with < 1° gimbal, using
   a uniform-rod inertia (order of magnitude).
5. **Planar.** The roll to the flight azimuth (Ares I and Saturn V roll during this phase) is not modelled. It doesn't
   affect the planar trajectory (Dukeman & Hill §III say the same).
6. **No winds.** The q·α here is the guidance-induced part only. It will rise with a design wind (next action item,
   max-qα).
7. **Trigger timing** is detected after each 0.1 s step, so the pitch phase runs up to 0.1 s long (q-trigger cases
   only).
8. **Engine failure before the end of the pitch-over** (T+10 s → ≈ T+28 s) raises `NotImplementedError` when the
   pitch-over is on. The engine-out and dispersion studies therefore still use the instantaneous kick (§6).
9. **Tower height** is the pre-SpaceX FSS figure (§3.1).

## 6. Decisions

1. **Baseline: decided 2026-11-24 (Adi).** The finite pitch-over (Ares I sequence, 150 psf / 6 s) is the default
   `Mission`. What went with it:
   - `python scripts/run_all.py` regenerated `results/` and the notebooks;
   - **engine-out and dispersion studies stay on the instant kick**, set explicitly with `Mission(..., pitchover=None)`:
     `engine_out`, `engine_out_steer`, `scripts/engine_out_iip.py`, `engine_out_workbook.py`, `dispersions_mc.py`,
     notebooks EngineOut, EngineOutSteered, GimbalTrim and their tests. Their sweeps (hours, run by hand) predate the
     pitch-over, failures at T+10–25 s fall inside it, and the model does not fly a failure during the pitch-over yet.
     The nominal margin differs by 0.33 m/s. Rerunning them on the pitch-over is a follow-up;
   - `tests/test_golden.py` pins `Mission(earth=HW7, pitchover=None)`. It is an algorithm regression of the old
     notebook, kept the same way as HW7 when the baseline went to WGS-84, so the golden JSON did not change.
2. **End condition:** q-trigger (Ares I) is the baseline; fixed duration (VEGA) stays as a sensitivity case. Open if
   you want to revisit.
3. **q·α of 10.6 kPa·deg at T+21.8 s** is the first non-zero guidance-induced load in the nominal ascent. It goes to
   structures with the max-qα work (next item), since a wind will add more.

## 7. Sources

- Dukeman, G. A., and Hill, A. D., "Rapid Trajectory Optimization for the Ares I Launch Vehicle," AIAA Guidance,
  Navigation and Control Conference, 2008. NTRS 20080048217,
  https://ntrs.nasa.gov/citations/20080048217 (§II sequence of events; §III pitch-rate range).
- Benedikter, B., Zavoli, A., Colasurdo, G., Pizzurro, S., and Cavallini, E., "Convex Optimization of Launch Vehicle
  Ascent Trajectory with Heat-Flux and Splash-Down Constraints," AAS 20-647, 2020. arXiv:2008.13239
  (phase structure; Table 5, phase durations; pitch-over elevation law).
- NASA MSFC, "Saturn V Launch Vehicle Flight Evaluation Report — AS-506 Apollo 11 Mission," MPR-SAT-FE-69-9,
  20 Sep 1969, Table 2-2 "Significant Event Times Summary" (PDF p. 36),
  https://ibiblio.org/apollo/Documents/lvfea-AS506-Apollo11.pdf.
- NASA KSC, Launch Complex 39-A facility page (FSS 105.7 m / 347 ft to the lightning-mast tip), archived 2008,
  https://webarchive.library.unt.edu/eot2008/20090814052531/http://science.ksc.nasa.gov/facilities/lc39a.html.

## 8. Files

- `src/kairos/steering.py`: `PitchOver`, `PSF_PA`.
- `src/kairos/mission.py`: `Mission.pitchover` (default `PitchOver()` since 2026-11-24).
- `src/kairos/stage1.py`: `_pitchover`; `fly` returns `t_po_trig`, `t_po_end`, `theta_po_trig_deg`, `alpha_po_trig_deg`,
  `gam_po_end_deg`, `pitchover`.
- `src/kairos/ascent.py`: mode-aware `kick_scan`, `kick_bounded`, `baseline_kick`; `RATE_GRID`, `ARES_I_RATE_RANGE`,
  `PITCH_RATE_BOUNDS`, `turn_unit`; guard against the Earth-relative frame.
- `src/kairos/launch_geometry.py`: IERS age check off (bundled table, downloads already off; unrelated fix needed to
  regenerate on 2026-11-24).
- `scripts/pitchover_study.py`, `tests/test_pitchover.py`, `results/AE443_Pitchover_*.csv`.

## 9. What moved when the baseline switched (2026-11-24, `run_all.py` vs commit e6ccd88) *(run)*

- Baseline: margin 568.65 → 568.32 m/s after TMI (triple +568 / +318 / +218 unchanged at the rounding quoted); C3 11
  +456 / +206 / +106; 1,500 kg fairing still −41.9 m/s re-optimised (→ +64 beyond allowance at C3 11).
- Launch period (`AE443_LaunchPeriod_daily.csv`): margins move ≤ 1 m/s, Δv available ≤ 0.4 m/s. Worst day Apr 28
  +183 beyond allowance (was +184, tied with Apr 26–27); best May 16 +316 (was +317); daily windows unchanged
  (142–185 min).
- Max-q 35.77 kPa at T+62.1 s, MECO T+178.7 s, SECO-1 T+470.6 s, TMI T+23:52 → 25:16, fairing jettison T+201.0 s:
  unchanged to the digits quoted.
- Tornado: RSS of adverse bars 272.5 m/s (unchanged); rows move ≤ 0.4 m/s. Stage-1 thrust ±5 % moves the optimal
  rate 0.34 → 1.02 °/s. **The −5 % case falls below Ares I's 0.5–1.5 °/s range**: that range is one vehicle's
  experience, not a bound, so no action, but it is worth knowing if a reviewer quotes it.
- IIP (`AE443_IIP_daily.csv`): overflight *count* ±1 on 9 days (Apr 15–30). These are coastline-grazing segments
  that split or merge; feet-wet time and closest approach to land are unchanged to 0.1 km. May 11: a grazing overflight
  at T+430 s disappears (first overflight now T+448 s).
- Engine-out survivability (`AE443_EngineOut_daily.csv`, instant-kick losses on the new nominal margins): two days move
  one failure-time grid step. May 9 latest fatal failure time vs reserve T+40 → 50 s; May 23 vs TMI T+15 → 20 s.
  The cause is the 1 m/s nominal change crossing a threshold.
- Output columns that now carry the pitch rate were renamed so the unit is explicit: `turn` + `turn_unit` in
  `AE443_IIP_daily.csv` and `AE443_tables.json` (dv_avail), `turn_adverse` / `turn_favourable` / `turn_unit` in
  `AE443_Sensitivity_tornado.csv`.
- Not regenerated: `scripts/lifetime.py` fails because `pymsis` is missing from the venv (an environment problem,
  independent of the ascent). The long hand-run sweeps (`engine_out_steer_run.py`, `dispersions_mc.py`) stay on the
  instant kick (§6).
