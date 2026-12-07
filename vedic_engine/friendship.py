"""Planetary friendship (Parashari): natural, temporal and five-fold combined (Panchadha Maitri)."""

import pandas as pd

from .constants import RASIS

PLANETS = [
    "Surya (Sun)",
    "Chandra (Moon)",
    "Mangala (Mars)",
    "Budha (Mercury)",
    "Guru (Jupiter)",
    "Shukra (Venus)",
    "Shani (Saturn)",
]
SHORT = {
    "Surya (Sun)": "Sun",
    "Chandra (Moon)": "Moon",
    "Mangala (Mars)": "Mars",
    "Budha (Mercury)": "Mercury",
    "Guru (Jupiter)": "Jupiter",
    "Shukra (Venus)": "Venus",
    "Shani (Saturn)": "Saturn",
}

# Naisargika (natural) friendship, BPHS. Anything not listed as friend or enemy is neutral.
_NATURAL = {
    "Sun": ({"Moon", "Mars", "Jupiter"}, {"Venus", "Saturn"}),
    "Moon": ({"Sun", "Mercury"}, set()),
    "Mars": ({"Sun", "Moon", "Jupiter"}, {"Mercury"}),
    "Mercury": ({"Sun", "Venus"}, {"Moon"}),
    "Jupiter": ({"Sun", "Moon", "Mars"}, {"Mercury", "Venus"}),
    "Venus": ({"Mercury", "Saturn"}, {"Sun", "Moon"}),
    "Saturn": ({"Mercury", "Venus"}, {"Sun", "Moon", "Mars"}),
}

# Score: friend +1, neutral 0, enemy -1. Combined = natural + temporal.
_COMBINED_NAMES = {2: "Great Friend", 1: "Friend", 0: "Neutral", -1: "Enemy", -2: "Great Enemy"}
_TEMPORAL_FRIEND_HOUSES = {2, 3, 4, 10, 11, 12}


def natural_score(a: str, b: str) -> int:
    friends, enemies = _NATURAL[SHORT[a]]
    if SHORT[b] in friends:
        return 1
    if SHORT[b] in enemies:
        return -1
    return 0


def temporal_score(grahas: dict, a: str, b: str) -> int:
    """Tatkalika: b is a friend of a if b is in the 2nd, 3rd, 4th, 10th, 11th or 12th from a."""
    house = (RASIS.index(grahas[b]["rasi"]) - RASIS.index(grahas[a]["rasi"])) % 12 + 1
    return 1 if house in _TEMPORAL_FRIEND_HOUSES else -1


def _matrix(grahas: dict, kind: str) -> pd.DataFrame:
    rows = []
    for a in PLANETS:
        row = {"Planet": SHORT[a]}
        for b in PLANETS:
            if a == b:
                row[SHORT[b]] = "—"
                continue
            n = natural_score(a, b)
            if kind == "natural":
                row[SHORT[b]] = {1: "Friend", 0: "Neutral", -1: "Enemy"}[n]
            elif kind == "temporal":
                row[SHORT[b]] = "Friend" if temporal_score(grahas, a, b) > 0 else "Enemy"
            else:
                row[SHORT[b]] = _COMBINED_NAMES[n + temporal_score(grahas, a, b)]
        rows.append(row)
    return pd.DataFrame(rows)


def friendship_tables(grahas: dict):
    """Natural, temporal and combined (five-fold) friendship matrices. Read each row as 'how the row planet sees the column planet'."""
    return {
        "natural": _matrix(grahas, "natural"),
        "temporal": _matrix(grahas, "temporal"),
        "combined": _matrix(grahas, "combined"),
    }
