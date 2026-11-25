"""Launch pad: the one place its name and coordinates are defined. Everything else imports from here.

KSC Launch Complex 48 (Adi, 2026-11-24: ground operations' choice, final). It replaces LC-39A, which the code used
until then.

Coordinates 28.598848° N, 80.588968° W geodetic: Wikipedia, "Kennedy Space Center Launch Complex 48" (a secondary
source, the same quality as the LC-39A value it replaces). Cross-check: NASA fact sheet FS-2021-03-218-KSC puts LC-48
"about a mile south of Kennedy's historic Launch Complex 39A". These coordinates are 1.8 km (1.1 mi) from the LC-39A
point, about 1.05 km south and 1.5 km east. The same fact sheet gives the pad elevation as 7 ft (2.1 m); the
simulations launch from the WGS-84 surface (h = 0).

LC-39A is kept for regression tests that pin pre-switch numbers (the golden ascent).
"""
import numpy as np

from kairos.constants import E2_WGS84

PAD_NAME = "LC-48"
PAD_LAT_GD = 28.598848            # geodetic latitude [deg]
PAD_LON = -80.588968              # longitude [deg], east positive
PAD_ELEV_M = 7 * 0.3048           # pad elevation [m] (fact sheet); not used by the simulations
PAD_LAT_GC = float(np.degrees(np.arctan((1 - E2_WGS84) * np.tan(np.radians(PAD_LAT_GD)))))   # geocentric [deg]

# LC-39A, the pre-2026-11-24 pad (Wikipedia, secondary), for regression tests only
LC39A_LAT_GD, LC39A_LON = 28.60833, -80.60444
LC39A_LAT_GC = 28.447             # the rounded geocentric value Mission used before the switch
