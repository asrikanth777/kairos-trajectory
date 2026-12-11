# Trajectory data for propulsion: nominal flight and engine-out (2026-12-11)

From trajectory / GNC. All numbers come from code: `scripts/prop_team_package.py` (nominal) and
`scripts/engine_out_sweep_q300.py` (engine-out), with results in `results/AE443_PropTeam_nominal.csv` and
`results/AE443_EngineOut_sweep_q300*.csv`.

## Basis (please check against your assumptions)

- **Vehicle:** team mass budget of 10 Dec 2026, GLOM 474,348 kg.
  - S1: 339,660 kg propellant, 14,676 kg dry.
  - S2: 110,337 kg propellant, 9,500 kg dry, including payload 4,312.65 kg, PAF 1,433 kg and helium 55.5 kg.
  - Fairing: 175 kg.
- **Engines:** S1, 3 × Raptor 3, 7.357 MN, Isp 341.8 s. S2, Archimedes, 890 kN, Isp 365 s.
- **Throttle rules:** S1 throttles to hold q ≤ 35 kPa (floor 40 %) and 6 g. S2 holds 6 g (floor 0.65).
- **Propellant effects:** autogenous pressurant gas booked as unusable (collapse factor 1.0); chilldown 5 kg LOX +
  5 kg LCH4 dumped before TMI.
- **No 250 m/s reserve.** It was removed on 10 Dec 2026. The propellant effects (pressurant gas, chilldown) are now
  modelled on the vehicle instead.
  - Margins below are after TMI.
  - The rule for every case, engine-out included, is **≥ 100 m/s after TMI** (the unmodelled-loss allowance).
  - There is no separate 250 m/s to spend first.
- **Days:** 6 Apr (baseline) and 28 Apr (worst margin, tied with 26 Apr), each at its own C3 and parking inclination.

## 1. Nominal flight

| Quantity | Apr 6 | Apr 28 |
|---|---|---|
| C3 [km²/s²] | 8.43 | 9.78 |
| Parking inclination [deg] | 54.6 | 51.2 |
| GLOM [kg] | 474,348 | 474,348 |
| Liftoff T/W | 1.58 | 1.58 |
| ΔV remaining after TMI cutoff [m/s] | 484.2 | 450.7 |
| Propellant remaining after TMI cutoff (usable) [kg] | 1,431 | 1,326 |
| S1 burn time [s] | 156.5 | 156.5 |
| S2 burn 1 time [s] | 357.3 | 356.5 |
| TMI burn time [s] | 80.9 | 82.3 |
| S1 propellant burned [kg] | 338,418 | 338,418 |
| S2 burn 1 propellant burned [kg] | 88,982 | 88,757 |
| TMI propellant burned [kg] | 19,534 | 19,864 |
| Pre-TMI chilldown dump [kg] | 10.0 | 10.0 |
| S1 autogenous GOX [kg] | 713.8 | 713.8 |
| S1 autogenous GCH4 [kg] | 529.0 | 529.0 |
| S2 burn 1 autogenous GOX [kg] | 163.5 | 163.1 |
| S2 burn 1 autogenous GCH4 [kg] | 144.0 | 143.6 |
| TMI autogenous GOX [kg] | 35.9 | 36.5 |
| TMI autogenous GCH4 [kg] | 31.6 | 32.1 |
| S1 minimum throttle (max-q bucket) [%] | 80.1 | 80.1 |
| S1 throttle at max q [%] | 95.2 | 95.2 |
| S2 throttle at end of burn 1 [%] | 100.0 | 100.0 |
| S2 throttle at TMI cutoff [%] | 74.8 | 74.1 |
| S1 peak axial acceleration [g] | 5.52 | 5.52 |
| S2 peak axial acceleration [g] | 6.00 | 6.00 |
| Max q [kPa] | 35.0 | 35.0 |
| Time of max q [s] | 57.6 | 57.6 |
| S2 mass at parking-orbit insertion [kg] | 30,855 | 31,080 |
| S2 mass at TMI ignition [kg] | 30,845 | 31,070 |
| S2 mass at TMI cutoff [kg] | 11,311 | 11,206 |
| S2 LOX liquid at TMI ignition [kg] | 15,765 | 15,934 |
| S2 LCH4 liquid at TMI ignition [kg] | 5,273 | 5,329 |
| Coast, insertion to TMI ignition [s] | 944.6 | 943.9 |
| MECO / SECO-1 / TMI ignition / TECO [T+ s] | 156.5 / 517.9 / 1462.5 / 1543.3 | 156.5 / 517.0 / 1460.9 / 1543.2 |

