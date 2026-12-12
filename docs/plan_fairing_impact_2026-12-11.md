# Plan: payload-fairing impact (where the halves land), 2026-12-11

Status: **plan only.** Nothing in `src/`, `tests/`, `notebooks/`, `data/` or `results/` has changed. The numbers in §3 are
**PRELIMINARY / scratch**. They come from a throwaway script outside the repo
(`C:\Users\adisr\AppData\Local\Temp\claude\s\725254538827\scratchpad\fairing_fall_scratch.py`), not from `src/`. Do not
quote them as results.

Scope (Adi, 2026-12-11): "we have the masses and altitude, we need to figure out how far it falls". The core is a
ballistic fall of each 87.5 kg half from the jettison state, with drag and a rotating Earth. It gives the impact point,
the downrange distance and the time of fall. The dispersion MC and recovery are optional extras (§7).

## 1. Question and driving requirements

**Question.** Where do the two fairing halves land on each day of the period (Apr 6 – May 23, 2033, LC-48)? How far is
that from land, and how does it compare with the vacuum IIP at jettison and with the stage-1 impact?

**Requirements found.**
- **RFP: not checked against the source.** `docs/rfp/AE443_Fall2026_SLV_RFP.pdf` is not in this checkout
  (`docs/report_references.md` [1] notes this). No RFP LV-ID on debris, drop zones or jettisoned hardware could be
  confirmed.
- **TRAJ-T0-006 → RFP LV-007** (`data/inputs/Trajectory_GNC_Requirements_1.xlsx`) is the only hook found. Site selection
  is "justified using … range safety, overflight …", so drop zones fall under it.
- **DSP-001** (`docs/disposal_2026-12-02.md`, `docs/systems_cover_2026-12-02.md`): stage-1 99.73 % footprint in the
  range hazard area, ≥ [TBD] km from land. This is team-derived and covers stage 1 only. A fairing equivalent
  ("DSP-00x") would be a **proposal**, not an RFP requirement.
- **Range standard.** None is cited in the repo. The FAA/Eastern Range hazard-area criteria (e.g. 14 CFR 450) are
  external and would need a source. Range asked how it wants hazard areas sized (`docs/team_requests_2026-11-30/6_ground_ops_range.md` row 3) and has not answered.

## 2. Method (core)

1. **Jettison state, per day.**
   - For the baseline, use `flight.baseline()`: `F["B"]["hist"]` holds rows [t since S2 ignition, r, φ, v_r, v_t, m,
     pitch].
   - `stage2.py` (l. 62–63) puts a sample exactly at `veh.fairing_jettison_s` = 24.636 s after S2 ignition. Read that row.
   - Convert it to ECI with `iip.plane_to_eci(r, φ, v_r, v_t, mis.beta, *iip.PAD_GD)`. The time is
     `F["t_ign_s2"] + 24.636`.
   - For the other days, use the per-day pattern of `scripts/iip_trace.py::job`:
     `Mission(inc_deg=…)` and `engine_out.best_kick(baseline_vehicle(), mis)`. Then take the state at the same row.
   - Note that `flight.fly` returns `t_jett` / `h_jett` (the ½ρV³ criterion re-evaluated) but not the state vector. Use the
     vehicle's actual drop time (`veh.fairing_jettison_s`), which the mass history also uses.
2. **Propagation of each half.**
   - Point mass in 3D ECI with WGS-84 μ (`kairos.constants.EARTH`). J2 is optional: it is small over a fall of 6–60 min.
   - Drag uses the velocity relative to a co-rotating atmosphere, v_rel = v − ω×r: a = −μr/r³ − ρ|v_rel|v_rel/(2β).
   - Density: `atmosphere.us76` below 86 km and `atmosphere.rho_heat` above. The jettison altitude is 112 km, where the
     us76 isothermal extension is too thin.
   - The fall stops at a spherical surface r = R_E, as in `kairos.iip`.
   - The impact point is rotated by −ω·t_impact into ECEF and reported as geodetic lat/lon, as in `iip.impact_point`.
   - The halves start from the same state ± the separation Δv along the split direction.
3. **Outputs per day and per half.**
   - Impact lat/lon, downrange from LC-48 (`iip.gc_distance_km`), fall time, impact time (T+).
   - Distance to land and nearest land (`iip.Land.nearest` on `data/reference/land_ne50m_atlantic.json`; Bermuda is
     included).
   - Offset from the vacuum IIP at jettison (already in `results/AE443_IIP_traces.csv`).
   - Distance to the stage-1 nominal impact (`results/AE443_S1Footprint_summary.csv`).
   - Each result is run at the low, central and high β (§4) to give a β line, which is the main uncertainty.
