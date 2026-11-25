# Stage-1 engine-out on the finite pitch-over: what guidance does (2026-11-24)

**Status: decided by Adi 2026-11-24. Full comparison done 2026-11-25 (§7.2). Implemented on branch `engine-out-pitchover` (`stage1.fly`, steering kind
"freeze"); comparison in `scripts/engine_out_po_compare.py` (§7). Committed c5571bb on the branch; not merged.** The stored engine-out and dispersion studies still fly
the old instant kick (`docs/pitchover_2026-11-24.md` §6) until they are rerun.

Tags: *(src)* = read in a source, *(run)* = computed by this repo's code, *(derived)* = hand calculation from sourced or
run numbers, *(assumption)* = our choice.

## 1. Why a rule is needed

The baseline stage-1 turn is a finite pitch-over: vertical to T+10 s, a constant attitude rate until q = 150 psf, then α
ramps to 0 over 6 s (T+27.8 s on the baseline day), then a gravity turn (`docs/pitchover_2026-11-24.md`). The engine-out
model has to say what stage 1 does when one of the three Raptors stops during that sequence. Today the code raises
`NotImplementedError` there.

## 2. What the existing results already tell us

1. **A gravity turn after an early failure is fatal.** With the turn held at its nominal value, no case reaches orbit for
   failures at T+10, 20 or 40 s (`results/AE443_EngineOut_sweep.csv`, policy "kick held") *(run)*. Some steering law
   that lofts the vehicle is needed.
2. **The optimised post-failure program reaches orbit, not the mission.** At T+10 s the margin after TMI is −101 to
   −214 m/s, at T+20 s −54 to +59 m/s (Apr 6 / Apr 28 / C3 11, `results/AE443_EngineOutSteered_sweep.csv`, best
   program per case) *(run)*. The rule chosen here sets how much orbit capability is kept. It does not turn these cases
   into mission successes.
3. **Before about T+5.6 s no rule matters.** Two engines give 4.90 MN against 5.03 MN of weight at liftoff (T/W 0.976).
   At 2,195 kg/s the vehicle reaches 500.1 t, where thrust equals weight, at T+5.6 s *(derived from Charlie's GLOM
   512,446 kg, thrust 7.357 MN, Isp 341.8 s)*. A failure earlier than that leaves the vehicle unable to climb at the
   moment of failure. Saturn V's schedule (below) also treats its first 6 s as a separate band.

## 3. The precedent: Saturn V "chi-freeze"

Boeing D5-15555-4, *SA-504 Saturn V Launch Vehicle Emergency Detection System Analysis*, Fig. 2-16 (p. 2-25) *(src)*.
After an S-IC engine-out, the flight computer froze the pitch-attitude command (chi) on a precomputed schedule indexed
by the failure time t_f. The table gives the "suggested" column (Fig. 2-16):

| Engine out at t_f | Freeze starts | Freeze length |
|---|---|---|
| 0 ≤ t_f < 6 s | T+38 s | 60 s |
| 6 ≤ t_f < 38 s | T+38 s | 67.2 − 1.2 t_f s |
| 38 ≤ t_f < 66 s | at the failure | 50.9 − 0.77 t_f s |
| t_f ≥ 66 s | none | — |

"At TOPS dropout the LVDC updates tilt arrest by the length of the Chi-freeze" (§2.3, p. 2-21) *(src)*: after the
freeze the time-based tilt program resumes, shifted later.

What we take from it: (i) for an early failure the nominal program kept running and was **not** abandoned at the
failure; (ii) the response was a **precomputed schedule indexed by failure time**; (iii) the purpose was to let a
slower vehicle gain altitude before pitching further. What we do **not** take: the numbers. They belong to Saturn V's
thrust-to-weight, tilt program and loads.

## 4. Decisions and their defence

### D1. A failure during the vertical rise (T+5.6–10 s): the pitch-over still starts at T+10 s

**Rule.** Vertical rise to T+10 s whatever the engine state, then the pitch-over.

**Defence.**
- Both sourced sequences are time-based. The Ares I pitch-over starts on time (Dukeman & Hill 2008) *(src)*, and Saturn
  V kept its time-based program through an early engine-out (§3) *(src)*. A different trigger would be a rule we
  invented.
