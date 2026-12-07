"""Planet status: retrograde, combust, vargottama, and dignity (exalted / debilitated / own / moolatrikona)."""

from .constants import RASIS

SUN = "Surya (Sun)"
MOON = "Chandra (Moon)"
MARS = "Mangala (Mars)"
MERCURY = "Budha (Mercury)"
JUPITER = "Guru (Jupiter)"
VENUS = "Shukra (Venus)"
SATURN = "Shani (Saturn)"
RAHU = "Rahu (North Node)"
KETU = "Ketu (South Node)"

# Exaltation sign and deep-exaltation degree (BPHS). Debilitation is the opposite sign.
# Rahu/Ketu follow the widely used Vrishabha/Vrischika view.
EXALTATION = {
    SUN: ("Mesha", 10),
    MOON: ("Vrishabha", 3),
    MARS: ("Makara", 28),
    MERCURY: ("Kanya", 15),
    JUPITER: ("Karka", 5),
    VENUS: ("Meena", 27),
    SATURN: ("Tula", 20),
    RAHU: ("Vrishabha", None),
    KETU: ("Vrischika", None),
}

DEBILITATION = {
    planet: (RASIS[(RASIS.index(sign) + 6) % 12], deg) for planet, (sign, deg) in EXALTATION.items()
}

OWN_SIGNS = {
    SUN: ["Simha"],
    MOON: ["Karka"],
    MARS: ["Mesha", "Vrischika"],
    MERCURY: ["Mithuna", "Kanya"],
    JUPITER: ["Dhanu", "Meena"],
    VENUS: ["Vrishabha", "Tula"],
    SATURN: ["Makara", "Kumbha"],
}

# Moolatrikona sign and degree range
MOOLATRIKONA = {
    SUN: ("Simha", 0, 20),
    MOON: ("Vrishabha", 3, 30),
    MARS: ("Mesha", 0, 12),
    MERCURY: ("Kanya", 15, 20),
    JUPITER: ("Dhanu", 0, 10),
    VENUS: ("Tula", 0, 15),
    SATURN: ("Kumbha", 0, 20),
}

# Combustion orbs in degrees from the Sun: (direct, retrograde)
COMBUSTION_ORBS = {
    MOON: (12, 12),
    MARS: (17, 17),
    MERCURY: (14, 12),
    JUPITER: (11, 11),
    VENUS: (10, 8),
    SATURN: (15, 15),
}


def _dm(deg: float) -> str:
    d = int(deg)
    m = min(59, int(round((deg - d) * 60)))
    return f"{d}°{m:02d}'"


def angular_distance(a: float, b: float) -> float:
    return abs((a - b + 180.0) % 360.0 - 180.0)


def get_dignity(planet: str, rasi: str, deg_in_rasi: float) -> str:
    if planet in EXALTATION and EXALTATION[planet][0] == rasi:
        return "Exalted"
    if planet in DEBILITATION and DEBILITATION[planet][0] == rasi:
        return "Debilitated"
    if planet in MOOLATRIKONA:
        mt_sign, lo, hi = MOOLATRIKONA[planet]
        if mt_sign == rasi and lo <= deg_in_rasi < hi:
            return "Moolatrikona"
    if rasi in OWN_SIGNS.get(planet, []):
        return "Own Sign"
    return ""


def is_combust(planet: str, planet_lon: float, sun_lon: float, is_retro: bool):
    if planet not in COMBUSTION_ORBS:
        return False, None, None
    orb = COMBUSTION_ORBS[planet][1 if is_retro else 0]
    dist = angular_distance(planet_lon, sun_lon)
    return dist <= orb, dist, orb


def compute_planet_status(grahas: dict, lagna: dict):
    """
    grahas: chart["grahas"] mapping (needs lon, rasi, deg, is_retro, d9_rasi).
    Returns per-planet status dict and the five summary lists.
    """
    sun_lon = grahas[SUN]["lon"]
    status = {}
    lists = {"Retrograde": [], "Combust": [], "Vargottama": [], "Exalted": [], "Debilitated": []}

    if lagna["rasi"] == lagna["d9_rasi"]:
        lists["Vargottama"].append(f"Lagna (Ascendant) — {lagna['rasi']}")

    for planet, g in grahas.items():
        dignity = get_dignity(planet, g["rasi"], g["deg"])
        combust, dist, orb = is_combust(planet, g["lon"], sun_lon, g["is_retro"])
        vargottama = g["rasi"] == g["d9_rasi"]
        is_node = planet in (RAHU, KETU)
        retro = g["is_retro"] and planet not in (SUN, MOON)

        flags = []
        if retro and not is_node:
            flags.append("R")
        if combust:
            flags.append("C")
        if vargottama:
            flags.append("V")
        if dignity == "Exalted":
            flags.append("↑")
        elif dignity == "Debilitated":
            flags.append("↓")

        status[planet] = {
            "dignity": dignity,
            "combust": combust,
            "sun_distance": dist,
            "vargottama": vargottama,
            "retro": retro,
            "flags": flags,
        }

        if retro:
            lists["Retrograde"].append(
                f"{planet} — {g['rasi']} {_dm(g['deg'])}" + (" (nodes are always retrograde)" if is_node else "")
            )
        if combust:
            lists["Combust"].append(f"{planet} — {_dm(dist)} from Sun (orb {orb}°)")
        if vargottama:
            lists["Vargottama"].append(f"{planet} — {g['rasi']} in D-1 and D-9")
        if dignity in ("Exalted", "Debilitated"):
            sign, deep = (EXALTATION if dignity == "Exalted" else DEBILITATION)[planet]
            deep_txt = f" (deepest at {deep}°)" if deep is not None else ""
            lists[dignity].append(f"{planet} — {sign} {_dm(g['deg'])}{deep_txt}")

    return status, lists
