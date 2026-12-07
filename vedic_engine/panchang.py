"""Janma Panchang: Tithi, Vara, Nakshatra, Yoga, Karana, plus sunrise and sunset at the birth place."""

import datetime

import swisseph as swe

from .nakshatra import get_nakshatra_details

TITHI_NAMES = [
    "Pratipada", "Dwitiya", "Tritiya", "Chaturthi", "Panchami", "Shashthi", "Saptami",
    "Ashtami", "Navami", "Dashami", "Ekadashi", "Dwadashi", "Trayodashi", "Chaturdashi",
]

YOGA_NAMES = [
    "Vishkambha", "Priti", "Ayushman", "Saubhagya", "Shobhana", "Atiganda", "Sukarma",
    "Dhriti", "Shoola", "Ganda", "Vriddhi", "Dhruva", "Vyaghata", "Harshana", "Vajra",
    "Siddhi", "Vyatipata", "Variyan", "Parigha", "Shiva", "Siddha", "Sadhya", "Shubha",
    "Shukla", "Brahma", "Indra", "Vaidhriti",
]

MOVABLE_KARANAS = ["Bava", "Balava", "Kaulava", "Taitila", "Garaja", "Vanija", "Vishti (Bhadra)"]

# Python weekday(): Monday = 0
VARA_NAMES = {
    0: "Somavara (Monday)",
    1: "Mangalavara (Tuesday)",
    2: "Budhavara (Wednesday)",
    3: "Guruvara (Thursday)",
    4: "Shukravara (Friday)",
    5: "Shanivara (Saturday)",
    6: "Ravivara (Sunday)",
}


def _karana_name(k: int) -> str:
    """k = half-tithi index 0..59 from the start of Shukla Pratipada."""
    if k == 0:
        return "Kimstughna"
    if k == 57:
        return "Shakuni"
    if k == 58:
        return "Chatushpada"
    if k == 59:
        return "Naga"
    return MOVABLE_KARANAS[(k - 1) % 7]


def _sun_event(jd_start: float, lat: float, lon: float, event: int):
    """Next sunrise/sunset after jd_start (UT). Returns a JD or None."""
    try:
        res, tret = swe.rise_trans(jd_start, swe.SUN, event, (lon, lat, 0.0))
        if res == 0:
            return float(tret[0])
    except TypeError:
        try:  # older pyswisseph signature
            res, tret = swe.rise_trans(jd_start, swe.SUN, lon, lat, 0.0, 0.0, 0.0, event)
            if res == 0:
                return float(tret[0])
        except Exception:
            return None
    except Exception:
        return None
    return None


def _jd_to_local(jd: float, offset: datetime.timedelta) -> datetime.datetime:
    y, m, d, h = swe.revjul(jd)
    utc = datetime.datetime(y, m, d) + datetime.timedelta(hours=h)
    return utc + offset


def compute_panchang(jd_ut, sun_lon, moon_lon, lat, lon, local_dt):
    elong = (moon_lon - sun_lon) % 360.0
    tithi_idx = int(elong // 12.0)  # 0..29
    paksha = "Shukla Paksha (waxing)" if tithi_idx < 15 else "Krishna Paksha (waning)"
    if tithi_idx == 14:
        tithi = "Purnima"
    elif tithi_idx == 29:
        tithi = "Amavasya"
    else:
        tithi = TITHI_NAMES[tithi_idx % 15]
    tithi_left = (12.0 - (elong % 12.0)) / 12.0 * 100.0

    yoga_idx = min(26, int(((sun_lon + moon_lon) % 360.0) // (360.0 / 27.0)))
    karana = _karana_name(min(59, int(elong // 6.0)))
    nak, pada, nak_lord = get_nakshatra_details(moon_lon)

    offset = local_dt.utcoffset() or datetime.timedelta(0)
    local_midnight = datetime.datetime.combine(local_dt.date(), datetime.time(0, 0))
    utc_midnight = local_midnight - offset
    jd_midnight = swe.julday(
        utc_midnight.year, utc_midnight.month, utc_midnight.day,
        utc_midnight.hour + utc_midnight.minute / 60.0,
    )
    sunrise = _sun_event(jd_midnight, lat, lon, swe.CALC_RISE)
    sunset = _sun_event(jd_midnight, lat, lon, swe.CALC_SET)

    # The Vedic day (Vara) runs from sunrise to the next sunrise.
    weekday = local_dt.weekday()
    before_sunrise = sunrise is not None and jd_ut < sunrise
    if before_sunrise:
        weekday = (weekday - 1) % 7
    vara = VARA_NAMES[weekday] + (" — born before sunrise, so the previous day's Vara" if before_sunrise else "")

    fmt = "%H:%M:%S"
    return {
        "Tithi": f"{tithi} ({tithi_left:.0f}% remaining)",
        "Paksha": paksha,
        "Vara (Vedic weekday)": vara,
        "Nakshatra": f"{nak} Pada {pada} (lord {nak_lord})",
        "Yoga": YOGA_NAMES[yoga_idx],
        "Karana": karana,
        "Sunrise": _jd_to_local(sunrise, offset).strftime(fmt) if sunrise else "—",
        "Sunset": _jd_to_local(sunset, offset).strftime(fmt) if sunset else "—",
    }