- **Clearance holds.** The pad is LC-48, which has no fixed tower; its only fixed structures are "the catch basin and
  wind socks" (NASA fact sheet FS-2021-03-218-KSC) *(src)*. We assume our own erector is no taller than the 65.13 m
  stack *(assumption)*. The vehicle base passes 65.13 m at T+5.3 s on every case: the earliest survivable failure
  (T+5.6 s) happens after that. At T+10 s the vehicle is at 191 m for a T+5.6 s failure and 239 m nominal *(run)*.
  Even against LC-39A's 105.7 m tower it clears at T+6.8 s *(run)*.
- **Objection: the vehicle is slower at T+10 s, so the pitch-over runs longer before q = 150 psf.** True, and that is
  what D2 handles. D1 only fixes when the turn starts. D2 decides what happens once guidance knows about the failure.

### D2. A failure during the pitch-over or rise: keep the nominal law until detection, then hand to the post-failure program

**Rule.** At an engine failure at t_f, stage 1 keeps flying the nominal sequence (rise, pitch-over or blend, whichever
it is in) until t_f + t_detect. From then on the existing optimised post-failure α program (`kairos.steering.Steering`,
the law the steered study already uses for later failures) takes over from the current state.

**Handover α (Adi, 2026-11-24, option (a)): α may jump at the handover.** The steering program starts at whatever α it
is optimised to, as it already does for failures after the pitch-over (α = 0 there). This matches the stored headline
results, which have no α-rate limit; the rate-limited case stays a variant. Forcing continuity would need an α-rate
number we would have to source.

**Failure during the rise.** With t_detect = 0 the failure is known before T+10 s, so no pitch-over is flown: the vehicle
stays vertical to T+10 s (D1) and the steering program starts there.

**Variant run alongside: chi-freeze (Saturn V form).** At t_f + t_detect, hold the thrust attitude for a freeze length
chosen by optimisation per failure time. Then **resume the nominal pitch-over, shifted later by the freeze**: the attitude
falls at the nominal rate from the held value down to the nominal end-of-pitch-over attitude (θ at the nominal 150 psf
trigger, 90° − rate × nominal pitch-over duration, taken from the no-failure flight). Then α ramps to 0 over 6 s (the
Ares I blend) and the vehicle flies a gravity turn. If the held attitude is already below that end attitude (failure
after the nominal trigger), the resume step is skipped. Freeze length is counted from detection. For a failure during
the rise the held attitude is vertical (air-relative γ at the end of the rise, 90.02°), so the vehicle stays vertical
for the freeze and then pitches over late.

