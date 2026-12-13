"""Sunlight / Earth-shadow timeline, liftoff to separation, every day of the launch period (kairos.sunlight).

For each in-period day of results/AE443_LaunchPeriod_daily.csv, at the day's optimal launch time (launch_UTC):
  * parking plane at liftoff through the pad and the departure asymptote, built exactly as scripts/missed_pass.py
    (solve_case): pad at GAST + PAD_LON, PAD_LAT_GC; Lambert asymptote at liftoff, TOF held; ICRF -> true-of-date;
  * ascent: the nominal trajectory (results/AE443_Nominal_trajectory.csv, alt_km and downrange_deg vs t) laid along
    that plane from the pad (same profile every day, as LaunchPeriod's ASCENT_ARC_DEG);
  * coast: 250 km circular, two-body, from SECO-1 (launch_period.T_INS_S, u = u_pad + ASCENT_ARC_DEG);
  * TMI ignition for N = 0, 1, 2 revolutions late: t_tmi_s (impulsive point) from results/AE443_MissedPass.csv
    (optimal launch time) minus launch_period.TMI_LEAD_MIN; burn length and separation delay from the Apr 6 nominal
    events (results/AE443_Nominal_events.csv), same every day. Burn + separation flown on the circular orbit.
  * Sun from DE440s (kernel in notebooks/), ICRF rotated with the same true-of-date matrix.
  * Shadow: cylindrical (baseline) and conical umbra / penumbra (comparison). J2 sensitivity: same timeline with
    secular node and u rates (kairos.missed_pass.j2_rates), node anchored at liftoff.

Outputs: results/AE443_CoastSunlight_daily.csv (day x segment), results/AE443_CoastSunlight_summary.json,
results/figs/fig_coast_sunlight_{beta,fraction,timeline_apr06}.png.
Usage (repo root): python scripts/coast_sunlight.py
"""
import sys
import json
import datetime as dtm
import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from kairos import sunlight as sl  # noqa: E402
from kairos import missed_pass as mp  # noqa: E402
from kairos.constants import EARTH, J2  # noqa: E402
from kairos.ephemeris import ensure_kernel  # noqa: E402
from kairos.launch_period import T_INS_S, ASCENT_ARC_DEG, TMI_LEAD_MIN, H_PARK_KM  # noqa: E402
from kairos.pad import PAD_LAT_GC, PAD_LON  # noqa: E402
from kairos.transfer import TDB_MINUS_UTC  # noqa: E402

_spec = importlib.util.spec_from_file_location("missed_pass_script", ROOT / "scripts" / "missed_pass.py")
MPS = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(MPS)       # reuse LambertAsymptote, _icrf_to_tod_matrix, _gast_deg (no re-derivation)

RES = ROOT / "results"
FIGS = RES / "figs"
DAILY_CSV = RES / "AE443_LaunchPeriod_daily.csv"
MP_CSV = RES / "AE443_MissedPass.csv"
TRAJ_CSV = RES / "AE443_Nominal_trajectory.csv"
EVENTS_CSV = RES / "AE443_Nominal_events.csv"
PROP_XLSX = ROOT / "data" / "inputs" / "Kairos_Propulsion_HandCalcs_2026-12-07.xlsx"
OUT_CSV = RES / "AE443_CoastSunlight_daily.csv"
OUT_JSON = RES / "AE443_CoastSunlight_summary.json"

A_M = EARTH.r_m + H_PARK_KM * 1e3
DT_S = 1.0                   # sample step [s]; edges by linear interpolation of the smooth margin functions
N_CASES = (0, 1, 2)
SID_DEG_S = 360.98564736629 / 86400.0


def nominal_events():
    ev = pd.read_csv(EVENTS_CSV).set_index("event")
    t = ev.t_s.astype(float)
    return dict(t_seco=t["SECO-1 / parking-orbit insertion"], t_ign=t["TMI ignition"],
                burn_s=t["TMI cutoff (TECO)"] - t["TMI ignition"],
                sep_delay_s=t["spacecraft separation"] - t["TMI cutoff (TECO)"],
                t_jett=t["fairing jettison"], t_meco=t["MECO"])


