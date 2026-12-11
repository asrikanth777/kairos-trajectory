# Max-q·α design inputs for structures: trajectory side (for verification)

**From:** Trajectory / GNC (Adi Srikanth)
**To:** Structures (max-q·α limit, `MaxQ_Alpha_Limit_Assumptions.md`, 10 Dec 2026)
**Date:** 10 Dec 2026
**Status:** Preliminary. The numbers come from code (files in §9). Please check them against your model and reply on
the items in §8.

---

## 1. Summary

| Item | Value |
|---|---|
| **Design-wind max q·α (95 % KSC wind + gust, throttled vehicle)** | **347 kPa·deg** (headwind, T+54.8 s, 10.0 km, q 41.4 kPa, α 8.4°, Mach 1.49) |
| Same case, steady wind only (no gust) | 301 kPa·deg |
| Worst tailwind (95 % + gust) | 301 kPa·deg (T+50.5 s, q 30.9 kPa, α −9.7°, Mach 1.16) |
| 99 % headwind + gust (sensitivity) | 416 kPa·deg |
| Engine-out steering (stage 1, after a failure) | up to **200 kPa·deg** and α ≤ 20° (the optimiser uses both limits) |
| Your provisional limit | 550 kPa·deg (capability ≈ 580) |
| Margin, design wind vs 550 | factor 1.58 (factor about 1.3–1.4 against your gust-amplified 450–500) |

**Bottom line:** the design wind sits inside your provisional limit. **It is above** your current baseline case
(159 kPa·deg, 35 m/s placeholder wind). It is also above the 280–300 kPa·deg point where you found M/(PR) exceeds the
0.4 used in the orthogrid sizing. The closest case in your α sweep is the 10° row (350 kPa·deg). Please rerun at our
design-point state (§4) instead of the frozen t = 62 s state.

---

## 2. Vehicle and trajectory basis

| Item | Value | Note |
|---|---|---|
| Masses | Team budget 10 Dec 2026 (`LV Mass Costs Budget.xlsx`): S1 prop 339,660 kg, S1 dry 14,676 kg; S2 prop 110,337 kg, S2 dry 9,500 kg (incl. payload 4,312.65 + PAF 1,433.04 + He 55.5); fairing 175 kg | GLOW 474,348 kg; no mass growth allowance |
| Stage 1 engines | 3 × Raptor 3, 7.357 MN total, Isp 341.8 s (trajectory-averaged effective) | **Full-thrust mass flow 2,195 kg/s** |
| Max-q throttle | Stage 1 throttles to hold **q ≤ 35 kPa** (no wind), floor 40 %. Bucket T+42 to T+58 s, lowest 80 % | Decided 10 Dec 2026 (trajectory) |
| Aero | C_D(Mach) of our model, S_ref 15.90 m² (4.5 m diameter); C_D = 0.40 at Mach 1.49 | Point mass, axial drag only |
| Ascent | Finite pitch-over (Ares I style: constant rate from T+10 s to q = 150 psf, 6 s blend), then gravity turn | Rate re-optimised for this vehicle: 1.179 °/s |
| Pad / days | KSC LC-48; Apr 6, 2033 (baseline day) and Apr 28 (worst nominal margin in the period) | The two days agree to within 0.2 kPa·deg; values below are Apr 6 |
| Atmosphere | US Standard 1976 | |

---

## 3. No-wind states (replace the frozen t = 62 s state and the [PH] inputs)

| Quantity | Max q (no wind) | MECO | Your current value |
|---|---|---|---|
| Time | **T+57.6 s** | T+156.5 s | t = 62 s |
| Altitude | 11.0 km | 82.2 km | — |
| Mass | **353.0 t** | 135.9 t (stage 2 stack 120.0 t) | 347.6 t |
| Thrust | **7.006 MN (95 % throttle)** | 7.357 MN (100 %) | 7,357 kN |
| Mass flow | 2,090 kg/s at max q; 2,195 kg/s at full thrust | 2,195 kg/s | 2,044 kg/s [PH] |
| q | 35.0 kPa | ≈ 0 | 35 kPa |
| Mach | 1.49 | — | 1.5 |
| Drag (axial) | **223 kN** (C_D 0.40) | ≈ 0 | 111 kN (C_A 0.20) |
| Axial load factor n_x = (T − D)/(m g₀) | **1.96 g** | **5.52 g** | 2.13 g |
| Interstage axial load (stage-2 stack × n_x) | — | **6.50 MN ≈ 459 N/mm** (no bending, q ≈ 0) | not run |

Notes:
- 7,357 kN is the engine rating and does not depend on vehicle mass. At max q the engines are at 95 % because of the
  throttle.
- **MECO governs axial compression of the upper stack.** At max q the interstage carries about 250 N/mm; at MECO
  about 459 N/mm (your allowable is about 600 N/mm). The stage-2 tank walls see the same 5.52 g with full tanks.

---

## 4. Design-wind cases (stage 1, 95 % KSC wind, throttled vehicle)

State at the peak q·α of each case (Apr 6; Apr 28 within 0.2 kPa·deg):

