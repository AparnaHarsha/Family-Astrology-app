"""Gochar (transit) positions relative to the natal Lagna and Moon, with Sade Sati status."""

import datetime

import pandas as pd
import swisseph as swe

from .constants import BASE_GRAHAS, RASIS
from .divisions import get_rasi_from_longitude
from .nakshatra import get_nakshatra_details
from .swe_lock import with_swe_lock

SIDEREAL_FLAGS = swe.FLG_SIDEREAL | swe.FLG_SPEED


def _fmt_dm(deg: float) -> str:
    d = int(deg)
    m = min(59, int((deg - d) * 60))
    return f"{d:02d}°{m:02d}'"


def _house(from_idx: int, to_idx: int) -> int:
    return ((to_idx - from_idx) % 12) + 1


def saturn_phase(house_from_moon: int) -> str:
    return {
        12: "Sade Sati — 1st phase (rising)",
        1: "Sade Sati — 2nd phase (peak, over the Moon)",
        2: "Sade Sati — 3rd phase (setting)",
        4: "Kantaka / Ardhashtama Shani (4th from Moon)",
        8: "Ashtama Shani (8th from Moon)",
    }.get(house_from_moon, "No Sade Sati")


@with_swe_lock
def calculate_transits(
    when_utc: datetime.datetime,
    natal_lagna_rasi: str,
    natal_moon_rasi: str,
    ayanamsa_mode: int,
    node_mode: int,
):
    swe.set_sid_mode(ayanamsa_mode)
    hour = when_utc.hour + when_utc.minute / 60.0 + when_utc.second / 3600.0
    jd_ut = swe.julday(when_utc.year, when_utc.month, when_utc.day, hour)

    lagna_idx = RASIS.index(natal_lagna_rasi)
    moon_idx = RASIS.index(natal_moon_rasi)

    bodies = []
    for label, pid in list(BASE_GRAHAS) + [("Rahu (North Node)", node_mode)]:
        xx = swe.calc_ut(jd_ut, pid, SIDEREAL_FLAGS)[0]
        lon, speed = float(xx[0]) % 360.0, float(xx[3])
        is_node = pid in (swe.MEAN_NODE, swe.TRUE_NODE)
        retro = is_node or (pid not in (swe.SUN, swe.MOON) and speed < 0)
        bodies.append((label, lon, retro))
    rahu_lon = bodies[-1][1]
    bodies.append(("Ketu (South Node)", (rahu_lon + 180.0) % 360.0, True))

    rows, placements, lons, naks = [], {}, {}, {}
    saturn_from_moon = None
    for label, lon, retro in bodies:
        idx, rasi, deg = get_rasi_from_longitude(lon)
        nak, pada, _ = get_nakshatra_details(lon)
        h_lagna, h_moon = _house(lagna_idx, idx), _house(moon_idx, idx)
        if label == "Shani (Saturn)":
            saturn_from_moon = h_moon
        placements.setdefault(rasi, []).append((label, retro))
        lons[label] = lon
        naks[label] = (nak, pada)
        rows.append(
            {
                "Graha": label,
                "Transit Rashi": rasi,
                "Degree": _fmt_dm(deg),
                "Nakshatra": f"{nak} (P{pada})",
                "Motion": "Retrograde" if retro else "Direct",
                "House from Lagna": h_lagna,
                "House from Moon": h_moon,
            }
        )

    return {
        "when_utc": when_utc,
        "table": pd.DataFrame(rows),
        "placements": placements,
        "lons": lons,
        "naks": naks,
        "saturn_from_moon": saturn_from_moon,
        "saturn_status": saturn_phase(saturn_from_moon),
    }