def ascent_profile():
    """Nominal (Apr 6) profiles: ascent (t, alt [m], downrange [rad]) and TMI burn (tau from ignition, alt, dphi from
    ignition, v, gamma)."""
    tr = pd.read_csv(TRAJ_CSV)
    a = tr[tr.phase.isin(["stage 1", "stage 2 to parking orbit"])].sort_values("t_s")
    b = tr[tr.phase == "TMI burn"].sort_values("t_s")
    asc = (a.t_s.to_numpy(), a.alt_km.to_numpy() * 1e3, np.radians(a.downrange_deg.to_numpy()))
    tmi = dict(tau=b.t_s.to_numpy() - b.t_s.iloc[0], alt=b.alt_km.to_numpy() * 1e3,
               dphi=np.radians(b.downrange_deg.to_numpy() - b.downrange_deg.iloc[0]),
               v=b.v_inertial_ms.to_numpy(), gamma=np.radians(b.gamma_inertial_deg.to_numpy()))
    return asc, tmi


def fmt_utc(t):
    return t.strftime("%H:%M:%S")


def in_plane(nhat, what, r_m, u_rad):
    return r_m * (np.outer(nhat, np.cos(u_rad)) + np.outer(what, np.sin(u_rad)))


def shadow_set(t, r, r_sun):
    s_hat = sl.unit(r_sun)
    return dict(cyl=sl.intervals_below_zero(t, sl.cylindrical_margin_m(r, s_hat)),
                pen=sl.intervals_below_zero(t, sl.penumbra_margin(r, r_sun)),
                umb=sl.intervals_below_zero(t, sl.umbra_margin(r, r_sun)),
                nu=sl.visible_fraction(r, r_sun), t=t)


def day_positions(row, mp_rows, ev, prof, j2=False):
    """Vehicle positions [m] in the true-of-date inertial frame, liftoff -> separation, for one day.

    'base': liftoff -> last TMI ignition (ascent, then the circular coast that continues while TMI is not lit).
    'burn'[N]: TMI ignition N -> separation (nominal burn profile laid from the ignition point, then two-body
    hyperbola to separation). Also used by scripts/tracking_coverage.py."""
    t_l = dtm.datetime.fromisoformat(f"{row['date']}T{row['launch_UTC']}")
    M = MPS._icrf_to_tod_matrix(t_l)
    g0 = MPS._gast_deg(t_l)
    asym = MPS.LambertAsymptote(row["tof_d"])
    L = np.radians(g0 + PAD_LON)
    la = np.radians(PAD_LAT_GC)
    p_hat = np.array([np.cos(la) * np.cos(L), np.cos(la) * np.sin(L), np.sin(la)])
    s_asym = M @ asym.at(t_l)[0]
    i, raan0, u_pad = mp.plane_through(p_hat, s_asym)
    nhat, what, hhat = mp.orbit_basis(raan0, i)

    t_ign = {N: float(mp_rows.loc[N, "t_tmi_s"]) - TMI_LEAD_MIN * 60 for N in N_CASES}
    t_sep = {N: t_ign[N] + ev["burn_s"] + ev["sep_delay_s"] for N in N_CASES}
    t = np.arange(0.0, max(t_ign.values()) + DT_S, DT_S)

    (t_a, h_a, dr_a), tmi = prof
    asc = t <= T_INS_S
    r = np.empty((3, t.size))
    r[:, asc] = in_plane(nhat, what, EARTH.r_m + np.interp(t[asc], t_a, h_a), u_pad + np.interp(t[asc], t_a, dr_a))
    u_ins = u_pad + np.radians(ASCENT_ARC_DEG)
    jj = J2 if j2 else 0.0
    r[:, ~asc] = sl.circular_positions_m(raan0, i, A_M, u_ins, t[~asc] - T_INS_S, j2=jj, t_raan0_s=T_INS_S)

    if j2:
        raan_dot, u_dot = mp.j2_rates(A_M, i)
    else:
        raan_dot, u_dot = 0.0, np.sqrt(EARTH.mu / A_M**3)
    burn = {}
    for N in N_CASES:
        tb = np.arange(t_ign[N], t_sep[N] + DT_S, DT_S)
        tau = tb - t_ign[N]
        u_i = u_ins + u_dot * (t_ign[N] - T_INS_S)
        raan = raan0 + raan_dot * t_ign[N]
        nb, wb, _ = mp.orbit_basis(raan, i)
        rb = np.empty((3, tb.size))
        on = tau <= ev["burn_s"]
        rb[:, on] = in_plane(nb, wb, EARTH.r_m + np.interp(tau[on], tmi["tau"], tmi["alt"]),
                             u_i + np.interp(tau[on], tmi["tau"], tmi["dphi"]))
        r0, v0, g0_ = EARTH.r_m + tmi["alt"][-1], tmi["v"][-1], tmi["gamma"][-1]
        rk, dph = sl.planar_kepler(r0, v0 * np.sin(g0_), v0 * np.cos(g0_), tau[~on] - ev["burn_s"])
        rb[:, ~on] = in_plane(nb, wb, rk, u_i + tmi["dphi"][-1] + dph)
        burn[N] = dict(t=tb, r=rb, alt_sep_km=float((rk[-1] - EARTH.r_m) / 1e3) if rk.size else np.nan)
    return dict(t_l=t_l, M=M, g0=g0, p_hat=p_hat, i=i, raan0=raan0, hhat=hhat, t=t, r=r, t_ign=t_ign, t_sep=t_sep,
                burn=burn, raan_drift_N2_deg=float(np.degrees(raan_dot * t_ign[2])))


