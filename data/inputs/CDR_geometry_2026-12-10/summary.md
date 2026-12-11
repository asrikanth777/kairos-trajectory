# Kairos workflow run



Ascent/sizing convergence: CONVERGED



Engine counts: [3, 1]

Liftoff mass: 474.397 t

Loaded propellant: 449.997 t

Sizing ΔV: 13.180 km/s (bounded-window mode)

Selected diameter: 4.50 m; geometry/engine packaging: PASS

Smallest passing swept diameter: 4.5



## CG and passive static margin screening



Small-angle subsonic cone/cylinder CP; assumed dry mass locations; fairing retained. Not a controlled-flight stability verdict.



- stage1_stack ignition: CG 37.497 m aft of nose; static margin -7.653 calibers (passively_unstable).

- stage1_stack ideal_burnout: CG 22.163 m aft of nose; static margin -4.246 calibers (passively_unstable).

- stage2_stack ignition: CG 18.878 m aft of nose; static margin -3.516 calibers (passively_unstable).

- stage2_stack ideal_burnout: CG 15.134 m aft of nose; static margin -2.684 calibers (passively_unstable).



See vehicle/stability_results.json, stability_history.csv, mass_property_components.csv and stability_diameter_sweep.csv.



Nominal departure: 2033-04-06 00:00:00.000 TDB; C3: 8.4131 km²/s²

Mission-derived ΔV before margin: 12.7281 km/s



## Bounded-window sizing basis



Prescribed window: 2033-03-20 through 2033-05-10; C3 <= 11 km²/s².

Maximum qualifying sampled requirement: 12929.657 m/s + 250 m/s reserve.

Limiting departure: 2033-03-30T00:00:00.000 TDB; arrival: 2033-10-19T00:00:00.000 TDB; C3: 10.610877 km²/s².

The vehicle/ outputs use this bounded requirement. See [bounded requirement](mission/bounded_window_requirement.json) and [daily values](mission/bounded_window_daily.csv).

Both endpoints and every sampled departure qualified; continuous coverage is not established

## Ascent/sizing iteration



Status: converged; 9 sizing/ascent evaluations.

Maximum loss-component residual: 1.050 m/s.

Final applied losses (m/s): {'gravity_loss_m_s': 1277.6376501123918, 'drag_loss_m_s': 42.028966144601426, 'steering_loss_m_s': 331.6438124344601}

Final vehicle estimated losses (m/s): {'gravity_loss_m_s': 1277.1136820082709, 'drag_loss_m_s': 41.72048562894035, 'steering_loss_m_s': 332.69406289370454}

Insertion altitude error: -0.01 m; radial speed: -0.000 m/s; tangential speed error: -0.218 m/s.

See [iteration status](ascent/ascent_iteration.json), [ascent results](ascent/ascent_results.json), [trajectory data](ascent/ascent_history.csv) and iterations/. run_info/effective_config.json records final applied losses; run_info/config_snapshot.json preserves the starting inputs.

## Finite TMI

Burn: 80.560 s; coast from assumed insertion phase: 3113.558 s.

Applied TMI budget correction: 0.658233 m/s; departure v-infinity error: 0.000000 m/s.

See [TMI targeting results](ascent/tmi_results.json), [burn history](ascent/tmi_history.csv) and [performance plot](ascent/tmi_performance.png). The parking-plane phase is assumed; this is not full inertial continuity from launch.

## Dynamic pressure constraint

Cd: 0.5; max-q limit: 35 kPa; achieved peak: 34.999165 kPa at 56.510 s, 11.019 km.

Pressure-limited throttle duration: 15.656 s. See ascent/ascent_results.json and ascent/ascent_max_q_control.png.

## Assumptions and unresolved items



- 2033 is the team baseline; reconcile the RFP's stated 2034 opportunity.

- Ascent and coplanar finite TMI are closed for the representative limiting transfer; no full-window or launch-to-departure inertial-plane validation.

- Tank structure, feed systems and pressurization are not structurally sized; coast boiloff and restart chilldown use prescribed vented masses, without thermal or coast-duration modeling.

- S1 uses configured SL/vacuum performance during iterated ascent; S2 retains configured effective Isp.

- Constant frontal-area Cd, us_standard_1976 reference atmosphere and two-parameter pitch guidance require validation; no lift, staging coast, attitude dynamics or structural load model.

## Output folders



[Browse all outputs](OUTPUTS.md). Mission results: mission/. Final vehicle and tanks: vehicle/. Ascent and convergence: ascent/. Intermediate evaluations: iterations/. Inputs, log and manifest: run_info/.



Numerical mass conservation and sizing-to-tank burn-history checks passed. Packaging PASS does not establish full vehicle or mission feasibility.



CSV units: mass kg; time s; volume m³; pressure Pa; stage dV m/s; acceleration g; throttle fraction. TankSizingResults.csv uses its labeled units.