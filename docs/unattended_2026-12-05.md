# Unattended run log — 2026-12-05 evening onward

Adi away; asked: finish engine-out, then carry on with other tasks and log here. Branch `unattended-2026-11-28`
(not merged; merge is Adi's call). Start commit `f432176`. No inputs changed; no Claude Docs (local files only).

## Status (updated as I go)

| # | Task | State |
|---|---|---|
| 1 | Engine-out chain (refine → overnight → lookup → PO compare), 16 workers, below-normal priority | **done** 23:24 (refine 2 h 19 min, overnight 28 min, lookup 27 s, PO compare 71 min) |
| 2 | Follow-ons: EngineOutSteered notebook, `slide_figs_performance.py`, requirements sheet, pytest, CLAUDE.md engine-out lines | **done** (commit d9044cb; pytest 202/202) |
| 3 | Stale-number list for the SDR R3 / PDR REV2 decks (read-only) | **done**: `docs/deck_stale_numbers_2026-12-05.md` |
| 4 | S2 = Archimedes: our 0.890 MN / 365 s vs published figures | **done: they match** |
| 5 | PP allocation / bias / 50-yr MC on the budget vehicle (after 1, CPU) | **done**: allocation/bias/B-plane unaffected; 50-yr MC rerun (5,136 s), results ≈ unchanged |

## Log

- **19:23** Engine-out chain started on 8 workers; Adi asked for 16 → stopped (no chain lost: still 11/108) and restarted
  19:3x on 16 workers, below-normal priority. Runner `eo_chain.sh`, log `eo_chain.log` in
  `C:\Users\adisr\AppData\Local\Temp\claude\s\660054064643\scratchpad\`. ≈ 2 GB RAM, 13.7 GB free at start.
- **Deck check** → `docs/deck_stale_numbers_2026-12-05.md`. PDR REV2 slides 12–25 are all on Charlie's basis
  (margins, timeline incl. a 6 g throttle-down that no longer happens, tornado, losses 1,530 → 1,549, reserve 736 →
  697 kg). Slide 17 already had a typo (+538 for +568). Engine-out slides 23/27/38 wait for task 1. Also found: ground
  ops slide 85 still says "launch April 5, window Mar 21 – Apr 20"; ConOps/payload timelines (slides 42, 48:
  T+26:16, 31:16) don't match either baseline's TECO, source unknown. SDR R3 is October-era; not itemised.
- **Archimedes**: Rocket Lab lists the Neutron second stage's vacuum Archimedes at 890 kN (200,000 lbf); the Wikipedia
  infobox gives vacuum Isp 365 s (sea level 329 s). Our S2 0.890 MN / 365.0 s match both. Early (2021) figures were
  "1 MN, Isp ≥ 320 s"; superseded. Sources: rocketlabusa.com/launch/neutron, en.wikipedia.org/wiki/Archimedes_(rocket_engine).
  The budget's 900 kg engine mass is marked "guessed" in the sheet (not checked; no published dry mass found).
- **PP on the budget**: `pp_allocation`, `pp_bias`, `pp_bplane` read only date, launch_UTC and tof_d from the daily
  table; all identical to the Dec 3 inputs (checked) → results stand, no rerun. `pp_longterm` used the stage disposal
  mass = Charlie's S2 hardware + 389 kg adapter = 5,860.7 kg. Rerun as-is it would have mixed budget hardware with
  Charlie's adapter (4,281.5 kg, wrong). Fixed `scripts/pp_longterm.py` to stage hardware + the whole budget PAF
  (3,892.5 + 1,433.0 = **5,325.5 kg**; assumed the PAF stays on the stage, as the adapter did); A/m +10 %. Area
  90.3 m² (Charlie-era stack) kept; the S2 barrel stretch would add ≈ 1.4 m of length (not applied, flagged).
  Rerun after engine-out (≈ 2 h on 16 workers), then `pp_longterm_post.py`.
- **23:24 Engine-out chain complete** (all exit 0). Then `run_all engine_out_iip EngineOutSteered GimbalTrim` (all ok),
  `engine_out_workbook.py` (physics checks: margin diff 0.000, closure 0.038 m/s), `slide_figs_performance.py`
  (engine-out map, waterfall, sensitivity, ascent profile slides). Results, steered headline (q·α ≤ 200, α ≤ 20°),
  latest fatal failure time (interpolated estimate; grid-conservative in brackets):

  | Criterion | Apr 6 | Apr 28 | C3 11 | Period range (daily) | Charlie, period |
  |---|---|---|---|---|---|
  | TMI ≥ 0 | 11.1 (20) | 13.4 (20) | 19.1 (20) | T+10–13 s | T+12–22 s |
  | beyond reserve | 33.1 (40) | 36.5 (40) | 49.0 (60) | T+21–36 s | T+32–53 s |
  | beyond reserve + allowance | 46.6 (60) | 52.6 (60) | 70.2 (90) | T+30–52 s | T+45–77 s |
  | held turn, TMI ≥ 0 | 60–90 | 60–90 | 90–120 | T+60–90 s | T+108–112 s |

  Apr 6 margin after TMI: T+10 −17, T+20 +124, T+40 +315, T+60 +420, T+120 +627 m/s. Finer PO-compare grid (Apr 6,
  pitch-over): T+10 −16.5, T+12 +13.9 → fatal to ≈ T+11 s. Pitch-over vs instant kick within ±1.5 m/s (unchanged).
  The budget vehicle survives earlier failures (two-engine T/W 1.03 vs 0.98) and the held gravity turn is no longer
  fatal until T+110 s. Note: at q·α ≤ 200 the TRAJ-PERF-004 statement's "T+25 s" has ≈ 12 s of slack, but see the
  variants entry below: at q·α ≤ 100 it does not hold (T+30/35 no orbit), so it stays tied to the structures limit. Propulsion's T+32 s (PDR 27/38) is superseded.
- **Variants** (`--variants`: q·α ≤ 100, normal force in the EOM) were still the 2026-11-15 Charlie runs and the
  script resumes from existing rows, so the old file was moved to `scratchpad/variants_charlie_backup.csv` (also in
  git) and the run restarted from zero: 23:28, 8 workers, alongside the PP MC.
- **Requirements script**: TRAJ-PERF-004 notes are now generated from `AE443_EngineOut_daily.csv` and the variants
  file (were hand-typed Charlie-era ranges from the source sheet); STALE flag removed; `notes_replace` takes a list.
  Detection-delay / α-rate (< 1 m/s) stays labelled as a Charlie-basis check (not rerun; small effect).
- **50-yr PP MC** started 23:26 (16 workers, below normal): A/m 0.0170 m²/kg (was 0.0154 at 5,860.7 kg).
- **23:51 Variants done** (1,367 s) + one resume pass for the no-orbit groups (162 s, still no orbit). Apr 6 best
  margin after TMI: q·α ≤ 100: T+10 −58, T+20 +86, **T+30 / T+35 no orbit** (every program, also re-seeded), T+40
  +239, T+45 +335; TMI ≥ 0 only after T+35 s (Charlie: T+35/40 no orbit, after T+45 s). Normal force in the EOM:
  +1 to +18 m/s vs headline (favourable, as before). The T+30–35 gap is the q·α ≤ 100 cap binding near max-q
  (stage 1 cannot loft), same mechanism as on Charlie's vehicle.
- **Requirements sheet** regenerated (`Trajectory_GNC_Requirements_2026-12-05.xlsx`, 49 cells vs source): PERF-004
  carries the new ranges and variants; trim worst 2.72° of 5.8°; PO vs kick −1.3 to −0.4 m/s.
- **00:53 50-yr PP MC done** (5,136 s, 0 failed samples), then `pp_longterm_post.py` and the requirements sheet
  (`Trajectory_GNC_Requirements_2026-12-06.xlsx`; vs 12-05 only TRAJ-DSP-002 changed: pooled 50k-km term 1.9 → 2.1×10⁻⁵,
  95 % ≤ 4.1 → 4.4×10⁻⁵; returning samples 12–59 → 13–59). Still 0 impacts in 5,000. Per day, at most one more return
  inside the radius: May 23 50k-km term 2.1 → 3.1×10⁻⁵ (now also just above its 3×10⁻⁵ share, with May 8 3.5×10⁻⁵);
  May 8 100k-km 1.8 → 2.1×10⁻⁵. First-encounter n-body check unchanged (2.9–5.3×10⁻⁵, May 8 8.2×10⁻⁵). Worst-day
  totals unchanged (1.1×10⁻⁴ at 50k km, 9.2×10⁻⁵ at 100k km). Conclusion unchanged: 50-yr term ≈ its share, not
  demonstrated per day. `docs/disposal_2026-12-02.md` table updated; its S1-footprint section marked superseded
  (budget values in redo §7).

## For Adi when back

1. Merge `unattended-2026-11-28` → main? (unmerged since Nov 28; now f432176, d9044cb + the PP commit.)
2. TRAJ-PERF-004 "T+25 s [TBR]": holds with margin at q·α ≤ 200 (fatal only to T+13 s) but not at q·α ≤ 100
   (T+30/35 no orbit). Needs the structures q·α allowable; worth sending propulsion the new boundary (their PDR
   slides say T+32 s).
3. PP 50-yr MC: disposal mass assumes the whole 1,433 kg PAF stays on the stage (was Charlie's 389 kg adapter). If
   part of the PAF leaves with the payloads, the stage is lighter (higher A/m); effect seen here is small.
4. Deck list `docs/deck_stale_numbers_2026-12-05.md` for whoever updates the PDR deck (ground ops slide 85 dates,
   unsourced ConOps times on slides 42/48).
5. Untracked files in the repo root (xlsx, pptx, screenshots): left alone.
