"""Vehicle geometry from the CDR sizing run (src/kairos/geometry.py) against the run's own files."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from kairos import geometry as G
from kairos import tanks

CDR = Path(__file__).resolve().parents[1] / "data" / "inputs" / "CDR_geometry_2026-12-10"
RHO = tanks.RHO


@pytest.fixture(scope="module")
def cdr():
    return dict(tank=json.loads((CDR / "tank_selected.json").read_text()),
                stab=json.loads((CDR / "stability_results.json").read_text()),
                eng=json.loads((CDR / "engine_locations.json").read_text()),
                comp=pd.read_csv(CDR / "mass_property_components.csv"))


def test_inputs_match_files(cdr):
    for i, st in enumerate(("S1", "S2")):
        t = cdr["tank"][i]
        assert G.BARREL_M[f"{st}_CH4"] == t["fuel_barrel_length"]
        assert G.BARREL_M[f"{st}_LOX"] == t["oxidizer_barrel_length"]
        assert t["tank_diameter"] == G.D_M and t["head_depth"] == G.HEAD_M
        assert (t["forward_fluid"], t["aft_fluid"], t["common_bulkhead_count"]) == ("oxidizer", "fuel", 1)
        assert G.tank_stack_m(st) == pytest.approx(t["tank_stack_length"], abs=1e-9)
        assert G.tank_volume_m3(f"{st}_CH4") == pytest.approx(t["fuel_required_tank_volume"], rel=1e-12)
        assert G.tank_volume_m3(f"{st}_LOX") == pytest.approx(t["oxidizer_required_tank_volume"], rel=1e-12)
    s = cdr["stab"]
    assert G.STACK_M == pytest.approx(s["vehicle_height_m"], abs=1e-9)
    assert G.S2_BASE_Y_M == pytest.approx(s["stage_base_y_m"][1], abs=1e-9)
    assert [G.S1_BODY_M, G.S2_BODY_M] == pytest.approx(s["stage_body_lengths_m"], abs=1e-9)
    assert G.FAIRING_BASE_Y_M == pytest.approx(s["fairing_base_y_m"], abs=1e-9)
    assert G.NOSE_LEN_M == s["nose_length_m"] and G.X_CP_NOSE_M == s["cp_x_from_nose_m"]
    r = [e["radius_m"] for e in cdr["eng"]["stages"][0]["engines"]]
    assert len(r) == 3 and np.allclose(r, G.RING_R_M)


@pytest.mark.parametrize("fname,st", [("stage1_burn_fluid_columns.csv", "S1"), ("stage2_ascent_fluid_columns.csv", "S2"),
                                      ("stage2_tmi_fluid_columns.csv", "S2")])
def test_tables_reproduce_cdr_fluid_columns(fname, st):
    """h(V) from the tank dimensions matches the CDR run's fluid-column tables to < 0.1 mm."""
    d = pd.read_csv(CDR / fname)
    for p, vc, hc in (("CH4", "fuel_volume_m3", "fuel_column_height_m"), ("LOX", "oxidizer_volume_m3",
                                                                            "oxidizer_column_height_m")):
        V, h = G.table(f"{st}_{p}")
        assert np.abs(np.interp(d[vc], V, h) - d[hc]).max() < 1e-4, (fname, p)


def test_tables_monotonic_and_full():
    for k, (V, h) in G.tables().items():
        assert V[0] == 0.0 and h[0] == 0.0 and (np.diff(V) > 0).all() and (np.diff(h) > 0).all(), k
        assert V[-1] == pytest.approx(G.tank_volume_m3(k), abs=1e-4)
        assert tanks.barrel((V, h))[2] == pytest.approx(G.A_M2, rel=1e-5)   # barrel() run includes near-junction dome cells


