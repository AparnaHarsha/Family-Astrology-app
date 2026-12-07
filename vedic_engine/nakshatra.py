"""Nakshatra and Pada helpers for sidereal longitudes."""

from .constants import NAKSHATRAS, NAKSHATRA_LORDS

NAKSHATRA_SPAN = 360.0 / 27.0  # 13°20'
PADA_SPAN = NAKSHATRA_SPAN / 4.0  # 3°20'


def get_nakshatra_details(sidereal_lon: float):
    lon = float(sidereal_lon) % 360.0
    nak_index = max(0, min(26, int(lon // NAKSHATRA_SPAN)))
    offset_in_nak = lon % NAKSHATRA_SPAN
    pada = max(1, min(4, int(offset_in_nak // PADA_SPAN) + 1))
    lord = NAKSHATRA_LORDS[nak_index]
    return NAKSHATRAS[nak_index], pada, lord
