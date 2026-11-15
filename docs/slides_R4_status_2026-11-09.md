# SDR R4 slide prep: status 2026-11-09

Hand-off note for picking the work up in a new session. Adi builds the pptx from the team template; Claude maintains
the outline and the slide figures. Style asked for: minimal text on figures, tell with the visuals.

## Where things are

| Item | Path | State |
|---|---|---|
| Slide outline (10 slides + backup) | `docs/slides_R4_outline.md` | Current. Slide 9 (engine-out) reworked today. |
| Launch-period slide figures | `scripts/slide_figs_launchperiod.py` → `results/figs/slides/slide_launchperiod_{1_margin,2_window,3_azimuth}.png` | Current. Azimuth map stripped to coastline, pad, 37° line, baseline ray, Hatteras/Bermuda. |
| Performance slide figures | `scripts/slide_figs_performance.py` → `results/figs/slides/slide_{ascent_profile,dv_waterfall,sensitivity,engineout_map}.png` | Current. Engine-out map: wider (15 × 6.3 in), title from CSV, T+25 s requirement line, no held-case line. |
| Requirements sheet | `data/inputs/Trajectory_GNC_Requirements_1.xlsx` row 49 (TRAJ-PERF-004) | Updated with Adi's OK: "at or after T+25 s … margin after TMI ≥ 0 [TBR: q·α]". |

Regenerate figures: `python -X utf8 scripts/slide_figs_launchperiod.py` and
`python -X utf8 scripts/slide_figs_performance.py` (the second loads Stage2Sim, ~20 s).

## Decisions made this session

- Requirements slide dropped from the deck (Adi).
- Engine-out slide framed positively: "Engine-out after T+22 s still reaches Mars". The held (no re-plan) case
  is speaker-notes only (fatal until ~T+110 s).
- Heritage gets its own bullet on slide 9.
- Pitch kick stays time-triggered (T+10 s, ≈ 239 m, 49 m/s, kick 1.362°) in the model. A height trigger would only
  change failures before T+10 s, which are fatal anyway; mention altitude-keyed pitch-over as the guidance design.

## Open: Adi to decide

1. Pre-TMI checkout minimum: keep 5 min (`MIN_COAST`, LaunchPeriod notebook) or adopt 10 min. 10-min test (not
   saved): May 12–14 windows 118–148 min; May 15 and 17 move to evening launches (~19:00 EDT, ~89 min coast);
   May 16 had no valid time (likely needs the evening option); period and margins unchanged. Adopting it means
   changing `MIN_COAST`, handling May 16, rerunning the CSV and figures.
2. Separation timing: TECO + 60 s (current placeholder) vs ~TECO + 5 min (Mars 2020 ≈ 4.7 min).

## To do before presenting

- Verify the engine-out heritage examples (Saturn I SA-6, Apollo 6, Apollo 13, STS-51F, Falcon 9 CRS-1 and a 2020
  Starlink flight); they are from memory. Offer stands to find sources.
- ≈ 90 % of the stage-1 burn on slide 9 is a hand calculation: (178.7 − 22) / 178.7 ≈ 88 %.
- Use T+22 s consistently (figure title is generated from the CSV).

## Not done / stale (earlier to-dos, not requested yet)

- CLAUDE.md stale text: worst day "Apr 28" should read Apr 26–28 (tie at +184); "Known model limits" still lists
  engine-out as not modelled (now modelled: EngineOut / EngineOutSteered).
- Workbook limitations text built from code; variants in EngineOutSteered §6c, workbook and §8.
- Nothing from this session is committed (slide scripts, outline, this note, earlier src/tests/engine-out work).
  Commit only when Adi asks.

## Evening update (2026-11-09): mass-budget gap

- **Decision (Adi):** keep all R4 results as they are; the deck states a mass-budget gap to be closed by final submission.
- Gap: residuals, pressurant (autogenous) gas and restart chill-down are not in Charlie's dry mass, the 250 m/s
  reserve or our model (burnout mass = dry mass exactly; `CODE VS EXCEL NUMBERS.xlsx` has no such line).
  Teammate's stage-2 estimate 160–430 m/s; first-cut stage-1 estimate 70–180 m/s (assumed ullage 2.5–4 bar,
  150–250 K, residual fraction 0.21–0.53 % — not sourced). Worst-day surplus beyond reserve + allowance: 184 m/s.
- Model costs (Stage2Sim `ascent()`): 35 m/s per 100 kg unusable on stage 2, 3 m/s per 100 kg on stage 1.
- Extra stage-2 propellant does not close it: +1–3 m/s per tonne with the kick re-optimized (stage-1 T/W loss
  cancels the gain). Levers: 200 km parking orbit (+98 m/s) or a real resize with Charlie.
- Engine-out slide figure now uses a 100 m/s floor (allowance kept): worst day T+31 s; line at T+35 s (TBR).
  Requirements sheet TRAJ-PERF-004 still reads T+25 s / margin ≥ 0 (not changed; needs Adi's OK).
- Next: inputs from propulsion (ullage p, T at burnout) and Charlie (residual fractions, adapter label in I29);
  then add M_UNUSABLE_S1 / M_UNUSABLE_S2 / M_CHILL_TMI to Stage2Sim (default 0) with tests and rerun.
