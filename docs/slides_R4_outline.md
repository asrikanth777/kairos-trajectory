# SDR R4 slides: trajectory / performance / GNC (plan, updated 2026-11-09 evening)

Source deck: `Team B System Definition Review R3 (1).pptx` (repo root, Adi's sections only). Adi builds the R4 deck from
this outline.

Numbers checked against `results/` and notebook outputs after `run_all.py` on 2026-11-08 (all 8 notebooks ok).
Sources are given per slide. Margins are always the triple: after TMI / beyond 250 m/s reserve / beyond reserve +
100 m/s allowance.

## Deck principles

- Tell it with the visuals: short titles, ≤ 3 bullets per slide, details in speaker notes.
- No repeated trade studies (launch site, parking orbit vs direct, GNC hardware): decisions only, trades in backup.
- No porkchop comparison; no ops / range-safety content in the main deck.
- Slide figures: `results/figs/slides/` (regenerate with `python scripts/slide_figs_launchperiod.py`, `python scripts/slide_figs_performance.py`, `python scripts/slide_figs_conops.py` and `python scripts/slide_figs_conops_blocks.py`); other figures
  from `notebooks/figs/` and `notebooks/`.

## Decisions so far

1. **TRAJ-PERF-004 (proposed, 2026-11-09):** "Following the loss of one stage-1 engine at or after T+35 s [TBR: q·α
   limit, mass budget], the launch vehicle shall complete TMI with ≥ 100 m/s left after TMI (the unmodelled-loss
   allowance is kept; the reserve may be spent)." The requirements sheet, row 49, still reads T+25 s / margin ≥ 0
   (2026-11-08 wording): update it only with Adi's OK.
2. **Requirements slide dropped;** PERF-004 wording sits on slide 9.
3. **Mass-budget gap (2026-11-09):** residuals, pressurant gas and restart chill-down are not booked in the sizing,
   the reserve or the model. R4 keeps all results as they are and states the gap, to be closed by final submission
   (slide 7; `docs/slides_R4_status_2026-11-09.md`, evening update).
4. **Pending:** pre-TMI checkout minimum (5 min now; 10 min TBR was tested, see slide 5) and separation timing (TECO +
   60 s now; TECO + ~5 min proposed).

---

## Slide 1: Title

Keep from R3. Update the date / review name to SDR R4.

---

## Slide 2: Overview

**Title:** Trajectory overview

**Visual:** keep the R3 layout (mission summary boxes or Earth–Mars graphic).

**On the slide:**

| Item | Value |
|---|---|
| Launch site | KSC LC-39A |
| Launch period | Apr 6 – May 23, 2033 (48 days); baseline Apr 6, 13:51 EDT |
| Transfer | Type I via 250 km circular parking orbit |
| Arrival (baseline) | Oct 1, 2033 (178 days) |
| C3 | 8.43 km²/s² baseline; vehicle sized at 11 |
| Margin (baseline) | +568 / +318 / +218 m/s |
| GNC | IMU + GPS |
| Requirements | 47 (25 perf/operational, 12 functional, 6 interface, 3 constraint, 1 environmental) |

**Speaker notes:** what this section covers: how we get from the pad to a Mars transfer, every day of the period,
with margin. Changes since SDR are on the next slide.

**Changed from R3:** arrival Sep 19 (165 d) → Oct 1 (178 d); requirements 26 → 47.

---

## Slide 3: Baseline decisions + SDR → now

**Title:** What changed since SDR

**Visual:** comparison table (left or full width); three small decision tiles above or beside it:
**KSC LC-39A** · **Type I + 250 km parking orbit** · **IMU + GPS**.

