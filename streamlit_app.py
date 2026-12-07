import calendar
import datetime
import pandas as pd
import pytz
import streamlit as st
import swisseph as swe
from geopy.geocoders import Nominatim
from timezonefinder import TimezoneFinder

# Configure Swiss Ephemeris to use Vedic Sidereal mode (Lahiri Ayanamsa)
swe.set_sid_mode(swe.SIDM_LAHIRI)
SIDEREAL_FLAGS = swe.FLG_SIDEREAL | swe.FLG_SPEED

MIN_YEAR = 1800
MAX_YEAR = 2100

st.set_page_config(
    page_title="Family Vedic Astrology Engine",
    page_icon="🕉️",
    layout="centered",
)

RASIS = [
    "Mesha (Aries)",
    "Vrishabha (Taurus)",
    "Mithuna (Gemini)",
    "Karka (Cancer)",
    "Simha (Leo)",
    "Kanya (Virgo)",
    "Tula (Libra)",
    "Vrischika (Scorpio)",
    "Dhanu (Sagittarius)",
    "Makara (Capricorn)",
    "Kumbha (Aquarius)",
    "Meena (Pisces)",
]

MONTH_NAMES = {
    1: "January",
    2: "February",
    3: "March",
    4: "April",
    5: "May",
    6: "June",
    7: "July",
    8: "August",
    9: "September",
    10: "October",
    11: "November",
    12: "December",
}

GRAHAS = [
    ("Surya (Sun)", swe.SUN),
    ("Chandra (Moon)", swe.MOON),
    ("Mangala (Mars)", swe.MARS),
    ("Budha (Mercury)", swe.MERCURY),
    ("Guru (Jupiter)", swe.JUPITER),
    ("Shukra (Venus)", swe.VENUS),
    ("Shani (Saturn)", swe.SATURN),
    ("Rahu (North Node)", swe.MEAN_NODE),
]

TF = TimezoneFinder()


def build_safe_date(year: int, month: int, day: int) -> datetime.date:
    clamped_year = max(MIN_YEAR, min(MAX_YEAR, int(year)))
    clamped_month = max(1, min(12, int(month)))
    max_day = calendar.monthrange(clamped_year, clamped_month)[1]
    clamped_day = max(1, min(max_day, int(day)))
    return datetime.date(clamped_year, clamped_month, clamped_day)


