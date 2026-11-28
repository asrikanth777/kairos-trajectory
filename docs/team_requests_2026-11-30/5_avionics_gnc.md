# Trajectory asks for avionics and GNC

Nov 28, 2026 · Adi

The biggest open number is how accurately stage 2 can put the stack on the Mars departure path. It decides how far we have to aim off Mars to keep the spent stage from hitting it. Reply in a comment on the row, or type straight into the table.

## Questions

| # | Question | Why trajectory needs it | What the model uses today |
| --- | --- | --- | --- |
| 1 | TMI injection accuracy the guidance and navigation can deliver: 1σ velocity error at cutoff, per axis or as a covariance | Sets the aim-off (bias) that keeps stage 2 off Mars. At 1 m/s 1σ the bias is 36,000–257,000 km and costs the spacecraft 3.6–6.0 m/s to remove; at 0.3 m/s it costs 1.2–2.7 m/s | Swept at 0.3 / 1 / 3 / 10 m/s in departure v∞ |
| 2 | Minimum checkout time before the TMI restart: is 10 min enough? | Sets the daily launch-window rule | 10 min, TBR with you and propulsion |
| 3 | Battery capacity in the parking orbit | Late-May launches can need an orbit-2 contingency coast of 184–198 min; today the batteries cover one extra orbit only | One extra orbit |
| 4 | Stage-2 attitude-control pointing accuracy for the avoidance burn after separation | Sets how much of that burn's Δv actually moves the stage away from Mars | Perfect pointing assumed |

Row 1 also feeds the customer's TMI-accuracy requirement (TMI-003). Your achievable number and their required number should meet in the middle.
