"""Rajyoga and related yoga detection from the Rashi (D-1) chart."""

from .constants import RASIS, RASI_LORDS
from .planet_status import (
    DEBILITATION,
    EXALTATION,
    JUPITER,
    MARS,
    MERCURY,
    MOON,
    SATURN,
    SUN,
    VENUS,
)

KENDRAS = (1, 4, 7, 10)
TRIKONAS = (1, 5, 9)
DUSTHANAS = (6, 8, 12)

# Special full aspects (house counts) besides the 7th
SPECIAL_ASPECTS = {MARS: (4, 8), JUPITER: (5, 9), SATURN: (3, 10)}

MAHAPURUSHA = {
    MARS: "Ruchaka",
    MERCURY: "Bhadra",
    JUPITER: "Hamsa",
    VENUS: "Malavya",
    SATURN: "Shasha",
}


def _short(planet: str) -> str:
    if planet.startswith(("Rahu", "Ketu")):
        return planet.split()[0]
    return planet.split("(")[-1].rstrip(")") if "(" in planet else planet


def _sign_idx(grahas, planet):
    return RASIS.index(grahas[planet]["rasi"])


def _count(from_idx: int, to_idx: int) -> int:
    """House count from one sign to another (same sign = 1)."""
    return ((to_idx - from_idx) % 12) + 1


def _aspects(grahas, a, b) -> bool:
    """True if planet a casts a full Vedic aspect on planet b's sign."""
    n = _count(_sign_idx(grahas, a), _sign_idx(grahas, b))
    return n == 7 or n in SPECIAL_ASPECTS.get(a, ())


def _relationship(grahas, a, b):
    """Conjunction, sign exchange, or mutual aspect between two planets."""
    if grahas[a]["rasi"] == grahas[b]["rasi"]:
        return "conjunct"
    if RASI_LORDS[grahas[a]["rasi"]] == b and RASI_LORDS[grahas[b]["rasi"]] == a:
        return "sign exchange"
    if _aspects(grahas, a, b) and _aspects(grahas, b, a):
        return "mutual aspect"
    return None


