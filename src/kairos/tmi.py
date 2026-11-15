"""Shared lookup tables generated from the ascent model: TMI finite-burn loss vs C3, stage-2 Δv available vs parking
inclination. Used by AE443_LaunchPeriod, the engine-out notebooks and scripts.

The numbers live in results/AE443_tables.json, written by scripts/gen_tables.py (never typed in by hand). Re-run that
script after any change to the vehicle or the ascent model.
"""
import json
from pathlib import Path

import numpy as np

TABLES_JSON = Path(__file__).resolve().parents[2] / "results" / "AE443_tables.json"


def _load():
    if not TABLES_JSON.exists():
        raise FileNotFoundError(f"{TABLES_JSON} missing: run python scripts/gen_tables.py")
    return json.loads(TABLES_JSON.read_text())


_T = None


def _tables():
    global _T
    if _T is None:
        _T = _load()
    return _T


def __getattr__(name):
    """FB_C3_KM2S2, FB_LOSS_MS, DV_AVAIL_INC_DEG, DV_AVAIL_MS as tuples (read from the JSON)."""
    keys = dict(FB_C3_KM2S2=("fb_loss", "c3_km2s2"), FB_LOSS_MS=("fb_loss", "loss_ms"),
                DV_AVAIL_INC_DEG=("dv_avail", "inc_deg"), DV_AVAIL_MS=("dv_avail", "dv_ms"))
    if name in keys:
        a, b = keys[name]
        return tuple(_tables()[a][b])
    raise AttributeError(name)


def fb_loss(c3_km2s2):
    """TMI finite-burn loss [m/s] at C3 [km²/s²] (scalar or array; held constant outside the table)."""
    T = _tables()["fb_loss"]
    return np.interp(c3_km2s2, T["c3_km2s2"], T["loss_ms"])


def dv_avail(inc_deg):
    """Stage-2 Δv available at insertion [m/s] at parking inclination [deg]; NaN above the table."""
    T = _tables()["dv_avail"]
    return np.interp(inc_deg, T["inc_deg"], T["dv_ms"], right=np.nan)