**How to read the table**
- **Propellant burned** is liquid through the engines. Autogenous gas is drawn from the tanks on top of that, as
  ideal gas filling the drained volume at tank pressure:
  - S1: 0.27 % of LOX burned and 0.72 % of LCH4 burned (5.5 / 5.0 bar).
  - S2: 0.245 % of LOX burned and 0.65 % of LCH4 burned (5.0 / 4.5 bar).
  - GOX at 700 K, GCH4 at 300 K.
- **S2 burn 1 propellant** includes about 92 kg of yaw-penalty propellant. This is the out-of-plane pad velocity,
  charged as an equivalent mass at insertion.
- **Propellant remaining after TMI cutoff** is usable propellant. The liquid physically left is about 0.4 % higher,
  because it still includes the gas it would generate.
- **S2 tank liquid at TMI ignition** is the loaded mass minus the liquid drained in burn 1 (engine plus tap-off) minus
  the 5 kg per tank chilldown. It assumes the load is biased so both tanks run dry together.
  - Use it with your tank volumes (LOX 78.4 m³ and LCH4 65.6 m³, CDR final run) for the ullage at TMI ignition.
  - Densities: LOX 1,122.9 kg/m³, LCH4 447.4 kg/m³.
- **Minimum throttle in each burn:**
  - S1 bottoms at 80 % inside the max-q bucket (T+42 to 58 s), and is 95 % at the max-q point itself.
  - S2 burn 1 never throttles: it ends at 2.9 g.
  - TMI throttles over its last 18 s to hold 6 g, ending at 74–75 %. That is above the Archimedes 0.65 floor.

## 2. Engine-out sweep (S1, one engine out, worst day)

**Earliest stage-1 engine failure that still reaches TMI with ≥ 100 m/s left: T+33.7 s** (26 April, worst day). Any
failure at or after that time completes the mission with the full allowance; earlier failures do not. There is no
250 m/s reserve to spend first: it was removed on 10 Dec 2026, see *Basis*.

| Failure time | Margin after TMI [m/s] | Beyond the 100 m/s allowance [m/s] | Peak α [deg] | Max gimbal needed [deg] (limit 5.8) |
|---|---|---|---|---|
| T+10 s | −148 | −248 | 20.0 | 5.13 |
| T+20 s | −20 | −120 | 20.0 | 5.12 |
| T+25 s | +31 | −69 | 20.0 | 5.00 |
| T+30 s | +74 | −26 | 20.0 | 4.89 |
| T+32.5 s | +92 | −8 | 20.0 | 4.84 |
| **T+33.7 s (boundary)** | **+100** | **0** | | |
| T+35 s | +109 | +9 | 20.0 | 4.96 |
| T+40 s | +135 | +35 | 20.0 | 4.85 |
| T+50 s | +161 | +61 | 18.5 | 4.75 |
| T+60 s | +194 | +94 | 16.2 | 4.65 |
| No failure (MECO, T+156.5 s) | +452 | +352 | — | — |

Peak qα is 300 kPa·deg (the limit) in every case. The T+33.7 s boundary is interpolated linearly between T+32.5 and T+35.
Data: `results/AE443_EngineOut_sweep_q300.csv` (best run per failure time) and `_runs.csv` (all runs).

![Margin after TMI versus engine failure time, 26 April](../notebooks/figs/fig_engineout_sweep_q300.png)

**Figure:** margin after TMI against stage-1 engine failure time, 26 April. The dashed segment from T+60 s to MECO is a
straight line to the no-failure margin; there are no runs in that stretch.

Other days, same settings: T+29.3 s on 6 April and T+21.4 s on 23 May. The low parking inclination late in the period
gives a larger nominal margin.

**Assumptions**
- **Steering limits:** after the failure, stage 1 is re-steered with angle-of-attack programs (linear-tangent, knots)
  whose parameters are optimised to maximise the margin, within **qα ≤ 300 kPa·deg and α ≤ 20°**.
  - Basis for the limits: structures' provisional limit is 550 kPa·deg (440 with their 1.25 gust factor). qα 400 needed
    6.0–6.3° of gimbal, above the 5.8° limit; qα 300 needs at most 5.0°.
- **Detection delay: 0 s. No α-rate limit.** The steering starts at the failure with perfect knowledge, so this is the
  best achievable. On the earlier vehicle, a detection delay or rate limit cost less than 1 m/s.
- **Engine-out:** one of three Raptors stops instantly. The remaining two run at full thrust (2/3 of nominal); the
  35 kPa throttle bucket still applies where active.
- **Before the failure:** the nominal trajectory, flown with an instantaneous pitch kick (2.72° on 26 April).
- **After stage 1:** stage 2 guidance and TMI are re-solved for each case.
- **Margin:** the single optimisation pass per program makes these margins a slight lower bound.