4. **Wind drift (bound, not core).** Below 30 km the halves fall for 10–47 min (§3), so wind drift is first-order.
   - A windless point plus a drift bound: ∫ W(h) / v_terminal(h) dh, using the scalar 95th-percentile KSC envelope
     (`kairos.wind.KSC_ENVELOPE`, NASA/TM-2008-215633 Table 2-72).
   - The direction is unknown, so the bound is drawn as a circle.
   - The envelope is KSC data applied at about 37° N, 73° W (**ASSUMED** transferable).

## 3. PRELIMINARY numbers (scratch script, Apr 6 baseline, not from src)

These come from `fairing_fall_scratch.py` in the scratchpad, run with the repo `.venv` and importing `kairos`
(`flight.baseline()`, `iip`, `atmosphere`). Model: 3D ECI, point-mass gravity, co-rotating atmosphere, no wind,
spherical surface. Total runtime 14 s, including the cached baseline.

**Jettison state.**
- T+185.14 s (S2 + 24.636 s), h 112.15 km.
- Speed 3,439.7 m/s inertial, 3,192.4 m/s air-relative; inertial flight-path angle 16.61°.
- This agrees with `results/AE443_Nominal_events.csv`: T+185.145 s, 112.148 km, 3,439.70 m/s, γ 16.605°.

**Vacuum check.** The script's own integrator with drag off lands at the same point as `kairos.iip.impact_point`:
37.425° N, 72.723° W, fall 340.4 s, 1,224.1 km downrange.

| Case (one 87.5 kg half) | Impact | Fall [s] | Impact T+ [min] | Downrange [km] | Short of vacuum IIP [km] | Peak q [kPa] | Impact speed [m/s] | Time below 30 km [s] | Distance to land [km] | Distance to S1 nominal impact [km] |
|---|---|---|---|---|---|---|---|---|---|---|
| Vacuum IIP | 37.425 N 72.723 W | 340 | 8.8 | 1,224.1 | 0 | – | 3,510 | 18 | 228 (US) | 124 |
| β = 30 kg/m² (high) | 36.972 N 73.226 W | 979 | 19.4 | 1,157.0 | 67 | 3.37 | 21.9 | 621 | 212 (US) | 57 |
| β = 10 | 36.853 N 73.357 W | 1,492 | 28.0 | 1,139.4 | 85 | 1.10 | 12.6 | 1,084 | 209 (US) | 40 |
| β = 3 (central) | 36.709 N 73.514 W | 2,499 | 44.7 | 1,118.2 | 106 | 0.35 | 6.9 | 1,986 | 205 (US) | 19 |
| β = 1.5 (low) | 36.623 N 73.607 W | 3,424 | 60.1 | 1,105.5 | 119 | 0.18 | 4.9 | 2,813 | 194 (US) | 7 |

The apogee after jettison is 174.7 km. A separation of ±2 m/s along the orbit normal puts the halves 1.3 km apart in
vacuum and 1.2 km apart at β = 3.

What these numbers suggest (preliminary):
- **Drag matters.** The halves land 67–119 km short of the vacuum IIP, so the IIP is only an upper bound on downrange.
- **The halves land near the stage-1 drop zone.** Over the β range they land 7–57 km from the stage-1 nominal impact
  (1,100 km downrange). This is well inside stage 1's open-loop footprint (−844 / +147 km). The stage-1 hazard area could
  probably cover the fairing too, which is a question for range.
- **The halves land at low speed** (5–22 m/s), after 10–47 min below 30 km. Wind drift will dominate the uncertainty in
  the windless point.
- **Distance to land is about 194–212 km on Apr 6**, versus 228 km for the vacuum IIP.
  - Over the period, the vacuum IIP at jettison is 228–586 km from land: closest Apr 6 (US); Bermuda is nearest on
    15 days, at 337 km on May 14. This comes from `results/AE443_IIP_traces.csv` at t_jett.
  - The drag points have not been computed for other days.

## 4. Assumptions

Each assumption is marked **SOURCED** (file or citation), **DERIVED** (computed from sourced values) or **ASSUMED**.

1. **Half mass 87.5 kg, two halves, 175 kg total.** SOURCED: budget PAY-ITEM-004 (`kairos.sizing.B_FAIRING_KG`,
   `data/inputs/LV_Mass_Costs_Budget_2026-12-10.xlsx`).
   - This implies a shell areal density of about 1.1 kg/m² (DERIVED, item 3). That is very light for a 4.5 m × 13.1 m
     composite fairing.
   - Charlie's sizing had 2 × 308.36 kg (`sizing.CH`, tests only). Used as a sensitivity case only; the input is not
     changed.
