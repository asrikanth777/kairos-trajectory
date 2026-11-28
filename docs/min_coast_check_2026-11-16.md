# Minimum parking-orbit coast: what a SECO-1 → TMI-ignition floor does to the launch period

2026-11-16. Code: `src/kairos/launch_period.py` (new), `scripts/min_coast.py` (new), `tests/test_launch_period.py`
(new). Results: `results/AE443_MinCoast_days.csv`, `results/AE443_MinCoast_summary.csv`. Numbers marked *(run)* come
from those files; *(PDR)* means the 2026-11-10 PDR deck (`docs/Preliminary Design Review TEAM B REV2 (1).pptx`);
*(est.)* means a hand estimate.

**Baseline untouched.** Nothing in the LaunchPeriod notebook, the daily CSV or `data/inputs/` changed. Adopting a
new minimum coast changes the daily-window definition, so it's Adi's call (§6).

---

## 1. Why this came up

Propulsion's coast-and-TMI ConOps (PDR slide 31) has two steps between SECO-1 and TMI ignition:

- RCS turns the stack 90° to TMI attitude: **5 min** *(PDR)*;
- TMI sequence: settle (32 N), helium top-up, chill-down dump, go/no-go and start, beginning at **TMI − 5:00** *(PDR)*.

Done one after the other, that is **≈ 10 min SECO-1 → ignition**. The trajectory section of the same deck (slide 25)
says "5 min minimum coast". The code's rule turns out to be even shorter than that (§2).

## 2. What the code was actually doing

- `MIN_COAST = 5.0` in AE443_LaunchPeriod §3 and §5, and `coast_min` in the daily CSV, measure insertion → the
  **impulsive** TMI point (ascent arc 15.5°, = `flight.baseline()["phi_ins"]`, checked).
- The finite burn ignites earlier by the lead `phi_imp − phi_ign`: **0.752 / 0.760 / 0.768 min** at C3 8.43 / 9.7 /
  10.955 *(run)*. Apr 6: CSV coast 16.77 min, SECO-1 → ignition 16.02 min (= 960.97 s, `flight.baseline()["t_coast"]`).
- So the rule in force is **SECO-1 → ignition ≥ 4.24 min**, and every coast in the CSV and on the slides runs
  0.76 min longer than what propulsion counts.

New constant: `launch_period.TMI_LEAD_MIN = 0.76`. A test checks it against the flight model.

## 3. Method

1. Moved `day_solution`, `window_scan` and `window_bounds` from the notebook into `kairos.launch_period`, unchanged.
   With the defaults they reproduce `AE443_LaunchPeriod_daily.csv` on **all 80 days**: launch time to the second,
   pass, coast, inclination, margin triple, period flag, both window lengths *(test)*.
2. Added `converged_opportunities`, which converges each plane × pass on its own launch epoch. `day_solution` iterates
   only on the current shortest-coast candidate. It stops early when a higher minimum rejects every candidate at the
   18:00 UTC first guess. This happened on May 16 at a 5 min floor (first-guess coast 5.65 min against a 5.76 min test;
   the converged coast is 6.17 min). A test checks that the new function picks the same opportunity as `day_solution`
   on all 48 days.
3. Swept the SECO-1 → ignition floor T = 4.24 (current), 5, 6, … 12 min, with two strategies:
   - **A, orbit 0 only:** take the shortest-coast opportunity with coast ≥ T and flight azimuth in range. This can
     move the launch time to the other plane or pass. Window: 10 m/s budget, coast ≥ T at every instant.
   - **B, orbit 0 or 1:** keep the 2026-11-03 day solution. Any launch instant whose orbit-0 coast is under T burns
     one orbit later instead. Window: 10 m/s budget, no coast test.

Assumptions:
- Asymptote and C3 held at the day's optimal instant across the window (as the notebook does).
- Orbit-1 Δv penalty **not applied** in B. It is ≤ 0.78 m/s on May 11–20 (`AE443_MissedPass.csv`,
  `d_tmi_vs_N0_ms`), below the rounding of the margin column.
- Pad LC-48 (`kairos.pad`, 28.437° geocentric). Re-run 2026-11-28 after the pad switch; first run (2026-11-16) was
  LC-39A. Change: worst all-period margin 183.6 → 183.4 m/s, 7-min case minimum window 139.5 → 140.0 min; nothing
  else in the summary moved.

## 4. Results *(run)*

| SECO-1 → ignition floor | A: period days | A: days re-launched | A: shortest window | B: days with an orbit-1 part of the window | B: days where the optimal instant needs orbit 1 |
|---|---|---|---|---|---|
| 4.24 min (current) | 48 | 0 | 142 min | 1 | 0 |
| 5 | 48 | 0 | 142 | 3 (May 15–17) | 0 |
| 6 | 47 (May 16 lost) | 0 | 142 | 3 | 1 (May 16) |
| 8 | 47 | 2 | 141 | 6 (May 13–18) | 3 (May 15–17) |
| **10** | **47** | **3** | **115.5** | **10 (May 11–20)** | **4 (May 14–17)** |
| 12 | 46 | 5 | 103.5 | 16 (May 7–22) | 7 (May 12–18) |

