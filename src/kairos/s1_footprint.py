"""Spent stage-1 impact footprint under performance dispersions (disposal study, 2026-12-02).

Each sample re-flies stage 1 only (kairos.stage1.fly) with a perturbed vehicle (kairos.dispersions.perturb) and takes
the drag-free instantaneous impact point at MECO (kairos.iip.impact_point). Offsets from the nominal point are
resolved into downrange (along the pad -> nominal-impact great circle) and crossrange.

Assumptions (state them with any result):
  * Drag-free fall. Stage1Impact shows drag moves the spent-stage point <= 40 km (short); this is a common shift, not
    a spread, so it is reported separately and not added to the samples.
  * Planar ascent, windless, no guidance or navigation errors: the only dispersions are the seven performance inputs
    (Isp, thrust per stage, C_D, dry mass per stage). Crossrange spread is therefore ~0 by construction; a real
    footprint has winds, attitude errors and breakup debris on top.
  * Stage-1 turn: "fixed" = the day's nominal pitch-over rate (open loop, how stage 1 flies without a thrust update);
    "reopt" = the per-sample rate from the dispersion MC (perfect knowledge).
Units: SI internally; km and deg at the outputs (names say so).
"""
import numpy as np

from kairos import dispersions as dp, iip, stage1


def meco_iip(veh, mis, turn):
    """Drag-free IIP of the MECO state for one stage-1 flight. Returns dict(lat_gd_deg, lon_deg, t_meco_s,
    t_fall_s, h_meco_km, downrange_km)."""
    H = stage1.fly(veh, mis, turn)
    k = -1
    r, v = iip.plane_to_eci(H["r"][k], H["phi"][k], H["vr"][k], H["vt"][k], mis.beta, *iip.PAD_GD)
    ip = iip.impact_point(r, v, H["t"][k], mu=mis.earth.mu, r_surf=mis.earth.r_m)
    return dict(lat_gd_deg=ip["lat_gd_deg"], lon_deg=ip["lon_deg"], t_meco_s=float(H["t"][k]),
                t_fall_s=ip["t_fall_s"], h_meco_km=float(H["h"][k]) / 1e3,
                downrange_km=float(iip.gc_distance_km(*iip.PAD_GD, ip["lat_gd_deg"], ip["lon_deg"])))


def sample_iip(base_veh, mis, s, turn):
    """meco_iip for one dispersion sample s (mapping of dispersions.BOUNDS keys -> fractional perturbation)."""
    return meco_iip(dp.perturb(base_veh, s), mis, turn)


def _bearing_deg(lat1, lon1, lat2, lon2):
    la1, la2, dlo = np.radians(lat1), np.radians(lat2), np.radians(lon2 - lon1)
    return np.degrees(np.arctan2(np.sin(dlo) * np.cos(la2), np.cos(la1) * np.sin(la2) - np.sin(la1) * np.cos(la2) * np.cos(dlo)))


def offsets_km(lat_deg, lon_deg, nom_lat_deg, nom_lon_deg, r_km=6371.0):
    """(downrange, crossrange) offsets [km] of points from the nominal impact point. Downrange is along the pad ->
    nominal great circle at the nominal point (positive = farther from the pad), crossrange positive to the right.
    Local tangent-plane approximation (offsets of tens of km)."""
    lat, lon = np.asarray(lat_deg, float), np.asarray(lon_deg, float)
    # outbound direction at the nominal point = (bearing from the nominal point back to the pad) + 180°
    az = np.radians(_bearing_deg(nom_lat_deg, nom_lon_deg, *iip.PAD_GD) + 180.0)
    north = np.radians(lat - nom_lat_deg) * r_km
    east = np.radians(lon - nom_lon_deg) * r_km * np.cos(np.radians(nom_lat_deg))
    dr = north * np.cos(az) + east * np.sin(az)
    cr = -north * np.sin(az) + east * np.cos(az)
    return dr, cr


def footprint_stats(dr_km, cr_km, p=0.9973):
    """Footprint statistics of downrange / crossrange offsets [km]: mean, SD, the two-sided central interval holding
    probability p (sample percentiles: use these, the open-loop footprint is skewed), the containment ellipse for p
    if the offsets were Gaussian (semi-axes = sqrt(chi2_2(p)) x principal SDs; reference only) and the sample extent."""
    dr, cr = np.asarray(dr_km, float), np.asarray(cr_km, float)
    ok = np.isfinite(dr) & np.isfinite(cr)
    dr, cr = dr[ok], cr[ok]
    C = np.cov(np.vstack([dr, cr]))
    w = np.sqrt(np.maximum(np.linalg.eigvalsh(C), 0.0))[::-1]
    k = np.sqrt(-2.0 * np.log(1.0 - p))            # chi-square, 2 dof
    lo, hi = np.percentile(dr, [50 * (1 - p), 100 - 50 * (1 - p)])
    return dict(n=int(ok.sum()), dr_mean_km=float(dr.mean()), dr_sd_km=float(dr.std(ddof=1)),
                dr_p_lo_km=float(lo), dr_p_hi_km=float(hi), dr_median_km=float(np.median(dr)),
                cr_sd_km=float(cr.std(ddof=1)), ell_major_km=float(k * w[0]), ell_minor_km=float(k * w[1]),
                dr_min_km=float(dr.min()), dr_max_km=float(dr.max()), cr_absmax_km=float(np.abs(cr).max()))
