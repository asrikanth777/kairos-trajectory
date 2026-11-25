# Closing the sim gaps: plan for Nov 16 – Nov 29, 2026

Written 2026-11-15, after the refactor (commits `cf7b394`, `d3c4d68`, `ce68800`). Each gap below now plugs into one
module. Numbers marked *(run)* come from code at `ce68800`. Numbers marked *(est.)* are hand estimates. Numbers marked
*(assumed)* have no source yet.

Baseline today: margin **+568 / +318 / +218 m/s** (after TMI / beyond 250 m/s reserve / beyond reserve + 100 m/s
allowance) *(run)*.

---

## 1. The gaps, ranked by what they can do to the margin

| # | Gap | What the code does now | Size | Module | Blocked on |
|---|---|---|---|---|---|
| 1 | **Stage-2 unbooked mass**: residuals, ullage gas, chill-down/start propellant, settling/RCS, boil-off | none booked; all propellant burned | **160–430 m/s** *(est., slide 7)*, ≈ 34 m/s per 100 kg on S2 | `vehicle`, `stage2`, `tmi_burn`, `flight` | Charlie, propulsion |
| 2 | **Fairing mass** | switch exists, 0 kg in baseline | −2.8 m/s per 100 kg; 1,500 kg placeholder = **−42 m/s** *(run, §9b)* | `vehicle`, `flight` | structures, Charlie |
| 3 | **Stage-1 residuals + ullage gas** | none booked | 70–180 m/s *(est.)*: residuals alone 23–58 m/s at 0.21–0.53 % of load | `vehicle` | Charlie, propulsion |
| 4 | **Stage-1 engine model**: constant thrust, trajectory-averaged Isp 341.8 s, no ambient-pressure term | constant | S1-thrust sensitivity rows carry ≈ ±40 m/s model error | `vehicle.Engine`, `stage1` | propulsion (SL/vac Isp, exit area) |
| 5 | **Staging sequence** | MECO → S2 ignition coast 4 s *(placeholder)*; instant MECO and S2 start; no separation push | a few m/s per extra second of coast *(est.)* | `mission.t_stage_s`, `stage1`, `stage2` | propulsion (timeline) |
| 6 | **Instantaneous pitch kick** | velocity rotated 1.362° in one step at T+10 s, then a pure gravity turn | −1.2 m/s closure term *(run)*; real pitch-over costs single-digit m/s *(est.)*. **2026-11-24: modelled and made the baseline, −0.33 m/s *(run)*, `docs/pitchover_2026-11-24.md`** | `stage1`, `steering` | propulsion (gimbal rate) |
| 7 | **Planar (2-D) flight** | out-of-plane pad speed 308 m/s charged as a 12.3 m/s yaw penalty | IIP planar error "tens of km" vs **21 km** Hatteras clearance *(est.)* | new 3-D EOM; `iip` | none |
| 8 | **No winds; generic aero** | C_D(Mach) lecture curve; C_N Allen-Perkins ±30 % | q·α and lateral load are zero by construction | `aero`, `stage1` | aero (vehicle data), structures (q·α limit) |
| 9 | **Mixed Earth constants** | HW7 in the ascent, WGS-84 in IIP / missed pass | small; consistency | `constants` | none |
| 10 | **Missed-pass boil-off** | listed "not modelled" in CLAUDE.md | falls out of #1 (rate × extra coast) | `missed_pass` | propulsion (boil-off rate) |

Still out of scope for these two weeks: stage-2 engine-out, transients (LV-021), full 6-DOF.

---

## 2. Notes on the three you raised

**Fairing mass.** You need it. Two questions go with the mass:

- Is a fairing already inside the 512,446 kg GLOM? The code adds it on top, so if it's already in there it's counted
  twice.
- The jettison time (T+201.1 s, 18.4 s after S2 ignition, 115.6 km *(run)*) is computed on the trajectory flown
  without a fairing. Once the mass is real, compute the jettison time on the trajectory that carries it.

**Instantaneous kick.** It's unrealistic, but it costs little margin, because the pitch-over happens at near-zero q.
It matters for three other reasons:

- the optimum kick angle (tuned for an instant rotation) will shift;
- the steering and gimbal demand right after the kick is zero by construction;
- reviewers will ask about it.

The fix is a finite pitch-over: after the vertical rise, pitch the thrust at a set rate (≈ 0.5–1 °/s *(assumed)*,
ideally the gimbal-rate limit) until the flight-path angle reaches its target, then hand over to the gravity turn. It's
one new steering phase in `stage1.py`. It changes the golden numbers, so update `tests/golden/stage2sim_golden.json`
on purpose.

**Stage sep → fairing sep.** This interval is already modelled: MECO T+178.7 s → 4 s coast → S2 ignition T+182.7 s →
fairing T+201.1 s *(run)*. The real gaps:

- fairing mass is zero, so the timing has no effect yet;
- the 4 s coast is a placeholder (real vehicles: ~7–10 s);
- MECO tail-off, S2 start-up ramp and the separation push aren't modelled.

Don't confuse this with "Separation TECO + 60 s" in CLAUDE.md. That is spacecraft separation after TMI.

---

## 3. What to ask other members (send Monday, Nov 16)

