"""Shared tables (src/kairos/tmi.py <- results/AE443_tables.json <- scripts/gen_tables.py)."""
from pathlib import Path

import numpy as np
import pytest

from kairos import tmi

ROOT = Path(__file__).resolve().parents[1]


def test_fb_loss_table_shape_and_clamp():
    c3, loss = tmi.FB_C3_KM2S2, tmi.FB_LOSS_MS
    assert np.all(np.diff(c3) > 0) and np.all(np.diff(loss) > 0)          # longer burn at higher C3 -> more loss
    assert tmi.fb_loss(c3[0] - 1) == pytest.approx(loss[0]) and tmi.fb_loss(c3[-1] + 1) == pytest.approx(loss[-1])
    np.testing.assert_allclose(tmi.fb_loss(np.array(c3)), loss)
    np.testing.assert_allclose(loss, (0.754, 0.789, 0.825), atol=0.006)   # 12-10 basis (12-04: 0.795/0.832/0.869; Charlie 0.83/0.87/0.91)


def test_dv_avail_table_matches_daily_csv():
    """The LaunchPeriod daily CSV was made from this table (catches a table regenerated without re-running it)."""
    import pandas as pd
    d = pd.read_csv(ROOT / "results" / "AE443_LaunchPeriod_daily.csv")
    d = d[d.in_period]
    np.testing.assert_allclose(tmi.dv_avail(d.inc_deg.to_numpy()), d.dv_avail_ms.to_numpy(), atol=0.11)
    assert np.isnan(tmi.dv_avail(60.0))


def test_tables_match_the_model_at_the_baseline():
    """Table entries at the baseline inclination and C3 equal a fresh run of the model (not a circular check)."""
    from kairos import flight
    F = flight.baseline()
    i = tmi.DV_AVAIL_INC_DEG.index(54.6)
    assert tmi.DV_AVAIL_MS[i] == pytest.approx(F["B"]["dv_avail"], abs=0.05)   # kick_scan vs §5 kick: flat optimum
    assert tmi.fb_loss(F["mis"].c3_km2s2) == pytest.approx(F["loss_fb"], abs=1e-6)


@pytest.mark.slow
def test_dv_avail_regenerates():
    """One off-baseline inclination re-flown with the generator's own function."""
    import sys
    sys.path.insert(0, str(ROOT / "scripts"))
    from gen_tables import dv_avail_at
    inc, dv, _ = dv_avail_at(43.0)
    assert dv == pytest.approx(tmi.dv_avail(43.0), abs=1e-6)
