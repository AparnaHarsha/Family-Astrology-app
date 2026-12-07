"""Jaimini Chara Karakas, Karakamsha and Swamsha charts."""

import pandas as pd

KARAKA_PLANETS = [
    "Surya (Sun)",
    "Chandra (Moon)",
    "Mangala (Mars)",
    "Budha (Mercury)",
    "Guru (Jupiter)",
    "Shukra (Venus)",
    "Shani (Saturn)",
]

KARAKA_NAMES = [
    ("AK", "Atmakaraka", "Self, soul"),
    ("AmK", "Amatyakaraka", "Career, minister"),
    ("BK", "Bhratrikaraka", "Siblings"),
    ("MK", "Matrikaraka", "Mother"),
    ("PiK", "Pitrikaraka", "Father"),
    ("GK", "Gnatikaraka", "Rivals, obstacles"),
    ("DK", "Darakaraka", "Spouse"),
]


def compute_chara_karakas(grahas: dict):
    """7 Chara Karakas: planets ranked by degree within their sign, highest first."""
    ranked = sorted(KARAKA_PLANETS, key=lambda p: grahas[p]["lon"] % 30.0, reverse=True)
    return list(zip(KARAKA_NAMES, ranked))


def karaka_table(grahas: dict, karakas) -> pd.DataFrame:
    rows = []
    for (code, name, meaning), planet in karakas:
        g = grahas[planet]
        deg = g["lon"] % 30.0
        d = int(deg)
        m = int((deg - d) * 60)
        rows.append(
            {
                "Karaka": f"{name} ({code})",
                "Planet": planet,
                "Degree in sign": f"{d:02d}°{m:02d}'",
                "Sign": g["rasi"],
                "Navamsha": g["d9_rasi"],
                "Signifies": meaning,
            }
        )
    return pd.DataFrame(rows)


def compute_karakamsha(grahas: dict, d1_placements: dict, d9_placements: dict):
    """
    Karakamsha = the Navamsha (D-9) sign of the Atmakaraka.
    Karakamsha chart = Rashi (D-1) planets with the Karakamsha sign as Lagna.
    Swamsha chart   = Navamsha (D-9) planets with the Karakamsha sign as Lagna.
    """
    karakas = compute_chara_karakas(grahas)
    atmakaraka = karakas[0][1]
    karakamsha_rasi = grahas[atmakaraka]["d9_rasi"]
    return {
        "karakas": karakas,
        "atmakaraka": atmakaraka,
        "karakamsha_rasi": karakamsha_rasi,
        "karakamsha_chart": {"lagna_rasi": karakamsha_rasi, "placements": d1_placements},
        "swamsha_chart": {"lagna_rasi": karakamsha_rasi, "placements": d9_placements},
    }
