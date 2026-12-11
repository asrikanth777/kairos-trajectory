# Open assumptions and things to fix — 2026-12-09 session (CDR geometry update)

Written for Adi to come back to. Everything below was **assumed by me (Claude)** or found and left alone; nothing here
is a team decision unless marked *Adi*. Detail and numbers: `docs/geometry_cdr_2026-12-09.md`.

## 0. What was decided and what was run

- *Adi 2026-12-09:* keep our trajectory model and the mass budget; take geometry and tank details from the CDR sizing
  run (`CDR LV Sizing Preliminary/20261209_164850_222754_configured/`, copied to `data/inputs/CDR_geometry_2026-12-09/`).
- Code: new `src/kairos/geometry.py`; `tanks`, `trim`, `scripts/tank_pressure.py`, `scripts/lifetime.py`,
  `scripts/pp_longterm.py` switched to it; tests `tests/test_geometry.py` (new), `test_trim.py`, `test_tanks.py`.
- Run (all finished): `pytest` (222 passed), `scripts/tank_pressure.py` (+ `--dt 0.01`), `scripts/pitchover_study.py`,
  `scripts/run_all.py` (full chain), `scripts/pp_longterm.py` + `pp_longterm_post.py`. Run status: §5.
- Not rerun (no input changed: masses, engines, aero, mission are the same): engine-out sweeps, dispersion MC, fairing
  and PAF sweeps, workbooks, slide figures.
- **Nothing committed.** All of it sits in the working tree of `prop-effects-2026-12-07`, together with the
  uncommitted prop-effects work (flight.py, vehicle.py, prop_effects.*). Commit the two separately.

## 1. Geometry assumptions (mine) — fix with structures / propulsion data

