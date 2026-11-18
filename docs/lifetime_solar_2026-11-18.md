# Parking-orbit lifetime after a failed restart, with solar activity

Written 2026-11-18. Code: `src/kairos/lifetime.py`, `scripts/lifetime.py` (in `run_all`), `tests/test_lifetime.py`.
Results: `results/AE443_Lifetime.csv`, `results/AE443_Lifetime_density.csv`. Numbers tagged *(run)* come from that
script at the commit that adds this file. This replaces the hand estimate in `docs/AE443_Overnight_2026-11-03.md` §3a.

## 1. Why

250 km costs about 98 m/s against 200 km (Stage2Sim §9). The only stated reason for 250 km (ORB-002) is how long the
stack stays up if the TMI restart fails. The old numbers (≈ 13–110 d at 250 km, 2–19 d at 200 km) had no code and no
solar activity.

## 2. Model and assumptions

| # | Item | Value | Basis |
|---|---|---|---|
| 1 | Decay | circular, da/dt = −ρ√(μa)/β, quadrature from h₀ to 120 km | Vallado §9.6 *(derived)* |
| 2 | Density | NRLMSIS 2.1 (`pymsis` 0.13.0), averaged over one orbit (uniform u at i = 54.6°) and over all local times | Standard model; averaging *(assumed)*: J2 sweeps local time within days |
| 3 | Check model | Harris–Priester, Montenbruck & Gill Table 3.8 (mean activity), n = 4, 30° lag | Table transcribed; **spot-check against the book** |
| 4 | Solar activity | F10.7 = 70 / 100 / 155 / 180 sfu, held constant; Ap = 4 / 7 / 12 / 15 | F10.7 *(derived, below)*; Ap *(assumed)* |
| 5 | Season | 2033-04-06 (baseline day), fixed | *(assumed)*; lifetimes of weeks–months span little season change |
| 6 | Mass | 32,520 kg constant: stage 2 + spacecraft + unburned TMI propellant at SECO-1 | `flight.baseline()` *(run)*; no venting or boil-off *(assumed)* |
| 7 | Geometry | d = 4.5 m; length 23.3 m = stage 2 (14.8 m) + payload envelope (8.5 m) | Read off `docs/figures/vehicle_layout.png` (±0.5 m); envelope > real spacecraft, so areas are on the large side |
| 8 | Drag | C_D = 2.2 (free molecular); tumbling area = surface area / 4 (Cauchy) | Standard |
| 9 | Attitude | end-on (β 929), tumbling (β 164), broadside (β 141) kg/m² | *(run)* |

**Solar bracket.** No Cycle 26 forecast exists: SWPC says Cycle 26 starts between Jan 2029 and Dec 2032 and does not
predict it yet. Spring 2033 is therefore 0.25–4.3 yr after the minimum. SWPC's observed monthly F10.7 at that phase:

| Cycle (minimum) | p10 | median | p90 | max |
|---|---|---|---|---|
| 24 (2008-12) | 70 | 95 | 135 | 154 |
| 25 (2019-12) | 70 | 116 | 163 | 182 |
| pooled | 70 | 102 | 155 | 182 |

Published estimates of Cycle 26 strength disagree (Warwick: similar to or weaker than Cycle 25; a Gleissberg-cycle
study: stronger). The bracket covers both Cycles 24 and 25. A Cycle 26 stronger than 25 at the same phase would push
past "max observed".

## 3. Results *(run)*

Lifetime to 120 km [days]:

| Attitude | h₀ | F10.7 70 | 100 | 155 | 180 | HP (mean) |
|---|---|---|---|---|---|---|
| tumbling | 200 km | 5.2 | 4.4 | 3.5 | 3.2 | 3.3 |
| tumbling | 250 km | 34.9 | 25.3 | 16.8 | 14.5 | 18.2 |
| end-on | 200 km | 29.7 | 25.1 | 19.9 | 18.2 | 18.8 |
| end-on | 250 km | 198 | 144 | 96 | 82 | 103 |
| broadside | 200 km | 4.5 | 3.8 | 3.0 | 2.8 | 2.9 |
| broadside | 250 km | 30.1 | 21.8 | 14.5 | 12.5 | 15.7 |

Checks:
- Harris–Priester ("mean activity") lands within ~10 % of MSIS at F10.7 155. That's consistent with the table
  representing roughly a cycle-average flux. Test: within 25 % at 200–300 km.
- The quadrature matches the closed form for ρ ∝ a^−½ to 1e-4. It matches the isothermal-layer hand formula to 1 %.

## 4. Readings

1. **The 250 km advantage holds at every solar level.** It gives 4.5× (F10.7 180) to 6.7× (F10.7 70) the lifetime of
   200 km. Solar activity changes the 250 km lifetime by 2.4× and the 200 km lifetime by 1.6×.
2. **The realistic case is tumbling.** An unpowered stage after a failed restart isn't held end-on.
   - 200 km: **3–5 days**.
   - 250 km: **2–5 weeks**.
   - End-on is an upper bound that needs attitude control and power for the whole period.
3. **The old hand numbers sit inside the new ranges at the high-flux end.** Its broadside 13 d at 250 km is shorter
   than the new 12.5–30 d range only at F10.7 ≥ 180, because it assumed a longer body (≈ 30 m).
4. **What the argument has to claim.** The missed-pass study (`AE443_MissedPass`) shows the retry opportunities are
   orbits 1–3, i.e. hours. Over that span batteries and boil-off are the limit, not decay. So "250 km for lifetime"
   only matters if the team needs **days to weeks** in orbit after a failure: diagnosis, a retry days later, or
   customer operations. If nobody needs more than ~3 days, 200 km plus the 98 m/s is defensible on these numbers.

## 5. Open questions (not answered here)

- **Required lifetime.** No requirement exists. The table describes; it doesn't decide. Team/customer: how long must
  a failed stack stay up?
- **Uncontrolled re-entry.** A failed restart ends in an uncontrolled re-entry of ~32 t within weeks at either
  altitude. Reviewers may ask about casualty risk (e.g. NASA-STD-8719.14's 1:10,000 limit) and a deorbit plan. That
  question is independent of 200 vs 250 km.
- **Inputs to firm up:** Ap per case, spacecraft dimensions (replaces the envelope), venting/boil-off mass loss
  (lengthens lifetime slightly).

## 6. Side finding

`kairos.atmosphere.us76` is isothermal above 86 km. Compared with NRLMSIS it is within +20 % up to 120 km, then far
too thin: ×0.05 at 150 km, ~10⁻⁷ at 250 km. The ascent is unaffected. At the fairing jettison (115 km) it is 10–17 %
dense, so the computed jettison time is slightly late, i.e. conservative. The docstring now says so.

Sources: [SWPC solar cycle progression](https://www.swpc.noaa.gov/products/solar-cycle-progression);
SWPC `observed-solar-cycle-indices.json` (fetched 2026-11-18);
[Warwick Cycle 26 estimate (Open Access Government)](https://www.openaccessgovernment.org/new-solar-forecasting-method-can-predict-space-weather-years-in-advance/212146/);
[Gleissberg-cycle study (Watchers)](https://watchers.news/epicenter/centennial-gleissberg-cycle-suggests-solar-cycles-will-intensify-until-2055/);
Vallado, *Fundamentals of Astrodynamics and Applications*, §9.6; Montenbruck & Gill, *Satellite Orbits*, §3.5.