### Charlie (sizing)
1. What do S1 and S2 dry mass include: residuals, pressurant/ullage gas, RCS? Is a fairing anywhere in GLOM?
2. Residual fraction per stage (% of loaded propellant). The 0.21–0.53 % on the slides has no source.
3. The 250 m/s (≈ 736 kg) reserve: is it deliberate usable propellant, or "whatever is left"? On top of residuals, or
   does it cover them?
4. 250 tf per engine vs ~280 tf published for Raptor 3: is the derating deliberate? (Verify the published figure.)
5. Inert fractions: S1 3.9 % (16.1 t dry), S2 hardware 5.5 % (5.47 t). Where do they come from (reference vehicle or
   mass estimating relationship)? Is there a growth allowance?

### Propulsion
1. Raptor 3 sea-level and vacuum Isp, and nozzle exit area (for the ambient-pressure thrust model, gap #4).
2. Tank ullage pressure and gas temperature at burnout, per stage. Autogenous or helium?
3. Chill-down / start propellant per ignition (S2 first burn, TMI restart). Settling/RCS propellant before the
   restart.
4. S2 boil-off rate in the 250 km parking orbit [kg/hr].
5. Staging timeline: MECO → separation → S2 ignition, and the S2 start-up thrust ramp.
6. Gimbal rate limit and throttle range (the engine-out assumptions list the rate as unknown).

### Structures
1. Fairing mass (1,500 kg is a placeholder) and jettison criterion (½ρV³ < 1,135 W/m² is assumed).
2. q and q·α limits (max-q is 35.8 kPa now; 40.8 kPa at +5 % S1 thrust).

### Aero
- C_D vs Mach and C_N vs angle of attack for the actual vehicle.

### Range / instructor / customer
- Range: ruling on the 37° azimuth convention (Apr 1–5 conditional on it).
- Instructor: written agreement that the "2034 opportunity" = spring-2033 departure season.
- Customer: TMI accuracy requirement (TMI-003).

**The ones that move the margin:** Charlie 1–3 and propulsion 2–4. Chase those first.

---

## 4. Two-week schedule

None of the plumbing waits on inputs. Each new item goes in with a **zero / off default**, so the baseline and golden
tests stay put, and the booked values run as a named variant next to the baseline. The baseline changes only on your
say-so.

### Week 1 (Nov 16 – 22): plumbing that needs no inputs
- [ ] Mon: send the asks in §3.
- [ ] Booked-mass fields on `Stage` / `Vehicle` (residuals, ullage gas, start propellant per ignition, settling,
      boil-off rate). Wire them into `stage2.fly`, `tmi_burn`, `flight` (margin computed from usable propellant
      only), `tanks.py` (remove the fairing `NotImplementedError`) and `missed_pass` (boil-off over the extra
      coast).
- [ ] Fairing: fly it in the booked variant, with the jettison time computed on the trajectory that carries it.
- [ ] Ullage gas mass derived from the tank volumes in `data/inputs/*fluid_columns.csv` × gas density at the
      pressure and temperature propulsion supply (placeholder until they reply).
- [ ] Staging coast 4 → 10 s as a sensitivity row.
- [x] Finite pitch-over as a steering phase (2026-11-24, `docs/pitchover_2026-11-24.md`). Baseline since 2026-11-24; golden stays on the instant kick as an algorithm regression.
- [ ] Unify Earth constants (one `Earth` everywhere, or document why IIP keeps WGS-84).
- [ ] Tests: booked mass at zero reproduces golden; each item's margin cost matches the rocket-equation hand
      estimate.

### Week 2 (Nov 23 – 29): physics that needs inputs, plus 3-D
- [ ] Drop in Charlie's and propulsion's numbers as they arrive. Rerun `scripts/run_all.py` and report the new
      margin triple next to the old one.
- [ ] Stage-1 ambient-pressure engine model: T(h) = T_vac − p_a·A_e and Isp(h). Charlie's Δv is built on 341.8 s,
      so report the disagreement; don't "fix" his sizing.
- [ ] 3-D point-mass EOM (at least for the IIP trace) to retire the planar error vs Hatteras.
- [ ] If aero/structures data arrives: winds, q·α and the lateral-load check.

---

## 5. Decisions only you can make

1. Does the 250 m/s reserve absorb residuals, or sit on top of them? (Charlie's answer may decide it.)
2. Who writes each item: you write and I review (CLAUDE.md default), or I do the plumbing and you review (as for the
   refactor)?
3. Placeholder values: start from the slide ranges tagged *assumed*, or wait for inputs?
4. Priority if time runs short: margin closure (#1–#5) or loads/IIP credibility (#6–#8)?

## 6. Assumptions in this plan (check them)
- Charlie's dry masses contain none of the booked items (inferred from the 2026-11-12 unbooked-mass doc, not
  confirmed).
- Boil-off only during the parking coast; none from stage 1 or during powered flight.
- Start/chill-down losses are instantaneous mass drops at ignition, not a thrust ramp.
- Residuals don't change engine performance: Isp stays back-solved from the full load.

Related: `docs/unbooked_mass_fairing_s1residuals_2026-11-12.md`, CLAUDE.md "Known model limits" and "Open items".
