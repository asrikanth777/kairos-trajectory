# SDR R4 Presenter Cheat Sheet — Trajectory & GNC

Nov 10, 2026 · Adi Srikanth

Six slides: overview, changes since SDR, CONOPS, launch window, margin, sensitivities. Margins are always given as three numbers: **after TMI / beyond the 250 m/s reserve / beyond reserve + 100 m/s allowance**.

## 1. Overview

**Say:** We get the 4,313 kg payload from the pad to a Type I Mars transfer on every day of a 48-day period, with margin.

| Item | Value |
| --- | --- |
| Launch site | LC-48 on the CONOPS figure; analysis and outline use LC-39A (see Questions) |
| Launch period | Apr 6 – May 23, 2033 (48 days); baseline Apr 6, liftoff 13:51 EDT |
| Transfer | Type I via a 250 km circular parking orbit |
| Arrival (baseline) | Oct 1, 2033 (178 days) |
| C3 | 8.43 km²/s² baseline; vehicle sized at 11 (RFP band 8–11) |
| Margin (Apr 6) | +568 / +318 / **+218 m/s** |
| GNC | IMU + GPS |
| Requirements | 47 (25 perf/ops, 12 functional, 6 interface, 3 constraint, 1 environmental) |

**Changed from R3:** arrival Sep 19 (165 d) → Oct 1 (178 d); requirements 26 → 47.

## 2. Changes from SDR

**Say:** The SDR estimates held up and the vehicle doesn't need resizing. What changed is that everything is now simulated and consistent.

| Item | SDR (R3) | Now | Why |
| --- | --- | --- | --- |
| Arrival | Sep 19 (165 d) | **Oct 1 (178 d)** | Minimum C3 with transfer angle ≤ 170°. 165 d raised arrival v∞ 4.0 → 4.65 km/s |
| DLA / RLA | −54.917° / 270.027° | **−54.601° / 269.243°** | Asymptote evaluated at launch time, not 00:00 |
| Launch azimuth | 40.8° | **41.2°** (38.9° over the ground) | Follows the new DLA; range limits use the ground value |
| Ascent losses | 1,658 m/s (sizing) | **1,530 m/s** simulated | 128 m/s below sizing; with yaw + allowance 1,642 still fits |
| Margin after TMI | "[TBD]%" | **+568 / +318 / +218 m/s** | Simulated; reserve and allowance shown separately |
| SECO-1 / TECO | T+434 s / T+1,113 s | **T+471 s / T+1,516 s** | Stage-2 sim; 16 min coast set by geometry |
| Launch period | not defined | **Apr 6 – May 23, 48 d** | Opens at 37° + 1.5° azimuth hold; closes when C3 > 11 |

- R3 mixed cases (165 d arrival with the 178 d asymptote). R4 is consistent.
- R3's SECO-1 and TMI times can't be traced to anything; call them "now simulated".

**If asked:**

- *Why not keep 165 days?* It costs the spacecraft +0.65 km/s of arrival v∞.
- *Why 250 km, not 200?* Lifetime after a failed restart: tumbling, 2–5 weeks at 250 km vs 3–5 days at 200 km across 2033 solar activity (NRLMSIS; `docs/lifetime_solar_2026-11-18.md`). 200 km is worth +98 m/s and is on the open-items list.

## 3. CONOPS

**Say:** Nominal flow on Apr 6, three phases, with a checkout gate before each irreversible step. No-go branches aren't shown.

1. **Lift-off** T+0 s. Liftoff T/W 1.46; single pitch kick 1.36° at T+10 s, then gravity turn.
2. **Max-q** T+62 s, 35.8 kPa (Mach 1.5, 11 km).
3. **MECO + staging** T+179 s at 93 km. Stage 1 throttles at T+176.5 s to hold 6 g.
4. **SES-1 / fairing** T+183 s / T+201 s.
5. **SECO-1** T+7:51 into 250 × 250 km. ◇ Orbit check.
6. **Coast + checkout**, 16 min. Nav update (GPS/IMU), health check, **stack reorients to TMI burn attitude**, propellant settling, engine chill-down. ◇ Restart go/no-go.
7. **TMI burn** T+23:52 → T+25:16, C3 8.43 km²/s². ◇ Burn check.
8. **Separation S/C 1** T+26:16 (TECO + 60 s). ◇ S/C 1 clear.
9. **Separation S/C 2** T+31:16 (S/C 1 + 5 min).

