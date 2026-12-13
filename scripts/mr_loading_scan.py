"""Mixture-ratio and loading dispersions as an allocation scan (2026-12-13; Adi: allocation scan, no PU system).

Question: how large may the engine O/F error and the loaded O/F error be (1-sigma, each stage) before C2 / C1 miss
99.865 %/day? No sourced sigma exists (propulsion's lane), so the result is an allowable sigma = a requirement.

Model (assumptions, stated):
  * No propellant-utilisation (PU) system: each error is constant over its burn, no in-flight correction.
  * Engine O/F error e_eng: the engine burns at mr * (1 + e_eng). Loading error e_load: the loaded O/F is the
    baseline biased load (both tanks run dry together at nominal, kairos.prop_effects) times (1 + e_load). The tank that
    runs out first strands the other's liquid (prop_effects.stage_split). Pressurant gas follows the burned mass.
  * Penalty = change of stage unusable mass dU (gas + stranded - baseline gas) moved from propellant to burnout mass
    at fixed GLOW (Vehicle.with_unusable). Margin change from FLOWN curves g_s(dU) per stage and day (step 1), at the
    nominal stage-1 rate: re-optimising the rate changes it by <= 1.2 m/s (scratch check 2026-12-13, Apr 28).
  * An O/F error does not change Isp (real coupling; the Isp dispersion in the MC covers it roughly).
  * The four errors are independent zero-mean normals, independent of the stored MC inputs.
  * Additivity: margin = stored policy-(a) sample margin + g_1(dU_1) + g_2(dU_2); checked by step 2.
Base samples: policy (a), estimator sigma 0.25 % (D6), 800 per day, results/AE443_S1Policy_<day>_samples.csv;
Apr 6 and Apr 26 (Apr 28 excluded, see SCAN_DAYS). Allowable sigma with a 90 % bootstrap interval over base samples.
Probability: P = mean over base samples i of P_MR(penalty < -(margin_i - threshold)), penalty distribution from
N_PEN common-random-number draws scaled by sigma. Base tail beyond 800 samples is not resolved here (policy (a) alone
gives P(C2) <= 5.4e-5 on the worst day, status doc §11).

Steps (repo root):
  python scripts/mr_loading_scan.py curves   # fly g_s(dU), 3 days                 -> results/AE443_MR_curves.csv
  python scripts/mr_loading_scan.py check    # 50 combined samples, Apr 28           -> results/AE443_MR_additivity.csv
  python scripts/mr_loading_scan.py bias     # fuel bias at loading (minutes)   -> results/AE443_MR_bias*.csv
  python scripts/mr_loading_scan.py scan     # sigma scan (~1 min; base = flown MC, --base-stored for the 800)                  -> results/AE443_MR_scan.csv,
                                             #                                          AE443_MR_allowable.csv
"""
import os
import sys
import time
import multiprocessing as mp
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from kairos import engine_out as eo, dispersions as dp, prop_effects as pe   # noqa: E402
from kairos.mission import Mission                                          # noqa: E402
from kairos.vehicle import bare_vehicle, baseline_vehicle                   # noqa: E402
from kairos.tmi import fb_loss                                              # noqa: E402

RES = ROOT / "results"
N_WORKERS = int(os.environ.get("KAIROS_WORKERS", 8))
DAYS = {"Apr 6": "2033-04-06", "Apr 26": "2033-04-26", "Apr 28": "2033-04-28"}
TAG = {"Apr 6": "Apr06", "Apr 26": "Apr26", "Apr 28": "Apr28"}
SIGMA_EST = 0.25                       # D6 (Adi 2026-12-13)
TARGET = 0.99865
DU_GRID = {1: [0, 1000, 2500, 5000, 8000, 12000, 18000], 2: [0, 250, 500, 1000, 1650, 2500, 4000]}   # [kg]
SIG_GRID = np.round(np.arange(0.0, 1.0 + 1e-9, 0.01), 4)    # 1-sigma [%]
N_PEN, SEED_PEN, SEED_CHECK = 400_000, 20261213, 20261214
MGA_SCEN = "MGA booked, no fairing MGA"                     # D3: fairing MGA 0 kg
# Apr 28 is not scanned: its stored policy-(a) run used the old +-6 % rate table, and draw i = 560 (stage-1 thrust
# -7.5 %, past the table) sits at 84 m/s (status doc §9). Apr 26 = same draws, +-9 % table, nominal margin within
# 0.06 m/s of Apr 28: the worst day here. Apr 28 curves are still flown (curves step) for reference.
SCAN_DAYS = ("Apr 6", "Apr 26")
BASE = "stored" if "--base-stored" in sys.argv else "flown"     # see base_margins

