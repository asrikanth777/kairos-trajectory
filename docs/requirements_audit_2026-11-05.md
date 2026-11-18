# Trajectory_GNC_Requirements_1.xlsx — audit against the Nov 3 run (2026-11-05)

Not yet applied to the sheet. Values from Stage2Sim / LaunchPeriod / daily CSV outputs (Nov 3).

| Row | Now | Should say |
|---|---|---|
| T0-002 | TECO T+25:20 | TECO T+25:16; separation T+26:16 (TECO + 60 s placeholder) |
| MSN-002 | Period Mar 15 – May 23 | Apr 6 – May 23, 48 d (C3 ≤ 11, Δθ ≤ 170°, flight Az ≥ 37° + 1.5° hold); Apr 1–5 conditional on range ruling |
| MSN-004 | +461 m/s impulsive at C3 11 | Finite TMI at C3 11: +456 / +206 / +106 (+64 with 1,500 kg fairing) |
| MSN-005 | 16:42 EDT on Mar 15 | Opens Apr 6, 13:51:24 EDT; May 23 13:21:58 EDT; due east with two opportunities/day from May 16 |
| MSN-006 | ≥ [TBD], Defer | Trade done: 142–185 min (10 m/s margin budget). DECISION: requirement needs its own basis; don't just restate 142 |
| MSN-007 | Edge days not flown; Revise | All 48 days evaluated; worst Apr 26–28 +284 beyond reserve, +184 beyond allowance → Keep |
| ASC-001 | Inertial 38.4°–90°; "Mar 15 1.4° inside" | Flight azimuth 38.9° (Apr 6) to 90°; Mar 15 is 36.0° (outside) — note was wrong |
| ASC-002 | 5.0 g cap | 6.0 g (RFP App. A3); peak 6.00 g at S1 throttle-down and TECO. DECISION: zero transient margin (LV-021 open) |
| ASC-003 | ≤ 0.657, TECO 11,939 kg, 5 g | At 6 g: 0.788 baseline TECO, 0.764 at C3 11, 0.672 at dry mass; floor 0.65 holds 6 g above 9,836 kg (margin 0.022) |
| ASC-004 | kick 1.36° | 1.362° (optional) |
| ASC-007 | Sep T+180.2 s, 94.6 km | T+178.7 s, 92.8 km; 4 s coast; S2 ignition T+182.7 s |
| ORB-002 | "Record the reason for 250 km" | Restart-failure lifetime: tumbling 15–35 d at 250 km vs 3–5 d at 200 km over F10.7 70–180 (end-on 82–198 d vs 18–30 d; `docs/lifetime_solar_2026-11-18.md`, 2026-11-18); costs 98 m/s; needs a required-lifetime basis; revisit before final review |
| ORB-003 | 14–17 min across period | 6.2–17.9 min (6.2 on May 16, due-east opportunity) |
| TMI-002 | 88.5 s, 46 s, 0.89 m/s | 84.4 s, 45 s (3.03°), 0.83 m/s |
| PERF-001 | +573 / +323 / +223 | +568 / +318 / +218; reserve 250 m/s and Isp confirmed; PROP-PERF-003 (≥ 100 m/s) still conflicts |
| PERF-002 | 1,538 + 100 = 1,638 | 1,542 (incl. 12.3 m/s yaw) + 100 = 1,642 vs 1,658 allocation |
| GNC-002 | 24.7° → −8.2° | 24.81° → −8.47° |
| GNC-009 | T+25:20 | T+25:16 |
| GNC-011 | 5.0 g nominal / 5.8 g worst | 6.0 g both |

Open decisions: ASC-002 transient margin; MSN-006 basis; GNC-003 roll target (41.2° inertial vs 38.9° over ground);
Disposition column vs SDR delta (needs the SDR-version sheet).
