# Propellant-system effects from the propulsion hand calcs (2026-12-07)

Source: `data/inputs/Kairos_Propulsion_HandCalcs_2026-12-07.xlsx` (propulsion, received 2026-12-07; copied read-only
from the repo root). Code: `kairos.prop_effects`, `Vehicle.with_unusable`, `Vehicle.s2_coast_dump_kg` (used in
`flight.fly`), `scripts/prop_effects.py` -> `results/AE443_PropEffects.csv`. Tests: `tests/test_prop_effects.py`.
**Not in the baseline:** `baseline_vehicle()` is unchanged; the effects are an opt-in variant (`prop_effects.apply`)
until Adi decides.

## What in the sheet reaches the trajectory

| Sheet item | Trajectory effect | Booked as |
|---|---|---|
| Autogenous GOX / GCH4 (E5; Flow!B17:D18) | Propellant tapped off as pressurant stays in the tanks: loaded, never burned | Unusable mass at burnout (S1 1,884 kg, S2 578 kg on the budget loads), GLOW fixed |
| Chilldown before TMI (E27; Coast_Restart!B31) | 26.5 kg dumped before TMI ignition | Mass removed at the end of the coast |
| Coast boil-off (E30; Boiloff!D52:E53) | 0 with closed tanks (sheet: stays below boiling); 18.8 kg if vented, 16 min | Sensitivity only |
| S1 LOX pad boil-off (Boiloff!C16, 13,056 kg/h) | Lost only between end of topping and liftoff (cutoff not in sheet) | Sensitivity: 1 min |
| Foam 131.6 kg, COPV 137 kg, helium 42 kg | Already in the budget (PRP-ITEM-006 132, -010 128.6, -011 42) | Nothing added (COPV +8.7 kg vs budget, not booked) |
| Fill, pad chill, LCH4 hold, bulkhead, RCS impulse | Ground ops / sizing; RCS helium is inside the booked 42 kg | Not trajectory |

## Model and assumptions

Gas per kg of liquid drained, f = C·p / (ρ R T) (sheet E5): S1 LOX 0.377 %, S1 LCH4 1.150 %, S2 LOX 0.343 %,
S2 LCH4 1.035 % (sheet inputs, sourced). On the sheet's own Charlie-era loads the module reproduces Flow!B17/B18 and the
S2 burn-1 + TMI sums exactly (test).

1. **Engine thrust and Isp unchanged by the tap-off** (inferred: the 341.8 / 365.0 s are taken to be rated with the
   tap-off). Then booking the gas as unburned mass is exact: the tap-off returns to the vehicle as gas, the mass
   history is unchanged, only burnout comes earlier. If propulsion's Isp excludes the tap-off, there is an additional
   ≈ 0.5 % Isp-equivalent loss (not modelled).
2. **Load biased so both tanks run dry together** (inferred). The gas O/F (S1 ≈ 1.18, S2 ≈ 1.0) is far from the
   engine's (3.6 / 3.0), so a load at the engine O/F strands 2,078 kg S1 LOX and 578 kg S2 LOX on top of the gas
   (sensitivity `load_at_engine_mr`). Propulsion sets the loaded O/F: question below.
