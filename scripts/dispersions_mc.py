"""Performance-dispersion Monte Carlo on the Stage2Sim ascent (kairos.dispersions). Entrance criterion T11.

Cases: Apr 6 (baseline), Apr 28 (worst day), C3 11 (sizing point, Apr 6 geometry). Inputs: Isp, thrust (each stage),
C_D, dry mass (each stage), independent normals, sigma = bound / k (k = 3 main, k = 2 sensitivity).
Two stage-1 policies bracket reality:
  fixed  - pitch kick held at the case's nominal optimum (open-loop stage 1 does not know the dispersion); stage-2
           guidance re-solves (closed loop). Pessimistic for stage-1 thrust.
  reopt  - kick re-optimised per sample (kairos.engine_out.best_kick): perfect knowledge. Optimistic.
Margin after TMI = Δv available − impulsive TMI − finite-burn loss; no-orbit samples count as failures.

Stage-1 turn (--turn): "pitchover" (default since 2026-11-28, the baseline finite pitch-over, turn parameter = pitch
rate [deg/s]) or "kick" (the 2026-11-13 instantaneous-kick run, Mission(pitchover=None), turn = kick [deg]). The
nominal turn per case is re-optimised here (kairos.engine_out.best_kick on the nominal vehicle).

Outputs: pitchover -> results/AE443_DispersionsPO_samples.csv, AE443_DispersionsPO_summary.csv;
         kick      -> results/AE443_Dispersions_samples.csv, AE443_Dispersions_summary.csv (the stored 2026-11-13 run).
Usage (repo root):  python scripts/dispersions_mc.py [--turn pitchover] [--n-fixed 5000] [--n-reopt 1000] [--modes reopt3]
Timing (2026-11-13, 8 workers, kick): fixed ~0.2 s/sample; reopt ~5 min/sample (best_kick). Set KAIROS_WORKERS.
"""
import sys
import time
import argparse
import multiprocessing as mp
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
N_WORKERS = int(__import__('os').environ.get('KAIROS_WORKERS', 8))   # each worker holds a full model; 32 at once ran the machine out of memory
sys.path.insert(0, str(ROOT / "src"))
from kairos import engine_out as eo, dispersions as dp  # noqa: E402
from kairos.mission import Mission  # noqa: E402
from kairos.vehicle import baseline_vehicle  # noqa: E402
from kairos.tmi import fb_loss  # noqa: E402

CHUNK = 25
SEED = 20261113
# reopt kick search: 0.5-2.4 deg. Kicks <= 0.3 deg never reach orbit and take ~9 s each to fail; the smoke test's optimal
# kicks spanned 0.81-1.64 deg, and the narrow grid returns the full grid's optimum (checked 2026-11-13: 1.3685 deg both).
KICK_GRID = np.round(np.arange(0.5, 2.4 + 1e-9, 0.1), 3)
# reopt rate search [deg/s]: the bounding stage-1 thrust cases (+-5 %) move the optimum 0.34-1.02 deg/s
# (docs/pitchover_2026-11-24.md); a 3-sigma sample sits inside that. Checked against the full RATE_GRID: see the run doc.
RATE_GRID = np.round(np.arange(0.30, 2.50 + 1e-9, 0.05), 3)   # widened from 1.10 on 2026-12-04 (budget nominal ~1.04,
# S1 thrust +5 % optimum ~1.8)

_CASES = None


_TURN = None


def mission(inc, turn):
    return Mission(inc_deg=inc) if turn == "pitchover" else Mission(inc_deg=inc, pitchover=None)


def outputs(turn):
    tag = "DispersionsPO" if turn == "pitchover" else "Dispersions"
    return ROOT / "results" / f"AE443_{tag}_samples.csv", ROOT / "results" / f"AE443_{tag}_summary.csv"


def init(cases, turn):
    global _CASES, _TURN
    eo.init_worker()
    _CASES, _TURN = cases, turn


