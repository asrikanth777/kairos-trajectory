# Winds and density vs the 100 m/s allowance (2026-12-13)

Adi 2026-12-13: check against the allowance, not a margin-MC input (the CDR report says the allowance covers winds and
density). Run unattended with stated assumptions (Adi: "2"; review after). Script `scripts/winds_density_check.py`
(132 s, serial), data `results/AE443_WindDensity_cases.csv`. No `src/` change.

## Assumptions (for review)

- **Winds:** KSC, NASA/TM-2008-215633 (`kairos.wind`).
  - Scalar envelope (Table 2-72) applied at every altitude at once. That is not a physical profile; it bounds the
    integrated effect.
  - Plus the 95 % synthetic profiles (§2.4.5), h_ref 6–16 km.
  - In-plane head- or tailwind only: no crosswind (yaw), no gust (gusts matter for loads, negligible for performance).
- **Stage 1 in wind:** `maxqalpha.fly_wind`, the same method as the max-q·α study.
  - It holds the no-wind attitude program and the no-wind throttle schedule open loop, so a headwind raises q above
    35 kPa instead of re-throttling.
  - Point mass, no load relief.
  - Stage 2 re-solves its guidance from the changed burnout state.
- **Density:** US76 density × (1 + d) at all altitudes, speed of sound unchanged, d = ±5 … ±20 %.
  - The scan range is an assumption: the repo has no sourced KSC density dispersion. A TM-2008-215633 or Range
    Reference Atmosphere percentile would pin it (open).
  - The 35 kPa throttle acts closed loop on the actual q, and the pitch rate stays nominal (policy (a) knows thrust,
    not density).
- **Reference:** each case is measured against the same integrator with no perturbation. `fly_wind` with zero wind
  reproduces the nominal margin to < 0.01 m/s.
- **Days:** Apr 6 and Apr 26. The two days agree to 0.2 m/s on every case.

## Results (Apr 26; change of margin after TMI)

| Case | Δ margin [m/s] | Max q [kPa] |
|---|---|---|
| Headwind envelope 50 / 95 / 99 % | −3.3 / −6.2 / **−7.5** | 38.9 / 41.9 / 43.5 |
| Tailwind envelope 50 / 95 / 99 % | +3.1 / +5.4 / +6.4 | 33.0 / 31.7 / 31.3 |
| 95 % synthetic headwind, worst h_ref (6 km) | −5.6 | 41.9 |
| Density +5 / +10 / +20 % | −10.5 / −21.4 / **−42.4** | 35.0 |
| Density −5 / −10 / −20 % | +10.4 / +21.2 / +40.7 | 35.0 |
| 95 % headwind + density +10 % | −28.6 | 42.1 |
| 99 % headwind + density +20 % (bound) | **−51.9** | 44.1 |

## Reading

- **Winds are small:** even the 99 % envelope headwind at every altitude costs 7.5 m/s (7.5 % of the allowance).
  Wind matters for loads (q·α, max q 43.5 kPa), not performance.
- **Density matters more:** about −2.1 m/s per +1 %, linear and symmetric. That is mostly the 35 kPa throttle: in
  denser air it throttles back for longer, which adds gravity loss. Drag itself is a small part of it.
- **The allowance covers both:** the extreme combination (99 % headwind everywhere, +20 % density everywhere) costs
  52 m/s, half the allowance. The report's sentence holds, with a number: winds and density together use at most about
  half of the 100 m/s. The other half remains for steering and other unmodelled losses.
- **Not yet a probability:** the density share depends on the real KSC density 1σ, which is unsourced. At an assumed
  ±10 % bound it is 21 m/s.

## Limits

- Open-loop throttle in the wind runs. Re-throttling on a headwind would cost a little more performance and relieve
  the load; not run.
- Density scaled uniformly with altitude (real deviations change sign with altitude, so this overstates).
- Two days, optimal launch time only.
- No interaction with the MR / thrust dispersions (small effects, assumed additive).