| Case | q·α steady | **q·α with gust** | Time | Alt. | q | α | Mach | Mass | Thrust (throttle) | Drag | n_x | Max q in this wind |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Envelope 95 %, **headwind** | 301 | **347** | T+54.8 s | 10.0 km | 41.4 kPa | +8.4° | 1.49 | 358.5 t | 6.46 MN (0.88) | 264 kN | 1.76 g | 41.9 kPa |
| Synthetic 95 % (shear build-up), headwind, ref. 10.0 km | 304 | 343 | T+54.9 s | 10.0 km | 41.6 kPa | +8.3° | 1.50 | 358.4 t | 6.47 MN (0.88) | 264 kN | 1.77 g | 42.0 kPa |
| Envelope 95 %, tailwind | 258 | 301 | T+50.5 s | 8.5 km | 30.9 kPa | −9.7° | 1.16 | 366.6 t | 6.11 MN (0.83) | 189 kN | 1.65 g | 31.7 kPa |
| Synthetic 95 %, tailwind, ref. 8.5 km | 259 | 296 | T+50.8 s | 8.6 km | 30.8 kPa | −9.6° | 1.16 | 366.1 t | 6.14 MN (0.83) | 189 kN | 1.66 g | 32.7 kPa |

Percentile sensitivity (envelope, with gust, headwind / tailwind):

| Percentile | 50 % | 75 % | 90 % | **95 %** | 99 % |
|---|---|---|---|---|---|
| Headwind q·α [kPa·deg] | 214 | 266 | 315 | **347** | 416 |
| Tailwind q·α [kPa·deg] | 196 | 237 | 277 | **301** | 349 |

q·α along the ascent, envelope 95 % headwind (gust included at every altitude, so this is an envelope, not one
flight):

| T+ [s] | 30 | 35 | 40 | 45 | 50 | **55** | 60 | 65 | 70 | 75 | 80 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Alt. [km] | 2.9 | 4.0 | 5.3 | 6.8 | 8.4 | 10.1 | 11.9 | 13.9 | 16.1 | 18.5 | 21.0 |
| q [kPa] | 21.5 | 28.4 | 35.2 | 39.5 | 40.5 | 41.4 | 41.3 | 37.8 | 32.8 | 27.4 | 22.5 |
| α [deg] | 9.7 | 9.0 | 8.5 | 8.3 | 8.5 | 8.4 | 7.8 | 6.0 | 4.1 | 2.5 | 1.6 |
| q·α [kPa·deg] | 208 | 254 | 298 | 329 | 343 | **347** | 321 | 228 | 133 | 68 | 35 |
| Mach | 0.66 | 0.81 | 0.98 | 1.15 | 1.31 | 1.50 | 1.73 | 1.94 | 2.15 | 2.37 | 2.61 |

q·α stays above 200 kPa·deg from about T+30 s to T+65 s (Mach 0.66 to 1.9). This answers your open item 6: max-qα is
a plateau, not a single instant, and its mass, n_x and Mach differ from max q.

**The throttle is open-loop.** The wind run flies the no-wind throttle schedule. In a headwind, q therefore reaches
41.9 kPa, above the 35 kPa target. If the vehicle throttled on measured q, it would hold about 35 kPa and q·α would
drop to very roughly 290–300 kPa·deg (35 × 8.4°; estimate, not run).

Without the throttle (sensitivity): 372 kPa·deg (headwind, q 50.2 kPa, α 7.4°, Mach 1.69, n_x 2.04 g); max q in that
wind is 50.7 kPa.

---

## 5. Engine-out case (stage 1, one of three engines out)

- After a failure, stage-1 steering is optimised with limits **q·α ≤ 200 kPa·deg and α ≤ 20°**. In the runs that set
  the survivability boundary (failures at T+10 to T+60 s), the steering reaches both limits: peak q·α = 200 and peak
  α = 20°.
- Your low-q, high-α case (10 kPa, 20°, MS +0.76) covers this with linear aero. Nonlinear normal force at 20° is still
  open (your item 3).
- **Not yet covered:** gimbal trim with two engines. Thrust is 2/3 and off-axis, so the trim force at the thrust ring is
  well above the 107 kN of the three-engine case. Trajectory can supply gimbal angles; our earlier engine-out estimate
  was up to about 3.8° (old vehicle).
- Result we quote: with q·α ≤ 200, an engine failure at or after **T+35 s** (Apr 28, worst day) still delivers TMI with
  the full 100 m/s margin allowance. A tighter structural cap would move this later (α ≤ 10°: T+43 s).

---

## 6. Assumptions and limits on our side

