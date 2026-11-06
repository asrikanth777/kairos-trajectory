# AE443 Kairos — notebook review and figure rebuild (2026-11-02)

Six notebooks reviewed, re-run, and given new report figures. Each notebook has its own findings file
(`AE443_<Name>_findings.md`) with the full validation table. All six were run together in one folder:
no errors, and Stage1Impact reads the new Stage2Sim correctly.

**Bottom line:** no headline number changed. Every number we checked against the baseline list either agreed
or, in two cases, a launch time moved by 1 s because of seconds truncation in a newer astropy version.
Ephemeris-based results were run on **DE421** (DE440s cannot be downloaded here). DE421 agrees to about 0.04 s of
launch time at the baseline. **Re-run with `de440s.bsp` before quoting final numbers.**

## The story the figures now tell
| # | Question | Notebook | Figure takeaway |
|---|---|---|---|
| 1 | When can we go? | PorkchopPlots | Only spring 2033 serves a "2034" mission; no calendar-2034 departure reaches the C3 band |
| 1 | | | 2033 Type I porkchop: baseline sits at the minimum; Apr 1 operational start marked |
| 1 | Why Type I? | | Type II saves the LV 171 m/s but costs the spacecraft 276 m/s at capture and +94 days |
| 2 | What must the vehicle do? | OrbitCalcs | An elliptical parking orbit only moves Δv between burns · C3 sets TMI Δv · altitude cost: ideal vs simulated |
| 2 | | | Departure geometry to scale: pad → insertion → 16.8 min coast → TMI point 151° before the asymptote |
| 3 | How was the model built? | AscentSim | Max-q after each model change (US76 +25 %, C_D(M) −2 %, kick +4 %) vs the Saturn V band · atmosphere error in the max-q band · stage-1 profile |
| 4 | Does it close? | Stage2Sim | Liftoff to TECO in 25 min · **Δv waterfall: closes with 223 m/s to spare** · q and acceleration timeline · margin vs altitude |
| 5 | Every day? | LaunchPeriod | All 48 days close (≥ +187 m/s); 37° limit + 1.5° hold sets the start (Apr 1–5 conditional), C3 ≤ 11 the end · 144–188 min daily windows · launch-direction map |
| 6 | Where does stage 1 land? | Stage1Impact | ≈1,430 km downrange; at sea every day but within 200 nmi of a coast on 30 of 48; May 12–14 within 121–190 km of Bermuda |

## Decision applied 2026-11-02: conservative period start
`AZ_HOLD = 1.5°` in LaunchPeriod: the primary period needs the T-0 flight azimuth to clear 37° by ≥ 1.5°.
**Period Apr 6 – May 23, 48 days**; Apr 1–5 (0.1–1.3° clear) are conditional on a range ruling. Worst day still Apr 28
(+187 m/s); shortest window 144 min (was 26). Stage1Impact re-run: 30 of 48 impacts within 200 nmi of a coast (was 35/53);
closest US-coast impact 262 km (Apr 6). The 1.5° is a judgment hold, not a derived margin; under the strictest reading
Apr 6 clears by only ≈ 0.5°, so the powered-flight IIP trace remains the closing analysis.
Not yet updated: the Summary notebook's status table and `AE443_Upcoming_Work.md` (project docs).

## Issues that matter (ranked)
1. **The launch-period start rests on a 0.05–0.1° margin and a convention.** Apr 1's flight azimuth is 37.05–37.1°
   against the FAA 37° limit. The opening day depends on whether the range applies the limit to the launch heading
   or to a map corridor, and on the velocity used in the conversion. Using the inertial azimuth, the period would
   open Mar 15. The April ground tracks also lie north of the straight 37° ray. Get the 45th SW / range definition
   before calling Apr 1 firm.
2. **The Archimedes throttle floor is fragile** (Stage2Sim). TECO throttle is 0.657 against a 0.65 floor, only 136 kg
   of propellant of headroom. At higher C3, or with the reserve used, the engine sits at its floor and acceleration
   rises above 5 g (up to 5.8 g with the stage burned dry, just under the 6 g Appendix A limit).
3. **The yaw penalty is probably a lower bound** (Stage2Sim). The formula v⊥²/(2ΔV) = 6.3 m/s is correct, but stage 1
   flies at zero angle to the air, so it cannot cancel the sideways velocity; stage 2 has to. That gives about
   12 m/s, roughly −6 m/s of margin. The number is unchanged; the gap text is updated.
4. **The 250 km rationale is still missing.** The ideal model says 250 km costs 19 m/s against 200 km; the full
   simulation says about 98 m/s, five times more. Argue the choice from the simulation and name the constraint.
5. **Section I of AscentSim mixes computed and uncomputed rows.** Max-q 34.5/33.7/33.2 kPa and the 33.7/35.6/39.8
   kick sweep are not reproduced in the notebook, but the sensitivity ranking leans on them. They are now
   labelled; re-run them or drop them.
6. **Stale text, fixed:** the "Mar 15 – May 23" period in Porkchop §9–10 and OrbitCalcs §8 is now labelled as the
   C3-only envelope; flight azimuth "35.4–36.9°" → 35.4–36.7°; waiver value 35.3° → 35.4°; azimuth offset
   "≈2.5°" → ≈2.4°; TMI burn 90 s → 88.5 s and ignition lead 47 s → 46 s; Stage2Sim ΔV 7,515 → 7,486; AscentSim's
   "agrees with Stage2Sim 36.31" (it agrees only with the frame-check row; quote 35.8 kPa from Stage2Sim).
7. **Smaller:** the Porkchop §7 decision table uses 200 km TMI values and a 420 m/s due-east rotation credit
   (should be 409, so the LV saving is 171, not ≈180); pad latitude differs between notebooks (28.447° vs
   28.608°, effect < 20 km on the impact point); AscentSim's wind table uses old max-q conditions;
   WGS-84 vs HW7 constants change the margin by only +0.2 m/s.

## Open items (owner: you unless noted)
- Re-run all with DE440s; apply the Oct 23 Porkchop citation edits (still not applied).
- Range: how the 37° limit is applied (decides Apr 1–5). Primary 45th SW document.
- Charlie / propulsion: Archimedes throttle floor and the cap/floor policy below 11.8 t; final Isp.
- Decide May 12–14 (Bermuda): drop from backups, dogleg, or waiver. Compute the powered-flight IIP
  (April tracks pass ≈10 km from Cape Hatteras).
- Write the 250 km rationale; decide the yaw-penalty basis (6 vs 12 m/s).
- RLA 270.0° vs handbook 271° (unchanged; ≈4 min launch time per degree).
