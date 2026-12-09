"""Aspects between each Bhava Madhya (house mid-point) and the grahas, with degree, orb and weight.

Codes: CN conjunction 0, SS semi-sextile 30, NN novile 40, SSQ semi-square 45, QI quintile 72,
SX sextile 60, SQ square 90, TR trine 120, QC quincunx 150, OP opposition 180.
Weight = 1 - orb / allowed orb (1.00 exact, 0.00 at the edge of the orb).
"""

from __future__ import annotations

import pandas as pd

from .constants import GRAHA_SHORT

# code: (exact angle, allowed orb)
ASPECTS = {
    "CN": (0.0, 8.0), "OP": (180.0, 8.0), "TR": (120.0, 8.0), "SQ": (90.0, 7.0), "SX": (60.0, 6.0),
    "SS": (30.0, 2.0), "NN": (40.0, 2.0), "QI": (72.0, 2.0), "SSQ": (45.0, 2.0), "QC": (150.0, 3.0),
}


def _dms(x: float) -> str:
    d = int(x)
    m = int((x - d) * 60)
    s = int(round(((x - d) * 60 - m) * 60))
    if s == 60:
        s, m = 0, m + 1
    if m == 60:
        m, d = 0, d + 1
    return f"{d}°{m:02d}'{s:02d}\""


def bhava_aspect_table(bhava_madhya: list, graha_lons: dict) -> pd.DataFrame:
    """One row per (house mid-point, graha, aspect) found within orb, strongest first inside each house."""
    rows = []
    for i, mid in enumerate(bhava_madhya):
        found = []
        for name, lon in graha_lons.items():
            gap = abs(lon - mid) % 360.0
            gap = 360.0 - gap if gap > 180.0 else gap
            for code, (angle, max_orb) in ASPECTS.items():
                orb = abs(gap - angle)
                if orb <= max_orb:
                    found.append((1.0 - orb / max_orb, GRAHA_SHORT.get(name, name), code, gap, orb))
        for weight, graha, code, gap, orb in sorted(found, key=lambda f: -f[0]):
            rows.append({"Bhava": i + 1, "Graha": graha, "Aspect": code, "Degree": _dms(gap),
                         "Orb": _dms(orb), "Weight": f"{weight:.2f}"})
    return pd.DataFrame(rows, columns=["Bhava", "Graha", "Aspect", "Degree", "Orb", "Weight"])