| Item | SDR (R3) | Now | Why it changed |
|---|---|---|---|
| Arrival | Sep 19, 2033 (165 d) | **Oct 1, 2033 (178 d)** | TOF rule set: minimum C3, transfer angle ≤ 170°. The shorter 165 d raised arrival v∞ 4.0 → 4.65 km/s. |
| DLA / RLA | −54.917° / 270.027° | **−54.601° / 269.243°** | Asymptote evaluated at the launch time, not 00:00. |
| Launch azimuth | 40.8° | **41.2°** (38.9° over the ground) | Follows the new DLA. Range limits use the ground azimuth. |
| Ascent losses | 1,658 m/s (sizing) | **1,530 m/s** simulated | 128 m/s below sizing; still fits with yaw + 100 m/s allowance (1,642). No resize. |
| Margin after TMI | "[TBD]%" | **+568 / +318 / +218 m/s** | Simulated, in m/s, with reserve and allowance as separate lines. |
| SECO-1 / TECO | T+434 s / T+1,113 s | **T+471 s / T+1,516 s** | Stage-2 sim; coast to TMI set by launch geometry (16 min). |
| Launch period | not defined | **Apr 6 – May 23, 48 days** | Opens when the azimuth clears 37° + 1.5°; closes when C3 > 11. |

**Speaker notes:**
- SDR estimates held up; the vehicle doesn't need resizing.
- R3 mixed cases: 165 d arrival with the 178 d asymptote. R4 is consistent.
- R3's SECO-1 / TMI times can't be traced to anything in the repo; present them as "now simulated".

**Likely questions:** "Why not keep 165 days?" (arrival v∞ +0.65 km/s for the spacecraft); "Why 250 km and not
200?" (restart-failure lifetime; 200 km is worth +98 m/s and is on the open-items list).

**Sources:** `results/AE443_LaunchPeriod_daily.csv`; Stage2Sim §8b; PorkchopPlots §9; OrbitCalcs §8.

---

## Slide 4: Launch period and daily windows

**Title:** Launch period and daily windows

**Visual:** two figures side by side (or margin figure large, window figure small):
- `results/figs/slides/slide_launchperiod_1_margin.png`: margin beyond reserve + allowance for every day.
- `results/figs/slides/slide_launchperiod_2_window.png`: daily window and optimal liftoff time.
- Optional third: `results/figs/slides/slide_launchperiod_3_azimuth.png` (pad, 37° limit, baseline 38.9°, Cape
  Hatteras, Bermuda).

**On the slide (≤ 3 bullets):**
- Apr 6 – May 23: positive margin every day (worst +184 m/s, Apr 26–28).
- 2–3 hour window every day (142–185 min).
- Opens at the 37° azimuth limit + 1.5°; closes at C3 = 11.

**Speaker notes:**
- **Period edges:** Apr 6 is the first day the ground azimuth (38.9°) clears the FAA 37° limit by the 1.5° hold. Apr 1–5
  fly 37.1–38.3°: possible with a range ruling. May 24 needs C3 11.07, above the 11 the vehicle is sized for.
- **Margin shape:** best day May 16 (+317 m/s, due-east launch); worst Apr 26–28 (+184 m/s).
- **Flight time:** 178–258 days; only Apr 6–20 (15 of 48 days) arrive within 200 days.
- **What sets the window edges:** ≤ 10 m/s margin cost vs the best time (team choice), the range azimuth limit, and
  ≥ 5 min coast to TMI. The window isn't instantaneous: an hour off the best time costs only a few m/s (inclination
  +0.9° at ±60 min on Apr 6).
- Baseline Apr 6: liftoff 13:51 EDT, window 12:35–14:57 EDT (142 min).

