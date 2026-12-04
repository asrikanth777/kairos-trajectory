"""Stage-1 impact footprint (kairos.s1_footprint)."""
import numpy as np
import pandas as pd
import pytest

from kairos import iip, s1_footprint as fp
from kairos.mission import Mission
from kairos.vehicle import baseline_vehicle
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_nominal_matches_iip_daily():
    """Nominal MECO IIP on Apr 6 matches the stored IIP trace (same model, turn rounded to 4 dp there)."""
    d = pd.read_csv(ROOT / "results" / "AE443_IIP_daily.csv").set_index("date").loc["2033-04-06"]
    r = fp.meco_iip(baseline_vehicle(), Mission(inc_deg=float(d.inc_deg)), float(d.turn))
    assert iip.gc_distance_km(r["lat_gd_deg"], r["lon_deg"], d.meco_iip_lat_deg, d.meco_iip_lon_deg) < 1.0
    assert r["downrange_km"] == pytest.approx(d.meco_iip_downrange_km, abs=1.0)


def test_zero_sample_is_nominal():
    mis, veh = Mission(inc_deg=54.6), baseline_vehicle()
    a = fp.meco_iip(veh, mis, 0.5948)
    b = fp.sample_iip(veh, mis, {}, 0.5948)
    assert a["lat_gd_deg"] == b["lat_gd_deg"] and a["lon_deg"] == b["lon_deg"]


def test_offsets_downrange_axis():
    """A point farther along the pad -> nominal great circle has positive downrange, ~zero crossrange."""
    pad = np.array(iip.PAD_GD)
    nom = (38.77, -70.97)
    # point 1 % farther along the same direction (small-angle extrapolation)
    far = (nom[0] + 0.01 * (nom[0] - pad[0]), nom[1] + 0.01 * (nom[1] - pad[1]))
    dr, cr = fp.offsets_km(far[0], far[1], *nom)
    assert dr > 10 and abs(cr) < 0.1 * dr
    # right of track (south-east of a north-east track) is positive crossrange
    dr2, cr2 = fp.offsets_km(nom[0] - 0.1, nom[1] + 0.1, *nom)
    assert cr2 > 0


def test_footprint_stats_gaussian():
    rng = np.random.default_rng(1)
    dr, cr = rng.normal(0, 10, 200000), rng.normal(0, 2, 200000)
    s = fp.footprint_stats(dr, cr)
    k = np.sqrt(-2 * np.log(1 - 0.9973))
    assert s["dr_sd_km"] == pytest.approx(10, rel=0.01)
    assert s["ell_major_km"] == pytest.approx(10 * k, rel=0.01)
    assert s["ell_minor_km"] == pytest.approx(2 * k, rel=0.01)
