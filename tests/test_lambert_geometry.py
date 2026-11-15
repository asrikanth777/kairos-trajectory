"""Lambert solver and launch-time geometry moved from the notebooks (src/kairos/lambert.py, launch_geometry.py)."""
import numpy as np
import pandas as pd
import pytest
from pathlib import Path

from kairos.lambert import lambert, transfer_angle

AU, MU_SUN = 1.495978707e8, 1.32712440018e11


def test_curtis_example_5_2():
    v1, v2 = lambert(np.array([5000., 10000., 2100.]), np.array([-14600., 2500., 7000.]), 3600.0, 398600.0)
    np.testing.assert_allclose(v1, [-5.9925, 1.9254, 3.2456], atol=1e-3)
    np.testing.assert_allclose(v2, [-3.3125, -4.1966, -0.38529], atol=1e-3)


def test_near_hohmann_earth_mars():
    r1 = np.array([AU, 0, 0])
    r2 = 1.524 * AU * np.array([np.cos(np.radians(179)), np.sin(np.radians(179)), 0])
    tof = np.pi * np.sqrt(((1 + 1.524) * AU / 2)**3 / MU_SUN)
    v1, _ = lambert(r1, r2, tof, MU_SUN)
    assert np.linalg.norm(v1) - np.sqrt(MU_SUN / AU) == pytest.approx(2.946, abs=0.002)


def test_transfer_angle_retrograde_branch():
    assert transfer_angle(np.array([1., 0, 0]), np.array([0., 1, 0])) == pytest.approx(np.pi / 2)
    assert transfer_angle(np.array([1., 0, 0]), np.array([0., -1, 0])) == pytest.approx(3 * np.pi / 2)


def test_planes_containing_tangent_and_two_solutions():
    from kairos import launch_geometry as lg
    one = lg.planes_containing(270.0, -54.6, 54.6)
    assert len(one) == 1
    two = lg.planes_containing(270.0, -40.0, 54.6)
    assert len(two) == 2
    s = lg.asymptote_unit(270.0, -40.0)
    i = np.radians(54.6)
    for raan, u in two:   # asymptote lies in each plane, at argument of latitude u
        O, uu = np.radians(raan), np.radians(u)
        h = np.array([np.sin(O) * np.sin(i), -np.cos(O) * np.sin(i), np.cos(i)])
        n, w = np.array([np.cos(O), np.sin(O), 0.0]), np.cross(h, [np.cos(O), np.sin(O), 0.0])
        assert abs(h @ s) < 1e-9
        np.testing.assert_allclose(np.cos(uu) * n + np.sin(uu) * w, s, atol=1e-9)
    with pytest.raises(ValueError):
        lg.planes_containing(270.0, -60.0, 54.6)


def test_launch_time_reproduces_daily_csv():
    """launch_opportunities with the CSV asymptote reproduces the CSV launch time (Apr 6, May 9) within 2 s."""
    from kairos import launch_geometry as lg
    d = pd.read_csv(Path(__file__).resolve().parents[1] / "results" / "AE443_LaunchPeriod_daily.csv").set_index("date")
    r_p, mu = 6378.137 + 250.0, 398600.4418
    for date in ("2033-04-06", "2033-05-09"):
        r = d.loc[date]
        nu = np.degrees(np.arccos(-1 / (1 + r_p * r.C3_km2s2 / mu)))
        ops = lg.launch_opportunities(date, r.RLA_deg, r.DLA_deg, nu)
        ne = [o for o in ops if o["pass_"] == "NE"]
        h, m, s = map(int, r.launch_UTC.split(":"))
        target = h + m / 60 + s / 3600
        assert min(abs(o["ut_h"] - target) for o in ne) * 3600 < 2.0, date


def test_transfer_handbook_case():
    """2033-04-06 / 178 d (Burke et al. P1): C3 8.413, DLA -54.92, RLA 270.0, v_inf,arr 3.956 (LaunchPeriod check P1)."""
    import datetime as dtm
    from kairos import transfer
    t = transfer.traj(transfer.jd_tdb(dtm.datetime(2033, 4, 6)), 178)
    assert t["C3"] == pytest.approx(8.413, abs=0.002) and t["DLA"] == pytest.approx(-54.92, abs=0.01)
    assert t["RLA"] == pytest.approx(270.0, abs=0.06) and t["varr"] == pytest.approx(3.956, abs=0.002)


def test_transfer_reproduces_daily_csv_row():
    """Apr 28 row: Lambert at the CSV launch time with the CSV TOF reproduces C3 / DLA / RLA to the printed digits."""
    import datetime as dtm
    from kairos import transfer
    d = pd.read_csv(Path(__file__).resolve().parents[1] / "results" / "AE443_LaunchPeriod_daily.csv").set_index("date")
    r = d.loc["2033-04-28"]
    t = transfer.traj(transfer.jd_utc(dtm.datetime.fromisoformat(f"2033-04-28T{r.launch_UTC}")), int(r.tof_d))
    assert t["C3"] == pytest.approx(r.C3_km2s2, abs=6e-4) and t["DLA"] == pytest.approx(r.DLA_deg, abs=6e-4)
    assert t["RLA"] == pytest.approx(r.RLA_deg, abs=6e-4)