3. Gas scales with the budget loads (S1 347,274 / S2 112,520 kg) at the sheet's pressures, temperatures and collapse
   factors (same equation; the sheet's loads are Charlie-era).
4. Gas refers to the propellant burned, as the sheet does; the whole stage load is treated as drainable (the margin
   propellant would also need pressurant if burned).
5. Closed (unvented) S2 tanks in the coast, as the sheet's design. Helium repress gas stays aboard (inside the 42 kg).
6. Reserve 250 m/s and allowance 100 m/s unchanged; the effects lower the margin after TMI (see "the reserve").
7. Pitch-over rate re-optimised per run; fairing drop time fixed (23.86 s after S2 ignition).

## Results (`results/AE443_PropEffects.csv`, run 2026-12-07)

Margin triple [m/s] after TMI / beyond reserve / beyond reserve + allowance:

| Case | Today | All effects | Δ |
|---|---|---|---|
| Apr 6 (C3 8.43) | +682 / +432 / +332 | **+416 / +166 / +66** | −266 |
| Apr 26 worst day (C3 9.68) | +649 / +399 / +299 | **+382 / +132 / +32** | −266 |
| C3 11 (sizing point) | +569 / +319 / +219 | **+303 / +53 / −47** | −266 |

Breakdown (same on every case): S2 gas −208.4, S1 gas −54.9, chilldown −3.0 m/s (additive). Per kg: S2 ≈ 0.36 m/s,
S1 ≈ 0.03 m/s, as in the 2026-11-18 residual study.

Sensitivities (Δ after TMI vs today, Apr 6): collapse factors 1.2 / 2.0: −216 / −353; vented coast: −269; 1 min pad
LOX boil-off: −269; **load at engine O/F: −522** (beyond reserve −90).

Timeline: MECO T+157.4 s (−0.8 s), SECO-1 T+526.2 s (+1.1 s), TECO T+25:47; pitch rate 1.0336 °/s; max-q 40.5 kPa.

## The reserve

Since 2026-11-18 the 250 m/s is the flight-performance reserve for dispersions, with residuals and the like on top
(`docs/reserve_vs_residuals_2026-11-18.md`), and the 100 m/s allowance is the unmodelled-loss bucket. The pressurant gas
is a deterministic loss, not a dispersion, so in that bookkeeping it comes out of the margin after TMI. The triple above
shows exactly that, and the buckets stay the same size. If the effects are taken *out of the reserve* instead, the
reserve left for dispersions is 250 − 266 < 0: they don't fit in it. The tornado RSS (265 m/s) and the MC
(P(< reserve + allowance)) were sized against the full 250 + 100.

**Decision (Adi, 2026-12-10): the effects come out of the 250 m/s reserve.** Baseline vehicle unchanged (effects not
in `baseline_vehicle()`), so the quoted triple stays (Apr 6 +682 / +432 / +332). Consequences, from the existing runs:
- The effects (central 266 m/s; 216–353 over the collapse bracket) exceed the reserve by 16 m/s (−34 to +103), so no
  reserve is left for dispersions.
- Dispersions then come out of the allowance and the margin beyond it. Reopt MC 3σ spread 3 × 87.6 = 263 m/s
  (`AE443_DispersionsPO_summary.csv`); the tornado RSS is 265. Basis (assumed by Claude, Adi 2026-12-10 "go with what
  you would assume"): 3 × SD rather than the sample 0.135th percentile (682 → 440, 242 m/s; rests on 1–2 of 1,000
  samples), reopt policy with tornado bounds read as 3σ. The fixed policy (7 % no orbit) is the pessimistic bracket,
  pending the Raptor 3 thrust dispersion. Equivalent check: beyond allowance minus 3σ dispersion
  = Apr 6 +332 − 16 − 263 = +53; C3 11 +219 − 16 − 263 = **−60**.
- This reverses the 2026-11-18 framing (reserve = dispersions only); `docs/reserve_vs_residuals_2026-11-18.md` is
  superseded on that point.

## Questions for propulsion

- Do the 341.8 / 365.0 s Isp values include the autogenous tap-off?
- Loaded O/F: biased for the pressurant (assumed here) or at the engine O/F (−256 m/s more)?
- Collapse factors 1.4 / 1.6 are "best guess": basis? (1.2–2.0 spans −216 to −353 m/s.)
- When does LOX topping stop before liftoff? (≈ −3 m/s per minute on S1.)
- Sheet inputs are Charlie-era (S1 392,128 / S2 94,066 kg, burn times 178.7 / 287.9 / 84.5 s, coast 16 min): update to
  the budget (S2 ullage at TMI and repress helium grow with the stretched S2 tanks).
