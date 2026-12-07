"""Streamlit UI for Family Vedic Astrology Engine (South Indian Horoscope)."""

import calendar
import datetime
import streamlit as st

from vedic_engine.constants import AYANAMSA_OPTIONS, NODE_MODE_OPTIONS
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
    t_col1, t_col2 = st.columns([2, 1])
    with t_col1:
        birth_time_hm = st.time_input(
            "Exact Time of Birth (24h HH:MM)",
            value=datetime.time(12, 0),
            step=datetime.timedelta(minutes=1),
        )
    with t_col2:
        birth_second = st.number_input(
            "Seconds",
            min_value=0,
            max_value=59,
            value=0,
            step=1,
        )
    birth_time = datetime.time(birth_time_hm.hour, birth_time_hm.minute, int(birth_second))

    birth_city = st.text_input(
        "City & Country of Birth",
        placeholder="e.g., Bengaluru, India",
    )

    with st.expander("⚙️ AstroSage / Calculation Settings"):
        s_col1, s_col2 = st.columns(2)
        with s_col1:
            ayanamsa_label = st.selectbox(
                "Ayanamsa",
                options=list(AYANAMSA_OPTIONS.keys()),
                index=0,
            )
        with s_col2:
            node_label = st.selectbox(
                "Rahu / Ketu Node Mode",
                options=list(NODE_MODE_OPTIONS.keys()),
                index=0,
            )

        o_col1, o_col2 = st.columns(2)
        with o_col1:
            use_manual_tz = st.checkbox(
                "Override UTC Offset manually (e.g., for pre-1947 IST / DST)",
                value=False,
            )
            manual_utc_offset = st.number_input(
                "UTC Offset (hours, e.g., 5.5 for IST +05:30)",
                min_value=-12.0,
                max_value=14.0,
                value=5.5,
                step=0.25,
            )
        with o_col2:
            use_manual_coords = st.checkbox(
                "Override Latitude / Longitude manually",
                value=False,
            )
            c_lat, c_lon = st.columns(2)
            with c_lat:
                manual_lat = st.number_input("Latitude", value=12.9716, format="%.4f")
            with c_lon:
                manual_lon = st.number_input("Longitude", value=77.5946, format="%.4f")

    submitted = st.form_submit_button("Generate South Indian Horoscope", use_container_width=True)

if submitted:
    if not birth_city.strip() and not (use_manual_coords and use_manual_tz):
        st.warning("Please enter a city and country of birth.")
        st.stop()

    display_name = name.strip() or "Family Member"

    try:
        if birth_city.strip():
            loc = cached_location(birth_city)
            if not loc:
                st.error("City not found. Please check the spelling and try again.")
                st.stop()
            lat_val = float(manual_lat) if use_manual_coords else loc["lat"]
            lon_val = float(manual_lon) if use_manual_coords else loc["lon"]
            tz_name = loc["timezone"] or "UTC"
            loc_address = loc["address"]
        else:
            lat_val = float(manual_lat)
            lon_val = float(manual_lon)
            tz_name = "UTC"
            loc_address = "Custom Coordinates"

        if not use_manual_tz and not (birth_city.strip() and loc.get("timezone")):
            st.error("Could not determine a timezone for those coordinates.")
            st.stop()

        chart = calculate_vedic_chart(
            birth_date=birth_date,
            birth_time=birth_time,
            lat=lat_val,
            lon=lon_val,
            tz_name=tz_name,
            ayanamsa_mode=AYANAMSA_OPTIONS[ayanamsa_label],
            node_mode=NODE_MODE_OPTIONS[node_label],
            utc_offset_hours=float(manual_utc_offset) if use_manual_tz else None,
        )

        tz_display = f"Manual ({chart['utc_offset_str']})" if use_manual_tz else f"{tz_name} ({chart['utc_offset_str']})"

        st.divider()
        st.subheader(f"🔮 South Indian Horoscope — {display_name}")
        st.caption(
            f"DOB: {birth_date.isoformat()} • Time: {birth_time.strftime('%H:%M:%S')} "
            f"({birth_time.strftime('%I:%M:%S %p')}) • {loc_address} • "
            f"Lat {lat_val:.4f}, Lon {lon_val:.4f} • TZ: {tz_display} • "
            f"UTC: {chart['utc_dt'].strftime('%Y-%m-%d %H:%M:%S')} • "
            f"Ayanamsa: {format_dms(chart['ayanamsa_deg'])}"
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
                        graha_degrees=chart["d1_degrees"],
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

            c3, c4 = st.columns(2)
            with c3:
                st.markdown(
                    build_south_indian_html(
                        lagna_rasi=lagna["rasi"],
                        graha_placements=chart["chalit_placements"],
                        chart_title="Bhava Chalit (Sripati)",
                    ),
                    unsafe_allow_html=True,
                )
            with c4:
                st.markdown(
                    build_south_indian_html(
                        lagna_rasi=lagna["d3_rasi"],
                        graha_placements=chart["d3_placements"],
                        chart_title="Drekkana (D-3)",
                    ),
                    unsafe_allow_html=True,
                )

            st.caption(
                "Rashi (D-1) places planets strictly by 30° sign. "
                "Navamsha (D-9) places planets by 3°20' Nakshatra Pada. "
                "Bhava Chalit (Sripati) shows degree-based house shifts near sign boundaries."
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
