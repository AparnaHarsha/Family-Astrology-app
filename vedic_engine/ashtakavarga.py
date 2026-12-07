"""Ashtakavarga (Parashari, BPHS): Bhinnashtakavarga, Sarvashtakavarga and Prastharashtakavarga."""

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
CONTRIBUTORS = PLANETS + ["Lagna"]
SHORT = {
    "Surya (Sun)": "Sun",
    "Chandra (Moon)": "Moon",
    "Mangala (Mars)": "Mars",
    "Budha (Mercury)": "Mercury",
    "Guru (Jupiter)": "Jupiter",
    "Shukra (Venus)": "Venus",
    "Shani (Saturn)": "Saturn",
    "Lagna": "Lagna",
}

# BINDUS[planet][contributor] = houses (counted from the contributor) where it gives a bindu.
# Order of contributors: Sun, Moon, Mars, Mercury, Jupiter, Venus, Saturn, Lagna.
_TABLE = {
    "Surya (Sun)": [
        [1, 2, 4, 7, 8, 9, 10, 11],
        [3, 6, 10, 11],
        [1, 2, 4, 7, 8, 9, 10, 11],
        [3, 5, 6, 9, 10, 11, 12],
        [5, 6, 9, 11],
        [6, 7, 12],
        [1, 2, 4, 7, 8, 9, 10, 11],
        [3, 4, 6, 10, 11, 12],
    ],
    "Chandra (Moon)": [
        [3, 6, 7, 8, 10, 11],
        [1, 3, 6, 7, 10, 11],
        [2, 3, 5, 6, 9, 10, 11],
        [1, 3, 4, 5, 7, 8, 10, 11],
        [1, 4, 7, 8, 10, 11, 12],
        [3, 4, 5, 7, 9, 10, 11],
        [3, 5, 6, 11],
        [3, 6, 10, 11],
    ],
    "Mangala (Mars)": [
        [3, 5, 6, 10, 11],
        [3, 6, 11],
        [1, 2, 4, 7, 8, 10, 11],
        [3, 5, 6, 11],
        [6, 10, 11, 12],
        [6, 8, 11, 12],
        [1, 4, 7, 8, 9, 10, 11],
        [1, 3, 6, 10, 11],
    ],
    "Budha (Mercury)": [
        [5, 6, 9, 11, 12],
        [2, 4, 6, 8, 10, 11],
        [1, 2, 4, 7, 8, 9, 10, 11],
        [1, 3, 5, 6, 9, 10, 11, 12],
        [6, 8, 11, 12],
        [1, 2, 3, 4, 5, 8, 9, 11],
        [1, 2, 4, 7, 8, 9, 10, 11],
        [1, 2, 4, 6, 8, 10, 11],
    ],
    "Guru (Jupiter)": [
        [1, 2, 3, 4, 7, 8, 9, 10, 11],
        [2, 5, 7, 9, 11],
        [1, 2, 4, 7, 8, 10, 11],
        [1, 2, 4, 5, 6, 9, 10, 11],
        [1, 2, 3, 4, 7, 8, 10, 11],
        [2, 5, 6, 9, 10, 11],
        [3, 5, 6, 12],
        [1, 2, 4, 5, 6, 7, 9, 10, 11],
    ],
    "Shukra (Venus)": [
        [8, 11, 12],
        [1, 2, 3, 4, 5, 8, 9, 11, 12],
        [3, 5, 6, 9, 11, 12],
        [3, 5, 6, 9, 11],
        [5, 8, 9, 10, 11],
        [1, 2, 3, 4, 5, 8, 9, 10, 11],
        [3, 4, 5, 8, 9, 10, 11],
        [1, 2, 3, 4, 5, 8, 9, 11],
    ],
    "Shani (Saturn)": [
        [1, 2, 4, 7, 8, 10, 11],
        [3, 6, 11],
        [3, 5, 6, 10, 11, 12],
        [6, 8, 9, 10, 11, 12],
        [5, 6, 11, 12],
        [6, 11, 12],
        [3, 5, 6, 11],
        [1, 3, 4, 6, 10, 11],
    ],
}
BINDUS = {p: dict(zip(CONTRIBUTORS, rows)) for p, rows in _TABLE.items()}


def compute_ashtakavarga(grahas: dict, lagna_rasi: str):
    """
    Returns {
      "prastara": {planet: {contributor: [0/1 x 12 signs]}},
      "bav": {planet: [12 totals]},
      "sav": [12 totals],
    }
    Sign index 0 = Mesha ... 11 = Meena.
    """
    positions = {c: RASIS.index(grahas[c]["rasi"]) for c in PLANETS}
    positions["Lagna"] = RASIS.index(lagna_rasi)

    prastara, bav = {}, {}
    for planet in PLANETS:
        grid = {}
        for contributor in CONTRIBUTORS:
            row = [0] * 12
            for house in BINDUS[planet][contributor]:
                row[(positions[contributor] + house - 1) % 12] = 1
            grid[contributor] = row
        prastara[planet] = grid
        bav[planet] = [sum(grid[c][s] for c in CONTRIBUTORS) for s in range(12)]
    sav = [sum(bav[p][s] for p in PLANETS) for s in range(12)]
    return {"prastara": prastara, "bav": bav, "sav": sav, "positions": positions}


def _house_from(lagna_idx: int, sign_idx: int) -> int:
    return (sign_idx - lagna_idx) % 12 + 1


def bav_table(av: dict) -> pd.DataFrame:
    """Rows = signs; columns = each planet's BAV, then SAV."""
    lagna_idx = av["positions"]["Lagna"]
    rows = []
    for s, rasi in enumerate(RASIS):
        row = {"Sign": rasi, "House": _house_from(lagna_idx, s)}
        for p in PLANETS:
            row[SHORT[p]] = av["bav"][p][s]
        row["SAV"] = av["sav"][s]
        rows.append(row)
    total = {"Sign": "Total", "House": ""}
    for p in PLANETS:
        total[SHORT[p]] = sum(av["bav"][p])
    total["SAV"] = sum(av["sav"])
    rows.append(total)
    return pd.DataFrame(rows)


def sav_by_house_table(av: dict) -> pd.DataFrame:
    """SAV in house order from the Lagna, with a strength note (28+ is above average)."""
    lagna_idx = av["positions"]["Lagna"]
    rows = []
    for h in range(12):
        s = (lagna_idx + h) % 12
        pts = av["sav"][s]
        note = "Strong" if pts >= 30 else ("Above average" if pts >= 28 else ("Weak" if pts < 25 else "Average"))
        rows.append({"House": h + 1, "Sign": RASIS[s], "SAV Points": pts, "Strength": note})
    return pd.DataFrame(rows)


def prastara_table(av: dict, planet: str) -> pd.DataFrame:
    """8 contributor rows x 12 sign columns of 0/1, plus a total row (the planet's BAV)."""
    grid = av["prastara"][planet]
    abbr = [r[:3] for r in RASIS]
    rows = []
    for c in CONTRIBUTORS:
        row = {"Contributor": SHORT[c]}
        row.update({abbr[s]: ("●" if grid[c][s] else "·") for s in range(12)})
        row["Total"] = sum(grid[c])
        rows.append(row)
    total = {"Contributor": "BAV total"}
    total.update({abbr[s]: av["bav"][planet][s] for s in range(12)})
    total["Total"] = sum(av["bav"][planet])
    rows.append(total)
    return pd.DataFrame(rows)


def points_placements(points: list) -> dict:
    """Placement dict for the South Indian chart renderer: each sign shows its points."""
    return {RASIS[s]: [(str(points[s]), False)] for s in range(12)}