**Likely questions:** "Why the 1.5° hold?" (judgment pending the range's definition of the 37° limit); "Can the
window be longer?" (yes, by spending more margin: up to ~6 h in late May).

**Sources:** `results/AE443_LaunchPeriod_daily.csv`; LaunchPeriod §3–4b.

---

## Slide 5: CONOPS timeline

**Title:** Mission timeline (Apr 6 baseline)

**Visual:** `results/figs/slides/slide_conops_blocks.png` (white) or `slide_conops_blocks_dark.png`: nominal flow as
event blocks and checkout gates (◇ orbit check, restart go/no-go, burn check, S/C 1 clear), monochrome with phase
labels; two separation blocks. Times from Stage2Sim (`scripts/slide_figs_conops_blocks.py`). The Earth-view graphic
(`slide_conops.png`) moves to backup.

**On the slide:** the figure only (the gates show the checkouts the professor asked for). No-go branches not shown
(nominal flow only, decided 2026-11-09).

**Speaker notes:**
- **Checkout in the coast:** navigation update (GPS/IMU), health check and go/no-go, turn to burn attitude, propellant
  settling and engine chill-down for the restart.
- **Coast length is set by geometry:** the TMI burn must happen at the right point in the orbit. 14–18 min on most
  days; 6–10 min on May 14–17.
- **10 min minimum tested:** no effect Apr 6 – May 11. Windows shorten on May 12–14 and 18–20 (to ≥ 118 min). May 15–17
  move to an evening opportunity with one extra orbit (~89 min coast, no Δv cost). The period stays 48 days and the
  margins don't change.
- **Industry reference:** Mars launches coast 24–33 min between burns (Mars 2020, MAVEN, MRO on Atlas V);
  Perseverance separated 4.7 min after the second Centaur cutoff. Our 60 s separation placeholder is too short.
- Times from the Stage2Sim baseline; R3 had SES-1 184, SECO-1 434, TMI ~1,020, TECO 1,113 s.
- "Roll & pitch": the sim only models a pitch-over; drop "roll" or note that it isn't modelled.

**Likely questions:** "Is 16 min enough?" (shorter than flown Mars missions; checkout minimum 10 min TBR with
avionics/propulsion); "What happens if checkout fails?" (no TMI; vehicle stays in the 250 km parking orbit, the
reason 250 km was chosen).

**Sources:** Stage2Sim timeline; LaunchPeriod (coast); 10 min test run 2026-11-08 (not saved to `results/`).

---

## Slide 6: Ascent profile

**Title:** Ascent to parking orbit

**Visual:** `results/figs/slides/slide_ascent_profile.png` (altitude vs time). Optional:
`fig_stage2sim_5_acceleration.png` (6 g cap) as a small inset.

**On the slide:**
- Max-q 35.8 kPa at T+62 s (Mach 1.5, 11 km).
- MECO T+179 s at 93 km; insertion T+471 s into 250 × 250 km.
- Thrust acceleration capped at 6 g (RFP App. A3).

**Speaker notes:**
- Liftoff T/W 1.46. Mach 1 at T+49 s. Stage 1 throttles down at T+176.5 s to hold 6 g until MECO.
- MECO: 3,932 m/s inertial, flight-path angle 17°, 221 km downrange. 4 s staging coast.
- Stage 2: linear-tangent steering, 288 s burn; lateral steering acceleration ≤ 0.41 g (limit 2 g).
- Guidance: single pitch kick (1.36° at T+10 s) then gravity turn; stage 2 linear tangent.
- Checks against Lecture 12 rules of thumb: T/W, max-q time, time to orbit and gravity loss are all in range. Drag
  loss (25 m/s) is below the typical 100–200 because the vehicle is large and dense.
- Model: 3-DOF, C_D(Mach), no winds or dispersions.

**Likely questions:** "Is 35.8 kPa OK structurally?" (structures q / q·α limit is an open data ask); "Why so little
drag loss?" (high ballistic coefficient).

**Sources:** Stage2Sim (stage-1/stage-2 results, Lecture 12 checks, loads table).

---

## Slide 7: Margin and loss budget

**Title:** Δv budget and margin

**Visual:** `results/figs/slides/slide_dv_waterfall.png` (two panels side by side, 16 × 6.6 in): full budget with the
loss split on the left, margin layers on the right. Apr 6 baseline; the title also gives the worst-day margin (from the
LaunchPeriod CSV). Only Apr 6 has the full loss split from the sim.

**On the slide:** figure across the top; two text blocks below it, side by side.

*Left block: Where we stand*
- **Budget (Apr 6):** 13,186 m/s → 7,486 orbital speed + 1,542 losses + 3,591 TMI → 568 left (1,751 kg).
- **Sizing holds:** our losses + allowance = 1,642 m/s vs 1,658 m/s in Charlie's sizing.
- **Margin** (after TMI / beyond reserve / beyond reserve + allowance, m/s):
  - Apr 6 baseline: +568 / +318 / **+218**
  - Worst day (Apr 26–28): +534 / +284 / **+184**
  - C3 11 sizing point: +456 / +206 / **+106**

*Right block: What we hold back*
- **Reserve 250 m/s (≈ 736 kg):** flight-to-flight variation (Isp, mass, thrust); spent only on a bad day.
- **Allowance 100 m/s:** losses the sim doesn't model (trim, wind, guidance); spent every flight.
- **Engine-out** may spend the reserve, never the allowance (slide 9).
- **Gap:** residuals, pressurant gas and chill-down not yet booked (est. 230–610 m/s); closing by final.

**Speaker notes:**
- Losses to orbit: gravity 1,044 + drag 25 + steering 461 = 1,530 m/s, plus 12 m/s yaw penalty for the plane change.
- After insertion: 4,159 m/s available; TMI needs 3,590 m/s (C3 8.43), finite-burn loss < 1 m/s.
- Propellant left after TMI 1,751 kg → +568 m/s. Reserve 250 m/s = 736 kg → +318 m/s beyond it. Minus the 100 m/s
  unmodelled-loss allowance → +218 m/s.
- Sizing check: 1,530 + 12 + 100 = 1,642 m/s vs 1,658 in Charlie's sizing: the vehicle doesn't need resizing.
- Steering loss 461 m/s is an inertial-frame bookkeeping number (includes Earth-rotation effects); measured against
  air-relative velocity, steering is ≈ 19 m/s.

- Why the worst day differs: C3 9.7–9.8 → TMI +55–60 m/s; Δv available at insertion +20–25 m/s (likely the lower
  inclination, ≈ 51° vs 54.6°, giving more Earth-rotation help: inferred, not broken out in the CSV). Net −34 m/s.
- C3 11 is the RFP-traceable sizing case (band 8–11) and the tightest; the worst day is the toughest case flown in 2033.
- Gap estimate: stage 2 160–430 m/s (teammate: chill-down 32, pressurant gas 100–125, residuals 70–170); stage 1
  70–180 m/s (first cut: ullage gas at 2.5–4 bar / 150–250 K, residuals 0.21–0.53 % of load; assumed, not sourced).
  Model costs: 35 m/s per 100 kg unusable on stage 2, 3 m/s per 100 kg on stage 1.
- Adding stage-2 propellant does not close it: +1–3 m/s per tonne with the kick re-optimized (same engines, so stage 1
  loses thrust-to-weight). Levers: 200 km parking orbit (+98 m/s) or a resize with Charlie.

**Likely questions:** "So are you short on performance?" (possibly, by up to ~400 m/s if every estimate is high; it
hinges on tank gas conditions we don't have yet); "Why not add propellant?" (≈ +1–3 m/s per tonne); "Is the reserve
part of the 1,751 kg?" (yes, held inside the propellant at TECO; confirm with
Charlie); "Where does the 100 m/s come from?" (allowance for winds, trim, guidance: not modelled); "Why keep both?" (they cover different things: the allowance is consumed on every flight, the reserve only when the flight goes worse than predicted, so the engine-out map may spend the reserve but not the allowance).

**Sources:** Stage2Sim (final margin, loss budget, sizing check); LaunchPeriod daily CSV (per-day margin).

---

## Slide 8: Sensitivities

**Title:** What moves the margin

**Visual:** `results/figs/slides/slide_sensitivity.png` (16 × 5.6 in, same wide format as the waterfall).

**On the slide:** figure across the top; two text blocks below it, side by side.

*Left block: What drives the margin*
- **Stage-2 dry mass ±10 % (±547 kg):** −183 / +193 m/s, about 34 m/s per 100 kg.
- **Stage-2 Isp ±2 %:** ±168 m/s, about 23 m/s per second of Isp.
- **Stage 1 matters less:** Isp ±95, dry mass and thrust −42 to +76, drag ±8 m/s.
- **Fairing:** a 1,500 kg placeholder carried to orbit would cost 42 m/s.

*Right block: What it means*
- **All adverse at once (RSS ≈ 272 m/s):** inside the reserve on Apr 6 and the worst day; ~65 m/s over at C3 11.
- **Stage-2 mass is the number to watch:** mass growth there costs margin almost one-for-one.
- **Mass-budget gap (230–610 m/s)** is larger than any single bar on the chart.
- **Ranges are bounding, not 1σ;** the stage-1 thrust row carries ≈ ±40 m/s model error.

**Speaker notes (margin change, adverse / favourable, m/s):**

| Input (bounding, not 1σ) | Adverse | Favourable |
|---|---|---|
| Stage-2 dry mass ±10 % (±547 kg) | −183 | +193 |
| Stage-2 Isp ±2 % (±7.3 s) | −168 | +168 |
| Stage-1 Isp ±2 % (±6.8 s) | −95 | +95 |
| Stage-1 dry mass ±10 % (±1,608 kg) | −42 | +43 |
| Stage-1 thrust ±5 % | −42 | +76 |
| C_D ±20 % | −8 | +8 |
| Stage-2 thrust ±5 % | < 5 | < 5 |

- Per unit: 34 m/s per 100 kg of stage-2 dry mass; 23 m/s per second of stage-2 Isp. Stage-1 mass is cheap (2.6 m/s per
  100 kg).
- Worst stacked case: C3 11 + fairing + one stage-2 driver at its bound puts the margin at about the reserve
  (≈ 0 beyond reserve). That's the case to watch as stage-2 mass matures.
- Stage-1 thrust rows carry ≈ ±40 m/s model error (single-kick guidance); stage-2 rows are robust.
- RSS against margin beyond reserve: baseline 272 vs 318 (inside); worst day 272 vs 284 (inside by 12); C3 11 272 vs 206
  (exceeds by 66).
- The mass-budget gap (residuals, pressurant gas, chill-down; 230–610 m/s) is separate from the dry-mass row and larger
  than any single input: equivalent to ≈ 650–1,750 kg of stage-2 dry mass. The red reserve line moves right once it is
  booked. The dry-mass row is hardware growth; residuals and gas come out of the loaded propellant.

**Likely questions:** "Which number should mass properties watch?" (stage-2 dry mass: every 100 kg costs 34 m/s);
"Does the dry-mass row cover residuals?" (no: separate, and booked in the mass-budget gap on slide 7).

**Sources:** Stage2Sim (sensitivity and fairing cells).

---

## Slide 9: Stage-1 engine-out

**Title:** Engine-out after T+31 s still reaches Mars (matches the figure title, which the script sets from the CSV)

**Visual:** `results/figs/slides/slide_engineout_map.png`: margin left vs failure time and launch day, with the
T+35 s (TBR) requirement line. Red = less than 100 m/s left after TMI (allowance kept, reserve may be spent). Title and legend are on the figure; nothing else needed on it.

**On the slide:** figure across the top; two text blocks below it, side by side.

*Left block: What the map shows*
- **After T+31 s:** losing 1 of 3 engines still reaches Mars on every day, with the 100 m/s allowance kept (≈ 83 % of the burn).
- **After T+76 s:** all margin kept, reserve included.
- **Before ~T+20 s:** two engines can't lift the vehicle (T/W 0.98), so the mission is lost.
- **Re-planning is key:** holding the nominal gravity turn is fatal until ~T+110 s.

*Right block: How, and what it means*
- **How:** survivors at full thrust, stage 1 lofts (q·α ≤ 200 kPa·deg), stage 2 re-targets the same orbit and TMI.
- **Heritage:** flown on Saturn, Shuttle and Falcon 9; ours is harsher (one engine = 1/3 of thrust).
- **Caveat:** before the mass-budget gap is booked; the boundary moves later once it is.

**Speaker notes (in order):**
1. How to read it: x = launch day, y = when the engine fails. Colour = what's left after TMI once guidance re-plans.
   Only the red band, the first ~20–31 s, loses the mission (less than the 100 m/s allowance left).
2. Why the first ~20 s is fatal: liftoff T/W is 1.464 (Stage2Sim); on two engines that is 1.464 × 2/3 ≈ 0.98 < 1,
   so the vehicle can't climb until it burns off propellant.
3. What happens after the failure: the other two engines stay at 100 % (6 g cap); stage 1 lofts the trajectory
   within q·α ≤ 200 kPa·deg and α ≤ 20°; stage 2 re-solves to the same 250 km orbit and TMI. Clean shutdown assumed.
4. Re-planning is the key: holding the original gravity turn on two engines is fatal until ~T+110 s.
5. Heritage: guidance re-planning after an engine-out has flown on Saturn I SA-6, Apollo 6 and 13, Shuttle STS-51F
   and Falcon 9 CRS-1. Ours is harsher: one engine is 1/3 of stage-1 thrust (Falcon 9: 1/9), and the failure can
   come before max-q. [Examples from memory; cite before using on a slide.]
6. The dotted line is the proposed requirement (T+35 s, TBR): covers the worst day (T+31 s, Apr 26) with 4 s of pad.
   With margin ≥ 0 as the criterion the boundary would be T+22 s; we keep the 100 m/s allowance because the losses it
   covers happen on an engine-out flight too.
- ≈ 83 %: stage-1 burn ends at T+178.7 s; (178.7 − 31) / 178.7 ≈ 83 % (hand calculation from MECO and the boundary).
- Boundary interpolated between failure times 5 s apart: ±2 s.
- Latest fatal failure time across the 48 days: TMI ≥ 0 T+12–22 s; ≥ 100 m/s left T+19–31 s; beyond reserve T+32–52 s; beyond reserve +
  allowance T+45–76 s.
- Held gravity turn (no re-plan), across the period: T+108–112 s.

Robustness checks (backup table):

| Check | Result |
|---|---|
| Detection delay 1–2 s, α rate limit 2–5 °/s | < 1 m/s |
| Low-inclination day (May 16) | 4–9 m/s less loss; map interpolated in inclination, checked at Apr 28 to 0.2 m/s |
| Dense failure times | boundaries 1–2 s earlier than the coarse grid |
| Lookup-table guidance | within ~6 m/s after T+25 s with entries every ≤ 10 s |
| Aero normal force in the EOM (C_N = 2α + 13α²) | +17 m/s early; TMI boundary T+11–21 s (leaving it out was conservative) |
| **q·α ≤ 100 kPa·deg** | No orbit for failures at T+35–40 s (α capped ≈ 4°). TMI ≥ 0 only after **T+45 s** (vs T+22 s at q·α ≤ 200). Beyond reserve T+46–54 s. |

- Message: the boundary depends most on the structural q·α limit: the top data ask.

**Likely questions:** "Why T+35 s?" (covers the worst day, T+31 s with the 100 m/s allowance kept, at q·α ≤ 200,
with 4 s of pad); "What before T+35 s?" (abort / no TMI; not designed yet); "Gimbal enough?" (trim check vs 5.8° sim
limit open); "So a failure early on means you're done?" (only in the first ~20–31 s; after that the payload still gets
to Mars); "Does the mass-budget gap change this?" (yes, later boundary once booked; closing by final); "Would a
height-triggered pitch kick help?" (no: it only changes failures before the T+10 s kick, which are fatal anyway;
it is good practice for thrust dispersions).

