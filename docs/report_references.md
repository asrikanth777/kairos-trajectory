# References for the report section "Trajectory and Vehicle Performance"

Compiled 2026-12-10 from the citations already used in the code and docs (`src/`, `scripts/`, `docs/`, notebooks).
Nothing has been added from memory beyond completing standard bibliographic fields.

**Flags**
- **[confirm]** The repo itself marks the item as unconfirmed (edition, exact document, or which handbook). Check it
  before citing.
- **[secondary]** A secondary source is in use; get the primary.

Numbers [n] are suggestions for the report's reference list. Reorder to match your citation style.

---

## A. Governing documents and team inputs

1. **Kairos Mars Launch Service RFP**, AE 443 Fall 2026, *Small Launch Vehicle Request for Proposal*
   (`docs/rfp/AE443_Fall2026_SLV_RFP.pdf`).
   - Supports: requirements LV-001 to LV-009 and LV-021 to LV-024; ICD App. A3 (6.0 g axial / 2.0 g lateral); App. A4
     (payload attach and separation: sequence, velocity, tip-off, timing, recontact); C3 band 8–11 km²/s².
   - The RFP sets no TMI accuracy and no reliability / success-probability figure (checked 2026-12-12); TRAJ-TMI-003
     is a derived requirement. §VII encourages Monte Carlo dispersion analysis.
2. **Team B, *LV Mass and Cost Budget***, revision of 10 Dec 2026 (`data/inputs/LV_Mass_Costs_Budget_2026-12-10.xlsx`).
   - Supports: stage masses, propellant loads, payload 4,312.65 kg, PAF and fairing masses.
3. **Team B, *CDR LV Sizing* (final run)**, 10 Dec 2026 (`data/inputs/CDR_geometry_2026-12-10/`).
   - Supports: tank and stack geometry, propellant densities, and the independent loss cross-check (losses 1,651 m/s).
4. **Team B Propulsion, *Kairos Propulsion Hand Calculations***, 7 Dec 2026
   (`data/inputs/Kairos_Propulsion_HandCalcs_2026-12-07.xlsx`).
   - Supports: tank pressures, autogenous pressurant gas model, chilldown.
   - Chilldown was set to 5 + 5 kg by team decision (10 Dec 2026), not by the sheet formula.
5. **Team B Structures, *Provisional Max-qα Structural Limit: Basis and Assumptions***, 10 Dec 2026
   (`MaxQ_Alpha_Limit_Assumptions.md`).
   - Supports: the 550 kPa·deg provisional qα limit and the 1.25 gust load factor.
6. **Engine performance inputs.**
   - Stage 1 (3 × Raptor 3): 7.357 MN total, trajectory-averaged effective Isp 341.8 s, from the team PDR sizing
     (C. Pluth) and propulsion (3 Nov 2026).
   - Stage 2 (Archimedes): 890 kN, Isp 365 s; minimum throttle 0.65 from the CDR sizing configuration.
   - **[confirm]** The 15° Raptor gimbal capability and the per-engine thrust are "published figures" in our notes.
     Cite the primary source (manufacturer data or a reputable published source) if you quote them.

## B. Course material

7. **AE 442/443 lecture slides** (course, Fall 2026). Fill in instructor, title and slide numbers in your style.
   - Lecture 5, slide 57: C_D versus Mach table (0.42 at Mach 1.3, ~0.35 at Mach 2, ~0.20 at Mach 5).
   - Lecture 5, slides 26–27: TMI Δv from a circular orbit (vis-viva to the hyperbola).
   - Lecture 6, slide 24: launch azimuth, sin β = cos i / cos φ.
   - Lecture 6, slides 28–33: velocity triangle, Earth-relative azimuth.
   - Lecture 11 (incl. slide 41): loss definitions (gravity, drag, steering); Earth-relative equations of motion.
   - Lecture 12 (incl. slides 25–30): ascent rules of thumb (T/W, max-q time, time to orbit, losses); shooting method.

## C. Mission design and astrodynamics

8. Park, R. S., Folkner, W. M., Williams, J. G., and Boggs, D. H., "The JPL Planetary and Lunar Ephemerides DE440 and
   DE441," *The Astronomical Journal*, Vol. 161, No. 3, 105, 2021.
   - Supports: departure asymptote (C3, DLA, RLA).
   - Kernel `de440s.bsp` from NAIF: https://naif.jpl.nasa.gov/pub/naif/generic_kernels/spk/planets/de440s.bsp
9. Burke, L. M., Falck, R. D., and McGuire, M. L., *Interplanetary Mission Design Handbook: Earth-to-Mars Mission
   Opportunities 2026 to 2045*, NASA/TM-2010-216764, 2010. **[confirm]**
   - Supports: the comparison of our baseline departure with the handbook's 2033 Type I minimum (Table 5).
   - Our notes say "likely the handbook; confirm": check this is the document the comparison used.
10. Curtis, H. D., *Orbital Mechanics for Engineering Students*, Elsevier. **[confirm: edition]**
    - Supports: Lambert solver (Alg. 5.2, Eqs. 5.26–5.46), universal-variable propagation (Alg. 3.3), departure
      hyperbola (Ch. 8).
11. Vallado, D. A., *Fundamentals of Astrodynamics and Applications*, 4th ed., Microcosm Press, 2013.
    - Supports: J₂ value (Table D-1), J₂ secular rates (Eq. 9-41), orbit decay (§9.6).
    - Used in the lifetime and parking-orbit work; cite only if those appear.
