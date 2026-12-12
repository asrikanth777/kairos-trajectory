# Parking-orbit sunlight / Earth-shadow timeline (solar exposure), 2026-12-11

Scope (Adi 2026-12-11): "radiation" = **solar exposure**, i.e. how long the vehicle is in sunlight vs Earth's shadow
from liftoff to separation, nominal and missed-pass coasts. Replaces the ionizing-radiation scope of
`docs/plan_radiation_2026-12-11.md` (kept, marked superseded). Users: propulsion (boil-off, their sheet
`data/inputs/Kairos_Propulsion_HandCalcs_2026-12-07.xlsx`, read only) and thermal / power.

Code: `src/kairos/sunlight.py` (geometry), `scripts/coast_sunlight.py` (run, ~10 s), `tests/test_sunlight.py`.
Outputs: `results/AE443_CoastSunlight_daily.csv` (48 days × 10 segments), `results/AE443_CoastSunlight_summary.json`,
`results/figs/fig_coast_sunlight_{beta,fraction,timeline_apr06}.png`. **Every number in §3–§5 is copied from those
generated files** (rounded); re-run the script rather than editing them here. Not added to `scripts/run_all.py`.

## 1. Method

For each in-period day of `results/AE443_LaunchPeriod_daily.csv` (Apr 6 – May 23 2033, 48 days), at the day's
**optimal launch time** (`launch_UTC`):

1. Parking plane at liftoff: the plane through the pad (LC-48, `kairos.pad`, geocentric latitude, GAST + longitude) and
   the departure asymptote (Lambert at liftoff, TOF held), ICRF → true equator and equinox of date. This is the same
   construction as `scripts/missed_pass.py::solve_case` (its `LambertAsymptote`, `_icrf_to_tod_matrix`, `_gast_deg`
   are imported, not copied).
2. Ascent (liftoff → SECO-1): the nominal trajectory (`results/AE443_Nominal_trajectory.csv`, altitude and downrange
   angle vs time) laid along that plane from the pad.
3. Coast: 250 km circular orbit, two-body, from SECO-1 at `launch_period.T_INS_S` = 517.9 s and
   u = u_pad + `ASCENT_ARC_DEG` (16.77°) (= `flight.baseline()` values on the 12-10 basis).
4. TMI ignition for N = 0, 1, 2 revolutions late: impulsive TMI time `t_tmi_s` from `results/AE443_MissedPass.csv`
   (optimal launch time, Lambert asymptote, J2 coast) minus `launch_period.TMI_LEAD_MIN` (0.723 min). Check on Apr 6:
   SECO-1 → ignition 944.0 s here vs 944.6 s in `flight.baseline()` (`AE443_Nominal_events.csv`).
5. TMI burn → separation: the Apr 6 nominal burn profile (altitude and angle travelled vs time from ignition,
   80.9 s) laid from that day's ignition point, then a two-body hyperbola from the TECO state to separation
   (TECO + 60 s; separation altitude ≈ 300 km).
6. Sun: geocentric Sun from DE440s (`kairos.ephemeris.ensure_kernel`, kernel in `notebooks/`, no DE421 fallback),
   rotated with the same ICRF → true-of-date matrix. Shadow found on a 1 s grid, edges by linear interpolation of
   smooth margin functions (sub-second).
7. Shadow models: **cylindrical (baseline)**; conical umbra / penumbra (fraction ν of the solar disc visible,
   Montenbruck & Gill §3.4.2) for comparison. J2 sensitivity: same timeline with secular node and u rates.

## 2. Assumptions

