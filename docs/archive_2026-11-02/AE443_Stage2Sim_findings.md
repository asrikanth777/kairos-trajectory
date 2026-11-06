# AE443_Stage2Sim — review findings (2026-11-02, reviewer stage2sim)

Run: executes end to end in about 1 min 45 s; every existing assert passes. Printed outputs are **identical** to the reference run (`/tmp/chk_s2.ipynb`), so no computation changed. The executed notebook is 515 KB.
Independent checks: `work/stage2sim/indep.py` (hand formulas) and `run_{hw7,wgs,muonly,ronly}.py` (notebook code with other Earth constants).

## Validation
| Key number | Notebook | Independent check / source | Status |
|---|---|---|---|
| Margin after TMI / beyond reserve / beyond allowance | +573 / +323 / +223 m/s | c2·ln((m_dry+1,765)/m_dry) = 572.6; Fig 2 chain sums to 572.6 → 222.6, asserted in the notebook | OK |
| Reserve as propellant | 736 kg | 10,173.7·(e^(250/3,579.4) − 1) = 736.0 | OK |
| Loss closure L1 / speed-budget identity | resid −1.16 m/s; error +0.00 | Fig 2 closing term −1.16 m/s (the kick credit). Both are integration-consistency checks, not independent loss values | OK |
| Finite-burn loss, scaling | 0.89 m/s; ratio 3.99 vs t_b² 4.00 | Robbins-type estimate ΔV(n·t_b)²/24 ≈ 1.6 m/s (constant-acceleration form; same order) | OK |
| Throttle at TECO | 0.657 (floor 0.65) | 5 g·11,938.65 kg / 890.38 kN = 0.6575. Floor mass 11,803 kg, so only 136 kg of headroom. At C3 11, TECO mass 11,569 kg → 5.10 g at the floor. Dry stage at the floor → 5.80 g | OK, fragile |
| Yaw penalty v⊥²/(2ΔV) | 6.3 m/s | Exact √(ΔV²+v⊥²) − ΔV = 6.32 (ΔV 7,486). Cancelling v⊥ in stage 2 only (ΔV 3,829) → 12.3 m/s | OK (lower bound) |
| V_ROT = ωR cos φ sin β | 269.42 m/s | Identical to ωR cos i (cos φ sin β = cos i), β 41.21°; V⊥ 307.6 m/s | OK |
| Insertion orbit | 250.0000 × 250.0000 km | S3 | OK |
| Vehicle Δv 13,186 vs 13,180 | §8c | Stage-2 total 8,328.93 = ascent + 6.3 yaw (booked as propellant) + TMI + margin | OK |
| §8b ladder last row = baseline | +573.5 vs +573.5 | assert | OK |
| Charlie back-calculated (269 credit) | +204 | 203.6 by hand | OK |
| Max-q, MECO, SECO-1, TECO, coast | 35.75 kPa at 62.1 s (M 1.50); 180.2 s / 94.6 km; 472.1 s; 25:20.4; 16.0 min | Brief baseline list | OK |
| Margin vs altitude 185 / 200 / 220 / 250 / 300 km | +696 / +671 / +634 / +573 / +460 | Brief baseline list | OK |
| HW7 vs WGS-84 constants | Gap 15 said "< 1 m/s" | Notebook re-run with WGS-84 μ and R: margin +0.21 m/s (R +0.22, μ −0.01), max-q +5 Pa, kick 1.360 | OK (now quantified) |
| Assumption 13 "ΔV ≈ 7,515 m/s" | header | 7,755 − 269 = 7,486; 7,515 is the 200 km value | STALE, fixed |
| Kick 1.359° (§5) vs 1.360° (§9, elsewhere) | — | Two optimiser runs with different brackets and xatol 2e-3. Margin curvature ≈ −4,350 m/s/deg², so 0.001° is worth < 0.01 m/s | Cosmetic; note added, quote 1.36° |

## Bugs and issues (none change a headline number)
1. **Low — the yaw penalty is a lower bound.** The 6 m/s assumes the yaw is spread over the whole ascent. Stage 1 flies at α = 0 to the air, and the air carries the same ~308 m/s out-of-plane velocity, so in practice the cancellation happens in stage 2: ≈ 12 m/s. The margin effect is about −6 m/s. Gap 6 wording updated; the number is unchanged.
2. **Medium (design) — the throttle floor is the real limit, not 6 g.** The `thr2 >= 0.65` assert passes by 0.007. Any day with higher C3, or any use of the reserve, puts the Archimedes on its floor. Acceleration then exceeds the 5 g cap, up to 5.8 g at dry. That is inside 6 g with only 0.2 g left. LaunchPeriod / C3 11 runs would trip this assert if it is reused there.
3. **Low — the closure checks are tautological in part.** L1 and the speed budget verify integration consistency (EOM projected on the velocity), not the loss physics. They are fine as numerical checks, but the report should not present them as validation of the loss values.
4. **Cosmetic.** The §10 Gap table starts at #2. The §6 print still says "OrbitCalcs placeholder 20 deg" (OrbitCalcs now uses 15.5°). The 1 g transient margin under the 5 g cap is a judgment call (assumption 2).

## Figures (none before → 4 new; 200 dpi PNGs in `out/figs/`)
1. `fig_stage2sim_1_flight_profile`: "Liftoff to TMI cutoff in 25 minutes". Altitude vs time with stage 1, stage 2, coast and TMI, plus 5 events.
2. `fig_stage2sim_2_dv_waterfall`: "The vehicle closes with 223 m/s to spare". Inertial waterfall 13,186 → orbit speed, losses, TMI → 573 → reserve → allowance → 223, with a zoom panel on the margin. The closure is asserted (< 2 m/s).
3. `fig_stage2sim_3_loads_timeline`: q(t) and T/m on a shared, broken time axis. Shows max-q 35.8 kPa, the 5 g cap, the 6 g limit and TMI throttle 0.657.
4. `fig_stage2sim_4_margin_vs_altitude`: "250 km costs ≈ 100 m/s vs 200 km". Uses the §9 rows, marks the baseline with a star, and draws the reserve and reserve + allowance lines.

Plotting cells sit after §7, so Stage1Impact's `exec` loop (it stops at `B`) never reaches them. `%config` is called through a `get_ipython()` guard.

## Open items for the author
- Write down why 250 km was chosen (≈ 100 m/s; Gap 2).
- Decide on the yaw-penalty basis (6 vs 12 m/s), or fly a 3-D ascent.
- Get the Archimedes throttle floor confirmed. Decide the cap/floor policy when TECO mass < 11.8 t, and check C3 11 with the reserve used against Appendix A.
- Switch to WGS-84 together with the other notebooks (+0.2 m/s; immaterial).