- Coast length is set by geometry (TMI must happen at the right point in the orbit): 14–18 min most days, 6–10 min on May 14–17.
- A 10 min checkout minimum was tested: no change Apr 6 – May 11. May 12–14 and 18–20 windows drop to ≥ 118 min; May 15–17 move to an evening launch with one extra orbit. Period and margins unchanged.
- Reference: Mars 2020, MAVEN and MRO coasted 24–33 min between burns. Perseverance separated 4.7 min after the second cutoff.
- The reorientation is the stage turning the whole stack, not the spacecraft. Say "stack".
- The sim models only a pitch-over. Don't say "roll".

**If asked:**

- *Is 16 min enough?* Shorter than flown Mars missions. Minimum checkout of 10 min is TBR with avionics and propulsion.
- *What if checkout fails?* No TMI. The vehicle stays in the 250 km orbit, which is why 250 km was chosen. Next opportunity is one orbit later (+90 min coast).
- *Separation timing?* TECO + 60 s and the 5 min gap are placeholders. Industry practice suggests ~5 min after TECO.

## 4. Launch window

**Say:** 48 days, positive margin every day, and a 2–3 hour window every day.

| Item | Value |
| --- | --- |
| Period | Apr 6 – May 23, 2033 (48 days) |
| Worst day | Apr 26–28 (tie): +184 m/s beyond reserve + allowance, C3 9.68 |
| Best day | May 16: +317 m/s, due-east launch (90°) |
| Daily window | 142–185 min |
| Baseline Apr 6 | Liftoff 13:51 EDT; window 12:35–14:57 EDT (142 min) |
| C3 range | 8.43–10.83 km²/s² |
| Flight time | 178–258 days; only Apr 6–20 (15 days) arrive within 200 days |

- **Opens Apr 6:** first day the ground azimuth (38.9°) clears the FAA 37° limit by the 1.5° hold. Apr 1–5 fly 37.1–38.3° and need a range ruling.
- **Closes May 23:** May 24 needs C3 11.07, above the 11 the vehicle is sized for.
- **Window edges:** ≤ 10 m/s margin cost vs the best time (team choice), the azimuth limit, and ≥ 5 min coast to TMI. An hour off the best time costs only a few m/s.

**If asked:**

- *Why the 1.5° hold?* Judgment, pending the range's definition of the 37° limit.
- *Can the window be longer?* Yes, by spending margin: up to ~6 h in late May.
- *Why is late April worst?* Higher C3 (TMI +55–60 m/s), partly offset by more Earth-rotation help (inferred). Net −34 m/s vs Apr 6.

## 5. Margin

**Say:** After TMI we have 568 m/s left on Apr 6, and still 106 m/s beyond reserve and allowance at the C3 11 sizing point. A mass-budget gap is not yet booked.

| Case | After TMI | Beyond reserve | Beyond reserve + allowance |
| --- | --- | --- | --- |
| Apr 6 baseline (C3 8.43) | +568 | +318 | **+218** |
| Worst day Apr 26–28 | +534 | +284 | **+184** |
| C3 11 sizing point | +456 | +206 | **+106** |

All values m/s.

- **Budget (Apr 6):** 13,186 m/s total → 7,486 orbital speed + 1,542 losses + 3,591 TMI → 568 left (1,751 kg propellant).
- **Losses to orbit:** gravity 1,044 + drag 25 + steering 461 = 1,530 m/s, plus 12 m/s yaw penalty.
- **Sizing holds:** 1,530 + 12 + 100 = 1,642 m/s vs 1,658 in Charlie's sizing. No resize.
- **Reserve 250 m/s (≈ 736 kg):** covers flight-to-flight variation; spent only on a bad day.
- **Allowance 100 m/s:** losses the sim doesn't model (trim, winds, guidance); spent every flight.
- **Gap:** residuals, pressurant gas and restart chill-down aren't booked anywhere: est. 230–610 m/s. Closing by final.

