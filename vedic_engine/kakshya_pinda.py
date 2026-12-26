"""Kakshya (eighths of a sign in transit) and Shodhya Pinda (reduced Ashtakavarga).

Kakshya: each sign has 8 parts of 3 deg 45 min, ruled by Saturn, Jupiter, Mars, Sun, Venus, Mercury, Moon and
Lagna. A transiting planet is supported there when that lord gave a bindu to the sign in the planet's own
Prastharashtakavarga.

Shodhya Pinda (BPHS ch. 67-69), for each planet's Bhinnashtakavarga:
- Trikona Shodhana: the smallest number of the three trinal signs is taken away from all three, so nothing
  changes when one of them is 0. (B.V. Raman also clears the third sign when two are 0; BPHS does not.)
- Ekadhipatya Shodhana, for the two signs of one lord when both still have a number:
  both occupied - no change; both empty - both take the smaller number, or 0 when equal;
  one occupied - it stays, and the empty sign becomes 0, or equal to the occupied sign if it had more.
  Only Sun to Saturn count as occupants.
- Pinda: reduced numbers x sign measures (Rashi Pinda) + reduced number of each planet's sign x that
  planet's measure (Graha Pinda).
The reductions are checked in the tests against the full table for B.V. Raman's Standard Horoscope.
"""

import pandas as pd

from .ashtakavarga import PLANETS, SHORT
from .constants import RASIS

KAKSHYA_LORDS = [
    "Shani (Saturn)", "Guru (Jupiter)", "Mangala (Mars)", "Surya (Sun)",
    "Shukra (Venus)", "Budha (Mercury)", "Chandra (Moon)", "Lagna",
]
KAKSHYA_SIZE = 30 / 8
_ONE_LORD = [(0, 7), (1, 6), (2, 5), (8, 11), (9, 10)]  # Mars, Venus, Mercury, Jupiter, Saturn
RASHI_MANA = [7, 10, 8, 4, 10, 5, 7, 8, 9, 5, 11, 12]
GRAHA_MANA = dict(zip(PLANETS, [5, 5, 8, 5, 10, 7, 5]))


def kakshya_at(lon: float) -> tuple[int, int]:
    """(sign index, kakshya index 0-7) of a longitude."""
    lon = lon % 360.0
    sign = int(lon // 30) % 12
    return sign, min(7, int((lon - sign * 30) / KAKSHYA_SIZE))


def kakshya_table(av: dict, transit_lons: dict) -> pd.DataFrame:
    """Sun to Saturn in transit: the kakshya each is in, and whether it has a bindu there."""
    rows = []
    for p in PLANETS:
        lon = transit_lons[p] % 360.0
        s, k = kakshya_at(lon)
        lord = KAKSHYA_LORDS[k]
        minutes = int((lon - s * 30) * 60)
        rows.append({
            "Planet": SHORT[p],
            "Transit Rashi": RASIS[s],
            "Degree": f"{minutes // 60:02d}°{minutes % 60:02d}'",
            "Kakshya": k + 1,
            "Kakshya lord": SHORT[lord],
            "Bindu": "Yes" if av["prastara"][p][lord][s] else "No",
            "Bindus in sign": av["bav"][p][s],
        })
    return pd.DataFrame(rows)


def kakshya_grid(av: dict, transit_lons: dict) -> pd.DataFrame:
    """All 8 kakshyas of the sign each planet is passing through; brackets mark the one it is in."""
    rows = []
    for p in PLANETS:
        s, now = kakshya_at(transit_lons[p])
        row = {"Planet": SHORT[p], "Sign": RASIS[s]}
        for k, lord in enumerate(KAKSHYA_LORDS):
            mark = "●" if av["prastara"][p][lord][s] else "·"
            row[f"{k + 1}. {SHORT[lord]}"] = f"[ {mark} ]" if k == now else mark
        rows.append(row)
    return pd.DataFrame(rows)


def trikona_shodhana(points: list) -> list:
    out = list(points)
    for i in range(4):
        low = min(out[i], out[i + 4], out[i + 8])
        for s in (i, i + 4, i + 8):
            out[s] -= low
    return out


def ekadhipatya_shodhana(points: list, occupied: set) -> list:
    out = list(points)
    for a, b in _ONE_LORD:
        if not out[a] or not out[b] or (a in occupied and b in occupied):
            continue
        if a not in occupied and b not in occupied:
            out[a] = out[b] = 0 if out[a] == out[b] else min(out[a], out[b])
        else:
            full, empty = (a, b) if a in occupied else (b, a)
            out[empty] = 0 if out[full] >= out[empty] else out[full]
    return out


def shodhya_pinda(av: dict) -> dict:
    """{planet: {"trikona", "reduced", "rashi", "graha", "total"}}"""
    where = {p: av["positions"][p] for p in PLANETS}
    occupied = set(where.values())
    out = {}
    for p in PLANETS:
        trikona = trikona_shodhana(av["bav"][p])
        reduced = ekadhipatya_shodhana(trikona, occupied)
        rashi = sum(n * m for n, m in zip(reduced, RASHI_MANA))
        graha = sum(reduced[where[q]] * GRAHA_MANA[q] for q in PLANETS)
        out[p] = {"trikona": trikona, "reduced": reduced, "rashi": rashi, "graha": graha, "total": rashi + graha}
    return out


def pinda_table(sp: dict) -> pd.DataFrame:
    return pd.DataFrame([
        {"Planet": SHORT[p], "Rashi Pinda": v["rashi"], "Graha Pinda": v["graha"], "Shodhya Pinda": v["total"]}
        for p, v in sp.items()
    ])


def reduced_table(sp: dict, step: str) -> pd.DataFrame:
    """Rows = signs, columns = planets, after 'trikona' or after both reductions ('reduced')."""
    rows = [{"Sign": r, **{SHORT[p]: sp[p][step][s] for p in PLANETS}} for s, r in enumerate(RASIS)]
    rows.append({"Sign": "Total", **{SHORT[p]: sum(sp[p][step]) for p in PLANETS}})
    return pd.DataFrame(rows)