HC = pe.HandCalc()
FR = pe.fractions(HC)
MR0 = {1: HC.mr1, 2: HC.mr2}
LOAD = {1: bare_vehicle().s1.prop_kg, 2: bare_vehicle().s2.prop_kg}


def unusable(stage, e_eng, e_load):
    """Change of stage unusable mass dU [kg] (gas + stranded minus the baseline's) for fractional engine and loading
    O/F errors (arrays). Vectorised copy of prop_effects.stage_split (checked against it in main)."""
    f_ox, f_f = FR[f"S{stage}"]
    mr0, m = MR0[stage], LOAD[stage]
    L0 = mr0 * (1 + f_ox) / (1 + f_f)

    def un(mr, L):
        load_ox, load_f = m * L / (1 + L), m / (1 + L)
        b_f = np.minimum(load_f / (1 + f_f), load_ox / ((1 + f_ox) * mr))
        return m - (mr * b_f + b_f)                       # loaded - burned = gas + stranded
    return un(mr0 * (1 + np.asarray(e_eng)), L0 * (1 + np.asarray(e_load))) - un(mr0, L0)


def _check_vectorised():
    for st in (1, 2):
        for ee, el in ((-0.013, 0.004), (0.007, -0.02), (0.0, 0.01)):
            kw = dict(mr1=MR0[1] * (1 + ee)) if st == 1 else dict(mr2=MR0[2] * (1 + ee))
            f_ox, f_f = FR[f"S{st}"]
            L0 = MR0[st] * (1 + f_ox) / (1 + f_f)
            hc = pe.HandCalc(**kw)
            a = pe.stage_split(LOAD[st], hc.mr1 if st == 1 else hc.mr2, f_ox, f_f, load_mr=L0 * (1 + el))
            b = pe.stage_split(LOAD[st], MR0[st], f_ox, f_f)
            ref = a["gas"] + a["stranded"] - b["gas"] - b["stranded"]
            assert abs(float(unusable(st, ee, el)) - ref) < 1e-6, (st, ee, el)


# ---------------------------------------------------------------------------------------------- flying (workers)
_G = {}


def init():
    eo.init_worker()
    _G["base"] = baseline_vehicle()
    _G["daily"] = pd.read_csv(RES / "AE443_LaunchPeriod_daily.csv").set_index("date")


def _mission(date):
    d = _G["daily"].loc[date]
    return Mission(inc_deg=float(d.inc_deg)), float(d.C3_km2s2)


def _margin(R, mis, c3):
    if R is None:
        return np.nan
    return float(R["dv_avail"] - eo.ascent.tmi_dv(R["r_t"], c3, mis.earth.mu) - fb_loss(c3))


def rate_job(case):
    mis, _ = _mission(DAYS[case])
    return case, float(eo.best_kick(_G["base"], mis)[1])


def curve_job(spec):
    mis, c3 = _mission(DAYS[spec["case"]])
    v = _G["base"].with_unusable(**{f"s{spec['stage']}_kg": spec["dU"]})
    return dict(case=spec["case"], stage=spec["stage"], dU_kg=spec["dU"], rate_deg_s=spec["rate"],
                margin_after_TMI_ms=_margin(eo.run(v, mis, spec["rate"]), mis, c3))


def check_job(row):
    mis, c3 = _mission(DAYS[row["case"]])
    veh = dp.perturb(_G["base"], {k: row[k] for k in dp.BOUNDS})
    out = dict(row)
    out["margin_rerun_ms"] = _margin(eo.run(veh, mis, row["rate_deg_s"]), mis, c3)
    v = veh.with_unusable(s1_kg=row["dU1_kg"], s2_kg=row["dU2_kg"])
    out["margin_flown_ms"] = _margin(eo.run(v, mis, row["rate_deg_s"]), mis, c3)
    return out


def curves():
    t0 = time.time()
    with mp.get_context("spawn").Pool(N_WORKERS, initializer=init) as pool:
        rates = dict(pool.map(rate_job, list(DAYS)))
        print("nominal rates", rates, flush=True)
        specs = [dict(case=c, stage=s, dU=float(du), rate=rates[c]) for c in DAYS for s in (1, 2) for du in DU_GRID[s]]
        df = pd.DataFrame(pool.map(curve_job, specs))
    m0 = df[df.dU_kg == 0].groupby("case").margin_after_TMI_ms.first()
    df["dmargin_ms"] = df.margin_after_TMI_ms - df.case.map(m0)
    df["dmargin_per_kg"] = df.dmargin_ms / df.dU_kg.replace(0, np.nan)
    df.to_csv(RES / "AE443_MR_curves.csv", index=False, float_format="%.5f")
    print(df.to_string(index=False), f"\n{time.time() - t0:.0f} s")


