# Trajectory asks for structures

Nov 28, 2026 · Adi

Trajectory needs six numbers from structures. The most urgent is a q·α allowable: in a 95 % KSC design wind we reach about 350 kPa·deg with no load relief, and nothing yet says whether that's acceptable. Reply in a comment on the row, or type straight into the table.

## Questions

| # | Question | Why trajectory needs it | What the model uses today |
| --- | --- | --- | --- |
| 1 | q·α allowable for stage 1 | Max q·α is about 350 kPa·deg at 10.5 km in a 95 % KSC design wind (NASA/TM-2008-215633), with no load relief; we can't say if that passes | No allowable |
| 2 | Max dynamic pressure limit | Max q is 35.8 kPa at T+62 s (windless), 40.8 kPa at +5 % stage-1 thrust, 42.8 kPa in the design wind | No limit |
| 3 | Fairing mass | A 1,500 kg fairing costs 41.9 m/s of margin (re-optimised) | 0 kg in the baseline; 1,500 kg placeholder switch |
| 4 | Fairing jettison criterion | Sets the jettison time, now T+201 s | Free-molecular heating ½ρV³ < 1,135 W/m², assumed |
| 5 | Spacecraft–stage separation system reliability | This one number sets the floor on Mars-impact probability if a stuck stack is lost to Mars. At 0.999 the floor is 10⁻³, ten times the 10⁻⁴ limit | 0.999, placeholder |
| 6 | Stage-2 materials and component list | First-order casualty-risk check (NASA DAS) for an uncontrolled re-entry of the ≈ 32 t stack after a failed TMI restart; limit 1:10,000 (NASA-STD-8719.14C) | Not done |

Axial and lateral caps are 6.0 g and 2.0 g (RFP App. A3); the transient-load basis (LV-021) is still open, if you own it.
