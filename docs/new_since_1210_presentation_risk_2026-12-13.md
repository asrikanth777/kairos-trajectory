# What is new since Thursday (12-10) and how it affects the presentation (2026-12-13)

Internal, for Adi. Thursday = the 12-10 basis that the CDR report prints (Markus_CDR_Technical_Report_Final.pdf, §C,
175 kg fairing). "Now" = the final vehicle (472.2 kg fairing), regenerated 12-12, plus the probabilistic work of 12-12
and 12-13. Every "now" number comes from a file in `results/` (named per item).

## 1. Bottom line

- **The deterministic story got slightly worse but still holds.** Every day keeps ≥ 344 m/s beyond the allowance (was
  351). These are the numbers the report already showed, shifted a few m/s.
- **Three findings can hurt if a reviewer meets them unprepared:**
  1. Stage-2 mixture ratio (new, HIGH).
  2. MGA (new, HIGH).
  3. TMI-003 had to be relaxed (new, MEDIUM).
  All three are about the *robustness* of the margin, not the nominal margin.
- **The rest helps or is neutral:**
  - policy (a) closes the open-loop cliff;
  - zero failures in 2,500 flown samples per day;
  - winds and density fit inside the allowance;
  - the window holds probabilistically;
  - the fairing stand-off improved.
- **Recommendation:** present the three findings yourself, as risks you found and bounded, each with its mitigation.
  A reviewer who finds them in Q&A, or in the report's own numbers, hurts more than a slide that owns them.
  Details per item in §3.

## 2. Thursday vs now (numbers)

| Item | Thursday (report, 175 kg) | Now (472.2 kg + 12-12/13 work) | Change |
|---|---|---|---|
| Apr 6 margin after TMI / beyond allowance / + 3σ | 484 / 384 / 152 | 476.7 / 376.7 / 144.2 | −7.5 m/s (fairing) |
| Worst day | 28 Apr: 451 / 351 / 119 | 26 Apr (28 Apr within 0.1): 444 / 344 / 111 | −7, worst day label moves to Apr 26 |
| Best day | 16 May 590 | 16 May 584 | −6 |
| 3σ (reopt MC SD × 3) | 232 | 232.5 | — |
| Engine-out boundary (worst day) | T+33.7 s (Apr 6 T+29.3) | T+35.1 s (Apr 6 T+30.4, May 23 T+22.4) | 1.4 s later; R1 0.990 → 0.9895 |
| Fairing jettison / SECO-1 | T+185.1 / T+517.9 s | T+185.1 / T+518.1 s | — |
| Open-loop MC | 9 % no orbit, 17–20 % below allowance, "all from stage-1 thrust below about −2 %" | 8.6 % no orbit; cliff is **two-sided** (high thrust fails too) | report sentence is wrong |
| Stage-1 policy | "depends on the Raptor thrust dispersion" (bracket) | **policy (a) adopted**: rate from sensed thrust; GNC-014/015 | new design element |
| Probability of success | not stated (3σ deterministic) | C2 ≥ 99.865 %/day met as flown: 0/2,500 per day; tail model worst day 5.4×10⁻⁵ | new |
| MGA | not applied ("flies basic mass") | booked MGA −146 m/s → C2 **fails** (1.4 % worst day); ~52 % of MGA fits; C1 holds | new, adverse |
| Mixture ratio / loading | "no residuals beyond the pressurant gas" | stage-2 O/F must be ≤ 0.17 % 1σ (0.25 % with fuel bias, −44 m/s) | new, adverse |
| TMI accuracy | TMI-003 0.07 km²/s² / 0.11° from 1 m/s (assumed) | fails (98.8 %) once cutoff error is added → relaxed 0.092 / 0.145° | new, adverse |
| Winds / density | "the allowance covers them" (asserted) | checked: ≤ 52 m/s bounding | new, supportive |
| Daily window | 138–181 min (10 m/s budget) | holds probabilistically; C2 would allow 149–388 min | new, supportive |
| Tracking | not analysed | TMI and separation not visible from any NEN ground site | new, neutral-adverse |
| Fairing impact stand-off (95 % wind) | 55 km (175 kg) | 124 km (472.2 kg) | better |

Sources: `results/AE443_LaunchPeriod_daily.csv`, `AE443_Nominal_events.csv`, `AE443_EngineOut_boundary.csv`,
`AE443_S1Policy_MGA.csv`, `AE443_MR_allowable.csv`, `AE443_MR_bias_allowable.csv`, `AE443_MRFlown_summary.csv`,
`AE443_TMI_relaxed.csv`, `AE443_WindDensity_cases.csv`, `AE443_Window_probabilistic.csv`; the report text for Thursday.

