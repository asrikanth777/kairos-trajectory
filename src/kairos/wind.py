"""KSC design wind profiles for ascent loads (max q·α).

Source: NASA/TM-2008-215633, D. L. Johnson (ed.), "Terrestrial Environment (Climatic) Criteria Guidelines for Use in
Aerospace Vehicle Development, 2008 Revision", NASA MSFC, Dec 2008 (NTRS 20090022159). Supersedes NASA-HDBK-1001.

  * KSC_ENVELOPE: Table 2-72 (p. 2-123), scalar (non-directional) steady-state wind speed envelopes [m/s] vs altitude,
    enveloping all months, percentiles 50/75/90/95/99. Rawinsonde data, ~1 km vertical averaging (§2.3.6).
  * KSC_BUILDUP_99: Table 2-77 (p. 2-125), 99th-percentile wind speed change [m/s] over an altitude interval below a
    reference altitude (buildup), by the wind speed at the reference altitude, 1–80 km region.
  * Synthetic profile, §2.4.5.1–2.4.5.2 and 2.4.5.4 (pp. 2-136 to 2-138): start on the envelope at a reference altitude;
    below it subtract the buildup (× 0.85 for shear/gust correlation, × cos of the flight path's angle from vertical);
    continue to 5 km below; extend to zero at the ground with the straight line from the origin tangent to the buildup
    curve. Above the reference altitude the profile follows the envelope (§2.4.5.2 (3), first option).
  * Discrete gust, §2.3.7.1 (p. 2-75): classical NASA 9 m/s quasi-square gust, 60–300 m wide, 30 m 1−cos edges;
    0.85 × 9 = 7.65 m/s when combined with the shear buildup. Applied perpendicular to the vehicle axis, independent of
    flight-path angle (§2.4.5.4). Gust shapes per eqs. (2.135)–(2.138) are not reproduced: in this point-mass model α
    follows the wind instantly, so only the gust amplitude reaches the peak q·α.

Not modelled: ground-wind merge below 1 km (§2.4.5.3), back-off above the reference altitude, monthly envelopes,
vector (directional) winds, turbulence spectra.
"""
import numpy as np

# Table 2-72, KSC: altitude [km] -> speed [m/s] at percentile
KSC_ALT_KM = np.array([1, 6, 11, 12, 13, 20, 23, 40, 50, 58, 60, 75, 80], float)
KSC_ENVELOPE = {
    50: np.array([8, 23, 43, 45, 43, 7, 7, 43, 75, 85, 85, 15, 15], float),
    75: np.array([13, 31, 55, 57, 56, 12, 12, 57, 83, 96, 96, 22, 22], float),
    90: np.array([16, 39, 66, 68, 67, 17, 17, 70, 91, 106, 106, 28, 28], float),
    95: np.array([19, 44, 73, 75, 74, 20, 20, 78, 95, 112, 112, 30, 30], float),
    99: np.array([24, 52, 88, 92, 86, 25, 25, 88, 104, 123, 123, 37, 37], float),
}

# Table 2-77, KSC 99th-percentile buildup [m/s]: rows = reference wind speed [m/s] (top row is ">= 90"),
# columns = altitude interval [m]
BUILDUP_SPEED = np.array([20, 30, 40, 50, 60, 70, 80, 90], float)
BUILDUP_DH_M = np.array([100, 200, 400, 600, 800, 1000, 2000, 3000, 4000, 5000], float)
KSC_BUILDUP_99 = np.array([
    [2.9, 4.7, 7.2, 10.2, 12.5, 14.6, 15.8, 16.6, 17.3, 17.6],     # 20
    [4.1, 6.7, 10.8, 14.5, 17.8, 20.8, 24.5, 26.5, 27.5, 28.0],    # 30
    [5.3, 8.6, 13.8, 18.5, 22.6, 26.5, 34.9, 36.8, 37.7, 38.5],    # 40
    [5.7, 9.2, 15.0, 20.0, 24.4, 28.5, 36.5, 41.2, 45.0, 46.5],    # 50
    [6.0, 9.8, 15.8, 21.1, 25.6, 30.0, 38.6, 44.5, 48.5, 51.3],    # 60
    [6.2, 10.1, 16.4, 21.8, 26.6, 31.2, 40.4, 47.0, 51.7, 56.0],   # 70
    [6.5, 10.6, 17.0, 22.7, 27.7, 32.7, 42.0, 49.7, 55.5, 60.4],   # 80
    [6.8, 11.2, 17.9, 23.8, 29.0, 34.0, 43.5, 52.3, 59.5, 65.6],   # >= 90
])

