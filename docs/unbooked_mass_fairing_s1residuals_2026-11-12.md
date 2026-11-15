# Unbooked mass: fairing and stage-1 residuals (parked, 2026-11-12)

**Status: parked.** Neither is in the baseline. The baseline margins (+568 / +318 / +218 m/s, after TMI / beyond the
250 m/s reserve / beyond reserve + 100 m/s allowance) stay as they are until propulsion and Charlie supply inputs.

| Item | In the code now | Cost | Source of the number |
|---|---|---|---|
| Fairing, 1,500 kg placeholder | `FAIR_M = 0.0` | **−41.9 m/s** (−2.79 m/s per 100 kg) | Stage2Sim §9b, cell 54 (run) |
| Stage-1 residuals, 0.21–0.53 % of load | none: `mf_1 = m0_1 - mp1` | **≈ 23–58 m/s** (≈ 2.8 m/s per 100 kg) | Estimate, not run |

Both are small next to the stage-2 part of the mass-budget gap (160–430 m/s: chill-down, pressurant gas, residuals),
which is what threatens closure. See `slides_R4_outline.md` (mass-budget gap, slide 7).

---

## 1. Fairing mass

**What the code does.** The switch exists but is off.

- `vehicle()` (Stage2Sim cell 2) adds `FAIR_M` to liftoff mass `m0_1` and stage-2 start mass `m0_2`, not to stage-2
  dry mass `mf_2`.
- `fly_s2` (cell 12) subtracts `FAIR_M` at `FAIR_T2` seconds after stage-2 ignition.
- Jettison time (§7b, cell 26): when ½ρV³ < 1,135 W/m² (assumed criterion). On the baseline: T+201.1 s, 18.4 s after
  S2 ignition, 115.6 km. Stored as `FAIR_T2_BASE`.
- §9b (cell 54) runs 1,500 kg jettisoned at `FAIR_T2_BASE` with the kick re-optimised (`best_scan`), then resets
  `FAIR_M, FAIR_T2 = 0.0, None`.

**Why it's cheap.** Stage 1 carries it for its whole burn (≈ 2.6 m/s per 100 kg); stage 2 carries it for only 18 s.
Stage-2 dry mass costs ≈ 34 m/s per 100 kg by comparison.

**Margin impact (beyond reserve + allowance, m/s):**

| Case | No fairing | With 1,500 kg fairing |
|---|---|---|
| Apr 6 baseline | +218 | ≈ +176 (estimate: −42) |
| Worst day (Apr 26–28) | +184 | ≈ +142 (estimate: −42) |
| C3 11 sizing point | +106 | +64 (run) |

## 2. Stage-1 residuals

**What the code does.** Nothing. Every kg of stage-1 propellant is burned:

```python
mf_1 = m0_1 - mp1        # vehicle(), Stage2Sim cell 2
```

Engine-out inherits this (`kairos.engine_out.s1_event_times` reads `veh["mf_1"]`). Stage 2 is the same
(`mf_2 = S2_dry`; assumption #10: "residuals 0 (`vehicle.toml`)"). Charlie's sizing doesn't book residuals either.

**Only existing mention:** `slides_R4_outline.md` gap estimate, stage 1 70–180 m/s = ullage gas (2.5–4 bar,
150–250 K) + residuals 0.21–0.53 % of load. Assumed, not sourced.

**Estimate, residuals alone.** Loaded propellant `mp1` = 392,128 kg; burnout mass `mf_1` = 120,318 kg;
c1 = 341.8 s × g0 = 3,352 m/s.

- Ideal stage-1 Δv loss ≈ c1 · r / mf_1 = **≈ 2.8 m/s per 100 kg**.
- 0.21–0.53 % → 820–2,080 kg → **≈ 23–58 m/s**.
- The rest of the 70–180 m/s (≈ 47–122 m/s) is ullage gas.

**Not covered by the §9b "stage-1 dry mass ±10 %" row.** That row adds mass to both `m0_1` and `mf_1` (hardware
growth; GLOM rises; 2.63 m/s per 100 kg). Residuals keep GLOM and loaded propellant fixed; only `mf_1` rises.

## 3. Knock-on work if either goes into the baseline

1. **Fairing needs `FAIR_T2` set in cell 2** (≈ 18.4 s). It is `None` there and only computed in §7b, after the
   baseline runs. Setting `FAIR_M` alone means stage 2 never drops it.
2. **Residuals:** one line in `vehicle()`: `mf_1 = m0_1 - mp1 + RES1`. Keep `Isp1` back-solved from the full `mp1`
   (residuals don't change engine performance). Burnout time and the 6 g throttle-down adjust automatically.
3. **LaunchPeriod `DV_G` table is hard-coded** from fairing-free, zero-residual runs. Regenerate it, or every daily
   margin and window stays stale.
4. **Engine-out sweeps** take whatever cell 2 says through `load_stage2sim`. Re-run the sweep CSVs and survivability
   (the T+35 s in TRAJ-PERF-004).
5. **`kairos/tanks.py:103`** raises `NotImplementedError` if `FAIR_M != 0`. Fix the stage-2 mass history first.

## 4. Open questions

- [ ] Charlie: is a fairing already inside GLOM? The code adds `FAIR_M` on top; if it's already there, that's double
      counting.
- [ ] Structures: fairing mass (1,500 kg is a placeholder) and jettison criterion (1,135 W/m² assumed).
- [ ] Charlie: residual fraction per stage [% of load].
- [ ] Propulsion: ullage pressure [bar] and gas temperature [K] at burnout, per stage.
- [ ] Optional: add a `RES1` switch and run 0.21 % / 0.53 % through `best_scan` to replace the estimate.
