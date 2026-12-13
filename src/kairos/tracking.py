"""Ground-station visibility of the vehicle (tracking / telemetry coverage; 2026-12-13, Adi: sourced stations only).

Stations: NASA Near Earth Network ground sites as published in the NEN Users' Guide, 453-NENUG Revision 4 (NASA GSFC
Code 453, effective 14 March 2019, expired 14 March 2024): station sections (DMS) where printed, Table 2-1 (decimal)
otherwise. One antenna per site (antennas at a site are < 1 km apart). The network in 2033 may differ; the newer Near
Space Network Users' Guide (457-GUIDE-0001, 2023) was not used. Eastern Range sites are NOT included (no current
public source).

Elevation mask: 453-NENUG Rev 4 section 17.5 says per-antenna masks are in 453-SPEC documents available on request
(not public); the only number it states is "The NEN does not guarantee X-band data quality transmissions below 10
degrees". Baseline 10 deg (that statement, applied to S-band as a conservative value); 5 deg as a sensitivity
(assumption).

Geometry (SI): same spherical Earth as the flight model (kairos.constants.EARTH, radius a). Stations are placed on that
sphere along their geocentric direction (geodetic -> geocentric latitude on WGS-84, as kairos.iip.pad_eci does for the
pad); "up" is the radial direction (differs from the geodetic normal by <= 0.19 deg). Earth-fixed frame = true-of-date
inertial frame rotated by GAST (no polar motion). No atmospheric refraction, no terrain, no antenna keyholes, no
link budget: geometric line of sight above the mask only.
"""
import numpy as np

from kairos.constants import EARTH, E2_WGS84

SID_DEG_S = 360.98564736629 / 86400.0      # sidereal rotation [deg/s] (as scripts/missed_pass.py)
MASK_BASE_DEG = 10.0
MASK_SENS_DEG = 5.0
SOURCE = "NASA 453-NENUG Rev 4 (2019)"


def dms(d, m=0.0, s=0.0, hemi="N"):
    """Degrees-minutes-seconds -> signed decimal degrees (S and W negative)."""
    v = abs(d) + m / 60.0 + s / 3600.0
    return -v if hemi in ("S", "W") else v


# code, site, geodetic latitude [deg], longitude [deg, east +], where in 453-NENUG Rev 4
STATIONS = [
    ("KUS", "Kennedy Uplink Station, FL", dms(28, 32, 31.43, "N"), dms(80, 38, 34.63, "W"), "§8.2"),
    ("PDL", "Ponce de Leon, New Smyrna, FL", dms(29, 3, 59.93, "N"), dms(80, 54, 46.88, "W"), "§8.3"),
    ("WG1", "Wallops, VA", dms(37, 55, 28, "N"), dms(75, 28, 35, "W"), "§4.2"),
    ("WS1", "White Sands, NM", dms(32, 32, 27, "N"), dms(106, 36, 44, "W"), "WS1 section"),
    ("AS1", "Alaska Satellite Facility, Fairbanks", dms(64, 51, 31, "N"), dms(147, 51, 27, "W"), "§7 (AS1)"),
    ("USAK01", "North Pole, AK", dms(64, 48, 15, "N"), dms(147, 30, 1, "W"), "USAK01 section"),
    ("USHI01", "South Point, HI", dms(19, 0, 50, "N"), dms(155, 39, 47, "W"), "USHI01 section"),
    ("AUWA01", "Dongara, Western Australia", dms(29, 2, 44.78, "S"), dms(115, 20, 55.24, "E"), "AUWA01 section"),
    ("SA1", "Santiago, Chile", -33.1511, -70.6664, "Table 2-1"),
    ("SI1", "Singapore", dms(1, 23, 46, "N"), dms(103, 50, 3, "E"), "§3.7"),
    ("HBK01", "Hartebeesthoek, South Africa", -25.8870, 27.7120, "Table 2-1"),
    ("KU1S", "Kiruna, Sweden", 67.8896, 21.0657, "Table 2-1"),
    ("SG1", "Svalbard, Norway", dms(78, 13, 51, "N"), dms(15, 23, 22, "E"), "§3.2"),
    ("TR2", "TrollSat, Antarctica", dms(72, 0, 8, "S"), dms(2, 31, 27, "E"), "§3.5"),
    ("MG1", "McMurdo, Antarctica", dms(77, 50, 21, "S"), dms(166, 40, 1, "E"), "MGS section (tracking 'not available')"),
]


def geocentric_lat_deg(lat_gd_deg):
    """WGS-84 surface point: geodetic -> geocentric latitude [deg]."""
    return np.degrees(np.arctan((1.0 - E2_WGS84) * np.tan(np.radians(lat_gd_deg))))


def geodetic_lat_deg(lat_gc_deg):
    """Inverse of geocentric_lat_deg (surface point)."""
    return np.degrees(np.arctan(np.tan(np.radians(lat_gc_deg)) / (1.0 - E2_WGS84)))


def station_ecef(lat_gd_deg, lon_deg, r_m=EARTH.r_m):
    """Station position [m], Earth-fixed, on the model sphere along the geocentric direction."""
    la, lo = np.radians(geocentric_lat_deg(lat_gd_deg)), np.radians(lon_deg)
    return r_m * np.array([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)])


def tod_to_ecef(r_tod, t_s, gast0_deg):
    """Positions (3, n) [m] in the true-of-date inertial frame at times t_s [s after the GAST epoch] -> Earth-fixed."""
    th = np.radians(gast0_deg + SID_DEG_S * np.asarray(t_s, float))
    c, s = np.cos(th), np.sin(th)
    x, y, z = r_tod
    return np.array([c * x + s * y, -s * x + c * y, z])


def subpoint(r_ecef):
    """(geodetic latitude [deg], longitude [deg], altitude above the model sphere [m]) of Earth-fixed positions."""
    x, y, z = r_ecef
    r = np.sqrt(x * x + y * y + z * z)
    return geodetic_lat_deg(np.degrees(np.arcsin(z / r))), np.degrees(np.arctan2(y, x)), r - EARTH.r_m


def elevation_deg(r_ecef, st_ecef):
    """Elevation [deg] of Earth-fixed positions (3, n) seen from a station (radial 'up')."""
    up = st_ecef / np.linalg.norm(st_ecef)
    d = r_ecef - st_ecef[:, None]
    return np.degrees(np.arcsin(np.clip((up @ d) / np.linalg.norm(d, axis=0), -1.0, 1.0)))


def intervals_above(t_s, el_deg, mask_deg):
    """[(t_aos, t_los), ...] [s] where el >= mask, edges by linear interpolation (sampled at t_s)."""
    g = np.asarray(el_deg) - mask_deg
    up = g >= 0
    out, k, n = [], 0, len(t_s)
    while k < n:
        if not up[k]:
            k += 1
            continue
        j = k
        while j + 1 < n and up[j + 1]:
            j += 1
        a = t_s[k] if k == 0 else t_s[k - 1] + (t_s[k] - t_s[k - 1]) * (-g[k - 1]) / (g[k] - g[k - 1])
        b = t_s[j] if j == n - 1 else t_s[j] + (t_s[j + 1] - t_s[j]) * g[j] / (g[j] - g[j + 1])
        out.append((float(a), float(b)))
        k = j + 1
    return out
