# Trajectory asks for propulsion

Nov 28, 2026 · Adi

Trajectory needs answers from propulsion on ten items. Rows 1–3 are new and come from the stage-2 planetary-protection study. The rest are carried over from Nov 15. Each has a placeholder or a sweep in the model today. Reply in a comment on the row, or type straight into the table.

## Questions

| # | Question | Why trajectory needs it | What the model uses today |
| --- | --- | --- | --- |
| 1 | Stage-2 RCS after spacecraft separation: usable propellant, Isp, thrust, and which axes it can push along | Sizes the collision-and-contamination avoidance burn (CCAM) that keeps stage 2 off Mars (NASA PP Handbook, App. 5) | CCAM swept at 1 / 3 / 10 m/s, any direction |
| 2 | Blowdown: main propellant left at separation, and can it be vented propulsively (exhaust speed, thrust direction)? | The blowdown burn is the last branch of the impact event tree | Swept at 0 / 10 m/s; about 736 kg (the 250 m/s reserve) is left on a nominal flight, plus residuals |
| 3 | Estimated success probability of the CCAM and of the blowdown | Weights in the impact event tree; there's no flight record to use | 0.99 each, placeholder |
| 4 | Raptor 3 sea-level and vacuum Isp, and nozzle exit area | Ambient-pressure thrust model for stage 1 | 341.8 s trajectory-averaged (confirmed 2026-11-03) |
| 5 | Tank ullage pressure and gas temperature at burnout per stage; autogenous or helium? | Ullage gas mass, booked as inert mass | Not modelled |
| 6 | Chill-down / start propellant per ignition (S2 first burn, TMI restart) and settling propellant before the restart | Booked mass at each ignition | Not modelled |
| 7 | Stage-2 boil-off rate in the 250 km parking orbit [kg/hr] | Missed-pass TMI waits a full extra orbit | Not modelled |
| 8 | Staging timeline MECO → separation → S2 ignition, and the S2 start-up thrust ramp | Staging coast and start-up loss | 4 s coast, placeholder (real vehicles about 7–10 s) |
| 9 | Gimbal rate limit and throttle range | Engine-out and stability studies | Rate unknown; 5.8° gimbal limit; 100 % throttle to the 6 g cap |
| 10 | Minimum SECO-1 → TMI-ignition coast for restart checkout: is 10 min enough? | Sets the daily window rule; a 10 min floor keeps all 48 days if TMI can move to orbit 1 | 10 min, TBR with you and avionics |

For row 10: on late-May launches the orbit-2 contingency coast is 184–198 min, past the 3 h sizing basis. Is that acceptable for propellant conditioning?
