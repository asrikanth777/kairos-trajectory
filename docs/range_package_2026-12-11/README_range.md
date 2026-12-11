# Stage-1 disposal and IIP data for range (trajectory / GNC, 2026-12-11)

Baseline vehicle and trajectory as of 10 Dec 2026: team mass budget 12-10 (GLOM 474,348 kg), KSC LC-48, launch period
6 April – 23 May 2033 (48 days).

## Stage-1 impact (nominal)

- Stage 1 is expended. MECO is at T+156.5 s, 82–84 km altitude, about 3.3 km/s.
- The spent stage falls for about 350 s and impacts about T+8.5 min.
- Nominal impact is 1,100–1,102 km downrange on every day.
  - 6 April: 36.6° N, 73.7° W, off the Outer Banks.
  - 16–23 May (due-east launches): 27.9° N, 69.4° W.
- The nominal impact is at least 187 km from land on every day. The closest is 6 April, to the US coast.
- Mass at impact: about 14.7 t dry structure plus about 1.2 t of residual pressurant gas. No propellant residual is
  modelled.

## Dispersed footprint

- 1,000 samples per day for all 48 days (47,952 flown). The inputs are dispersed: Isp ±2 %, thrust ±5 %, dry mass
  ±10 %, drag ±20 %, with these ranges taken as 3σ.
- The guidance is open loop (stage 1 flies its pre-planned pitch program), which is the conservative case.
- **No sample lands on land.** The closest is 37 km from the US coast (6 April, near Cape Hatteras).
- 6 April footprint:
  - 99.73 % of impacts lie between 844 km short and 147 km long of nominal, within 54 km crossrange.
  - The long short tail is low-stage-1-thrust samples; 16 % land more than 200 km short.
- If stage 1 adapts its steering to the actual thrust (re-optimised case), the spread shrinks to about ±44 km
  (standard deviation 18 km). The closest approach to land is then 151 km.

## Instantaneous impact point (IIP) during powered flight

- During the stage-1 burn on the early days, the IIP passes 21 km off the US coast near Cape Hatteras (6 April,
  T+149 s).
- The stage-2 IIP crosses land on every day of the period:
  - early days: Newfoundland from about T+365–420 s, then Ireland and Europe;
  - mid-May: fewer crossings, starting about T+500 s.
  - The per-day list is in `AE443_IIP_daily.csv`, column `overflights`.

## Files

- `fig_report_disposal_map.png`: nominal impact for every day plus the 6 April dispersed footprint.
- `fig_iip_1_trace_map.png`: IIP traces for representative days.
- `AE443_S1Footprint_summary.csv`: per-day footprint statistics.
- `AE443_IIP_daily.csv`: per-day IIP, overflight and nearest-land data.

## Assumptions

- Point-mass ballistic fall of the spent stage, with drag on a tumbling stage. No break-up or debris modelling.
- No winds; US76 atmosphere.
- Coastline: Natural Earth 1:50 m.
- The range azimuth limits used (37°–114°) come from a secondary source.
