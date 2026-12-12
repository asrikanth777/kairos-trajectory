# Radiation analysis: scope and plan (no code yet)

> **Superseded 2026-12-11 (scope changed).** Adi clarified that "radiation" means **solar exposure**: how long the
> vehicle is in sunlight vs Earth's shadow during the coast (for propulsion boil-off and thermal/power). That is done in
> `docs/coast_sunlight_2026-12-11.md` (`kairos.sunlight`, `scripts/coast_sunlight.py`). The ionizing-radiation plan below
> is kept for reference only; nothing in it is being built.

Written 2026-12-11 for Adi's review. Nothing in `src/`, `tests/`, `notebooks/`, `data/` or `requirements*.txt` has been
changed. Nothing has been installed. Every number below is tagged: *(sourced: file)*, *(run: results file)*, or
*(hand)* for a back-of-envelope estimate in this note that the code would have to confirm or replace.

## 1. The question and the requirements behind it

### 1.1 What "radiation analysis" could mean here

| Reading | What it is | Status in repo | Recommendation |
|---|---|---|---|
| A. Ionizing radiation on the vehicle | Trapped protons/electrons (inner/outer belt, SAA), solar particle events (SPE), galactic cosmic rays (GCR) → total ionizing dose (TID) and single-event effects (SEE) on stage-2 avionics, liftoff to end of stage-2 life | Not done anywhere | **Recommended scope** (below) |
| B. Thermal radiation | Solar/albedo/IR heating in the coast, plume radiation, aeroheating after fairing jettison | Partly done elsewhere: fairing jettison at ½ρV³ = 1,135 W/m² (`vehicle.FAIRING_JETTISON_S2_S`); coast heat flux 46.5 W/m² through foam and solar flux 95.5 W/m² in propulsion's sheet *(sourced: `data/inputs/Kairos_Propulsion_HandCalcs_2026-12-07.xlsx`, Summary / Boiloff)* | Out of scope: belongs to propulsion (boil-off) and structures/thermal. Say so explicitly if the ask came from someone using the word loosely |
| C. Solar radiation pressure | Orbit perturbation | Already in `kairos.pp_longterm` (cannonball SRP for the 50-yr PP run) | Done; not this |

Who asked and why decides between A and B. I am assuming A (ionizing) because B is mostly owned by other teams and C is
done. **Confirm with Adi (Q1).**

### 1.2 Driving requirements

- **None found.** Searched (2026-12-11) for radiation, ionizing, TID, SEE/single-event, Van Allen, SAA, dose, krad,
  rad-hard, shielding in: `docs/` (all .md), `src/`, `scripts/`, `data/inputs/Trajectory_GNC_Requirements_1.xlsx`,
  `data/inputs/LV_Mass_Costs_Budget_2026-12-10.xlsx` (Avionics BOM, AVI-ITEM-001…052), the propulsion hand calcs,
  and `docs/Preliminary Design Review TEAM B REV2 (1).pptx` (all slides). The only hits are SRP (pp_longterm) and
  thermal (propulsion sheet). The avionics BOM lists flight computers, IMU, GPS, TTEthernet, FTS, batteries, with no
  part grade, TID rating or shielding.
- **The RFP itself could not be checked.** `docs/rfp/AE443_Fall2026_SLV_RFP.pdf` is not in this checkout (already
  noted in `docs/report_references.md` §A.1). The requirement IDs the repo cites from it are LV-001…009, LV-021…024,
  App. A3 (6.0 g / 2.0 g), App. A4 (TMI accuracy). None of those is about radiation, but an environment appendix could
  exist that the repo never transcribed. **Restore the PDF and search it before anything else (Q2).**
- Indirectly related requirements in the team sheet:
  - **GNC-012** (Tier 2): detect and isolate a single IMU, rate-gyro or flight-computer channel failure without loss of
    mission; traced to RFP Sec. E and **LV-027** *(sourced: requirements sheet)*. A single-event upset or functional
    interrupt is one way to cause such a fault, so an SEE rate is evidence for (not a driver of) GNC-012.
  - **TRAJ-ORB-004**: TMI on either of the next two revolutions, coast ≤ 179 min *(sourced: requirements sheet)*. Sets
    the longest pre-TMI exposure that has to be covered.
  - **DSP-005**: CCAM ≥ [TBD] m/s and blowdown after separation, owner propulsion *(sourced:
    `docs/disposal_2026-12-02.md` §requirements)*. If adopted, stage-2 avionics must work **after** separation, i.e.
    during the belt transit (see §1.3). This is the only requirement that makes the belts matter to the vehicle.

