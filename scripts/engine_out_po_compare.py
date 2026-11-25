"""Stage-1 engine-out on the finite pitch-over vs the instantaneous kick (docs/engine_out_pitchover_2026-11-24.md).

Separate from the stored engine-out sweeps: writes only results/AE443_EngineOutPO_*.csv and reads nothing from the old
sweep files. Both turn models are flown here on the same pad (kairos.pad), cases, failure times, limits and optimiser,
so the comparison is like-for-like.

  model "kick"      Mission(pitchover=None): instantaneous kick at T+10 s (the stored studies' model)
  model "pitchover" Mission(): finite pitch-over; after a failure the nominal sequence runs until detection (t_detect
                    = 0 s), then the steering law takes over (D1/D2/D3)

Per (case, failure time, model): gravity turn after the failure ("turn"), each optimised program in
kairos.steering.PROGRAMS, and for the pitch-over the chi-freeze variant ("freeze"). Headline limits as the stored study
(kairos.engine_out_tables.HEADLINE): q·α ≤ 200 kPa·deg, |α| ≤ 20°. Optimiser: engine_out_steer.optimise_restarts (start
grid + 3 Nelder-Mead restarts × 150 iterations), objective Δv available. The turn parameter (kick angle or pitch-over
rate) is held at each case's nominal optimum.

Run: python scripts/engine_out_po_compare.py [--quick]   (--quick: Apr 6, T+6/10/15/20/25 s)
Workers: KAIROS_WORKERS (default 4).
"""
import csv
import multiprocessing as mp
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from kairos import ascent, engine_out as eo, engine_out_steer as es  # noqa: E402
from kairos.mission import Mission  # noqa: E402
from kairos.steering import PROGRAMS, Steering  # noqa: E402
from kairos.tmi import fb_loss  # noqa: E402
from kairos.vehicle import baseline_vehicle  # noqa: E402

WORKERS = int(os.environ.get("KAIROS_WORKERS", 4))
QA_MAX, ALPHA_MAX = 200.0, 20.0                  # headline limits (engine_out_tables.HEADLINE)
T_FAILS = (6.0, 8.0, 10.0, 12.0, 15.0, 20.0, 25.0, 30.0, 40.0, 60.0)
CASES = {"Apr 6": ("2033-04-06", None), "Apr 28": ("2033-04-28", None), "C3 11": ("2033-04-06", 11.0)}
QUICK_CASES, QUICK_T_FAILS = ("Apr 6",), (6.0, 10.0, 15.0, 20.0, 25.0)
MODELS = ("kick", "pitchover")
RUNS_CSV = ROOT / "results" / "AE443_EngineOutPO_runs.csv"
COMPARE_CSV = ROOT / "results" / "AE443_EngineOutPO_compare.csv"
COLS = ["case", "inc_deg", "c3", "model", "turn", "t_fail", "kind", "params", "orbit", "note", "margin_after_TMI_ms",
        "margin_beyond_reserve_ms", "margin_beyond_allowance_ms", "nominal_margin_after_TMI_ms", "max_alpha_deg",
        "max_qalpha_kPa_deg", "maxq_Pa", "t_bo_s", "meco_h_m", "s2_ign_h_m", "dv_avail_ms", "tmi_dv_ms"]


def mission(model, inc_deg):
    return Mission(inc_deg=inc_deg, pitchover=None) if model == "kick" else Mission(inc_deg=inc_deg)


def margins(R, c3, mis):
    """Margin triple [m/s] (as scripts/engine_out_steer_run.add_margins)."""
    m = float(R["dv_avail"] - ascent.tmi_dv(R["r_t"], c3, mis.earth.mu) - fb_loss(c3))
    return dict(margin_after_TMI_ms=m, margin_beyond_reserve_ms=m - mis.reserve_ms,
                margin_beyond_allowance_ms=m - mis.reserve_ms - mis.loss_allow_ms)


def job(spec):
    veh = es._VEH or baseline_vehicle()
    mis = mission(spec["model"], spec["inc_deg"])
    out = {k: spec[k] for k in ("case", "inc_deg", "c3", "model", "turn", "t_fail", "kind",
                                "nominal_margin_after_TMI_ms")}
    try:
        if spec["kind"] == "turn":
            p, (R, H) = None, es.fly(veh, mis, spec["turn"], spec["t_fail"], None)
        else:
            base = Steering(spec["kind"], (), QA_MAX, ALPHA_MAX)
            p, R, H, _ = es.optimise_restarts(veh, mis, spec["turn"], spec["t_fail"], base)
    except Exception as e:                      # noqa: BLE001  (recorded, not hidden)
        return dict(out, orbit=False, note=f"{type(e).__name__}: {e}"[:200])
    out.update(params="" if p is None else " ".join(f"{v:.6g}" for v in p), orbit=R is not None,
               note="" if R is not None else ("no stage-1 history (hit the ground or T/W < 1)" if H is None
                                              else "no orbit"))
    if R is not None:
        s = eo.summarize(R, spec["turn"], spec["c3"], mis)
        out.update({k: s[k] for k in ("maxq_Pa", "t_bo_s", "meco_h_m", "s2_ign_h_m", "dv_avail_ms", "tmi_dv_ms")})
        out.update(margins(R, spec["c3"], mis))
        out.update(es._loads(H))
    return out


