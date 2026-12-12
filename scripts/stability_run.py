"""Stability and controllability, rigid body (Tier A gimbal authority + Tier B PD loop margins), on the baseline
(baseline_vehicle(), Mission(): Apr 6, 35 kPa throttle, finite pitch-over). docs/stability_controllability_2026-12-11.md.

Physics: kairos.stability (reuses kairos.trim, kairos.geometry, kairos.maxqalpha, kairos.wind). Engine-out runs:
the best lintan run per day and failure time of results/AE443_EngineOut_boundary_runs.csv (q·alpha <= 300, alpha <= 20,
instant-kick convention), re-flown; the design wind is superposed on them (stability.wind_superpose).

Outputs (results/):
  AE443_Stability_gimbal_budget.csv    Tier A: one row per case at its peak gimbal (components, total, margin to 5.8)
  AE443_Stability_gimbal_sens.csv      Tier A sensitivities (C_N +/-30 %, CG +/-2 m, pivot +/-1 m) per case
  AE443_Stability_gimbal_history.csv   Tier A total gimbal vs time per case
  AE443_Stability_points.csv           Tier B: derivatives, gains and margins at the flight points
  AE443_Stability_history.csv          Tier B along the no-wind stage-1 flight (1 s): SM, t2, mu ratio, margins
  AE443_Stability_margin_sens.csv      Tier B margin sensitivities at max q and max q·alpha
  AE443_Stability_wind_response.csv    time response through the 95 % headwind + gust (gain-scheduled PD)
  AE443_Stability_summary.json         headline numbers
Figures (notebooks/figs/): fig_stability_1_gimbal_budget.png, fig_stability_2_bode_maxq.png,
  fig_stability_3_margins_vs_time.png, fig_stability_4_wind_response.png
Usage (repo root): python scripts/stability_run.py
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import matplotlib                                                                  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                                    # noqa: E402

from kairos import engine_out_steer as es, flight, geometry as geo, maxqalpha as mq, stage1, trim, wind  # noqa: E402
from kairos import stability as st                                                 # noqa: E402
from kairos.mission import Mission                                                 # noqa: E402
from kairos.stage1 import ENGINES_OUT_FRAC                                         # noqa: E402
from kairos.vehicle import baseline_vehicle                                        # noqa: E402

RES, FIGS = ROOT / "results", ROOT / "notebooks" / "figs"
LIM = st.GIMBAL_LIMIT_S1_DEG
LOOP = st.Loop()
GUST_WIDTHS_M = (60.0, 120.0, 300.0)
GUST_EDGE_M = 30.0
F_BENDING_HZ = 1.9   # structures quick-look first bending mode (MaxQ_Alpha_Limit_Assumptions.md), context only

plt.rcParams.update({
    "figure.dpi": 100, "savefig.dpi": 200, "savefig.bbox": "tight", "font.size": 11,
    "axes.titlesize": 13, "axes.titleweight": "bold", "axes.titlelocation": "left",
    "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#898781",
    "axes.labelcolor": "#52514e", "xtick.color": "#52514e", "ytick.color": "#52514e",
    "axes.grid": True, "grid.color": "#e6e5e0", "grid.linewidth": 0.8, "axes.axisbelow": True,
    "figure.facecolor": "#fcfcfb", "axes.facecolor": "#fcfcfb", "lines.linewidth": 2,
})
C1, C2, C3, C4, GREY = "#86b6ef", "#2a78d6", "#1c5cab", "#0d366b", "#898781"


class S1Model:
    """Mass properties and thrust of the baseline stage 1 as functions of the flown mass."""
    def __init__(self, veh):
        self.veh = veh
        self.f, self.m, self.x, self.I = st.mass_props_curve(veh, "S1")

    def at(self, m_kg):
        f = np.clip((self.veh.m0_1 - np.asarray(m_kg, float)) / self.veh.s1.prop_kg, 0, 1)
        return np.interp(f, self.f, self.x), np.interp(f, self.f, self.I)


def budget_hist(name, t, T, q, al, m, S1, s_ref, offset=0.0, **kw):
    x_cg, _ = S1.at(m)
    b = st.gimbal_budget(T, q, al, x_cg, s_ref, offset_m=offset, **kw)
    return pd.DataFrame(dict(case=name, t_s=t, q_kPa=q / 1e3, alpha_deg=al, qalpha_kPa_deg=q / 1e3 * np.abs(al),
                             mass_t=np.asarray(m) / 1e3, thrust_MN=T / 1e6, x_cg_m=x_cg, offset_m=offset,
                             **{k: v for k, v in b.items()}))


def peak_row(D):
    i = D.total_deg.idxmax()
    return D.loc[i]


def sens(name, t, T, q, al, m, S1, s_ref, offset):
    x_cg, _ = S1.at(m)
    rows = []
    for lab, kw, dx in (("baseline", {}, 0.0), ("C_N +30 %", dict(cn_nose=2.6, cn_body=16.9), 0.0),
                        ("C_N -30 %", dict(cn_nose=1.4, cn_body=9.1), 0.0), ("CG +2 m (aft)", {}, 2.0),
                        ("CG -2 m (fwd)", {}, -2.0), ("pivot 1 m fwd", dict(x_pivot=st.X_PIVOT_S1_M - 1.0), 0.0),
                        ("pivot 1 m aft", dict(x_pivot=st.X_PIVOT_S1_M + 1.0), 0.0)):
        b = st.gimbal_budget(T, q, al, x_cg + dx, s_ref, offset_m=offset, **kw)
        i = int(np.nanargmax(b["total_deg"]))
        rows.append(dict(case=name, variant=lab, total_deg=b["total_deg"][i], margin_deg=LIM - b["total_deg"][i],
                         t_s=t[i]))
    return rows


def gust_alpha(h, v, h0, width, amp=wind.GUST_MS):
    """1-cos edged quasi-square gust (NASA/TM-2008-215633 §2.3.7.1) in altitude, as an alpha increment [deg]."""
    z = np.asarray(h) - h0
    e = GUST_EDGE_M
    shape = np.where((z < 0) | (z > width), 0.0,
                     np.where(z < e, 0.5 * (1 - np.cos(np.pi * z / e)),
                              np.where(z > width - e, 0.5 * (1 - np.cos(np.pi * (width - z) / e)), 1.0)))
    return np.degrees(np.arctan2(amp * shape, np.maximum(v, 1.0)))


def point(name, q, al, T, x_cg, I, x_pivot, s_ref, loop=LOOP, phase="S1", al_design=None):
    """Tier B derivatives, gains (designed on the nominal model at al_design) and margins at one flight point."""
    Ma = float(st.m_alpha(q, s_ref, x_cg, al))
    Md = float(st.m_delta(T, x_cg, x_pivot))
    mua, mud = Ma / I, Md / I
    wn = float(st.design_wn(mua, loop))
    Kp, Kd = st.pd_gains(mua, mud, wn, loop.zeta)
    M = st.margins(mua, mud, Kp, Kd, loop.actuator_bw_rad_s, loop.delay_s)
    poles = st.closed_loop_poles(mua, mud, Kp, Kd, loop.actuator_bw_rad_s, loop.delay_s)
    xcp = float(st.x_cp_eff(al))
    return dict(point=name, phase=phase, q_kPa=q / 1e3, alpha_trim_deg=al, thrust_MN=T / 1e6, x_cg_m=x_cg,
                I_yy_1e6_kgm2=I / 1e6, x_pivot_m=x_pivot, arm_m=x_pivot - x_cg,
                SM_cone_cal=float(st.static_margin_cal(x_cg, trim.X_CP_NOSE_M)) if q > 0 else np.nan,
                SM_eff_cal=float(st.static_margin_cal(x_cg, xcp)) if q > 0 else np.nan,
                M_alpha_MNm_rad=Ma / 1e6, M_delta_MNm_rad=Md / 1e6, mu_alpha_s2=mua, mu_delta_s2=mud,
                control_ratio=mud / mua if mua > 0 else np.inf, t2_s=float(st.time_to_double_s(mua)),
                wn_rad_s=wn, Kp=Kp, Kd_s=Kd, wc_rad_s=M["wc_rad_s"], wc_Hz=M["wc_rad_s"] / (2 * np.pi),
                pm_deg=M["pm_deg"], gm_low_dB=M["gm_low_dB"], gm_high_dB=M["gm_high_dB"], w180_rad_s=M["w180_rad_s"],
                stable=bool(np.all(poles.real < 0)), bending_sep=F_BENDING_HZ / (M["wc_rad_s"] / (2 * np.pi)))


def main():
    t0 = time.time()
    veh, mis = baseline_vehicle(), Mission()
    S, T1 = veh.aero.s_ref, veh.s1.engine.thrust_N
    F = flight.baseline(veh, mis)
    H = F["H"]
    T_nom = stage1.thrust_history(H, veh, mis)
    S1 = S1Model(veh)
    print(f"baseline flown ({time.time() - t0:.0f} s): rate {F['KICK']:.4f} deg/s, MECO T+{H['t'][-1]:.1f} s; "
          f"pivot S1 {st.X_PIVOT_S1_M:.3f} m, S2 {st.X_PIVOT_S2_M:.3f} m from nose", flush=True)

    # ---- design winds (3 engines): kairos.maxqalpha.fly_wind, open-loop attitude and throttle ----------------------
    Tsched = lambda t: np.interp(t, 0.5 * (H["t"][1:] + H["t"][:-1]),
                                 -np.diff(H["m"]) / np.maximum(np.diff(H["t"]), 1e-12) * veh.s1.engine.c_ms)
    WIND = {}
    for lab, pct, sgn in (("95 % headwind + gust", 95, -1.0), ("95 % tailwind + gust", 95, +1.0),
                          ("99 % headwind + gust", 99, -1.0)):
        Hw = mq.fly_wind(veh, mis, H, lambda h, p=pct: wind.envelope(h, p), sgn)
        al = Hw["alpha"] + np.sign(Hw["alpha"]) * mq.gust_alpha_deg(Hw["v"], mq.ENVELOPE_GUST_MS)
        m = np.interp(Hw["t"], H["t"], H["m"])
        T = np.minimum(Tsched(Hw["t"]), T1)
        WIND[lab] = (Hw, al, m, T)
    Hw95, al95, m95, T95 = WIND["95 % headwind + gust"]
    qa95 = Hw95["q"] / 1e3 * np.abs(al95)
    # superposition check against the re-flown wind run
    q_sp, al_sp = st.wind_superpose(H, lambda h: wind.envelope(h, 95), -1.0, mq.ENVELOPE_GUST_MS)
    check = dict(qa_flown=float(qa95.max()), qa_superposed=float(np.max(q_sp / 1e3 * np.abs(al_sp))))
    print(f"design-wind max q·alpha: flown {check['qa_flown']:.1f}, superposed {check['qa_superposed']:.1f} kPa·deg",
          flush=True)

    # ---- Tier A histories ---------------------------------------------------------------------------------------
    HIST, SENS, CASES = [], [], []
    k = H["t"] > 0
    HIST.append(budget_hist("nominal, no wind", H["t"][k], T_nom[k], H["q"][k], H["alpha_deg"][k], H["m"][k], S1, S))
    SENS += sens("nominal, no wind", H["t"][k], T_nom[k], H["q"][k], H["alpha_deg"][k], H["m"][k], S1, S, 0.0)
    for lab, (Hw, al, m, T) in WIND.items():
        HIST.append(budget_hist(lab, Hw["t"], T, Hw["q"], al, m, S1, S))
        SENS += sens(lab, Hw["t"], T, Hw["q"], al, m, S1, S, 0.0)
    # engine fails at the design-wind max q·alpha instant (frozen state; plan's hand estimate case)
    i = int(np.argmax(qa95))
    T_eo = ENGINES_OUT_FRAC * T1
    HIST.append(budget_hist("engine out at design-wind max q·alpha (frozen, 2 engines)", Hw95["t"][[i]], np.array([T_eo]),
                            Hw95["q"][[i]], al95[[i]], m95[[i]], S1, S, offset=trim.RING_R_M / 2))
    SENS += sens("engine out at design-wind max q·alpha (frozen, 2 engines)", Hw95["t"][[i]], np.array([T_eo]),
                 Hw95["q"][[i]], al95[[i]], m95[[i]], S1, S, trim.RING_R_M / 2)
    # engine-out boundary runs, windless and with the 95 % wind superposed
    R = pd.read_csv(RES / "AE443_EngineOut_boundary_runs.csv")
    R = R[(R.kind == "lintan") & R.orbit.astype(bool)].sort_values(["case", "t_fail"])
    EO = {}
    for _, r in R.iterrows():
        mis_e = Mission(inc_deg=float(r.inc_deg), pitchover=None)
        stg = es.steering_from(dict(kind=r.kind, params=[float(x) for x in str(r.params).split()], qa_max=r.qa_max),
                               r.alpha_max)
        He = es.simulate_s1_steer(veh, mis_e, float(r.kick_deg), float(r.t_fail), stg)
        Te = stage1.thrust_history(He, veh, mis_e)
        off = np.where(He["t"] >= He["t_fail"], trim.RING_R_M / 2, 0.0)
        tag = f"{r.case} T+{r.t_fail:g}"
        kk = He["t"] > 0
        D0 = budget_hist(f"engine out {tag}, no wind", He["t"][kk], Te[kk], He["q"][kk], He["alpha_deg"][kk],
                         He["m"][kk], S1, S, offset=off[kk])
        EO[(tag, "none")] = (D0, He, Te, off)
        for wl, sgn in (("95 % headwind + gust", -1.0), ("95 % tailwind + gust", +1.0)):
            qw, aw = st.wind_superpose(He, lambda h: wind.envelope(h, 95), sgn, mq.ENVELOPE_GUST_MS)
            after = He["t"] >= He["t_fail"]
            for lim_lab, a_use in (("open-loop program", aw),
                                   ("limiter on air-relative alpha", np.where(
                                       after, np.sign(aw) * np.minimum(np.abs(aw), np.minimum(
                                           r.alpha_max, r.qa_max / np.maximum(qw / 1e3, 1e-9))), aw))):
                Dw = budget_hist(f"engine out {tag} + {wl} ({lim_lab})", He["t"][kk], Te[kk], qw[kk], a_use[kk],
                                 He["m"][kk], S1, S, offset=off[kk])
                EO[(tag, f"{wl}, {lim_lab}")] = (Dw, He, Te, off, qw, a_use)
    # keep the worst engine-out run windless and the worst one with wind (each steering assumption) as named cases
    worst0 = max((v for (tg, w), v in EO.items() if w == "none"), key=lambda v: v[0].total_deg.max())
    worstw = max((v for (tg, w), v in EO.items() if "open-loop" in w), key=lambda v: v[0].total_deg.max())
    worstl = max((v for (tg, w), v in EO.items() if "limiter" in w), key=lambda v: v[0].total_deg.max())
    HIST += [worst0[0], worstl[0], worstw[0]]
    for D, v in ((worst0[0], worst0), (worstl[0], worstl), (worstw[0], worstw)):
        He, Te, off = v[1], v[2], v[3]
        kk = He["t"] > 0
        q_, a_ = (He["q"], He["alpha_deg"]) if len(v) == 4 else (v[4], v[5])
        SENS += sens(D.case.iloc[0], He["t"][kk], Te[kk], q_[kk], a_[kk], He["m"][kk], S1, S, off[kk])
    EOtab = pd.DataFrame([dict(run=tg, wind=w, peak_total_deg=v[0].total_deg.max(),
                               t_peak_s=v[0].loc[v[0].total_deg.idxmax(), "t_s"],
                               qalpha_at_peak=v[0].loc[v[0].total_deg.idxmax(), "qalpha_kPa_deg"],
                               alpha_at_peak=v[0].loc[v[0].total_deg.idxmax(), "alpha_deg"],
                               max_qalpha=v[0].qalpha_kPa_deg.max()) for (tg, w), v in EO.items()])
    Hall = pd.concat(HIST, ignore_index=True)
    for c, g in Hall.groupby("case", sort=False):
        p = g.loc[g.total_deg.idxmax()]
        CASES.append(dict(case=c, t_s=p.t_s, q_kPa=p.q_kPa, alpha_deg=p.alpha_deg, qalpha_kPa_deg=p.qalpha_kPa_deg,
                          thrust_MN=p.thrust_MN, x_cg_m=p.x_cg_m, aero_deg=p.aero_deg, offset_deg=p.offset_deg,
                          trim_deg=p.trim_deg, misalign_deg=p.misalign_deg, total_deg=p.total_deg, limit_deg=LIM,
                          margin_deg=p.margin_deg, margin_pct=100 * p.margin_deg / LIM))
    BUD = pd.DataFrame(CASES)
    SEN = pd.DataFrame(SENS)
    BUD.to_csv(RES / "AE443_Stability_gimbal_budget.csv", index=False)
    SEN.to_csv(RES / "AE443_Stability_gimbal_sens.csv", index=False)
    EOtab.to_csv(RES / "AE443_Stability_gimbal_engineout_runs.csv", index=False)
    Hall.iloc[::5].round(5).to_csv(RES / "AE443_Stability_gimbal_history.csv", index=False)
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
    print(BUD[["case", "t_s", "qalpha_kPa_deg", "alpha_deg", "aero_deg", "offset_deg", "total_deg", "margin_deg"]]
          .round(2).to_string(index=False))
    print(SEN.pivot_table(index="case", columns="variant", values="total_deg", sort=False).round(2).to_string())

    # ---- Tier B points ------------------------------------------------------------------------------------------
    def s1_point(name, t, q=None, al=None, T=None, m=None, Hsrc=H, Tsrc=T_nom, al_design=None):
        mm = float(np.interp(t, Hsrc["t"], Hsrc["m"])) if m is None else m
        qq = float(np.interp(t, Hsrc["t"], Hsrc["q"])) if q is None else q
        aa = float(np.interp(t, Hsrc["t"], Hsrc["alpha_deg"])) if al is None else al
        TT = float(np.interp(t, Hsrc["t"], Tsrc)) if T is None else T
        x, I = S1.at(mm)
        r = point(name, qq, aa, TT, float(x), float(I), st.X_PIVOT_S1_M, S)
        r.update(t_s=t, mass_t=mm / 1e3, mach=float(np.interp(t, H["t"], H["mach"])))
        return r

    iq = int(np.argmax(H["q"]))
    t_bo = float(H["t"][-1])
    P = [s1_point("liftoff (T+0.1 s)", 0.1), s1_point("T+30 s", 30.0),
         s1_point(f"max q (no wind)", float(H["t"][iq])),
         s1_point("max q·alpha (95 % headwind + gust)", float(Hw95["t"][i]), q=float(Hw95["q"][i]), al=float(al95[i]),
                  T=float(T95[i]), m=float(m95[i])),
         s1_point("T+120 s", 120.0), s1_point("MECO - 1 s", t_bo - 1.0)]
    # engine out, worst windless run, at its max q·alpha (two engines gimbal)
    D0, He, Te, off = worst0
    j = int(np.argmax(He["qalpha_kPa_deg"]))
    P.append(s1_point(f"engine out ({D0.case.iloc[0].replace('engine out ', '').replace(', no wind', '')}) at max q·alpha",
                      float(He["t"][j]), q=float(He["q"][j]), al=float(He["alpha_deg"][j]), T=float(Te[j]),
                      m=float(He["m"][j])))
    # stage 2 (vacuum: M_alpha = 0): ignition (fairing on) and TMI cutoff (6 g)
    for name, f2, fo, T2 in (("S2 ignition (fairing on)", 0.0, True, veh.s2.engine.thrust_N),
                             ("S2 TMI cutoff (6 g)", None, False, None)):
        if f2 is None:
            m_end = float(F["y_end"][4])
            f2 = 1 - (m_end - veh.mf_2) / veh.s2.prop_kg
            T2 = max(min(veh.s2.engine.thrust_N, veh.a_cap * m_end), veh.s2.engine.min_throttle * veh.s2.engine.thrust_N)
        mm, x, I = st.mass_props(st.mass_items(veh, "S2", f2, fairing_on=fo))
        r = point(name, 0.0, 0.0, T2, x, I, st.X_PIVOT_S2_M, S, phase="S2")
        r.update(mass_t=mm / 1e3, t_s=np.nan, mach=np.nan)
        P.append(r)
    PT = pd.DataFrame(P)
    PT.to_csv(RES / "AE443_Stability_points.csv", index=False)
    print(PT[["point", "t_s", "q_kPa", "alpha_trim_deg", "x_cg_m", "I_yy_1e6_kgm2", "SM_cone_cal", "SM_eff_cal",
              "mu_alpha_s2", "mu_delta_s2", "control_ratio", "t2_s", "wn_rad_s", "wc_Hz", "pm_deg", "gm_low_dB",
              "gm_high_dB", "stable"]].round(3).to_string(index=False))

    # ---- margins along the no-wind flight -----------------------------------------------------------------------
    rows = []
    for t in np.arange(1.0, t_bo - 0.5, 1.0):
        r = s1_point(f"T+{t:g}", float(t))
        rows.append(r)
    HB = pd.DataFrame(rows)
    HB.to_csv(RES / "AE443_Stability_history.csv", index=False)

    # ---- margin sensitivities (gains from the nominal design, plant / hardware perturbed) ------------------------
    MS = []
    for pname in ("max q (no wind)", "max q·alpha (95 % headwind + gust)"):
        p = PT.set_index("point").loc[pname]
        mua0, mud0, Kp, Kd = p.mu_alpha_s2, p.mu_delta_s2, p.Kp, p.Kd_s
        variants = [("nominal", 1, 1, LOOP.actuator_bw_rad_s, LOOP.delay_s)]
        variants += [(f"I {s:+.0%}", 1 / (1 + s), 1 / (1 + s), LOOP.actuator_bw_rad_s, LOOP.delay_s) for s in (-0.3, 0.3)]
        variants += [(f"C_N {s:+.0%}", 1 + s, 1, LOOP.actuator_bw_rad_s, LOOP.delay_s) for s in (-0.3, 0.3)]
        variants += [(f"actuator {f:g} Hz", 1, 1, 2 * np.pi * f, LOOP.delay_s) for f in (2.0, 10.0)]
        variants += [(f"delay {d * 1e3:g} ms", 1, 1, LOOP.actuator_bw_rad_s, d) for d in (0.01, 0.05, 0.1)]
        variants += [("actuator 2 Hz + delay 50 ms", 1, 1, 2 * np.pi * 2.0, 0.05)]
        for lab, ka, kd, wa, tau in variants:
            M = st.margins(mua0 * ka, mud0 * kd, Kp, Kd, wa, tau)
            poles = st.closed_loop_poles(mua0 * ka, mud0 * kd, Kp, Kd, wa, tau)
            MS.append(dict(point=pname, variant=lab, pm_deg=M["pm_deg"], gm_low_dB=M["gm_low_dB"],
                           gm_high_dB=M["gm_high_dB"], wc_Hz=M["wc_rad_s"] / (2 * np.pi), stable=bool(np.all(poles.real < 0))))
    MSd = pd.DataFrame(MS)
    MSd.to_csv(RES / "AE443_Stability_margin_sens.csv", index=False)
    print(MSd.round(2).to_string(index=False))

    # ---- time response through the 95 % headwind + gust (gain-scheduled PD on the no-wind design) ---------------
    dt = 0.002
    tt = np.arange(15.0, t_bo - 1.0, dt)
    mw = np.interp(tt, Hw95["t"], m95)
    x_w, I_w = S1.at(mw)
    q_w = np.interp(tt, Hw95["t"], Hw95["q"])
    a_steady = np.interp(tt, Hw95["t"], Hw95["alpha"])
    h_w, v_w = np.interp(tt, Hw95["t"], Hw95["h"]), np.interp(tt, Hw95["t"], Hw95["v"])
    T_w = np.interp(tt, Hw95["t"], T95)
    # gain schedule from the no-wind flight (what the flight computer would carry), alpha = 0 slope
    m_n = np.interp(tt, H["t"], H["m"])
    x_n, I_n = S1.at(m_n)
    mua_n = st.m_alpha(np.interp(tt, H["t"], H["q"]), S, x_n) / I_n
    mud_n = st.m_delta(np.interp(tt, H["t"], T_nom), x_n) / I_n
    Kp_s, Kd_s = st.pd_gains(mua_n, mud_n, st.design_wn(mua_n, LOOP), LOOP.zeta)
    a1 = q_w * S * trim.CN_NOSE_PER_RAD * (x_w - trim.X_CP_NOSE_M) / I_w
    a2 = q_w * S * trim.CN_BODY_PER_RAD2 * (x_w - trim.X_BODY_M) / I_w
    mud_w = st.m_delta(T_w, x_w) / I_w
    h_pk = float(Hw95["h"][i])
    runs = {}
    runs["steady wind, no gust"] = st.simulate(tt, a1, a2, mud_w, Kp_s, Kd_s, a_steady, LOOP.actuator_bw_rad_s,
                                               LOOP.delay_s)
    for wdt in GUST_WIDTHS_M:
        ag = a_steady + np.sign(a_steady) * gust_alpha(h_w, v_w, h_pk - 0.5 * wdt, wdt)
        runs[f"steady wind + 9 m/s gust {wdt:g} m"] = st.simulate(tt, a1, a2, mud_w, Kp_s, Kd_s, ag,
                                                                  LOOP.actuator_bw_rad_s, LOOP.delay_s)
    WR = []
    for lab, rr in runs.items():
        trim_ref = st.gimbal_budget(T_w, q_w, a_steady, x_w, S, misalign_deg=0.0)["trim_deg"]
        WR.append(dict(run=lab, max_att_err_deg=float(np.max(np.abs(rr["theta_deg"]))),
                       t_max_att_err_s=float(tt[np.argmax(np.abs(rr["theta_deg"]))]),
                       max_alpha_deg=float(np.max(np.abs(rr["alpha_deg"]))),
                       max_qalpha_kPa_deg=float(np.max(q_w / 1e3 * np.abs(rr["alpha_deg"]))),
                       max_gimbal_deg=float(np.max(np.abs(rr["delta_deg"]))),
                       max_gimbal_plus_misalign_deg=float(np.max(np.abs(rr["delta_deg"]))) + st.MISALIGN_DEG,
                       static_trim_max_deg=float(np.nanmax(trim_ref)),
                       max_gimbal_rate_deg_s=float(np.max(np.abs(rr["delta_rate_deg_s"])))))
    WRd = pd.DataFrame(WR)
    print(WRd.round(3).to_string(index=False))
    worst_g = max((k_ for k_ in runs if "gust" in k_), key=lambda k_: np.max(np.abs(runs[k_]["theta_deg"])))
    rr = runs[worst_g]
    pd.DataFrame(dict(t_s=tt, q_kPa=q_w / 1e3, alpha_wind_deg=a_steady, theta_err_deg=rr["theta_deg"],
                      alpha_deg=rr["alpha_deg"], gimbal_deg=rr["delta_deg"], gimbal_rate_deg_s=rr["delta_rate_deg_s"])
                 ).iloc[::25].round(5).to_csv(RES / "AE443_Stability_wind_response.csv", index=False)
    WRd.to_csv(RES / "AE443_Stability_wind_response_summary.csv", index=False)

    # ---- summary ------------------------------------------------------------------------------------------------
    tight = BUD.loc[BUD.total_deg.idxmax()]
    pq = PT.set_index("point").loc["max q (no wind)"]
    pqa = PT.set_index("point").loc["max q·alpha (95 % headwind + gust)"]
    SUM = dict(
        basis="baseline_vehicle(), Mission() (Apr 6), 35 kPa throttle; engine-out runs from AE443_EngineOut_boundary_runs.csv",
        pivot_s1_m=st.X_PIVOT_S1_M, pivot_s2_m=st.X_PIVOT_S2_M, misalign_deg=st.MISALIGN_DEG, gimbal_limit_deg=LIM,
        loop=dict(zeta=LOOP.zeta, k_lambda=LOOP.k_lambda, wn_min_rad_s=LOOP.wn_min_rad_s,
                  actuator_bw_Hz=LOOP.actuator_bw_rad_s / (2 * np.pi), delay_s=LOOP.delay_s),
        superposition_check=check,
        tightest_case=dict(case=tight.case, total_deg=tight.total_deg, margin_deg=tight.margin_deg, t_s=tight.t_s),
        budget={r.case: dict(total_deg=r.total_deg, margin_deg=r.margin_deg, t_s=r.t_s) for r in BUD.itertuples()},
        worst_sensitivity={c: dict(variant=g.loc[g.total_deg.idxmax(), "variant"], total_deg=g.total_deg.max())
                           for c, g in SEN.groupby("case", sort=False)},
        max_q=dict(t_s=pq.t_s, t2_s=pq.t2_s, pm_deg=pq.pm_deg, gm_low_dB=pq.gm_low_dB, gm_high_dB=pq.gm_high_dB,
                   wc_Hz=pq.wc_Hz, control_ratio=pq.control_ratio, SM_cal=pq.SM_cone_cal, I_yy_1e6=pq.I_yy_1e6_kgm2),
        max_qalpha=dict(t_s=pqa.t_s, t2_s=pqa.t2_s, pm_deg=pqa.pm_deg, gm_low_dB=pqa.gm_low_dB,
                        gm_high_dB=pqa.gm_high_dB, SM_eff_cal=pqa.SM_eff_cal),
        min_over_flight=dict(pm_deg=float(HB.pm_deg.min()), gm_low_dB=float(HB.gm_low_dB.min()),
                             gm_high_dB=float(HB.gm_high_dB.min()), t2_min_s=float(HB.t2_s.min()),
                             t_t2_min_s=float(HB.loc[HB.t2_s.idxmin(), "t_s"])),
        wind_response=WRd.set_index("run").to_dict(orient="index"),
    )
    (RES / "AE443_Stability_summary.json").write_text(json.dumps(SUM, indent=2, default=float), encoding="utf-8")

    # ---- figures ------------------------------------------------------------------------------------------------
    FIGS.mkdir(exist_ok=True)
    fig, ax = plt.subplots(figsize=(11, 6.5))
    show = [("nominal, no wind", C1), ("95 % headwind + gust", C2), (worst0[0].case.iloc[0], C3),
            (worstl[0].case.iloc[0], C4), (worstw[0].case.iloc[0], GREY)]
    for c, col in show:
        g = Hall[Hall.case == c]
        ax.plot(g.t_s, g.total_deg, color=col, label=c, ls=":" if col == GREY else "-")
    fr = Hall[Hall.case.str.startswith("engine out at design-wind")]
    ax.plot(fr.t_s, fr.total_deg, "D", color=C4, ms=8, mec="#fcfcfb", mew=2,
            label="engine fails at design-wind max q·α (frozen)")
    ax.axhline(LIM, color="#52514e", lw=1.2, ls="--")
    ax.text(2, LIM + 0.1, "5.8° gimbal limit", color="#52514e", fontsize=10)
    ax.set_xlim(0, 160); ax.set_ylim(0, 11)
    ax.set_xlabel("time from liftoff [s]"); ax.set_ylabel("gimbal needed, trim + 0.25° misalignment [deg]")
    tl = BUD[BUD.total_deg <= LIM].sort_values("total_deg").iloc[-1]
    ax.set_title(f"Tightest trimmable case {tl.total_deg:.2f}° of 5.8° (engine out + 95 % wind, steering limits air-relative α)",
                 fontsize=11)
    ax.legend(frameon=False, fontsize=9, loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=2)
    fig.savefig(FIGS / "fig_stability_1_gimbal_budget.png"); plt.close(fig)

    w = np.logspace(-2, 2.5, 3000)
    fig, (a1_, a2_) = plt.subplots(2, 1, figsize=(9, 7), sharex=True)
    for pname, col in (("max q (no wind)", C2), ("max q·alpha (95 % headwind + gust)", C4)):
        p = PT.set_index("point").loc[pname]
        mag, ph = st._mag_phase(w, p.mu_alpha_s2, p.mu_delta_s2, p.Kp, p.Kd_s, LOOP.actuator_bw_rad_s, LOOP.delay_s)
        a1_.semilogx(w / (2 * np.pi), 20 * np.log10(mag), color=col, label=f"{pname}: PM {p.pm_deg:.0f}°, "
                     f"GM −{p.gm_low_dB:.1f} / +{p.gm_high_dB:.1f} dB")
        a2_.semilogx(w / (2 * np.pi), np.degrees(ph), color=col)
    a1_.axhline(0, color="#52514e", lw=1); a2_.axhline(-180, color="#52514e", lw=1)
    a1_.axvline(F_BENDING_HZ, color=GREY, ls=":", lw=1.2); a2_.axvline(F_BENDING_HZ, color=GREY, ls=":", lw=1.2)
    a1_.text(F_BENDING_HZ * 1.05, 25, "1st bending 1.9 Hz\n(structures quick-look,\nnot modelled)", fontsize=8, color=GREY)
    a1_.set_ylabel("|L| [dB]"); a2_.set_ylabel("phase of L [deg]"); a2_.set_xlabel("frequency [Hz]")
    a1_.set_ylim(-40, 40); a2_.set_ylim(-360, -90)
    a1_.set_title("Open loop at max q: PD + 5 Hz actuator + 20 ms delay (assumed)", fontsize=11)
    a1_.legend(frameon=False, fontsize=9)
    fig.savefig(FIGS / "fig_stability_2_bode_maxq.png"); plt.close(fig)

    fig, (b1, b2) = plt.subplots(2, 1, figsize=(9, 7), sharex=True)
    b1.plot(HB.t_s, HB.pm_deg, color=C2, label="phase margin [deg]")
    b1.axhline(30, color="#52514e", ls="--", lw=1.2); b1.text(2, 31, "30° (assumed target)", fontsize=9, color="#52514e")
    b1.set_ylabel("phase margin [deg]"); b1.set_ylim(0, 80)
    b1.set_title("Rigid-body margins along the no-wind stage-1 flight (gains rescheduled each point)", fontsize=11)
    b2.plot(HB.t_s, HB.gm_high_dB, color=C2, label="high-frequency GM (gain may rise)")
    b2.plot(HB.t_s, np.minimum(HB.gm_low_dB, 40), color=C4, label="low-frequency GM (gain may drop; aero)")
    b2.axhline(6, color="#52514e", ls="--", lw=1.2); b2.text(2, 6.5, "6 dB (assumed target)", fontsize=9, color="#52514e")
    b2.set_ylabel("gain margin [dB] (capped at 40)"); b2.set_xlabel("time from liftoff [s]"); b2.set_ylim(0, 42)
    b2.legend(frameon=False, fontsize=9, loc="upper right")
    fig.savefig(FIGS / "fig_stability_3_margins_vs_time.png"); plt.close(fig)

    fig, (c1, c2) = plt.subplots(2, 1, figsize=(9, 7), sharex=True)
    c1.plot(tt, rr["theta_deg"], color=C4, label="attitude error")
    c1.axhspan(-2, 2, color=GREY, alpha=0.12, lw=0); c1.text(17, 1.6, "±2° (EXAMPLE criterion, Tiers tab)", fontsize=9,
                                                             color="#52514e")
    c1.set_ylabel("attitude error [deg]")
    c1.set_title(f"95 % headwind + 9 m/s gust ({worst_g.split('gust ')[-1]}), gain-scheduled PD, rigid body", fontsize=11)
    c2.plot(tt, np.abs(rr["delta_deg"]), color=C2, label="|gimbal|")
    c2.axhline(LIM, color="#52514e", ls="--", lw=1.2); c2.text(17, LIM + 0.1, "5.8° limit", fontsize=9, color="#52514e")
    c2.set_ylabel("|gimbal| [deg]"); c2.set_xlabel("time from liftoff [s]"); c2.set_ylim(0, 7)
    fig.savefig(FIGS / "fig_stability_4_wind_response.png"); plt.close(fig)
    print(f"done in {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
