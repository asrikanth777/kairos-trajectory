# Stage-1 max q·α in a KSC design wind (2026-11-25)

**Status: first number, for discussion. No q·α allowable exists yet (structures has not set one); the result is reported
bare, with the engine-out study's 200 kPa·deg shown only as a reference line.** Code: `src/kairos/wind.py`,
`src/kairos/maxqalpha.py`, `scripts/maxqalpha.py` → `results/AE443_MaxQAlpha_cases.csv`. Tests: `tests/test_wind.py`.

Tags: *(src)* read in a source, *(run)* computed by this repo, *(assumption)* our choice.

## 1. Why a wind is needed

With no wind, the gravity turn flies at α = 0. The only α in the nominal flight is the pitch-over's: peak 1.48° and
q·α 10.6 kPa·deg at T+21.8 s *(run)*. Max q·α is a wind problem.

## 2. Source

NASA/TM-2008-215633, D. L. Johnson (ed.), *Terrestrial Environment (Climatic) Criteria Guidelines for Use in Aerospace
Vehicle Development, 2008 Revision*, NASA MSFC, Dec 2008, NTRS 20090022159. It supersedes NASA-HDBK-1001, and it is
the reference the Saturn and Shuttle ascent design winds came from. *(src)*

| Item | Where | What we use |
|---|---|---|
| KSC scalar wind speed envelopes, all months | Table 2-72, p. 2-123 | 95th percentile (headline); 50/75/90/99 for context. 95 %: 73 m/s at 11 km, 75 at 12 km |
| KSC 99th-percentile wind speed buildup | Table 2-77, p. 2-125 | shear below the reference altitude |
| Synthetic profile construction | §2.4.5.1–2.4.5.4, pp. 2-136 to 2-138 | buildup × 0.85 × cos(angle from vertical), tangent line to the ground, envelope above |
| Classical NASA discrete gust | §2.3.7.1, p. 2-75 | 9 m/s on the envelope alone; 0.85 × 9 = 7.65 m/s with the shear buildup |

The handbook asks for both: "Vehicle response through both the wind profile envelope with gusts and the synthetic wind
profile with shears and gusts in combination should be examined" (§2.4.5.2 (3)) *(src)*.

Source erratum: the worked example in §2.4.5.1–2 gives the 1 km buildup at 73 m/s as 31.7 m/s in one place and
31.2 m/s in the other, and the resulting 10 km speed as 41.3 and 41.8 m/s. Interpolating Table 2-77 gives 31.65, and
`tests/test_wind.py` pins it.

## 3. Method and assumptions

1. **Steering: no load relief** *(assumption)*. Stage 1 is re-flown through the wind holding the no-wind attitude
   program θ_nom(t), with no guidance correction, so the wind appears fully as α = θ_nom − γ_air. Real vehicles
   reduce this by day-of-launch trajectory biasing and/or load relief. This is the conservative bound.
2. **In-plane wind only, head or tail** *(assumption)*. The code is planar. The scalar envelope has no direction, so
   both are run. A headwind (blowing toward the pad) is worse, because it also raises the air speed and q. A
   crosswind is not modelled; its α would be about W/V with no sin γ factor, so it is not automatically smaller.
3. **Point mass, no attitude dynamics** *(assumption)*. α follows the wind instantly. Consequences: shear rate and gust
   width do not matter, only the local wind does, so the synthetic profile cannot exceed the envelope-with-gust case
   in this model. The shear buildup matters for the control system's dynamic response, which is not modelled. Axial
   drag only (no normal force), as in the nominal pitch-over.
4. **Gust** applied after the flight as an α increment atan(G / V_air), perpendicular to the vehicle axis (§2.4.5.4).
   Synthetic case: base at the reference altitude, 300 m wide (the widest classical gust; the width does not change
   the peak here). Envelope case: at the worst altitude.
5. **Envelope below 1 km** linear to zero at the ground (Table 2-72 starts at 1 km; the §2.4.5.3 ground-wind merge
   is not modelled). This doesn't affect the peak, where q is small.
6. **Above the reference altitude** the synthetic profile follows the envelope (the first of the two options in
   §2.4.5.2 (3); the back-off option would be lower). This is conservative.
7. **Buildup flight-path factor**: cos(angle from vertical) = sin γ of the nominal flight at the reference altitude.
8. **All-months envelope.** Our launch period is Apr 6 – May 23. Spring winds aloft are weaker than winter's, so a
   monthly envelope would give a lower number. Not done: Table 2-72 envelopes all months.
9. **Vehicle and trajectory**: baseline (LC-48, finite pitch-over 0.5948 °/s). The zero-wind re-flight reproduces the
   nominal α to 0.024° and max q to 1e-4 (test).

## 4. Results *(run)*

`results/AE443_MaxQAlpha_cases.csv`. Nominal for reference: max q 35.8 kPa at T+62.1 s, 11.0 km, Mach 1.50, which is
on the jet-stream peak of the KSC envelope (11–13 km).

**Headline (95 % wind, headwind):**

| Case | Max q·α [kPa·deg] | Without gust | α [deg] | Where | Max q [kPa] |
|---|---|---|---|---|---|
| Envelope + 9 m/s gust | **351** | 305 | 8.3 | T+60.8 s, 10.5 km, Mach 1.57 | 42.7 |
| Synthetic (worst reference altitude 10.5 km) + 7.65 m/s gust | **347** | 308 | 8.2 | T+60.9 s, 10.5 km, Mach 1.58 | 42.8 |
| Tailwind, synthetic (worst, 9.5–10 km) | 297 | 262 | −9.7 | ~10 km | 31.4 |

**Envelope by percentile (headwind, with 9 m/s gust):** 50 %: 217; 75 %: 269; 90 %: 319; 95 %: 351; 99 %: 421
kPa·deg.

**Synthetic profile vs reference altitude (headwind, with gust):** flat at 343–347 for 9.5–11 km, falling to 135 at
16 km. A peak placed below ~11 km still leaves the envelope at max-q (assumption 6), so it gives the same steady value.

Reading:
- **The design wind dominates the nominal α by a factor of about 30** (10.6 → ~350 kPa·deg). Max-q and the KSC
  jet-stream peak coincide at 10.5–11 km.
- **It is 1.7× the 200 kPa·deg used as the engine-out limit.** That limit was our own placeholder, not an allowable.
  If structures adopts something near it, flying through a 95 % wind needs load relief or day-of-launch biasing, and
  that should be part of the GNC design story.
- **Max q also rises: 35.8 → 42.8 kPa in a 95 % headwind** (air speed +W cos γ). That feeds the open q-limit item
  (40.8 kPa at +5 % S1 thrust, no wind).

## 5. Limitations (state with any number from this study)

1. No load relief, no day-of-launch biasing: an upper bound for the 95 % wind.
2. Point mass: no rigid-body or elastic response, so it underestimates a gust's dynamic overshoot and cannot use the
   shear rate. Aero C_N is not used: q·α is a kinematic quantity. Bending moment would need C_N, which is still the
   generic lecture curve (±30 %).
3. In-plane only; no crosswind.
4. All-months envelope, not April–May.
5. No turbulence spectrum and no vector (directional) wind model.

## 6. Next steps (if wanted)

- A monthly (April–May) envelope from a KSC wind climatology, to replace the all-months one.
- A simple load-relief law (for example α-limiting steering, already in `kairos.steering`), to show what q·α the
  vehicle can be held to and its Δv cost.
- Ask structures for a q·α allowable and a q limit, using these numbers as the starting point.