def day_timeline(row, mp_rows, ev, prof, kernel, j2=False):
    """Positions (day_positions), Sun and shadow intervals for one day."""
    P = day_positions(row, mp_rows, ev, prof, j2)
    t_l, M, t, r = P["t_l"], P["M"], P["t"], P["r"]
    jd0 = MPS.transfer.jd_utc(t_l)
    sun = lambda tt: M @ sl.sun_position_icrf_m(kernel, jd0 + np.asarray(tt) / 86400.0)   # noqa: E731
    base = shadow_set(t, r, sun(t))
    s_ins = sl.unit(sun(T_INS_S))
    burn = {}
    for N in N_CASES:
        tb, rb = P["burn"][N]["t"], P["burn"][N]["r"]
        burn[N] = shadow_set(tb, rb, sun(tb))
        burn[N]["alt_sep_km"] = P["burn"][N]["alt_sep_km"]
    return dict(t_l=t_l, i=P["i"], raan0=P["raan0"], hhat=P["hhat"], s_ins=s_ins, t_ign=P["t_ign"], t_sep=P["t_sep"],
                base=base, burn=burn, raan_drift_N2_deg=P["raan_drift_N2_deg"],
                sun_elev_pad_deg=float(np.degrees(np.arcsin(P["p_hat"] @ sl.unit(sun(0.0)))))
                )


def seg_stats(sets, t0, t1):
    """Shadow statistics over [t0, t1] from shadow sets given as (set, span_start, span_end): each set is used only
    on its own span (the coast set stops at the segment's TMI ignition, the burn set takes over)."""
    sh = pen = umb = nu_int = 0.0
    ecl = []
    for s, s0, s1 in sets:
        a, b = max(t0, s0, s["t"][0]), min(t1, s1, s["t"][-1])
        if b <= a:
            continue
        sh += sl.overlap_s(s["cyl"], a, b)
        pen += sl.overlap_s(s["pen"], a, b)
        umb += sl.overlap_s(s["umb"], a, b)
        nu_int += sl.nu_integral_s(s["t"], s["nu"], a, b)
        ecl += sl.clip_intervals(s["cyl"], a, b)
    merged = []                         # join intervals split at the coast / burn boundary
    for a, b in sorted(ecl):
        if merged and a - merged[-1][1] < 1.5 * DT_S:
            merged[-1] = (merged[-1][0], max(b, merged[-1][1]))
        else:
            merged.append((a, b))
    return sh, pen, umb, nu_int, merged