### 1.3 Why the scope is smaller than it first looks *(hand; to be confirmed by the code)*

- Nominal timeline (Apr 6, 12-10 basis) *(run: `results/AE443_Nominal_events.csv`)*: SECO-1 T+517.9 s at 250 km;
  TMI ignition T+1462.5 s; TECO T+1543.3 s at 258.9 km, 11,338 m/s, γ 1.93°; separation T+1603.3 s (TECO + 60 s,
  placeholder, `Mission.t_sep_delay_s`).
- At separation the stack is still at roughly 300 km *(hand: Δh ≈ v sinγ·t + ½(v_t²/r − μ/r²)·t² over 60 s ≈ 23 + 18
  km)*. **The stack does not enter the Van Allen belts before separation.** The inner belt proper starts around
  1,000 km except in the SAA *(general knowledge, to be shown with the flux model)*.
- So, up to separation, the whole exposure is ~27 min (nominal) to ~3.4 h (two-orbit missed pass, coast up to 201.8
  min over the full table *(run: `results/AE443_MissedPass.csv`, N = 2)*) of LEO at 250 km. Expected TID from that is
  orders of magnitude below any electronics tolerance; the question it answers is "is the dose negligible, and how many
  SAA passes and how much proton fluence does the worst case see" (SEE, not TID).
- Nominal ground track: launches go NE to E from Florida (flight azimuth 38.9°–90°, i = 28.44°–54.60° over the 48-day
  period *(run: `results/AE443_LaunchPeriod_daily.csv`, in_period)*), and TMI is 5.8–17.6 min after SECO-1. I expect
  **no SAA pass on any nominal day** (the track is over the N Atlantic / Europe / Africa) *(hand, INFERRED)*. A
  missed-pass coast (one full orbit) will very likely cross the SAA once or twice; whether it does depends on the day.
