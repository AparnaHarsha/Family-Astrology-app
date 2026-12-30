"""Swiss Ephemeris (Lahiri / selectable Sidereal) calculations for Lagna, 9 Grahas, Vargas, Chalit, and Dasha."""

import datetime
import pandas as pd
import pytz
import swisseph as swe

from .constants import BASE_GRAHAS, GRAHA_SHORT, RASIS, RASI_ENGLISH, RASI_LORDS
from .panchang import compute_panchang
from .dasha import compute_vimshottari_overview
from .kp import kp_lords
from .divisions import get_drekkana_rasi, get_navamsha_rasi, get_rasi_from_longitude
from .nakshatra import get_nakshatra_details
from .planet_status import compute_planet_status
from .swe_lock import with_swe_lock
from .vargas import compute_shodashavarga
from .yogas import detect_yogas
from .bhava_aspects import bhava_aspect_table
from .shadbala import _prev_event
from .special_lagnas import special_lagnas

swe.set_sid_mode(swe.SIDM_LAHIRI)
SIDEREAL_FLAGS = swe.FLG_SIDEREAL | swe.FLG_SPEED


def format_dms(deg_in_rasi: float) -> str:
    val = max(0.0, float(deg_in_rasi))
    d = int(val)
    rem_minutes = (val - d) * 60.0
    m = int(rem_minutes)
    s = min(59.9, (rem_minutes - m) * 60.0)
    return f"{d:02d}°{m:02d}'{s:04.1f}\""


def format_dm(deg_in_rasi: float) -> str:
    val = float(deg_in_rasi) % 30.0
    d = int(val)
    m = min(59, int((val - d) * 60.0))
    return f"{d:02d}°{m:02d}'"


def format_deg_min_sec(deg_in_rasi: float) -> str:
    return format_dms(deg_in_rasi)


def _calc_planet_lon_speed(jd_ut: float, planet_id: int):
    res = swe.calc_ut(jd_ut, planet_id, SIDEREAL_FLAGS)
    xx = res[0]
    lon_deg = float(xx[0]) % 360.0
    speed_deg = float(xx[3]) if len(xx) > 3 else 0.0
    return lon_deg, speed_deg


def _circular_midpoint(deg_a: float, deg_b: float) -> float:
    diff = (deg_b - deg_a) % 360.0
    return (deg_a + diff / 2.0) % 360.0


def _calc_sripati_bhavas(jd_ut: float, lat: float, lon: float, lagna_lon: float):
    """Return (bhava_madhya, sandhis): Sripati house mid-points and the house start points."""
    try:
        cusps, _ = swe.houses_ex(jd_ut, lat, lon, b"O", flags=swe.FLG_SIDEREAL)
        raw_cusps = cusps[1:13] if len(cusps) == 13 else cusps[:12]
        if len(raw_cusps) == 12:
            bhava_madhya = [float(c) % 360.0 for c in raw_cusps]
            sandhis = [
                _circular_midpoint(bhava_madhya[(i - 1) % 12], bhava_madhya[i])
                for i in range(12)
            ]
            return bhava_madhya, sandhis
    except Exception:
        pass
    madhya = [(lagna_lon + i * 30.0) % 360.0 for i in range(12)]
    return madhya, [(m - 15.0) % 360.0 for m in madhya]


def _sign_deg(lon: float) -> str:
    _, rasi, deg = get_rasi_from_longitude(lon)
    return f"{rasi} {format_dms(deg)}"


def _get_chalit_house(planet_lon: float, sandhis: list[float]) -> int:
    p = float(planet_lon) % 360.0
    for i in range(12):
        start = sandhis[i]
        end = sandhis[(i + 1) % 12]
        span = (end - start) % 360.0
        offset = (p - start) % 360.0
        if offset < span:
            return i + 1
    return 1