def segments(d, d_j2):
    t_l, base = d["t_l"], d["base"]
    INF = np.inf

    def sets_for(dd, name, N):
        if name == "ascent" or name.startswith("coast"):
            return [(dd["base"], -INF, INF)]
        if name.startswith("tmi"):
            return [(dd["burn"][N], -INF, INF)]
        return [(dd["base"], -INF, dd["t_ign"][N]), (dd["burn"][N], dd["t_ign"][N], INF)]

    segs = [("ascent", None, 0.0, T_INS_S)]
    for N in N_CASES:
        segs.append((f"coast_N{N}", N, T_INS_S, d["t_ign"][N]))
    for N in N_CASES:
        segs.append((f"tmi_to_sep_N{N}", N, d["t_ign"][N], d["t_sep"][N]))
    for N in N_CASES:
        segs.append((f"liftoff_to_sep_N{N}", N, 0.0, d["t_sep"][N]))
    beta = sl.beta_angle_rad(d["hhat"], d["s_ins"])
    edges = [x for iv in base["cyl"] for x in iv]
    edges_j2 = [x for iv in d_j2["base"]["cyl"] for x in iv]
    dedge = max(abs(a - b) for a, b in zip(edges, edges_j2)) if len(edges) == len(edges_j2) and edges else np.nan
    out = []
    for name, N, t0, t1 in segs:
        dur = t1 - t0
        sh, pen, umb, nu_int, ecl = seg_stats(sets_for(d, name, N), t0, t1)
        sh_j2 = seg_stats(sets_for(d_j2, name, N), t0, t1)[0]
        row = dict(date=t_l.date().isoformat(), launch_UTC=fmt_utc(t_l), segment=name, N=N,
                   t_start_s=round(t0, 1), t_end_s=round(t1, 1), duration_min=dur / 60,
                   sunlit_min=(dur - sh) / 60, shadow_min=sh / 60, sunlit_frac=(dur - sh) / dur,
                   n_eclipses=len(ecl),
                   eclipses_Tplus_min="; ".join(f"{a / 60:.2f}-{b / 60:.2f}" for a, b in ecl),
                   first_entry_UTC=fmt_utc(t_l + dtm.timedelta(seconds=ecl[0][0])) if ecl else "",
                   first_exit_UTC=fmt_utc(t_l + dtm.timedelta(seconds=ecl[0][1])) if ecl else "",
                   last_exit_UTC=fmt_utc(t_l + dtm.timedelta(seconds=ecl[-1][1])) if ecl else "",
                   umbra_min=umb / 60, penumbra_only_min=(pen - umb) / 60, shadow_any_conical_min=pen / 60,
                   sunlit_equiv_frac_conical=nu_int / dur,
                   d_shadow_conical_vs_cyl_s=pen - sh, d_umbra_vs_cyl_s=umb - sh,
                   shadow_min_j2=sh_j2 / 60, max_edge_shift_j2_day_s=dedge,
                   raan_drift_to_N2_ign_j2_deg=d_j2["raan_drift_N2_deg"],
                   beta_deg=np.degrees(beta), inc_deg=np.degrees(d["i"]),
                   orbit_sunlit_frac_analytic=1 - sl.eclipse_fraction_cylindrical(A_M, beta),
                   sun_elev_pad_liftoff_deg=d["sun_elev_pad_deg"])
        if name.startswith("coast_N"):
            ti = d["t_ign"][N]
            bn = d["burn"][N]
            row.update(tmi_ign_Tplus_s=ti, tmi_ign_UTC=fmt_utc(t_l + dtm.timedelta(seconds=ti)),
                       tmi_ign_sunlit_cyl=not sl.in_any(bn["cyl"], ti), tmi_ign_nu_conical=float(bn["nu"][0]),
                       tmi_burn_shadow_s=sl.overlap_s(bn["cyl"], ti, ti + EV["burn_s"]),
                       sep_sunlit_cyl=not sl.in_any(bn["cyl"], d["t_sep"][N] - 1e-6),
                       sep_alt_km=bn["alt_sep_km"],
                       insertion_sunlit_cyl=not sl.in_any(base["cyl"], T_INS_S))
        out.append(row)
    return out