Why the resume step *(assumption, from the source's method)*: Saturn V's LVDC "updates tilt arrest by the length of the
Chi-freeze" (§3) *(src)*. Its tilt program was a function of time, so after the freeze it carried on from where it
stopped, later. Our nominal pitch-over is time-based in attitude but ends on q; shifting it in time means ending at the
nominal end *attitude*, not at 150 psf (the slower vehicle would otherwise pitch for longer than nominal).

What it does **not** copy from Saturn V: the schedule. Saturn's freeze starts at T+38 s for early failures and its
length is a fixed function of t_f (§3). Ours starts at detection and its length is optimised, which makes it the best
case of this family of laws, the same footing as the headline programs.

A first version without the resume step (hold, then ramp straight to a gravity turn) was run in the quick check and
dropped. A gravity turn from a vertical held attitude never tilts over, so rise failures gave a meaningless 300 s
"optimum" (−3,060 m/s). After the pitch-over it was about 270 m/s worse than the headline, because a gravity turn cannot
recover attitude (`results/AE443_EngineOutPO_runs_quick.csv`, freeze rows; superseded).

**Defence.**
- **One rule for every failure time.** Failures after T+28 s already use exactly this law, and the stored results use
  it. Any other rule for T+10–28 s would put a seam in the survivability curve at the end of the pitch-over that comes
  from the model, not the physics.
- **It has the structure of the precedent.** Saturn V kept the nominal program running after the failure, then switched
  to a precomputed schedule indexed by failure time (§3). Ours does the same: nominal law until detection, then a
  program chosen per failure time.
- **The alternatives:**
  - *Blend to a gravity turn at the failure.* Fatal for early failures (§2.1).
  - *Re-target the pitch rate only.* This keeps the nominal law with one tuned number. It cannot loft the vehicle
    after the pitch-over ends, and §2.1 shows lofting is what decides survival.
  - *Chi-freeze as the headline.* It is sourced in method but would need a freeze length we invent. As the variant it
    bounds the optimism of the headline instead.
- **Stated optimism.** An optimised program per failure time is an upper bound on what flight software would do. This
  is the same caveat the steered study already carries. The chi-freeze variant shows how much the bound is worth.

### D3. Detection delay: headline 0 s; delay as a variant

**Rule.** Headline t_detect = 0, as in the stored steered results. Delays are run as a variant (the steered study
already has a `t_detect` variant).

**Defence.**
- **Consistency.** The stored headline results use 0 s. Changing it here alone would mix two assumptions in one curve.
- **No citable single number.** The Saturn report models thrust decay to "TOPS dropout" (thrust-OK pressure switch) as
  the detection point, with decay curves rather than one delay (§2.3, Figs. 2-13 to 2-15) *(src)*. We have no Raptor
  shutdown transient. A nonzero headline delay would be a number we made up, and the variant brackets it instead.

## 5. Limitations (state with any result from this rule)

1. The post-failure program is optimised per failure time and is an upper bound (D2).
2. No thrust decay transient. The failed engine drops to zero thrust instantly, as in the existing model (decided
   2026-11-08).
3. Failures before T+5.6 s are not flown. The vehicle cannot climb at the moment of failure (§2.3). They count as
   vehicle loss near the pad.
4. Clearance assumes our erector is no taller than the stack. There is no erector design (D1).
5. No winds, no attitude dynamics. These are the same limits as the nominal pitch-over.
6. Chi-freeze variant: the freeze length is optimised, not Saturn's schedule, and the resumed pitch-over ends on the
   nominal end attitude, not on q (D2). It is a bound on that family of laws, not a model of real flight software.

## 6. Implementation and check plan (done on the branch except item 4)

1. `stage1.fly`: allow t_f during the rise and the pitch-over, following D1/D2. Add a chi-freeze steering kind for the
   variant.
2. Tests (`tests/test_pitchover.py`): nominal attitude kept until t_fail + t_detect, then the steering law; a failure in
   the rise steers from T+10 s with no pitch-over; mass flow drops at t_fail; a T+3 s failure is refused; chi-freeze
   holds, resumes the nominal rate down to the nominal end attitude, then ramps out (unit test and a rise-failure
   flight).
3. Small check: Apr 6, failures at T+6, 10, 15, 20, 25 s, headline and chi-freeze. Compare with the instant-kick results
   at the same times.
4. Then rerun the steered sweep and the dispersion Monte Carlo on the pitch-over (hours, by hand), and remove the
   instant-kick pins.

## 7. Results

### 7.1 Quick check (Apr 6, LC-48, 2026-11-24) *(run)*

`python scripts/engine_out_po_compare.py --quick`; `results/AE443_EngineOutPO_compare_quick.csv`. Margin after TMI
[m/s] of the best headline program (q·α ≤ 200 kPa·deg, α ≤ 20°). Nominal: kick 1.3625° → +568.6; pitch-over
0.5949 °/s → +568.3.

| Failure | Instant kick | Pitch-over | Best program |
|---|---|---|---|
| T+6 s | −214.5 | −214.6 | lintan |
| T+10 s | −143.0 | −143.3 | lintan |
| T+15 s | −63.9 | −64.4 | lintan |
| T+20 s | +6.4 | +5.8 | lintan |
| T+25 s | +68.7 | +68.8 | rate |

- **The rule changes nothing that matters.** Differences are ≤ 0.6 m/s, the size of the gap between the two nominal
  flights (0.33 m/s). On this grid the latest fatal failure is T+15 s against TMI and T+25 s against the reserve, for
  both models.
- **Why so close.** A failure during the rise is known before T+10 s (t_detect = 0), so both models hand straight to
  the steering program at T+10 s. A failure during the pitch-over leaves a partly flown pitch-over, and the optimised
  program absorbs the difference.
- **All best runs sit on the limits** (α = 20°, q·α = 200 kPa·deg), as in the stored study. Survivability below
  ~T+20 s is set by the load limits, not by the turn model.
- Freeze rows in this file are from the dropped first version (§4 D2).

### 7.2 Full comparison (2026-11-25) *(run)*

`python scripts/engine_out_po_compare.py` (270 jobs, 3.5 h on 4 workers); `results/AE443_EngineOutPO_compare.csv`
(best per case, failure time and model) and `results/AE443_EngineOutPO_runs.csv` (every run). Cases Apr 6, Apr 28
(worst day) and C3 11 on Apr 6; failures at T+6, 8, 10, 12, 15, 20, 25, 30, 40, 60 s; headline limits.

**Check against the stored study.** The kick model here reproduces the stored refined sweep
(`AE443_EngineOutSteered_refined.csv`, LC-39A, same limits) to +0.2–0.3 m/s at all 12 shared points. That offset is
the pad move (`docs/pad_lc48_2026-11-24.md`). The script is like-for-like with the stored work.

**Pitch-over vs instant kick: no change to any conclusion.**
- Best-program margins differ by −1.5 to +1.5 m/s over all 30 points. Most are −0.1 to −0.6, the size of the
  nominal gap (−0.33). The two ±1.4–1.5 outliers (T+8 s, and T+30 s on Apr 6 / C3 11) come from the optimiser landing
  on different local optima of the knots/lintan programs, not from the turn model.
- Latest fatal failure time on this grid, identical for both models:

  | Case | vs TMI (margin after TMI < 0) | vs reserve (margin beyond reserve < 0) |
  |---|---|---|
  | Apr 6 | T+15 s | T+40 s |
  | Apr 28 | T+20 s | T+40 s |
  | C3 11 | T+25 s | T+60 s (still short at the last grid point) |

- Every best run below T+60 s rides both limits (α = 20°, q·α = 200 kPa·deg). At T+60 s it rides only q·α (α 18.5°).

**Chi-freeze (Saturn V form) vs headline.** The degenerate results are gone: optimised freezes are 65–115 s for every
case and failure time. The freeze costs the same in every case (the penalty depends on the failure time, not on the
day or C3):

| Failure | T+6 | T+8 | T+10 | T+12 | T+15 | T+20 | T+25 | T+30 | T+40 | T+60 |
|---|---|---|---|---|---|---|---|---|---|---|
| Freeze − headline [m/s] | −230 | −243 | −253 | −260 | −268 | −273 | −274 | −264 | −186 | −127 |

(Apr 6; Apr 28 and C3 11 are within 1 m/s of these.) Reading: a fixed attitude hold is a far poorer use of α than an
optimised profile. The headline's optimism (§5 item 1) is worth up to ~270 m/s against this simpler, flown-heritage
law. With the freeze, every failure up to T+30 s falls short of TMI on all three cases, and up to T+40 s on Apr 28 and C3 11 (`AE443_EngineOutPO_compare.csv`,
freeze columns).

**Run failures (recorded, not hidden).** 99 of 270 runs reach no orbit. The unsteered gravity turn after the failure
("turn") fails at every failure time in every case, as known (§2.1). The 3-knot program fails to find a feasible start
at T+6–20 s in both models (start-grid limit; lintan and rate find orbits there). The pitch-over knots run at T+25 s
found no orbit where the kick one did; the rate program is best there anyway.

**What this settles.** The stored engine-out results on the instant kick remain valid for the pitch-over baseline to
±1.5 m/s. The rerun in §6 item 4 is bookkeeping (to remove the kick pins and move to LC-48), not a correction.

## 8. Sources

- Boeing D5-15555-4 (rev. B), *SA-504 Saturn V Launch Vehicle Emergency Detection System Analysis*, Fig. 2-16 p. 2-25,
  §2.3 p. 2-21. https://ibiblio.org/apollo/Documents/BOEING-D5-15555-4C%20-%20SA-504%20-%20Saturn%20V%20Launch%20Vehicle%20-%20Emergency%20Detection%20System%20Analysis.pdf
- Dukeman, G. and Hill, A., "Rapid Trajectory Optimization for the Ares I Launch Vehicle," AIAA 2008-6288, NTRS
  20080048217 (see `docs/pitchover_2026-11-24.md`).
- NASA, *Launch Complex 48* fact sheet, FS-2021-03-218-KSC.
  https://www.nasa.gov/wp-content/uploads/2015/03/launch_complex_48_fact_sheet.pdf