| # | Assumption | Status |
|---|---|---|
| A1 | Launch at the daily optimal time of `AE443_LaunchPeriod_daily.csv`; window-edge launches not run | ASSUMED (scope); see L3 |
| A2 | Pad, plane construction, TMI ignition times, ascent arc, SECO-1 time: from the repo (`kairos.pad`, `missed_pass.py`, `launch_period`, `AE443_MissedPass.csv`) | SOURCED (repo) |
| A3 | Parking orbit 250 km circular | SOURCED (CLAUDE.md baseline) |
| A4 | Coast propagated two-body (no J2, drag); J2 quantified in §4.3 | ASSUMED |
| A5 | Ascent and TMI-burn profiles are the Apr 6 nominal ones on every day (as LaunchPeriod's fixed ascent arc) | ASSUMED |
| A6 | Sun from DE440s, geometric (no light time / aberration, ~20″) | SOURCED (CLAUDE.md ephemeris decision) / ASSUMED (no aberration) |
| A7 | Earth = sphere, R = 6,378.137 km (WGS-84 equatorial, `kairos.constants`); no atmosphere (refraction / absorption would lengthen each shadow by a few s) | SOURCED (R) / ASSUMED (no atmosphere, no oblateness of the shadow) |
| A8 | Sun radius 695,700 km (IAU 2015 B3), 1 AU = 149,597,870.7 km (IAU 2012 B2) | SOURCED |
| A9 | Solar constant 1,361 W/m² (TSI, Kopp & Lean 2011, GRL 38 L01706); ±3.4 % annual 1/r² variation not applied (Sun at 1.001 AU on Apr 6, 1.013 AU on May 23: −0.2 % to −2.5 % irradiance) | ASSUMED (value cited) |
| A10 | Albedo and Earth IR not computed (only direct-Sun geometry) | NOT MODELLED: thermal to add |
| A11 | Cylindrical shadow is the reported "shadow"; penumbra counted as sunlit in the baseline | ASSUMED (convention) |
| A12 | Separation = TECO + 60 s (CLAUDE.md placeholder) | SOURCED (placeholder) |

## 3. Results (copied from `AE443_CoastSunlight_summary.json` / `_daily.csv`)

### 3.1 Beta angle and full-orbit sunlit fraction

- Beta at insertion: **−16.9° (Apr 19) to +5.2° (May 15)**; critical beta at 250 km 74.2°, so every orbit has an
  eclipse. Inclination over the period 28.4–54.6°.
- One full 250 km orbit is **58.8–59.2 % sunlit** (analytic, cylindrical) on every day: low |β| gives near-maximum
  eclipse (≈ 36.5–36.9 min per 89.5-min orbit).

### 3.2 Per segment, over the 48 days (cylindrical)

| Segment | Duration [min] | Shadow [min] | Sunlit fraction | Eclipses |
|---|---|---|---|---|
| Ascent (liftoff → SECO-1) | 8.63 | 0 | 1.000 | 0 (Sun 40–82° above the pad at liftoff) |
| Nominal coast (SECO-1 → TMI ign, N = 0) | 5.1–16.9 | **0** | **1.000 all days** | 0 |
| +1 rev coast (N = 1) | 94.4–106.2 | 36.5–36.9 | 0.609–0.653 | 1 |
| +2 rev coast (N = 2) | 183.8–195.6 | 73.1–73.8 | **0.598**–0.625 (min May 16) | 2 |
| TMI ign → separation (any N) | 2.35 | 0–1.22 | 0.48–1.00 | 0–1 |
| Liftoff → separation, N = 0 | 16.1–27.9 | 0–1.22 | 0.954–1.000 | 0–1 |
| Liftoff → separation, N = 2 | 194.7–206.5 | 73.1–74.8 | 0.621–0.645 | 2–3 |

- **TMI ignition is in sunlight on all 48 days for N = 0, 1 and 2** (ν = 1, full disc). SECO-1 insertion also sunlit
  every day.
- **Eclipse entry comes shortly after TMI.** On the continued parking orbit, the eclipse starts 76 s (Apr 6) to 309 s
  (May 22) after the nominal TMI ignition. On the TMI / hyperbola path: last **13 s of the TMI burn in shadow on Apr 6**
  only; **separation in shadow Apr 6–9** (0.30–1.22 min of shadow before separation). Missed passes: the vehicle leaves
  the last eclipse 47–51 min before TMI ignition.

### 3.3 Apr 6 (liftoff 17:51:19 UTC, β = −8.9°)

| Case | Shadow intervals [T+ min] | Sunlit / shadow [min] | Sunlit fraction of coast |
|---|---|---|---|
| N = 0 | none in coast; 25.49–26.71 (TMI cutoff −13 s → separation) | coast 15.73 / 0 | 1.000 |
| N = 1 | 25.64–62.45 (entry 18:16:57 UTC); 115.01–116.21 after TMI | coast 68.42 / 36.81 | 0.650 |
| N = 2 | 25.64–62.45; 115.15–151.96; 204.52–205.70 after TMI | coast 121.11 / 73.62 | 0.622 |

Figure: `results/figs/fig_coast_sunlight_timeline_apr06.png`.

## 4. Model sensitivities

1. **Conical vs cylindrical:** penumbra adds ≈ 8 s at each edge (8–8.4 s per eclipse; N = 2 coast +15.9 to +16.8 s);
   umbra is ≈ 8 s shorter per edge. The equivalent sunlit fraction (∫ν dt) equals the cylindrical fraction to < 2×10⁻⁴.
   The cylindrical model is adequate for boil-off.
2. **Atmosphere** (not modelled) would add a few seconds of shadow per edge: same order as the penumbra, negligible.
3. **J2 (A4):** node drift from liftoff to the N = 2 TMI ignition **−0.71° to −1.09°** (larger at the low-inclination
   May days); eclipse edges move by ≤ 16 s by the last edge of the day; shadow time per segment changes by
   −8.8 s to 0 (N = 2), ≤ 1 s for TMI → separation. Two-body is adequate; the TMI ignition times themselves already
   include J2 (from `AE443_MissedPass.csv`).
4. **Apr 6 TMI tail in shadow** depends on 13 s of geometry (A5 burn profile, ignition timing ±1 s): treat "TMI burn
   ends at the terminator" as the result, not the exact 13 s.

## 5. Message to propulsion (boil-off) and thermal / power

Your sheet (`Inputs!B114`, "Sunlit share of orbit" = **0.6**, "≈ 0.6 at 200 km; 1 = always sunlit", best guess) feeds
`Boiloff!B25` (absorbed sunlight + albedo = α·f·S·(1/π + a·F) = 89.5 W/m²) and the orbit foam flux `Boiloff!E50` =
**46.5 W/m²**. (The **95.5 W/m²** in `Boiloff!B10` is the **pad** value: 1,000 W/m² ground sunlight × 0.3 / π, not
orbit.) Your coasts: nominal / shortest 16 min (`B44`, `B117`), longest 180 min (`B118`).

What the trajectory gives (250 km, every day of the period, optimal launch time):
- **Nominal coast (5–17 min SECO-1 → TMI): 100 % sunlit on every day** (use f = 1.0, not 0.6). Re-evaluating your own
  orbit chain with f = 1.0 and nothing else changed gives absorbed sun + albedo 149.1 W/m², equilibrium skin 261 K and
  **foam flux 53.5 W/m² (+15 % vs 46.5)**. This is the steady-state formula; for a 16-min coast a transient foam
  model would give less, your call.
- **Worst missed pass (+2 rev, up to 195.6 min SECO-1 → TMI ignition): 59.8–62.5 % sunlit**, 73.1–73.8 min in shadow
  (two eclipses of ≈ 36.5–36.9 min). +1 rev: 60.9–65.3 % sunlit, one 36.5–36.9 min eclipse. Your 0.6 is right for
  these (f = 0.598 → 46.48 W/m²).
- **The longest coast is 195.6 min (optimal launch time; up to 201.8 min at window open, `AE443_MissedPass.csv`), not
  180 min** as in `Inputs!B118`: the +2 rev coast includes the nominal coast. (The "≤ 179 min" in the superseded
  radiation plan is also stale; TRAJ-ORB-004 in the requirements script takes its bound from `AE443_MissedPass.csv`.)
- TMI always ignites in sunlight; the vehicle enters the eclipse 1.3–5 min after TMI ignition, so on Apr 6–9 the
  spacecraft separates in Earth's shadow (power / thermal / separation-camera note). Albedo and Earth IR are not in
  these numbers.

## 6. Limitations

- L1. Direct sunlight geometry only: no albedo or Earth IR (A10), no vehicle attitude / self-shadowing / view factors.
- L2. Same ascent and TMI profiles every day (A5); per-day coasts from `AE443_MissedPass.csv`.
- L3. Optimal launch time only. Launching at a window edge shifts the lighting by up to the window offset (coast
  5.0–23.1 min nominal, up to 201.8 min at N = 2 per `AE443_MissedPass.csv`) and could put the nominal coast end or
  TMI ignition nearer the eclipse entry. Not run; easy extension (the script takes any launch time).
- L4. Post-TMI on the nominal burn profile then a two-body hyperbola; no dispersions.
- L5. Earth sphere, no atmosphere; Sun geometric.
- L6. Results are for the 12-10 basis timeline (SECO-1 517.9 s, TMI lead 0.723 min); a change of ascent or launch
  period needs a re-run of `scripts/missed_pass.py` then `scripts/coast_sunlight.py`.
