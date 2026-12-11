# CDR sizing run 2026-12-10 — geometry inputs (read-only)

Copied unchanged from `CDR LV Sizing Final/20261210_163525_404262_configured/` (team sizing tool, final CDR run,
started 2026-12-10 16:35 local; `run_info/manifest.json` there has the source hashes). Files from `vehicle/` plus
`run_info/effective_config.json` and `summary.md`. Replaces `CDR_geometry_2026-12-09/` (preliminary run) as the
geometry baseline on 2026-12-10 (Adi: 12-10 vehicle set). Only the tank barrels differ from the 12-09 run (sized for
the 12-10 loads with 4 % / 6 % ullage); fairing, skirts, interstage, engine sections and engine layout are identical.

**Use:** geometry and tank details only. The trajectory model and the mass budget
(`data/inputs/LV_Mass_Costs_Budget_2026-12-10.xlsx`) stay the baseline; this run's own masses, engine model, losses,
launch window and max-q throttle are **not** used (its loads equal the budget's 12-10 loads).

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