## 3. The findings that can hurt, ranked

### 3.1 Stage-2 mixture ratio (HIGH)

- **What is new:** with no in-flight O/F control, any engine or loading O/F error strands propellant on stage 2, at
  0.35 m/s per kg. A 1 % error costs 97–287 m/s. To keep C2 at 99.865 %/day the error must be ≤ 0.17 % 1σ (0.25 %
  with a fuel bias that costs 44 m/s on every flight). Flown check: 6 failures in 2,500 at 0.17 %.
- **Why it can hurt:**
  - The report says "no residuals beyond the pressurant gas" and claims positive margin with no sample below the
    allowance. The margin distribution it shows leaves out a term that, at a plausible O/F accuracy, is the
    second-largest driver (15 % of the variance even at 0.17 %).
  - A reviewer asking "what O/F accuracy did you assume?" gets "perfect" as the Thursday answer.
  - 0.17 % 1σ is tight; we have no source saying it is achievable.
- **What is true:**
  - The nominal margins don't change: at zero error nothing is stranded.
  - The issue is the dispersion, and it has standard fixes: a fuel bias at loading (quantified) or in-flight O/F
    control (not modelled).
  - It is a stated assumption with a derived limit (TRAJ-PERF-007), the same way the thrust-σ curve works.
- **How to present:** main slide (outline slide 9).
  - Title as a found-and-bounded item: "Stage-2 mixture ratio must be held to ~0.17 % (1σ)".
  - Show the curve with the fuel-bias option.
  - Say it plainly: "the margin you saw is robust to everything we dispersed; this is the one term we hadn't, and
    here is what it needs".
- **Don't:** quote "no sample below the allowance" without "as flown, with O/F held to TRAJ-PERF-007".

### 3.2 MGA (HIGH)

- **What is new:**
  - Flying the booked MGA (977.9 kg stage 1 + 350.7 kg stage 2) costs 146 m/s.
  - Worst day beyond allowance + 3σ goes from +111 to about −35 m/s (deterministic).
  - Probabilistically, C2 fails on every day (worst 1.4 % vs 0.135 %); ~52 % of the booked MGA fits.
  - C1 (margin ≥ 0 and TMI-003) still holds with the full MGA.
- **Why it can hurt:**
  - "Does your margin include mass growth?" is a standard CDR question, and the honest answer is no.
  - The report's §B mass section shows the MGA, so a reviewer can do the subtraction.
- **What is true:**
  - The vehicle still reaches Mars with the full MGA (C1).
  - What's eaten is the design buffer above the 100 m/s allowance, not the mission.
  - The decided framing (D2) is already the honest one: "meets C2 as flown and with up to ~52 % of the booked MGA;
    C1 holds with the full MGA".
- **How to present:** main slide (outline slide 10), D2 statement word for word, with the plain-words line (1 flight in
  70 on the worst day eats into the buffer; ~1 in 2,400 ends below zero margin).
- **Don't:** present margins as if they include growth, or round the 52 % up.

### 3.3 TMI-003 relaxed (MEDIUM)

- **What is new:**
  - TMI-003 (0.07 km²/s², 0.11°) was derived from an assumed 1 m/s injection error. Once cutoff timing and shutdown
    impulse are added, it holds only 98.7–98.8 % of the time.
  - Relaxed to 0.092 / 0.145° (proposed), sized so C1 holds with the full MGA at the edge of the daily window.
- **Why it can hurt:**
  - It looks like moving the requirement to fit the design.
  - The requirement was self-derived in the first place (the RFP sets no TMI accuracy), so a reviewer may call it
    circular.
- **What is true:**
  - The RFP sets no number, so the requirement is ours.
  - The relaxation comes from adding error sources that were missing, not from loosening an external spec.
  - The along-track error at cutoff dominates, and that gives a clean GNC message (≥ 25 Hz cutoff).
- **How to present:** main slide (outline slide 11), framed as "we refined the injection-error model and re-derived
  TMI-003". Keep the cutoff-timing point.
- **Don't:** call 0.092 / 0.145 a customer requirement.

### 3.4 Report statements now out of date (MEDIUM, credibility)

These are in the submitted report and differ from what the slides will show:

