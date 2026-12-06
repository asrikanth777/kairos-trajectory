# Stale numbers in the decks (2026-12-05)

Read-only check of `docs/Preliminary Design Review TEAM B REV2 (1).pptx` (118 slides; trajectory section slides
15–25, plus propulsion/fluids slides that quote trajectory numbers) against the mass-budget baseline. The decks were
not edited. "Now" values are from today's model or `results/` (sources given); LC-48, finite pitch-over, Apr 6 2033,
C3 8.43 unless stated.

`Team B System Definition Review R3 (1).pptx` (10 slides, October) predates almost everything (165-day arrival,
instant kick, Falcon-9-based Δv 12.7 km/s, LC-39A era azimuth 40.8°). It is history, not worth a line-by-line list;
don't reuse its numbers.

## PDR REV2: trajectory section

| Slide | Deck says | Now | Source |
|---|---|---|---|
| 12–14 | GLOM 512,446 kg (Charlie), mass table, S1 16,077.62 / S2 10,173.72 kg dry | Mass budget is the basis: GLOW 484,455 kg; S1 prop 347,274 / dry 14,405 (+ 617 kg fairing); S2 prop 112,520 / dry 9,638 incl. payload, PAF 1,433, He 42 | `kairos.sizing.BUDGET` (not trajectory's slide, but the trajectory numbers below rest on it) |
| 16 | Arrival Oct 1, 2033 (T+178 d); launch Apr 6; LC-48 | unchanged | LaunchPeriod_daily |
| 17 | Losses 1,530 m/s simulated | **1,549 m/s** (gravity 1,075 · steering 446 · drag 28) + yaw 11 | `losses.budget(flight.baseline())` |
| 17 | Margin after TMI "+538 / +318 / +218" (538 was already a typo for 568) | **+682 / +432 / +332** | LaunchPeriod_daily |
| 17 | Azimuth 41.2° inertial / 38.9° flight | unchanged | LaunchPeriod_daily |
| 17 | SECO-1 / TECO T+471 s / T+1,516 s; injection 16.8 min after launch | **T+525 s / T+1,546 s**; coast 15.6 min (937.7 s) SECO-1 to TMI ignition; daily coast 16.4 min in the period table | flight.baseline |
| 18 | Worst +184 (Apr 26–28), best +317 (May 16) beyond reserve + allowance | **worst +299 (Apr 26–28), best +440 (May 16)** | LaunchPeriod_daily |
| 18 | Flight time 178–258 d, Apr 6–20 arrive < 200 d | unchanged | LaunchPeriod_daily |
| 18 | Apr 6 liftoff 13:51 EDT, window 12:35–14:57 (142 min); windows 142–185 min | liftoff 13:51:19 EDT, window **12:38–14:55 (138 min)**; windows **138–180 min** | LaunchPeriod_daily |
| 20 | T/W 1.46; "1.36° pitch kick"; Mach 1 T+49 s; max-q 35.8 kPa at T+62 s (M1.5, 11 km) | T/W **1.549**; **finite pitch-over 1.04 °/s** (T+10 s to q = 150 psf, 6 s blend); Mach 1 **T+43.7 s**; max-q **40.5 kPa at T+58.3 s** (M1.60, 11.0 km) | flight.baseline H |
| 20 | Throttle-down at T+177 s to hold 6 g; MECO/staging T+179 s at 93 km | **No throttle-down**: stage 1 never reaches 6 g (≈ 5.47 g at MECO); MECO **T+158.2 s at 83.5 km**; S2 ignition T+162.2 s | flight.baseline; tank workbook |
| 20 | Fairing jettison T+201 s (116 km) | **T+186.1 s (112.4 km)**, 617 kg fairing | flight.baseline |
| 20 | Insertion T+471 s (7:51), i = 54.6°, ≈ 1,700 km downrange | insertion **T+525 s (8:45)**, i = 54.6° (downrange not re-read) | flight.baseline |
| 20 | Losses 1,530 (gravity 1,044 · steering 461 · drag 25) | 1,549 (1,075 · 446 · 28) | losses.budget |
| 21 | Budget 13,186 → 7,486 orbital + 1,542 losses + 3,591 TMI → 568 left (1,751 kg) | **13,319 → 7,485 + 1,560 (incl. yaw 11) + 3,591 → 682 left (2,023 kg)** | losses.budget |
| 21 | Apr 6 +568/+318/+218; worst +534/+284/+184; C3 11 +456/+206/+106 | **+682/+432/+332; worst (Apr 26) +649/+399/+299; C3 11 +569/+319/+219** | LaunchPeriod_daily, flight.baseline |
| 21 | Reserve 250 m/s ≈ 736 kg | 250 m/s ≈ **697 kg** | flight.baseline `reserve` |
| 21 | "Gap: autogenous gas not yet booked" | Still true in the trajectory model; check what the budget books (He 42 kg is in S2 dry) | — |
| 22 | S2 dry ±10 % (±547 kg) −183/+193; S2 Isp ±168; S1 Isp ±95; S1 dry & thrust −42 to +76; drag ±8 | S2 hardware ±10 % (**±389 kg**) **−141/+147**; S2 Isp ±2 % **−180/+180**; S1 Isp **−91/+90**; S1 thrust ±5 % **−90/+76**; S1 dry ±10 % **−35/+35**; S2 thrust −20/+14; C_D ±20 % **±10** | Sensitivity_tornado |
| 22 | Fairing: 1,500 kg placeholder would cost 42 m/s | Fairing now in the baseline (617 kg, costs 14.5 m/s); sweep −2.6 m/s per 100 kg | Fairing_summary |
| 23 | Engine-out: after T+31 s reaches Mars with allowance kept; after T+76 s all margin; before T+20 s lost, T/W 0.98; held turn fatal until T+110 s | Rerun 2026-12-05 (steered headline, latest fatal over the period): TMI ≥ 0 after **T+10–13 s**; reserve kept after **T+21–36 s**; reserve + allowance kept after **T+30–52 s** (Apr 26 latest). Two-engine liftoff T/W **1.03**. Held turn fatal to **T+60–90 s** (no orbit at T+60) | `AE443_EngineOut_daily.csv`, `_survivability.csv` |
| 24 | TRAJ-RISK-013 "230–610 m/s vs 184 m/s worst-day spare" | worst-day spare now **+299** | LaunchPeriod_daily |
| 24 | TRAJ-RISK-015 "95th-pct winds ≈ 350–390 kPa·deg (est.)" | computed: **367 kPa·deg**, max q 48.1 kPa in that wind | MaxQAlpha_cases |
| 25 | "coast is 16 min to TMI" | 15.6 min (Apr 6); 5.7–17.5 min over the period | flight.baseline, LaunchPeriod_daily |

## PDR REV2: other sections quoting trajectory numbers

| Slide | Deck says | Now | Note |
|---|---|---|---|
| 27, 38 (propulsion: PROP-R-01, PROP-R-22) | Engine-out boundary T+32 s (→ T+55 s with unbooked propellant) | TMI ≥ 0 after T+10–13 s; reserve kept after T+21–36 s (2026-12-05) | Brian / Charlie's slide; send them the new boundary |
| 30 (fluids burn table) | S1 ascent 178.7 s; S2 burn 1 287.9 s; TMI 84.5 s | S1 **158.2 s**; S2 burn 1 **362.9 s** (T+162.2 → 525.1); TMI **82.9 s** | Flow rates there are propulsion's; durations changed with the budget |
| 30 (ConOps timeline) | max-q T+62 s 35.8 kPa; throttle T+176.5 s; MECO T+178.7; sep T+180.7; S2 ign T+182.7; SECO T+470.6 | max-q T+58.3 s 40.5 kPa; **no throttle-down**; MECO T+158.2; S2 ign T+162.2; SECO T+525.1 | `slide_figs_conops*.py` already regenerated these figures (2026-12-05) |
| 42, 48 (ConOps / payload timelines) | parking orbit T+26:16, T+28:46, T+29:29, T+31:16 | Not traced (source of these times unknown; they don't match either baseline's TECO T+25:16 / 25:46). Owner should check | — |
| 85 (ground ops schedule) | "Planned launch April 5, 2033; window Mar 21 – Apr 20" | Period is Apr 6 – May 23 (Apr 1–5 conditional on range ruling) | Ground ops' slide; inconsistent with the trajectory section |