def detect_yogas(grahas: dict, lagna_rasi: str, planet_status: dict):
    """Return a list of {"Yoga", "Planets", "Details"} dicts for yogas present in the chart."""
    lagna_idx = RASIS.index(lagna_rasi)
    moon_idx = _sign_idx(grahas, MOON)

    def house_of(planet):
        return grahas[planet]["house"]

    def lord_of(house):
        return RASI_LORDS[RASIS[(lagna_idx + house - 1) % 12]]

    def in_kendra_from_lagna_or_moon(planet):
        idx = _sign_idx(grahas, planet)
        return _count(lagna_idx, idx) in KENDRAS or _count(moon_idx, idx) in KENDRAS

    def weak_note(planet):
        notes = []
        st = planet_status.get(planet, {})
        if st.get("combust"):
            notes.append("combust")
        if st.get("dignity") == "Debilitated":
            notes.append("debilitated")
        return f" ({_short(planet)} is {' and '.join(notes)}, so the yoga is weakened)" if notes else ""

    found = []

    def add(name, planets, details):
        found.append({"Yoga": name, "Planets": ", ".join(_short(p) for p in planets), "Details": details})

    # Pancha Mahapurusha: own or exalted sign in a kendra from Lagna
    for planet, yoga in MAHAPURUSHA.items():
        dignity = planet_status[planet]["dignity"]
        if dignity in ("Exalted", "Own Sign", "Moolatrikona") and house_of(planet) in KENDRAS:
            add(
                f"{yoga} Yoga (Pancha Mahapurusha)",
                [planet],
                f"{_short(planet)} is {dignity.lower()} in {grahas[planet]['rasi']}, house {house_of(planet)} (a kendra).",
            )

    # Gaja Kesari: Jupiter in a kendra from the Moon
    if _count(moon_idx, _sign_idx(grahas, JUPITER)) in KENDRAS:
        add(
            "Gaja Kesari Yoga",
            [JUPITER, MOON],
            f"Jupiter is in house {_count(moon_idx, _sign_idx(grahas, JUPITER))} from the Moon."
            + weak_note(JUPITER),
        )

    # Budha-Aditya: Sun and Mercury together
    if grahas[SUN]["rasi"] == grahas[MERCURY]["rasi"]:
        add(
            "Budha-Aditya Yoga",
            [SUN, MERCURY],
            f"Sun and Mercury together in {grahas[SUN]['rasi']}, house {house_of(SUN)}." + weak_note(MERCURY),
        )

    # Chandra-Mangala: Moon and Mars together
    if grahas[MOON]["rasi"] == grahas[MARS]["rasi"]:
        add(
            "Chandra-Mangala Yoga",
            [MOON, MARS],
            f"Moon and Mars together in {grahas[MOON]['rasi']}, house {house_of(MOON)}.",
        )

    # Yogakaraka: one planet owning a kendra (4/7/10) and a trikona (5/9)
    owned = {}
    for h in range(1, 13):
        owned.setdefault(lord_of(h), []).append(h)
    for planet, houses in owned.items():
        k = [h for h in houses if h in (4, 7, 10)]
        t = [h for h in houses if h in (5, 9)]
        if k and t:
            add(
                "Yogakaraka Planet",
                [planet],
                f"{_short(planet)} rules houses {k[0]} (kendra) and {t[0]} (trikona); "
                f"placed in house {house_of(planet)}." + weak_note(planet),
            )

    # Kendra-Trikona Raja Yoga and Dharma-Karmadhipati Yoga
    seen = set()
    for k in KENDRAS:
        for t in TRIKONAS:
            if k == t:
                continue
            a, b = lord_of(k), lord_of(t)
            if a == b:
                continue
            key = frozenset((a, b))
            if key in seen:
                continue
            rel = _relationship(grahas, a, b)
            if rel:
                seen.add(key)
                k_houses = sorted(set(owned[a]) & set(KENDRAS + TRIKONAS))
                t_houses = sorted(set(owned[b]) & set(KENDRAS + TRIKONAS))
                is_dk = (9 in owned[a] and 10 in owned[b]) or (10 in owned[a] and 9 in owned[b])
                name = "Dharma-Karmadhipati Raja Yoga" if is_dk else "Kendra-Trikona Raja Yoga"
                add(
                    name,
                    [a, b],
                    f"Lord of {', '.join(map(str, k_houses))} ({_short(a)}) and lord of "
                    f"{', '.join(map(str, t_houses))} ({_short(b)}) are in {rel}."
                    + weak_note(a) + weak_note(b),
                )

    # Viparita Raja Yoga: lords of 6, 8, 12 placed in 6, 8, 12
    for h, name in ((6, "Harsha"), (8, "Sarala"), (12, "Vimala")):
        lord = lord_of(h)
        if house_of(lord) in DUSTHANAS:
            add(
                f"{name} Viparita Raja Yoga",
                [lord],
                f"Lord of house {h} ({_short(lord)}) is placed in house {house_of(lord)}.",
            )

    # Neecha Bhanga Raja Yoga: cancellation of debilitation
    for planet, st in planet_status.items():
        if st.get("dignity") != "Debilitated" or planet not in (SUN, MOON, MARS, MERCURY, JUPITER, VENUS, SATURN):
            continue
        deb_sign = DEBILITATION[planet][0]
        reasons = []
        deb_lord = RASI_LORDS[deb_sign]
        if deb_lord != planet and in_kendra_from_lagna_or_moon(deb_lord):
            reasons.append(f"{_short(deb_lord)} (lord of {deb_sign}) is in a kendra from Lagna or Moon")
        exa_lord = RASI_LORDS[EXALTATION[planet][0]]
        if exa_lord != planet and in_kendra_from_lagna_or_moon(exa_lord):
            reasons.append(f"{_short(exa_lord)} (lord of its exaltation sign) is in a kendra from Lagna or Moon")
        for other, (sign, _) in EXALTATION.items():
            if sign == deb_sign and other != planet and other in grahas and in_kendra_from_lagna_or_moon(other):
                reasons.append(f"{_short(other)} (exalted in {deb_sign}) is in a kendra from Lagna or Moon")
        if reasons:
            add("Neecha Bhanga Raja Yoga", [planet], f"Debilitated {_short(planet)}: " + "; ".join(reasons) + ".")

    return found


CHECKED_YOGAS = [
    "Pancha Mahapurusha (Ruchaka, Bhadra, Hamsa, Malavya, Shasha)",
    "Gaja Kesari",
    "Budha-Aditya",
    "Chandra-Mangala",
    "Yogakaraka planet",
    "Kendra-Trikona Raja Yoga",
    "Dharma-Karmadhipati Raja Yoga",
    "Viparita Raja Yoga (Harsha, Sarala, Vimala)",
    "Neecha Bhanga Raja Yoga",
]
