# Trajectory asks for aerodynamics

Nov 28, 2026 · Adi

The ascent still flies on generic lecture curves for drag and normal force, not Kairos data. Your curves replace them directly: one table swap, no other code changes. Reply in a comment on the row, type into the table, or attach the data.

## Questions

| # | Question | Why trajectory needs it | What the model uses today |
| --- | --- | --- | --- |
| 1 | Axial / drag coefficient C_D vs Mach (0 to about 8) for the full stack | Drag loss, max q and the ascent margin | Generic curve read off AE 442 Lecture 5, slide 57: 0.187 at M 0, peak 0.420 at M 1.3, 0.175 at M 8 |
| 2 | Normal-force coefficient C_N vs angle of attack, ideally vs Mach too | q·α loads in the design wind and the stability study | C_N = 2α + 13α² (Allen–Perkins), Mach-independent, ±30 % |
| 3 | Centre of pressure vs Mach | Static margin and gimbal trim for the stability / controllability notebook | Single CP from the vehicle layout figure |
| 4 | Reference diameter / area your coefficients are based on | The coefficients only mean something on their reference area | d = 4.5 m, S_ref = π(d/2)² |
| 5 | Uncertainty you'd put on C_D | Our drag sensitivity row | ±20 %, bounding, not 1σ |

Any format works: a table of Mach vs coefficient, a CSV or a plot with readable axes.
