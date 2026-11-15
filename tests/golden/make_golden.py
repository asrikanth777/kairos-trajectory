"""One-off: capture reference numbers from the notebook-based Stage2Sim (pre-refactor) into stage2sim_golden.json.

Run once from the repo root, on commit 4ccda6c (before the ascent moved into src/kairos):

    PYTHONPATH=src python tests/golden/make_golden.py

The refactored modules must reproduce these numbers (tests/test_golden.py). This script uses the old notebook path
(kairos.engine_out.load_stage2sim), removed in the refactor: it only runs on commit 4ccda6c. The JSON is the record.
Fixed-kick cases use the notebook's baseline kick KICK so they don't depend on an optimiser.
"""
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
NB = ROOT / "notebooks" / "AE443_Stage2Sim.ipynb"


def f(x):
    """JSON-safe floats (arrays -> lists)."""
    a = np.asarray(x, float)
    return a.tolist() if a.ndim else float(a)


def asc_summary(R):
    H = R["H"]
    return dict(kick=f(R["kick"]), th0=f(R["th0"]), k=f(R["k"]), t_burn=f(R["t_burn"]), m_ins=f(R["m_ins"]),
                dv_avail=f(R["dv_avail"]), dv_req=f(R["dv_req"]), margin=f(R["margin"]), oop=f(R["oop"]),
                maxq=f(R["maxq"]), y0=f(R["y0"]), y=f(R["y"]), t_sw=f(H["t_sw"]), t_bo=f(H["t_bo"]),
                meco=f(H["y"]) if "y" in H else None, n_s1=len(H["t"]), n_s2=len(R["hist"]))


