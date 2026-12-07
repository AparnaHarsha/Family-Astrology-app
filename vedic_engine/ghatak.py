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
    "Makara": ("Vaishakha", "Rikta (4, 9, 14)", "Tuesday", "Rohini", "Ganda", "Shakuni", 4, "Kumbha", "Simha"),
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
        ("Bad Lagna", ls),
        ("Bad Rasi", lo),
        ("Bad Planets", ", ".join(_short(q) for q in _ORDER if natural_score(RASI_LORDS[moon_rasi], q) < 0) or "—"),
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


def favourable_points(sign: str) -> dict:
    lord = RASI_LORDS[sign]
    day, _num, stone, sub, metal, colour, deity = _PLANET_INFO[lord]
    friends = [p for p in _ORDER if p != lord and natural_score(lord, p) > 0]
    friendly_signs = [s for s in RASIS if RASI_LORDS[s] in friends or RASI_LORDS[s] == lord]
    return {
        "Sign lord": _short(lord),
        "Lucky days": ", ".join([day] + [_PLANET_INFO[p][0] for p in friends]),
        "Good planets": ", ".join([_short(lord)] + [_short(p) for p in friends]),
        "Friendly signs": ", ".join(friendly_signs),
        "Lucky stone": stone,
        "Lucky substone": sub,
        "Lucky metal": metal,
        "Lucky colour": colour,
        "Deity": deity,
    }


def favourable_table(moon_rasi: str, lagna_rasi: str) -> pd.DataFrame:
    by_moon = favourable_points(moon_rasi)
    by_lagna = favourable_points(lagna_rasi)
    return pd.DataFrame(
        [
            {"Point": k, f"By Rashi ({moon_rasi})": by_moon[k], f"By Lagna ({lagna_rasi})": by_lagna[k]}
            for k in by_moon
        ]
    )


# --------------------------------------------------------------------------- Numerology from the date of birth

NUMBER_PLANET = {
    1: "Surya (Sun)",
    2: "Chandra (Moon)",
    3: "Guru (Jupiter)",
    4: "Rahu",
    5: "Budha (Mercury)",
    6: "Shukra (Venus)",
    7: "Ketu",
    8: "Shani (Saturn)",
    9: "Mangala (Mars)",
}


def _reduce(n: int) -> int:
    """Add the digits repeatedly down to 1-9."""
    return (n - 1) % 9 + 1 if n > 0 else 0


def numerology_points(birth_date) -> dict:
    birth_number = _reduce(birth_date.day)
    lucky = _reduce(sum(int(c) for c in birth_date.strftime("%d%m%Y")))
    planet = NUMBER_PLANET[lucky]
    if planet in _PLANET_INFO:
        good = sorted({lucky} | {n for n, p in NUMBER_PLANET.items() if p in _PLANET_INFO and natural_score(planet, p) > 0})
        evil = sorted(n for n, p in NUMBER_PLANET.items() if p in _PLANET_INFO and natural_score(planet, p) < 0)
    else:
        good, evil = [lucky], []
    first = birth_date.day if birth_date.day >= 10 else birth_date.day + 9
    good_years = [first + 9 * i for i in range(5)]
    return {
        "Lucky number (destiny)": f"{lucky} ({_short(planet)})",
        "Birth number": f"{birth_number} ({_short(NUMBER_PLANET[birth_number])})",
        "Good numbers": ", ".join(map(str, good)),
        "Evil numbers": ", ".join(map(str, evil)) or "—",
        "Good years (age)": ", ".join(map(str, good_years)),
        "Good years (calendar)": ", ".join(str(birth_date.year + a) for a in good_years),
    }


def numerology_table(birth_date) -> pd.DataFrame:
    return pd.DataFrame([{"Point": k, "Value": v} for k, v in numerology_points(birth_date).items()])
