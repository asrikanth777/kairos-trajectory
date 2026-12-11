"""Parking-orbit lifetime after a failed TMI restart vs altitude, attitude and solar activity (kairos.lifetime; ORB-002).

Inputs:
  * mass: stage 2 + spacecraft + unburned TMI propellant at SECO-1, flight.baseline() (32.5 t), held constant;
  * geometry: d = 4.5 m (kairos.aero); length = stage 2 from the interstage to the top of the forward skirt, 16.43 m,
    plus the payload envelope (fairing cylinder) 8.52 m (kairos.geometry, CDR sizing run 2026-12-09; until then
    14.8 + 8.5 m read off the Charlie-era docs/figures/vehicle_layout.png). The
    real spacecraft is smaller than the envelope, so the broadside / tumbling areas are on the large side
    (lifetimes on the short side);
  * orbit: Mission() inclination (baseline day 2033-04-06), circular, decay to 120 km;
  * solar: kairos.lifetime.SOLAR_2033 (F10.7 from SWPC Cycle 24/25 observations at the same cycle phase; Ap assumed).

Outputs: results/AE443_Lifetime.csv (model x solar x attitude x start altitude) and results/AE443_Lifetime_density.csv
(orbit-averaged density profiles). Usage (repo root):  python scripts/lifetime.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from kairos import flight, geometry as G, lifetime as L  # noqa: E402
from kairos.mission import Mission  # noqa: E402

DATE = np.datetime64("2033-04-06T12:00")     # baseline day (Mission() defaults: i 54.6 deg, C3 8.43)
L_S2_M, L_PAYLOAD_ENV_M = G.S2_BODY_M, G.FAIRING_LEN_M - G.NOSE_LEN_M   # kairos.geometry (CDR run 2026-12-10)
H0_KM = (185, 200, 220, 250, 300)             # start altitudes [km] (Stage2Sim §9 parking-altitude rows)
H_GRID_M = np.arange(110e3, 400e3 + 1.0, 5e3)   # 110-400 km (Harris-Priester table ends at 400 km)


def main():
    mis = Mission()
    F = flight.baseline()
    m_kg = float(F["B"]["m_ins"])
    d_m = F["veh"].aero.d_ref_m
    A = L.areas_m2(d_m, L_S2_M + L_PAYLOAD_ENV_M)
    betas = {k: L.beta_kg_m2(m_kg, a) for k, a in A.items()}

    profiles = {("HP_mean", np.nan, np.nan): L.mean_density_hp(H_GRID_M, mis.inc_deg, DATE)}
    for s in L.SOLAR_2033:
        profiles[(f"MSIS_{s.name}", s.f107, s.ap)] = L.mean_density_msis(H_GRID_M, mis.inc_deg, DATE, s)

    rows, dens = [], []
    for (model, f107, ap), rho in profiles.items():
        dens += [dict(model=model, f107_sfu=f107, ap=ap, h_km=h / 1e3, rho_kg_m3=r) for h, r in zip(H_GRID_M, rho)]
        for att, b in betas.items():
            for h0 in H0_KM:
                rows.append(dict(model=model, f107_sfu=f107, ap=ap, attitude=att, area_m2=A[att], beta_kg_m2=b,
                                 h0_km=h0, lifetime_d=L.lifetime_days(h0 * 1e3, b, H_GRID_M, rho)))
    out = pd.DataFrame(rows)
    out.to_csv(ROOT / "results" / "AE443_Lifetime.csv", index=False, float_format="%.4g")
    pd.DataFrame(dens).to_csv(ROOT / "results" / "AE443_Lifetime_density.csv", index=False, float_format="%.5g")

    print(f"mass {m_kg:,.0f} kg, d {d_m} m, L {L_S2_M + L_PAYLOAD_ENV_M} m, i {mis.inc_deg} deg, {DATE}; "
          "beta " + ", ".join(f"{k} {v:.0f}" for k, v in betas.items()) + " kg/m^2")
    piv = out[out.h0_km.isin([200, 250])].pivot_table(index=["attitude", "h0_km"], columns="model", values="lifetime_d")
    cols = ["MSIS_low", "MSIS_median", "MSIS_high", "MSIS_max_observed", "HP_mean"]
    print("lifetime to 120 km [days]\n" + piv[cols].round(1).to_string())
    print("wrote results/AE443_Lifetime.csv, results/AE443_Lifetime_density.csv")


if __name__ == "__main__":
    main()
