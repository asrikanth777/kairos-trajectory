# Stage-2 planetary protection and disposal (option B), 2026-11-28

Nov 28, 2026 · Adi. Code: `src/kairos/planetary_protection.py`, `scripts/pp_bplane.py`, `scripts/pp_bias.py`
(commit 774d499). Results: `results/AE443_PP_bplane.csv`, `AE443_PP_bias.csv`, `AE443_PP_eventtree.csv`. Numbers
below are from those runs; regenerate, don't retype.

## 1. Requirement and source

- **The RFP has nothing on disposal** (Adi, 2026-11-28). NASA policy governs.
- **Limit:** upper stage P(Mars impact) < 1×10⁻⁴ within 50 years of launch. NASA Planetary Protection Handbook,
  NASA/SP-20240016475 (2024), App. 5, p. 112; traces to NASA-STD-8719.27 Table 4.3. NPR 8715.24 lists an expiry of
  2026-09-24: check NODIS for an extension before quoting it.
- **Method followed:** App. 5 (InSight / Mars 2020 practice, Wallace IOMs 2018, 2020). The injection covariance is
  mapped to closest approach and projected into the Mars B-plane. The event tree runs over separation, CCAM
  (collision-and-contamination avoidance manoeuvre) and blowdown (Eq. 3). Impact probability = first encounter +
  50 years.
- **Precedent for a launch bias removed by the spacecraft:** MSL. TCM-1 moved its aim about 40,000 km onto Mars
  (JPL, Spaceflight Now). InSight did the same.
- **Impact radius:** the handbook does not define one. We use the surface (R = 3,396 km) with gravitational
  focusing: b = R√(1 + 2μ/(R·v∞²)).

## 2. Scope chosen: option B

Option B (Adi, 2026-11-28) covers:
- the first-encounter linear B-plane mapping;
- the Eq. 3 event tree with assumed reliabilities;
- a resonance flag standing in for the 50-year term.

**Not done:** the handbook's 50-year Monte Carlo. Its minimum model is all planets, the Moon, Pluto, Phobos and
Deimos, Earth and Mars harmonics, and SRP.

**Stage 1 disposal:** the impact point is current in `AE443_IIP_daily.csv`, about 1,437 km downrange on Apr 6. The
footprint size waits for the dispersion Monte Carlo, which is on hold.

## 3. Assumptions

| # | Assumption | Status |
|---|---|---|
| 1 | Type I arrival given (`tof_d` from the daily CSV); Sun-only conic after departure, from Earth's centre at launch | Modelling choice |
| 2 | Mars μ = 42,828 km³/s², R = 3,396 km (copied from the PorkchopPlots notebook) | Adi, 2026-11-28 |
| 3 | Linear mapping, first encounter only; B at the nominal arrival time with the timing (along-S) component dropped | Valid near Mars; indicative past the ~577,000 km SOI |
| 4 | Injection error isotropic Gaussian in departure v∞, σ swept 0.3 / 1 / 3 / 10 m/s; stage and spacecraft share it | TMI-003 open with the customer |
| 5 | Bias removed by the spacecraft, cost ≈ departure Δv `|pinv(K)·μ_B|` | Approximation; the real TCM-1 cost is the customer's |
| 6 | CCAM and blowdown impulsive at departure, along the fastest miss-growing direction, no execution error; Δv swept (CCAM 1 / 3 / 10, blowdown 0 / 10 m/s) | Waiting on propulsion. Stage 2 has RCS (Adi) |
| 7 | Reliabilities P(s) = 0.999, P(c) = 0.99, P(b) = 0.99 | **Placeholders, not sourced** |
| 8 | Separation failure: the stack stays on the biased path (baseline); "separation failure → impact" reported as the conservative case | Modelling choice |
| 9 | Resonance flag: post-encounter period within 1 % of a p:q with q ≤ 8 of Mars's period | Tolerance and cap are mine, unsourced |

## 4. Results (run)

**Checks:**
- Lambert closure is < 3×10⁻⁵ km on all 48 days.
- C3 and arrival v∞ match the daily CSV to < 5×10⁻⁴.
- The impact-probability integral matches a 5-million-sample Monte Carlo within its noise.
- 26 tests in `tests/test_planetary_protection.py`.

**B-plane:**
- Arrival v∞ is 3.31–4.49 km/s, so b = 5,094–6,168 km.
- K's largest singular value is 8,900–76,000 km per m/s. Late-May days are the most sensitive: TOF up to 258 d,
  transfer angle near the 170° cap.

**Passive stage, bias only, P(I₀) = 10⁻⁴, range over 48 days:**

| σ [m/s] | Bias [km] | Spacecraft cost to remove [m/s] |
|---|---|---|
| 0.3 | 15,000–87,000 | 1.2–2.7 |
| 1 | 36,000–257,000 | 3.6–6.0 |
| 3 | 88,000–675,000 | 8.9–11.0 |
| 10 | 219,000–1,649,000 | 19–25 |

Apr 6 at σ = 1 m/s needs 37,000 km, the same size as MSL's ≈ 40,000 km. May 8 is the most expensive day for σ ≤ 3.

**Findings:**
- **CCAM:** it only lowers the bias when its Δv is several times σ. The bias still has to cover the
  separation-failure and CCAM-failure branches (weight ≈ 1.1 % with the placeholders). Apr 6 at σ = 1: 4.0 → 2.6 m/s
  with a 3 m/s CCAM, no further gain at 10 m/s.
- **Separation failure binds.** If it means impact, the total is floored at 1 − P(s) = 10⁻³ and no bias meets
  10⁻⁴ (0 of 72 cases). The fix is separation reliability or an operational argument, not trajectory.
- **Resonance:**
  - The biased stage's post-encounter period is 0.707–0.721 of Mars's, near 5:7 (≈ 9.4 yr return).
  - 50 of 192 day/σ rows are flagged.
  - This is not an impact. The handbook's Fig. 44 had 256 of 5,000 returns to the SOI and no impacts.
  - It does mean the 50-year term can't be called negligible.

## 5. Open items and inputs needed

These go in the team request docs drafted 2026-11-28 (§6):
- Propulsion: RCS Δv and pointing; blowdown Δv; CCAM and blowdown reliability.
- Structures: separation-system reliability.
- Customer: TMI accuracy (TMI-003), and acceptance of a bias-removal TCM.
- Also:
  - the failed-restart uncontrolled re-entry casualty risk (NASA-STD-8719.14C, 1:10,000), which needs a materials
    list for DAS;
  - NPR 8715.24 status.

## 6. Team request docs (drafted 2026-11-28, all open asks, not only this study)

| Team | Doc |
|---|---|
| Sizing (Charlie) | https://claude.ai/artifact/PVC16sZVUtrN4TSuFY9D2z |
| Propulsion | https://claude.ai/artifact/89SoDcNRfER82GQiuPgyHa |
| Structures | https://claude.ai/artifact/RLsxq3mSgzLLtRTEb6Xwj1 |
| Aerodynamics | https://claude.ai/artifact/2ByLJBCPUxBVwaHmcufg1B |
| Avionics / GNC | https://claude.ai/artifact/SpRQL1mktXkwuRvD9jG9tW |
| Ground ops / range | https://claude.ai/artifact/EBrxP9XcPbfUgBoWz2cd6i |
| Customer / instructor | https://claude.ai/artifact/9UmGPtCHAEDL6m7GnsyTUA |