2. **Jettison time 24.636 s after S2 ignition (T+185.14 s, 112.15 km) on every day.** SOURCED:
   `vehicle.FAIRING_JETTISON_S2_S`, from the ½ρV³ = 1,135 W/m² criterion (`Mission.q_fm_jettison_Wm2`). That criterion
   is itself marked "assumed" in `mission.py`.
   - The CDR config uses `fairing_jettison_altitude_m` = 120 km (`data/inputs/CDR_geometry_2026-12-10/effective_config.json`).
     We keep ours (§8 Q6).
3. **Half-shell geometry.** SOURCED: `kairos.geometry`, a 4.5 m diameter fairing 13.1 m long (cylinder 8.515 m + cone
   nose 4.585 m) from the CDR run 12-10. The split is along a plane through the axis. Per half, DERIVED from those
   dimensions:

   | Quantity | Value |
   |---|---|
   | Wetted area, one side | ≈ 60.2 + 18.0 = 78.3 m² |
   | Projected area, face-on (concave side to the flow) | 4.5 × 8.515 + ½ × 4.5 × 4.585 ≈ 48.6 m² |
   | Projected area, edge-on | ≈ 24.3 m² |
   | Projected area, end-on | ≈ 8.0 m² |
   | Tumbling mean projected area | ≈ 25–39 m² (≤ half the one-sided area, Cauchy) |

   The tumbling mean is ASSUMED.
4. **Drag coefficient of a tumbling half (genuinely missing).** ASSUMED C_D = 1.2 on the tumbling mean area, range
   1.0–1.5, independent of Mach.
   - Basis for the range: a hollow hemisphere is 1.42 concave-forward and 0.38 convex-forward (Hoerner, *Fluid-Dynamic
     Drag*; to be cited properly). Hypersonic tumbling plates are about 1–1.5.
   - Ballistic coefficient β = m/(C_D·A), DERIVED: central ≈ 87.5 / (1.2 × 32) ≈ 2.3, rounded to **3 kg/m²**. Range
     **1.5** (face-on, C_D 1.5, 39 m²) to **30 kg/m²**.
   - The upper end, 30 kg/m², covers a stable edge-on or end-on fall and Charlie's 308 kg half (5–12 kg/m²).
5. **Separation Δv (genuinely missing).** ASSUMED 2 m/s per half, opposite directions, along the split normal. Range
   1–5 m/s.
   - The split plane is ASSUMED to be the orbit-normal (crossrange) direction; the in-plane split is a variant. The roll
     attitude at jettison is not defined (GNC-003).
   - Effect: about 1 km. Negligible against β.
6. **No lift, no glide, no break-up.** ASSUMED. Each half is an intact point mass with a constant β. A half-shell can
   glide or flat-spin, which would add dispersion. That dispersion is not bounded here.
7. **Atmosphere: US76 below 86 km, tabulated US76 density above.** SOURCED: `kairos.atmosphere`. It is within +20 % of
   NRLMSIS to 120 km (module docstring). Drag above about 100 km barely affects the impact (DERIVED, §3: apogee is the
   same in every case).
8. **Earth.** SOURCED: WGS-84 μ, R_E and ω (`kairos.constants`). ASSUMED: spherical impact surface, rotating atmosphere,
   no wind in the core case. This is the same convention as `kairos.iip`.
9. **Trajectory.** SOURCED: the planar baseline ascent (no yaw, windless; CLAUDE.md "Known model limits"). The state at
   jettison inherits that ascent's limits.
10. **Land and distances.** SOURCED: Natural Earth 1:50 m nearest-vertex distances (`iip.Land`), with error ≤ 3–4 km
    per the Stage1Impact review.
    - Shipping lanes are not in the repo (missing input; optional).
    - 37°–114° azimuth limits, from a secondary source (range package README).

## 5. Inputs: in the repo vs missing

| Input | Where it is |
|---|---|
| Jettison time | `vehicle.FAIRING_JETTISON_S2_S` / `veh.fairing_jettison_s` |
| Jettison state | `flight.baseline()["B"]["hist"]` row at S2 + 24.636 s → `iip.plane_to_eci` |
| Per-day states | `iip_trace.py::job` pattern, `results/AE443_LaunchPeriod_daily.csv` inclinations |
| Mass | `sizing.B_FAIRING_KG` (175 kg → 87.5 kg per half) |
| Dimensions | `kairos.geometry` (`D_M`, `FAIRING_LEN_M`, `NOSE_LEN_M`) |
| Atmosphere | `atmosphere.us76`, `atmosphere.rho_heat` |
| Earth, frames, impact geometry | `kairos.constants`, `kairos.iip` |
| Land | `data/reference/land_ne50m_atlantic.json` |
| Vacuum IIP for comparison | `results/AE443_IIP_traces.csv` |
| Stage-1 impact for comparison | `results/AE443_S1Footprint_summary.csv` |
| Wind envelope (drift bound) | `kairos.wind.KSC_ENVELOPE` |

