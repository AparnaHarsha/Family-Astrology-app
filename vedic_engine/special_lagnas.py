"""Sri Lagna, Indu Lagna and Hora Lagna (Parashari).

Sri Lagna: the Lagna longitude plus the Moon's progress through its nakshatra, stretched over the
whole zodiac (fraction of the nakshatra gone x 360 degrees). It is read for wealth and prosperity.

Indu Lagna: take the 9th lord from the Lagna and the 9th lord from the Moon. Each planet has a kala
value (Sun 30, Moon 16, Mars 6, Mercury 8, Jupiter 10, Venus 12, Saturn 1). Add the two values,
divide by 12, and count the remainder (12 if it is 0) signs from the Moon's sign, counting the
Moon's sign as 1. It is read for wealth and financial flow.

Hora Lagna (BPHS, special ascendants): starts at the Sun's longitude at sunrise and moves one sign
in every 2.5 ghatis (one hour). A birth before sunrise counts from the previous day's sunrise.
"""

from __future__ import annotations

import pandas as pd

from .constants import RASIS, RASI_LORDS

NAK_SPAN = 360.0 / 27.0
KALA = {
    "Surya (Sun)": 30, "Chandra (Moon)": 16, "Mangala (Mars)": 6, "Budha (Mercury)": 8,
    "Guru (Jupiter)": 10, "Shukra (Venus)": 12, "Shani (Saturn)": 1,
}


def sri_lagna_lon(lagna_lon: float, moon_lon: float) -> float:
    fraction = (moon_lon % NAK_SPAN) / NAK_SPAN
    return (lagna_lon + fraction * 360.0) % 360.0


def indu_lagna(lagna_rasi: str, moon_rasi: str) -> dict:
    li, mi = RASIS.index(lagna_rasi), RASIS.index(moon_rasi)
    lord_l = RASI_LORDS[RASIS[(li + 8) % 12]]
    lord_m = RASI_LORDS[RASIS[(mi + 8) % 12]]
    total = KALA[lord_l] + KALA[lord_m]
    r = total % 12 or 12
    sign = RASIS[(mi + r - 1) % 12]
    return {"lord_lagna": lord_l, "lord_moon": lord_m, "total": total, "count": r, "rasi": sign}


def hora_lagna_lon(sun_lon_at_sunrise: float, hours_since_sunrise: float) -> float:
    return (sun_lon_at_sunrise + hours_since_sunrise * 30.0) % 360.0


def _dms(x: float) -> str:
    d = int(x)
    m = int((x - d) * 60)
    s = int(round(((x - d) * 60 - m) * 60))
    if s == 60:
        s, m = 0, m + 1
    if m == 60:
        m, d = 0, d + 1
    return f"{d}°{m:02d}'{s:02d}\""


def special_lagnas(lagna_lon: float, moon_lon: float, sunrise: tuple[float, float] | None = None) -> dict:
    """sunrise: (Sun's longitude at the last sunrise before birth, hours from it to birth); None near the poles."""
    sri = sri_lagna_lon(lagna_lon, moon_lon)
    moon_rasi = RASIS[int(moon_lon // 30) % 12]
    lagna_rasi = RASIS[int(lagna_lon // 30) % 12]
    indu = indu_lagna(lagna_rasi, moon_rasi)
    sri_rasi = RASIS[int(sri // 30) % 12]
    house = lambda sign: (RASIS.index(sign) - RASIS.index(lagna_rasi)) % 12 + 1  # noqa: E731
    rows = [
        {"Lagna": "Sri Lagna", "Sign": sri_rasi, "Degree": _dms(sri % 30), "House from Lagna": house(sri_rasi),
         "How": f"Moon is {(moon_lon % NAK_SPAN) / NAK_SPAN * 100:.1f}% through its nakshatra, so Lagna + {(moon_lon % NAK_SPAN) / NAK_SPAN * 360:.2f}°"},
        {"Lagna": "Indu Lagna", "Sign": indu["rasi"], "Degree": "—", "House from Lagna": house(indu["rasi"]),
         "How": f"9th lords {indu['lord_lagna'].split()[0]} + {indu['lord_moon'].split()[0]} = {indu['total']} kala; remainder {indu['count']} signs from the Moon"},
    ]
    hora = None
    if sunrise:
        lon = hora_lagna_lon(*sunrise)
        rasi = RASIS[int(lon // 30) % 12]
        hora = {"lon": lon, "rasi": rasi, "degree": _dms(lon % 30), "house": house(rasi)}
        rows.append({"Lagna": "Hora Lagna", "Sign": rasi, "Degree": hora["degree"], "House from Lagna": hora["house"],
                     "How": f"Sun at sunrise {sunrise[0]:.2f}° + {sunrise[1]:.2f} hours after sunrise (30° per hour)"})
    return {"sri_lon": sri, "indu": indu, "hora": hora, "sunrise": sunrise, "table": pd.DataFrame(rows)}
