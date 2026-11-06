# AE443 — Launch Window, Dates and Backup Plan (reviewer answers)

*From `AE443_LaunchPeriod.ipynb`, updated 2026-11-02 (conservative period start). Range limits: KSC launch azimuth 37°–114° and inclination 39°–57° (FAA, Spaceports by State). Figures: `fig_launch_direction.png`, `fig_launch_period.png`. Daily data: `AE443_LaunchPeriod_daily.csv`.*

## Reviewer questions — answers

### Q1. Define the launch window
| Term | Meaning (AE 442 Lecture 6 slides 51, 54) | Our value |
|---|---|---|
| **Launch period** | The range of **days** the mission can launch | **2033-04-06 to 2033-05-23, 48 days** (Apr 1–5 conditional) |
| **Launch window** | The span of **time on one day** a liftoff still reaches the target orbit | **144–189 min** every day of the period (10 m/s margin budget); the conditional days Apr 1–5 are shorter (26–127 min) |
| **Optimal launch time (T-0)** | The instant in that window using the minimum-inclination plane | Tabulated daily (§3) |

What sets the limits:
- **Period start:** the northern range-safety limit, applied conservatively. The flight azimuth clears 37° from Apr 1,
  but only by 0.1–1.3° on Apr 1–5, and how the range measures the limit is not yet confirmed. The primary period
  requires 1.5° of clearance (a judgment hold) and starts **Apr 6** (1.9° clear). Apr 1–5 are conditional on a range ruling.
- **Period end:** C3 ≤ 11 km²/s² (RFP LV-004). After May 23 the C3 rises above 11.
- **Daily window:** away from T-0 the vehicle must fly a higher inclination. The window closes when the azimuth reaches
  the range limit or the margin lost reaches 10 m/s (§4b).

### Q2. Launch day, time, range and backup dates
| Item | Value |
|---|---|
| Primary (reference) launch date | **Wednesday 2033-04-06** |
| Optimal launch time | **13:51:24 EDT** (17:51:24 UTC) |
| Launch window that day | **12:34–14:58 EDT** (144 min; ≤ 10 m/s of margin at the edges) |
| Launch site | KSC LC-39A, 28.608° N, 80.604° W (LC-48 would launch ≈ 4 s earlier) |
| Launch direction | Flight azimuth **38.9°** over the ground (inertial 41.2°), inside the KSC limits 37°–114° (FAA); inclination 54.6° inside the FAA 39°–57° |
| Orbit | 250 km circular parking orbit, inclination 54.6°; TMI cutoff 14:16:39 EDT (T+25:16; 6 g throttle cap) |
| Departure | C3 8.430 km²/s², 178-day Type I transfer, Mars arrival 2033-10-01 |
| Margin | +574 m/s beyond TMI, +324 beyond the 250 m/s reserve, +224 beyond reserve and 100 m/s allowance |
| Launch period ("range of dates") | **2033-04-06 to 2033-05-23** (48 days); Apr 1–5 conditional on range approval |
| Backup dates | **Every following day through May 23**, at that day's optimal time and inside its window (named list in §5: B1 Apr 7 13:44:02, B2 Apr 8 13:38:01, …) |
| Mar 15–31 | Excluded: flight azimuth 35.4°–36.7° (below 37°); Mar 17–21 also exceed 57° inclination |

### Q3. Image from the launch site showing launch direction
See **§6** (`fig_launch_direction.png`). It shows the launch corridor over the Atlantic with ground tracks to orbit
insertion, and the Cape with both pads and the azimuth arrows.

### Q4. Entrance criteria for trajectory
See **§7**. Twelve proposed PDR entrance criteria with status (10 met, 2 not met: dispersion analysis and off-nominal
cases), plus launch-day go/no-go criteria. The official review criteria are still to be issued by the instructor.

> **Correction (2026-11-01).** Earlier versions compared the **inertial** azimuth to the range limits, which put the
> period start at Mar 15. Range limits apply to the direction **over the ground**, which is ≈ 2.4° smaller for a
> north-east launch. Mar 15–31 (35.4°–36.7°) fall outside the 37° limit, so the period now starts **Apr 1**.
> Limits confirmed from the FAA spaceport data (37°–114° azimuth, 39°–57° inclination), replacing the secondary sources;
> a brief 35°–120° trial and the Burke handbook's 40°–115° (Bate, Mueller & White 1971) are superseded. The
> reference date and its backups are unchanged.
>
> **Update (2026-11-02): conservative start.** Apr 1–5 clear 37° by only 0.1–1.3° and the answer depends on how the range
> applies the limit. The primary period now requires 1.5° of clearance and runs **Apr 6 – May 23 (48 days)**; Apr 1–5 are
> conditional. Under the strictest reading even Apr 6 clears by only ≈ 0.5°, so a powered-flight impact-point trace is
> the planned closing analysis.

## Primary and backup dates (LV-009)

