# Ephemeris: DE421 vs DE440s — launch-period comparison (2026-11-06)

**Decision:** DE440s is the baseline from 2026-11-06 (replaces DE421, decided 2026-11-02). PorkchopPlots and
LaunchPeriod set `EPHEMERIS = "DE440s"` and load the kernel through `kairos.ephemeris.ensure_kernel`, which downloads
it if missing, checks its size and raises on a failed or partial download. There is no DE421 fallback.

## Files compared

| File | Label | Notes |
|---|---|---|
| `results/AE443_LaunchPeriod_daily.csv` at tag `de421-nov3` | Nov 3 run, DE421 | File date Nov 5 16:24 (copied into the repo). The CSV records no ephemeris, so "DE421" is from Adi, not read from the file. Get it with `git show de421-nov3:results/AE443_LaunchPeriod_daily.csv`. |
| `notebooks/AE443_LaunchPeriod_daily.csv` (2026-11-06 17:47) | DE440s | The LaunchPeriod run that wrote it printed `ephemeris DE440s`. Since 2026-11-06 LaunchPeriod writes to `results/AE443_LaunchPeriod_daily.csv` instead and the `notebooks/` copy is deleted. |

Both files have 80 rows (2033-03-10 to 2033-05-28), the same 25 columns and the same dates. Every column was compared
after parsing (numeric difference for numbers, seconds for clock times, exact match for text).

## Result

| Quantity | Rows that differ | Max difference |
|---|---|---|
| C3 | 0 | 0 (printed to 0.001 km²/s²) |
| DLA | 0 | 0 (0.001°) |
| RLA | 2 | 0.001°: 2033-04-08 267.335 → 267.336; 2033-05-05 290.400 → 290.401 |
| Launch time (UTC, EDT) | 0 | 0 s |
| Window open / close, window length, range-limited length | 0 | 0 min |
| Margin beyond TMI / beyond reserve / beyond reserve + allowance | 0 | 0 m/s |
| TOF, v∞ arrival, transfer angle, inclination, azimuth, flight azimuth, coast, Δv available, TMI Δv, in-period flag | 0 | 0 |

- **Period edges:** unchanged. Both give Apr 6 – May 23, 2033 (48 days).
- **Worst day:** unchanged. Apr 26, 27 and 28 are tied at +534 / +284 / +184 m/s.
- **Best day:** May 16, +317 m/s beyond reserve + allowance, in both.
- **Daily windows (10 m/s budget):** 142–185 min in both.

## What this does and doesn't show

The CSV rounds C3 to 0.001, angles to 0.001°, times to 1 s and margins to 1 m/s. So this shows the ephemeris effect
is smaller than those steps, not that it's zero. It agrees with the PorkchopPlots estimate (DE421 shifts C3 by about
10⁻³) and with the LaunchPeriod review of 2026-11-02 (baseline asymptote within 0.5″ in RLA, about 0.04 s of launch
time). Switching to DE440s changes no quoted result. It only settles which ephemeris the docs and the requirements
sheet (MSN-001, which already says DE440s) should name.