def resolve_local_time(naive: datetime.datetime, tz_name: str, utc_offset_hours=None, dst: str = "auto"):
    """
    Birth time with its UTC offset, daylight saving included.
    dst: "auto" (from the time zone history), "yes" (+1 hour on standard time) or "no" (standard time).
    Returns (aware datetime, DST hours applied, note) where note is "", "ambiguous" or "nonexistent".
    """
    note = ""
    if utc_offset_hours is not None:
        # Manual offset is standard time; add an hour only when DST is said to be on.
        extra = 1.0 if dst == "yes" else 0.0
        tz_obj = datetime.timezone(datetime.timedelta(hours=float(utc_offset_hours) + extra))
        return naive.replace(tzinfo=tz_obj), extra, note

    local_tz = pytz.timezone(tz_name)
    try:
        local_dt = local_tz.localize(naive, is_dst=None)
    except pytz.exceptions.AmbiguousTimeError:
        # Clocks went back: this hour happened twice. "yes" picks the first (DST) one.
        note = "ambiguous"
        local_dt = local_tz.localize(naive, is_dst=(dst == "yes"))
    except pytz.exceptions.NonExistentTimeError:
        # Clocks went forward: this time was skipped on the wall clock.
        note = "nonexistent"
        local_dt = local_tz.localize(naive, is_dst=(dst == "yes"))

    dst_td = local_dt.dst() or datetime.timedelta(0)
    if dst in ("yes", "no") and not note:
        standard = (local_dt.utcoffset() or datetime.timedelta(0)) - dst_td
        extra = datetime.timedelta(hours=1) if dst == "yes" else datetime.timedelta(0)
        local_dt = naive.replace(tzinfo=datetime.timezone(standard + extra))
        dst_td = extra
    return local_dt, dst_td.total_seconds() / 3600.0, note


def usual_offset_if_different(local_dt: datetime.datetime, tz_name: str) -> str:
    """The birthplace's own offset on that date ("UTC-06:00") if local_dt uses another one, else ""."""
    if not tz_name or tz_name == "UTC":
        return ""
    usual = resolve_local_time(local_dt.replace(tzinfo=None), tz_name)[0].utcoffset()
    if abs((local_dt.utcoffset() - usual).total_seconds()) < 15 * 60:
        return ""
    minutes = int(round(usual.total_seconds() / 60))
    hours, mins = divmod(abs(minutes), 60)
    return f"UTC{'-' if minutes < 0 else '+'}{hours:02d}:{mins:02d}"


