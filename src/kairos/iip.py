"""Instantaneous impact point (IIP): where the vehicle would land if thrust stopped now.

Thrust-off two-body (Kepler) arc from an inertial state to a spherical surface of radius r_surf, then rotated into the
Earth-fixed frame. No drag on the fall (the standard IIP definition; Stage1Impact shows drag moves the spent-stage
point <= 40 km). Assumptions agreed 2026-11-13: spherical surface for the crossing, geodetic latitude for reporting
only; one pad constant (geodetic in, geocentric for the position vector); Stage2Sim's planar states are placed on the
inertial launch plane (no yaw).

Frame: ECI axes coincide with ECEF at liftoff (t = 0); z = spin axis. A state at t_s seconds after liftoff lands at
t_impact = t_s + t_fall, and the ECEF impact point is the ECI point rotated by -omega * t_impact about z.

Units: SI (m, s, m/s); angles in deg unless the name ends in _rad. Sources: Curtis, Orbital Mechanics for Engineering
Students, Ch. 2-3 (conic equation, Kepler's equation for ellipse and hyperbola); NGA TR8350.2 (WGS-84 e^2).
"""
import numpy as np

from kairos.constants import EARTH, E2_WGS84  # noqa: F401  (E2_WGS84 re-exported: iip.E2_WGS84)

MU_E = EARTH.mu             # [m^3/s^2] WGS-84 (kairos.constants)
R_E = EARTH.r_m             # [m] WGS-84 equatorial radius
OMEGA_E = EARTH.omega       # [rad/s]
from kairos.pad import PAD_LAT_GD, PAD_LON, PAD_NAME  # noqa: E402
PAD_GD = (PAD_LAT_GD, PAD_LON)         # pad geodetic lat, lon [deg] (kairos.pad: LC-48)

_NAN = dict(lat_gc_deg=np.nan, lat_gd_deg=np.nan, lon_deg=np.nan, t_fall_s=np.nan, t_impact_s=np.nan)


def geodetic_to_geocentric_lat(lat_gd_deg):
    """Geodetic -> geocentric latitude [deg] on the WGS-84 ellipsoid surface: tan(gc) = (1 - e^2) tan(gd)."""
    if abs(lat_gd_deg) == 90.0:
        return float(lat_gd_deg)
    return float(np.degrees(np.arctan((1.0 - E2_WGS84) * np.tan(np.radians(lat_gd_deg)))))


def geocentric_to_geodetic_lat(lat_gc_deg):
    """Geocentric -> geodetic latitude [deg] (surface point; inverse of geodetic_to_geocentric_lat)."""
    if abs(lat_gc_deg) == 90.0:
        return float(lat_gc_deg)
    return float(np.degrees(np.arctan(np.tan(np.radians(lat_gc_deg)) / (1.0 - E2_WGS84))))


def _rot_z(a_rad):
    c, s = np.cos(a_rad), np.sin(a_rad)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


def pad_eci(lat_gd_deg, lon_deg, r_surf=R_E):
    """Pad position [m] at liftoff (ECI = ECEF at t = 0), geocentric direction, radius r_surf."""
    la = np.radians(geodetic_to_geocentric_lat(lat_gd_deg))
    lo = np.radians(lon_deg)
    return r_surf * np.array([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)])


def plane_to_eci(r, phi, vr, vt, beta_rad, lat_gd_deg, lon_deg):
    """Stage2Sim inertial polar state -> ECI position [m] and velocity [m/s].

    r [m], phi [rad] = in-plane arc from the pad, vr / vt [m/s] = inertial radial / horizontal speed, beta_rad =
    inertial launch azimuth from north. The launch plane contains the pad's geocentric up vector and the direction
    d = cos(beta) north + sin(beta) east (same basis as Stage1Impact.ground_point)."""
    up = pad_eci(lat_gd_deg, lon_deg, 1.0)
    lo = np.radians(lon_deg)
    east = np.array([-np.sin(lo), np.cos(lo), 0.0])
    north = np.cross(up, east)
    d = np.cos(beta_rad) * north + np.sin(beta_rad) * east
    r_hat = np.cos(phi) * up + np.sin(phi) * d
    phi_hat = -np.sin(phi) * up + np.cos(phi) * d
    return r * r_hat, vr * r_hat + vt * phi_hat


def _mean_anomaly_ell(nu, e):
    E = 2.0 * np.arctan2(np.sqrt(1.0 - e) * np.sin(nu / 2.0), np.sqrt(1.0 + e) * np.cos(nu / 2.0))
    return E - e * np.sin(E)


def _mean_anomaly_hyp(nu, e):
    F = 2.0 * np.arctanh(np.sqrt((e - 1.0) / (e + 1.0)) * np.tan(nu / 2.0))
    return e * np.sinh(F) - F


