"""Stage-1 engine-out on the no-reserve basis (Adi 2026-12-10): 250 m/s reserve removed, propellant effects
(pressurant gas, chilldown; kairos.prop_effects defaults) booked on the vehicle, 100 m/s allowance kept.

Method: every stored engine-out run is re-flown on prop_effects.apply(baseline_vehicle()) with its stored program
parameters and kick (no re-optimisation, so the margins are a slight lower bound):
  * steered sweep + refined runs   results/AE443_EngineOutSteered_sweep.csv, _refined.csv
  * held / foreknowledge / nominal results/AE443_EngineOut_sweep.csv (instant kick)
  * gap runs without delay or rate limit (Apr 6 dense times, May 16)   results/AE443_EngineOutSteered_gapruns.csv
  * every launch-period day, nominal instant kick, base and effects vehicle (per-day shift of the nominal margin)
Margin after TMI = dv_avail − tmi_dv − fb_loss(C3) − chilldown cost. The engine-out ascent path does not remove the
coast dump (only flight.fly does), so the chilldown cost is taken from results/AE443_PropEffects.csv ("chill" rows).

Survivability criteria: after TMI ≥ 0 and beyond the allowance ≥ 0 (kairos.engine_out_tables, same rules as
AE443_EngineOutSteered). Daily table and map: as the notebook (loss interpolated in inclination between Apr 6 and May 16),
with each day's nominal margin shifted by its own re-flown effect.

Outputs (the reserve-basis files are left untouched for comparison):
  results/AE443_EngineOut_noreserve_runs.csv, _survivability.csv, _daily.csv, _summary.xlsx
  notebooks/figs/fig_engineout_noreserve_1_margin_vs_failure_time.png, _2_daily_map.png
Usage (repo root):  python scripts/engine_out_noreserve.py   (KAIROS_WORKERS, default 6)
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
sys.path.insert(0, str(ROOT / "scripts"))

from kairos import engine_out as eo, engine_out_steer as es, engine_out_tables as eot, prop_effects as pe  # noqa: E402
from kairos.mission import Mission                       # noqa: E402
from kairos.tmi import fb_loss                           # noqa: E402
from kairos.vehicle import baseline_vehicle, bare_vehicle   # noqa: E402

RES = ROOT / "results"
FIGS = ROOT / "notebooks" / "figs"
OUT_RUNS = RES / "AE443_EngineOut_noreserve_runs.csv"
OUT_SURV = RES / "AE443_EngineOut_noreserve_survivability.csv"
OUT_DAILY = RES / "AE443_EngineOut_noreserve_daily.csv"
OUT_XLSX = RES / "AE443_EngineOut_noreserve_summary.xlsx"
FIG1 = FIGS / "fig_engineout_noreserve_1_margin_vs_failure_time.png"
FIG2 = FIGS / "fig_engineout_noreserve_2_daily_map.png"

ALLOW = float(Mission().loss_allow_ms)
CRIT = {"after TMI": 0.0, "beyond allowance": ALLOW}
TAG = {"after TMI": "TMI", "beyond allowance": "allowance"}
CHILL_MS = float(-pd.read_csv(RES / "AE443_PropEffects.csv").query("variant == 'chill'").d_mrg.mean())

_VEH = None


def eff_vehicle():
    return baseline_vehicle()                      # effects booked in it since 2026-12-10


def init(flag):
    global _VEH
    _VEH = eff_vehicle() if flag else bare_vehicle()


def _margin(R, kick, c3, mis, chill):
    if R is None:
        return dict(orbit=False, margin_new_ms=np.nan)
    s = eo.summarize(R, kick, c3, mis)
    m = s["dv_avail_ms"] - s["tmi_dv_ms"] - float(fb_loss(c3)) - chill
    return dict(orbit=True, margin_new_ms=m, t_bo_new_s=s["t_bo_s"], s2_ign_new_km=s["s2_ign_h_m"] / 1e3)


def job(spec):
    """Re-fly one stored run on _VEH. spec: inc, c3, kick, t_fail (inf = nominal), kind (None = gravity turn),
    params, qa_max, alpha_max, chill (m/s subtracted)."""
    mis = Mission(inc_deg=spec["inc"], pitchover=None)
    if spec["kind"] is None:
        R = eo.run(_VEH, mis, spec["kick"], spec["t_fail"])
        H = None
    else:
        st = es.steering_from(dict(kind=spec["kind"], params=spec["params"], qa_max=spec["qa_max"]),
                              spec["alpha_max"])
        R, H = es.fly(_VEH, mis, spec["kick"], spec["t_fail"], st)
    out = {**spec, **_margin(R, spec["kick"], spec["c3"], mis, spec["chill"])}
    if H is not None and out["orbit"]:
        out.update(max_alpha_new_deg=float(np.max(np.abs(H["alpha_deg"]))),
                   max_qa_new=float(np.max(H["qalpha_kPa_deg"])))
    return out


def _qa(v):
    s = str(v).strip().lower()
    return None if s in ("none", "nan", "") else float(s)


def _params(v):
    return [float(x) for x in str(v).split()] if isinstance(v, str) and v.strip() else None


def specs():
    S = []
    for src in ("sweep", "refined"):
        df = pd.read_csv(RES / f"AE443_EngineOutSteered_{src}.csv")
        for i, r in df.iterrows():
            turn = r.kind == "turn"
            p = None if turn else _params(r.params)
            if not turn and p is None:          # no stored program: nothing to re-fly (no orbit before)
                continue
            S.append(dict(src=src, row=i, case=r.case, inc=float(r.inc_deg), c3=float(r.c3), kick=float(r.kick_deg),
                          t_fail=float(r.t_fail), kind=None if turn else r.kind, params=p, qa_max=_qa(r.qa_max),
                          alpha_max=float(r.alpha_max), chill=CHILL_MS, margin_old_ms=float(r.margin_after_TMI_ms)))
    daily = pd.read_csv(RES / "AE443_LaunchPeriod_daily.csv").set_index("date")
    inc = {"Apr 6": float(daily.loc["2033-04-06", "inc_deg"]), "Apr 28": float(daily.loc["2033-04-28", "inc_deg"]),
           "C3 11": float(daily.loc["2033-04-06", "inc_deg"])}
    old = pd.read_csv(RES / "AE443_EngineOut_sweep.csv")
    c3s = pd.read_csv(RES / "AE443_EngineOutSteered_sweep.csv").groupby("case").c3.first().to_dict()
    for i, r in old.iterrows():
        S.append(dict(src="held", row=i, case=r.case, inc=inc[r.case], c3=float(c3s[r.case]), kick=float(r.kick_deg),
                      t_fail=float(r.t_fail_s), kind=None, params=None, qa_max=None, alpha_max=0.0, chill=CHILL_MS,
                      policy=r.policy, margin_old_ms=float(r.margin_after_TMI_ms) if r.orbit else np.nan))
    gap = pd.read_csv(RES / "AE443_EngineOutSteered_gapruns.csv")
    gap = gap[gap.t_detect.fillna(0).eq(0) & gap.alpha_rate.fillna(0).eq(0)]
    for i, r in gap.iterrows():
        turn = r.kind in ("turn", "nominal")
        p = None if turn else _params(r.params)
        if not turn and p is None:
            continue
        S.append(dict(src="gap", row=i, case=r.case, inc=float(r.inc_deg), c3=float(r.c3), kick=float(r.kick_deg),
                      t_fail=float(r.t_fail), kind=None if turn else r.kind, params=p, qa_max=_qa(r.qa_max),
                      alpha_max=float(r.alpha_max) if np.isfinite(r.alpha_max) else 0.0, chill=CHILL_MS,
                      job=r.job, margin_old_ms=float(r.margin_after_TMI_ms)))
    kick6 = float(old[(old.case == "Apr 6") & (old.policy == "nominal")].kick_deg.iloc[0])
    days = daily[daily.in_period]
    for d, r in days.iterrows():
        S.append(dict(src="day", row=d, case=d, inc=float(r.inc_deg), c3=float(r.C3_km2s2), kick=kick6,
                      t_fail=float("inf"), kind=None, params=None, qa_max=None, alpha_max=0.0, chill=CHILL_MS,
                      margin_old_ms=float(r.margin_beyond_TMI_ms)))
    return S


def refly(S, workers):
    with mp.Pool(workers, init, (True,)) as p:
        eff = p.map(job, S, chunksize=4)
    day = [dict(s, chill=0.0) for s in S if s["src"] == "day"]
    with mp.Pool(workers, init, (False,)) as p:
        base = p.map(job, day, chunksize=2)
    return pd.DataFrame(eff), pd.DataFrame(base)


# ------------------------------------------------------------------------------------------------- tables
def new_csv(src_csv, runs, src):
    """Copy of a stored run CSV with margin_after_TMI_ms replaced by the re-flown no-reserve margin."""
    df = pd.read_csv(src_csv)
    r = runs[runs.src == src].set_index("row")
    df["orbit"] = False
    df.loc[r.index, "orbit"] = r.orbit.values
    df["margin_after_TMI_ms"] = np.nan
    df.loc[r.index, "margin_after_TMI_ms"] = r.margin_new_ms.values
    if "max_alpha_new_deg" in r:
        df.loc[r.index, "max_alpha_deg"] = r.max_alpha_new_deg.values
        df.loc[r.index, "max_qalpha_kPa_deg"] = r.max_qa_new.values
    return df


def build(runs, base):
    tmp = RES / "_noreserve_tmp"
    tmp.mkdir(exist_ok=True)
    for src in ("sweep", "refined"):
        new_csv(RES / f"AE443_EngineOutSteered_{src}.csv", runs, src).to_csv(tmp / f"{src}.csv", index=False)
    new_csv(RES / "AE443_EngineOutSteered_gapruns.csv", runs, "gap").to_csv(tmp / "gap.csv", index=False)
    SW, RF, RAW = eot.load_runs(tmp / "sweep.csv", tmp / "refined.csv")
    GAP = eot.load_gapruns(tmp / "gap.csv")
    GAP = GAP[(GAP.t_detect == 0) & (GAP.alpha_rate == 0)]       # only these were re-flown
    for f in tmp.iterdir():
        f.unlink()
    tmp.rmdir()

    held = runs[runs.src == "held"]
    hm = lambda c, tf, pol: float(held[(held.case == c) & (held.t_fail == tf) & (held.policy == pol)].margin_new_ms.iloc[0])
    cases = ["Apr 6", "Apr 28", "C3 11"]
    T = eot.T_FAILS
    NOM = {c: hm(c, float("inf"), "nominal") for c in cases}
    T_BO = float(held[(held.case == "Apr 6") & (held.policy == "nominal")].t_bo_new_s.iloc[0])
    series = lambda c, s: np.array([eot.best(RAW, c, tf, *s).margin for tf in T])
    held_s = lambda c, pol: np.array([hm(c, tf, pol) for tf in T])
    POL = {"steered headline": (eot.set_lab(eot.HEADLINE), lambda c: series(c, eot.HEADLINE)),
           "steered tightest": (eot.set_lab(eot.LOW), lambda c: series(c, eot.LOW)),
           "steered loosest": (eot.set_lab(eot.HIGH), lambda c: series(c, eot.HIGH)),
           "kick held (AE443_EngineOut)": ("gravity turn, nominal kick", lambda c: held_s(c, "kick held"))}
    SURV = eot.survivability({p: (s, {c: fn(c) for c in cases}) for p, (s, fn) in POL.items()}, NOM, CRIT, T_BO)

    # daily, as AE443_EngineOutSteered §7
    GZ = GAP
    NOM_G = dict(NOM)
    NOM_G["May 16"] = float(GZ[GZ.job == "nominal"].margin.iloc[0])
    INC = {"Apr 6": float(runs[(runs.src == "held") & (runs.case == "Apr 6")].inc.iloc[0]),
           "May 16": float(runs[(runs.src == "gap") & (runs.case == "May 16")].inc.iloc[0])}
    LOSS = eot.engine_out_loss(RAW, NOM_G, cases=cases)
    LOSS.loc["May 16"] = [NOM_G["May 16"] - eot.best(GZ, "May 16", tf, *eot.HEADLINE).margin for tf in T]
    T_DENSE = sorted(set(GZ[(GZ.case == "Apr 6") & (GZ.job != "nominal")].t_fail) - set(T))
    T_ALL = sorted(set(T) | set(T_DENSE))
    L6 = np.array([LOSS.loc["Apr 6", tf] if tf in T else NOM_G["Apr 6"] - eot.best(GZ, "Apr 6", tf, *eot.HEADLINE).margin
                   for tf in T_ALL])
    DELTA = np.interp(T_ALL, T + [T_BO], list(LOSS.loc["May 16"] - LOSS.loc["Apr 6"]) + [0.0])
    loss_held = pd.DataFrame([NOM[c] - held_s(c, "kick held") for c in cases]).mean().to_numpy()
    day_e = runs[runs.src == "day"].set_index("row")
    day_b = base.set_index("row")
    shift = (day_b.margin_new_ms - day_e.margin_new_ms)
    daily = pd.read_csv(RES / "AE443_LaunchPeriod_daily.csv").set_index("date")
    DAYS = daily[daily.in_period]
    nom_old = DAYS.margin_beyond_TMI_ms.to_numpy(float)
    nom_day = nom_old - shift.reindex(DAYS.index).to_numpy(float)
    LOSS_DAY = eot.loss_by_inclination(DAYS.inc_deg, INC["Apr 6"], L6, INC["May 16"], L6 + DELTA)
    T_GRID = np.linspace(T[0], T_BO, 500)
    MAP = eot.margin_map(nom_day, T_ALL, LOSS_DAY, T_BO, T_GRID)
    DS = pd.concat([
        eot.survivability({"steered": (eot.set_lab(eot.HEADLINE), {d: m - l for d, m, l in zip(DAYS.index, nom_day, LOSS_DAY)})},
                          dict(zip(DAYS.index, nom_day)), CRIT, T_BO, t_fails=T_ALL),
        eot.survivability({"held": ("gravity turn, nominal kick", {d: m - loss_held for d, m in zip(DAYS.index, nom_day)})},
                          dict(zip(DAYS.index, nom_day)), CRIT, T_BO)], ignore_index=True)
    OUT = DAYS[["inc_deg", "C3_km2s2"]].copy()
    OUT["nominal_margin_after_TMI_reserve_basis_ms"] = nom_old.round(1)
    OUT["effects_shift_ms"] = shift.reindex(DAYS.index).round(2)
    OUT["nominal_margin_after_TMI_ms"] = nom_day.round(1)
    OUT["nominal_margin_beyond_allowance_ms"] = (nom_day - ALLOW).round(1)
    for j, tf in enumerate(T_ALL):
        OUT[f"steered_margin_after_TMI_tf{tf:.0f}_ms"] = (nom_day - LOSS_DAY[:, j]).round(1)
    for (pol, crit), grp in DS.groupby(["policy", "criterion"], sort=False):
        grp = grp.set_index("case")
        OUT[f"{pol}_{TAG[crit]}_latest_fatal_cons_s"] = grp.latest_fatal_conservative_s
        OUT[f"{pol}_{TAG[crit]}_latest_fatal_est_s"] = grp.latest_fatal_estimate_s.round(1)
    return dict(RAW=RAW, NOM=NOM, T_BO=T_BO, series=series, held_s=held_s, SURV=SURV, OUT=OUT, MAP=MAP,
                T_GRID=T_GRID, T_ALL=T_ALL, DAYS=DAYS, DS=DS, cases=cases, LOSS=LOSS)


# ------------------------------------------------------------------------------------------------- figures
def figures(B):
    import matplotlib as mpl
    mpl.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.dates as mdates
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    mpl.rcParams.update({"figure.dpi": 100, "savefig.dpi": 200, "savefig.bbox": "tight", "font.size": 11,
                         "axes.titlesize": 13, "axes.titleweight": "bold", "axes.titlelocation": "left",
                         "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#6b7280",
                         "axes.grid": True, "grid.color": "#e5e7eb", "grid.linewidth": 0.6, "legend.fontsize": 9})
    C = dict(ink="#1f2937", muted="#9ca3af", light="#e5e7eb", primary="#1d4ed8", secondary="#64748b",
             limit="#dc2626", baseline="#f5b700")
    T, cases, series, held_s = eot.T_FAILS, B["cases"], B["series"], B["held_s"]
    fin = np.concatenate([series(c, s) for c in cases for s in (eot.LOW, eot.HIGH)]
                         + [held_s(c, p) for c in cases for p in ("kick held", "kick w/ foreknowledge")])
    fin = fin[np.isfinite(fin)]
    y_lo = np.floor(min(fin.min(), 0) / 100) * 100 - 150
    y_hi = max(B["NOM"].values()) + 60
    y_no = y_lo + 25
    fig, axs = plt.subplots(1, 3, figsize=(14, 5), sharey=True, constrained_layout=True)
    for ax, c in zip(axs, cases):
        lo, hi, hl = series(c, eot.LOW), series(c, eot.HIGH), series(c, eot.HEADLINE)
        ax.axhspan(y_lo, y_lo + 50, color=C["light"], alpha=0.7, lw=0)
        for yv, lab in ((0, "0"), (ALLOW, f"{ALLOW:.0f} m/s allowance")):
            ax.axhline(yv, color=C["limit"] if yv == 0 else C["muted"], lw=0.9, ls="--" if yv == 0 else "-", zorder=1)
            ax.text(2, yv + 8, lab, fontsize=8, color=C["limit"] if yv == 0 else C["secondary"])
        ax.fill_between(T, np.where(np.isfinite(lo), lo, y_no), np.where(np.isfinite(hi), hi, y_no),
                        color=C["primary"], alpha=0.15, lw=0,
                        label=f"steered, {eot.set_lab(eot.LOW)} → {eot.set_lab(eot.HIGH)}")
        for y, sty in ((hl, dict(color=C["primary"], marker="o", lw=2, label=f"steered, {eot.set_lab(eot.HEADLINE)}")),
                       (held_s(c, "kick held"), dict(color=C["secondary"], marker="s", ls="--", lw=1.3, mfc="white",
                                                     label="kick held")),
                       (held_s(c, "kick w/ foreknowledge"), dict(color=C["secondary"], marker="^", ls=":", lw=1.3,
                                                                 mfc="white", label="kick w/ foreknowledge"))):
            ax.plot(T, y, **sty)
            bad = ~np.isfinite(y)
            ax.plot(np.array(T)[bad], np.full(bad.sum(), y_no), "x", color=sty["color"], ms=8, mew=2)
        ax.plot(B["T_BO"], B["NOM"][c], "*", color=C["baseline"], mec=C["ink"], ms=14, label="nominal (MECO)")
        ax.set(title=c, xlim=(0, B["T_BO"] + 8), ylim=(y_lo, y_hi), xlabel="engine-out time [s after liftoff]")
        ax.text(B["T_BO"], y_no, "no orbit ", va="center", ha="right", fontsize=8, color=C["secondary"])
    axs[0].set_ylabel("margin after TMI [m/s]")
    fig.suptitle("Margin after one stage-1 engine-out: no reserve, propellant effects booked on the vehicle",
                 x=0.01, ha="left", fontsize=13, fontweight="bold")
    h, l = axs[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", bbox_to_anchor=(0.5, -0.1), ncol=5, frameon=False)
    fig.savefig(FIG1)
    plt.close(fig)

    DAYS, MAP, T_GRID, DS, T_BO = B["DAYS"], B["MAP"], B["T_GRID"], B["DS"], B["T_BO"]
    dates = pd.to_datetime(DAYS.index)
    ST = dict(critical="#d03b3b", warning="#fab219", good="#0ca30c")
    LEV = [-1e5, 0.0, ALLOW, 1e5]
    BANDS = [("critical", "no TMI: engine-out is fatal"),
             ("warning", f"TMI, but uses the {ALLOW:.0f} m/s allowance"),
             ("good", "allowance kept")]
    X, Y = np.meshgrid(mdates.date2num(dates), T_GRID, indexing="ij")
    fig, ax = plt.subplots(figsize=(12, 6.4), constrained_layout=True)
    ax.grid(False)
    ax.contourf(X, Y, MAP, levels=LEV, colors=[ST[k] for k, _ in BANDS], alpha=0.6)
    cs = ax.contour(X, Y, MAP, levels=LEV[1:-1], colors=C["ink"], linewidths=1.1)
    ax.clabel(cs, fmt={LEV[1]: "0", LEV[2]: f"{ALLOW:.0f} m/s"}, fontsize=8)
    held_tmi = DS[(DS.policy == "held") & (DS.criterion == "after TMI")].latest_fatal_conservative_s.to_numpy()
    ax.plot(dates, held_tmi, color=C["ink"], ls="--", lw=1.6)
    ax.fill_between([dates[0], dates[-1]], 0, T[0], facecolor="white", edgecolor=C["muted"], hatch="///", lw=0)
    ax.text(dates[len(dates) // 2], T[0] / 2, f"not simulated (before T+{T[0]:.0f} s)", ha="center", va="center",
            fontsize=8, color=C["secondary"], bbox=dict(fc="white", ec="none", pad=1))
    for d0, ts in (("2033-04-06", B["T_ALL"]), ("2033-04-28", T), ("2033-05-16", T)):
        ax.scatter([pd.Timestamp(d0)] * len(ts), ts, marker="o", s=22, facecolor="white", edgecolor=C["ink"],
                   zorder=5, clip_on=False)
    ax.set_xlim(dates[0], dates[-1]); ax.set_ylim(0, T_BO)
    ax.xaxis.set_major_locator(mdates.WeekdayLocator(byweekday=mdates.WE))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
    ax.set_xlabel("Launch date (2033)"); ax.set_ylabel("Engine-out time [s after liftoff]")
    ax.set_title(f"Margin after one stage-1 engine-out, steered ({eot.set_lab(eot.HEADLINE)}), every day — no reserve, "
                 "propellant effects booked", fontsize=12)
    handles = [Patch(facecolor=ST[k], alpha=0.6, label=lab) for k, lab in BANDS] + [
        Line2D([], [], color=C["ink"], ls="--", lw=1.6,
               label="held gravity turn: TMI possible above this line (conservative bracket edge)"),
        Line2D([], [], marker="o", ls="none", mfc="white", mec=C["ink"],
               label="simulated (Apr 6, Apr 28, May 16); other days interpolated in inclination")]
    fig.legend(handles=handles, loc="outside lower center", ncol=3, frameon=False, fontsize=9)
    fig.savefig(FIG2)
    plt.close(fig)


# ------------------------------------------------------------------------------------------------- workbook
def workbook(B, runs, base, t_run):
    from openpyxl import Workbook
    from openpyxl.drawing.image import Image
    from openpyxl.formatting.rule import CellIsRule
    from openpyxl.styles import PatternFill
    from engine_out_workbook import df_sheet, f_bold, f_data, f_form, f_norm, header, put, title, wrap

    wb = Workbook()
    ws = wb.active; ws.title = "README"
    title(ws, "AE443 Kairos — stage-1 engine-out, no-reserve basis (2026-12-10)")
    d = runs.dropna(subset=["margin_old_ms", "margin_new_ms"])
    d = d[d.src != "day"]
    dlt = d.margin_old_ms - d.margin_new_ms
    shift = base.set_index("row").margin_new_ms - runs[runs.src == "day"].set_index("row").margin_new_ms
    lines = [
        ("Generated by", f"scripts/engine_out_noreserve.py ({t_run:.0f} s). Do not hand-edit; re-run the script. The "
                         "reserve-basis workbook results/AE443_EngineOut_summary.xlsx is unchanged, for comparison."),
        ("Basis", f"Adi 2026-12-10: 250 m/s reserve removed; propellant effects booked on the vehicle "
                  f"(kairos.prop_effects defaults: S1 / S2 pressurant gas left in the tanks, {CHILL_MS:.1f} m/s chilldown); "
                  f"{ALLOW:.0f} m/s allowance kept (mandatory). Margins are after TMI / beyond the allowance."),
        ("Method", "Every stored engine-out run re-flown on the effects vehicle with its stored pitch program and kick "
                   "(not re-optimised, so slightly conservative). Held / foreknowledge / nominal from AE443_EngineOut "
                   "(instant kick). Daily table: the notebook's inclination interpolation of the loss, with each day's "
                   "nominal margin shifted by its own re-flown effect."),
        ("Effect size", f"Margin after TMI lower by {dlt.min():.1f} to {dlt.max():.1f} m/s (median {dlt.median():.1f}) "
                        f"over {len(d)} re-flown engine-out runs; nominal, per day: {shift.min():.1f} to "
                        f"{shift.max():.1f} m/s (chilldown included)."),
        ("Criteria", f"Fatal = no orbit, or margin after TMI below 0 / below the {ALLOW:.0f} m/s allowance. Latest fatal "
                     "time rules as AE443_EngineOutSteered (conservative = first simulated time from which all later "
                     "survive; estimate = linear across the bracket)."),
        ("Dispersions", "Not included. With no reserve, dispersions (3σ ≈ 263 m/s, re-optimised MC, assumed basis) "
                        "come out of the margin beyond the allowance; an engine-out flight is not also held to a 3σ "
                        "dispersion here."),
        ("Limits", "As the reserve-basis workbook: instant kick, no engine-out trim in the EOM, programs optimised "
                   "knowing t_f, failures T+10–120 s only, stage 1 only. Propellant-effect inputs open with propulsion "
                   "(collapse factors 1.0 per team 2026-12-10, the optimistic limit; Isp incl. tap-off; loaded O/F)."),
    ]
    r = 3
    for k, v in lines:
        ws.cell(r, 1, k).font = f_bold; c = ws.cell(r, 2, v); c.font = f_norm; c.alignment = wrap
        ws.row_dimensions[r].height = max(15, 15 * (len(v) // 110 + 1)); r += 1
    ws.column_dimensions["A"].width = 18; ws.column_dimensions["B"].width = 120

    wh = wb.create_sheet("Headline")
    title(wh, f"Margin after engine-out [m/s], no reserve — steered ({eot.set_lab(eot.HEADLINE)}) vs held",
          "Blue = re-flown data; black = formulas (beyond allowance = after TMI − allowance in B1). Reserve-basis "
          "columns = the old 2026-12-05 runs, for comparison.")
    put(wh, 1, 1, "allowance [m/s]", f_bold); put(wh, 1, 2, ALLOW, f_data, "0")
    cols = ["case", "engine out [T+ s]", "steered: after TMI", "steered: beyond allowance", "program",
            "held: after TMI", "held: beyond allowance", "foreknowledge: after TMI",
            "old steered after TMI (reserve basis)", "change [m/s]"]
    header(wh, 3, cols, [9, 12, 12, 13, 10, 12, 13, 14, 16, 10])
    held = runs[runs.src == "held"]
    old_steer = eot.load_runs(RES / "AE443_EngineOutSteered_sweep.csv", RES / "AE443_EngineOutSteered_refined.csv")[2]
    r = 4
    for c in B["cases"]:
        for tf in eot.T_FAILS + ["nominal"]:
            put(wh, r, 1, c, f_norm); put(wh, r, 2, tf if tf != "nominal" else "none (nominal)", f_norm)
            if tf == "nominal":
                put(wh, r, 3, B["NOM"][c], f_data, "+0;-0;0")
                put(wh, r, 6, B["NOM"][c], f_data, "+0;-0;0")
            else:
                b, ob = eot.best(B["RAW"], c, tf, eot.HEADLINE[0], eot.HEADLINE[1]), eot.best(old_steer, c, tf, *eot.HEADLINE)
                put(wh, r, 3, b.margin if b.orbit else "no orbit", f_data, "+0;-0;0"); put(wh, r, 5, b.kind, f_data)
                for col, pol in ((6, "kick held"), (8, "kick w/ foreknowledge")):
                    m = held[(held.case == c) & (held.t_fail == tf) & (held.policy == pol)].margin_new_ms.iloc[0]
                    put(wh, r, col, m if np.isfinite(m) else "no orbit", f_data, "+0;-0;0")
                put(wh, r, 9, ob.margin if ob.orbit else "no orbit", f_data, "+0;-0;0")
                put(wh, r, 10, f'=IF(AND(ISNUMBER(C{r}),ISNUMBER(I{r})),C{r}-I{r},"-")', f_form, "+0.0;-0.0")
            for src, dst in (("C", 4), ("F", 7)):
                put(wh, r, dst, f'=IF(ISNUMBER({src}{r}),{src}{r}-$B$1,"no orbit")', f_form, "+0;-0;0")
            r += 1
    wh.freeze_panes = "C4"

    old_surv = pd.read_csv(RES / "AE443_EngineOut_survivability.csv")
    S = B["SURV"].copy()
    df_sheet(wb, "Survivability", S.round(4),
             "Latest fatal engine-out time [s after liftoff], no reserve. Criteria: after TMI ≥ 0; beyond the "
             f"{ALLOW:.0f} m/s allowance ≥ 0.")
    df_sheet(wb, "Survivability_old", old_surv,
             "Reserve-basis survivability (2026-12-05 runs; criteria after TMI / beyond 250 reserve / beyond reserve + "
             "allowance), for comparison.")
    O = B["OUT"].reset_index()
    df_sheet(wb, "Daily", O, "Every day of the period, no reserve: nominal margin (old, shift, new), steered margin "
                             "after TMI per engine-out time, latest fatal times. Figure: Figures tab.")
    wd = wb["Daily"]
    mcols = [i + 1 for i, c in enumerate(O.columns) if c.startswith("steered_margin_after_TMI")]
    from openpyxl.utils import get_column_letter as L
    rng = f"{L(mcols[0])}4:{L(mcols[-1])}{3 + len(O)}"
    for rule in (CellIsRule(operator="lessThan", formula=["0"], fill=PatternFill("solid", fgColor="F1A7A7")),
                 CellIsRule(operator="lessThan", formula=[str(ALLOW)], fill=PatternFill("solid", fgColor="FCDFA0")),
                 CellIsRule(operator="greaterThanOrEqual", formula=[str(ALLOW)], fill=PatternFill("solid", fgColor="B6E3B6"))):
        wd.conditional_formatting.add(rng, rule)
    keep = ["src", "case", "t_fail", "kind", "qa_max", "alpha_max", "policy", "job", "kick", "params", "orbit",
            "margin_old_ms", "margin_new_ms", "t_bo_new_s"]
    R = runs[[k for k in keep if k in runs]].copy()
    R["params"] = R.params.map(lambda p: "" if p is None or (isinstance(p, float) and np.isnan(p)) else " ".join(f"{x:g}" for x in p))
    R["delta_ms"] = R.margin_old_ms - R.margin_new_ms
    df_sheet(wb, "Runs", R, "Every re-flown run: stored (reserve-basis) margin after TMI, re-flown no-reserve "
                            "margin, difference. src: sweep / refined (steered), held (AE443_EngineOut), gap (gap runs), "
                            "day (nominal per launch day, effects vehicle).")
    wf = wb.create_sheet("Figures")
    title(wf, "Figures (scripts/engine_out_noreserve.py)")
    row = 3
    for f in (FIG1, FIG2):
        img = Image(str(f)); s = 900 / img.width; img.width, img.height = 900, int(img.height * s)
        wf.add_image(img, f"A{row}"); row += int(img.height / 20) + 3
    wb.save(OUT_XLSX)
    R.to_csv(OUT_RUNS, index=False)


def main():
    t0 = time.time()
    workers = int(os.environ.get("KAIROS_WORKERS", 6))
    S = specs()
    print(f"re-flying {len(S)} runs on the effects vehicle (+{sum(s['src'] == 'day' for s in S)} base days), "
          f"{workers} workers; chilldown {CHILL_MS:.2f} m/s", flush=True)
    runs, base = refly(S, workers)
    print(f"re-flown in {time.time() - t0:.0f} s", flush=True)
    B = build(runs, base)
    B["SURV"].round(4).to_csv(OUT_SURV, index=False)
    B["OUT"].to_csv(OUT_DAILY)
    figures(B)
    workbook(B, runs, base, time.time() - t0)
    print(f"wrote {OUT_RUNS.name}, {OUT_SURV.name}, {OUT_DAILY.name}, {OUT_XLSX.name}, {FIG1.name}, {FIG2.name} "
          f"({time.time() - t0:.0f} s)")
    S_ = B["SURV"].set_index(["case", "criterion", "policy"])
    for c in B["cases"]:
        print(f"{c}: nominal {B['NOM'][c]:+.0f} / {B['NOM'][c] - ALLOW:+.0f}")
        for crit in CRIT:
            h, o = S_.loc[(c, crit, "steered headline")], S_.loc[(c, crit, "kick held (AE443_EngineOut)")]
            est = "" if not np.isfinite(h.latest_fatal_estimate_s) else f", est. T+{h.latest_fatal_estimate_s:.0f}"
            print(f"  {crit:17s}: steered fatal before T+{h.latest_fatal_conservative_s:.0f} s{est}; held bracket "
                  f"T+{o.bracket_lo_s:.0f}–{o.bracket_hi_s:.0f} s")
    O = B["OUT"]
    for pol in ("steered", "held"):
        for crit, tag in TAG.items():
            e = O[f"{pol}_{tag}_latest_fatal_est_s"]; cns = O[f"{pol}_{tag}_latest_fatal_cons_s"]
            rng = f"est. T+{e.min():.0f} to T+{e.max():.0f} s" if e.notna().any() else "no estimate"
            print(f"  daily {pol:7s} {crit:17s}: conservative T+{cns.min():.0f} to T+{cns.max():.0f} s; {rng}")


if __name__ == "__main__":
    main()
