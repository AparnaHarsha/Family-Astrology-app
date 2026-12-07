"""
Shadbala (six-fold strength), following BPHS as explained in B.V. Raman's
"Graha and Bhava Balas". All values are in virupas (60 virupas = 1 rupa).

Sthana  : Uchcha, Saptavargaja, Ojhayugma (Rasi + Navamsha), Kendradi, Drekkana
Dig     : distance from the house where the planet is strongest
Kala    : Nathonnatha, Paksha, Tribhaga, Abda, Masa, Vara, Hora, Ayana
          (Yuddha bala, planetary war, is not applied)
Cheshta : motional strength (Sun = Ayana bala, Moon = Paksha bala)
Naisargika : natural strength
Drik    : aspect strength (benefic aspects minus malefic aspects, / 4)
"""

import math

import pandas as pd
import swisseph as swe

from .constants import RASIS, RASI_LORDS
from .friendship import natural_score
from .panchang import _sun_event
from .planet_status import DEBILITATION, MOOLATRIKONA, OWN_SIGNS
from .vargas import varga_sign_index
from .swe_lock import with_swe_lock

SUN = "Surya (Sun)"
MOON = "Chandra (Moon)"
MARS = "Mangala (Mars)"
MERCURY = "Budha (Mercury)"
JUPITER = "Guru (Jupiter)"
VENUS = "Shukra (Venus)"
SATURN = "Shani (Saturn)"
PLANETS = [SUN, MOON, MARS, MERCURY, JUPITER, VENUS, SATURN]
SHORT = {SUN: "Sun", MOON: "Moon", MARS: "Mars", MERCURY: "Mercury", JUPITER: "Jupiter", VENUS: "Venus", SATURN: "Saturn"}
SWE_ID = {MARS: swe.MARS, MERCURY: swe.MERCURY, JUPITER: swe.JUPITER, VENUS: swe.VENUS, SATURN: swe.SATURN}

NAISARGIKA = {SUN: 60.0, MOON: 51.43, VENUS: 42.86, JUPITER: 34.29, MERCURY: 25.71, MARS: 17.14, SATURN: 8.57}
REQUIRED_RUPAS = {SUN: 6.5, MOON: 6.0, MARS: 5.0, MERCURY: 7.0, JUPITER: 6.5, VENUS: 5.5, SATURN: 5.0}

# Weekday lords, Sunday = 0
WEEKDAY_LORDS = [SUN, MOON, MARS, MERCURY, JUPITER, VENUS, SATURN]
# Hora (planetary hour) order
CHALDEAN = [SUN, VENUS, MERCURY, MOON, SATURN, JUPITER, MARS]
KALI_EPOCH_DAY = 588466  # civil day number of 18 Feb 3102 BCE (a Friday)
KALI_EPOCH_WEEKDAY = 5  # Friday

SAPTAVARGA = [1, 2, 3, 7, 9, 12, 30]
DIG_STRONG = {SUN: "MC", MARS: "MC", JUPITER: "ASC", MERCURY: "ASC", MOON: "IC", VENUS: "IC", SATURN: "DSC"}


def _norm(x: float) -> float:
    return x % 360.0


def _arc(a: float, b: float) -> float:
    """Shortest angular distance 0..180."""
    d = abs(_norm(a) - _norm(b))
    return 360.0 - d if d > 180.0 else d


# --------------------------------------------------------------------------- Sthana bala


def uchcha_bala(planet, lon):
    sign, deg = DEBILITATION[planet]
    neecha = RASIS.index(sign) * 30.0 + deg
    return _arc(lon, neecha) / 3.0


def _compound(planet, other, grahas):
    """Five-fold relationship score of planet towards other: -2..+2."""
    house = (RASIS.index(grahas[other]["rasi"]) - RASIS.index(grahas[planet]["rasi"])) % 12 + 1
    temporal = 1 if house in (2, 3, 4, 10, 11, 12) else -1
    return natural_score(planet, other) + temporal


_SAPTA_POINTS = {2: 22.5, 1: 15.0, 0: 7.5, -1: 3.75, -2: 1.875}


def saptavargaja_bala(planet, lon, grahas):
    total = 0.0
    for n in SAPTAVARGA:
        sign = RASIS[varga_sign_index(lon, n)]
        if n == 1 and planet in MOOLATRIKONA:
            mt_sign, lo, hi = MOOLATRIKONA[planet]
            if sign == mt_sign and lo <= lon % 30.0 < hi:
                total += 45.0
                continue
        if sign in OWN_SIGNS.get(planet, []):
            total += 30.0
            continue
        lord = RASI_LORDS[sign]
        total += _SAPTA_POINTS[_compound(planet, lord, grahas)]
    return total