**Missing:**
- Tumbling C_D / β (ASSUMED, §4.4).
- Separation Δv and split orientation (ASSUMED, §4.5).
- Lift or glide behaviour of a half-shell.
- Winds at the drop zone, as opposed to KSC.
- Shipping lanes.
- The range's hazard-area criterion.
- The RFP PDF.

## 6. Proposed layout (when Adi says go)

- **`src/kairos/fairing_impact.py`.** Contents:
  - `half_shell_areas(geometry)` returns the face, edge, end and tumbling areas.
  - `beta_cases(mass_kg, cd=(1.0, 1.2, 1.5))` gives the low, central and high β.
  - `jettison_state(F)` returns (t, r_eci, v_eci).
  - `fall(r, v, t0, beta, mis, dv=0, wind=None)` returns the impact dict, with the same keys as `iip.impact_point`.
  - `drift_bound(beta, envelope)`.
  - There is no module-level state, and the vehicle and mission are passed in.
- **`scripts/fairing_impact.py`.** Runs every in-period day × 3 β × 2 halves and writes
  `results/AE443_FairingImpact_daily.csv`, plus a map figure.
  - It reuses the per-day ascent of `iip_trace.py`. That costs about 1 s per day, so the whole script takes about 1 min
    serial, or under 30 s on 8 workers.
  - Add it to `scripts/run_all.py` after `iip_trace`.
- **`notebooks/AE443_FairingImpact.ipynb`** (thin). Map of the impact points per day and β, with the vacuum IIP and the
  stage-1 footprint. Plots of fall-time and drift bound versus β.
- **`tests/test_fairing_impact.py`.** Checks:
  - β → ∞ / drag off reproduces `iip.impact_point` within 0.1 km and 0.1 s (the scratch script already matches).
  - The impact speed at β tends to √(2βg/ρ₀) near sea level.
  - Lower β gives an impact shorter of the vacuum IIP (monotonic).
  - ±Δv gives symmetric crossrange in a non-rotating case.
  - The half-shell areas match hand values.

## 7. Optional extras (not core)

- **Dispersion footprint.** Re-fly the 1,000 k = 3 draws of `results/AE443_DispersionsPO_samples.csv` on the fixed
  policy, as `scripts/s1_footprint.py` does, take the dispersed jettison states, and draw β, C_D, Δv and a
  random-direction wind scale.
  - Cost: about 0.2 s per ascent plus about 0.1 s per fall, so about 48k × 0.4 s ≈ 40 min on 8 workers for all days.
  - Alternatively, Apr 6 + Apr 28 only, in about 2 min.
  - The footprint statistics can reuse `s1_footprint.offsets_km` / `footprint_stats`.
- **Recovery (remark only, not baseline).** The halves land at 5–22 m/s after a 20–60 min fall, about 100–200 km from
  the US coast. That fall is mild enough that recovery with a parafoil and ship would be conceivable. It would add mass,
  which the budget does not carry.

## 8. Open questions for Adi

1. **Is the fairing mass right?** 175 kg is about 1.1 kg/m² of shell; the 4.5 m × 13.1 m geometry suggests several
   times that. Ask payloads or structures. Meanwhile, run 175 kg as the baseline and Charlie's 617 kg as a β sensitivity.
2. **Accept the assumed β 3 kg/m², range 1.5–30, and Δv 2 m/s (1–5), split crossrange?** These are the only genuinely
   missing inputs.
3. **What is the criterion?** A standoff from land like DSP-001 (proposal: DSP-00x), or should we just hand range the
   points? Should we ask range whether the stage-1 hazard area may cover the fairing? The halves land 7–57 km from the
   stage-1 nominal (preliminary).
4. **Winds.** Use a windless point plus a drift bound from the KSC 95 % envelope, or skip wind?
5. **Jettison criterion.** Keep ½ρV³ = 1,135 W/m² (112 km), or the CDR config's 120 km?
6. **RFP PDF.** It is missing from `docs/rfp/`. Can you add it, so we can confirm no LV requirement covers jettisoned
   hardware?
7. **Side note (found while scoping): range README wording.**
   - `docs/range_package_2026-12-11/README_range.md` says the stage-1 fall is "with drag on a tumbling stage". But
     `kairos.s1_footprint` uses the drag-free IIP. The drag shift was ≤ 40 km, measured in the old Stage1Impact notebook
     on Charlie's basis.
   - Fix the wording, or rerun the drag shift on the 12-10 basis?