- After separation the spent stage (and the spacecraft, but that is the customer's) crosses the inner and outer belts
  in roughly 0.2–3 h on a C3 8.4–10.8 hyperbola. DLA is −15.7° to −54.6° *(run: daily CSV)*, so the outbound leg goes
  over southern magnetic latitudes; the belt path length depends on that geometry. Apollo dosimetry suggests belt
  transits at escape speed give whole-body doses of order 1 rad *(INFERRED from memory of NASA SP-368, Apollo crew
  doses ≈ 0.2–1.1 rad over the whole mission; verify the citation)*, i.e. ≪ 1 krad(Si).

### 1.4 Recommended scope

1. **Phase 1 (vehicle, up to separation): TID and SEE environment** along the real trajectory for every day of the
   period, nominal and missed-pass (N = 1, 2) coasts. Output: trapped proton/electron fluence spectra, number and
   duration of SAA passes, dose–depth curve in Si behind Al, and a proton (> 10, > 30, > 100 MeV) fluence for an SEE
   estimate. Expected result: a "negligible TID; SEE risk set by SAA passes in the missed-pass case" statement with a
   number behind it.
2. **Phase 2 (stage 2 after separation): belt transit** until the end of stage-2 operations (CCAM and blowdown,
   DSP-005; duration TBD from propulsion/avionics). Only needed if those operations are adopted. Same outputs.
3. **Out of scope:** spacecraft dose (customer's; we can hand them the fluence through separation if asked), thermal
   radiation (reading B), crew dose (none), displacement damage on solar cells (stage 2 has batteries, not arrays,
   per the BOM AVI-ITEM-011/012), and SPE fluence models meant for multi-year missions (see §2.4).

## 2. Proposed method

### 2.1 Trajectory (all from the repo; nothing new physically)

The flux models need position as (time, geodetic lat/lon/alt) or geomagnetic (B, L). The repo already has every piece
but not a single 3-D inertial history from liftoff to separation:

| Segment | Repo source | What is needed |
|---|---|---|
| Ascent, T+0 → SECO-1 | `flight.baseline()` planar history; `iip.plane_to_eci(...)` and `iip.stage2sim_powered_states(...)` place it on the inertial launch plane | Reuse as is |
| Parking coast | `tmi_burn.coast(...)` (planar); `missed_pass.circ_state(...)` + `j2_rates(...)` for N extra orbits | 3-D state: Kepler + J2 secular, as in missed_pass |
| TMI burn | `tmi_burn.fly(..., record=True)` | Rotate onto the same plane as the ascent |
| TECO → separation → end of stage ops | Two-body hyperbola (Kepler, as `planetary_protection.kepler`) | New thin propagator over ≤ a few hours, J2 optional (negligible at these times for flux purposes) |
| ECI → ECEF → geodetic | `iip` frame convention: ECI = ECEF at liftoff, rotation ω t; geodetic via WGS-84 (`kairos.constants.E2_WGS84`) | Add absolute UTC epoch per day (`launch_UTC` from the daily CSV) so the model gets a real date |

Sample at 10 s (LEO) to 60 s (beyond 2 R_E); refine near SAA edges. Cost is trivial compared with the flux calls.

### 2.2 Trapped particles

- **Model: AP8/AE8** (NASA, Sawyer & Vette 1976 / Vette 1991). Two-phase options: AP8-MIN/AE8-MAX for the bounding
  case (AP8-MIN is higher at LEO; AE8-MAX is higher for electrons) — standard conservative pairing *(INFERRED from
  common practice; cite SPENVIS help or ECSS-E-ST-10-04C when written up)*.
- **Python options checked 2026-12-11 (web search only):**

| Option | What | Install on Windows | License | Use |
|---|---|---|---|---|
| `aep8` (PyPI, m4opt) | AE8/AP8 from IRBEM, numpy/astropy API (`aep8.model` / deprecated `aep8.flux`), v1.0.0 | Binary wheels on PyPI (Windows included, per search result) | BSD-3 (wrapper); IRBEM is LGPL | **First choice**: small, pip-only, no Fortran toolchain |
| `spacepy.irbempy.get_AEP8(energy, loci, model='min'/'max', fluxtype, particles)` | Same IRBEM AE8/AP8 plus L*, B/B0, coordinate transforms | 64-bit Windows wheels on PyPI with Fortran runtime and CDF bundled | PSF-like (SpacePy) + LGPL IRBEM | Cross-check of `aep8`; also gives (B, L) for plots |
| NASA `radbelt` (GSC-18816-1) | Astropy wrapper of AE8/AP8, predecessor of `aep8` | Check | NASA open source | Not needed if `aep8` works |
| IRBEM directly (PRBEM GitHub) | Fortran library + Python wrapper | Needs gfortran/MinGW on Windows | LGPL | Avoid |
| **AE9/AP9-IRENE** (AFRL, V1.58.001, Mar 2024) | Modern statistical model (mean, percentiles, Monte Carlo), includes plasma and dose kernels | AFRL download; command-line tools; no Python API found | Public release | Optional cross-check by hand (CLI), not in the pipeline |
| SPENVIS (ESA/BIRA) | Web; AP8/AE8, AP9/AE9, SHIELDOSE-2, CREME96, ESP/PSYCHIC | Web only, account | Free | Independent check with an uploaded trajectory; not reproducible from `run_all.py` |
| OMERE (TRAD, v5.9.5) | Standalone desktop; AE8/AP8, ESP, CREME96, SHIELDOSE-2, SEE rates | Free download, offline | Free (registration) | Best offline independent check, GUI only |

- **Geomagnetic field epoch (important):** AP8/AE8 were built in fixed-epoch fields (AP8: Jensen–Cain 1960 / GSFC 12/66
  at 1970). The SAA has drifted west (~0.3°/yr) and weakened since. Standard practice is to compute (B, L) with the
  model's own field, not IGRF of date, or the SAA lands in the wrong place; the IRBEM wrappers handle this, but the
  choice must be stated *(INFERRED from IRBEM/SPENVIS documentation; verify how `aep8` does it)*. IGRF-14 secular
  variation is defined only to 2030; 2033 is an extrapolation either way.
- **Solar-cycle phase:** spring 2033 is 0.25–4.3 yr after the Cycle 25/26 minimum *(sourced:
  `docs/lifetime_solar_2026-11-18.md` §2)*. Supports AP8-MIN for protons; run AP8-MAX as a sensitivity.
- **Uncertainty:** AP8/AE8 are long-term averages; factor-of-2 uncertainty at LEO is commonly quoted *(INFERRED;
  cite when written up)*. Report the factor, don't hide it.

### 2.3 Dose versus shielding

- **SHIELDOSE-2** (Seltzer, NIST IR 5477, 1994): dose in Si (or other) behind Al, three geometries (semi-infinite
  slab, finite slab, solid sphere), electrons + bremsstrahlung + protons. Report dose–depth for 0.5–20 mm Al and read
  off a typical avionics-box equivalent (1–3 mm Al, ASSUMED until avionics gives the bay/box wall).
- **Offline Python availability is the weak point.** No open Python port found. Options, in order:
  1. Transcribe or obtain SHIELDOSE-2's response tables (RSICC CCC-379 source; ESA's SHIELDOSE-2Q has a Python
     interface but availability/licensing unconfirmed) and fold the fluence spectra with them in
     `kairos.radiation`. Needs the source data file; ask before adding anything to `data/`.
  2. Use AE9/AP9's published dose kernels (O'Brien et al., Aerospace ATR-2016-01756, built from SHIELDOSE-2-type
     physics) if the kernel files are redistributable.
  3. Fallback: compute fluence in Python, get dose–depth from SPENVIS or OMERE by hand, record it with date and
     version in a results CSV. Not regenerable by `run_all.py`; say so.
