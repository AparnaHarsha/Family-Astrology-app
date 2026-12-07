"""Streamlit UI for Family Vedic Astrology Engine (South Indian Horoscope)."""

import calendar
import datetime
import streamlit as st

from vedic_engine.ephemeris import calculate_vedic_chart, format_dms
from vedic_engine.location import lookup_location_details
from vedic_engine.south_indian_chart import build_south_indian_html

MIN_YEAR = 1800
MAX_YEAR = 2100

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

st.set_page_config(
    page_title="Family Vedic Astrology Engine",
    page_icon="🕉️",
    layout="wide",
)


def build_safe_date(year: int, month: int, day: int) -> datetime.date:
    clamped_year = max(MIN_YEAR, min(MAX_YEAR, int(year)))
    clamped_month = max(1, min(12, int(month)))
    max_day = calendar.monthrange(clamped_year, clamped_month)[1]
    clamped_day = max(1, min(max_day, int(day)))
    return datetime.date(clamped_year, clamped_month, clamped_day)


@st.cache_data(show_spinner=False)
def cached_location(city_query: str):
    return lookup_location_details(city_query)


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
st.caption("South Indian Kundli • Sidereal Lahiri Ayanamsa • Modular Vedic Engine")

st.markdown("**Quick Year Jump**")
j1, j2, j3, j4 = st.columns(4)
j1.button("-100 yrs", on_click=shift_years, args=(-100,), use_container_width=True)
j2.button("-50 yrs", on_click=shift_years, args=(-50,), use_container_width=True)
j3.button("-10 yrs", on_click=shift_years, args=(-10,), use_container_width=True)
j4.button("+10 yrs", on_click=shift_years, args=(10,), use_container_width=True)

with st.form("birth_details_form"):
    name = st.text_input("Family Member Name", placeholder="e.g., Family Member")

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
    submitted = st.form_submit_button("Generate South Indian Horoscope", use_container_width=True)

if submitted:
    if not birth_city.strip():
        st.warning("Please enter a city and country of birth.")
        st.stop()

    display_name = name.strip() or "Family Member"

    try:
        loc = cached_location(birth_city)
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
        st.subheader(f"🔮 South Indian Horoscope — {display_name}")
        st.caption(
            f"DOB: {birth_date.isoformat()} • {loc['address']} • "
            f"Lat {loc['lat']:.4f}, Lon {loc['lon']:.4f} • "
            f"TZ: {loc['timezone']} • UTC: {chart['utc_dt'].strftime('%Y-%m-%d %H:%M')}"
        )

        lagna = chart["lagna"]
        sun = chart["grahas"]["Surya (Sun)"]
        moon = chart["grahas"]["Chandra (Moon)"]

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("🌅 Lagna", lagna["rasi"], format_dms(lagna["deg"]))
        m2.metric("🌞 Surya (Sun)", sun["rasi"], format_dms(sun["deg"]))
        m3.metric("🌙 Chandra (Moon)", moon["rasi"], format_dms(moon["deg"]))
        m4.metric("✨ Janma Nakshatra", f"{moon['nakshatra']} P{moon['pada']}")

        tab_charts, tab_grahas, tab_dasha = st.tabs(
            ["South Indian Charts", "Navagraha & Vargas", "Vimshottari Dasha"]
        )

        with tab_charts:
            c1, c2 = st.columns(2)
            with c1:
                st.markdown(
                    build_south_indian_html(
                        lagna_rasi=lagna["rasi"],
                        graha_placements=chart["d1_placements"],
                        chart_title="Rashi (D-1)",
                    ),
                    unsafe_allow_html=True,
                )
            with c2:
                st.markdown(
                    build_south_indian_html(
                        lagna_rasi=lagna["d9_rasi"],
                        graha_placements=chart["d9_placements"],
                        chart_title="Navamsha (D-9)",
                    ),
                    unsafe_allow_html=True,
                )

            st.markdown("#### Drekkana (D-3) Chart")
            st.markdown(
                build_south_indian_html(
                    lagna_rasi=lagna["d3_rasi"],
                    graha_placements=chart["d3_placements"],
                    chart_title="Drekkana (D-3)",
                ),
                unsafe_allow_html=True,
            )

        with tab_grahas:
            st.dataframe(chart["table"], use_container_width=True, hide_index=True)

        with tab_dasha:
            st.info(
                f"Birth Mahadasha Lord: **{chart['dasha']['birth_lord']}** "
                f"(~{chart['dasha']['remaining_pct']}% of current Nakshatra remaining at birth)"
            )
            st.dataframe(chart["dasha"]["table"], use_container_width=True, hide_index=True)

    except Exception as exc:
        st.error(f"An error occurred while generating the horoscope: {exc}")
