"""Inertial downrange arc vs time for the Stage2Sim baseline ascent (i = 54.6 deg, Apr 6).

Replaces the hand-pasted ARC_T table in AE443_LaunchPeriod §6 (old Stage2Sim: staging T+180.2 s, insertion T+472.1 s).
Writes results/AE443_ascent_arc.csv: t_s, arc_deg (phi, the inertial central angle from the pad), stage. The staging
coast is included (stage-1 end state carried to stage-2 ignition by linear interpolation in phi: < 0.01 deg).

Usage (repo root):  python scripts/ascent_arc.py   (~10 s; re-run after any Stage2Sim change)
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from kairos import engine_out as eo  # noqa: E402

OUT = ROOT / "results" / "AE443_ascent_arc.csv"


def main():
    g = eo.load_stage2sim(str(ROOT / "notebooks" / "AE443_Stage2Sim.ipynb"))
    B = g["B"]
    H, h2 = B["H"], B["hist"]
    t_ign = H["t"][-1] + g["T_STAGE"]
    t = np.r_[H["t"], t_ign + h2[:, 0]]
    arc = np.degrees(np.r_[H["phi"], h2[:, 2]])
    stage = np.r_[np.ones(len(H["t"]), int), 2 * np.ones(len(h2), int)]
    keep = np.r_[np.diff(t) > 0, True]
    df = pd.DataFrame(dict(t_s=t[keep], arc_deg=arc[keep], stage=stage[keep]))
    df.to_csv(OUT, index=False, float_format="%.5f")
    print(f"wrote {OUT.name}: {len(df)} rows, MECO T+{H['t'][-1]:.1f} s, ignition T+{t_ign:.1f} s, "
          f"SECO T+{t[-1]:.1f} s, arc at SECO {arc[-1]:.4f} deg")


if __name__ == "__main__":
    main()