def sheet_values():
    """Propulsion hand-calc sheet (read only): orbit sunlit share and the S2 orbit heat-flux chain (Boiloff E25-E50)."""
    import openpyxl
    wb = openpyxl.load_workbook(PROP_XLSX, data_only=True)
    I, B, T = wb["Inputs"], wb["Boiloff"], wb["Tanks"]
    v = dict(sunlit_share=I["B114"].value, solar_const=I["B110"].value, albedo=I["B111"].value,
             earth_ir=I["B112"].value, view_factor=I["B113"].value, alpha=I["B115"].value, eps=I["B116"].value,
             sigma=I["B106"].value, foam_mm=I["B80"].value, k_foam=I["B82"].value,
             T_lch4=T["D7"].value, T_lox=T["E7"].value, coast_short_min=I["B117"].value,
             coast_long_min=I["B118"].value, coast_nominal_min=I["B44"].value,
             pad_solar_flux=B["B10"].value, orbit_absorbed_sun=B["B25"].value, orbit_ir=B["B26"].value,
             orbit_foam_flux_lox=B["E50"].value, orbit_foam_flux_lch4=B["D50"].value,
             ground_sun=I["B109"].value, pad_alpha=I["B108"].value)
    return v


def sheet_flux(v, f):
    """The sheet's orbit chain (Boiloff B25, B26, B48, B49, D50/E50) re-evaluated at sunlit share f (no other
    change): returns (absorbed sun + albedo, T_eq, foam flux LCH4, foam flux LOX) [W/m², K, W/m², W/m²]."""
    q_sun = v["alpha"] * f * v["solar_const"] * (1 / np.pi + v["albedo"] * v["view_factor"])
    q_ir = v["eps"] * v["earth_ir"] * v["view_factor"]
    t_eq = ((q_sun + q_ir) / (v["eps"] * v["sigma"])) ** 0.25
    h = 4 * v["eps"] * v["sigma"] * t_eq**3
    res = 1 / h + v["foam_mm"] / 1000 / v["k_foam"]
    return q_sun, t_eq, (t_eq - v["T_lch4"]) / res, (t_eq - v["T_lox"]) / res


