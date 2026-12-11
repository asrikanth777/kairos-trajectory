"""Propellant-system effects (pressurant gas, chilldown, coast boil-off) from the propulsion hand calcs, flown on the
mass-budget vehicle: margin triple with and without them (docs/prop_effects_2026-12-07.md).

Cases: Apr 6 (baseline day, C3 8.43), Apr 26 (worst day, C3 9.679), C3 11 (sizing point, Apr 6 geometry); inclination
and C3 from results/AE443_LaunchPeriod_daily.csv. Variants per case:
  baseline        budget vehicle as flown today (nothing booked)
  all             S1 + S2 autogenous gas, load biased to deplete both tanks together; chilldown; closed-tank coast
  s1_gas, s2_gas, chill   each effect alone
  load_at_engine_mr       loads at the engine O/F (3.6 / 3.0): gas plus stranded liquid (sensitivity)
  coast_vented            all + vented coast boil-off (16 min bound)
  collapse_sheet          all with the sheet's collapse factors 1.4 / 1.6 (before the 2026-12-10 team update to 1.0)
  collapse_hi             all with both collapse factors at 2.0 (top of the sheet's 1.2–2 range)
  pad_lox_1min            all + 1 min of S1 LOX boil-off between end of topping and liftoff (bare tank,
                          Boiloff!C16 = 13,056 kg/h; topping cutoff not in the sheet): LOX lost from GLOW, the
                          matching LCH4 stranded
Assumptions: see kairos.prop_effects. Pitch-over rate re-optimised per run (flight.baseline); fairing drop time fixed.

Outputs: results/AE443_PropEffects.csv
Usage (repo root):  python scripts/prop_effects.py   (KAIROS_WORKERS, default 6)
"""
import os
import sys
import time
import multiprocessing as mp
from dataclasses import replace
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from kairos import flight, prop_effects as pe          # noqa: E402
from kairos.mission import Mission                     # noqa: E402
from kairos.vehicle import bare_vehicle as baseline_vehicle   # noqa: E402  (effects booked here, not in it)

DAYS = {"Apr 6": ("2033-04-06", None), "Apr 26": ("2033-04-26", None), "C3 11": ("2033-04-06", 11.0)}
HC = pe.HandCalc()
VARIANTS = {
    "baseline": None,
    "all": dict(),
    "s1_gas": dict(pressurant=True, chilldown=False, _only="S1"),
    "s2_gas": dict(pressurant=True, chilldown=False, _only="S2"),
    "chill": dict(pressurant=False, chilldown=True),
    "load_at_engine_mr": dict(load_mr1=HC.mr1, load_mr2=HC.mr2),
    "coast_vented": dict(coast_vented=True),
    "collapse_sheet": dict(hc=replace(HC, **pe.SHEET_COLLAPSE)),
    "collapse_hi": dict(hc=replace(HC, collapse_lox=2.0, collapse_ch4=2.0)),
    "pad_lox_1min": dict(_pad_lox_s=60.0),
}
S1_PAD_LOX_BOILOFF_KGS = 13056.081294997419 / 3600   # Boiloff!C16 [kg/h -> kg/s], S1 bare LOX tank on the pad


def build(variant):
    v = baseline_vehicle()
    kw = VARIANTS[variant]
    if kw is None:
        return v, dict(s1_unusable=0.0, s2_unusable=0.0, s2_coast_dump=0.0)
    kw = dict(kw)
    only = kw.pop("_only", None)
    t_pad = kw.pop("_pad_lox_s", 0.0)
    if t_pad:
        # biased load first, then LOX lost on the pad: S1 load and its O/F change; the split strands the extra LCH4
        f_ox, f_f = pe.fractions()["S1"]
        L = HC.mr1 * (1 + f_ox) / (1 + f_f)
        lox, ch4 = v.s1.prop_kg * L / (1 + L) - S1_PAD_LOX_BOILOFF_KGS * t_pad, v.s1.prop_kg / (1 + L)
        v = v.replace(s1=replace(v.s1, prop_kg=lox + ch4))
        kw["load_mr1"] = lox / ch4
    e = pe.effects(v, **kw)
    s1 = e["s1_unusable"] if only in (None, "S1") else 0.0
    s2 = e["s2_unusable"] if only in (None, "S2") else 0.0
    return v.with_unusable(s1, s2).replace(s2_coast_dump_kg=e["s2_coast_dump"]), \
        dict(s1_unusable=s1, s2_unusable=s2, s2_coast_dump=e["s2_coast_dump"])


def run(job):
    case, variant, inc, c3 = job
    veh, booked = build(variant)
    F = flight.baseline(veh, Mission(inc_deg=inc, c3_km2s2=c3))
    B = F["B"]
    return dict(case=case, variant=variant, inc_deg=inc, C3_km2s2=c3, **booked,
                rate_degps=F["KICK"], maxq_kPa=B["maxq"] / 1e3, t_meco_s=F["H"]["t"][-1], t_seco_s=F["t_seco"],
                t_coast_min=F["t_coast"] / 60, t_tmi_ign_s=F["t_tmi_ign"], t_teco_s=F["t_teco"],
                m_ins_kg=B["m_ins"], mf_2_kg=veh.mf_2, left_kg=F["left"], reserve_kg=F["reserve"],
                mrg=F["mrg"], mrg_res=F["mrg_res"], mrg_allow=F["mrg_allow"])


def main():
    daily = pd.read_csv(ROOT / "results" / "AE443_LaunchPeriod_daily.csv").set_index("date")
    jobs = []
    for case, (date, c3o) in DAYS.items():
        inc, c3 = float(daily.loc[date, "inc_deg"]), float(daily.loc[date, "C3_km2s2"])
        for var in VARIANTS:
            jobs.append((case, var, inc, c3o if c3o is not None else c3))
    t0 = time.time()
    with mp.Pool(int(os.environ.get("KAIROS_WORKERS", 6))) as pool:
        rows = pool.map(run, jobs)
    df = pd.DataFrame(rows)
    base = df[df.variant == "baseline"].set_index("case")["mrg"]
    df["d_mrg"] = df["mrg"] - df["case"].map(base)
    out = ROOT / "results" / "AE443_PropEffects.csv"
    df.round(4).to_csv(out, index=False)
    with pd.option_context("display.width", 200, "display.max_columns", 30):
        print(df[["case", "variant", "s1_unusable", "s2_unusable", "s2_coast_dump", "rate_degps", "t_meco_s",
                  "t_seco_s", "t_teco_s", "mrg", "mrg_res", "mrg_allow", "d_mrg"]].round(1).to_string(index=False))
    print(f"wrote {out}  ({time.time() - t0:.0f} s)")


if __name__ == "__main__":
    main()