**Sources:** `results/AE443_EngineOut_daily.csv`, `_variants.csv`, `_gapruns.csv`; EngineOutSteered §6b–6c;
requirements sheet row 49.

---

## Slide 10: Open items and next steps

**Title:** Open items: what's left, what it changes, who closes it

**On the slide (ranked, most important first):**

| # | Open item | Today we assume | If it changes | Ask (who · what) |
|---|---|---|---|---|
| 1 | **Mass budget** | 0 kg of residuals, tank gas and chill-down: burnout mass = dry mass (10,174 kg) | 35 m/s per 100 kg on stage 2, 3 m/s per 100 kg on stage 1 → est. 230–610 m/s vs a 184 m/s worst-day surplus | Propulsion · ullage pressure [bar] and gas temperature [K] at burnout, chill-down propellant [kg]. Charlie · residual fraction [% of load] per stage |
| 2 | **Structural q·α limit** | 200 kPa·deg for engine-out steering; nominal flight α = 0 (max-q 35.8 kPa) | At 100 kPa·deg engine-out TMI ≥ 0 only after T+45 s (vs T+22 s). 95th-percentile winds alone ≈ 350–390 kPa·deg unrelieved (est.) | Structures · allowable q·α [kPa·deg] and max-q [kPa] |
| 3 | **Pre-TMI checkout time** | 5 min minimum coast (placeholder); Apr 6 coast is 16 min | 10 min: May 12–14 and 18–20 windows shrink to ≥ 118 min; May 15–17 need an evening launch (~89 min coast). Margins unchanged | Avionics / propulsion · minimum SECO-1 → SES-2 time for nav update, health check, settling, chill-down [min] |
| 4 | **Parking altitude** | 250 km (restart-failure lifetime argument, not yet written down) | 200 km gives +98 m/s (≈ 2 m/s per km) toward item 1 | Team · required orbit lifetime after a failed restart, insertion dispersion → lowest altitude that meets them |
| 5 | **Range rulings** | 37° is a launch heading, held with 1.5° clearance; no stage-1 impact standoff | Apr 1–5 add 5 days (clear by only 0.1–1.3°). May 12–14 stage-1 impacts land 120–190 km from Bermuda | Range safety · how the 37° limit is applied; impact standoff from land |
| 6 | **Engine-out controllability** | Clean shutdown, no trim; 5.8° gimbal limit in sims (engine capability 15°) | One engine out puts thrust off-axis (ring radius ≈ 1.17 m); trim at max-q may exceed 5.8° and cap the steering | Aero · C_Nα and CP vs Mach. Layout · gimbal-pivot station, CG history |

