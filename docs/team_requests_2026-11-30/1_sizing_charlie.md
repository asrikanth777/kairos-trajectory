# Trajectory asks for sizing (Charlie)

Nov 28, 2026 · Adi

Trajectory needs eight answers from sizing to close the margin and disposal studies. Every one has a placeholder in the model today, so nothing is stalled; the numbers just aren't sourced yet. Reply in a comment on the row, or type straight into the table.

## Questions

| # | Question | Why trajectory needs it | What the model uses today |
| --- | --- | --- | --- |
| 1 | What do the S1 and S2 dry masses include: residuals, pressurant/ullage gas, RCS propellant? | Anything already inside is double-counted when we book it on top | Assumed none included (inferred, not confirmed) |
| 2 | Residual fraction per stage, % of loaded propellant | Residuals cost 94–234 m/s of margin, booked as inert mass on top of the reserve | 0.21–0.53 %, no source |
| 3 | How was the 250 m/s (≈ 736 kg) reserve sized: % of stage Δv, a dispersion RSS, or what was left? | The reserve is now defined as a flight performance reserve for dispersions only, so its size should come from dispersions | 250 m/s, held inside the propellant left at TECO |
| 4 | If the C3 11 sizing point goes negative, which lever: resize, a 200 km parking orbit (+98 m/s), or a lower sizing C3? | Sets what we change first if margin closes | Margin at C3 11 is +456 / +206 / +106 m/s (no fairing mass) |
| 5 | Where do the inert fractions come from (S1 3.9 %, 16.1 t; S2 hardware 5.5 %, 5.47 t)? Is there a growth allowance? | Dry mass ±10 % is our bounding sensitivity; a real growth allowance replaces it | No growth allowance |
| 6 | Is 250 tf per Raptor 3 a deliberate derate? (Published figure is about 280 tf; we still have to verify that.) | Stage-1 thrust drives max-q and the pitch-over | 250 tf, used unchanged |
| 7 | Stage-2 dry mass without the payload and adapter, and the adapter mass | Converts RCS and blowdown propellant into Δv for the planetary-protection avoidance burn | Only the combined 10,173.72 kg (incl. payload + adapter) |
| 8 | When will the mass-budget rerun land? | Our margin, engine-out and disposal numbers all rerun on it | GLOM 512,446 kg, used unchanged |

The same questions 1–4 sit unanswered in the [reserve vs residuals doc](https://claude.ai/artifact/UgWK3zpt2DzDfP7FhAmMJr) (Nov 18). Answer in either place.
