"""Execute every AE443 notebook top to bottom, in dependency order.

Usage (from the repo root, venv active):
    python scripts/run_all.py              # run all, overwrite notebooks with fresh outputs
    python scripts/run_all.py --keep-going # don't stop at the first failure
    python scripts/run_all.py Stage2Sim    # run only notebooks whose name contains "Stage2Sim"

Order matters: LaunchPeriod writes results/AE443_LaunchPeriod_daily.csv, which Stage1Impact reads.
Notebooks run with notebooks/ as the working directory, so their relative paths still work.
"""
import sys
import time
from pathlib import Path

import nbformat
from nbclient import NotebookClient
from nbclient.exceptions import CellExecutionError

ROOT = Path(__file__).resolve().parents[1]
NB_DIR = ROOT / "notebooks"
ORDER = [  # upstream first
    "AE443_PorkchopPlots.ipynb",
    "AE443_OrbitCalcs.ipynb",
    "AE443_AscentSim.ipynb",
    "AE443_Stage2Sim.ipynb",
    "AE443_LaunchPeriod.ipynb",   # writes the daily CSV
    "AE443_Stage1Impact.ipynb",   # reads the daily CSV
    "AE443_EngineOut.ipynb",      # reads the daily CSV; executes Stage2Sim's code cells
]
TIMEOUT_S = 1800  # per cell; the porkchop grid takes a few minutes


def main(argv):
    keep_going = "--keep-going" in argv
    filters = [a for a in argv if not a.startswith("--")]
    todo = [n for n in ORDER if not filters or any(f in n for f in filters)]

    results = []
    for name in todo:
        path = NB_DIR / name
        nb = nbformat.read(path, as_version=4)
        t0 = time.time()
        try:
            NotebookClient(nb, timeout=TIMEOUT_S, kernel_name="python3",
                           resources={"metadata": {"path": str(NB_DIR)}}).execute()
            status = "ok"
        except CellExecutionError as err:
            status = "FAILED"
            # first line of the traceback summary is usually enough to see what broke
            print(f"\n--- {name} failed ---\n{str(err).splitlines()[-1]}\n")
        nbformat.write(nb, path)  # save outputs either way, so the failing cell is visible
        results.append((name, status, time.time() - t0))
        print(f"{status:7s} {name:32s} {time.time() - t0:7.1f} s", flush=True)
        if status != "ok" and not keep_going:
            break

    print("\nsummary")
    for name, status, dt in results:
        print(f"  {status:7s} {name:32s} {dt:7.1f} s")
    skipped = [n for n in todo if n not in {r[0] for r in results}]
    for name in skipped:
        print(f"  skipped {name}")
    return 0 if all(s == "ok" for _, s, _ in results) and not skipped else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
