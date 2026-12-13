"""Stacking check (2026-12-13): the worst flown dispersed flights plus mass growth, O/F errors and bounding weather.

Question (Adi): does the worst Monte Carlo flight, combined with bad winds, go negative? Reads the flown MC
(results/AE443_MRFlown_<day>_samples.csv: policy (a), O/F errors at 0.17 % 1-sigma, base = flown minus the additive
O/F penalty), adds the full booked MGA as the flown mean shift (results/AE443_S1Policy_MGA.csv, no fairing MGA) and
the weather cases of results/AE443_WindDensity_cases.csv as fixed shifts (assumed additive; the weather runs are
nominal-vehicle flights). Output: results/AE443_StackCheck.csv. Usage: python scripts/stack_check.py (seconds).
"""
from pathlib import Path

import numpy as np
import pandas as pd

RES = Path(__file__).resolve().parents[1] / "results"
DAYS = {"Apr 26": "Apr26", "Apr 6": "Apr06"}


def main():
    mga = pd.read_csv(RES / "AE443_S1Policy_MGA.csv")
    mga = mga[(mga.policy == "est") & np.isclose(mga.sigma_est_pct, 0.25) & (mga.scenario == "MGA booked, no fairing MGA")]
    wd = pd.read_csv(RES / "AE443_WindDensity_cases.csv")
    rows = []
    for case, tag in DAYS.items():
        d = pd.read_csv(RES / f"AE443_MRFlown_{tag}_samples.csv")
        sh = float(mga[mga.case == case].shift_ms.iloc[0])
        w = wd[wd.day == case]
        head99 = float(w[(w.group == "wind") & (w.case == "envelope") & (w.direction == "headwind")
                         & (w.pct == 99)].dmargin_ms.iloc[0])
        bound = float(w[w.group == "wind + density"].dmargin_ms.min())
        for vlab, m in (("as flown", d.margin_base_est_ms.to_numpy()),
                        ("O/F errors 0.17 %", d.margin_after_TMI_ms.to_numpy())):
            for mlab, ms_ in (("no MGA", 0.0), ("full MGA", sh)):
                for wlab, ws in (("no wind", 0.0), ("99 % headwind", head99),
                                 ("99 % headwind + 20 % density", bound)):
                    x = np.sort(m + ms_ + ws)
                    rows.append(dict(case=case, vehicle=vlab, mga=mlab, weather=wlab, shift_mga_ms=ms_,
                                     shift_weather_ms=ws, n=len(x), worst_ms=x[0], second_ms=x[1],
                                     n_negative=int((x < 0).sum()), n_below_allowance=int((x < 100).sum())))
    df = pd.DataFrame(rows)
    df.to_csv(RES / "AE443_StackCheck.csv", index=False, float_format="%.2f")
    pd.set_option("display.width", 200)
    print(df.drop(columns=["shift_mga_ms", "shift_weather_ms", "n"]).to_string(index=False))


if __name__ == "__main__":
    main()