def figures(df, d6):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.dates as mdates
    FIGS.mkdir(parents=True, exist_ok=True)
    INK, INK2, GRID = "#1f1f1f", "#6b6b6b", "#e4e4e4"
    COL = {0: "#257de0", 1: "#f47230", 2: "#00b894"}
    MK = {0: "o", 1: "s", 2: "^"}
    plt.rcParams.update({"axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
                         "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "axes.spines.top": False,
                         "axes.spines.right": False, "font.size": 10})
    c0 = df[df.segment == "coast_N0"].copy()
    dates = pd.to_datetime(c0.date)

    fig, ax = plt.subplots(figsize=(7.5, 3.6))
    ax.plot(dates, c0.beta_deg, color=COL[0], lw=2, marker="o", ms=4)
    bc = np.degrees(sl.critical_beta_rad(A_M))
    ax.axhline(bc, color=INK2, lw=1, ls="--")
    ax.text(dates.iloc[0], bc - 3, f"critical β = {bc:.1f}° (no eclipse above, 250 km)", color=INK2, va="top",
            fontsize=9)
    ax.set_ylabel("Solar beta angle at insertion [deg]")
    ax.set_title("Parking-orbit beta angle, launch period 2033 (optimal launch time)", loc="left", fontsize=10)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
    ax.set_ylim(min(0, c0.beta_deg.min() - 5), bc + 5)
    fig.tight_layout()
    fig.savefig(FIGS / "fig_coast_sunlight_beta.png", dpi=200)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7.5, 3.8))
    for N in N_CASES:
        c = df[df.segment == f"coast_N{N}"]
        lab = {0: "nominal coast", 1: "+1 rev (missed pass)", 2: "+2 rev (missed pass)"}[N]
        ax.plot(pd.to_datetime(c.date), c.sunlit_frac, color=COL[N], lw=2, marker=MK[N], ms=4,
                label=f"{lab}, {c.duration_min.min():.0f}–{c.duration_min.max():.0f} min")
    ax.plot(dates, c0.orbit_sunlit_frac_analytic, color=INK2, lw=1, ls="--", label="one full orbit (analytic)")
    ax.axhline(0.6, color=INK, lw=1, ls=":", label="propulsion sheet orbit sunlit share 0.6")
    ax.set_ylabel("Sunlit fraction of coast [-]")
    ax.set_ylim(0, 1.05)
    ax.set_title("Sunlit fraction, SECO-1 to TMI ignition (cylindrical shadow)", loc="left", fontsize=10)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
    ax.legend(loc="lower left", fontsize=8, frameon=False)
    fig.tight_layout()
    fig.savefig(FIGS / "fig_coast_sunlight_fraction.png", dpi=200)
    plt.close(fig)

    # Apr 6 timeline
    fig, ax = plt.subplots(figsize=(9, 3.2))
    SUN, SHADOW, PEN = "#f2a600", "#3a3a3a", "#9c9c9c"
    rows = []
    for N in N_CASES:
        rows.append((f"N = {N}", N))
    for y, (lab, N) in enumerate(rows):
        t1 = d6["t_sep"][N] / 60
        ax.barh(y, t1, left=0, height=0.5, color=SUN, edgecolor="none")
        for key, col in (("pen", PEN), ("cyl", SHADOW)):
            ivs = sl.clip_intervals(d6["base"][key], 0, d6["t_ign"][N]) + d6["burn"][N][key]
            for a, b in ivs:
                ax.barh(y, (b - a) / 60, left=a / 60, height=0.5, color=col, edgecolor="none")
        for tt in (T_INS_S, d6["t_ign"][N], d6["t_sep"][N]):
            ax.plot([tt / 60] * 2, [y - 0.32, y + 0.32], color=INK, lw=1.2)
        ax.text(d6["t_ign"][N] / 60, y + 0.36, "TMI", fontsize=8, ha="right", color=INK)
        ax.text(d6["t_sep"][N] / 60, y + 0.36, " sep", fontsize=8, ha="left", color=INK)
    ax.text(T_INS_S / 60, len(rows) - 0.55, "SECO-1", fontsize=8, ha="center", color=INK)
    ax.set_yticks(range(len(rows)), [r[0] for r in rows])
    ax.set_xlabel("Time after liftoff [min]")
    ax.set_ylim(-0.6, len(rows) - 0.3)
    ax.grid(axis="y", visible=False)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=SUN, label="sunlit"), Patch(color=SHADOW, label="shadow (cylindrical)"),
                       Patch(color=PEN, label="penumbra only (conical)")], loc="upper center",
              bbox_to_anchor=(0.5, -0.28), ncol=3, frameon=False, fontsize=8)
    ax.set_title(f"Apr 6 2033, liftoff {fmt_utc(d6['t_l'])} UTC: ascent, coast, TMI and separation by revolution",
                 loc="left", fontsize=10)
    fig.tight_layout()
    fig.savefig(FIGS / "fig_coast_sunlight_timeline_apr06.png", dpi=200)
    plt.close(fig)


EV = None