@with_swe_lock
def calculate_vedic_chart(
    birth_date: datetime.date,
    birth_time: datetime.time,
    lat: float,
    lon: float,
    tz_name: str,
    ayanamsa_mode: int = swe.SIDM_LAHIRI,
    node_mode: int = swe.MEAN_NODE,
    utc_offset_hours: float | None = None,
    dst: str = "auto",
):
    swe.set_sid_mode(ayanamsa_mode)

    local_dt, dst_hours, dst_note = resolve_local_time(
        datetime.datetime.combine(birth_date, birth_time), tz_name, utc_offset_hours, dst
    )

    utc_dt = local_dt.astimezone(pytz.utc)
    offset_td = local_dt.utcoffset() or datetime.timedelta(0)
    offset_total_min = int(round(offset_td.total_seconds() / 60.0))
    sign = "+" if offset_total_min >= 0 else "-"
    oh, om = divmod(abs(offset_total_min), 60)
    utc_offset_str = f"UTC{sign}{oh:02d}:{om:02d}"

    decimal_hour = utc_dt.hour + utc_dt.minute / 60.0 + utc_dt.second / 3600.0
    jd_ut = swe.julday(utc_dt.year, utc_dt.month, utc_dt.day, decimal_hour)
    ayanamsa_deg = float(swe.get_ayanamsa_ut(jd_ut)) % 360.0

    # Lagna / Ascendant & Sripati Bhava Sandhis
    _, ascmc = swe.houses_ex(jd_ut, lat, lon, b"P", flags=swe.FLG_SIDEREAL)
    lagna_lon = float(ascmc[0]) % 360.0
    lagna_rasi_idx, lagna_rasi, lagna_deg = get_rasi_from_longitude(lagna_lon)
    lagna_nak, lagna_pada, lagna_nak_lord = get_nakshatra_details(lagna_lon)
    lagna_d9 = get_navamsha_rasi(lagna_lon)
    lagna_d3, lagna_d3_part = get_drekkana_rasi(lagna_lon)
    bhava_madhya, sandhis = _calc_sripati_bhavas(jd_ut, lat, lon, lagna_lon)

    graha_rows = [
        {
            "Graha": "Lagna (Ascendant)",
            "Rashi (D-1)": f"{lagna_rasi} ({RASI_ENGLISH[lagna_rasi]})",
            "Rashi Lord": RASI_LORDS[lagna_rasi],
            "Degree": format_dms(lagna_deg),
            "Nakshatra": lagna_nak,
            "Pada": lagna_pada,
            "Nak Lord": lagna_nak_lord,
            "House": "1",
            "Chalit House": "1",
            "Navamsha (D-9)": lagna_d9,
            "Drekkana (D-3)": f"{lagna_d3} (P{lagna_d3_part})",
            "Motion": "Ascendant",
        }
    ]

    graha_map = {}
    d1_placements = {}
    d9_placements = {}
    d3_placements = {}
    chalit_placements = {}
    d1_degrees = {"Lagna (Ascendant)": format_dm(lagna_deg)}

    grahas_to_calc = list(BASE_GRAHAS) + [("Rahu (North Node)", node_mode)]

    for label, planet_id in grahas_to_calc:
        p_lon, p_speed = _calc_planet_lon_speed(jd_ut, planet_id)
        rasi_idx, rasi, deg_in_rasi = get_rasi_from_longitude(p_lon)
        nak_name, pada, nak_lord = get_nakshatra_details(p_lon)
        d9_rasi = get_navamsha_rasi(p_lon)
        d3_rasi, d3_part = get_drekkana_rasi(p_lon)
        d1_house = ((rasi_idx - lagna_rasi_idx) % 12) + 1
        chalit_house = _get_chalit_house(p_lon, sandhis)
        chalit_rasi = RASIS[(lagna_rasi_idx + chalit_house - 1) % 12]
        chalit_label = (
            f"{chalit_house} (Shifted)" if chalit_house != d1_house else str(chalit_house)
        )

        if planet_id in (swe.MEAN_NODE, swe.TRUE_NODE):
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
            "house": d1_house,
            "chalit_house": chalit_house,
            "d9_rasi": d9_rasi,
            "d3_rasi": d3_rasi,
        }

        d1_placements.setdefault(rasi, []).append((label, is_retro))
        d9_placements.setdefault(d9_rasi, []).append((label, is_retro))
        d3_placements.setdefault(d3_rasi, []).append((label, is_retro))
        chalit_placements.setdefault(chalit_rasi, []).append((label, is_retro))
        d1_degrees[label] = format_dm(deg_in_rasi)

        graha_rows.append(
            {
                "Graha": label,
                "Rashi (D-1)": f"{rasi} ({RASI_ENGLISH[rasi]})",
                "Rashi Lord": RASI_LORDS[rasi],
                "Degree": format_dms(deg_in_rasi),
                "Nakshatra": nak_name,
                "Pada": pada,
                "Nak Lord": nak_lord,
                "House": str(d1_house),
                "Chalit House": chalit_label,
                "Navamsha (D-9)": d9_rasi,
                "Drekkana (D-3)": f"{d3_rasi} (P{d3_part})",
                "Motion": motion,
            }
        )

    # Ketu is 180 degrees opposite Rahu
    rahu_lon = graha_map["Rahu (North Node)"]["lon"]
    ketu_lon = (rahu_lon + 180.0) % 360.0
    ketu_rasi_idx, ketu_rasi, ketu_deg = get_rasi_from_longitude(ketu_lon)
    ketu_nak, ketu_pada, ketu_nak_lord = get_nakshatra_details(ketu_lon)
    ketu_d9 = get_navamsha_rasi(ketu_lon)
    ketu_d3, ketu_d3_part = get_drekkana_rasi(ketu_lon)
    ketu_d1_house = ((ketu_rasi_idx - lagna_rasi_idx) % 12) + 1
    ketu_chalit_house = _get_chalit_house(ketu_lon, sandhis)
    ketu_chalit_rasi = RASIS[(lagna_rasi_idx + ketu_chalit_house - 1) % 12]
    ketu_chalit_label = (
        f"{ketu_chalit_house} (Shifted)"
        if ketu_chalit_house != ketu_d1_house
        else str(ketu_chalit_house)
    )

    graha_map["Ketu (South Node)"] = {
        "lon": ketu_lon,
        "rasi": ketu_rasi,
        "deg": ketu_deg,
        "motion": "Retrograde (Node)",
        "is_retro": True,
        "nakshatra": ketu_nak,
        "pada": ketu_pada,
        "house": ketu_d1_house,
        "chalit_house": ketu_chalit_house,
        "d9_rasi": ketu_d9,
        "d3_rasi": ketu_d3,
    }
    d1_placements.setdefault(ketu_rasi, []).append(("Ketu (South Node)", True))
    d9_placements.setdefault(ketu_d9, []).append(("Ketu (South Node)", True))
    d3_placements.setdefault(ketu_d3, []).append(("Ketu (South Node)", True))
    chalit_placements.setdefault(ketu_chalit_rasi, []).append(("Ketu (South Node)", True))
    d1_degrees["Ketu (South Node)"] = format_dm(ketu_deg)

    graha_rows.append(
        {
            "Graha": "Ketu (South Node)",
            "Rashi (D-1)": f"{ketu_rasi} ({RASI_ENGLISH[ketu_rasi]})",
            "Rashi Lord": RASI_LORDS[ketu_rasi],
            "Degree": format_dms(ketu_deg),
            "Nakshatra": ketu_nak,
            "Pada": ketu_pada,
            "Nak Lord": ketu_nak_lord,
            "House": str(ketu_d1_house),
            "Chalit House": ketu_chalit_label,
            "Navamsha (D-9)": ketu_d9,
            "Drekkana (D-3)": f"{ketu_d3} (P{ketu_d3_part})",
            "Motion": "Retrograde (Node)",
        }
    )

    lagna_info = {"rasi": lagna_rasi, "d9_rasi": lagna_d9}
    planet_status, status_lists = compute_planet_status(graha_map, lagna_info)
    for row in graha_rows:
        st_row = planet_status.get(row["Graha"])
        row["Dignity"] = (st_row["dignity"] or "—") if st_row else "—"
        if st_row:
            tags = []
            if st_row["combust"]:
                tags.append("Combust")
            if st_row["vargottama"]:
                tags.append("Vargottama")
            row["Status"] = ", ".join(tags) or "—"
        else:
            row["Status"] = "Vargottama" if lagna_rasi == lagna_d9 else "—"

    yogas = detect_yogas(graha_map, lagna_rasi, planet_status)

    body_lons = {"Lagna (Ascendant)": lagna_lon, **{k: v["lon"] for k, v in graha_map.items()}}
    retro_flags = {k: v["is_retro"] for k, v in graha_map.items()}
    varga_charts, varga_by_body = compute_shodashavarga(body_lons, retro_flags)
    varga_table = pd.DataFrame(
        [{"Graha": label, **codes} for label, codes in varga_by_body.items()]
    )
    # Shodashavarga Bhav table: house of each body counted from that varga's Lagna
    varga_house_rows = []
    for label, codes in varga_by_body.items():
        row = {"Graha": label}
        for code, rasi in codes.items():
            v_lagna = varga_charts[code]["lagna_rasi"]
            row[code] = ((RASIS.index(rasi) - RASIS.index(v_lagna)) % 12) + 1
        varga_house_rows.append(row)
    varga_house_table = pd.DataFrame(varga_house_rows)

    # Bhava Madhya / Chalit table (Sripati)
    bhava_rows = []
    for i in range(12):
        occupants = [
            GRAHA_SHORT.get(k, k) for k, v in graha_map.items() if v["chalit_house"] == i + 1
        ]
        bhava_rows.append(
            {
                "Bhava": i + 1,
                "Bh. Sign": get_rasi_from_longitude(sandhis[i])[1],
                "Bh. Begin": format_dms(get_rasi_from_longitude(sandhis[i])[2]),
                "Sign": get_rasi_from_longitude(bhava_madhya[i])[1],
                "Mid Bhava": format_dms(get_rasi_from_longitude(bhava_madhya[i])[2]),
                "Planets (Chalit)": ", ".join(occupants) or "—",
            }
        )
    bhava_table = pd.DataFrame(bhava_rows)
    bhava_aspects = bhava_aspect_table(bhava_madhya, {k: v["lon"] for k, v in graha_map.items()})

    # Last sunrise before birth: the Hora Lagna starts from the Sun's place at that moment
    rise_jd = _prev_event(jd_ut, lat, lon, swe.CALC_RISE)
    sunrise = (_calc_planet_lon_speed(rise_jd, swe.SUN)[0], (jd_ut - rise_jd) * 24.0) if rise_jd else None

    panchang = compute_panchang(
        jd_ut=jd_ut,
        sun_lon=graha_map["Surya (Sun)"]["lon"],
        moon_lon=graha_map["Chandra (Moon)"]["lon"],
        lat=lat,
        lon=lon,
        local_dt=local_dt,
    )

    # Outer planets: in the degree grid, and as extra rows in the planet table
    outer_planets = {}
    for label, pid in (("Uranus", swe.URANUS), ("Neptune", swe.NEPTUNE), ("Pluto", swe.PLUTO)):
        o_lon, o_speed = _calc_planet_lon_speed(jd_ut, pid)
        o_idx, o_rasi, o_deg = get_rasi_from_longitude(o_lon)
        outer_planets[label] = {"rasi": o_rasi, "deg": o_deg, "is_retro": o_speed < 0, "lon": o_lon}
        o_nak, o_pada, o_nak_lord = get_nakshatra_details(o_lon)
        o_d1 = ((o_idx - lagna_rasi_idx) % 12) + 1
        o_chalit = _get_chalit_house(o_lon, sandhis)
        o_d3, o_d3_part = get_drekkana_rasi(o_lon)
        graha_rows.append(
            {
                "Graha": label,
                "Rashi (D-1)": f"{o_rasi} ({RASI_ENGLISH[o_rasi]})",
                "Rashi Lord": RASI_LORDS[o_rasi],
                "Degree": format_dms(o_deg),
                "Nakshatra": o_nak,
                "Pada": o_pada,
                "Nak Lord": o_nak_lord,
                "House": str(o_d1),
                "Chalit House": f"{o_chalit} (Shifted)" if o_chalit != o_d1 else str(o_chalit),
                "Navamsha (D-9)": get_navamsha_rasi(o_lon),
                "Drekkana (D-3)": f"{o_d3} (P{o_d3_part})",
                "Motion": "Retrograde (R)" if o_speed < 0 else "Direct",
                "Dignity": "—",
                "Status": "—",
            }
        )

    # KP sub lord and sub-sub lord next to the nakshatra lord, for every body
    all_lons = {**body_lons, **{k: v["lon"] for k, v in outer_planets.items()}}
    for i, row in enumerate(graha_rows):
        lon_i = all_lons.get(row["Graha"])
        if lon_i is None:
            continue
        kp = kp_lords(lon_i)
        new_row = {}
        for key, value in row.items():
            new_row[key] = value
            if key == "Nak Lord":
                new_row["Sub Lord"] = kp["Sub Lord"]
                new_row["Sub-Sub Lord"] = kp["Sub-Sub Lord"]
        graha_rows[i] = new_row

    moon_lon = graha_map["Chandra (Moon)"]["lon"]
    dasha_lord, dasha_rem_pct, dasha_rows = compute_vimshottari_overview(moon_lon)

    return {
        "local_dt": local_dt,
        "utc_dt": utc_dt,
        "utc_offset_str": utc_offset_str,
        "ayanamsa_deg": ayanamsa_deg,
        "jd_ut": jd_ut,
        "lagna": {
            "lon": lagna_lon,
            "rasi": lagna_rasi,
            "deg": lagna_deg,
            "nakshatra": lagna_nak,
            "pada": lagna_pada,
            "d9_rasi": lagna_d9,
            "d3_rasi": lagna_d3,
        },
        "grahas": graha_map,
        "table": pd.DataFrame(graha_rows),
        "planet_status": planet_status,
        "outer_planets": outer_planets,
        "status_lists": status_lists,
        "yogas": yogas,
        "varga_charts": varga_charts,
        "varga_table": varga_table,
        "varga_house_table": varga_house_table,
        "bhava_table": bhava_table,
        "bhava_aspects": bhava_aspects,
        "special_lagnas": special_lagnas(lagna_lon, moon_lon, sunrise),
        "bhava_madhya": bhava_madhya,
        "dst_hours": dst_hours,
        "dst_note": dst_note,
        "panchang": panchang,
        "d1_placements": d1_placements,
        "d1_degrees": d1_degrees,
        "chalit_placements": chalit_placements,
        "d9_placements": d9_placements,
        "d3_placements": d3_placements,
        "dasha": {
            "birth_lord": dasha_lord,
            "remaining_pct": dasha_rem_pct,
            "table": pd.DataFrame(dasha_rows),
        },
    }