def job(spec):
    case, mode, k, rows = spec["case"], spec["mode"], spec["k_sigma"], spec["rows"]
    inc, c3, kick0 = _CASES[case]
    mis = mission(inc, _TURN)
    grid = RATE_GRID if _TURN == "pitchover" else KICK_GRID
    base = baseline_vehicle()
    out = []
    for i, s in rows:
        veh = dp.perturb(base, s)
        if mode == "fixed":
            R, kick = eo.run(veh, mis, kick0), kick0
        else:
            R, kick = eo.best_kick(veh, mis, grid=grid)
        m = np.nan if R is None else float(R["dv_avail"] - eo.ascent.tmi_dv(R["r_t"], c3, mis.earth.mu) - fb_loss(c3))
        out.append(dict(case=case, mode=mode, k_sigma=k, i=i, **s, turn=np.nan if kick is None else float(kick),
                        margin_after_TMI_ms=m, maxq_kPa=np.nan if R is None else float(R["maxq"]) / 1e3))
    return out


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-fixed", type=int, default=5000)
    ap.add_argument("--n-reopt", type=int, default=1000)
    ap.add_argument("--modes", default="fixed3,fixed2,reopt3", help="subset of fixed3,fixed2,reopt3,reopt2")
    ap.add_argument("--turn", default="pitchover", choices=["pitchover", "kick"])
    ap.add_argument("--out-tag", default="", help="suffix on the output names (smoke tests)")
    ap.add_argument("--cases", default="Apr 6,Apr 28", help="subset of 'Apr 6,Apr 28,C3 11' (C3 11 dropped from "
                    "reporting 2026-12-10: launch-period days only)")
    a = ap.parse_args(argv)
    OUT_S, OUT_SUM = (p.with_name(p.stem + a.out_tag + p.suffix) for p in outputs(a.turn))
    daily = pd.read_csv(ROOT / "results" / "AE443_LaunchPeriod_daily.csv").set_index("date")
    geo = {"Apr 6": ("2033-04-06", None), "Apr 28": ("2033-04-28", None), "C3 11": ("2033-04-06", 11.0)}
    cases = {}
    geo = {k: v for k, v in geo.items() if k in a.cases.split(",")}
    for case, (date, c3) in geo.items():
        inc = float(daily.loc[date, "inc_deg"])
        c3 = float(daily.loc[date, "C3_km2s2"]) if c3 is None else c3
        _, turn0 = eo.best_kick(baseline_vehicle(), mission(inc, a.turn))   # nominal optimum, default (full) grid
        cases[case] = (inc, c3, float(turn0))
        print(f"{case:7s} inc {inc:.4f} deg  C3 {c3:.4f}  nominal turn {turn0:.4f} ({'deg/s' if a.turn == 'pitchover' else 'deg'})", flush=True)
    specs = []
    runs = {"fixed3": ("fixed", 3.0, a.n_fixed), "fixed2": ("fixed", 2.0, a.n_fixed), "reopt3": ("reopt", 3.0, a.n_reopt), "reopt2": ("reopt", 2.0, a.n_reopt)}
    for mode, k, n in (runs[m] for m in a.modes.split(",")):
        S = dp.sample(n, k_sigma=k, seed=SEED)          # same unit draws for every case and mode
        rows = [(i, {c: float(S.at[i, c]) for c in S.columns}) for i in range(n)]
        for case in cases:
            for j in range(0, n, CHUNK):
                specs.append(dict(case=case, mode=mode, k_sigma=k, rows=rows[j:j + CHUNK]))
    specs.sort(key=lambda s: s["mode"] != "reopt")      # long jobs first
    t0 = time.time()
    with mp.get_context("spawn").Pool(N_WORKERS, initializer=init, initargs=(cases, a.turn)) as pool:
        out = [r for rows in pool.imap_unordered(job, specs) for r in rows]
    df = pd.DataFrame(out).sort_values(["mode", "k_sigma", "case", "i"])
    df.to_csv(OUT_S, index=False, float_format="%.5f")
    res, allow = float(Mission().reserve_ms), float(Mission().loss_allow_ms)
    summ = []
    for (mode, k, case), grp in df.groupby(["mode", "k_sigma", "case"]):
        inc, c3, k0 = cases[case]
        summ.append(dict(case=case, mode=mode, k_sigma=k, **dp.summarize(grp.margin_after_TMI_ms, res, allow)))
    S = pd.DataFrame(summ)
    S.to_csv(OUT_SUM, index=False, float_format="%.4f")
    pd.set_option("display.width", 200)
    print(S.round(3).to_string(index=False))
    print(f"wrote {OUT_S.name} ({len(df)} rows), {OUT_SUM.name} in {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main(sys.argv[1:])