def main():
    global EV
    from jplephem.spk import SPK
    kernel = SPK.open(str(ensure_kernel("DE440s", ROOT / "notebooks", download=True)))
    EV = nominal_events()
    prof = ascent_profile()
    daily = pd.read_csv(DAILY_CSV)
    daily = daily[daily.in_period]
    mpd = pd.read_csv(MP_CSV)
    mpd = mpd[(mpd.case == "optimal") & (mpd.asym_model == "lambert")]
    rows, d6 = [], None
    for _, r in daily.iterrows():
        m = mpd[mpd.date == r["date"]].set_index("N")
        assert m.launch_UTC.iloc[0] == r["launch_UTC"], "MissedPass and LaunchPeriod launch times differ"
        d = day_timeline(r, m, EV, prof, kernel)
        dj = day_timeline(r, m, EV, prof, kernel, j2=True)
        rows += segments(d, dj)
        if r["date"] == "2033-04-06":
            d6 = d
    df = pd.DataFrame(rows)
    df.to_csv(OUT_CSV, index=False, float_format="%.4f")

    sv = sheet_values()
    summ = dict(generated_by="scripts/coast_sunlight.py", n_days=int(daily.shape[0]),
                period=[daily.date.iloc[0], daily.date.iloc[-1]], shadow_model="cylindrical (baseline)",
                solar_constant_Wm2=sl.SOLAR_CONSTANT_WM2,
                critical_beta_deg=float(np.degrees(sl.critical_beta_rad(A_M))),
                apr06_seco_to_ign_check_s=dict(this_script=float(d6["t_ign"][0] - T_INS_S),
                                               nominal_events=float(EV["t_ign"] - EV["t_seco"])))
    c0 = df[df.segment == "coast_N0"]
    summ["beta_deg"] = dict(min=c0.beta_deg.min(), max=c0.beta_deg.max(),
                            min_date=c0.date[c0.beta_deg.idxmin()], max_date=c0.date[c0.beta_deg.idxmax()])
    summ["orbit_sunlit_frac_analytic"] = dict(min=c0.orbit_sunlit_frac_analytic.min(),
                                              max=c0.orbit_sunlit_frac_analytic.max())
    summ["sun_elev_pad_liftoff_deg"] = dict(min=c0.sun_elev_pad_liftoff_deg.min(),
                                            max=c0.sun_elev_pad_liftoff_deg.max())
    for seg in ["ascent"] + [f"{p}_N{N}" for p in ("coast", "tmi_to_sep", "liftoff_to_sep") for N in N_CASES]:
        c = df[df.segment == seg]
        e = dict(duration_min=[c.duration_min.min(), c.duration_min.max()],
                 sunlit_min=[c.sunlit_min.min(), c.sunlit_min.max()],
                 shadow_min=[c.shadow_min.min(), c.shadow_min.max()],
                 sunlit_frac=[c.sunlit_frac.min(), c.sunlit_frac.max()],
                 sunlit_frac_min_date=c.date[c.sunlit_frac.idxmin()],
                 n_eclipses=[int(c.n_eclipses.min()), int(c.n_eclipses.max())],
                 umbra_min=[c.umbra_min.min(), c.umbra_min.max()],
                 shadow_any_conical_min=[c.shadow_any_conical_min.min(), c.shadow_any_conical_min.max()],
                 sunlit_equiv_frac_conical=[c.sunlit_equiv_frac_conical.min(), c.sunlit_equiv_frac_conical.max()],
                 d_shadow_conical_vs_cyl_s=[c.d_shadow_conical_vs_cyl_s.min(), c.d_shadow_conical_vs_cyl_s.max()],
                 d_umbra_vs_cyl_s=[c.d_umbra_vs_cyl_s.min(), c.d_umbra_vs_cyl_s.max()],
                 d_shadow_j2_s=[float((c.shadow_min_j2 - c.shadow_min).min() * 60),
                                float((c.shadow_min_j2 - c.shadow_min).max() * 60)],
                 max_edge_shift_j2_day_s=float(np.nanmax(c.max_edge_shift_j2_day_s))
                 if c.max_edge_shift_j2_day_s.notna().any() else None,
                 raan_drift_to_N2_ign_j2_deg=[c.raan_drift_to_N2_ign_j2_deg.min(), c.raan_drift_to_N2_ign_j2_deg.max()])
        if seg.startswith("coast_N"):
            e["tmi_ign_sunlit_days"] = int(c.tmi_ign_sunlit_cyl.sum())
            e["tmi_ign_shadow_days"] = int((~c.tmi_ign_sunlit_cyl.astype(bool)).sum())
            e["tmi_ign_shadow_dates"] = list(c.date[~c.tmi_ign_sunlit_cyl.astype(bool)])
            e["tmi_burn_shadow_s_max"] = c.tmi_burn_shadow_s.max()
            e["insertion_sunlit_days"] = int(c.insertion_sunlit_cyl.sum())
            e["sep_shadow_dates"] = list(c.date[~c.sep_sunlit_cyl.astype(bool)])
            e["sep_alt_km"] = [c.sep_alt_km.min(), c.sep_alt_km.max()]
            e["tmi_burn_shadow_dates"] = list(c.date[c.tmi_burn_shadow_s > 0])
        summ[seg] = e
    a6 = df[df.date == "2033-04-06"].set_index("segment")
    summ["apr06"] = {s: dict(duration_min=a6.loc[s, "duration_min"], sunlit_min=a6.loc[s, "sunlit_min"],
                             shadow_min=a6.loc[s, "shadow_min"], sunlit_frac=a6.loc[s, "sunlit_frac"],
                             eclipses_Tplus_min=a6.loc[s, "eclipses_Tplus_min"],
                             first_entry_UTC=a6.loc[s, "first_entry_UTC"])
                     for s in a6.index}
    summ["apr06"]["beta_deg"] = float(a6.loc["coast_N0", "beta_deg"])
    # propulsion sheet comparison
    f_nom = float(df[df.segment == "coast_N0"].sunlit_frac.min())
    f_worst = float(df[df.segment == "coast_N2"].sunlit_frac.min())
    f_orb = float(c0.orbit_sunlit_frac_analytic.min())
    chk = sheet_flux(sv, sv["sunlit_share"])
    summ["propulsion_sheet"] = dict(
        read_only=str(PROP_XLSX.relative_to(ROOT)), **{k: sv[k] for k in sv},
        reproduced_at_sheet_share=dict(q_sun_Wm2=chk[0], T_eq_K=chk[1], foam_flux_lch4=chk[2], foam_flux_lox=chk[3]),
        at_f={f"{lab}_{f:.3f}": dict(zip(("q_sun_Wm2", "T_eq_K", "foam_flux_lch4_Wm2", "foam_flux_lox_Wm2"),
                                         sheet_flux(sv, f)))
              for lab, f in (("sheet", sv["sunlit_share"]), ("full_orbit_min", f_orb),
                             ("N2_min", f_worst), ("N0_min", f_nom), ("always_sunlit", 1.0))})
    OUT_JSON.write_text(json.dumps(summ, indent=2, default=float))
    figures(df, d6)

    pd.set_option("display.width", 250)
    cols = ["date", "duration_min", "sunlit_min", "shadow_min", "sunlit_frac", "n_eclipses", "eclipses_Tplus_min",
            "tmi_ign_sunlit_cyl", "beta_deg"]
    for N in N_CASES:
        print(f"--- coast_N{N}")
        print(df[df.segment == f"coast_N{N}"][cols].iloc[::6].round(3).to_string(index=False))
    print(json.dumps({k: summ[k] for k in ("beta_deg", "orbit_sunlit_frac_analytic", "apr06_seco_to_ign_check_s")},
                     indent=1, default=float))
    print(f"wrote {OUT_CSV.name} ({len(df)} rows), {OUT_JSON.name}, 3 figures")


if __name__ == "__main__":
    main()