def main():
    from kairos import engine_out as eo, engine_out_steer as es, dispersions as dsp, tanks
    g = eo.load_stage2sim(NB, stop_key="SENS")
    K = g["KICK"]
    out = dict(source="notebooks/AE443_Stage2Sim.ipynb at commit 4ccda6c", KICK=K)

    # baseline flight, liftoff -> separation
    B = g["B"]
    out["baseline"] = asc_summary(B)
    out["flight"] = {k: f(g[k]) for k in ("t_jett", "h_jett", "FAIR_T2_BASE", "phi_imp", "phi_ign", "t_coast", "t_tmi",
                                          "t_ign_s2", "t_seco", "t_tmi_ign", "t_tmi_thr", "t_teco", "t_sep", "loss_fb",
                                          "mrg", "mrg_res", "reserve", "a_end", "y_end")}
    out["flight"]["y_tmi_ign"] = f(g["h_tmi"][0, 1:6])
    out["flight"]["n_tmi"] = len(g["h_tmi"])
    # loss budget (Stage2Sim §8)
    H, veh = B["H"], B["veh"]
    out["losses_s1"] = f(g["s1_losses"](H, veh))
    out["losses_s2"] = f(g["powered_losses"](B["hist"], g["T2"]))
    out["losses_tmi"] = f(g["powered_losses"](g["h_tmi"], g["T2"]))

    # fixed-kick variants (the notebook's own mechanisms: globals and vehicle())
    var = {}
    def run(name, fn):
        var[name] = asc_summary(fn())
    run("isp2_x0.98", lambda: _scaled(g, "c2", 0.98, lambda: g["ascent"](K)))
    run("thr1_x1.05", lambda: _scaled(g, "T1", 1.05, lambda: g["ascent"](K)))
    run("m_extra_547", lambda: g["ascent"](K, veh=g["vehicle"](m_extra=547.0)))
    v = g["vehicle"](); v["m0_1"] += 1608.0; v["mf_1"] += 1608.0
    run("dry1_1608", lambda: g["ascent"](K, veh=v))
    run("cap_5g", lambda: g["ascent"](K, veh=g["vehicle"](a_cap_g=5.0)))
    run("h_200km", lambda: g["ascent"](K, h_tgt=200e3))
    run("c3_11", lambda: g["ascent"](K, c3=11.0))
    cd0 = g["CD_FN"]
    g["CD_FN"] = lambda M: 1.2 * cd0(M)
    try:
        run("cd_x1.2", lambda: g["ascent"](K))
    finally:
        g["CD_FN"] = cd0
    g["CD_FN"] = g["cd_const"]
    try:
        run("cd_const_0.2", lambda: g["ascent"](K))
    finally:
        g["CD_FN"] = cd0
    g["ATM"] = g["atm_exp8500"]
    try:
        run("atm_exp8500", lambda: g["ascent"](K))
    finally:
        g["ATM"] = g["atm_us76"]
    g["FAIR_M"], g["FAIR_T2"] = 1500.0, g["FAIR_T2_BASE"]
    try:
        run("fairing_1500", lambda: g["ascent"](K))
    finally:
        g["FAIR_M"], g["FAIR_T2"] = 0.0, None
    g["FRAME"] = "earth"
    try:
        run("frame_earth", lambda: g["ascent"](K))
    finally:
        g["FRAME"] = "inertial"
    eo.set_case(g, 57.3)
    try:
        run("inc_57.3", lambda: g["ascent"](K))
    finally:
        eo.set_case(g, 54.6)
    out["variants"] = var

    # optimisers
    Rb = g["best"]()
    out["best_bounded"] = dict(kick=f(Rb["kick"]), margin=f(Rb["margin"]))
    out["sens_s9"] = {k: dict(kick=f(v["kick"]), margin=f(v["margin"]), maxq=f(v["maxq"])) for k, v in g["SENS"].items()}
    Re, ke = eo.best_kick(g)
    out["eo_best_kick_nominal"] = dict(kick=f(ke), dv_avail=f(Re["dv_avail"]))

    # engine-out, fixed kick
    eo_out = {}
    for tf in (30.0, 60.0, 120.0):
        R = eo.run(g, K, t_fail=tf)
        eo_out[f"t_fail_{tf:g}"] = None if R is None else asc_summary(R)
    out["engine_out"] = eo_out
    out["eo_event_times_60"] = f(eo.s1_event_times(g, g["vehicle"](), 60.0, 2 / 3))
    out["eo_summarize_60"] = {k: v for k, v in eo.summarize(g, eo.run(g, K, t_fail=60.0), K, 8.43).items()}

    # steered engine-out
    g["KICK_CASE"] = K
    st = {}
    cases = dict(knots_qa200=dict(kind="knots", params=(10.0, 10.0, 10.0), qa_max=200.0, alpha_max=20.0),
                 lintan=dict(kind="lintan", params=(60.0, 1.0), qa_max=None),
                 rate=dict(kind="rate", params=(0.25, 60.0), qa_max=None),
                 knots_nf_rate_detect=dict(kind="knots", params=(8.0, 8.0, 8.0), qa_max=None, alpha_max=30.0,
                                           normal_force=True, alpha_rate=5.0, t_detect=2.0))
    for name, c in cases.items():
        R, Hs = es.fly(g, 60.0, **c)
        st[name] = dict(s1_end=f(Hs["y"]), max_alpha=f(np.max(np.abs(Hs["alpha_deg"]))),
                        max_qalpha=f(np.max(Hs["qalpha_kPa_deg"])), n=len(Hs["t"]),
                        asc=None if R is None else asc_summary(R),
                        loss=es.loss_budget(g, Hs, g["vehicle"]()))
    del g["KICK_CASE"]
    out["steered"] = st

    # dispersions: one sample through perturbed()
    s = dict(isp1=0.01, isp2=-0.012, thr1=0.03, thr2=-0.02, cd=0.1, dry1=0.05, dry2=-0.04)
    with dsp.perturbed(g, s) as v:
        R = eo.run(g, K, veh=v)
    out["dispersion_sample"] = dict(sample=s, asc=asc_summary(R))

    # tank head history (tanks.history on the notebook run)
    T = tanks.load_tables(ROOT / "data" / "inputs")
    df = tanks.history(g, T, dt=0.5)
    out["tanks_peaks"] = tanks.peaks(df, g["g0"]).round(9).to_dict(orient="list")

    p = Path(__file__).with_name("stage2sim_golden.json")
    p.write_text(json.dumps(out, indent=1, default=float))
    print(f"wrote {p} ({p.stat().st_size / 1e3:.0f} kB)")


def _scaled(g, key, factor, fn):
    s = g[key]
    g[key] = s * factor
    try:
        return fn()
    finally:
        g[key] = s


if __name__ == "__main__":
    main()
