# Mission success criteria for the probabilistic analysis (2026-12-12)

Status: **decided** (Adi, 2026-12-12, D1–D6 as recommended). Basis for every probability quoted at CDR. Open items at
the bottom; the target probability (D3) is provisional until the RFP is checked.

## 1. Scope (D1)

The trajectory probability is **P(success | no hardware failure)**: performance, injection accuracy and constraint
compliance under dispersions of a vehicle that works. Not in it, and named as such on the slides:

- Stage-1 engine-out: a separate branch, weighted by propulsion's failure probability (input, not ours).
- Spacecraft separation (TRAJ-DSP-004, payloads/GNC-009) and engine reliability: mission-level terms owned by other teams.

## 2. Criteria (D2): mission success and design compliance are reported separately

| ID | Event | Criterion | Source |
|---|---|---|---|
| C0 | Reach the parking orbit | Ascent converges to 250 km circular | Prerequisite; a no-orbit sample is a failure of C1 and C2 |
| **C1** | **Mission success** | Margin after TMI ≥ 0 at the day's target C3 **and** injection within TMI-003 (C3 ±0.07 km²/s², asymptote ±0.11°, 3σ) | RFP LV-003 (successful TMI), LV-006; TMI-003 is our derived requirement (the RFP has no TMI accuracy figure) |
| **C2** | **Design compliance** | Margin after TMI − 100 m/s allowance ≥ 0 | TRAJ-PERF-001/005; allowance mandatory in every case (Adi 2026-12-10) |
| C3x | Constraint exceedance (reported per constraint, not counted as mission failure) (D6) | Axial ≤ 6.0 g, lateral ≤ 2.0 g, q·α ≤ 300 kPa·deg in wind, fairing ½ρV³ ≤ 1,135 W/m² at jettison, stage-1 footprint ocean / ≥ stand-off | ICD A3 (LV-022), TRAJ-ASC-005/006, TRAJ-DSP-001 |

Why C1 uses margin ≥ 0 and not a tolerance band: with cutoff on achieved C3, a propellant shortfall is an underburn.
At perigee ΔC3 = 2 v Δv; with v ≈ 11.34 km/s the TMI-003 tolerance 0.07 km²/s² is ≈ **3 m/s** *(hand estimate, not
from code)*. A shortfall beyond a few m/s breaks TMI-003, so margin ≥ 0 is effectively the RFP's line.

## 3. Target probability (D3), allowance (D4), days (D5)

- Target: **P(C2) ≥ 99.865 % on every day of the launch period** (one-sided 3σ). The RFP sets no reliability or
  success-probability number (checked 2026-12-12: only "appropriate margin", §II; LV-005, LV-006), so the target is
  ours to justify. The 99.865 % flight-performance-reserve convention still needs a citation (recalled, not sourced).
- RFP §VII lists "Monte Carlo dispersion analysis" among the higher-fidelity analyses it encourages, provided the work
  answers a specific design question or reduces uncertainty: state the question on the slide.
- The 100 m/s allowance is a **deterministic deduction** (unmodelled losses = model bias), not a sampled variable.
- Every day; the worst day governs. No averaging over launch dates.

## 4. How the probabilities are computed

- From the samples directly: empirical percentiles and failure fractions, no-orbit samples counted as failures.
  **Not** 3 × SD: that equals the 0.135 % point only for a normal distribution, and the fixed-policy MC has a cliff
  (9 % no orbit, Apr 6, 12-10 basis).
- Sample size: with zero failures in N samples, the 95 % upper bound on P(fail) is ≈ 3/N (rule of three). Showing
  P(fail) ≤ 0.135 % from zero failures needs **N ≳ 2,200**. The 200-sample reopt run (12-10) can only show < 1.5 %.
  Either run ≥ 2,500 samples on the governing days, or fit the tail and say so.

## 5. Requirement wording to change (proposal; sheet edit pending Adi's go)

- TRAJ-PERF-005 → "The probability that the margin after TMI exceeds the 100 m/s unmodelled-loss allowance shall be at
  least 99.865 % [TBR] on every day of the launch period, with no-orbit cases counted as failures."
- TRAJ-PERF-001 keeps the deterministic triple (after TMI / beyond allowance / beyond allowance + 3σ) as the
  presentation of the same result; its "3σ" becomes the 0.135 % percentile of the MC, not 3 × SD.
- New TRAJ-PERF-00x for C1 (mission success, same target), reported next to C2.

## 6. Open

1. ~~RFP reliability number~~: none (RFP read 2026-12-12). TMI-003's tolerance is derived from the assumed 1 m/s
   injection σ, so C1's accuracy part passes by construction until GNC or the customer gives an independent number.
2. Citation for 99.865 % (or adopt 99.73 % to match TRAJ-DSP-001; one value everywhere).
3. Propulsion: stage-1 engine failure probability (engine-out branch weight).
4. Payloads: separation reliability (DSP-004).
5. Navigation/guidance error model for C1's accuracy part (σ = 1 m/s per axis is the TMI planning value, assumed).
