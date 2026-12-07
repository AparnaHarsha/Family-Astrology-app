"""Nakshatra and Pada helpers for sidereal longitudes."""

from .constants import NAKSHATRAS, NAKSHATRA_LORDS

NAKSHATRA_SPAN = 360.0 / 27.0  # 13°20'
PADA_SPAN = NAKSHATRA_SPAN / 4.0  # 3°20'


def get_nakshatra_details(sidereal_lon: float):
    lon = float(sidereal_lon) % 360.0
    # Use exact integer scaling (3 / 10 deg per pada) to avoid float boundary drift at 3°20' multiples.
    pada_global = max(0, min(107, int((lon * 3.0) // 10.0)))
    nak_index = pada_global // 4
    pada = (pada_global % 4) + 1
    lord = NAKSHATRA_LORDS[nak_index]
    return NAKSHATRAS[nak_index], pada, lord
