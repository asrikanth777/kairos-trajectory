"""Regenerate everything in dependency order: the generator scripts and every notebook (top to bottom).
After a change to the model (src/kairos: vehicle, mission, physics) this one command propagates it to all results.
Usage (from the repo root, venv active):
    python scripts/run_all.py              # run all steps, overwrite notebooks with fresh outputs
    python scripts/run_all.py --keep-going # don't stop at the first failure
    python scripts/run_all.py Stage2Sim    # run only steps whose name contains "Stage2Sim"
    python scripts/run_all.py --notebooks  # notebooks only (skip the generator scripts)"""
import subprocess
import sys
import time
from pathlib import Path

import nbformat
from nbclient import NotebookClient
from nbclient.exceptions import CellExecutionError, CellTimeoutError, DeadKernelError

ROOT = Path(__file__).resolve().parents[1]
NB_DIR = ROOT / "notebooks"
ORDER = [
    "gen_tables.py",           # Δv available vs inclination, finite-burn loss -> results/AE443_tables.json (kairos.tmi)
    "ascent_arc.py",           # ascent arc vs time -> results/AE443_ascent_arc.csv (LaunchPeriod §6)
    "AE443_PorkchopPlots.ipynb",
    "AE443_OrbitCalcs.ipynb",
    "AE443_AscentSim.ipynb",
    "AE443_Stage2Sim.ipynb",   # writes results/AE443_Sensitivity_tornado.csv
    "AE443_LaunchPeriod.ipynb",  # writes results/AE443_LaunchPeriod_daily.csv
    "iip_trace.py",            # needs the daily CSV
    "missed_pass.py",          # needs the daily CSV
    "lifetime.py",             # orbit lifetime vs solar activity -> results/AE443_Lifetime*.csv (needs pymsis)
    "engine_out_iip.py",       # needs the daily CSV and the EngineOutSteered run CSVs
    "AE443_Stage1Impact.ipynb",
    "AE443_IIP.ipynb",
    "AE443_MissedPass.ipynb",
    "AE443_EngineOut.ipynb",
    "AE443_EngineOutSteered.ipynb",
    "AE443_GimbalTrim.ipynb",
]
# Not in the chain (long optimisation sweeps, run by hand when their inputs change): engine_out_steer_run.py,
# dispersions_mc.py, engine_out_workbook.py, tank_pressure.py, slide_figs_*.py.
TIMEOUT_S = 3600


def main(argv):
    keep_going = "--keep-going" in argv
    filters = [a for a in argv if not a.startswith("--")]
    todo = [n for n in ORDER if (not filters or any(f in n for f in filters))
            and not ("--notebooks" in argv and n.endswith(".py"))]

    results = []
    for name in todo:
        if name.endswith(".py"):
            t0 = time.time()
            rc = subprocess.run([sys.executable, str(ROOT / "scripts" / name)], cwd=ROOT).returncode
            status = "ok" if rc == 0 else "FAILED"
            results.append((name, status, time.time() - t0))
            print(f"{status:7s} {name:32s} {time.time() - t0:7.1f} s", flush=True)
            if status != "ok" and not keep_going:
                break
            continue
        path = NB_DIR / name
        nb = nbformat.read(path, as_version=4)
        t0 = time.time()
        try:
            NotebookClient(nb, timeout=TIMEOUT_S, kernel_name="python3",
                           resources={"metadata": {"path": str(NB_DIR)}}).execute()
            status = "ok"
        except (CellExecutionError, CellTimeoutError, DeadKernelError) as err:
            status = "FAILED"
            print(f"\n--- {name} failed ---\n{str(err).splitlines()[-1]}\n")
        nbformat.write(nb, path)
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