def load_curves():
    df = pd.read_csv(RES / "AE443_MR_curves.csv")
    out = {}
    for (case, st), g in df.groupby(["case", "stage"]):
        g = g.sort_values("dU_kg")
        x, y = g.dU_kg.to_numpy(), g.dmargin_ms.to_numpy()
        slope = (y[-1] - y[-2]) / (x[-1] - x[-2])
        out[(case, st)] = lambda d, x=x, y=y, s=slope: np.where(d <= x[-1], np.interp(d, x, y), y[-1] + s * (d - x[-1]))
    return out


def penalty(G, case, e):
    """Margin change [m/s] for error arrays e = dict(eng1, load1, eng2, load2)."""
    return G[(case, 1)](unusable(1, e["eng1"], e["load1"])) + G[(case, 2)](unusable(2, e["eng2"], e["load2"]))


def base_margins(case):
    """Base margins after TMI (no O/F errors) for the scan and the bias step. BASE = "flown" (default since
    2026-12-13): the 2,500-sample flown MC's base estimate (scripts/mr_flown_mc.py: flown margin minus g1 - g2; additive
    error -0.1 +- 2.0 m/s); "stored": the 800 stored policy-(a) samples (the first scan; ~10 % optimistic on the
    allowable sigma, its base tail is lighter)."""
    if BASE == "flown":
        f = RES / f"AE443_MRFlown_{TAG[case]}_samples.csv"
        if not f.exists():
            raise FileNotFoundError(f"{f.name}: run scripts/mr_flown_mc.py first, or set BASE = 'stored'")
        return pd.read_csv(f).margin_base_est_ms.to_numpy()
    return base_samples(case).margin_after_TMI_ms.to_numpy()


def base_samples(case):
    df = pd.read_csv(RES / f"AE443_S1Policy_{TAG[case]}_samples.csv")
    return df[(df.policy == "est") & np.isclose(df.sigma_est_pct, SIGMA_EST)].reset_index(drop=True)


def check(n=50, sig_pct=0.5):
    """Fly n dispersed policy-(a) samples of Apr 28 with all four O/F errors at sig_pct 1-sigma; compare with the
    stored margin + g_1 + g_2."""
    G = load_curves()
    case = "Apr 28"
    B = base_samples(case).iloc[:n]
    rng = np.random.default_rng(SEED_CHECK)
    E = {k: rng.normal(0, sig_pct / 100, n) for k in ("eng1", "load1", "eng2", "load2")}
    rows = []
    for i, r in B.iterrows():
        row = {k: float(r[k]) for k in dp.BOUNDS} | dict(case=case, i=int(r.i), rate_deg_s=float(r.rate_deg_s),
                                                         margin_stored_ms=float(r.margin_after_TMI_ms))
        row |= {f"e_{k}": float(E[k][i]) for k in E}
        row["dU1_kg"] = float(unusable(1, E["eng1"][i], E["load1"][i]))
        row["dU2_kg"] = float(unusable(2, E["eng2"][i], E["load2"][i]))
        rows.append(row)
    with mp.get_context("spawn").Pool(N_WORKERS, initializer=init) as pool:
        df = pd.DataFrame(pool.map(check_job, rows))
    df["margin_additive_ms"] = df.margin_stored_ms + G[(case, 1)](df.dU1_kg) + G[(case, 2)](df.dU2_kg)
    df["err_ms"] = df.margin_additive_ms - df.margin_flown_ms
    df.to_csv(RES / "AE443_MR_additivity.csv", index=False, float_format="%.5f")
    d = df.margin_rerun_ms - df.margin_stored_ms
    print(f"rerun vs stored: max |diff| {np.nanmax(np.abs(d)):.3f} m/s")
    print(f"additive - flown: mean {df.err_ms.mean():+.2f}, sd {df.err_ms.std():.2f}, max |err| {df.err_ms.abs().max():.2f} "
          f"m/s; penalty range {(df.margin_flown_ms - df.margin_stored_ms).min():.0f}.."
          f"{(df.margin_flown_ms - df.margin_stored_ms).max():.0f} m/s")


# ---------------------------------------------------------------------------------------------- scan (cheap)
CONFIGS = {   # which errors carry the scanned sigma (others 0)
    "S2 engine O/F": ("eng2",),
    "S2 loading O/F": ("load2",),
    "S2 engine + loading": ("eng2", "load2"),
    "S1 engine + loading": ("eng1", "load1"),
    "all four": ("eng1", "load1", "eng2", "load2"),
}


