"""Tables from the steered engine-out runs (scripts/engine_out_steer_run.py): merge of the sweep and refined CSVs, envelope over limit settings, survivability (latest fatal failure time). Shared by notebooks/AE443_EngineOutSteered and scripts/engine_out_workbook.py so both report the same numbers. Margins in m/s, times in s after liftoff."""
import numpy as np
import pandas as pd

PROGRAMS = ("knots", "lintan", "rate")
T_FAILS = [10.0, 20.0, 40.0, 60.0, 90.0, 120.0]
QA_SET, AM_SET = ("200", "300", "400", "none"), (10.0, 20.0, 30.0)
HEADLINE, LOW, HIGH = ("300", 20.0), ("200", 10.0), ("none", 30.0)   # headline q·α 200 -> 300 on 2026-12-10 (Adi):
# inside structures' provisional 550 (440 with their gust factor) and the 5.8 deg gimbal limit (q·α 400 needed 6.0-6.3 deg)
QA_RANK = {"200": 0, "300": 1, "400": 2, "none": 3}
KEY = ["case", "t_fail", "kind", "qa", "am"]


def qa_lab(q):
    """CSV q·alpha value -> label: "200", "400", "none" (no limit); the gravity-turn rows' 0.0 -> "0"."""
    s = str(q).strip().lower()
    return "none" if s in ("none", "nan", "") else f"{float(s):.0f}"


def set_lab(s):
    return ("no qα limit" if s[0] == "none" else f"qα≤{s[0]}") + f", α≤{s[1]:.0f}°"


def tidy(df, source):
    """One row per run with short column names; margin NaN where no orbit."""
    d = pd.DataFrame(dict(case=df.case, t_fail=df.t_fail.astype(float), kind=df.kind, qa=df.qa_max.map(qa_lab),
                          am=df.alpha_max.astype(float), orbit=df.orbit.astype(str).str.lower().eq("true"),
                          margin=df.margin_after_TMI_ms.astype(float), params=df.params.fillna("").astype(str),
                          max_alpha=df.max_alpha_deg, max_qa=df.max_qalpha_kPa_deg, s2_ign_km=df.s2_ign_h_m / 1e3,
                          maxq_kPa=df.maxq_Pa / 1e3, t_maxq=df.t_maxq_s, t_bo=df.t_bo_s, meco_h_km=df.meco_h_m / 1e3,
                          meco_vi=df.meco_vi_ms, s2_burn=df.s2_burn_s, pitch_seco=df.pitch_seco_deg, c3=df.c3,
                          source=source))
    d.loc[~d.orbit, "margin"] = np.nan
    return d


def load_runs(sweep_csv, refined_csv):
    """(SW, RF, RAW): tidy sweep and refined runs, and RAW = the better of the two per setting (KEY)."""
    SW, RF = tidy(pd.read_csv(sweep_csv), "sweep"), tidy(pd.read_csv(refined_csv), "refined")
    ALL = pd.concat([SW, RF], ignore_index=True)
    ALL["rank"] = ALL.margin.fillna(-np.inf)
    RAW = ALL.sort_values("rank", ascending=False).drop_duplicates(KEY).sort_values(KEY).reset_index(drop=True)
    return SW, RF, RAW


def best(RAW, case, tf, qa, am, kinds=PROGRAMS + ("turn",)):
    """Envelope row for a setting: the best over every program row whose q·alpha limit and alpha cap are no looser (a trajectory feasible under a tight limit is feasible under a looser one), and the gravity turn (alpha = 0). None if there is no candidate."""
    d = RAW[(RAW.case == case) & (RAW.t_fail == tf) & RAW.kind.isin(kinds)]
    steer = d[(d.kind != "turn") & (d.qa.map(QA_RANK) <= QA_RANK[qa]) & (d.am <= am)]
    d = pd.concat([steer, d[d.kind == "turn"]])
    return d.loc[d["rank"].idxmax()] if len(d) else None


def latest_fatal(t_fails, margins, t_bo_nom, m_nom, thr):
    """Latest fatal engine-out time for one margin-vs-failure-time series."""
    t_fails = list(t_fails)
    ts, ms = np.array(t_fails + [t_bo_nom]), np.append(np.asarray(margins, float), m_nom)
    ok = np.nan_to_num(ms, nan=-np.inf) >= thr
    if ok.all():
        return dict(cons=t_fails[0], est=np.nan, lo=0.0, hi=t_fails[0], nonmono=False,
                    note=f"survives at every simulated time; before T+{t_fails[0]:.0f} s not simulated")
    j = int(np.flatnonzero(~ok).max())
    if j == len(ts) - 1:
        return dict(cons=t_bo_nom, est=t_bo_nom, lo=t_bo_nom, hi=t_bo_nom, nonmono=False,
                    note="nominal fails the criterion")
    lo, hi = ts[j], ts[j + 1]
    est = lo + (thr - ms[j]) / (ms[j + 1] - ms[j]) * (hi - lo) if np.isfinite(ms[j]) else np.nan
    notes = ([f"T+{t_fails[-1]:.0f} s to MECO assumed monotonic"] if j == len(t_fails) - 1 else []) + \
            ([] if np.isfinite(ms[j]) else ["no orbit at the lower bracket: no interpolation"])
    return dict(cons=float(hi), est=float(est), lo=float(lo), hi=float(hi), nonmono=bool(ok[:j].any()),
                note="; ".join(notes))


