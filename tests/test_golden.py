"""The refactored ascent (kairos.vehicle / mission / stage1 / stage2 / ascent / flight) reproduces the numbers of the
notebook-based Stage2Sim it replaced (tests/golden/stage2sim_golden.json, made by tests/golden/make_golden.py on
commit 4ccda6c). Same algorithm and steps, so agreement is to rounding, not "close enough".

The notebook used the HW7 Earth (mu 3.986e14, R 6378 km). The baseline moved to WGS-84 on 2026-11-18, so this file pins
legacy_mission(earth=HW7), and since the pad moved to LC-48 on 2026-11-24 also lat_deg = 28.447 (LC-39A): it checks the
algorithm, not the baseline numbers. Since 2026-12-04 it also pins charlie_vehicle() (Charlie's sizing), not the
mass-budget baseline. The JSON cannot be regenerated (make_golden.py
only runs on 4ccda6c)."""
import json
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from kairos import ascent, flight, losses
from kairos.constants import HW7
from kairos.mission import Mission, legacy_mission
from kairos.pad import LC39A_LAT_GC
from kairos.vehicle import charlie_vehicle

ROOT = Path(__file__).resolve().parents[1]
G = json.loads((ROOT / "tests" / "golden" / "stage2sim_golden.json").read_text())
K = G["KICK"]
VEH, MIS = charlie_vehicle(), legacy_mission(earth=HW7, pitchover=None, lat_deg=LC39A_LAT_GC)   # the notebook's Earth,
                                                                                      # instant kick and pad (LC-39A)


def close(a, b, rtol=1e-9, atol=1e-6):
    np.testing.assert_allclose(np.asarray(a, float), np.asarray(b, float), rtol=rtol, atol=atol)


def check_asc(R, g, rtol=1e-9):
    for k in ("th0", "k", "t_burn", "m_ins", "dv_avail", "dv_req", "margin", "oop", "maxq", "y0", "y"):
        close(R[k], g[k], rtol=rtol)
    close(R["H"]["t_sw"], g["t_sw"], rtol=rtol); close(R["H"]["t_bo"], g["t_bo"], rtol=rtol)
    if g["meco"] is not None:
        close(R["H"]["y"], g["meco"], rtol=rtol)
    assert len(R["H"]["t"]) == g["n_s1"] and len(R["hist"]) == g["n_s2"]


def test_baseline_ascent():
    check_asc(ascent.fly(VEH, MIS, K), G["baseline"])


def variant(name):
    v, m = VEH, MIS
    return {"isp2_x0.98": (v.scaled(isp2=0.98), m), "thr1_x1.05": (v.scaled(thr1=1.05), m),
            "m_extra_547": (v.with_mass(s2_kg=547.0), m), "dry1_1608": (v.with_mass(s1_kg=1608.0), m),
            "cap_5g": (replace(v, a_cap_g=5.0), m), "h_200km": (v, m.replace(h_target_m=200e3)),
            "c3_11": (v, m.replace(c3_km2s2=11.0)), "cd_x1.2": (v.scaled(cd=1.2), m),
            "cd_const_0.2": (replace(v, aero=replace(v.aero, cd_const=0.2)), m),
            "atm_exp8500": (v, m.replace(atm="exp8500")),
            "fairing_1500": (v.with_fairing(1500.0, G["flight"]["FAIR_T2_BASE"]), m),
            "frame_earth": (v, m.replace(frame="earth")), "inc_57.3": (v, m.replace(inc_deg=57.3))}[name]


@pytest.mark.parametrize("name", sorted(G["variants"]))
def test_fixed_kick_variants(name):
    v, m = variant(name)
    check_asc(ascent.fly(v, m, K), G["variants"][name])


def test_baseline_flight_timeline_and_losses():
    F = flight.baseline(VEH, MIS)
    assert F["KICK"] == K
    for k, g in G["flight"].items():
        if k == "n_tmi":
            assert len(F["h_tmi"]) == g
        else:
            close(F[k], g)
    close(losses.stage1(F["H"], VEH, MIS), G["losses_s1"])
    close(losses.powered(F["B"]["hist"], VEH, MIS), G["losses_s2"])
    close(losses.powered(F["h_tmi"], VEH, MIS), G["losses_tmi"])