def impact_point(r_eci, v_eci, t_s, mu=MU_E, r_surf=R_E, omega=OMEGA_E):
    """IIP of an ECI state at t_s [s] after liftoff.

    Returns dict(lat_gc_deg, lat_gd_deg, lon_deg, t_fall_s, t_impact_s); all NaN if the arc never comes down to r_surf
    (perigee above it, or an unbound arc already outbound). Raises ValueError for a rectilinear state (h = 0), which
    never occurs in flight because the vehicle carries Earth rotation."""
    r = np.asarray(r_eci, float)
    v = np.asarray(v_eci, float)
    rn = np.linalg.norm(r)
    h = np.cross(r, v)
    hn = np.linalg.norm(h)
    if hn <= 1e-9 * rn * max(np.linalg.norm(v), 1e-300):
        raise ValueError("rectilinear state (angular momentum ~ 0): IIP conic is degenerate")
    p = hn**2 / mu
    e_vec = np.cross(v, h) / mu - r / rn
    e = np.linalg.norm(e_vec)

    if e < 1e-12:                                    # circular: never descends
        return dict(_NAN)
    if p / (1.0 + e) > r_surf:                       # perigee above the surface
        return dict(_NAN)

    p_hat = e_vec / e
    q_hat = np.cross(h / hn, p_hat)
    nu0 = np.arctan2(r @ q_hat, r @ p_hat)           # (-pi, pi]
    nu_imp = -np.arccos(np.clip((p / r_surf - 1.0) / e, -1.0, 1.0))   # descending crossing, (-pi, 0]
    at_surface_descending = rn <= r_surf * (1.0 + 1e-12) and r @ v <= 1e-9 * rn * np.linalg.norm(v)

    if e < 1.0:
        n = np.sqrt(mu * (1.0 - e**2)**3 / p**3)    # mean motion
        nu0_ = nu0 % (2 * np.pi)
        nu_imp_ = nu_imp % (2 * np.pi)
        if at_surface_descending:
            t_fall = 0.0
            nu_imp = nu0
        else:
            if nu_imp_ < nu0_:                       # already past the descending crossing: below the surface
                if rn < r_surf:
                    return dict(_NAN)
                nu_imp_ = nu0_
            t_fall = ((_mean_anomaly_ell(nu_imp_, e) - _mean_anomaly_ell(nu0_, e)) % (2 * np.pi)) / n
    else:
        n = np.sqrt(mu * (e**2 - 1.0)**3 / p**3)
        if at_surface_descending:
            t_fall = 0.0
            nu_imp = nu0
        else:
            if nu0 > nu_imp + 1e-12 and nu0 >= 0.0:  # outbound past perigee: never returns
                return dict(_NAN)
            if nu0 > nu_imp:                         # inbound but already below the surface
                return dict(_NAN)
            t_fall = (_mean_anomaly_hyp(nu_imp, e) - _mean_anomaly_hyp(nu0, e)) / n

    p_imp = r_surf * (np.cos(nu_imp) * p_hat + np.sin(nu_imp) * q_hat)
    t_imp = t_s + t_fall
    p_ecef = _rot_z(-omega * t_imp) @ p_imp
    lat_gc = float(np.degrees(np.arcsin(np.clip(p_ecef[2] / np.linalg.norm(p_ecef), -1.0, 1.0))))
    return dict(lat_gc_deg=lat_gc, lat_gd_deg=geocentric_to_geodetic_lat(lat_gc),
                lon_deg=float(np.degrees(np.arctan2(p_ecef[1], p_ecef[0]))),
                t_fall_s=float(t_fall), t_impact_s=float(t_imp))


def trace(t_s, r, phi, vr, vt, beta_rad, lat_gd_deg, lon_deg, mu=MU_E, r_surf=R_E, omega=OMEGA_E):
    """IIP along a planar powered-flight history (arrays from Stage2Sim). Returns dict of arrays: t_s, lat_gd_deg,
    lon_deg, t_fall_s, alt_m (vehicle altitude above r_surf). NaN rows once the arc no longer reaches the surface."""
    out = {k: np.full(len(t_s), np.nan) for k in ("lat_gd_deg", "lon_deg", "t_fall_s")}
    for k in range(len(t_s)):
        rr, vv = plane_to_eci(r[k], phi[k], vr[k], vt[k], beta_rad, lat_gd_deg, lon_deg)
        ip = impact_point(rr, vv, t_s[k], mu=mu, r_surf=r_surf, omega=omega)
        for key in out:
            out[key][k] = ip[key]
    out["t_s"] = np.asarray(t_s, float)
    out["alt_m"] = np.asarray(r, float) - r_surf
    return out


def gc_distance_km(lat1_deg, lon1_deg, lat2_deg, lon2_deg, r_km=6371.0):
    """Great-circle distance [km] on a sphere of radius r_km (haversine; arrays broadcast)."""
    la1, lo1, la2, lo2 = map(np.radians, (lat1_deg, lon1_deg, lat2_deg, lon2_deg))
    a = np.sin((la2 - la1) / 2) ** 2 + np.cos(la1) * np.cos(la2) * np.sin((lo2 - lo1) / 2) ** 2
    return 2.0 * r_km * np.arcsin(np.sqrt(np.clip(a, 0.0, 1.0)))


