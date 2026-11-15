"""Inertial downrange arc vs time for the Stage2Sim baseline ascent (i = 54.6 deg, Apr 6).

Replaces the hand-pasted ARC_T table in AE443_LaunchPeriod §6 (old Stage2Sim: staging T+180.2 s, insertion T+472.1 s).
Writes results/AE443_ascent_arc.csv: t_s, arc_deg (phi, the inertial central angle from the pad), stage. The staging
coast is included (stage-1 end state carried to stage-2 ignition by linear interpolation in phi: < 0.01 deg).

Usage (repo root):  python scripts/ascent_arc.py   (~5 s; re-run after any change to the ascent model)
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from kairos import flight  # noqa: E402

OUT = ROOT / "results" / "AE443_ascent_arc.csv"


def main():
    F = flight.baseline()
    B = F["B"]
    H, h2 = B["H"], B["hist"]
    t_ign = F["t_ign_s2"]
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