Under B, all 48 days stay in the period at every floor, and no window gets shorter than today's 142 min.
The worst-day margin (+184 m/s beyond reserve + allowance, Apr 28) doesn't change under either strategy: Apr 28 has
long coasts.

### What the numbers mean

- **Short coasts happen only in mid-May.** On those days |DLA| is near the pad latitude, so the parking orbit is
  nearly due east and the TMI point is just past insertion. Every other day has 13.3–17.1 min (ignition basis) at the optimal instant.
- **The coast falls through the daily window.** May 16 goes from 13.6 min at window open to 3.6 min at close
  (ignition basis). On affected days the early part of the window keeps an orbit-0 burn and the late part needs
  orbit 1. At a 10 min floor, May 14 has 103.5 min of orbit-0 window (out of 172.5) and May 16 has 66.5 (out of
  184.5).
- **Re-picking the plane (A) doesn't help.** Where it finds an alternative, it's the other plane or pass with an
  86–88 min coast (effectively an orbit-1 burn), launching 2.7–4 h later. On May 16 both opportunities are due east
  (coasts 6.2 and 1.4 min), so at floors of 6 min or more there's no orbit-0 alternative at all. B gets the same
  burn without moving the launch time.

### At a 10 min floor, days affected (B)

| Date | Coast at optimal (ign.) | Coast open → close | Window | Of which orbit 1 |
|---|---|---|---|---|
| May 11 | 12.6 min | 17.1 → 9.4 | 156.5 min | 12 min |
| May 12 | 11.8 | 16.7 → 8.4 | 164.5 | 31.5 |
| May 13 | 10.7 | 15.9 → 7.4 | 166.5 | 51 |
| May 14 | 9.6 | 15.4 → 6.4 | 172.5 | 69 |
| May 15 | 7.6 | 14.5 → 4.7 | 182 | 98 |
| May 16 | 5.4 | 13.6 → 3.6 | 184.5 | 118 |
| May 17 | 7.8 | 14.9 → 4.9 | 184.5 | 94 |
| May 18 | 10.2 | 16.7 → 6.6 | 184.5 | 62 |
| May 19 | 12.0 | 18.2 → 8.2 | 184.5 | 34 |
| May 20 | 12.9 | 19.0 → 8.9 | 184.5 | 20 |

B's window here has no coast test, so it can be up to 13 min longer than the CSV window (May 16: 184.5 vs 171.5 min).

## 5. What a planned orbit-1 burn costs

An orbit-1 burn doesn't cost Δv. It costs the contingency, because the missed-pass fallback becomes orbit 2:

- **Coast:** orbit 1 is 94–109 min *(run)*, inside the 16 min – 3 h basis propulsion used for coast heating, helium
  and RCS (PDR slides 31, 36). Orbit 2 is **184–198 min** on May 11–20 *(run)*, slightly beyond 3 h.
- **Batteries:** sized for one extra parking orbit, about 40 kg per additional orbit *(PDR slide 70)*. A planned
  orbit 1 uses that up, so an orbit-2 contingency needs another ~40 kg on stage 2 ≈ 14 m/s *(est.,
  34 m/s per 100 kg)*.
- **Boil-off:** not a limiter. 207 kg if vented over 3 h *(PDR)*; tanks stay sealed, +0.79 / +1.08 bar over 3 h
  *(PDR)*. The break-even mass is 2,480–3,010 kg on these days *(run)*.
- **Δv:** orbit 1 ≤ 0.78 m/s, orbit 2 ≤ 2.3 m/s *(run)*.

## 6. Recommendation

1. **Get the real number from propulsion.** Can the 90° turn overlap the settle / top-up / chill sequence? If yes,
   the floor is about 5–6 min, which only touches the late window on May 15–17 (and May 16's optimal instant at
   6 min). If no, use 10 min.
2. **If it's 10 min, adopt strategy B:** orbit 0 when the coast allows it, orbit 1 otherwise. This keeps all 48 days
   and the 142 min shortest window. Don't adopt A.
3. **Fix the coast definition.** Report SECO-1 → ignition everywhere (CSV column, slides, ConOps), or say clearly
   that the current numbers are to the impulsive point. Today the trajectory and propulsion slides differ by
   0.76 min on the same quantity.
4. **Write it as a requirement.** A TRAJ requirement for the minimum SECO-1 → ignition coast, with propulsion as
   co-owner, and the orbit-0 / orbit-1 rule in the ConOps.
5. **Tell propulsion and avionics about orbit 2.** On late-window May launches the contingency coast is 184–198 min,
   past their 3 h sizing basis, and the batteries cover only one extra orbit.

Baseline changes waiting on your OK: `MIN_COAST` in the notebook (and switching the notebook to import
`kairos.launch_period`), plus the window definition with an orbit-1 part.

## 7. Open items this touches

- **Pad:** settled on LC-48 (2026-11-24); results re-run 2026-11-28 (§3).
- **Notebook duplication:** AE443_LaunchPeriod still carries its own copy of the moved functions. Next step is to make
  it import `kairos.launch_period` and check the CSV regenerates byte-identical.
- **Earth constants:** closed 2026-11-18 — the module uses `kairos.constants.EARTH` (WGS-84) throughout.
- **`run_all.py`:** `scripts/min_coast.py` isn't in it yet (it needs the daily-CSV-era tables only; ~45 s on 8 workers).