- Expected result for phase 1: well below 1 rad(Si) *(hand, INFERRED)*. If so, the dose-depth curve is a sanity
  check, not a design driver, and option 3 is proportionate.

### 2.4 Solar particle events and GCR

- **Mission-integrated SPE models (ESP, PSYCHIC, JPL-91) are the wrong tool here.** They give fluence over years at a
  confidence level; the vehicle is exposed for 0.5–4 h. What matters is the **peak flux** during the exposure:
  CREME96 "worst 5 minutes / worst day" (Oct 1989 based) is the standard worst case for SEE *(INFERRED; I am
  challenging the brief's suggestion of ESP/PSYCHIC)*.
- Geomagnetic cutoff: at 250 km and 28–55° inclination the field shields much of the SPE/GCR flux at low latitude, less
  near the 55° extremes. A Størmer-type vertical cutoff rigidity along the track is enough at this level *(ASSUMED
  method)*. After separation, assume full interplanetary exposure.
- GCR: solar minimum is GCR maximum; GCR TID over hours is negligible, it only matters for SEE (heavy-ion LET
  spectrum). Without device cross-sections an SEE rate cannot be computed; the plan reports the environment (proton
  fluence above thresholds, LET spectrum reference) and leaves the rate to avionics.
- Operational alternative: an SPE launch-commit criterion (no launch during a NOAA S3+ proton storm) would remove the
  worst case from the analysis. Not a trajectory decision; raise with ground ops / avionics (Q6).

### 2.5 Checks

- Reproduce a published number: e.g. AP8-MIN > 10 MeV proton flux map at 250 km / 400 km against SPENVIS or
  published ISS SAA maps (shape and peak location).
- `aep8` vs `spacepy.irbempy.get_AEP8` on the same points (should agree to round-off, same IRBEM core).
- Fluence integral vs a simple closed-form check (constant flux box × time in box).
- Dose for the 1-orbit missed pass vs an independent SPENVIS/OMERE run with the same orbit.

## 3. Assumptions (to confirm before coding)

| # | Assumption | Tag |
|---|---|---|
| 1 | "Radiation analysis" = ionizing radiation (TID + SEE environment) on stage-2 avionics | ASSUMED (Q1) |
| 2 | No radiation requirement exists in the RFP | INFERRED from the requirements sheet only; RFP PDF missing (Q2) |
| 3 | Exposure window for the vehicle: liftoff → separation (TECO + 60 s), extended to end of stage-2 CCAM/blowdown if DSP-005 is adopted | Separation: SOURCED (`Mission.t_sep_delay_s`, placeholder). Extension: ASSUMED (Q4) |
| 4 | Trajectory = the repo's baseline (12-10 vehicle, `flight.baseline()`), every in-period day, nominal coast and missed-pass N = 1, 2 | SOURCED (CLAUDE.md baseline table; `results/AE443_MissedPass.csv`) |
| 5 | Launch epoch per day = primary opportunity `launch_UTC` in `results/AE443_LaunchPeriod_daily.csv` | SOURCED |
| 6 | ECI = ECEF at liftoff, Earth rotation ω t; ascent on the inertial launch plane (no yaw) | SOURCED (`kairos.iip` convention, agreed 2026-11-13) |
| 7 | Coast and post-TECO propagation: two-body + J2 secular, no drag | ASSUMED; error ≪ flux-model uncertainty |
| 8 | Trapped model AP8-MIN / AE8-MAX (bounding), AP8-MAX / AE8-MIN as sensitivity | ASSUMED, conventional |
| 9 | Field for (B, L): the model's native epoch field, as implemented by IRBEM | ASSUMED; verify in `aep8` |
| 10 | Solar phase: 2033 near the Cycle 25/26 minimum | SOURCED (`docs/lifetime_solar_2026-11-18.md`) |
| 11 | Dose: SHIELDOSE-2, solid-sphere geometry, Si target, Al 0.5–20 mm; quote at 2.5 mm Al | Method SOURCED (NIST IR 5477); geometry and 2.5 mm ASSUMED (Q3) |
| 12 | SPE: CREME96 worst-5-min / worst-day peak flux, Størmer cutoff in LEO, unshielded after separation | ASSUMED (§2.4) |
| 13 | GCR: CREME96 solar-minimum spectrum | ASSUMED |
| 14 | No margin factor applied in the environment; a radiation design margin (RDM, typically 2) is applied by avionics against part tolerance | ASSUMED; cite ECSS-E-ST-10-12C / MIL-HDBK-814 when written up |
| 15 | Spacecraft dose is the customer's; we only offer the environment through separation | ASSUMED (Q5) |
| 16 | Stage-2 avionics location/shielding: avionics bay (AVI-ITEM-052) with unknown wall; no self-shielding by tanks credited | ASSUMED, conservative (Q3) |

## 4. Inputs: in the repo vs missing

**In the repo:** trajectory and timeline (all days, missed pass); launch epochs; inclination/azimuth; DLA/C3 for the
hyperbola; solar-cycle phase; separation delay (placeholder); vehicle geometry (`kairos.geometry`) if shielding by
structure is ever credited.

**Missing:**

| Item | Owner | Needed for |
|---|---|---|
| RFP PDF (`docs/rfp/`) | Adi | Confirm no radiation/environment requirement |
| Avionics part grade and TID tolerance (krad(Si)) of flight computer, IMU, GPS, FTS receiver; SEE/latch-up data | Avionics (Hector Ibarra per PDR roster) | Turning environment into a margin |
| Avionics bay / box wall thickness or equivalent Al shielding | Avionics / structures | Reading the dose–depth curve |
| Stage-2 operating life after separation (CCAM, blowdown, telemetry end) | Propulsion / avionics (DSP-005) | Phase 2 exposure window |
| Battery capacity for the 2-orbit coast (already asked, avionics request #3) | Avionics | Whether N = 2 is a real case |
| Required radiation design margin (RDM) | Avionics / systems | Pass/fail statement |
| SHIELDOSE-2 data in a usable form | Adi decision (licence / source) | Offline dose in Python |
| Decision to add a dependency (`aep8`, possibly `spacepy`) to `requirements.txt` | Adi | Any code |

## 5. Proposed code layout (follows repo conventions; not written)

- `src/kairos/radiation.py` — pure functions, no module-level state, SI internally:
  - `track_eci(...)` → (t_s, r_eci_m, v_eci_ms, phase) from liftoff to a given end time, assembled from
    `flight`, `iip.plane_to_eci`, `tmi_burn`, `missed_pass` (no new physics, only stitching + a Kepler/J2 coast).
  - `eci_to_geodetic(t_s, r_eci_m, epoch_utc)` → lat_gd_deg, lon_deg, alt_m (WGS-84; reuse `iip` helpers).
  - `trapped_flux(t_utc, lat, lon, alt_m, energies_MeV, particle, solar)` — thin adapter around `aep8`; backend
    swappable (`spacepy` for the cross-check) so the rest of the module never imports a model package directly.
  - `fluence(t_s, flux)` → integral and differential fluence spectra [#/cm²(/MeV)] (trapezoid in time).
  - `saa_passes(t_s, flux_gt10MeV, threshold)` → list of (start, end, peak) intervals.
  - `cutoff_rigidity_GV(lat_geomag, alt_m)` (Størmer vertical), `spe_peak_flux(...)`, `gcr_spectrum(...)` — from
    tabulated CREME96 data (source data file location TBD).
  - `dose_depth(fluence_e, fluence_p, depths_mm_al)` → dose [rad(Si)] via SHIELDOSE-2 response tables (or a
    `NotImplementedError` with a pointer to the manual SPENVIS/OMERE step if the tables are unavailable).
- `scripts/radiation.py` — every in-period day × {nominal, N=1, N=2} (× post-separation window if phase 2), parallel
  with `multiprocessing`; writes `results/AE443_Radiation_daily.csv` (dose at 1/2.5/5 mm Al, SAA passes, > 10/30/100
  MeV proton fluence), `results/AE443_Radiation_dose_depth.csv`, `results/AE443_Radiation_track_<day>.csv`. Add to
  `run_all.py` only if the run is short and the dependency is approved; otherwise run by hand like `dispersions_mc`.
- `notebooks/AE443_Radiation.ipynb` — thin: ground track over a > 10 MeV flux map at 250 km, dose–depth curve with
  the avionics tolerance/RDM line, per-day table. No physics in the notebook.
- `tests/test_radiation.py`:
  - track continuity: position/velocity continuous at SECO-1, TMI ignition, TECO; altitude at separation matches
    `AE443_Nominal_events.csv` TECO state propagated 60 s;
  - `eci_to_geodetic` round-trip and pad location at t = 0 equals `kairos.pad` (LC-48);
  - flux adapter: a fixed point in the SAA core vs a tabulated reference value (from SPENVIS, recorded with date);
    zero/near-zero flux at 250 km over the equatorial Pacific;
  - fluence integral exact for a constant-flux box;
  - dose monotonic decreasing with Al depth;
  - `pytest.importorskip("aep8")` so the rest of the suite still runs without the new dependency.
- Docs: `docs/radiation_<date>.md` with the results and the assumption table, numbers generated by the script.

## 6. Open questions for Adi

1. **Which radiation?** Ionizing (TID/SEE, this plan) or thermal? Who asked, and is there a deliverable/slide it feeds?
2. **RFP:** can you restore `docs/rfp/AE443_Fall2026_SLV_RFP.pdf`? I could not check for an environment appendix or a
   radiation "shall".
3. **Avionics inputs:** part grade (COTS vs rad-tolerant), TID tolerance, box/bay shielding, required RDM. Without them
   the result is an environment, not a margin. Should I draft the ask (local file, like the 2026-11-30 requests)?
4. **Exposure window:** does stage 2 need to work after separation (CCAM / blowdown, DSP-005)? If not, phase 2 (belt
   transit) is the customer's problem only and can be dropped.
5. **Customer/payload:** do we owe the spacecraft its fluence through separation, or is that their analysis?
6. **SPE:** treat a solar proton storm as a launch-commit criterion (and cite it) or as a worst case in the analysis?
   I recommend against ESP/PSYCHIC for a sub-day exposure (§2.4).
7. **Dependencies:** OK to add `aep8` (BSD-3, IRBEM LGPL inside) to `requirements.txt`, and optionally `spacepy` for the
   cross-check? Both claim Windows wheels; not yet installed or tested here.
8. **Dose tool:** accept a manual SPENVIS/OMERE dose–depth step recorded in `results/` if SHIELDOSE-2 tables cannot be
   obtained for offline Python use?
9. **Effort level:** given the expected answer ("negligible TID, SEE environment only"), is a one-day bounding
   calculation (worst day, N = 2, AP8-MIN, 2.5 mm Al) enough, rather than the full per-day pipeline in §5?

## References to add to `docs/report_references.md` if this goes ahead

- Seltzer, S. M., *Updated calculations for routine space-shielding radiation dose estimates: SHIELDOSE-2*, NIST IR
  5477, 1994.
- Sawyer, D. M., Vette, J. I., *AP-8 trapped proton environment for solar maximum and solar minimum*, NSSDC/WDC-A-R&S
  76-06, 1976; Vette, J. I., *The AE-8 trapped electron model environment*, NSSDC/WDC-A-R&S 91-24, 1991.
- Ginet, G. P. et al., *AE9, AP9 and SPM: new models for specifying the trapped energetic particle and space plasma
  environment*, Space Sci. Rev. 179, 2013.
- Tylka, A. J. et al., *CREME96: a revision of the Cosmic Ray Effects on Micro-Electronics code*, IEEE TNS 44(6), 1997.
- ECSS-E-ST-10-04C (space environment) and ECSS-E-ST-10-12C (radiation effects), or MIL-HDBK-814, for model choices
  and the radiation design margin.
- Tool pages checked 2026-12-11: `aep8` (pypi.org/project/aep8, aep8.readthedocs.io); SpacePy Windows install
  (spacepy.github.io/install_windows.html) and `spacepy.irbempy.get_AEP8`; AFRL AE9/AP9 versions page
  (vdl.afrl.af.mil/programs/ae9ap9); SPENVIS SHIELDOSE help (spenvis.oma.be/help/background/shieldose); ESA
  SHIELDOSE-2Q (essr.esa.int); OMERE (trad.fr/en/space/omere-software).