| Assumption | Likely effect on q·α |
|---|---|
| Point mass, no attitude dynamics: α follows the wind instantly | Conservative (no filtering by vehicle response) |
| Open-loop attitude program, **no load relief**, no guidance correction in the wind | Conservative; load relief would lower q·α |
| Open-loop throttle schedule (q exceeds 35 kPa in a headwind) | Conservative against a closed-loop q throttle |
| In-plane wind only (head/tail along the trajectory); crosswind not run | A crosswind adds out-of-plane α (β); combine by your convention |
| Gust as an instantaneous α increment atan(G/V), 9 m/s (envelope) or 7.65 m/s with 0.85 correlation (synthetic) | Quasi-static; no dynamic amplification of the 1.9 Hz bending mode (your item 4) |
| Wind data: NASA/TM-2008-215633, KSC scalar envelope (Table 2-72), 99 % shears (Tables 2-77/78), §2.4.5 synthetic profile | Source |
| Axial drag only in the trajectory, no normal force on the trajectory itself | Small effect on α at these values |
| Constant Isp (no ambient-pressure thrust term) | Small |
| No mass growth allowance on the budget | Masses may grow |

---

## 7. Comparison with your inputs

| Your input | Your value | Ours | Effect on your margins (our view) |
|---|---|---|---|
| Design wind at max q | 35 m/s → α 4.54°, q·α 159 | 95 % KSC: **347** (headwind + gust) | Lower margins: design case moves from your 4.5° row to about your 10° row |
| State | frozen t = 62 s, 347.6 t, n_x 2.13 g | T+54.8 s, 358.5 t, n_x 1.76 g, q 41.4 kPa | Lower n_x reduces axial load (S1 LCH₄ is about 90 % axial, so its margin improves); higher q raises drag |
| S1 mass flow | 2,044 kg/s [PH] | 2,195 kg/s full thrust (2,090 at max q) | Propellant fill at max-qα: use our mass 358.5 t |
| Thrust | 7,357 kN "old trajectory" | 6.46 MN at the design point (88 %) | Lower axial load |
| Axial coefficient | C_A 0.20 at the nose | C_D 0.40 → 264 kN at the design point | More drag; partly offsets the lower n_x |
| Tank pressure for relief | 2.0 bar LOX / 2.5 bar LCH₄ (minimum) | Propellant-effects model: 5.5 / 5.0 bar abs (S1), 5.0 / 4.5 bar abs (S2); ambient ≈ 0.26 bar at 10 km | **Needs one agreed value** (see §8) |
| Payload | 2 × 2,054 kg | 4,312.65 kg (budget, PAY-ITEM-006) | Minor; please align |
| Geometry | CAD stations, 55.7 m | Our tank/CG code still uses the CDR sizing run (62.6 m); trajectory does not depend on length | We will move to your CAD stations if you confirm them (and the dome and gimbal-pivot stations) |

---

## 8. Requests (please verify / reply)

1. **Rerun your α sweep at the design point:** q 41.4 kPa, α 8.4° (q·α 347), mass 358.5 t, thrust 6.46 MN,
   n_x 1.76 g, Mach 1.49, T+54.8 s. Also the tailwind point (q 30.9 kPa, α −9.7°, n_x 1.65 g). Do the margins stay
   positive (your 10° row suggests S1 LCH₄ about +0.4, interstage about +0.7)?
2. **Check the trend of M/(PR):** the design point is above the 280–300 kPa·deg where it exceeds the 0.4 sizing
   assumption on the interstage and S1 LOX barrel. Does the orthogrid sizing need updating?
3. **Tank pressure:** which p_min is the design value: 2.0 / 2.5 bar, or the 4.5–5.5 bar abs in the propulsion hand
   calcs? It doubles or halves your pressure relief and changes our pressurant gas mass (lower pressure → less gas →
   more payload margin). Propulsion must also confirm the engine-inlet minimum.
4. **Pressure loss at max-qα:** is it a design case, and with which factor (your MS −0.07 at SF 1.4 at q·α 200)? A
   requirements decision for the team; we would treat it together with engine-out as a double failure.
5. **MECO axial case** (5.52 g; interstage 6.50 MN ≈ 459 N/mm, full stage-2 tanks) and **liftoff** (T/W 1.58, full
   tanks): please add both.
6. **Engine-out trim:** we will send gimbal angles and lateral force for the two-engine case if you want to add it.
7. **Gust amplification:** your dynamic load factor 1.1–1.3 on bending applied to 347 gives 380–450 kPa·deg
   equivalent, still under 550. Please confirm the factor you will carry.
8. **Throttle:** is open-loop (q up to 42 kPa in the 95 % headwind) acceptable for structures, or should we assume a
   closed-loop q limit (about 35 kPa in wind)?

---

## 9. Files (reproducible)

| File | Content |
|---|---|
| `scripts/maxqalpha_newbasis.py` | This study (vehicle, mission, cases) |
| `src/kairos/maxqalpha.py`, `src/kairos/wind.py` | Wind run and KSC wind model |
| `results/newbasis_2026-12-10/maxqalpha_cases.csv` | Every case: peak q·α and the flight state there |
| `results/newbasis_2026-12-10/maxqalpha_history.csv` | q, α, q·α vs time (no wind, worst headwind / tailwind) |
| `results/newbasis_2026-12-10/maxqalpha_states.csv` | No-wind max-q and MECO states |
| `scripts/engine_out_newbasis.py`, `results/newbasis_2026-12-10/engine_out_*.csv` | Engine-out runs (q·α ≤ 200, α ≤ 20°) |