| # | Assumption | Where | Effect if wrong | Who can fix |
|---|---|---|---|---|
| G1 | Gimbal pivot at the top of the 3.1 m S1 engine section (61.10 m from the nose) | `kairos.trim.X_PIVOT_M` | 1 m forward: worst engine-out trim 3.80 → 3.97° | Propulsion / layout |
| G2 | Stage dry masses at mid-body of each stage (the CDR tool's own allocation, not CAD) | `geometry.DRY_CG_FRAC` | CG ±2 m: trim 3.17–4.56° | Structures (mass properties) |
| G3 | PAF (1,433 kg) at the fairing base (top of S2 forward skirt); CDR has no PAF item | `geometry.fixed_items` | < 0.1 m on the stack CG | Payloads |
| G4 | Fairing (617 kg) at its shell centroid, 5.59 m above its base (derived) | `geometry.fixed_items` | small | Payloads |
| G5 | Payload at 0.45 of the fairing length (CDR tool's allocation) | `geometry.PAYLOAD_FAIRING_FRAC` | small | Payloads |
| G6 | Liquid settled aft, both tanks of a stage draining at the engine O/F; no ullage or autogenous gas in the CG (the CDR run carries 1,447 kg on S1) | `geometry.cg_stage1_burn` | CG at burnout 0.26 m aft of the CDR's | — (our model choice) |
| G7 | Budget loads split at O/F 3.6 / 3.0 into the CDR tanks; S1 tanks then have extra ullage (budget S1 prop 347.3 t vs CDR 359.1 t) | `tanks.tank_masses` | the S1 liquid head is the same; S1 tank volume is oversized for the budget | Sizing (tanks sized for which load?) |
| G8 | Lifetime / PP tumbling area: upper stage + payload envelope, 24.94 m → 96.1 m². After separation the disposed object is the stage + PAF only (16.4 m, ≈ 66 m²) | `scripts/lifetime.py`, `scripts/pp_longterm.py` | lifetime longer and SRP smaller with the real object | Me / Adi: choose the definition |
| G9 | CP and C_N: our model (`2α + 13α|α|`, body crossflow at mid-cylinder 34.39 m), not the CDR's cone-only CP | `kairos.trim`, `engine_out_steer.cn_estimate` | ±30 % C_N: trim 4.51° | Aero |

## 2. Questions the CDR folder raises (not acted on)

1. **Do the CDR dry masses (16,000 / 5,500 kg) include the PAF and fairing?** The CDR mass list has no PAF or fairing
   item and its notes say "No new fairing mass added". The geometry does not depend on this, but the CDR *masses* can
   only ever be used once it is settled (scratch run: Apr 6 beyond reserve + allowance +106 m/s if included, −392 if
   not). Ask whoever ran the CDR sizing.
2. **Is 32 kPa a structures max-q allowable?** The CDR ascent throttles to it. Our baseline has no q limit (40.5 kPa
   windless, 48.1 in a 95 % headwind). If it is real, the baseline must throttle (cost not yet run).
3. **CDR S2 tank load history misses the design case** (only the S2 burn: 12.9 / 38.6 kPa). Use our 104.5 / 309.3 kPa
   (full S2 tanks at MECO, n 5.469). Tell structures.
4. **Archimedes engine entry** (2.2 m envelope, 8° gimbal, 4.5 m engine section) is identical to the Merlin Vac entry in
   the same CDR config: copied? Ask propulsion. The S2 engine section length (4.5 m) sets the stack length we now use.
5. **CDR uses pad latitude 28.5°, Mar 20 – May 10 window, its own propellant losses** (boil-off 211 kg, chilldown 27 kg,
   autogenous gas). Not used. The losses overlap the uncommitted prop-effects work: pick one source, book it once.

## 3. Stale text (left as history, fix when the docs are next touched)

- `docs/pitchover_2026-11-24.md`, `docs/engine_out_pitchover_2026-11-24.md`: pad clearance against the 65.13 m stack
  (base passes it at T+5.3 s). Now 64.20 m. Text only; no code uses it.
- `docs/redo_2026-12-05.md`, `docs/unattended_2026-12-05.md`: barrel stretch, 105.8 / 311.7 kPa, 90.3 m², trim 2.72°.
- `docs/disposal_2026-12-02.md`: 90.3 m².
- Slides / PDR material: Charlie-era `docs/figures/vehicle_layout.png` and `engine_layout.png`; the CDR versions are
  `docs/figures/*_cdr_2026-12-09.png` (their CG markers are for the CDR masses, not the budget).
- Requirements sheet (`scripts/requirements_sheet.py`) not regenerated: it would make a new dated workbook. Rows
  quoting lifetime (TRAJ-ORB-002) shift slightly (250 km tumbling median 24.8 → 23.3 d).

## 4. Still open from before (unchanged by this session)

- Prop-effects variant (pressurant + chilldown −266 m/s) is opt-in, not the baseline; decision and reserve framing
  pending (`docs/prop_effects_2026-12-07.md`).
- Controllability notebook (to build): now has the inputs it needs (`geometry.cg_curve`, stations, ring radius).
- Structures q / q·α allowables, tank mass; propulsion Raptor 3 thrust dispersion; range 37° convention.

## 5. Run status

| Run | Status | What changed |
|---|---|---|
| `pytest` | 222 passed | — |
| `scripts/run_all.py --keep-going` (17 steps) | 16 ok, `AE443_EngineOutSteered` failed, fixed, rerun ok | Every trajectory CSV byte-identical to the committed ones; `AE443_tables.json` only its timestamp. Notebook text outputs identical except: GimbalTrim (geometry, §4 of the geometry doc), EngineOutSteered (one print line), IIP (see below) |
| `scripts/tank_pressure.py`, `--dt 0.01` | ok | S2 head 104.5 / 309.3 kPa (was 105.8 / 311.7) |
| `scripts/pitchover_study.py` | ok | onset gimbal 1.06 → 1.09°, peak trim 0.15 → 0.17°; trajectories identical |
| `scripts/lifetime.py` | ok | tumbling lifetimes −6 % (area 90.3 → 96.1 m²) |
| `scripts/pp_longterm.py` + `pp_longterm_post.py` | ok (5,963 s, 0 failed samples) | Area 90.3 → 96.1 m² (A/m 0.0180): 0 impacts in 5,000 samples, flux estimates identical (May 8 3.5×10⁻⁵, May 23 3.1×10⁻⁵ at 50,000 km; pooled 2.2×10⁻⁵); samples returning 155 → 158 (May 8 +1, May 23 +2). Conclusions in CLAUDE.md unchanged |

Two things found in the run that are **not** from the geometry change:

- **EngineOutSteered failure:** `held / after TMI` has no fatal failure time on any day (all NaN, already so in the Dec 6
  commit, which printed "T+nan" with a pandas FutureWarning). The notebook kernel's pandas now raises instead. Fixed
  the print only (cell 19: "no fatal failure time in the sweep"). Resolved 2026-12-10: not stale. The CSV bracket is
  T+60–90 s (CLAUDE.md is right); the estimate column is blank because the T+60 s run reaches no orbit, so there is
  nothing to interpolate (CSV note "no orbit at the lower bracket"). The new print message is misleading: it should
  quote the bracket instead (**to fix**).
- **IIP notebook was stale:** its engine-out IIP table was last executed on Dec 4, before the Dec 6 engine-out rerun on
  the budget regenerated `results/AE443_EngineOut_IIP.csv`. It now shows the current CSV (e.g. Apr 6 T+10 s row
  changed). The CSV itself did not change today.
- The notebook kernel (`python3`) may not be the repo `.venv` (same pandas version in `.venv`, different behaviour):
  worth checking which interpreter `run_all.py`'s notebooks use.
