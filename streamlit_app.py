import datetime
import pytz
import streamlit as st
import swisseph as swe
from geopy.geocoders import Nominatim
from timezonefinder import TimezoneFinder

# Configure Swiss Ephemeris to use Vedic Sidereal mode (Lahiri Ayanamsa)
swe.set_sid_mode(swe.SIDM_LAHIRI)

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

TF = TimezoneFinder()


def get_rasi_details(total_degrees):
    deg = total_degrees[0] if isinstance(total_degrees, (list, tuple)) else total_degrees
    deg = float(deg) % 360.0
    rasi_index = max(0, min(11, int(deg // 30)))
    exact_degree = deg % 30.0
    return RASIS[rasi_index], exact_degree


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


def calculate_vedic_positions(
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
    julian_day_utc = swe.julday(utc_dt.year, utc_dt.month, utc_dt.day, decimal_hour)

    sun_data, _ = swe.calc_ut(julian_day_utc, swe.SUN, swe.SEFLG_SIDEREAL)
    moon_data, _ = swe.calc_ut(julian_day_utc, swe.MOON, swe.SEFLG_SIDEREAL)
    _, ascmc = swe.houses_ex(julian_day_utc, lat, lon, b"P", flags=swe.SEFLG_SIDEREAL)

    return {
        "utc_dt": utc_dt,
        "julian_day_utc": julian_day_utc,
        "lagna": get_rasi_details(ascmc),
        "sun": get_rasi_details(sun_data),
        "moon": get_rasi_details(moon_data),
    }


st.title("🕉️ Family Vedic Astrology Engine")
st.caption("Sidereal Lahiri calculations • Standard 1900–2100 calendar")

with st.form("birth_details_form"):
    name = st.text_input("Family Member Name", placeholder="e.g., Harsha")
    col1, col2 = st.columns(2)
    with col1:
        birth_date = st.date_input(
            "Date of Birth",
            value=datetime.date(1990, 1, 1),
            min_value=datetime.date(1900, 1, 1),
            max_value=datetime.date(2100, 12, 31),
        )
    with col2:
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

        results = calculate_vedic_positions(
            birth_date=birth_date,
            birth_time=birth_time,
            lat=loc["lat"],
            lon=loc["lon"],
            tz_name=loc["timezone"],
        )

        st.divider()
        st.subheader(f"🔮 Vedic Results for {display_name}")
        st.caption(
            f"{loc['address']} • Lat {loc['lat']:.4f}, Lon {loc['lon']:.4f} • "
            f"TZ: {loc['timezone']} • UTC: {results['utc_dt'].strftime('%Y-%m-%d %H:%M')}"
        )

        lagna_rasi, lagna_deg = results["lagna"]
        sun_rasi, sun_deg = results["sun"]
        moon_rasi, moon_deg = results["moon"]

        m1, m2, m3 = st.columns(3)
        m1.metric("🌅 Lagna (Ascendant)", lagna_rasi, f"{lagna_deg:.2f}°")
        m2.metric("🌞 Vedic Sun", sun_rasi, f"{sun_deg:.2f}°")
        m3.metric("🌙 Vedic Moon", moon_rasi, f"{moon_deg:.2f}°")

    except Exception as exc:
        st.error(f"An error occurred while generating the chart: {exc}")