| Report says | Now |
|---|---|
| Worst day 28 April (451 m/s) | 26 April (444), 28 April within 0.1 |
| Engine-out T+33.7 s, R1 0.990 | T+35.1 s, R1 0.9895 |
| Margin 484 / 384 / 152 | 476.7 / 376.7 / 144.2 |
| Open-loop failures "all from stage-1 thrust below about −2 %" | two-sided: high-thrust samples fail too (83 C2 failures above +2 % in the 12-10 run) |
| "Which policy applies depends on the Raptor 3 thrust dispersion" | policy (a) adopted |
| Fairing 175 kg | 472.2 kg (accepted discrepancy, Adi 12-12) |

- **How to present:** one line on slide 1, "numbers updated since the report: fairing mass 472.2 kg (−7.5 m/s), worst
  day now 26 April". The two-sided cliff goes on slide 7 (decided 12-12: slides only).
- **Don't:** leave the report numbers and the slide numbers to be reconciled by the reviewer.

### 3.5 Open-loop cliff and policy (a) (LOW risk, framing)

- New since Thursday: the cliff is two-sided, and our answer is a new GNC function (thrust estimate at T+10 s,
  ≤ 0.25 % 1σ).
- Risk: "a new guidance mode after the report?"
- Answer: it closes the bracket the report itself left open ("which policy applies depends on...").
- Present as the resolution of that open item. This one helps.

### 3.6 Tracking gap (LOW–MEDIUM)

- TMI burn, TECO and separation are not visible from any NEN ground site on any day.
- Risk: "how do you see TMI?"
- Answer: the cutoff is autonomous; data is recorded on board, or relayed.
- Present on its own slide or as backup. Better to raise it than to be asked.

### 3.7 IIP overflight (LOW, not new but now in the outline)

- The stage-2 IIP crosses Canada (≈ T+407 s) and Europe near SECO-1 in short passes (5–19 per day). This was known
  from the November IIP study.
- Normal for an orbital launch from the Cape at these azimuths, but state it (slide 15).

## 4. New results that help

- **Zero-failure demonstration:** 0 of 2,500 flown samples per day miss C2 (without O/F errors). Counted upper bound
  1.2×10⁻³ < 1.35×10⁻³, no tail model. Caveat: the lowest sample is 110 m/s, so the demonstration is thin.
- **Policy (a):** worst-day P(C2 fail) 5.4×10⁻⁵ against 0.20 for open loop.
- **Winds and density:** the report's "the allowance covers them" now has a number: ≤ 52 m/s bounding.
- **Daily window:** C2 holds anywhere in the range-limited window; with full MGA the 10 m/s window still holds for C1.
- **Fairing:** stand-off 55 → 124 km with the heavier fairing; engine-out gimbal 5.0° of 5.8°.

## 5. Likely Q&A, with the honest short answer

| Question | Answer |
|---|---|
| Where does σ = range/3 come from? | Assumption: the sensitivity ranges are read as 3σ; no measured dispersions. The results scale with it (thrust-σ curve, O/F curve). |
| Why 99.865 %? | One-sided 3σ convention; the RFP sets no reliability number. Citation still open. |
| Does the margin include MGA? | No. As flown it meets C2; up to ~52 % of the booked MGA fits; mission success holds with all of it. |
| What O/F accuracy do you assume? | No in-flight control; margins need ≤ 0.17 % 1σ, or 0.25 % with a fuel bias. |
| Is the 0 / 2,500 robust? | Counted bound inside the target; lowest sample 10 m/s above the line. |
| Why did TMI-003 change? | Cutoff timing and impulse were missing from the first derivation. |
| Density dispersion source? | Scanned ±5–20 %; even +20 % with a 99 % headwind uses half the allowance. |
| Which day is worst? | 26 April (28 April within 0.1 m/s). The report says 28 April. |

## 6. Slide treatment summary

| Item | Treatment | Outline slide |
|---|---|---|
| Fairing update, worst-day change | One line on the title/overview slide | 1 |
| Policy (a), two-sided cliff | Main | 7 |
| Zero-failure demo | Main (with slide 8) | 8 |
| Stage-2 mixture ratio | Main, owned as a found risk | 9 |
| MGA | Main, D2 statement | 10 |
| TMI-003 relaxed | Main, framed as model refinement | 11 |
| Winds/density | Bullet on slide 13 or backup | 13 / B7 |
| Window | Main or backup | 14 |
| Tracking | Main or backup | 16 |
| Assumptions list | Main, last slide | 17 |