def surv(base_m, pen_sorted, threshold):
    """Per base sample i: P(pen < threshold - m_i), pen_sorted ascending."""
    return np.searchsorted(pen_sorted, threshold - base_m, side="left") / len(pen_sorted)


CRIT = (("C2", "allow", 0.0), ("C1", "zero", 0.0), ("C2_mga", "allow", 1.0), ("C1_mga", "zero", 1.0))


def scan(n_boot=1000, conf=0.90):
    _check_vectorised()
    from kairos import mc_stats as ms
    G = load_curves()
    allow = float(Mission().loss_allow_ms)
    mga = pd.read_csv(RES / "AE443_S1Policy_MGA.csv")
    Z = {k: np.random.default_rng(SEED_PEN + j).normal(0, 1, N_PEN) for j, k in enumerate(("eng1", "load1", "eng2", "load2"))}
    rows, A = [], []
    rng = np.random.default_rng(SEED_PEN)
    for case in SCAN_DAYS:
        m = base_margins(case)
        n = len(m)
        boot = rng.integers(0, n, (n_boot, n))
        sh = float(mga[(mga.case == case) & (mga.policy == "est") & np.isclose(mga.sigma_est_pct, SIGMA_EST)
                       & (mga.scenario == MGA_SCEN)].shift_ms.iloc[0])
        for cfg, keys in CONFIGS.items():
            M = {c: np.zeros((len(SIG_GRID), n)) for c, *_ in CRIT}           # per sigma, per base sample
            for j, s in enumerate(SIG_GRID):
                e = {k: (s / 100 * Z[k] if k in keys else np.zeros(1)) for k in Z}
                pen = np.sort(np.broadcast_to(penalty(G, case, e), (N_PEN,)))
                for c, thr, f_mga in CRIT:
                    M[c][j] = surv(m + f_mga * sh, pen, allow if thr == "allow" else 0.0)
                rows.append(dict(case=case, config=cfg, sigma_pct=s, pen_mean_ms=float(pen.mean()),
                                 pen_q00135_ms=float(np.quantile(pen, 1 - TARGET)), mga_shift_ms=sh,
                                 **{f"p_{c}": float(M[c][j].mean()) for c, *_ in CRIT}))
            r = dict(case=case, config=cfg)
            for c, *_ in CRIT:
                x = ms.crossing(SIG_GRID, M[c].mean(1), 1 - TARGET)
                xb = [ms.crossing(SIG_GRID, M[c][:, b].mean(1), 1 - TARGET) for b in boot]
                xb = np.array([np.inf if v is None else v for v in xb], float)
                a = (1 - conf) / 2
                lo, hi = np.quantile(xb, [a, 1 - a])
                # inf: never fails on the grid; nan: fails already at sigma 0
                r[f"sigma_allow_{c}_pct"] = np.inf if x is None else x
                r[f"sigma_allow_{c}_lo"], r[f"sigma_allow_{c}_hi"] = lo, hi
            A.append(r)
    S = pd.DataFrame(rows)
    S.to_csv(RES / "AE443_MR_scan.csv", index=False, float_format="%.6g")
    A = pd.DataFrame(A)
    A.to_csv(RES / "AE443_MR_allowable.csv", index=False, float_format="%.4f")
    pd.set_option("display.width", 250)
    print(A.to_string(index=False, float_format=lambda v: f"{v:.3f}"))
    ref = S[np.isin(S.sigma_pct, [0.1, 0.25, 0.5, 1.0])].pivot_table(index=["config", "sigma_pct"], columns="case",
                                                                    values=["p_C2", "p_C1_mga"])
    print("\nP(fail):\n", ref.to_string(float_format=lambda v: f"{v:.2e}"))


