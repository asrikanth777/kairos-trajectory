# Stage-1 engine-out on the finite pitch-over: what guidance does (2026-11-24)

**Status: decided by Adi 2026-11-24. Implemented on branch `engine-out-pitchover` (`stage1.fly`, steering kind
"freeze"); comparison in `scripts/engine_out_po_compare.py` (§7).** The stored engine-out and dispersion studies still fly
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

**Variant run alongside: chi-freeze.** At t_f + t_detect, hold the thrust attitude constant for a freeze length chosen
by optimisation per failure time, then ramp α to 0 over 6 s (the Ares I blend) and fly a gravity turn. Freeze length is
counted from detection; for a failure during the rise the held attitude is vertical. This copies Saturn V's method and makes the
headline's optimism visible.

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

## 6. Implementation and check plan (done on the branch except item 4)

1. `stage1.fly`: allow t_f during the rise and the pitch-over, following D1/D2. Add a chi-freeze steering kind for the
   variant.
2. Tests (`tests/test_pitchover.py`): nominal attitude kept until t_fail + t_detect, then the steering law; a failure in
   the rise steers from T+10 s with no pitch-over; mass flow drops at t_fail; a T+3 s failure is refused; chi-freeze
   holds then ramps.
3. Small check: Apr 6, failures at T+6, 10, 15, 20, 25 s, headline and chi-freeze. Compare with the instant-kick results
   at the same times.
4. Then rerun the steered sweep and the dispersion Monte Carlo on the pitch-over (hours, by hand), and remove the
   instant-kick pins.

## 7. Sources

- Boeing D5-15555-4 (rev. B), *SA-504 Saturn V Launch Vehicle Emergency Detection System Analysis*, Fig. 2-16 p. 2-25,
  §2.3 p. 2-21. https://ibiblio.org/apollo/Documents/BOEING-D5-15555-4C%20-%20SA-504%20-%20Saturn%20V%20Launch%20Vehicle%20-%20Emergency%20Detection%20System%20Analysis.pdf
- Dukeman, G. and Hill, A., "Rapid Trajectory Optimization for the Ares I Launch Vehicle," AIAA 2008-6288, NTRS
  20080048217 (see `docs/pitchover_2026-11-24.md`).
- NASA, *Launch Complex 48* fact sheet, FS-2021-03-218-KSC.
  https://www.nasa.gov/wp-content/uploads/2015/03/launch_complex_48_fact_sheet.pdf
