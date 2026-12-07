"""Shodashavarga: the 16 Parashari divisional charts (D-1 ... D-60)."""

from .constants import RASIS

# (code, name, divisions)
SHODASHAVARGA = [
    ("D-1", "Rashi", 1),
    ("D-2", "Hora", 2),
    ("D-3", "Drekkana", 3),
    ("D-4", "Chaturthamsha", 4),
    ("D-7", "Saptamsha", 7),
    ("D-9", "Navamsha", 9),
    ("D-10", "Dashamsha", 10),
    ("D-12", "Dwadashamsha", 12),
    ("D-16", "Shodashamsha", 16),
    ("D-20", "Vimshamsha", 20),
    ("D-24", "Chaturvimshamsha", 24),
    ("D-27", "Saptavimshamsha (Bhamsha)", 27),
    ("D-30", "Trimshamsha", 30),
    ("D-40", "Khavedamsha", 40),
    ("D-45", "Akshavedamsha", 45),
    ("D-60", "Shashtiamsha", 60),
]

VARGA_SIGNIFICATION = {
    "D-1": "Body, overall life",
    "D-2": "Wealth",
    "D-3": "Siblings, courage",
    "D-4": "Property, fortune",
    "D-7": "Children",
    "D-9": "Spouse, dharma, planet strength",
    "D-10": "Career, status",
    "D-12": "Parents",
    "D-16": "Vehicles, comforts",
    "D-20": "Spiritual progress",
    "D-24": "Education, learning",
    "D-27": "Strengths and weaknesses",
    "D-30": "Misfortunes, health",
    "D-40": "Maternal legacy",
    "D-45": "Paternal legacy, character",
    "D-60": "Past karma, overall",
}

# Movable (chara), fixed (sthira), dual (dvisvabhava) sign groups by index mod 3
_MOVABLE, _FIXED, _DUAL = 0, 1, 2


def _split(sidereal_lon: float, n: int):
    lon = float(sidereal_lon) % 360.0
    sign = min(11, int(lon // 30.0))
    deg = lon - sign * 30.0
    part = min(n - 1, int(deg * n / 30.0))
    return sign, deg, part


def varga_sign_index(sidereal_lon: float, n: int) -> int:
    """Return the sign index (0 = Mesha) of a longitude in the D-n chart (Parashari rules)."""
    sign, deg, part = _split(sidereal_lon, n)
    odd = sign % 2 == 0  # Mesha (index 0) is an odd sign
    modality = sign % 3

    if n == 1:
        return sign
    if n == 2:  # Hora: odd signs Sun then Moon; even signs Moon then Sun
        first, second = (4, 3) if odd else (3, 4)
        return first if part == 0 else second
    if n == 3:  # Drekkana: same, 5th, 9th
        return (sign + 4 * part) % 12
    if n == 4:  # Chaturthamsha: same, 4th, 7th, 10th
        return (sign + 3 * part) % 12
    if n == 7:  # Saptamsha: odd from same sign, even from 7th
        return (sign + (0 if odd else 6) + part) % 12
    if n == 9:  # Navamsha: continuous from Mesha
        return (sign * 9 + part) % 12
    if n == 10:  # Dashamsha: odd from same sign, even from 9th
        return (sign + (0 if odd else 8) + part) % 12
    if n == 12:  # Dwadashamsha: from same sign
        return (sign + part) % 12
    if n in (16, 45):  # movable from Mesha, fixed from Simha, dual from Dhanu
        start = {_MOVABLE: 0, _FIXED: 4, _DUAL: 8}[modality]
        return (start + part) % 12
    if n == 20:  # movable from Mesha, fixed from Dhanu, dual from Simha
        start = {_MOVABLE: 0, _FIXED: 8, _DUAL: 4}[modality]
        return (start + part) % 12
    if n == 24:  # odd from Simha, even from Karka
        return ((4 if odd else 3) + part) % 12
    if n == 27:  # continuous from Mesha (fire-Mesha, earth-Karka, air-Tula, water-Makara)
        return (sign * 27 + part) % 12
    if n == 30:  # Trimshamsha: unequal parts
        if odd:  # Mars 5, Saturn 5, Jupiter 8, Mercury 7, Venus 5
            bounds = [(5, 0), (10, 10), (18, 8), (25, 2), (30, 6)]
        else:  # Venus 5, Mercury 7, Jupiter 8, Saturn 5, Mars 5
            bounds = [(5, 1), (12, 5), (20, 11), (25, 9), (30, 7)]
        for upper, target in bounds:
            if deg < upper:
                return target
        return bounds[-1][1]
    if n == 40:  # odd from Mesha, even from Tula
        return ((0 if odd else 6) + part) % 12
    if n == 60:  # from same sign
        return (sign + part) % 12
    raise ValueError(f"Unsupported varga D-{n}")


def varga_rasi(sidereal_lon: float, n: int) -> str:
    return RASIS[varga_sign_index(sidereal_lon, n)]


def compute_shodashavarga(body_longitudes: dict, retro_flags: dict):
    """
    body_longitudes: {label: sidereal_lon} including "Lagna (Ascendant)".
    Returns {code: {"lagna_rasi": str, "placements": {rasi: [(label, is_retro)]}}}
    and a {label: {code: rasi}} lookup.
    """
    charts = {}
    by_body = {label: {} for label in body_longitudes}
    for code, _, n in SHODASHAVARGA:
        placements = {}
        lagna_rasi = None
        for label, lon in body_longitudes.items():
            rasi = varga_rasi(lon, n)
            by_body[label][code] = rasi
            if label == "Lagna (Ascendant)":
                lagna_rasi = rasi
            else:
                placements.setdefault(rasi, []).append((label, retro_flags.get(label, False)))
        charts[code] = {"lagna_rasi": lagna_rasi, "placements": placements}
    return charts, by_body