@pytest.mark.slow
def test_section9_sensitivity_rows():
    """Stage2Sim §9 rows: bounded kick search warm-started from the baseline guidance."""
    gs = flight.baseline_guess(VEH, MIS)
    rows = {"cap 4.5 g": (replace(VEH, a_cap_g=4.5), MIS), "cap 5.0 g": (replace(VEH, a_cap_g=5.0), MIS),
            "cap 6.0 g (baseline)": (VEH, MIS), "adapter outside (+400 kg)": (VEH.with_mass(s2_kg=400.0), MIS),
            "payload + adapter outside (+4,713 kg)": (VEH.with_mass(s2_kg=4713.0), MIS),
            "185 km": (VEH, MIS.replace(h_target_m=185e3)), "200 km": (VEH, MIS.replace(h_target_m=200e3)),
            "220 km": (VEH, MIS.replace(h_target_m=220e3)), "250 km (baseline)": (VEH, MIS),
            "300 km": (VEH, MIS.replace(h_target_m=300e3)),
            "old drag model: constant C_D 0.2": (replace(VEH, aero=replace(VEH.aero, cd_const=0.2)), MIS),
            "previous model: Earth-relative stage 1": (VEH, MIS.replace(frame="earth"))}
    for name, (v, m) in rows.items():
        b = (0.9, 1.7) if m.frame == "earth" else (1.0, 1.8)
        R = ascent.kick_bounded(v, m, bounds=b, guess=gs)
        g = G["sens_s9"][name]
        close(R["margin"], g["margin"], rtol=1e-8)
        close(R["kick"], g["kick"], rtol=1e-6)


@pytest.mark.slow
def test_optimisers():
    R = ascent.kick_bounded(VEH, MIS, guess=flight.baseline_guess(VEH, MIS))
    close(R["kick"], G["best_bounded"]["kick"], rtol=1e-6); close(R["margin"], G["best_bounded"]["margin"], rtol=1e-8)
    R, k = ascent.kick_scan(VEH, MIS, guess=flight.baseline_guess(VEH, MIS))
    g = G["eo_best_kick_nominal"]
    close(k, g["kick"], rtol=1e-6); close(R["dv_avail"], g["dv_avail"], rtol=1e-8)


def test_engine_out_fixed_kick():
    from kairos import engine_out as eo
    for key, g in G["engine_out"].items():
        R = eo.run(VEH, MIS, K, t_fail=float(key.split("_")[-1]), guess=flight.baseline_guess(VEH, MIS))
        if g is None:
            assert R is None
        else:
            check_asc(R, g)
    close(eo.s1_event_times(VEH, 60.0, 2 / 3), G["eo_event_times_60"])
    s = eo.summarize(eo.run(VEH, MIS, K, t_fail=60.0, guess=flight.baseline_guess(VEH, MIS)), K, 8.43, MIS)
    assert s == G["eo_summarize_60"]


STEER = dict(knots_qa200=dict(kind="knots", params=(10.0, 10.0, 10.0), qa_max=200.0, alpha_max=20.0),
             lintan=dict(kind="lintan", params=(60.0, 1.0), qa_max=None),
             rate=dict(kind="rate", params=(0.25, 60.0), qa_max=None),
             knots_nf_rate_detect=dict(kind="knots", params=(8.0, 8.0, 8.0), qa_max=None, alpha_max=30.0,
                                       normal_force=True, alpha_rate=5.0, t_detect=2.0))


@pytest.mark.parametrize("name", sorted(STEER))
def test_steered_engine_out(name):
    from kairos import engine_out_steer as es
    from kairos.steering import Steering
    g = G["steered"][name]
    R, H = es.fly(VEH, MIS, K, 60.0, Steering(**STEER[name]), guess=flight.baseline_guess(VEH, MIS))
    close(H["y"], g["s1_end"]); assert len(H["t"]) == g["n"]
    close(np.max(np.abs(H["alpha_deg"])), g["max_alpha"]); close(np.max(H["qalpha_kPa_deg"]), g["max_qalpha"])
    if g["asc"] is None:
        assert R is None
    else:
        check_asc(R, g["asc"])
    L = es.loss_budget(H, VEH, MIS)
    for k, v in g["loss"].items():
        close(L[k], v, atol=1e-6)


def test_dispersion_sample():
    from kairos import dispersions as dsp
    from kairos import engine_out as eo
    g = G["dispersion_sample"]
    R = eo.run(VEH, MIS, K, veh=None, guess=flight.baseline_guess(VEH, MIS)) if False else \
        ascent.try_fly(dsp.perturb(VEH, g["sample"]), MIS, K, guess=flight.baseline_guess(VEH, MIS))
    check_asc(R, g["asc"], rtol=1e-8)


def test_tank_peaks():
    import pandas as pd
    from kairos import tanks
    T = tanks.load_tables(ROOT / "data" / "inputs")
    P = tanks.peaks(tanks.history(flight.baseline(VEH, MIS), T, dt=0.5)).round(9)
    ref = pd.DataFrame(G["tanks_peaks"])
    for c in ref.columns:
        if ref[c].dtype.kind in "fi":
            close(P[c].to_numpy(), ref[c].to_numpy(), rtol=1e-8)
        else:
            assert list(P[c]) == list(ref[c])
