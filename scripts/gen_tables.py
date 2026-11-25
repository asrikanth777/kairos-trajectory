"""Generate the shared lookup tables from the ascent model -> results/AE443_tables.json (read by kairos.tmi).

  * dv_avail: stage-2 Δv available at insertion vs parking inclination (baseline vehicle, 250 km, 6 g, kick
    re-optimised per inclination with kairos.ascent.kick_scan). Used by AE443_LaunchPeriod and scripts/missed_pass.py.
  * fb_loss: TMI finite-burn loss vs C3 (baseline flight, kick held, kairos.flight.fly).

These used to be typed into src/kairos/tmi.py by hand. Re-run after ANY change to the vehicle, mission defaults or
ascent physics, then re-run LaunchPeriod and the scripts that read it (scripts/run_all.py does this first).
Usage (repo root):  python scripts/gen_tables.py      (~2 min on 8 workers; KAIROS_WORKERS)
"""
import json
import math
import multiprocessing as mp
import os
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from kairos import ascent, flight  # noqa: E402
from kairos.mission import Mission  # noqa: E402
from kairos.pad import PAD_LAT_GC  # noqa: E402
from kairos.tmi import TABLES_JSON  # noqa: E402
from kairos.vehicle import baseline_vehicle  # noqa: E402

INC_DEG = (math.ceil(PAD_LAT_GC * 1e3) / 1e3, 33.0, 38.0, 43.0, 48.0, 52.0, 54.6, 57.3, 58.05)   # first = due east from the pad (rounded up: i >= latitude)
C3_KM2S2 = (8.43, 9.7, 10.955)
N_WORKERS = int(os.environ.get("KAIROS_WORKERS", 8))


def dv_avail_at(inc_deg):
    R, kick = ascent.kick_scan(baseline_vehicle(), Mission(inc_deg=inc_deg), guess=flight.baseline_guess())
    return inc_deg, float(R["dv_avail"]), float(kick)


def fb_loss_at(c3):
    F0 = flight.baseline()
    F = flight.fly(F0["veh"], Mission(c3_km2s2=c3), F0["KICK"], guess=flight.baseline_guess())
    return c3, float(F["loss_fb"])


def run(fn, args):
    if fn is dv_avail_at:
        with mp.get_context("spawn").Pool(min(N_WORKERS, len(args))) as pool:
            return pool.map(fn, args)
    return [fn(a) for a in args]


def main():
    t0 = time.time()
    dv = run(dv_avail_at, INC_DEG)
    fb = run(fb_loss_at, C3_KM2S2)
    out = dict(
        generated=datetime.now().isoformat(timespec="seconds"), by="scripts/gen_tables.py",
        dv_avail=dict(note="stage-2 Δv available at insertion [m/s] vs parking inclination [deg]; baseline vehicle, "
                           "250 km, stage-1 turn parameter (pitch-over rate) re-optimised (kairos.ascent.kick_scan)",
                      inc_deg=[d[0] for d in dv], dv_ms=[d[1] for d in dv], turn=[d[2] for d in dv],
                      turn_unit=ascent.turn_unit(Mission())),
        fb_loss=dict(note="TMI finite-burn loss [m/s] vs C3 [km^2/s^2]; baseline flight, pitch-over rate held",
                     c3_km2s2=[f[0] for f in fb], loss_ms=[f[1] for f in fb]))
    TABLES_JSON.write_text(json.dumps(out, indent=1))
    for i, d, k in dv:
        print(f"  i {i:6.3f} deg  dv_avail {d:8.2f} m/s  turn {k:.4f} {ascent.turn_unit(Mission())}")
    for c, l in fb:
        print(f"  C3 {c:6.3f}  finite-burn loss {l:.3f} m/s")
    print(f"wrote {TABLES_JSON.relative_to(ROOT)} in {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
