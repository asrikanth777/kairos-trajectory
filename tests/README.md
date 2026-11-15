# Tests

Run from the repo root with the venv active:

    pytest -m "not slow"     # fast checks (~10 s)
    pytest                   # also the slow ones: they exec the Stage2Sim notebook (a few minutes)

`conftest.py` puts `src/` on the path and registers the `slow` marker.

| File | Module | What it pins |
|---|---|---|
| `test_lambert_geometry.py` | `lambert`, `launch_geometry`, `transfer` | Curtis Ex. 5.2; near-Hohmann; planes containing the asymptote; launch time and Apr 28 asymptote reproduce the daily CSV; handbook case 2033-04-06 / 178 d |
| `test_ephemeris.py` | `ephemeris` | Kernel download verification (no network) |
| `test_tmi.py` | `tmi` | Finite-burn loss table; Δv available vs inclination = daily CSV |
| `test_iip.py` | `iip` | IIP vs two-body integration, Coriolis drift, land lookup; slow: IIP at MECO vs Stage1Impact |
| `test_missed_pass.py` | `missed_pass` | J2 node rate; coplanar burn = perigee burn; out-of-plane cost bound (β / sin ν∞); Δv per kg |
| `test_trim.py` | `trim` | CG model; engine-out offset 1.44°; aero moment hand value; allowable q·α inverts δ |
| `test_dispersions.py` | `dispersions` | Sampling σ; failure counting; slow: one-at-a-time rows reproduce the Stage2Sim §9b tornado |
| `test_engine_out*.py` | `engine_out`, `engine_out_steer`, `engine_out_tables` | Engine-out stage 1 vs Stage2Sim; steering; survivability tables |
| `test_tanks.py` | `tanks` | Tank head history |
