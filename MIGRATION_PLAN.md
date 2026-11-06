# Moving AE443 trajectory work to a local repo

## Target layout

```
kairos-trajectory/
├── CLAUDE.md
├── README.md
├── pyproject.toml            # pip install -e .  → `import kairos` works from notebooks/scripts/tests
├── src/kairos/
│   ├── constants.py          # μ, R_E, ω_E, pad lat, Isp, sizing (loaded from data/inputs)
│   ├── ephemeris.py          # DE421 wrapper
│   ├── lambert.py
│   ├── porkchop.py
│   ├── ascent.py             # gravity turn + linear tangent, US76 atmosphere
│   ├── stage2.py             # parking coast, finite TMI burn, fairing, separation
│   ├── launch_period.py      # azimuth limits, daily windows, DV_G table
│   └── sensitivity.py        # §9b tornado, stacked cases
├── notebooks/                # OrbitCalcs, PorkchopPlots, AscentSim, Stage2Sim, LaunchPeriod,
│                             # Stage1Impact, Summary, Stability (new) — thin, import from src
├── scripts/
│   └── worstcase.py
├── tests/
├── data/inputs/              # Charlie's sizing, propulsion, Trajectory_GNC_Requirements.xlsx
├── results/                  # generated; commit CSVs, gitignore large figures if needed
└── docs/
    ├── rfp/  lectures/
    └── decisions.md          # dated decision log (replaces the Handoff/Overnight doc chain)
```

## Order of work

1. **Collect the real files first.** The Nov 3 zip (`AE443_notebooks_lite_2026-11-03.zip`) and
   `AE443_Trajectory_DataSheet.xlsx` were sent in chat and are newer than what's in the Project. Use those, not
   the Project zip (Nov 2). `worstcase.py` only existed in an old cloud workspace; assume it's gone and plan to
   rebuild it from `AE443_WorstCase_2026-11-03.md`.
2. `git init`, commit the notebooks **as-is** before touching anything. That commit is your known-good baseline.
3. Write the regression tests **before** refactoring (step 4). They should reproduce the Nov 3 numbers from the
   current notebooks: margin triple +568/+318/+218, C3 11 +456, max-q 35.8 kPa, MECO 178.7 s, TECO 1,751 kg left,
   Apr 28 worst day. Add physics sanity checks: Lambert vs the Apr-17-2033 Trajectory Browser case (C3 ≈ 8.3,
   DLA 19°), and circular velocity / Hohmann Δv against closed form.
4. Extract physics from notebooks into `src/kairos/` one module at a time. Re-run the tests after each one. If a
   number moves, stop and find out why before going on.
5. Push to a private GitHub repo and give Charlie access, so sizing changes arrive as commits to `data/inputs/`.
6. Do the pending hand edits (Porkchop period text, AscentSim §I) as the first real commits after the refactor.

## Where this plan is weakest

- Step 4 is the expensive one. If PDR is close, skip it: do steps 1–3 and 5, keep the notebooks, and refactor
  after the review. Tests + git alone give you most of the safety.
- The Project docs here (handoffs, worst case) still hold the reasoning. Move what matters into
  `docs/decisions.md`. Don't depend on two places staying in sync.