def bias(n_pen=200_000):
    """Fuel bias at loading: the loaded O/F is L0 * (1 + b) * (1 + e_load) with b < 0 (extra fuel, same total load).
    At zero error b strands fuel (a nominal cost); it protects against the expensive case (fuel runs out first and
    strands oxidiser: engine O/F low or loaded O/F high). Per sigma and criterion, b2 minimises P(fail) on a grid;
    b1 minimises stage 1's own penalty quantile at 1 - TARGET (stage 1 is small; separable, an approximation).
    Configs: 'S2 engine + loading' and 'all four'. Output results/AE443_MR_bias.csv, AE443_MR_bias_allowable.csv."""
    from kairos import mc_stats as ms
    G = load_curves()
    allow = float(Mission().loss_allow_ms)
    mga = pd.read_csv(RES / "AE443_S1Policy_MGA.csv")
    Z = {k: np.random.default_rng(SEED_PEN + j).normal(0, 1, n_pen) for j, k in enumerate(("eng1", "load1", "eng2", "load2"))}
    sig_grid = np.round(np.arange(0.02, 1.0 + 1e-9, 0.02), 4)
    b_grid = -np.round(np.arange(0.0, 2.0 + 1e-9, 0.01), 4)               # [%]
    rows, A = [], []
    for case in SCAN_DAYS:
        m = base_margins(case)
        sh = float(mga[(mga.case == case) & (mga.policy == "est") & np.isclose(mga.sigma_est_pct, SIGMA_EST)
                       & (mga.scenario == MGA_SCEN)].shift_ms.iloc[0])
        g1, g2 = G[(case, 1)], G[(case, 2)]
        for cfg, keys in (("S2 engine + loading", ("eng2", "load2")), ("all four", ("eng1", "load1", "eng2", "load2"))):
            for s in sig_grid:
                z = lambda k: s / 100 * Z[k] if k in keys else 0.0
                if "eng1" in keys:      # stage-1 bias: minimise its own tail quantile
                    q1 = [np.quantile(g1(unusable(1, z("eng1"), (1 + b / 100) * (1 + z("load1")) - 1)), 1 - TARGET)
                          for b in b_grid]
                    b1 = float(b_grid[int(np.argmax(q1))])
                    p1 = g1(unusable(1, z("eng1"), (1 + b1 / 100) * (1 + z("load1")) - 1))
                else:
                    b1, p1 = 0.0, 0.0
                best = {}
                for b in b_grid:
                    pen = np.sort(p1 + g2(unusable(2, z("eng2"), (1 + b / 100) * (1 + z("load2")) - 1)))
                    for c, thr, f in CRIT:
                        p = float(surv(m + f * sh, pen, allow if thr == "allow" else 0.0).mean())
                        if c not in best or p < best[c][0]:
                            best[c] = (p, b, float(pen.mean()))
                for c, *_ in CRIT:
                    p, b, pm = best[c]
                    p0 = float(surv(m + dict((k, f) for k, _, f in CRIT)[c] * sh,
                                    np.sort(np.broadcast_to(p1 + g2(unusable(2, z("eng2"), z("load2"))), (n_pen,))) if b1 == 0
                                    else np.sort(np.broadcast_to(g1(unusable(1, z("eng1"), z("load1")))
                                                                 + g2(unusable(2, z("eng2"), z("load2"))), (n_pen,))),
                                    allow if c.startswith("C2") else 0.0).mean())
                    nom = float(g2(unusable(2, 0.0, b / 100)) + g1(unusable(1, 0.0, b1 / 100)))
                    rows.append(dict(case=case, config=cfg, criterion=c, sigma_pct=s, b2_pct=b, b1_pct=b1,
                                     p_fail_bias=p, p_fail_nobias=p0, pen_mean_ms=pm, nominal_cost_ms=nom,
                                     mga_shift_ms=sh))
            print(case, cfg, "done", flush=True)
    S = pd.DataFrame(rows)
    S.to_csv(RES / "AE443_MR_bias.csv", index=False, float_format="%.6g")
    for (case, cfg, c), g in S.groupby(["case", "config", "criterion"], sort=False):
        g = g.sort_values("sigma_pct")
        x0, x = ms.crossing(g.sigma_pct, g.p_fail_nobias, 1 - TARGET), ms.crossing(g.sigma_pct, g.p_fail_bias, 1 - TARGET)
        r = dict(case=case, config=cfg, criterion=c, sigma_allow_nobias_pct=np.inf if x0 is None else x0,
                 sigma_allow_bias_pct=np.inf if x is None else x)
        if x is not None and np.isfinite(x):
            at = g.iloc[(g.sigma_pct - x).abs().argmin()]
            r |= dict(b2_at_allow_pct=at.b2_pct, b1_at_allow_pct=at.b1_pct, nominal_cost_at_allow_ms=at.nominal_cost_ms,
                      pen_mean_at_allow_ms=at.pen_mean_ms)
        A.append(r)
    A = pd.DataFrame(A)
    A.to_csv(RES / "AE443_MR_bias_allowable.csv", index=False, float_format="%.4f")
    pd.set_option("display.width", 250)
    print(A.to_string(index=False, float_format=lambda v: f"{v:.3f}"))


if __name__ == "__main__":
    step = sys.argv[1] if len(sys.argv) > 1 else "scan"
    {"curves": curves, "check": check, "scan": scan, "bias": bias}[step]()
