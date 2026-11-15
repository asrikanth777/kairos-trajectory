# Top trajectory risks — SDR R4

Scores: Impact × Probability (1–5 each); priority thresholds from the risk register's Scoring Guide
(Critical ≥ 15, High ≥ 9). Source register: `Risks_Analysis_Trajectory.xlsx`.

| ID | Risk | Impact | Probability | Priority | Mitigation |
|---|---|---|---|---|---|
| TRAJ-RISK-013 *(new)* | Mass budget not closed: residuals, pressurant gas and chill-down unbooked (est. 230–610 m/s vs 184 m/s worst-day spare) | 4 | 4 | Critical (16) | Get ullage pressure/temperature and residual fractions; book as mass; 200 km orbit or resize if needed, by final |
| TRAJ-RISK-015 *(new)* | No structural q·α limit: 95th-percentile winds ≈ 350–390 kPa·deg (est.) exceed the 200 assumed; engine-out boundary moves later | 4 | 3 | High (12) | Get q·α limit from structures; wind and load-relief analysis; rerun engine-out map |
| TRAJ-RISK-014 *(new)* | Stage-1 engine-out before T+31 s loses the mission (allowance kept); trim against the 5.8° gimbal limit not yet checked | 5 | 2 | High (10) | Guidance re-planning after engine-out; trim / controllability check with aero and layout data; set TRAJ-PERF-004 time |
| TRAJ-RISK-008 | TMI restart fails or first pass missed on a first flight | 5 | 2 | High (10) | Checkout gates before restart; next opportunity one orbit later (+90 min); restart and boil-off data from propulsion |

Notes
- TRAJ-RISK-013, -014 and -015 are not yet in the register; IDs and scores are proposed (2026-11-09).
- TRAJ-RISK-003 (Isp shortfall / mass growth) is folded into -013 so the margin risk appears once.
- Engine-out details are on slide 9; -014 is the risk-register view of the same result.
- The wind q·α figure is an unrelieved estimate from a secondary source (AscentSim §J).
