"""Atmosphere models: functions of geometric altitude h [m] returning (density [kg/m^3], speed of sound [m/s]).

Moved from AE443_Stage2Sim cells 2, 5 and 26. Select one by name through Mission.atm ("us76" or "exp8500").
"""
import numpy as np

from kairos.constants import G0

R_GAS, GAMMA_AIR, R0_US76 = 287.05287, 1.4, 6356766.0
_H_B = np.array([0, 11, 20, 32, 47, 51, 71, 84.852]) * 1e3
_L_B = np.array([-6.5, 0.0, 1.0, 2.8, 0.0, -2.8, -2.0]) * 1e-3
_T_B, _P_B = np.zeros(8), np.zeros(8)
_T_B[0], _P_B[0] = 288.15, 101325.0
for _i in range(7):
    _dh = _H_B[_i + 1] - _H_B[_i]
    _T_B[_i + 1] = _T_B[_i] + _L_B[_i] * _dh
    _P_B[_i + 1] = (_P_B[_i] * np.exp(-G0 * _dh / (R_GAS * _T_B[_i])) if _L_B[_i] == 0
                    else _P_B[_i] * (_T_B[_i + 1] / _T_B[_i]) ** (-G0 / (R_GAS * _L_B[_i])))


def us76(z):
    """(T [K], p [Pa], rho [kg/m^3], a [m/s]) at geometric altitude z [m]; isothermal above 86 km (ascent drag only).
    Vs NRLMSIS (F10.7 70-155, checked 2026-11-18): within +20 % up to 120 km (+10-17 % at 115 km, so the fairing
    jettison time from 1/2 rho V^3 is slightly late, i.e. conservative), then far too thin as the real thermosphere
    heats up: x0.05 at 150 km, ~1e-7 at 250 km. Never use it for orbital drag or lifetime; use kairos.lifetime."""
    z = max(z, 0.0); h = R0_US76 * z / (R0_US76 + z)
    if h >= _H_B[-1]:
        T = _T_B[-1]; p = _P_B[-1] * np.exp(-G0 * (h - _H_B[-1]) / (R_GAS * T))
    else:
        i = np.searchsorted(_H_B, h, side="right") - 1
        T = _T_B[i] + _L_B[i] * (h - _H_B[i])
        p = (_P_B[i] * np.exp(-G0 * (h - _H_B[i]) / (R_GAS * _T_B[i])) if _L_B[i] == 0
             else _P_B[i] * (T / _T_B[i]) ** (-G0 / (R_GAS * _L_B[i])))
    return T, p, p / (R_GAS * T), np.sqrt(GAMMA_AIR * R_GAS * T)


def atm_us76(h):
    """(rho, a) from US76."""
    _, _, rho, a = us76(h); return rho, a


def atm_exp8500(h):
    """Charlie's atmosphere (analysis.toml): rho0 1.225, scale height 8,500 m; speed of sound from US76."""
    return 1.225 * np.exp(-max(h, 0.0) / 8500.0), us76(h)[3]


MODELS = {"us76": atm_us76, "exp8500": atm_exp8500}

# Tabulated US76 density above 86 km, for the fairing-heating criterion (the isothermal extension above is too thin).
_HD = np.array([86, 90, 100, 110, 120, 130, 150, 200, 250, 300.0])
_RD = np.array([6.958e-6, 3.416e-6, 5.604e-7, 9.708e-8, 2.222e-8, 8.152e-9, 2.076e-9, 2.541e-10, 6.073e-11, 1.916e-11])


def rho_heat(h_m):
    """Density [kg/m^3] for free-molecular heating ½ρV³: US76 below 86 km, log-interpolated table above."""
    hk = h_m / 1e3
    return us76(h_m)[2] if hk < 86 else float(np.exp(np.interp(hk, _HD, np.log(_RD))))