def degrees_to_rasi(total_degrees: float):
    deg = float(total_degrees) % 360.0
    rasi_index = max(0, min(11, int(deg // 30)))
    exact_deg = deg % 30.0
    return RASIS[rasi_index], exact_deg


def format_dms(deg_in_rasi: float) -> str:
    d = int(deg_in_rasi)
    rem_minutes = (deg_in_rasi - d) * 60.0
    m = int(rem_minutes)
    s = (rem_minutes - m) * 60.0
    return f"{d:02d}°{m:02d}'{s:04.1f}\""


@st.cache_data(show_spinner=False)
def resolve_location(city_query: str):
    geolocator = Nominatim(user_agent="family_astrology_app_2026", timeout=10)
    location = geolocator.geocode(city_query.strip())
    if not location:
        return None
    tz_name = TF.timezone_at(lng=location.longitude, lat=location.latitude)
    return {
        "address": location.address,
        "lat": float(location.latitude),
        "lon": float(location.longitude),
        "timezone": tz_name,
    }


def calc_planet_sidereal(jd_ut: float, planet_id: int):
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
    lagna_deg_total = float(ascmc[0]) % 360.0
    lagna_rasi, lagna_deg = degrees_to_rasi(lagna_deg_total)

    graha_rows = []
    graha_map = {}

    for label, planet_id in GRAHAS:
        lon_deg, speed_deg = calc_planet_sidereal(jd_ut, planet_id)
        rasi, deg_in_rasi = degrees_to_rasi(lon_deg)

        if planet_id == swe.MEAN_NODE:
            motion = "Retrograde (Node)"
        elif planet_id in (swe.SUN, swe.MOON):
            motion = "Direct"
        else:
            motion = "Retrograde (R)" if speed_deg < 0 else "Direct"

        graha_map[label] = (rasi, deg_in_rasi, motion)
        graha_rows.append(
            {
                "Graha": label,
                "Rashi": rasi,
                "Degree": format_dms(deg_in_rasi),
                "Motion": motion,
            }
        )

    # Ketu is always 180 degrees opposite Rahu
    rahu_lon, _ = calc_planet_sidereal(jd_ut, swe.MEAN_NODE)
    ketu_lon = (rahu_lon + 180.0) % 360.0
    ketu_rasi, ketu_deg_in_rasi = degrees_to_rasi(ketu_lon)
    graha_map["Ketu (South Node)"] = (ketu_rasi, ketu_deg_in_rasi, "Retrograde (Node)")
    graha_rows.append(
        {
            "Graha": "Ketu (South Node)",
            "Rashi": ketu_rasi,
            "Degree": format_dms(ketu_deg_in_rasi),
            "Motion": "Retrograde (Node)",
        }
    )

    return {
        "utc_dt": utc_dt,
        "jd_ut": jd_ut,
        "lagna": (lagna_rasi, lagna_deg),
        "grahas": graha_map,
        "table": pd.DataFrame(graha_rows),
    }


if "birth_year" not in st.session_state:
    st.session_state.birth_year = 1990
if "birth_month" not in st.session_state:
    st.session_state.birth_month = 1
if "birth_day" not in st.session_state:
    st.session_state.birth_day = 1


def shift_years(delta: int):
    st.session_state.birth_year = max(
        MIN_YEAR, min(MAX_YEAR, st.session_state.birth_year + delta)
    )


st.title("🕉️ Family Vedic Astrology Engine")
st.caption("Sidereal Lahiri calculations • Type any year (1800–2100) • Lagna & 9 Grahas")

st.markdown("**Quick Year Jump**")
j1, j2, j3, j4 = st.columns(4)
j1.button("-100 yrs", on_click=shift_years, args=(-100,), use_container_width=True)
j2.button("-50 yrs", on_click=shift_years, args=(-50,), use_container_width=True)
j3.button("-10 yrs", on_click=shift_years, args=(-10,), use_container_width=True)
j4.button("+10 yrs", on_click=shift_years, args=(10,), use_container_width=True)

with st.form("birth_details_form"):
    name = st.text_input("Family Member Name", placeholder="e.g., Harsha")

    st.markdown("**Date of Birth (Type Year & Day directly)**")
    d_col1, d_col2, d_col3 = st.columns([1.2, 1.4, 1])
    with d_col1:
        year_val = st.number_input(
            "Year",
            min_value=MIN_YEAR,
            max_value=MAX_YEAR,
            step=1,
            key="birth_year",
        )
    with d_col2:
        month_val = st.selectbox(
            "Month",
            options=list(MONTH_NAMES.keys()),
            format_func=lambda m: f"{m:02d} - {MONTH_NAMES[m]}",
            key="birth_month",
        )
    with d_col3:
        day_val = st.number_input(
            "Day",
            min_value=1,
            max_value=31,
            step=1,
            key="birth_day",
        )

    birth_date = build_safe_date(year_val, month_val, day_val)
    birth_time = st.time_input("Exact Time of Birth", value=datetime.time(12, 0))
    birth_city = st.text_input(
        "City & Country of Birth",
        placeholder="e.g., Bengaluru, India",
    )
    submitted = st.form_submit_button("Generate Full Vedic Chart", use_container_width=True)

if submitted:
    if not birth_city.strip():
        st.warning("Please enter a city and country of birth.")
        st.stop()

    display_name = name.strip() or "Family Member"

    try:
        loc = resolve_location(birth_city)
        if not loc:
            st.error("City not found. Please check the spelling and try again.")
            st.stop()

        if not loc["timezone"]:
            st.error("Could not determine a timezone for those coordinates.")
            st.stop()

        chart = calculate_vedic_chart(
            birth_date=birth_date,
            birth_time=birth_time,
            lat=loc["lat"],
            lon=loc["lon"],
            tz_name=loc["timezone"],
        )

        st.divider()
        st.subheader(f"🔮 Vedic Chart for {display_name}")
        st.caption(
            f"DOB: {birth_date.isoformat()} • {loc['address']} • "
            f"Lat {loc['lat']:.4f}, Lon {loc['lon']:.4f} • "
            f"TZ: {loc['timezone']} • UTC: {chart['utc_dt'].strftime('%Y-%m-%d %H:%M')}"
        )

        lagna_rasi, lagna_deg = chart["lagna"]
        sun_rasi, sun_deg, _ = chart["grahas"]["Surya (Sun)"]
        moon_rasi, moon_deg, _ = chart["grahas"]["Chandra (Moon)"]

        m1, m2, m3 = st.columns(3)
        m1.metric("🌅 Lagna", lagna_rasi, format_dms(lagna_deg))
        m2.metric("🌞 Surya (Sun)", sun_rasi, format_dms(sun_deg))
        m3.metric("🌙 Chandra (Moon)", moon_rasi, format_dms(moon_deg))

        st.markdown("### 🪐 Navagraha (9 Grahas) Positions")
        st.dataframe(chart["table"], use_container_width=True, hide_index=True)

    except Exception as exc:
        st.error(f"An error occurred while generating the chart: {exc}")