def nominal(veh, case, date, c3, daily):
    """Per model: (turn parameter, nominal margin after TMI) for the case."""
    inc = float(daily.loc[date, "inc_deg"])
    c3 = float(daily.loc[date, "C3_km2s2"]) if c3 is None else c3
    res = {}
    for model in MODELS:
        mis = mission(model, inc)
        R, turn = eo.best_kick(veh, mis)
        res[model] = (float(turn), margins(R, c3, mis)["margin_after_TMI_ms"])
    return inc, c3, res


def compare(df):
    """Best program per (case, t_fail, model) (gravity turn included; freeze reported separately), and the latest
    fatal failure time on this grid against TMI (margin after TMI < 0) and against the reserve."""
    df = df.copy()
    df["m"] = df.margin_after_TMI_ms.where(df.orbit.astype(bool))
    rows = []
    for (case, tf, model), g in df.groupby(["case", "t_fail", "model"]):
        head = g[g.kind != "freeze"]
        b = head.loc[head.m.idxmax()] if head.m.notna().any() else None
        fz = g[g.kind == "freeze"]
        rows.append(dict(case=case, t_fail=tf, model=model,
                         best_kind=b.kind if b is not None else "", margin_after_TMI_ms=b.m if b is not None else np.nan,
                         margin_beyond_reserve_ms=b.margin_beyond_reserve_ms if b is not None else np.nan,
                         max_alpha_deg=b.max_alpha_deg if b is not None else np.nan,
                         max_qalpha_kPa_deg=b.max_qalpha_kPa_deg if b is not None else np.nan,
                         freeze_margin_after_TMI_ms=fz.m.iloc[0] if len(fz) else np.nan,
                         freeze_params=fz.params.iloc[0] if len(fz) else "",
                         nominal_margin_after_TMI_ms=g.nominal_margin_after_TMI_ms.iloc[0]))
    return pd.DataFrame(rows).sort_values(["case", "model", "t_fail"])


def latest_fatal(C, col, thr=0.0):
    """Latest grid failure time with margin (col) below thr or no orbit, per (case, model)."""
    out = {}
    for (case, model), g in C.groupby(["case", "model"]):
        bad = g[~(g[col] >= thr)]
        out[(case, model)] = float(bad.t_fail.max()) if len(bad) else np.nan
    return out


def main():
    quick = "--quick" in sys.argv
    cases = {k: v for k, v in CASES.items() if not quick or k in QUICK_CASES}
    t_fails = QUICK_T_FAILS if quick else T_FAILS
    daily = pd.read_csv(ROOT / "results" / "AE443_LaunchPeriod_daily.csv").set_index("date")
    veh = baseline_vehicle()
    specs = []
    for case, (date, c3) in cases.items():
        inc, c3v, nom = nominal(veh, case, date, c3, daily)
        for model, (turn, m0) in nom.items():
            print(f"{case:7s} {model:9s} turn {turn:.4f}  nominal margin after TMI {m0:+.1f} m/s", flush=True)
            kinds = ("turn",) + PROGRAMS + (("freeze",) if model == "pitchover" else ())
            specs += [dict(case=case, inc_deg=inc, c3=c3v, model=model, turn=turn, t_fail=tf, kind=k,
                           nominal_margin_after_TMI_ms=m0) for tf in t_fails for k in kinds]
    stem = RUNS_CSV.stem + ("_quick" if quick else "")
    runs_csv = RUNS_CSV.with_name(stem + ".csv")
    part = runs_csv.with_name(stem + ".partial.csv")
    t0, rows = time.time(), []
    with open(part, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, COLS, extrasaction="ignore"); w.writeheader()
        with mp.get_context("spawn").Pool(min(WORKERS, len(specs)), initializer=es.init_worker) as pool:
            for i, r in enumerate(pool.imap_unordered(job, specs), 1):
                rows.append(r); w.writerow(r); fh.flush()
                if i % 10 == 0 or i == len(specs):
                    print(f"{i}/{len(specs)} done, {time.time() - t0:.0f} s", flush=True)
    os.replace(part, runs_csv)
    df = pd.DataFrame(rows, columns=COLS).sort_values(["case", "model", "t_fail", "kind"])
    df.to_csv(runs_csv, index=False)
    C = compare(df)
    C.to_csv(COMPARE_CSV.with_name(COMPARE_CSV.stem + ("_quick" if quick else "") + ".csv"), index=False)
    print(C.to_string(index=False, float_format=lambda v: f"{v:.1f}"))
    for name, col, thr in (("TMI", "margin_after_TMI_ms", 0.0), ("reserve", "margin_beyond_reserve_ms", 0.0)):
        print(f"latest fatal failure vs {name} (grid {t_fails[0]:g}-{t_fails[-1]:g} s):",
              {f"{c}/{m}": v for (c, m), v in latest_fatal(C, col, thr).items()})
    print(f"wrote {runs_csv.relative_to(ROOT)} in {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