**Facts from the table:**
- **48 consecutive days (Apr 6 – May 23)** in the primary period, plus 5 conditional days (Apr 1–5), one launch window per day (§4b); every day closes beyond the reserve and
  allowance.
- Mar 15–31 meet C3 ≤ 11 and close on performance, but the flight azimuth (35.4°–36.7°) is north of the FAA 37° limit (and Mar 17–21 exceed 57° inclination).
- The optimal launch time moves 7–8 min earlier per day through early April, bottoms near 12:51 EDT around Apr 20–22,
  then moves later in May; the flight azimuth swings to due east from May 16.
- A delay costs little margin; it costs the **customer** arrival v∞ (3.31–4.49 km/s) and arrival date.

**Recommended rule (for the team to adopt):**
1. **Reference (design) date: 2033-04-06**, optimal 13:51:24 EDT, window 12:34–14:58 EDT — handbook-matched
   minimum-C3 Type I case; all analyses use it.
2. **Launch period: 2033-04-06 to 2033-05-23** (48 days); the reference date is also the opening day. **Apr 1–5 are
   conditional:** usable only if the range confirms a heading within 1.5° of 37° (they close, +214 to +222 m/s, but have
   short windows: 26–127 min).
3. **Backups: every following day** to May 23, at that day's optimal time, inside that day's window. **Recycle:** 24 h if
   the vehicle and pad allow, otherwise the next day the ground team can support (cadence is an operations input).
4. **No-later-than:** May 23 (C3 = 10.83). A launch after May 23 still closes on performance (+263 m/s beyond reserve
   and allowance on May 24) but exceeds the RFP's C3 ≤ 11 sizing range and raises arrival v∞ — extending the period is
   a customer decision, not a vehicle limit.
5. **If range safety approves a lower azimuth** (the FAA says "typically" 37°; a waiver to ≤ 35.4° and > 57° inclination), the period reopens to
   Mar 15 (70 days; worst day Mar 15 at +97 m/s beyond reserve and allowance).
6. **Within a day:** launch at the optimal time; holds may use the daily window (§4b, 10 m/s budget); if the window
   closes, recycle to the next day.

## Entrance criteria for trajectory

The RFP says review entrance, success and exit criteria "will be issued separately" (Section V). Until they are, these
are the **trajectory entrance criteria we propose for PDR** ("does the integrated preliminary vehicle design close?"),
with status. Replace or align them when the instructor issues the official list.

| # | Entrance criterion (trajectory) | Evidence | Status |
|---|---|---|---|
| T1 | Mission design baseline defined: reference date, launch period, C3, DLA, RLA, TOF, transfer type | Porkchop §3, §9–10; this notebook §3 | **Met** (2033 vs RFP 2034 to confirm in writing) |
| T2 | Launch site and azimuth corridor defined, inside range limits | OrbitCalcs §8; §3, §6 here | **Met** (pad LC-39A vs LC-48 open; range limits from FAA spaceport data) |
| T3 | Parking orbit and departure architecture defined | OrbitCalcs §3–4; Stage2Sim §6–7 | **Met** (250 km rationale to record) |
| T4 | Ascent trajectory closes to the parking orbit with vehicle-specific losses (LV-006) | Stage2Sim §6, §8 | **Met** (preliminary: Isp from Propulsion; generic C_D(Mach)) |
| T5 | TMI defined: Δv, timing, finite burn, targeting | Stage2Sim §7 | **Met** |
| T6 | Positive margin on every day of the launch period, beyond reserve and allowance | §4 here | **Met** (worst +189 m/s, Apr 28) |
| T7 | Daily launch window and backup-date rule defined (LV-009) | §4b, §5 here | **Met** (rule to be adopted by the team; recycle cadence open; 37° convention pending, Apr 1–5 conditional) |
| T8 | Trajectory outputs delivered to other subsystems: max-q, acceleration profile, event timeline, burn durations, coast, throttle range | Stage2Sim §6–8c; results workbook | **Met** (q·α for loads open) |
| T9 | Analysis tools verified (analytic checks, convergence, cross-model comparison) | Check cells in every notebook; Stage2Sim §8b–8c | **Met** (Saturn V validation open) |
| T10 | Trajectory requirements written and traced to the RFP | `Trajectory_GNC_Requirements.xlsx` | **Met** ([TBD] values open) |
| T11 | Dispersion analysis (insertion and TMI accuracy) | — | **Not met** (CDR-level; Monte Carlo) |
| T12 | Off-nominal cases: missed TMI pass, engine-out | — | **Not met** (missed-pass planned) |

**Day-of-launch trajectory commit criteria** (if the question means launch-day go/no-go rather than a design review):
liftoff inside that day's window (§4b); upper-level winds inside the design profile (q·α limit, TBD with Loads);
range clear along the corridor (§6); targets loaded for the day's asymptote (C3, DLA, RLA from §3); vehicle
performance state consistent with a positive margin for that day (§4).