def engine_out_loss(RAW, nominal, setting=HEADLINE, cases=None, t_fails=T_FAILS):
    """Margin lost to the engine-out [m/s] = nominal margin after TMI − steered margin (envelope at setting), per case (rows) and failure time (columns). NaN = no orbit. nominal: {case: nominal margin after TMI}."""
    cases = list(nominal) if cases is None else cases
    return pd.DataFrame([[nominal[c] - best(RAW, c, tf, *setting).margin for tf in t_fails] for c in cases],
                        index=cases, columns=list(t_fails))


def load_gapruns(csv):
    """Tidy rows of results/AE443_EngineOutSteered_gapruns.csv (scripts/engine_out_steer_run.py --overnight), plus job, inc_deg, t_detect [s], alpha_rate [deg/s] (0 = none) and rank, so best() works on a (t_detect, alpha_rate) subset."""
    df = pd.read_csv(csv)
    d = tidy(df, "gapruns")
    d["job"], d["inc_deg"] = df.job, df.inc_deg
    d["t_detect"], d["alpha_rate"] = df.t_detect.fillna(0.0), df.alpha_rate.fillna(0.0)
    d["rank"] = d.margin.fillna(-np.inf)
    return d


def loss_by_inclination(inc_days, inc_a, loss_a, inc_b, loss_b):
    """Engine-out loss per day [m/s] (shape days x failure times), linear in parking inclination [deg] between two simulated days a and b (loss rows at the same failure times); linear extrapolation outside [inc_b, inc_a]."""
    w = (inc_a - np.asarray(inc_days, float)) / (inc_a - inc_b)
    la, lb = np.asarray(loss_a, float), np.asarray(loss_b, float)
    return la[None, :] + w[:, None] * (lb - la)[None, :]


def margin_map(nominal_by_day, t_fails, loss, t_bo_nom, t_grid):
    """Margin after TMI [m/s] on a (day x failure time) grid: margin = nominal margin of the day − loss(t_f). loss: losses at t_fails (finite), one row for every day (day-independent) or one row per day (shape days x t_fails); interpolated linearly in t_f, with loss = 0 at the nominal MECO t_bo_nom (a failure at burnout costs nothing). NaN outside [t_fails[0], t_bo_nom] (failures before the first simulated time are not simulated)."""
    loss = np.asarray(loss, float)
    if not np.isfinite(loss).all():
        raise ValueError("loss must be finite at every failure time (no-orbit points cannot be interpolated)")
    nom = np.asarray(nominal_by_day, float)
    L2 = np.broadcast_to(loss, (len(nom), loss.shape[-1]))
    ts, t_grid = np.append(np.asarray(t_fails, float), t_bo_nom), np.asarray(t_grid, float)
    inside = (t_grid >= ts[0]) & (t_grid <= t_bo_nom)
    lg = np.array([np.where(inside, np.interp(t_grid, ts, np.append(l, 0.0)), np.nan) for l in L2])
    return nom[:, None] - lg


def survivability(series, nominal, criteria, t_bo_nom, t_fails=T_FAILS):
    """DataFrame of latest fatal times. series: {policy: (setting label, {case: margins at t_fails})}; nominal: {case: nominal margin after TMI}; criteria: {name: threshold [m/s]}."""
    rows = []
    for c, m_nom in nominal.items():
        for crit, thr in criteria.items():
            for pol, (setting, by_case) in series.items():
                r = latest_fatal(t_fails, by_case[c], t_bo_nom, m_nom, thr)
                rows.append(dict(case=c, criterion=crit, threshold_ms=thr, policy=pol, setting=setting,
                                 latest_fatal_conservative_s=r["cons"], latest_fatal_estimate_s=r["est"],
                                 bracket_lo_s=r["lo"], bracket_hi_s=r["hi"],
                                 fatal_fraction_conservative=r["cons"] / t_bo_nom,
                                 fatal_fraction_estimate=r["est"] / t_bo_nom,
                                 non_monotonic=r["nonmono"], t_burn_nominal_s=t_bo_nom, note=r["note"]))
    return pd.DataFrame(rows)