**Speaker notes (done when …):**
1. **Mass budget:** done when the masses are booked in Stage2Sim and the margin beyond reserve + allowance is ≥ 0 on
   every day and at C3 11, or the team has chosen the fix (200 km and/or a resize with Charlie). Due by final.
2. **q·α:** done when PERF-004 has a fixed time and the engine-out map is rerun at that limit. The wind estimate is
   from a secondary source (AscentSim §J) and ignores load relief, but it already exceeds the 200 we assumed, so the
   limit may bind on nominal flight too, not just engine-out. T+45 s uses the margin ≥ 0 criterion; with slide 9's
   100 m/s floor it would be later.
3. **Checkout:** done when `MIN_COAST` is set, the launch-period table is rerun and May 16 has a valid time (it has none at
   10 min without the evening option). The period stays 48 days.
4. **Altitude:** done when the rationale is written and the altitude fixed; decide together with item 1.
5. **Range:** done when a powered-flight impact-point (IIP) trace is checked against land and the range has ruled on
   Apr 1–5 and the Bermuda days (accept, dogleg, or drop from the backup list). The Apr 6 track also passes ≈ 39 km from
   Cape Hatteras at ≈ 150 km altitude.
6. **Controllability:** done when the trim angle on the headline engine-out trajectories is shown ≤ 5.8°, or the steering
   is constrained to keep it there. Built in the stability / control notebook (also winds at max-q).

