# Tests

Run from the repo root with the venv active:

    pytest -m "not slow"     # fast checks (~1-2 min; the baseline flight is flown once and cached)
    pytest                   # also the slow ones: kick optimisers, §9 rows, table regeneration (a few minutes)

`conftest.py` puts `src/` on the path and registers the `slow` marker.

| File | Module | What it pins |
|---|---|---|
| `test_golden.py` | `vehicle`, `mission`, `stage1`, `stage2`, `ascent`, `flight`, `losses`, engine-out, steering, dispersions, tanks | Every number of the pre-refactor Stage2Sim notebook to rounding (`golden/stage2sim_golden.json`, made by `golden/make_golden.py` on commit 4ccda6c): baseline, 13 fixed-kick variants, timeline, losses, §9 rows, optimisers, engine-out, steered cases, tank peaks. Pinned to `Mission(earth=HW7, pitchover=None)` (the notebook's Earth and instantaneous kick); the baseline is WGS-84 since 2026-11-18 and flies a finite pitch-over since 2026-11-24 |
| `test_lambert_geometry.py` | `lambert`, `launch_geometry`, `transfer` | Curtis Ex. 5.2; near-Hohmann; planes containing the asymptote; launch time and Apr 28 asymptote reproduce the daily CSV; handbook case 2033-04-06 / 178 d |
| `test_launch_period.py` | `launch_period` | Day solution + daily window reproduce the daily CSV (5 days fast, all 80 slow); separately converged opportunities pick the same launch on all 48 days (slow); TMI lead and ascent arc vs the flight model |
| `test_pitchover.py` | `steering.PitchOver`, `stage1`, `ascent.pitch_rate_opt` | Finite pitch-over: constant attitude rate, 150 psf trigger, linear α blend to 0 over 6 s, fixed-duration mode, failure-before-end guard; default Mission is the pitch-over; slow: baseline rate inside Ares I's 0.5–1.5 °/s, margin within 1 m/s of the instant kick, wide search finds the same rate |
| `test_ephemeris.py` | `ephemeris` | Kernel download verification (no network) |
| `test_tmi.py` | `tmi` (`results/AE443_tables.json` from `scripts/gen_tables.py`) | Table shape; = daily CSV; = a fresh model run at the baseline; slow: one inclination regenerated |
| `test_iip.py` | `iip` | IIP vs two-body integration, Coriolis drift, land lookup; slow: IIP at MECO vs Stage1Impact |
| `test_missed_pass.py` | `missed_pass` | J2 node rate; coplanar burn = perigee burn; out-of-plane cost bound (β / sin ν∞); Δv per kg |
| `test_trim.py` | `trim` | CG model; engine-out offset 1.44°; aero moment hand value; allowable q·α inverts δ |
| `test_dispersions.py` | `dispersions` | Sampling σ; failure counting; slow: one-at-a-time rows reproduce the Stage2Sim §9b tornado |
| `test_engine_out*.py` | `engine_out`, `engine_out_steer`, `engine_out_tables` | Engine-out burnout and mass flow; steering limits, loss closure; survivability tables |
| `test_tanks.py` | `tanks` | Tank head history |
| `test_lifetime.py` | `lifetime` | Decay quadrature vs closed forms (ρ ∝ a^-½, isothermal layer); areas and β; orbit sampling; Harris–Priester table; NRLMSIS rises with F10.7 and agrees with H–P at F10.7 155 |
| `test_fairing_impact.py` | `fairing_impact` | Vacuum fall = `iip.impact_point`; sea-level impact speed = sqrt(2βg/ρ0); zero wind = no wind; lower β lands shorter; wind-from convention; symmetric halves; slow: baseline jettison state |
