"""KP (Krishnamurti Paddhati) sign lord, star lord, sub lord and sub-sub lord."""

import pandas as pd

from .constants import NAKSHATRAS, NAKSHATRA_LORDS, RASIS, RASI_LORDS, VIMSHOTTARI_SEQUENCE
from .nakshatra import NAKSHATRA_SPAN, get_nakshatra_details

_YEARS = dict(VIMSHOTTARI_SEQUENCE)
_ORDER = [name for name, _ in VIMSHOTTARI_SEQUENCE]
_EPS = 1e-9


def _order_from(lord: str):
    i = _ORDER.index(lord)
    return _ORDER[i:] + _ORDER[:i]


def _split(start_lord: str, span: float, offset: float):
    """Divide `span` among the 9 lords (from start_lord) in Vimshottari proportion; find the part holding `offset`."""
    t = 0.0
    lords = _order_from(start_lord)
    for lord in lords:
        width = span * _YEARS[lord] / 120.0
        if offset < t + width - _EPS or lord == lords[-1]:
            return lord, width, max(0.0, offset - t)
        t += width
    return lords[-1], width, 0.0  # unreachable


def _english(name: str) -> str:
    return name.split("(")[-1].rstrip(")") if "(" in name else name


def kp_lords(lon: float):
    lon = float(lon) % 360.0
    nak_index = max(0, min(26, int((lon * 27.0) // 360.0)))
    star = NAKSHATRA_LORDS[nak_index]
    in_nak = lon - nak_index * NAKSHATRA_SPAN
    sub, sub_width, in_sub = _split(star, NAKSHATRA_SPAN, in_nak)
    sub_sub, _, _ = _split(sub, sub_width, in_sub)
    return {
        "Sign Lord": _english(RASI_LORDS[RASIS[int(lon // 30.0)]]),
        "Nakshatra": NAKSHATRAS[nak_index],
        "Star Lord": star,
        "Sub Lord": sub,
        "Sub-Sub Lord": sub_sub,
    }


def _dms(lon: float) -> str:
    deg = lon % 30.0
    d = int(deg)
    m_full = (deg - d) * 60.0
    m = int(m_full)
    s = int(round((m_full - m) * 60.0))
    if s == 60:
        m, s = m + 1, 0
    if m == 60:
        d, m = d + 1, 0
    return f"{d:02d}°{m:02d}'{s:02d}\""


def kp_table(lagna_lon: float, grahas: dict, outer_planets: dict | None = None) -> pd.DataFrame:
    bodies = [("Lagna", lagna_lon)] + [(label, g["lon"]) for label, g in grahas.items()]
    bodies += [(label, o["lon"]) for label, o in (outer_planets or {}).items() if "lon" in o]
    rows = []
    for label, lon in bodies:
        lon = float(lon) % 360.0
        row = {"Planet": label, "Sign": RASIS[int(lon // 30.0)], "Degree": _dms(lon)}
        lords = kp_lords(lon)
        row["Nakshatra"] = lords.pop("Nakshatra")
        row["Pada"] = get_nakshatra_details(lon)[1]
        row.update(lords)
        rows.append(row)
    return pd.DataFrame(rows)
