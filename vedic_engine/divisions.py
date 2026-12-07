"""Divisional chart (Varga) helpers: Rashi (D-1), Drekkana (D-3), Navamsha (D-9)."""

from .constants import RASIS


def get_rasi_from_longitude(sidereal_lon: float):
    lon = float(sidereal_lon) % 360.0
    rasi_index = max(0, min(11, int(lon // 30.0)))
    deg_in_rasi = lon % 30.0
    return rasi_index, RASIS[rasi_index], deg_in_rasi


def get_drekkana_rasi(sidereal_lon: float):
    """Parashari Drekkana (D-3): 1st (0-10 deg) = same sign, 2nd (10-20) = 5th sign, 3rd (20-30) = 9th sign."""
    rasi_idx, _, deg_in_rasi = get_rasi_from_longitude(sidereal_lon)
    part = min(2, int(deg_in_rasi // 10.0))
    offset = [0, 4, 8][part]
    d3_idx = (rasi_idx + offset) % 12
    return RASIS[d3_idx], part + 1


def get_navamsha_rasi(sidereal_lon: float):
    """Navamsha (D-9): each sign is divided into 9 padas of 3°20'."""
    lon = float(sidereal_lon) % 360.0
    pada_global = max(0, min(107, int((lon * 3.0) // 10.0)))
    navamsha_index = pada_global % 12
    return RASIS[navamsha_index]
