"""TMI finite-burn loss (src/kairos/tmi.py): the table AE443_LaunchPeriod and the engine-out code share."""
import numpy as np
import pytest

from kairos.tmi import fb_loss


def test_fb_loss_table_points_and_clamp():
    assert fb_loss(8.43) == pytest.approx(0.83) and fb_loss(10.955) == pytest.approx(0.91)
    assert fb_loss(9.7) == pytest.approx(0.87)
    assert fb_loss(12.0) == pytest.approx(0.91) and fb_loss(8.0) == pytest.approx(0.83)
    np.testing.assert_allclose(fb_loss(np.array([8.43, 11.0])), [0.83, 0.91])


def test_dv_avail_table_matches_daily_csv():
    """kairos.tmi.dv_avail reproduces the dv_avail_ms column of the LaunchPeriod daily CSV (same table)."""
    import pandas as pd
    from pathlib import Path
    from kairos.tmi import dv_avail
    d = pd.read_csv(Path(__file__).resolve().parents[1] / "results" / "AE443_LaunchPeriod_daily.csv")
    d = d[d.in_period]
    np.testing.assert_allclose(dv_avail(d.inc_deg.to_numpy()), d.dv_avail_ms.to_numpy(), atol=0.11)
    assert np.isnan(dv_avail(60.0))