# ---------------------------------------------------------------- Stage2Sim history -> one powered-flight state list

def stage2sim_powered_states(R, t_stage):
    """Concatenate a Stage2Sim ascent dict R (stage-1 history R["H"], stage-2 history R["hist"]) into powered-flight
    arrays (t_s, r, phi, vr, vt). Stage-2 times are offset by MECO + t_stage. The staging coast itself is skipped: the
    drag-free IIP is constant while thrust is off."""
    H, h2 = R["H"], R["hist"]
    t_ign = H["t"][-1] + t_stage
    return (np.r_[H["t"], t_ign + h2[:, 0]], np.r_[H["r"], h2[:, 1]], np.r_[H["phi"], h2[:, 2]],
            np.r_[H["vr"], h2[:, 3]], np.r_[H["vt"], h2[:, 4]])


# ---------------------------------------------------------------- land: which country is under the IIP, distance to land

def _unit(lat_deg, lon_deg):
    la, lo = np.radians(lat_deg), np.radians(lon_deg)
    return np.c_[np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)]


class Land:
    """Country polygons (outer rings, [lon, lat] deg) for point-in-land and distance-to-land queries.

    Built from data/reference/land_ne50m_atlantic.json (Natural Earth 1:50m). Rings that wrap the antimeridian (lon
    span > 300 deg) are skipped; the IIP stays inside lon -100..45. Distance to land = great-circle distance to the
    nearest ring vertex (1:50m vertex spacing: a few km), so it overstates the true distance by at most that much."""

    def __init__(self, polygons):
        from scipy.spatial import cKDTree
        self.polys = []
        for p in polygons:
            ring = np.asarray(p["ring"], float)
            if np.ptp(ring[:, 0]) > 300.0:
                continue
            self.polys.append((p["name"], ring[:, 0], ring[:, 1],
                               (ring[:, 0].min(), ring[:, 0].max(), ring[:, 1].min(), ring[:, 1].max())))
        verts = np.vstack([np.c_[lo, la] for _, lo, la, _ in self.polys])
        self._vert_lat, self._vert_lon = verts[:, 1], verts[:, 0]
        self._names = np.concatenate([[n] * len(lo) for n, lo, _, _ in self.polys])
        self._tree = cKDTree(_unit(verts[:, 1], verts[:, 0]))

    @classmethod
    def from_json(cls, path):
        import json
        with open(path, encoding="utf-8") as f:
            return cls(json.load(f)["polygons"])

    def name_at(self, lat_deg, lon_deg):
        """Country name under each point ('' = sea, also for NaN points). Even-odd ray casting per polygon."""
        lat = np.atleast_1d(np.asarray(lat_deg, float))
        lon = np.atleast_1d(np.asarray(lon_deg, float))
        out = np.full(lat.shape, "", dtype=object)
        ok = np.isfinite(lat) & np.isfinite(lon)
        for name, px, py, (x0, x1, y0, y1) in self.polys:
            cand = ok & (out == "") & (lon >= x0) & (lon <= x1) & (lat >= y0) & (lat <= y1)
            if not cand.any():
                continue
            x, y = lon[cand], lat[cand]
            inside = np.zeros(x.shape, bool)
            xa, ya, xb, yb = px[:-1], py[:-1], px[1:], py[1:]
            for k in range(len(xa)):
                crosses = (ya[k] > y) != (yb[k] > y)
                if crosses.any():
                    xi = xa[k] + (y - ya[k]) * (xb[k] - xa[k]) / (yb[k] - ya[k] + 1e-300)
                    inside ^= crosses & (x < xi)
            idx = np.where(cand)[0][inside]
            out[idx] = name
        return out

    def nearest(self, lat_deg, lon_deg, r_km=6371.0):
        """(distance [km], country name) of the nearest land vertex for each point (NaN, '' for NaN points)."""
        lat = np.atleast_1d(np.asarray(lat_deg, float))
        lon = np.atleast_1d(np.asarray(lon_deg, float))
        d = np.full(lat.shape, np.nan)
        nm = np.full(lat.shape, "", dtype=object)
        ok = np.isfinite(lat) & np.isfinite(lon)
        if ok.any():
            chord, i = self._tree.query(_unit(lat[ok], lon[ok]))
            d[ok] = 2.0 * r_km * np.arcsin(np.clip(chord / 2.0, 0.0, 1.0))
            nm[ok] = self._names[i]
        return d, nm


def overflights(t_s, names):
    """Contiguous runs of the IIP over land: list of dict(name, t_in_s, t_out_s). t_in/t_out are the first/last
    samples over that country (resolution = sample spacing)."""
    runs, cur = [], None
    for t, n in zip(t_s, names):
        if n and cur is not None and n == cur["name"]:
            cur["t_out_s"] = float(t)
        elif n:
            cur = dict(name=n, t_in_s=float(t), t_out_s=float(t))
            runs.append(cur)
        else:
            cur = None
    return runs