def test_exact_formulas_vs_quadrature():
    """Closed-form V(z), M(z) against trapezoid quadrature of the cross-section, every tank, fine grid."""
    for k in G.BARREL_M:
        z = np.linspace(0.0, G.tank_height_m(k), 200001)
        A = G._area(k, z)
        V = np.r_[0.0, np.cumsum(0.5 * (A[1:] + A[:-1]) * np.diff(z))]
        M = np.r_[0.0, np.cumsum(0.5 * (A[1:] * z[1:] + A[:-1] * z[:-1]) * np.diff(z))]
        Ve, Me = G._vm(k, z)
        assert np.abs(Ve - V).max() < 1e-6 and np.abs(Me - M).max() < 1e-5, k
    assert G._cap(G.HEAD_M) == pytest.approx(2 / 3 * G.A_M2 * G.HEAD_M, rel=1e-14)


def test_liquid_centroids_match_cdr(cdr):
    c = cdr["comp"]
    ign = c[(c.configuration == "stage1_stack") & (c.state == "ignition")]
    for st, comp, tank in ((1, "fuel", "S1_CH4"), (1, "oxidizer", "S1_LOX"), (2, "fuel", "S2_CH4"),
                           (2, "oxidizer", "S2_LOX")):
        r = ign[(ign.stage == st) & (ign.component == comp)].iloc[0]
        assert G.liquid_cg_y_m(tank, r.mass_kg / RHO[tank]) == pytest.approx(r.y_from_vehicle_base_m, abs=1e-3)
    dry = ign[ign.component == "stage_dry_mass"].set_index("stage").y_from_vehicle_base_m
    assert G.DRY_CG_FRAC[0] * G.S1_BODY_M == pytest.approx(dry[1], abs=1e-9)
    assert G.S2_BASE_Y_M + G.DRY_CG_FRAC[1] * G.S2_BODY_M == pytest.approx(dry[2], abs=1e-9)


def test_cg_reproduces_cdr_stack(cdr):
    """CDR masses through our component model: ignition CG as the CDR run (37.497 m, final run 2026-12-10); at burnout
    the CDR run also carries 1,447 kg of ullage/autogenous gas, which our geometry model does not place: adding it
    back gives its 22.163 m."""
    from kairos.vehicle import Stage, Vehicle, baseline_vehicle
    b = baseline_vehicle()
    v = Vehicle(s1=Stage(339660.3015433447, 14758.0, b.s1.engine), s2=Stage(110336.73246926749, 9620.0, b.s2.engine),
                payload_kg=4313.0, adapter_kg=0.0)
    snaps = {s["state"]: s for s in cdr["stab"]["snapshots"] if s["configuration"] == "stage1_stack"}
    x, m = G.cg_stage1_burn(v, [0.0, 1.0])
    assert x[0] == pytest.approx(snaps["ignition"]["cg_x_from_nose_m"], abs=0.01)
    c = cdr["comp"]
    bo = c[(c.configuration == "stage1_stack") & (c.state == "ideal_burnout")]
    extra = bo[bo.component.str.contains("ullage|autogenous")]
    y = (m[1] * (G.STACK_M - x[1]) + (extra.mass_kg * extra.y_from_vehicle_base_m).sum()) / (m[1] + extra.mass_kg.sum())
    assert G.STACK_M - y == pytest.approx(snaps["ideal_burnout"]["cg_x_from_nose_m"], abs=0.01)
    assert m[1] + extra.mass_kg.sum() == pytest.approx(snaps["ideal_burnout"]["mass_kg"], rel=1e-9)


def test_baseline_cg_curve():
    """Budget vehicle: the CG moves forward non-linearly (little until ~30 % used, then fast as the aft fuel and the
    low LOX column empty)."""
    f, x = G.cg_curve()
    assert x[0] == pytest.approx(37.48, abs=0.01) and x[-1] == pytest.approx(21.99, abs=0.01)   # 472.2 kg fairing (37.49 / 22.02 with 175 kg)
    assert np.all(np.diff(x[f > 0.1]) < 0)
    assert np.interp(0.4, f, x) > x[0] + 0.4 * (x[-1] - x[0]) + 4.0   # well forward of linear at max q


def test_upper_stack_length():
    assert G.UPPER_STACK_LEN_M == pytest.approx(16.3037 + 8.515, abs=1e-3)