12. National Geospatial-Intelligence Agency, *Department of Defense World Geodetic System 1984*, TR8350.2, 3rd ed.
    - Supports: Earth gravitational parameter, radius and rotation rate (WGS-84).

## D. Environment

13. NOAA, NASA, and USAF, *U.S. Standard Atmosphere, 1976*, NOAA-S/T 76-1562, U.S. Government Printing Office,
    Washington, DC, 1976.
    - Supports: atmosphere model (US76).
14. Johnson, D. L. (ed.), *Terrestrial Environment (Climatic) Criteria Guidelines for Use in Aerospace Vehicle
    Development, 2008 Revision*, NASA/TM-2008-215633, NASA Marshall Space Flight Center, 2008 (NTRS 20090022159).
    - Supports: KSC design wind and gust for the max-qα study: Table 2-72 (scalar wind envelope), Tables 2-77/2-78
      (99 % shears), §2.4.5 (synthetic profile), §2.3.7.1 (9 m/s discrete gust).

## E. Ascent guidance and engine-out

15. Dukeman, G. A., and Hill, A. D., "Rapid Trajectory Optimization for the Ares I Launch Vehicle," AIAA Guidance,
    Navigation and Control Conference, AIAA 2008-6288, 2008 (NTRS 20080048217).
    - Supports: the finite pitch-over sequence (constant rate from T+10 s to q = 150 psf, 6 s blend) and the
      0.5–1.5 °/s search range.
16. Bryson, A. E., and Ho, Y.-C., *Applied Optimal Control*, 1975.
    - Supports: linear-tangent steering law for stage 2.
17. Mahajan and Condon, AAS 25-844, 2025 (powered explicit guidance). **[confirm: full title and authors]**
    - Cited in the Stage2Sim notebook alongside Bryson & Ho; cite only if you discuss PEG.
18. Boeing, *SA-504 Saturn V Launch Vehicle Emergency Detection System Analysis*, D5-15555-4 (rev. B), Fig. 2-16 and
    §2.3.
    - Supports: the precedent for engine-out steering (the "chi-freeze" variant studied).
19. NASA MSFC, *Saturn V Launch Vehicle Flight Evaluation Report, AS-506 Apollo 11 Mission*, MPR-SAT-FE-69-9.
    - Supporting historical reference (engine-out discussion); optional.
20. Allen, H. J., and Perkins, E. W., body crossflow theory for inclined slender bodies (Allen–Perkins).
    **[confirm: exact report]**
    - Supports: the body-crossflow normal-force term (C_N = 2α + 13α|α|) in the gimbal-trim and max-qα checks.
    - The usual source is NACA Report 1048 (1951).

## F. Launch site and range

21. NASA, *Launch Complex 48* fact sheet, FS-2021-03-218-KSC
    (https://www.nasa.gov/wp-content/uploads/2015/03/launch_complex_48_fact_sheet.pdf).
    - Supports: LC-48 description (clean pad, no fixed tower).
22. FAA, *Spaceports by State*, Kennedy Space Center entry (https://www.faa.gov/space/spaceports_by_state#fl_ksc).
    - Supports: launch azimuth limits 37°–114°. **[secondary]**
    - Notes record 37°–112° in other secondary sources; the 45th Space Wing / Space Launch Delta 45 range document is the
      primary source and has not been obtained.
    - LC-48 coordinates are also from a secondary source (Wikipedia). **[secondary]**
23. Natural Earth, 1:50m coastline and land data set (https://www.naturalearthdata.com).
    - Supports: distance from the stage-1 impact and the IIP to land.

## G. Used in other sections (cite only if those parts appear)

24. NASA, *Planetary Protection Handbook*, NASA/SP-20240016475, 2024 (App. 5).
    - Supports: upper-stage Mars-impact probability; disposal.
25. Emmert, J. T., et al., NRLMSIS 2.1 empirical atmosphere model (2021); Python package `pymsis`.
    **[confirm: full reference]**
    - Supports: parking-orbit lifetime.
26. NOAA Space Weather Prediction Center, *Solar Cycle Progression* (https://www.swpc.noaa.gov/products/solar-cycle-progression).
    - Supports: F10.7 assumptions for the lifetime study.
27. NASA, *Process for Limiting Orbital Debris*, NASA-STD-8719.14C.
    - Supports: re-entry casualty risk (1:10,000) for the failed-restart case.

---

## Where each part of `report_section.md` points

| Section | References |
|---|---|
| Subsystem requirements | [1] (LV IDs, App. A3), [2], [5], [6] |
| Launch site, azimuth, window | [1] (LV-005, LV-007, LV-009), [7] (Lect. 6), [8], [9], [21], [22] |
| Ascent trajectory modeling | [6], [7] (Lect. 5, 11, 12), [8], [10], [12], [13], [15], [16]; validation cross-check [3] |
| Baseline profile / timeline | [15] (pitch-over), [16] (stage-2 guidance), [4] (chilldown) |
| ΔV budget | [7] (Lect. 5, 11), [2], [4] |
| Payload performance and margins | [2], [5], [14] (design wind), [15], [18], [20] |

**Before submission**
- Restore the RFP PDF to `docs/rfp/`.
- Resolve the [confirm] and [secondary] items, especially the range azimuth limits [22] and the handbook [9].