*Also tracking (backup):* fairing mass (1,500 kg placeholder costs ≈ 42 m/s) · two-spacecraft separation sequence
(TECO + 60 s placeholder) · instructor sign-off on 2033 as the "2034 opportunity" · TMI accuracy spec (TMI-003) ·
Monte Carlo dispersions (RSS of bounding sensitivities 272 m/s > 206 m/s beyond reserve at C3 11) · reserve held inside
TECO propellant (Charlie).

---

## Backup

- Trade studies from R3: launch site (KSC vs Vandenberg; "ΔV benefit 267 / 208 m/s" not verified against current
  code), parking orbit vs direct, GNC hardware.
- Ops / range: full launch-direction figure (`notebooks/fig_launchperiod_3_launch_direction.png`), stage-1 impact map
  (`fig_stage1impact_1_map.png`).
- Departure geometry (`fig_orbitcalcs_4`), C3 → TMI Δv (`fig_orbitcalcs_3`), parking-altitude cost (`fig_orbitcalcs_2`).
- Engine-out robustness table (slide 9); comparison with Charlie's code (Stage2Sim §8b–c).

## Leave out

- AscentSim build-up steps, max-q vs flown vehicles, DE421 vs DE440s, calendar-2034 check, burn-duration maths,
  reliability illustration. Tank pressure workbook: one line as a propulsion interface deliverable if needed.