**If asked:**

- *Are you short on performance?* Possibly, by up to ~400 m/s if every gap estimate is high. It depends on tank gas conditions we don't have yet.
- *Why not add propellant?* About +1–3 m/s per tonne; stage 1 loses T/W. Levers are 200 km parking orbit (+98 m/s) or a resize.
- *Is the reserve inside the 1,751 kg?* Yes, held in the propellant left at TECO (confirming with Charlie).
- *Why keep both reserve and allowance?* They cover different things: the allowance is used every flight, the reserve only when a flight goes worse than predicted.
- *Drag only 25 m/s?* Large, dense vehicle, high ballistic coefficient.
- *Steering 461 m/s seems high?* Inertial-frame bookkeeping, including Earth rotation. Measured against air-relative velocity it's about 19 m/s.

## 6. Sensitivities

**Say:** Stage-2 dry mass and Isp drive the margin. Every 100 kg on stage 2 costs 34 m/s. Stage 1 matters much less.

| Input (bounding, not 1σ) | Adverse (m/s) | Favourable (m/s) |
| --- | --- | --- |
| Stage-2 dry mass ±10 % (±547 kg) | −183 | +193 |
| Stage-2 Isp ±2 % (±7.3 s) | −168 | +168 |
| Stage-1 Isp ±2 % (±6.8 s) | −95 | +95 |
| Stage-1 dry mass ±10 % (±1,608 kg) | −42 | +43 |
| Stage-1 thrust ±5 % | −42 | +76 |
| C_D ±20 % | −8 | +8 |
| Stage-2 thrust ±5 % | < 5 | < 5 |

- **Per unit:** 34 m/s per 100 kg of stage-2 dry mass; 23 m/s per second of stage-2 Isp; 2.6 m/s per 100 kg of stage-1 dry mass.
- **Fairing:** a 1,500 kg placeholder carried to orbit costs 42 m/s.
- **RSS of all adverse ≈ 272 m/s** vs margin beyond reserve: Apr 6 318 (inside), worst day 284 (inside by 12), C3 11 206 (over by 66).
- **Worst stacked case:** C3 11 + fairing + one stage-2 driver at its bound puts the margin at about the reserve.
- **Mass-budget gap (230–610 m/s)** is bigger than any single bar: equivalent to ≈ 650–1,750 kg of stage-2 dry mass.
- **Model limit:** stage-1 thrust rows carry ≈ ±40 m/s model error (single-kick guidance). Stage-2 rows are robust.

**If asked:**

- *Which number should mass properties watch?* Stage-2 dry mass: 34 m/s per 100 kg.
- *Does the dry-mass row cover residuals?* No. Residuals and gas come out of the loaded propellant and sit in the mass-budget gap.
- *Why not a Monte Carlo?* Ranges are bounding for now. Dispersions are on the tracking list.

## Questions that cut across slides

- *Launch site?* **Resolve before presenting.** The CONOPS figure says LC-48; the outline, the overview table and all analysis use LC-39A. LC-48 is KSC's small-launcher pad. The latitude is nearly the same, so the numbers barely move, but the deck should name one pad.
- *What about engine-out?* Not in this talk. Short answer: after T+31 s, losing 1 of 3 engines still reaches Mars on every day with the 100 m/s allowance kept. Proposed requirement T+35 s (TBR on the q·α limit).
- *Is 35.8 kPa max-q OK?* The structural q / q·α limit is an open data request to structures.
- *Why 2033 for the "2034 opportunity"?* The departure season opens spring 2033. Instructor sign-off in writing is still open.
- *What isn't modelled?* Winds and dispersions, missed-pass TMI, impact-point trace (Cape Hatteras), Bermuda days. Orbit lifetime: NRLMSIS with a 2033 solar-activity bracket since 2026-11-18 (constant mass, circular decay).

**Sources:** `docs/slides_R4_outline.md`; `results/AE443_LaunchPeriod_daily.csv` (period, worst/best day, windows, flight time checked 2026-11-10); Stage2Sim (timeline, loss budget, sensitivities); `scripts/slide_figs_conops_blocks.py` (CONOPS figure).
