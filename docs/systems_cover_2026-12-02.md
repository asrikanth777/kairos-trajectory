# Trajectory requirements update and disposal study: cover note for Systems

Dec 3, 2026 · Adi Srikanth (Trajectory / GNC). Updated with the 50-year Monte Carlo.

The trajectory / GNC requirements sheet is brought up to the current baseline and gains six disposal requirements
(TRAJ-DSP-001 to -006). Five decisions at the end need Systems to agree or route.

## What is attached

- `Trajectory_GNC_Requirements_2026-12-03.xlsx`: the revised workbook. Changed cells are filled pale yellow; the six
  new rows are at the end of the Requirements sheet.
- **Changes** sheet (last tab): old text, new text and source for every change (41 cell edits on 25 rows and the SRR
  Notes, plus the 6 new rows), then the open decisions.
- Dispositions (column H) are unchanged on existing rows; suggested changes are on the Changes sheet.
- Numbers come from the trajectory code and its generated results (pad LC-48, finite pitch-over baseline), not typed by
  hand. Margins are quoted as after TMI / beyond the 250 m/s reserve / beyond reserve + 100 m/s allowance.

## What changed since the Nov 8 sheet

| Row(s) | Change | Why |
|---|---|---|
| ASC-001, ORB-002, MSN-005 | Pad LC-39A → LC-48; latitude floor 28.44°; launch times shift ~5 s | Ground ops decision, 2026-11-24 |
| ASC-004, GNC-002, PERF-003 | Instant 1.36° kick → finite pitch-over (0.5948 °/s to q = 150 psf, 6 s blend); −0.33 m/s | Baseline decision, 2026-11-24 |
| ASC-005, ASC-006 | Max-q 35.8 kPa nominal, 40.8 at +5 % S1 thrust, 42.7 in the 95 % KSC wind; q·α ≈ 351 kPa·deg (no load relief) | Wind study with NASA/TM-2008-215633 |
| ORB-004 | Restated: TMI on either of the next two revolutions for coasts ≤ 197 min (daily optimal time) / ≤ 203 min (anywhere in the window); cost ≤ 3.0 m/s, margin ≥ +172 m/s | Missed-pass study; old "≤ 179 min" left out the nominal coast |
| GNC-008, PERF-004 | Gimbal trim: worst engine-out 2.61° of the 5.8° limit; allowable q·α 1,282 / 683 kPa·deg (3 / 2 engines) | Trim study; closes the engine-out trim open item |
| PERF-001 | Adds RSS of sensitivities (284 m/s) and dispersion MC: P(margin < reserve + allowance) 0.8 / 1.6 / 13.3 % (Apr 6 / Apr 28 / C3 11), stage 1 thrust known | Dispersion MC, 2026-11-28 |
| MSN-004 | C3 11: +456 / +206 / +106 m/s; fairing costs 2.78 m/s per 100 kg, zero margin beyond allowance at 3,812 kg | Fairing sweep (fairing not yet in GLOM) |
| MSN-007 | Worst day Apr 28: +533 / +283 / +183 m/s; all 48 days close | Pitch-over rerun |

## New disposal requirements

| ID | Tier | Requirement (short) | Headline result | Owner |
|---|---|---|---|---|
| DSP-001 | 2 | Stage-1 99.73 % impact footprint in the range hazard area, ≥ [TBD] km from land | Nominal 1,437–1,452 km downrange. Open loop: −1,010 / +325 km about nominal, to 31 km of Bermuda (May 13) and 48 km of the US coast (Apr 6). With stage-1 thrust known: ±77 km, ≥ 225 km from land | Trajectory; range sets values |
| DSP-002 | 1 | Stage-2 P(Mars impact) < 1×10⁻⁴ within 50 yr | Budget split 5×10⁻⁵ first encounter / 2×10⁻⁵ separation failure / 3×10⁻⁵ 50-yr term. 50-yr MC (5 days × 1,000, n-body + SRP): no impacts; 50-yr term 0–3.5×10⁻⁵ per day, 95 % bounds up to 9.1×10⁻⁵. About its share but not demonstrated; worst-day total 1.1×10⁻⁴ (May 8) at the point estimates, TBR | Trajectory |
| DSP-003 | 2 | TMI aim point biased so the passive stage's first-encounter P ≤ 5×10⁻⁵ at σ = 1 m/s [TBR] | Bias 37,800–270,600 km; spacecraft removes it at 3.8–6.3 m/s. n-body check holds on 4 of 5 days; May 8 8.2×10⁻⁵, so the bias is to be re-solved from sampled points | Trajectory / customer interface |
| DSP-004 | 3 | Separation P ≥ 0.99998 [TBR], unless a failed separation stays on the biased path | Only binds under the conservative reading | Payload Integration / Structures |
| DSP-005 | 3 | Stage-2 collision-avoidance burn ≥ [TBD] m/s and propellant blowdown after separation | Not credited; a 3 m/s burn would cut the spacecraft cost to 2.2–4.2 m/s | Propulsion |
| DSP-006 | 2 | Failed-restart re-entry casualty risk < 1:10,000 | Not started; needs a materials list for DAS | Systems / Structures |

Policy note: NODIS lists NPR 8715.24 as expiring 2026-09-24 with a replacement pending, so DSP-002 cites the NASA
Planetary Protection Handbook (NASA/SP-20240016475, App. 5) and NASA-STD-8719.27. The RFP has no disposal requirement.

## Decisions and inputs Systems needs to chase

1. **Planetary-protection budget split** (DSP-002): accept 5×10⁻⁵ / 2×10⁻⁵ / 3×10⁻⁵, or set another. Also decide
   how to treat the 50-year term: it is about 3×10⁻⁵ but its 95 % bound is not inside it with 1,000 samples. Accept
   on point estimates, ask for more samples / all 48 days, or trade a larger bias (higher spacecraft TCM).
2. **Stage-1 thrust knowledge** (Propulsion): Raptor 3 thrust dispersion and whether stage 1 gets a measured-thrust
   guidance update. It sets the stage-1 footprint (1,300 km vs 150 km long) and which dispersion-MC bracket applies.
3. **Range** (Ground ops): hazard-area dimensions and land stand-off for DSP-001; May 12–14 pass near Bermuda (waiver,
   dogleg or drop from the backup list).
4. **Customer**: TMI accuracy (TMI-003; σ = 1 m/s assumed) and acceptance of a bias-removal TCM up to 6.3 m/s.
5. **Payload Integration**: separation reliability, or confirmation that a failed separation leaves the stack on the
   biased path (closes DSP-004).

Carried over: MSN-006 daily-window basis; ASC-002 6 g cap has zero transient margin (LV-021); GNC-003 roll target;
structures q and q·α allowables.

## Limits to state with these results

- Stage-1 footprint: drag-free, windless, planar, no guidance or attitude errors (crossrange underestimated), no
  breakup debris.
- Stage 2: the 50-year MC covers 5 of 48 days at 1,000 samples. Returns cluster at resonant epochs (10–44 yr), so
  the bounds are optimistic. The flux estimator assumes uniform B; outgassing and venting are not modelled; Cr is
  assumed. The first-encounter bias is a linear design, checked in n-body on 5 days.
- Detail: `docs/disposal_2026-12-02.md`, `docs/planetary_protection_2026-11-28.md`.
