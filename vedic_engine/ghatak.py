"""Ghataka Chakra (inauspicious factors by Janma Rashi) and Favourable points."""

import pandas as pd

from .constants import RASIS, RASI_LORDS
from .friendship import natural_score

# Traditional Ghataka Chakra, keyed by the Moon sign (Janma Rashi).
# (month, tithi, day, nakshatra, yoga, karana, prahar, lagna same sex, lagna opposite sex)
GHATAKA = {
    "Mesha": ("Kartika", "Nanda (1, 6, 11)", "Sunday", "Magha", "Vishkumbha", "Bava", 1, "Mesha", "Tula"),
    "Vrishabha": ("Margashirsha", "Purna (5, 10, 15)", "Saturday", "Hasta", "Shula", "Shakuni", 4, "Vrishabha", "Vrischika"),
    "Mithuna": ("Ashadha", "Bhadra (2, 7, 12)", "Monday", "Swati", "Parigha", "Kaulava", 3, "Karka", "Makara"),
    "Karka": ("Pausha", "Bhadra (2, 7, 12)", "Wednesday", "Anuradha", "Vyaghata", "Naga", 1, "Tula", "Mesha"),
    "Simha": ("Jyeshtha", "Jaya (3, 8, 13)", "Saturday", "Mula", "Dhriti", "Bava", 1, "Makara", "Karka"),
    "Kanya": ("Bhadrapada", "Purna (5, 10, 15)", "Saturday", "Shravana", "Shula", "Kaulava", 1, "Meena", "Kanya"),
    "Tula": ("Magha", "Rikta (4, 9, 14)", "Thursday", "Shatabhisha", "Shukla", "Taitila", 4, "Kanya", "Meena"),
    "Vrischika": ("Ashwin", "Nanda (1, 6, 11)", "Friday", "Revati", "Vyatipata", "Gara", 1, "Vrischika", "Vrishabha"),
    "Dhanu": ("Shravana", "Jaya (3, 8, 13)", "Friday", "Bharani", "Vajra", "Taitila", 1, "Dhanu", "Mithuna"),
    "Makara": ("Vaishakha", "Rikta (4, 9, 14)", "Tuesday", "Rohini", "Vaidhriti", "Shakuni", 4, "Kumbha", "Simha"),
    "Kumbha": ("Chaitra", "Jaya (3, 8, 13)", "Thursday", "Ardra", "Ganda", "Kimstughna", 3, "Mithuna", "Dhanu"),
    "Meena": ("Phalguna", "Purna (5, 10, 15)", "Friday", "Ashlesha", "Vajra", "Chatushpada", 4, "Kumbha", "Simha"),
}


def ghatak_table(moon_rasi: str) -> pd.DataFrame:
    m, t, d, n, y, k, p, ls, lo = GHATAKA[moon_rasi]
    items = [
        ("Bad Month", m),
        ("Bad Tithi", t),
        ("Bad Day", d),
        ("Bad Nakshatra", n),
        ("Bad Yoga", y),
        ("Bad Karana", k),
        ("Bad Prahar", str(p)),
        ("Bad Lagna (same sex)", ls),
        ("Bad Lagna (opposite sex)", lo),
    ]
    return pd.DataFrame([{"Ghatak": a, "Value": b} for a, b in items])


# Favourable points from the lord of a sign.
_PLANET_INFO = {
    "Surya (Sun)": ("Sunday", 1, "Ruby", "Red Garnet / Red Spinel", "Gold, Copper", "Orange, Copper red", "Surya Dev"),
    "Chandra (Moon)": ("Monday", 2, "Pearl", "Moonstone", "Silver", "White, Cream", "Parvati (Gauri)"),
    "Mangala (Mars)": ("Tuesday", 9, "Red Coral", "Carnelian", "Copper", "Red", "Kartikeya (Subrahmanya), Hanuman"),
    "Budha (Mercury)": ("Wednesday", 5, "Emerald", "Peridot / Green Tourmaline", "Bronze", "Green", "Vishnu"),
    "Guru (Jupiter)": ("Thursday", 3, "Yellow Sapphire", "Yellow Topaz / Citrine", "Gold", "Yellow", "Dakshinamurthy, Brihaspati"),
    "Shukra (Venus)": ("Friday", 6, "Diamond", "White Sapphire / Zircon", "Silver, Platinum", "White, Light pink", "Lakshmi"),
    "Shani (Saturn)": ("Saturday", 8, "Blue Sapphire", "Amethyst / Blue Spinel", "Iron", "Black, Dark blue", "Shani Dev, Hanuman"),
}
_ORDER = list(_PLANET_INFO)


def _short(p: str) -> str:
    return p.split("(")[-1].rstrip(")")


def _good_ages(number: int):
    """Ages whose digits add up (repeatedly) to the lucky number, e.g. 8 -> 8, 17, 26, 35 ..."""
    return [age for age in range(1, 91) if (age - 1) % 9 + 1 == number]


def favourable_points(sign: str, birth_year: int | None = None) -> dict:
    lord = RASI_LORDS[sign]
    day, num, stone, sub, metal, colour, deity = _PLANET_INFO[lord]
    friends = [p for p in _ORDER if p != lord and natural_score(lord, p) > 0]
    enemies = [p for p in _ORDER if natural_score(lord, p) < 0]
    friendly_signs = [s for s in RASIS if RASI_LORDS[s] in friends or RASI_LORDS[s] == lord]
    return {
        "Sign lord": _short(lord),
        "Lucky number": str(num),
        "Good numbers": ", ".join(str(_PLANET_INFO[p][1]) for p in friends) or "—",
        "Numbers to avoid": ", ".join(str(_PLANET_INFO[p][1]) for p in enemies) or "—",
        "Good years (age)": ", ".join(str(a) for a in _good_ages(num)),
        "Good years (calendar)": (
            ", ".join(str(birth_year + a) for a in _good_ages(num)) if birth_year else "—"
        ),
        "Lucky days": ", ".join([day] + [_PLANET_INFO[p][0] for p in friends]),
        "Good planets": ", ".join([_short(lord)] + [_short(p) for p in friends]),
        "Friendly signs": ", ".join(friendly_signs),
        "Lucky stone": stone,
        "Lucky substone": sub,
        "Lucky metal": metal,
        "Lucky colour": colour,
        "Deity": deity,
    }


def favourable_table(moon_rasi: str, lagna_rasi: str, birth_year: int | None = None) -> pd.DataFrame:
    by_moon = favourable_points(moon_rasi, birth_year)
    by_lagna = favourable_points(lagna_rasi, birth_year)
    return pd.DataFrame(
        [
            {"Point": k, f"By Rashi ({moon_rasi})": by_moon[k], f"By Lagna ({lagna_rasi})": by_lagna[k]}
            for k in by_moon
        ]
    )
