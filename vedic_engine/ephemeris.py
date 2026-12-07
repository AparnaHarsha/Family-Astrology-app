"""Swiss Ephemeris (Lahiri Sidereal) calculations for Lagna, 9 Grahas, Vargas, and Dasha."""

import datetime
import pandas as pd
import pytz
import swisseph as swe

from .constants import GRAHAS, RASI_ENGLISH, RASI_LORDS
from .dasha import compute_vimshottari_overview
from .divisions import get_drekkana_rasi, get_navamsha_rasi, get_rasi_from_longitude
from .nakshatra import get_nakshatra_details

swe.set_sid_mode(swe.SIDM_LAHIRI)
SIDEREAL_FLAGS = swe.FLG_SIDEREAL | swe.FLG_SPEED


def format_dms(deg_in_rasi: float) -> str:
    d = int(deg_in_rasi)
    rem_minutes = (deg_in_rasi - d) * 60.0
    m = int(rem_minutes)
    s = (rem_minutes - m) * 60.0
    return f"{d:02d}°{m:02d}'{s:04.1f}\""


def format_deg_min_sec(deg_in_rasi: float) -> str:
    return format_dms(deg_in_rasi)


def _calc_planet_lon_speed(jd_ut: float, planet_id: int):
    res = swe.calc_ut(jd_ut, planet_id, SIDEREAL_FLAGS)
    xx = res[0]
    lon_deg = float(xx[0]) % 360.0
    speed_deg = float(xx[3]) if len(xx) > 3 else 0.0
    return lon_deg, speed_deg


def calculate_vedic_chart(
    birth_date: datetime.date,
    birth_time: datetime.time,
    lat: float,
    lon: float,
    tz_name: str,
):
    local_tz = pytz.timezone(tz_name)
    local_dt = local_tz.localize(datetime.datetime.combine(birth_date, birth_time))
    utc_dt = local_dt.astimezone(pytz.utc)

    decimal_hour = utc_dt.hour + utc_dt.minute / 60.0 + utc_dt.second / 3600.0
    jd_ut = swe.julday(utc_dt.year, utc_dt.month, utc_dt.day, decimal_hour)

    # Lagna / Ascendant
    _, ascmc = swe.houses_ex(jd_ut, lat, lon, b"P", flags=swe.FLG_SIDEREAL)
    lagna_lon = float(ascmc[0]) % 360.0
    _, lagna_rasi, lagna_deg = get_rasi_from_longitude(lagna_lon)
    lagna_nak, lagna_pada, _ = get_nakshatra_details(lagna_lon)

    graha_rows = []
    graha_map = {}
    d1_placements = {}
    d9_placements = {}
    d3_placements = {}

    for label, planet_id in GRAHAS:
        p_lon, p_speed = _calc_planet_lon_speed(jd_ut, planet_id)
        _, rasi, deg_in_rasi = get_rasi_from_longitude(p_lon)
        nak_name, pada, nak_lord = get_nakshatra_details(p_lon)
        d9_rasi = get_navamsha_rasi(p_lon)
        d3_rasi, d3_part = get_drekkana_rasi(p_lon)

        if planet_id == swe.MEAN_NODE:
            is_retro = True
            motion = "Retrograde (Node)"
        elif planet_id in (swe.SUN, swe.MOON):
            is_retro = False
            motion = "Direct"
        else:
            is_retro = p_speed < 0
            motion = "Retrograde (R)" if is_retro else "Direct"

        graha_map[label] = {
            "lon": p_lon,
            "rasi": rasi,
            "deg": deg_in_rasi,
            "motion": motion,
            "is_retro": is_retro,
            "nakshatra": nak_name,
            "pada": pada,
            "d9_rasi": d9_rasi,
            "d3_rasi": d3_rasi,
        }

        d1_placements.setdefault(rasi, []).append((label, is_retro))
        d9_placements.setdefault(d9_rasi, []).append((label, is_retro))
        d3_placements.setdefault(d3_rasi, []).append((label, is_retro))

        graha_rows.append(
            {
                "Graha": label,
                "Rashi (D-1)": f"{rasi} ({RASI_ENGLISH[rasi]})",
                "Rashi Lord": RASI_LORDS[rasi],
                "Degree": format_dms(deg_in_rasi),
                "Nakshatra": f"{nak_name} (P{pada})",
                "Nak Lord": nak_lord,
                "Navamsha (D-9)": d9_rasi,
                "Drekkana (D-3)": f"{d3_rasi} (P{d3_part})",
                "Motion": motion,
            }
        )

    # Ketu is 180 degrees opposite Rahu
    rahu_lon = graha_map["Rahu (North Node)"]["lon"]
    ketu_lon = (rahu_lon + 180.0) % 360.0
    _, ketu_rasi, ketu_deg = get_rasi_from_longitude(ketu_lon)
    ketu_nak, ketu_pada, ketu_nak_lord = get_nakshatra_details(ketu_lon)
    ketu_d9 = get_navamsha_rasi(ketu_lon)
    ketu_d3, ketu_d3_part = get_drekkana_rasi(ketu_lon)

    graha_map["Ketu (South Node)"] = {
        "lon": ketu_lon,
        "rasi": ketu_rasi,
        "deg": ketu_deg,
        "motion": "Retrograde (Node)",
        "is_retro": True,
        "nakshatra": ketu_nak,
        "pada": ketu_pada,
        "d9_rasi": ketu_d9,
        "d3_rasi": ketu_d3,
    }
    d1_placements.setdefault(ketu_rasi, []).append(("Ketu (South Node)", True))
    d9_placements.setdefault(ketu_d9, []).append(("Ketu (South Node)", True))
    d3_placements.setdefault(ketu_d3, []).append(("Ketu (South Node)", True))

    graha_rows.append(
        {
            "Graha": "Ketu (South Node)",
            "Rashi (D-1)": f"{ketu_rasi} ({RASI_ENGLISH[ketu_rasi]})",
            "Rashi Lord": RASI_LORDS[ketu_rasi],
            "Degree": format_dms(ketu_deg),
            "Nakshatra": f"{ketu_nak} (P{ketu_pada})",
            "Nak Lord": ketu_nak_lord,
            "Navamsha (D-9)": ketu_d9,
            "Drekkana (D-3)": f"{ketu_d3} (P{ketu_d3_part})",
            "Motion": "Retrograde (Node)",
        }
    )

    moon_lon = graha_map["Chandra (Moon)"]["lon"]
    dasha_lord, dasha_rem_pct, dasha_rows = compute_vimshottari_overview(moon_lon)

    return {
        "utc_dt": utc_dt,
        "jd_ut": jd_ut,
        "lagna": {
            "lon": lagna_lon,
            "rasi": lagna_rasi,
            "deg": lagna_deg,
            "nakshatra": lagna_nak,
            "pada": lagna_pada,
            "d9_rasi": get_navamsha_rasi(lagna_lon),
            "d3_rasi": get_drekkana_rasi(lagna_lon)[0],
        },
        "grahas": graha_map,
        "table": pd.DataFrame(graha_rows),
        "d1_placements": d1_placements,
        "d9_placements": d9_placements,
        "d3_placements": d3_placements,
        "dasha": {
            "birth_lord": dasha_lord,
            "remaining_pct": dasha_rem_pct,
            "table": pd.DataFrame(dasha_rows),
        },
    }
