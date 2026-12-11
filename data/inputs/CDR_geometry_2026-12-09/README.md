# CDR sizing run 2026-12-09 — geometry inputs (read-only)

Copied unchanged from `CDR LV Sizing Preliminary/20261209_164850_222754_configured/` (team sizing tool, run started
2026-12-09 22:48:51 UTC; `run_info/manifest.json` there has the source hashes). Files from `vehicle/` plus
`run_info/effective_config.json` and `summary.md`.

**Use (Adi 2026-12-09):** geometry and tank details only. The trajectory model and the mass budget
(`data/inputs/LV_Mass_Costs_Budget_2026-12-04.xlsx`) stay the baseline; this run's masses (GLOW 496.8 t, dry 16,000 /
5,500 kg), engine model, losses, launch window and max-q throttle are **not** used.

Read by `src/kairos/geometry.py` (constants transcribed, re-checked by `tests/test_geometry.py`):

| File | Used for |
|---|---|
| `tank_selected.json` | tank diameter, dome depth, barrel lengths, tank order, common bulkhead |
| `stability_results.json` | stack stations (stage bases, body lengths, fairing base, nose, height), CP |
| `engine_locations.json` | stage-1 engine ring radius |
| `mass_property_components.csv` | component stations (dry mass, payload) and liquid centroids (test check) |
| `stage*_fluid_columns.csv` | test check of the V–h tables built from the tank dimensions |
| `effective_config.json` | engine-section lengths, skirts, interstage, fairing length, CG fractions, densities |
| `*.png`, `summary.md`, `stages.csv`, `vehicle_results.json` | record only |
