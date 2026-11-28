# Stage-2 reserve vs residuals: definition and margin impact

Nov 18, 2026 · Adi. Local copy of the shared doc https://claude.ai/artifact/UgWK3zpt2DzDfP7FhAmMJr (the shared doc is
the live version; Charlie's answers land there).

## Decision

The 250 m/s reserve is a **flight performance reserve (FPR)**: usable stage-2 propellant held back to cover performance dispersions (Isp, thrust, dry mass, drag). **Residuals are not part of it.** Unusable propellant left in the tanks at burnout is booked separately, as inert mass on each stage. (Trajectory decision, 2026-11-18.)

In margin terms, the triple the trajectory reports (after TMI / beyond reserve / beyond reserve + 100 m/s allowance) now has residuals subtracted *before* the reserve, not taken out of it.

## Why residuals sit on top

The reserve is already fully spoken for by its own job. The bounding root-sum-square of the adverse performance sensitivities (Isp ±2 %, dry mass ±10 %, thrust ±5 %, C_D ±20 %) is about 272 m/s, more than the 250 m/s reserve. If residuals also came out of the reserve, the same propellant would be counted twice.

- **Residuals are not usable.** Counting them inside the reserve doesn't make them burnable; it only stops the margin column from showing the cost.
- **Standard practice books them separately.** The FPR covers dispersions; unusable propellant is a line in the stage mass budget.
- **It gives the reserve a clean definition.** "What is the 250 m/s for?" has one answer: dispersions. Its size should then come from the dispersion analysis, not from what is left over.

## How the trajectory model handles it

**Today the model books no residuals on either stage.** Every kilogram of loaded propellant is burned, which matches your sizing: GLOM 512,446 kg, stage-2 dry 10,173.72 kg (including payload and adapter). The reserve is the propellant left in stage 2 at TECO, about 736 kg.

**A residual is modelled as propellant that is loaded but never burned:**

- GLOM stays fixed; usable propellant drops by the residual, and burnout mass rises by the same amount.
- Isp and thrust are unchanged (residuals don't change engine performance).
- Burnout time and the 6 g throttle-down follow automatically. The pitch kick is re-chosen for each case.
- The reserve is then computed on top of the heavier burnout mass, so it stays a true 250 m/s.

Your sizing numbers stay as they are. The variants below are trajectory runs, not changes to the sizing.

## Margin impact

**Booking residuals of 0.21–0.53 % on both stages costs 94–234 m/s.** At the high end, the C3 11 sizing point eats into the reserve itself (−28 m/s beyond reserve). Stage 2 dominates: about 0.34 m/s per kg, against 0.03 m/s per kg on stage 1.

Margin triple [m/s] = after TMI / beyond 250 m/s reserve / beyond reserve + 100 m/s allowance. Simulated runs, 2026-11-18, baseline launch day (Apr 6, inclination 54.6°):

| Case | Residual S1 / S2 [kg] | C3 8.43 (baseline) | C3 11 (sizing point) |
| --- | --- | --- | --- |
| None (today) | 0 / 0 | +569 / +319 / +219 | +456 / +206 / +106 |
| S2 only, 0.21 % | 0 / 198 | +500 / +250 / +150 | +387 / +137 / +37 |
| S2 only, 0.53 % | 0 / 499 | +397 / +147 / +47 | +285 / +35 / −65 |
| S1 only, 0.21 % | 823 / 0 | +544 / +294 / +194 | +431 / +181 / +81 |
| S1 only, 0.53 % | 2,078 / 0 | +506 / +256 / +156 | +393 / +143 / +43 |
| Both, 0.21 % | 823 / 198 | +475 / +225 / +125 | +362 / +112 / +12 |
| Both, 0.53 % | 2,078 / 499 | +335 / +85 / −15 | +222 / −28 / −128 |

On the worst launch days (Apr 26–28, +184 m/s beyond reserve + allowance today), the same residuals would leave roughly −50 to +90 m/s. That figure is an estimate, not a run. Residuals are only part of the unbooked mass: pressurant/ullage gas and chill-down propellant come on top of them.

## Questions for Charlie

- [ ] **Do you agree with the definition?** Reserve = FPR for dispersions; residuals booked separately per stage.
- [ ] **Residual fraction per stage** [% of loaded propellant]. The 0.21–0.53 % used here has no source. A reference vehicle or a mass-estimating relationship would do.
- [ ] **What do the S1 and S2 dry masses already include?** Residuals, pressurant/ullage gas, RCS propellant? If any is already inside, it is double-counted here.
- [ ] **How was the 250 m/s sized?** A percentage of stage Δv, a dispersion RSS, or what was left over? With this definition it should come from the dispersion analysis.
- [ ] **If the C3 11 sizing point goes negative, which lever do you prefer?** Resize (more propellant or a lighter stage 2), a 200 km parking orbit (+98 m/s), or sizing at a lower C3.

## Assumptions and limits

| # | Assumption | Status |
| --- | --- | --- |
| 1 | Residual fraction 0.21–0.53 % of loaded propellant, same on both stages | Assumed, no source (question above) |
| 2 | GLOM and loaded propellant fixed; the residual moves from usable propellant to burnout mass | Modelling choice |
| 3 | Isp (341.8 s S1 trajectory-averaged, 365.0 s S2) and thrust unchanged | Propulsion, 2026-11-03 |
| 4 | Dry masses contain no residuals today | Inferred from the sizing, not confirmed |
| 5 | Pressurant/ullage gas, chill-down and boil-off not included | Separate items, still to book |
| 6 | Earth model WGS-84; ascent is a single-kick gravity turn plus linear-tangent stage 2 | Stage-2 sensitivities are robust; stage-1 thrust rows carry about ±40 m/s model error |
| 7 | Fairing mass zero (1,500 kg placeholder would cost a further ~42 m/s) | Waiting on structures |