CORRELATION = 0.85         # shear and gust factor when combined (§2.4.5.2)
GUST_MS = 9.0              # classical NASA discrete gust amplitude (§2.3.7.1)
BUILDUP_DEPTH_M = 5000.0   # deepest tabulated layer (§2.4.5.1 (3))


def envelope(h_m, pct=95):
    """Scalar wind envelope [m/s] at altitude h_m (Table 2-72), linear in altitude; linear to 0 at the ground below
    1 km (assumption; §2.4.5.3's ground-wind merge is not modelled); held at the 80 km value above."""
    h_km = np.asarray(h_m, float) / 1e3
    w = np.interp(h_km, KSC_ALT_KM, KSC_ENVELOPE[pct])
    return np.where(h_km < KSC_ALT_KM[0], KSC_ENVELOPE[pct][0] * np.clip(h_km, 0, None) / KSC_ALT_KM[0], w)


def buildup(w_ref, dh_m):
    """99th-percentile buildup [m/s] over dh_m below a reference altitude with wind w_ref (Table 2-77). Bilinear;
    0 at dh = 0; rows clamped at 90 m/s (">= 90") and scaled linearly to 0 below 20 m/s (assumption)."""
    dh = float(np.clip(dh_m, 0.0, BUILDUP_DH_M[-1]))
    col = np.array([np.interp(dh, np.r_[0.0, BUILDUP_DH_M], np.r_[0.0, row]) for row in KSC_BUILDUP_99])
    w = float(w_ref)
    if w < BUILDUP_SPEED[0]:
        return col[0] * max(w, 0.0) / BUILDUP_SPEED[0]
    return float(np.interp(w, BUILDUP_SPEED, col))


def synthetic(h_ref_m, sin_gam=1.0, pct=95, factor=CORRELATION, n=101):
    """Synthetic scalar profile (§2.4.5.1–2.4.5.4) peaking on the pct envelope at h_ref_m. sin_gam: cos of the flight
    path's angle from vertical at the reference altitude (§2.4.5.4 multiplies the buildup by it). Returns a function
    h_m -> wind speed [m/s] (vectorised)."""
    w_ref = float(envelope(h_ref_m, pct))
    dh = np.linspace(0.0, min(BUILDUP_DEPTH_M, h_ref_m), n)
    hb = h_ref_m - dh                                            # buildup curve, h_ref down to h_ref - 5 km
    wb = np.array([w_ref - factor * sin_gam * buildup(w_ref, d) for d in dh])
    wb = np.minimum(wb, envelope(hb, pct))                       # never above the envelope
    ok = hb > 1.0
    ratio = wb[ok] / hb[ok]                                      # line from the origin tangent to the curve,
    k, h_t = ratio.min(), hb[ok][np.argmin(ratio)]               # touching it from the low-wind side
    order = np.argsort(hb)
    hb_s, wb_s = hb[order], wb[order]

    def f(h_m):
        h = np.asarray(h_m, float)
        below = np.clip(h, 0.0, None) * k
        mid = np.interp(h, hb_s, wb_s)
        return np.where(h >= h_ref_m, envelope(h, pct), np.where(h >= h_t, mid, below))
    f.h_ref_m, f.w_ref, f.h_tangent_m = h_ref_m, w_ref, h_t
    return f