def ojhayugma_bala(planet, lon):
    female = planet in (MOON, VENUS)
    total = 0.0
    for sign_idx in (int(lon // 30.0), varga_sign_index(lon, 9)):
        odd = sign_idx % 2 == 0  # Mesha (index 0) is an odd sign
        if odd != female:
            total += 15.0
    return total


def kendradi_bala(lon, lagna_lon):
    house = (int(lon // 30.0) - int(lagna_lon // 30.0)) % 12 + 1
    if house in (1, 4, 7, 10):
        return 60.0
    if house in (2, 5, 8, 11):
        return 30.0
    return 15.0


def drekkana_bala(planet, lon):
    part = int((lon % 30.0) // 10.0)  # 0, 1, 2
    if planet in (SUN, MARS, JUPITER):
        return 15.0 if part == 0 else 0.0
    if planet in (MERCURY, SATURN):
        return 15.0 if part == 1 else 0.0
    return 15.0 if part == 2 else 0.0


# --------------------------------------------------------------------------- Dig bala


def dig_bala(planet, lon, asc, mc):
    strong = {"ASC": asc, "DSC": asc + 180.0, "MC": mc, "IC": mc + 180.0}[DIG_STRONG[planet]]
    return (180.0 - _arc(lon, strong)) / 3.0


# --------------------------------------------------------------------------- Kala bala


def _prev_event(jd, lat, lon, event):
    t = _sun_event(jd - 1.5, lat, lon, event)
    last = None
    guard = 0
    while t is not None and t <= jd and guard < 5:
        last = t
        t = _sun_event(t + 0.01, lat, lon, event)
        guard += 1
    return last


def _weekday(jd_local: float) -> int:
    """0 = Sunday."""
    return int(math.floor(jd_local + 1.5)) % 7


def _declination(sidereal_lon, ayanamsa):
    eps = math.radians(23.4367)
    lam = math.radians(_norm(sidereal_lon + ayanamsa))
    return math.degrees(math.asin(math.sin(eps) * math.sin(lam)))


def ayana_bala(planet, sidereal_lon, ayanamsa):
    dec = _declination(sidereal_lon, ayanamsa)
    if planet in (MOON, SATURN):
        val = (24.0 - dec) / 48.0 * 60.0
    elif planet == MERCURY:
        val = (24.0 + abs(dec)) / 48.0 * 60.0
    else:
        val = (24.0 + dec) / 48.0 * 60.0
    return val * 2.0 if planet == SUN else val


def kala_context(jd_ut, lat, lon, utc_offset_hours):
    """Sunrise/sunset, day or night birth, and the Vara, Hora, Masa and Abda lords."""
    offset_days = utc_offset_hours / 24.0
    rise = _prev_event(jd_ut, lat, lon, swe.CALC_RISE)
    sset = _prev_event(jd_ut, lat, lon, swe.CALC_SET)
    next_rise = _sun_event(jd_ut, lat, lon, swe.CALC_RISE)
    next_set = _sun_event(jd_ut, lat, lon, swe.CALC_SET)
    ok = None not in (rise, sset, next_rise, next_set)
    if ok:
        is_day = rise > sset
        if is_day:
            part = (jd_ut - rise) / (next_set - rise)
        else:
            part = (jd_ut - sset) / (next_rise - sset)
        vara_jd = rise
    else:  # polar fallback: treat 06:00-18:00 local mean time as day
        lmt_hours = ((jd_ut + 0.5) % 1.0) * 24.0 + lon / 15.0
        lmt_hours %= 24.0
        is_day = 6.0 <= lmt_hours < 18.0
        part = ((lmt_hours - 6.0) % 12.0) / 12.0
        vara_jd = jd_ut - ((lmt_hours - 6.0) % 24.0) / 24.0
    vara_lord = WEEKDAY_LORDS[_weekday(vara_jd + offset_days)]
    if ok:
        # Unequal horas: daytime and night are each split into 12 horas.
        hora_n = min(11, int(part * 12)) + (0 if is_day else 12)
    else:
        hora_n = int(max(0.0, jd_ut - vara_jd) * 24.0)
    hora_lord = CHALDEAN[(CHALDEAN.index(vara_lord) + hora_n) % 7]

    day_no = int(math.floor(jd_ut + offset_days + 0.5)) - KALI_EPOCH_DAY
    abda_lord = WEEKDAY_LORDS[(KALI_EPOCH_WEEKDAY + (day_no // 360) * 360) % 7]
    masa_lord = WEEKDAY_LORDS[(KALI_EPOCH_WEEKDAY + (day_no // 30) * 30) % 7]

    # Hour angle of the Sun from local noon (local mean time), -180..180
    lmt = (((jd_ut + 0.5) % 1.0) * 24.0 + lon / 15.0) % 24.0
    hour_angle = (lmt - 12.0) * 15.0
    return {
        "is_day": is_day,
        "part": min(max(part, 0.0), 0.999999),
        "vara_lord": vara_lord,
        "hora_lord": hora_lord,
        "abda_lord": abda_lord,
        "masa_lord": masa_lord,
        "hour_angle": hour_angle,
    }


def nathonnatha_bala(planet, ctx):
    if planet == MERCURY:
        return 60.0
    from_noon = abs(((ctx["hour_angle"] + 180.0) % 360.0) - 180.0)  # 0 at noon, 180 at midnight
    if planet in (SUN, JUPITER, VENUS):
        return (180.0 - from_noon) / 3.0
    return from_noon / 3.0


def _moon_waxing(sun_lon, moon_lon):
    return _norm(moon_lon - sun_lon) < 180.0


def _is_benefic(planet, sun_lon, moon_lon):
    if planet in (JUPITER, VENUS, MERCURY):
        return True
    if planet == MOON:
        return _moon_waxing(sun_lon, moon_lon)
    return False


def paksha_bala(planet, sun_lon, moon_lon):
    elong = _arc(moon_lon, sun_lon)  # 0..180
    if planet == MOON:
        return 2.0 * elong / 3.0
    if planet in (JUPITER, VENUS, MERCURY):
        return elong / 3.0
    return (180.0 - elong) / 3.0


def tribhaga_bala(planet, ctx):
    if planet == JUPITER:
        return 60.0
    third = int(ctx["part"] * 3)
    lords = [MERCURY, SUN, SATURN] if ctx["is_day"] else [MOON, VENUS, MARS]
    return 60.0 if lords[third] == planet else 0.0


# --------------------------------------------------------------------------- Cheshta bala


def _mean_sun_sidereal(jd_ut, ayanamsa):
    t = (jd_ut - 2451545.0) / 36525.0
    return _norm(280.46646 + 36000.76983 * t - ayanamsa)


def _helio_sidereal(jd_ut, pid, ayanamsa):
    res = swe.calc_ut(jd_ut, pid, swe.FLG_SWIEPH | swe.FLG_HELCTR)
    xx = res[0] if isinstance(res[0], (list, tuple)) else res
    return _norm(float(xx[0]) - ayanamsa)


def cheshta_bala(planet, lon, jd_ut, ayanamsa):
    """Cheshta kendra = seeghrochcha - (mean + true) / 2, reduced to 0..180, divided by 3."""
    mean_sun = _mean_sun_sidereal(jd_ut, ayanamsa)
    helio = _helio_sidereal(jd_ut, SWE_ID[planet], ayanamsa)
    if planet in (MERCURY, VENUS):
        seeghrochcha, mean = helio, mean_sun
    else:
        seeghrochcha, mean = mean_sun, helio
    # average of mean and true longitude, taken along the shorter arc
    avg = _norm(mean + ((lon - mean + 180.0) % 360.0 - 180.0) / 2.0)
    kendra = _norm(seeghrochcha - avg)
    if kendra > 180.0:
        kendra = 360.0 - kendra
    return kendra / 3.0


# --------------------------------------------------------------------------- Drik bala


def _drishti(angle):
    """Aspect value (virupas) of a planet on a point `angle` degrees ahead of it."""
    d = _norm(angle)
    if 30.0 <= d < 60.0:
        return (d - 30.0) / 2.0
    if 60.0 <= d < 90.0:
        return d - 60.0 + 15.0
    if 90.0 <= d < 120.0:
        return (120.0 - d) / 2.0 + 30.0
    if 120.0 <= d < 150.0:
        return 150.0 - d
    if 150.0 <= d < 180.0:
        return (d - 150.0) * 2.0
    if 180.0 <= d < 300.0:
        return (300.0 - d) / 2.0
    return 0.0


def _special_drishti(planet, angle):
    """Extra value for the special full aspects of Mars, Jupiter and Saturn."""
    d = _norm(angle)
    if planet == MARS and (90.0 <= d < 120.0 or 210.0 <= d < 240.0):
        return 15.0
    if planet == JUPITER and (120.0 <= d < 150.0 or 240.0 <= d < 270.0):
        return 30.0
    if planet == SATURN and (60.0 <= d < 90.0 or 270.0 <= d < 300.0):
        return 45.0
    return 0.0


def drik_bala(planet, lons, sun_lon, moon_lon):
    total = 0.0
    for other in PLANETS:
        if other == planet:
            continue
        angle = lons[planet] - lons[other]
        value = _drishti(angle) + _special_drishti(other, angle)
        total += value if _is_benefic(other, sun_lon, moon_lon) else -value
    return total / 4.0


# --------------------------------------------------------------------------- Total


@with_swe_lock
def compute_shadbala(chart: dict, lat: float, lon: float):
    grahas = chart["grahas"]
    lons = {p: float(grahas[p]["lon"]) for p in PLANETS}
    sun_lon, moon_lon = lons[SUN], lons[MOON]
    asc = float(chart["lagna"]["lon"])
    ayanamsa = float(chart["ayanamsa_deg"])
    jd_ut = float(chart["jd_ut"])
    utc_offset_hours = (chart["local_dt"].utcoffset().total_seconds() / 3600.0) if chart["local_dt"].utcoffset() else 0.0

    _, ascmc = swe.houses_ex(jd_ut, lat, lon, b"P")[:2]
    mc = _norm(float(ascmc[1]) - ayanamsa)
    ctx = kala_context(jd_ut, lat, lon, utc_offset_hours)

    result = {}
    for p in PLANETS:
        L = lons[p]
        sthana = {
            "Uchcha": uchcha_bala(p, L),
            "Saptavargaja": saptavargaja_bala(p, L, grahas),
            "Ojhayugma": ojhayugma_bala(p, L),
            "Kendradi": kendradi_bala(L, asc),
            "Drekkana": drekkana_bala(p, L),
        }
        paksha = paksha_bala(p, sun_lon, moon_lon)
        ayana = ayana_bala(p, L, ayanamsa)
        kala = {
            "Nathonnatha": nathonnatha_bala(p, ctx),
            "Paksha": paksha,
            "Tribhaga": tribhaga_bala(p, ctx),
            "Abda": 15.0 if ctx["abda_lord"] == p else 0.0,
            "Masa": 30.0 if ctx["masa_lord"] == p else 0.0,
            "Vara": 45.0 if ctx["vara_lord"] == p else 0.0,
            "Hora": 60.0 if ctx["hora_lord"] == p else 0.0,
            "Ayana": ayana,
        }
        if p == SUN:
            cheshta = ayana
        elif p == MOON:
            cheshta = paksha
        else:
            cheshta = cheshta_bala(p, L, jd_ut, ayanamsa)
        parts = {
            "Sthana": sum(sthana.values()),
            "Dig": dig_bala(p, L, asc, mc),
            "Kala": sum(kala.values()),
            "Cheshta": cheshta,
            "Naisargika": NAISARGIKA[p],
            "Drik": drik_bala(p, lons, sun_lon, moon_lon),
        }
        total = sum(parts.values())
        uchcha = sthana["Uchcha"]
        result[p] = {
            "sthana": sthana,
            "kala": kala,
            "parts": parts,
            "total": total,
            "rupas": total / 60.0,
            "required": REQUIRED_RUPAS[p],
            "ratio": (total / 60.0) / REQUIRED_RUPAS[p],
            "ishta": math.sqrt(max(uchcha, 0.0) * max(cheshta, 0.0)),
            "kashta": math.sqrt(max(60.0 - uchcha, 0.0) * max(60.0 - cheshta, 0.0)),
        }
    ranks = sorted(PLANETS, key=lambda q: result[q]["ratio"], reverse=True)
    for i, p in enumerate(ranks, start=1):
        result[p]["rank"] = i
    return {"planets": result, "context": ctx}


def _r(x):
    return round(float(x), 2)


def summary_table(sb) -> pd.DataFrame:
    rows = []
    for p in PLANETS:
        r = sb["planets"][p]
        row = {"Planet": SHORT[p]}
        row.update({k: _r(v) for k, v in r["parts"].items()})
        row["Total (virupas)"] = _r(r["total"])
        row["Rupas"] = _r(r["rupas"])
        row["Required"] = r["required"]
        row["Ratio"] = _r(r["ratio"])
        row["Rank"] = r["rank"]
        row["Strength"] = "Strong" if r["ratio"] >= 1.0 else "Weak"
        rows.append(row)
    return pd.DataFrame(rows)


def detail_table(sb, key: str) -> pd.DataFrame:
    """Sub-components of Sthana bala (key='sthana') or Kala bala (key='kala'): rows = component, cols = planets."""
    comps = list(sb["planets"][SUN][key].keys())
    rows = []
    for c in comps:
        row = {"Component": c}
        row.update({SHORT[p]: _r(sb["planets"][p][key][c]) for p in PLANETS})
        rows.append(row)
    total = {"Component": "Total"}
    total.update({SHORT[p]: _r(sum(sb["planets"][p][key].values())) for p in PLANETS})
    rows.append(total)
    return pd.DataFrame(rows)


def ishta_kashta_table(sb) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "Planet": SHORT[p],
                "Ishta Phala": _r(sb["planets"][p]["ishta"]),
                "Kashta Phala": _r(sb["planets"][p]["kashta"]),
                "Nature": "Benefic results" if sb["planets"][p]["ishta"] >= sb["planets"][p]["kashta"] else "Difficult results",
            }
            for p in PLANETS
        ]
    )


# --------------------------------------------------------------------------- Bhava bala (house strength)

_NARA = {2, 5, 6, 10}  # Mithuna, Kanya, Tula, Kumbha (+ first half of Dhanu)
_JALA = {3, 11}  # Karka, Meena (+ second half of Makara)
_CHATUSH = {0, 1, 4}  # Mesha, Vrishabha, Simha (+ second half of Dhanu, first half of Makara)
# Vrischika (7) is Keeta


def _sign_class(lon: float) -> str:
    s = int(_norm(lon) // 30.0)
    first_half = (_norm(lon) % 30.0) < 15.0
    if s == 8:
        return "Nara" if first_half else "Chatushpada"
    if s == 9:
        return "Chatushpada" if first_half else "Jalachara"
    if s in _NARA:
        return "Nara"
    if s in _JALA:
        return "Jalachara"
    if s in _CHATUSH:
        return "Chatushpada"
    return "Keeta"


# House (index from 0) where each kind of sign is strongest
_CLASS_STRONG_HOUSE = {"Nara": 0, "Jalachara": 3, "Keeta": 6, "Chatushpada": 9}


def compute_bhava_bala(chart: dict, shadbala: dict, bhava_madhya=None):
    """
    Bhava bala (Raman): Bhavadhipati bala (Shadbala of the house lord)
    + Bhava Dig bala (from the kind of sign on the house mid-point)
    + Bhava Drishti bala (aspects on the mid-point: Jupiter and Mercury in full,
      other benefics +1/4, malefics -1/4).
    """
    grahas = chart["grahas"]
    lons = {p: float(grahas[p]["lon"]) for p in PLANETS}
    sun_lon, moon_lon = lons[SUN], lons[MOON]
    if not bhava_madhya:
        asc = float(chart["lagna"]["lon"])
        bhava_madhya = [_norm(asc + 30.0 * i) for i in range(12)]

    rows = []
    for i, bm in enumerate(bhava_madhya):
        lord = RASI_LORDS[RASIS[int(_norm(bm) // 30.0)]]
        adhipati = shadbala["planets"][lord]["total"]
        kind = _sign_class(bm)
        strong_point = bhava_madhya[_CLASS_STRONG_HOUSE[kind]]
        dig = (180.0 - _arc(bm, strong_point)) / 3.0
        drishti = 0.0
        for p in PLANETS:
            angle = bm - lons[p]
            value = _drishti(angle) + _special_drishti(p, angle)
            factor = 1.0 if p in (JUPITER, MERCURY) else 0.25
            drishti += (value if _is_benefic(p, sun_lon, moon_lon) else -value) * factor
        total = adhipati + dig + drishti
        rows.append(
            {
                "house": i + 1,
                "sign": RASIS[int(_norm(bm) // 30.0)],
                "lord": SHORT[lord],
                "kind": kind,
                "adhipati": adhipati,
                "dig": dig,
                "drishti": drishti,
                "total": total,
            }
        )
    for rank, r in enumerate(sorted(rows, key=lambda r: r["total"], reverse=True), start=1):
        r["rank"] = rank
    return rows


def bhava_bala_table(rows) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "House": r["house"],
                "Sign (mid-point)": r["sign"],
                "Lord": r["lord"],
                "Sign kind": r["kind"],
                "Bhavadhipati": _r(r["adhipati"]),
                "Dig": _r(r["dig"]),
                "Drishti": _r(r["drishti"]),
                "Total (virupas)": _r(r["total"]),
                "Rupas": _r(r["total"] / 60.0),
                "Rank": r["rank"],
            }
            for r in rows
        ]
    )
