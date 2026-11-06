# AE443_AscentSim — review findings (2026-11-02)

Runs end to end (51 cells, all asserts pass, 349 KB). Independent checks: `work/ascentsim/checks/indep.py` (own US76 + `solve_ivp` adaptive integration, own burn-time algebra).

## Validation table
| Key number | Notebook | Independent check / source | Status |
|---|---|---|---|
| Step 0 HW7 reproduction | max diff 0.0 over 9 histories | assert `worst == 0.0` | OK |
| Integrator order (exact vertical burn) | Euler 0.998, RK4 4.002 | theory 1 / 4; Fig 1 | OK |
| MECO convergence order (Kairos s1) | Euler 1.00, RK4 3.96 | Richardson | OK |
| Isp1 / Isp2 | 341.80 / 365.00 s | rocket eq. from Charlie's Δv | OK |
| Burn time s1 / s2 | 178.69 / 382.38 s | Charlie 178.723 / 382.529 | OK (−0.03 / −0.15 s; explained by T/W₀ given to 3 decimals; g₀ 9.81 does not explain it) |
| Burnout throttle s1 / s2 | 0.962 / 0.672 | Charlie 0.962 / 0.673 | OK |
| US76 table values | ≤ 1.9e-5 rel. | published layer bases; own US76 | OK |
| Exponential density error at 11 km | −20.4 % | own US76 | OK |
| Max-q baseline (kick 1.357°) | 36.31 kPa, 62.4 s, 11.02 km, M 1.514, γ 55.9° | `solve_ivp` rtol 1e-10: 36.310 kPa, 62.40 s, 11.019 km, M 1.514 | OK |
| Agreement with Stage2Sim | 36.31 | Stage2Sim I1 (Earth-relative, kick 1.357): 36.3095 | OK, but Stage2Sim **reports 35.8 kPa** (inertial, kick 1.360) — now stated in header, F2, G, I, figure |
| Load factor at max-q | (T−D)/(m g₀) = 1.936 g | hand: 1.936 | OK |
| MECO | T+178.7 s, 3,708 m/s, 85.6 km, γ 14.1° | Stage2Sim MECO T+180.2 s / 94.6 km (5 g cap, inertial, 250 km kick) | Different model, documented |
| Section I sensitivity rows | 34.5, 33.7, 33.2 kPa; kick sweep 33.7/35.6/39.8 | not computable in-notebook | **NOT REPRODUCED** (now flagged per row) |
| Section J wind α table | V 440.5, q 35.35, γ ≈ 60° | baseline V 446.7, q 36.31, γ 55.9° → 10.4°/9.5°/10.6°, 379/346/387 kPa·deg, in-plane −17 % | STALE (annotated) |
| Section H roll azimuth | 40.8° | baseline 41.2° inertial / 38.9° ground | STALE (fixed wording) |

## Bugs and issues
1. **Medium — misleading cross-reference.** Print said baseline 36.31 kPa "agrees with Stage2Sim"; Stage2Sim's reported max-q is 35.8 kPa. 36.31 only matches Stage2Sim's I1 frame-check row. Message and prose reworded; no number changed.
2. **Medium — mixed reproducibility in Section I.** Table mixed computed and uncomputed rows under a "not re-computed" caption; the ranking claims (trajectory shape up to +13 %, SL thrust −2 to −3 %) rest on the non-reproducible rows. Added a "Reproduced here?" column. Author should either add the SL-thrust/kick-sweep runs or drop them.
3. **Low — header wording.** "Exponential understated max-q by 25 %" → it understates by 20 % (US76 is 25 % higher). Fixed.
4. **Low — HW7 load factor double count** (n = (a+g)/g₀): plausible as described, but HW7 cell 2.3.6 is not in the sources, so I could not verify it. Note that if HW7's `a` is dV/dt (with −g sin γ), the correct sensed form is (a + g sin γ)/g₀, not (a+g)/g₀.
5. **Low — legacy constants in K:** LAT 28.5° (LC-39A ≈ 28.61°, 0.05° effect on azimuth), i = 55°, 200 km, HW7 Earth constants (R 6378 km, μ 3.986e14; Gap 12). Annotated, not changed (Stage2Sim keeps them on purpose).
6. Note: the HW7-environment row (28.3 kPa) is the Kairos vehicle with HW7's atmosphere/C_D, not the HW7 vehicle (HW7 itself: 20.2 kPa).

## Figures (notebook had none)
- **Fig 1 (detail, `detail=True`)** integrator_order: RK4 is 4th order, Euler 1st.
- **Fig 2** atmosphere_error: HW7's exponential atmosphere is 20 % too thin exactly in the max-q band (7.4–13.7 km).
- **Fig 3** maxq_buildup: only the atmosphere upgrade mattered (+25 %); C_D(Mach) −2 %, flatter kick +4 %; Saturn V 30.2–37.5 kPa band; Stage2Sim's 35.8 kPa as the quote line.
- **Fig 4** stage1_profile: altitude / speed / q on a shared time axis, events (kick, Mach 1, max-q, 6 g throttle, MECO) marked once.

## Open items for the author
- Re-run or delete the Section I non-reproduced rows; add the Saturn V S-IC validation case (Gap 11).
- Re-do Section J wind table at the Stage2Sim baseline (35.8 kPa, its V and γ) once the primary wind source is in hand.
- Gap 4 (stage-1 Isp: vacuum vs effective) and Gap 2 (payload in stage-2 dry mass) still dominate every max-q and margin number.
