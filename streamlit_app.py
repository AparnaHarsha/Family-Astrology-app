"""Streamlit UI for Family Vedic Astrology Engine (South Indian Horoscope)."""

import calendar
import datetime
import json
import pathlib
import re
import sys

import pandas as pd
import pytz
import streamlit as st

# Streamlit Cloud reruns this script after a git push but can keep old copies of
# vedic_engine modules in memory, causing ImportErrors for newly added names.
# When any engine file changes on disk, drop the cached modules so they re-import.
_ENGINE_DIR = pathlib.Path(__file__).parent / "vedic_engine"
_engine_stamp = max(p.stat().st_mtime for p in _ENGINE_DIR.glob("*.py"))
if getattr(sys, "_vedic_engine_stamp", None) != _engine_stamp:
    for _mod in [m for m in sys.modules if m == "vedic_engine" or m.startswith("vedic_engine.")]:
        del sys.modules[_mod]
    sys._vedic_engine_stamp = _engine_stamp

import streamlit.components.v1 as components

from vedic_engine.app_style import APP_CSS, SWIPE_JS, hero_html
from vedic_engine.browser_store import (
    KEEP_DAYS, MAX_TRIES, browser_store, lock, make_payload, new_key, read_payload, stored_state, unlock, valid_pin,
)
from vedic_engine.i18n import LANGUAGES
from vedic_engine.i18n import rasi_label
from vedic_engine.i18n import t as tr_text
from vedic_engine.i18n_render import L, month_label, set_lang, t_fmt
from vedic_engine.constants import AYANAMSA_OPTIONS, NODE_MODE_OPTIONS, RASIS
from vedic_engine.ephemeris import calculate_vedic_chart, format_dms, usual_offset_if_different
from vedic_engine.location import (
    clean_address,
    format_coordinate,
    localized_address,
    lookup_location_details,
    parse_coordinate,
    timezone_for,
)
from vedic_engine.north_indian_chart import build_north_indian_html
from vedic_engine.south_indian_chart import (
    build_degree_grid_html,
    build_south_indian_html,
    build_status_legend_html,
)
from vedic_engine.drekkana import cards_html as drekkana_html
from vedic_engine.dasha import (
    YEAR_DAYS,
    compute_vimshottari_periods,
    fmt_date,
    periods_rows,
    running_path,
    span_text,
)
from vedic_engine.html_tables import (
    CHART_THEME_CYCLE,
    html_table,
    key_value_table,
    section_header_html,
    status_cards_html,
    strength_bars_html,
)
from vedic_engine.ashtakavarga import (
    PLANETS as AV_PLANETS,
    SHORT as AV_SHORT,
    bav_table,
    compute_ashtakavarga,
    points_placements,
    prastara_table,
    sav_by_house_table,
)
from vedic_engine.jaimini import compute_karakamsha, karaka_table
from vedic_engine.kakshya_pinda import kakshya_grid, kakshya_table, pinda_table, reduced_table, shodhya_pinda
from vedic_engine.friendship import friendship_tables
from vedic_engine.jyotirlinga import cards_html as jyotirlinga_html
from vedic_engine.kalsarpa import detail_items as sarpa_items, kala_sarpa, summary_text as sarpa_summary
from vedic_engine.kp import kp_table
from vedic_engine.lagnas import GROUPS, cards_html as lagna_cards_html, group_html, lagna_at, lagna_card, natal_lagnas
from vedic_engine.kundli_file import FILE_APP, add_to_pdf, file_name, read_kundli_file
from vedic_engine.pdf_report import Raw, age_text_en, build_pdf, complete_sections
from vedic_engine.mangal import detail_items as mangal_items, mangal_dosha, summary_text as mangal_summary
from vedic_engine.shadbala import (
    SHORT as SB_SHORT,
    bhava_bala_table,
    compute_bhava_bala,
    compute_shadbala,
    detail_table,
    ishta_kashta_table,
    summary_table,
)
from vedic_engine.ghatak import favourable_table, ghatak_table, numerology_table
from vedic_engine.prediction import (
    best_and_care_months,
    build_context as prediction_context,
    cards_html,
    dasha_chain,
    dasha_spans,
    event_text,
    month_name,
    period_label,
    predict_month,
    predict_year,
    predict_years,
    star_text,
    stars,
    summary_rows,
)
from vedic_engine.shani import KINDS as SHANI_KINDS, next_up as shani_next_up, period_rows as shani_rows
from vedic_engine.remedies import find_doshas, ishta_card, remedies_html, remedy_rows
from vedic_engine.shani import running_now as shani_running_now, shani_periods
from vedic_engine.shashtiamsha import devate_table, reference_table
from vedic_engine.transit import calculate_transits
from vedic_engine.vargas import SHODASHAVARGA, VARGA_SIGNIFICATION, varga_sign_index
from vedic_engine.yogas import CHECKED_YOGAS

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


def age_text(born: datetime.date, today: datetime.date) -> str:
    """Age today as 'Y Years M Months D Days' (translated through L)."""
    if born > today:
        return "—"
    y, m, d = today.year - born.year, today.month - born.month, today.day - born.day
    if d < 0:
        m -= 1
        prev_year, prev_month = (today.year, today.month - 1) if today.month > 1 else (today.year - 1, 12)
        d += calendar.monthrange(prev_year, prev_month)[1]
    if m < 0:
        y -= 1
        m += 12
    return f"{y} Years {m} Months {d} Days"


@st.cache_data(show_spinner=False)
def cached_location(city_query: str):
    return lookup_location_details(city_query)


@st.cache_data(show_spinner=False)
def cached_local_address(city_query: str, lang: str):
    try:
        return localized_address(city_query, lang)
    except Exception:
        return None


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


# Default location: Bangalore Rural, Karnataka (atlas coordinates 13N06, 77E13, IST).
DEFAULT_CITY = "Bangalore Rural, Karnataka, India"
DEFAULT_LAT = "13N06"
DEFAULT_LON = "77E13"

KUNDLI_FILE_VERSION = 1


def build_kundli(inp: dict) -> dict:
    """Compute a kundli from saved/entered inputs (also used when loading a kundli file)."""
    birth_date = datetime.date.fromisoformat(inp["birth_date"])
    birth_time = datetime.time.fromisoformat(inp["birth_time"])
    if inp.get("ayanamsa") not in AYANAMSA_OPTIONS:
        inp["ayanamsa"] = next(iter(AYANAMSA_OPTIONS))
    if inp.get("node_mode") not in NODE_MODE_OPTIONS:
        inp["node_mode"] = next(iter(NODE_MODE_OPTIONS))
    lat_val, lon_val = float(inp["lat"]), float(inp["lon"])
    use_manual_tz = bool(inp.get("use_manual_tz"))

    chart = calculate_vedic_chart(
        birth_date=birth_date,
        birth_time=birth_time,
        lat=lat_val,
        lon=lon_val,
        tz_name=inp.get("tz_name") or "UTC",
        ayanamsa_mode=AYANAMSA_OPTIONS[inp["ayanamsa"]],
        node_mode=NODE_MODE_OPTIONS[inp["node_mode"]],
        utc_offset_hours=float(inp["utc_offset_hours"]) if use_manual_tz else None,
        dst=inp.get("dst", "auto"),
    )
    chart["tz_usual"] = (
        usual_offset_if_different(chart["local_dt"], inp.get("tz_name") or timezone_for(lat_val, lon_val))
        if use_manual_tz else ""
    )
    tz_display = (
        f"Manual ({chart['utc_offset_str']})"
        if use_manual_tz
        else f"{inp.get('tz_name') or 'UTC'} ({chart['utc_offset_str']})"
    )
    source = inp.get("coords_source", "manual")
    source_note = " [manual]" if source == "manual" else " [from map lookup — approximate; use manual coordinates for exact values]"
    return {
        "chart": chart,
        "display_name": inp.get("name") or "Family Member",
        "caption": (
            f"DOB: {birth_date.isoformat()} • Time: {birth_time.strftime('%H:%M:%S')} "
            f"({birth_time.strftime('%I:%M:%S %p')}) • {clean_address(inp.get('address', ''))} • "
            f"Lat/Lon {format_coordinate(lat_val, True)}, {format_coordinate(lon_val, False)} "
            f"({lat_val:.4f}, {lon_val:.4f}){source_note} • TZ: {tz_display} • "
            f"UTC: {chart['utc_dt'].strftime('%Y-%m-%d %H:%M:%S')} • "
            f"Ayanamsa: {format_dms(chart['ayanamsa_deg'])}"
        ),
        "ayanamsa_mode": AYANAMSA_OPTIONS[inp["ayanamsa"]],
        "node_mode": NODE_MODE_OPTIONS[inp["node_mode"]],
        "inputs": inp,
    }


def kundli_file_bytes(kundli: dict) -> bytes:
    chart = kundli["chart"]
    snapshot = {"Lagna (Ascendant)": f"{chart['lagna']['rasi']} {format_dms(chart['lagna']['deg'])}"}
    snapshot.update({k: f"{g['rasi']} {format_dms(g['deg'])}" for k, g in chart["grahas"].items()})
    payload = {
        "app": FILE_APP,
        "version": KUNDLI_FILE_VERSION,
        "saved_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "inputs": kundli["inputs"],
        "positions_snapshot": snapshot,
    }
    return json.dumps(payload, indent=2, ensure_ascii=False).encode("utf-8")


# Starting values of the birth-details boxes, so a restored or loaded kundli can fill them.
# The widgets repeat the same values: when a page load is interrupted by a quick rerun, the browser
# shows the widget's own value, which would otherwise be year 1800, no city and the current time.
for _k, _v in (("f_time", datetime.time(12, 0)), ("f_seconds", 0), ("f_city", DEFAULT_CITY),
               ("f_utc_offset", 5.5), ("f_manual_coords", True)):
    st.session_state.setdefault(_k, _v)


def fill_form(inp: dict) -> None:
    """Put a kundli's birth details back into the boxes, so changing them starts from there."""
    ss = st.session_state
    utc_offset = float(inp.get("utc_offset_hours") or 0) if inp.get("use_manual_tz") else 5.5
    d = datetime.date.fromisoformat(inp["birth_date"])
    tm = datetime.time.fromisoformat(inp["birth_time"])
    name = inp.get("name") or ""
    ss.f_name = "" if name == "Family Member" else name
    ss.f_gender = inp.get("gender") or None
    ss.birth_year, ss.birth_month, ss.birth_day = d.year, d.month, d.day
    ss.f_time, ss.f_seconds = tm.replace(second=0), tm.second
    ss.f_city = inp.get("city_query") or inp.get("address") or ""
    ss.f_pincode = inp.get("pincode") or ""
    lat_txt = format_coordinate(float(inp["lat"]), True)
    lon_txt = format_coordinate(float(inp["lon"]), False)
    ss.f_lat, ss.f_lon = lat_txt, lon_txt
    ss.coords_city, ss.coords_lat, ss.coords_lon = ss.f_city, lat_txt, lon_txt
    ss.f_manual_coords = inp.get("coords_source", "manual") == "manual"
    if inp.get("ayanamsa") in AYANAMSA_OPTIONS:
        ss.f_ayanamsa = inp["ayanamsa"]
    if inp.get("node_mode") in NODE_MODE_OPTIONS:
        ss.f_node = inp["node_mode"]
    if inp.get("dst") in ("auto", "yes", "no"):
        ss.f_dst = inp["dst"]
    ss.f_manual_tz = bool(inp.get("use_manual_tz"))
    ss.f_utc_offset = utc_offset


# Keep the last kundli on this device, locked with the person's PIN (see browser_store.py).
# Nothing opens without the PIN; an old copy that is not PIN-locked is removed.
_ss = st.session_state
_today = datetime.date.today()
_save = None
if _ss.get("kundli") and _ss.get("store_key"):
    _plain = make_payload(_ss.kundli["inputs"], _ss.get("ui_language"), _ss.get("chart_style"), _today)
    if _plain != _ss.get("store_plain"):
        _key, _salt = _ss.store_key
        _ss.store_plain = _plain
        _ss.store_blob = lock(_plain, _key, _salt, _today)
    _save = _ss.store_blob
_stored = browser_store(save=_save, clear=_ss.get("store_clear"))
if _stored is not None and "stored_at_open" not in _ss:
    _ss.stored_at_open = _stored
    if stored_state(_stored, _today) == "remove":
        _ss.store_clear = "old-" + datetime.datetime.now().isoformat()
        _ss.stored_at_open = ""


def forget_saved() -> None:
    """Remove the kept copy from this device, and the chart on screen."""
    ss = st.session_state
    ss.store_clear = datetime.datetime.now().isoformat()
    ss.stored_at_open = ""
    for k in ("kundli", "restored_on", "store_key", "store_plain", "store_blob"):
        ss.pop(k, None)


def leave_kept_copy() -> None:
    """Stop updating the copy kept on this device. It stays as it is, and its PIN opens it again."""
    ss = st.session_state
    if ss.get("store_key") and ss.get("store_blob"):
        ss.stored_at_open = ss.store_blob
    for k in ("store_key", "store_plain", "store_blob"):
        ss.pop(k, None)


def open_uploaded() -> None:
    """Open the chosen kundli file at once (runs before the page redraws)."""
    ss = st.session_state
    n = ss.get("upload_n", 0)
    uploaded = ss.get(f"kundli_upload_{n}")
    if uploaded is None:
        return
    ss.upload_n = n + 1  # a fresh, empty upload box next time
    try:
        data = read_kundli_file(uploaded.getvalue())
        opened = build_kundli(dict(data["inputs"])) if data else None
        if opened:
            fill_form(data["inputs"])
    except Exception:
        opened = None
    if not opened:
        ss.pin_msg = ("error", "not_ours", {})
        return
    # Only now replace the kundli on screen; the file must not overwrite the PIN-kept copy
    leave_kept_copy()
    ss.kundli = opened
    ss.gen_count = ss.get("gen_count", 0) + 1


def start_new_kundli() -> None:
    """Close the kundli on screen and empty the birth-details boxes for the next person."""
    ss = st.session_state
    leave_kept_copy()
    for k in ("kundli", "restored_on", "pdf_cache", "coords_msg", "coords_error",
              "birth_year", "birth_month", "birth_day", "f_time", "f_seconds", "f_city", "f_lat", "f_lon",
              "coords_city", "coords_lat", "coords_lon", "f_manual_coords", "f_manual_tz", "f_utc_offset", "f_dst"):
        ss.pop(k, None)
    ss.f_name = ss.f_pincode = ""
    ss.f_gender = None
    ss.pin_msg = ("success", "new_ready", {})


def unlock_saved() -> None:
    """Open the kept kundli with the PIN. Too many wrong tries remove it."""
    ss = st.session_state
    pin = ss.get("unlock_pin", "")
    ss.unlock_pin = ""
    res = unlock(ss.get("stored_at_open", ""), pin) if valid_pin(pin) else None
    data = read_payload(res[0]) if res else None
    if not data:
        ss.unlock_tries = ss.get("unlock_tries", 0) + 1
        left = MAX_TRIES - ss.unlock_tries
        if left <= 0:
            forget_saved()
            ss.unlock_tries = 0
            ss.pin_msg = ("error", "pin_wiped", {})
        else:
            ss.pin_msg = ("error", "pin_wrong", {"left": left})
        return
    ss.unlock_tries = 0
    try:
        ss.kundli = build_kundli(dict(data["inputs"]))
    except Exception:
        forget_saved()
        return
    fill_form(data["inputs"])
    if data.get("lang") in LANGUAGES:
        ss.ui_language = data["lang"]
    if data.get("style") in ("south", "north"):
        ss.chart_style = data["style"]
    ss.store_key = (res[1], res[2])
    ss.store_plain = None
    ss.restored_on = True
    ss.gen_count = ss.get("gen_count", 0) + 1


def keep_saved() -> None:
    """Start keeping the kundli on this device, locked with a newly chosen PIN."""
    ss = st.session_state
    p1, p2 = ss.get("keep_pin", ""), ss.get("keep_pin2", "")
    ss.keep_pin = ss.keep_pin2 = ""
    if not valid_pin(p1):
        ss.pin_msg = ("error", "pin_bad", {})
    elif p1 != p2:
        ss.pin_msg = ("error", "pin_mismatch", {})
    else:
        ss.store_key = new_key(p1)
        ss.store_plain = None
        ss.pin_msg = ("success", "kept_ok", {"days": KEEP_DAYS})


st.markdown(APP_CSS, unsafe_allow_html=True)

_lang_spacer, _style_col, _lang_col = st.columns([2, 1, 1], vertical_alignment="bottom")
with _lang_col:
    _lang_name = st.selectbox(
        "🌐 Language / ಭಾಷೆ / భాష / மொழி / भाषा",
        options=list(LANGUAGES.keys()),
        key="ui_language",
    )
LANG = LANGUAGES[_lang_name]
set_lang(LANG)
with _style_col:
    CHART_STYLE = st.selectbox(
        tr_text("chart_style", LANG),
        options=["south", "north"],
        format_func=lambda s: tr_text(f"style_{s}", LANG),
        key="chart_style",
    )
with _lang_spacer:
    if st.session_state.get("kundli"):
        with st.popover(tr_text("new_btn", LANG), use_container_width=True):
            st.caption(tr_text("new_note", LANG))
            st.button(tr_text("new_go", LANG), on_click=start_new_kundli, type="primary", key="new_kundli",
                      use_container_width=True)
    else:
        # Always at the top; with no kundli open there is nothing to save, so one tap clears the boxes
        st.button(tr_text("new_btn", LANG), on_click=start_new_kundli, key="new_kundli_empty",
                  use_container_width=True)


def T(key: str) -> str:
    return tr_text(key, LANG)


def place_text(inputs: dict) -> str:
    """Birth place without the postal code, in the chosen language when the map has it."""
    address = inputs.get("address") or inputs.get("city_query") or "—"
    if LANG != "en" and inputs.get("coords_source") == "map lookup" and inputs.get("city_query"):
        address = cached_local_address(inputs["city_query"], LANG) or address
    return clean_address(address) or "—"


def coord_text(value: float, is_lat: bool) -> str:
    """13N06 in English; 13°06′ with a local direction word in other languages."""
    text = format_coordinate(value, is_lat)
    if LANG == "en":
        return text
    m = re.fullmatch(r"(\d+)([NSEW])(\d+)", text)
    if not m:
        return text
    word = {"N": "North", "S": "South", "E": "East", "W": "West"}[m.group(2)]
    return f"{m.group(1)}°{m.group(3)}′ {L(word)}"


def cap(text: str) -> None:
    """Method notes: a caption in English, a collapsed note in other languages."""
    if LANG == "en":
        st.caption(text)
    else:
        with st.expander(T("method_notes")):
            st.caption(text)


st.markdown(
    hero_html(T("title"), T("subtitle_north" if CHART_STYLE == "north" else "subtitle")), unsafe_allow_html=True
)

has_kundli = bool(st.session_state.get("kundli"))

if st.session_state.get("pin_msg"):
    _kind, _msg_key, _kw = st.session_state.pop("pin_msg")
    getattr(st, _kind)(t_fmt(_msg_key, LANG, **_kw))

# A kundli kept on this device opens only with its PIN
if (not has_kundli and not st.session_state.get("store_key")
        and stored_state(st.session_state.get("stored_at_open"), _today) == "locked"):
    with st.form("unlock_form"):
        st.markdown(f"**{T('unlock_title')}**")
        st.text_input(T("pin_label"), type="password", max_chars=8, key="unlock_pin")
        _u1, _u2 = st.columns(2)
        _u1.form_submit_button("🔓 " + T("unlock_btn"), on_click=unlock_saved, type="primary",
                               use_container_width=True)
        _u2.form_submit_button("🗑️ " + T("forget_saved"), on_click=forget_saved, use_container_width=True)

# Small row: open a saved kundli / save the current one
o1, o2, _o3 = st.columns([1, 1, 2])
with o1:
    with st.popover(T("open_saved"), use_container_width=True):
        st.file_uploader(T("choose_file"), type=["pdf", "json"], on_change=open_uploaded,
                         key=f"kundli_upload_{st.session_state.get('upload_n', 0)}")
        st.caption(T("find_file"))
with o2:
    if has_kundli:
        _k = st.session_state.kundli
        st.download_button(
            T("save_short"),
            data=kundli_file_bytes(_k),
            file_name=file_name(_k["display_name"], _k["inputs"]["birth_date"], "Saved", "json"),
            mime="application/json",
            help=T("save_help"),
            use_container_width=True,
        )
with _o3:
    if has_kundli and st.session_state.get("store_key"):
        st.caption(T("kept_note"))
    elif has_kundli:
        with st.popover(T("keep_btn"), use_container_width=True):
            st.caption(T("keep_help"))
            with st.form("keep_form"):
                st.text_input(T("pin_label"), type="password", max_chars=8, key="keep_pin")
                st.text_input(T("pin_again"), type="password", max_chars=8, key="keep_pin2")
                st.form_submit_button("🔒 " + T("keep_go"), on_click=keep_saved, type="primary")

# Birth details: open until a chart is made, then folded away (click to change details)
# The invisible mark changes after each new chart, so the box always folds again.
_fold = "​" *(st.session_state.get("gen_count", 0) % 2)
details_box = st.expander(
    (T("edit_details") if has_kundli else T("enter_details")) + _fold, expanded=not has_kundli
)

if st.session_state.get("restored_on"):
    st.success(t_fmt("restored_msg", LANG, days=KEEP_DAYS))
    st.session_state.pop("restored_on")
if has_kundli and st.session_state.get("store_key"):
    details_box.button("🗑️ " + T("forget_saved"), on_click=forget_saved, help=T("forget_help"), key="forget_saved")
details_box.markdown(f"**{T('quick_jump')}**")
j1, j2, j3, j4 = details_box.columns(4)
j1.button(f"-100 {T('yrs')}", on_click=shift_years, args=(-100,), use_container_width=True, key="jump_m100")
j2.button(f"-50 {T('yrs')}", on_click=shift_years, args=(-50,), use_container_width=True, key="jump_m50")
j3.button(f"-10 {T('yrs')}", on_click=shift_years, args=(-10,), use_container_width=True, key="jump_m10")
j4.button(f"+10 {T('yrs')}", on_click=shift_years, args=(10,), use_container_width=True, key="jump_p10")

# Latitude / longitude follow the city: they are looked up again whenever the city changes,
# unless the person typed their own values.
for _k, _v in (("f_lat", DEFAULT_LAT), ("f_lon", DEFAULT_LON), ("coords_city", DEFAULT_CITY),
               ("coords_lat", DEFAULT_LAT), ("coords_lon", DEFAULT_LON)):
    if _k not in st.session_state:
        st.session_state[_k] = _v


def fill_coords_from_city(force: bool = False) -> None:
    """Form callback: put the city's latitude / longitude into the boxes (runs before the page redraws)."""
    ss = st.session_state
    ss.pop("coords_msg", None)
    ss.pop("coords_error", None)
    city = (ss.get("f_city") or "").strip()
    if not city:
        return
    typed_own = ss.f_lat != ss.coords_lat or ss.f_lon != ss.coords_lon
    if not force:
        if not ss.get("f_manual_coords", True) or city == ss.coords_city:
            return
        if typed_own:
            # The person entered their own coordinates: keep them, and link them to this city.
            ss.coords_city, ss.coords_lat, ss.coords_lon = city, ss.f_lat, ss.f_lon
            return
    try:
        loc = cached_location(city)
    except Exception:
        loc = None
    if not loc:
        ss.coords_error = t_fmt("coords_failed", LANG, city=city)
        return
    lat_txt = format_coordinate(loc["lat"], True)
    lon_txt = format_coordinate(loc["lon"], False)
    ss.f_lat, ss.f_lon = lat_txt, lon_txt
    ss.coords_city, ss.coords_lat, ss.coords_lon = city, lat_txt, lon_txt
    ss.coords_msg = t_fmt("coords_updated", LANG, city=city, lat=lat_txt, lon=lon_txt)


with details_box.form("birth_details_form"):
    name = st.text_input(T("name"), placeholder="e.g., Family Member", key="f_name")
    gender_val = st.selectbox(
        T("gender"), ["male", "female", "other"], index=None, placeholder=T("g_pick"),
        format_func=lambda g: T("g_" + g), key="f_gender",
    )

    st.markdown(f"**{T('dob')}**")
    d_col1, d_col2, d_col3 = st.columns([1.2, 1.4, 1])
    with d_col1:
        year_val = st.number_input(
            T("year"),
            min_value=MIN_YEAR,
            max_value=MAX_YEAR,
            step=1,
            value=1990,
            key="birth_year",
        )
    with d_col2:
        month_val = st.selectbox(
            T("month"),
            options=list(MONTH_NAMES.keys()),
            format_func=lambda m: f"{m:02d} - {MONTH_NAMES[m]}",
            key="birth_month",
        )
    with d_col3:
        day_val = st.number_input(
            T("day"),
            min_value=1,
            max_value=31,
            step=1,
            key="birth_day",
        )

    birth_date = build_safe_date(year_val, month_val, day_val)
    t_col1, t_col2 = st.columns([2, 1])
    with t_col1:
        birth_time_hm = st.time_input(
            T("time"),
            step=datetime.timedelta(minutes=1),
            value=datetime.time(12, 0),
            key="f_time",
        )
    with t_col2:
        birth_second = st.number_input(
            T("seconds"),
            min_value=0,
            max_value=59,
            step=1,
            key="f_seconds",
        )
    birth_time = datetime.time(birth_time_hm.hour, birth_time_hm.minute, int(birth_second))

    birth_city = st.text_input(
        T("city"),
        placeholder="e.g., Bengaluru, India",
        value=DEFAULT_CITY,
        key="f_city",
    )
    birth_pincode = st.text_input(T("pincode"), value="", max_chars=10, key="f_pincode")

    with st.expander(T("settings")):
        s_col1, s_col2 = st.columns(2)
        with s_col1:
            ayanamsa_label = st.selectbox(
                T("ayanamsa"),
                options=list(AYANAMSA_OPTIONS.keys()),
                index=0,
                key="f_ayanamsa",
            )
        with s_col2:
            node_label = st.selectbox(
                T("node"),
                options=list(NODE_MODE_OPTIONS.keys()),
                index=0,
                key="f_node",
            )

        o_col1, o_col2 = st.columns(2)
        with o_col1:
            dst_choice = st.selectbox(
                T("dst"),
                options=["auto", "yes", "no"],
                format_func=lambda d: T(f"dst_{d}"),
                key="f_dst",
            )
            use_manual_tz = st.checkbox(T("manual_tz"), value=False, key="f_manual_tz")
            manual_utc_offset = st.number_input(
                T("utc_offset"),
                min_value=-12.0,
                max_value=14.0,
                step=0.25,
                value=5.5,
                key="f_utc_offset",
            )
        with o_col2:
            use_manual_coords = st.checkbox(T("manual_coords"), value=True, key="f_manual_coords")
            c_lat, c_lon = st.columns(2)
            with c_lat:
                manual_lat_text = st.text_input(
                    T("lat"), help="Degrees-minutes (13N06) or decimal (13.1)", value=DEFAULT_LAT, key="f_lat"
                )
            with c_lon:
                manual_lon_text = st.text_input(
                    T("lon"), help="Degrees-minutes (77E13) or decimal (77.2167)", value=DEFAULT_LON, key="f_lon"
                )

    st.form_submit_button(T("find_coords"), on_click=fill_coords_from_city, kwargs={"force": True})
    submitted = st.form_submit_button(T("generate_north" if CHART_STYLE == "north" else "generate"), use_container_width=True, on_click=fill_coords_from_city)

if st.session_state.get("coords_msg"):
    st.success(st.session_state.coords_msg)
    if not submitted:
        del st.session_state["coords_msg"]
if st.session_state.get("coords_error"):
    st.error(st.session_state.pop("coords_error"))
    if submitted:
        st.stop()

if submitted:
    display_name = name.strip() or "Family Member"
    city = birth_city.strip()

    if use_manual_coords:
        # Exact coordinates were typed in: no map lookup needed.
        try:
            lat_val = parse_coordinate(manual_lat_text, is_latitude=True)
            lon_val = parse_coordinate(manual_lon_text, is_latitude=False)
        except ValueError as exc:
            st.error(f"Invalid latitude/longitude: {exc}. Use a format like 13N06 / 77E13.")
            st.stop()
        loc_address = city or "Custom Coordinates"
    else:
        if not city:
            st.warning("Please enter a city and country of birth, or tick the manual latitude/longitude option.")
            st.stop()
        try:
            loc = cached_location(city)
        except Exception as exc:
            st.error(
                f"The map lookup service did not respond ({exc}). Please try again, or tick "
                "'Override Latitude / Longitude manually' and type the coordinates."
            )
            st.stop()
        if not loc:
            st.error("City not found. Please check the spelling and try again.")
            st.stop()
        lat_val, lon_val, loc_address = loc["lat"], loc["lon"], loc["address"]

    # The time zone name comes from the coordinates (offline). It includes historical changes,
    # e.g. India used UTC+06:30 during 1942-45.
    tz_name = timezone_for(lat_val, lon_val)
    if not use_manual_tz and not tz_name:
        st.error("Could not determine a time zone for those coordinates. Please set the UTC offset manually.")
        st.stop()

    try:
        # Keep the result so widgets below (varga picker, transit date) can rerun without losing it.
        st.session_state.kundli = build_kundli(
            {
                "name": display_name,
                "gender": gender_val or "",
                "birth_date": birth_date.isoformat(),
                "birth_time": birth_time.strftime("%H:%M:%S"),
                "city_query": birth_city.strip(),
                "address": loc_address,
                "lat": lat_val,
                "lon": lon_val,
                "coords_source": "manual" if use_manual_coords else "map lookup",
                "tz_name": tz_name or "UTC",
                "use_manual_tz": bool(use_manual_tz),
                "utc_offset_hours": float(manual_utc_offset),
                "ayanamsa": ayanamsa_label,
                "node_mode": node_label,
                "pincode": birth_pincode.strip(),
                "dst": dst_choice,
            }
        )
    except Exception as exc:
        st.error(f"An error occurred while generating the horoscope: {exc}")
        st.stop()
    # Redraw so the birth-details box folds away and the chart is in view
    st.session_state.gen_count = st.session_state.get("gen_count", 0) + 1
    st.rerun()


# Natal longitudes and (nakshatra, pada) of the kundli being shown; set once the chart is computed
NATAL = {"lons": {}, "naks": {}}


def order_placements(placements, lagna_rasi, lons, division=1, chalit=False):
    """
    Grahas inside each house in the order they sit there (by nakshatra and pada), Lagna included.
    Divisional charts are ordered by position inside the division (e.g. within the navamsha).
    Chalit houses can hold grahas from the previous sign; those come first.
    """
    out = {r: list(v) for r, v in placements.items()}
    if not lons:
        return out
    if "Lagna (Ascendant)" in lons and lagna_rasi in RASIS:
        out.setdefault(lagna_rasi, []).insert(0, ("Lagna (Ascendant)", False))
    seg = 30.0 / division

    def sorted_cell(rasi, items):
        start = RASIS.index(rasi) * 30.0 if rasi in RASIS else 0.0

        def key(item):
            lon = lons.get(item[0])
            if lon is None:
                return 999.0
            if chalit:
                return ((lon - start + 180.0) % 360.0) - 180.0
            return (lon % seg) / seg * 30.0

        return sorted(items, key=key)

    return {r: sorted_cell(r, v) for r, v in out.items()}


def render_chart(lagna_rasi, placements, title, degrees=None, flags=None, theme="cream", om=False,
                 division=1, chalit=False, lons=None, naks=None, ordered=True):
    lons = NATAL["lons"] if lons is None else lons
    naks = NATAL["naks"] if naks is None else naks
    if ordered:
        placements = order_placements(placements, lagna_rasi, lons, division, chalit)
    st.markdown(
        (build_north_indian_html if CHART_STYLE == "north" else build_south_indian_html)(
            lagna_rasi=lagna_rasi,
            graha_placements=placements,
            chart_title=title,
            graha_degrees=degrees,
            graha_flags=flags,
            theme=theme,
            om=om,
            lang=LANG,
            graha_naks=None,  # order follows nakshatra and pada; the names are not shown
        ),
        unsafe_allow_html=True,
    )

def show_html(fragment: str):
    st.markdown(fragment, unsafe_allow_html=True)


def bullet_list(items):
    return "\n".join(f"- {i}" for i in items) if items else "_None_"


kundli = st.session_state.get("kundli")
if kundli:
    chart = kundli["chart"]
    inputs = kundli["inputs"]
    lagna = chart["lagna"]
    sun = chart["grahas"]["Surya (Sun)"]
    moon = chart["grahas"]["Chandra (Moon)"]
    flags = {k: v["flags"] for k, v in chart["planet_status"].items()}
    NATAL["lons"] = {"Lagna (Ascendant)": lagna["lon"], **{k: g["lon"] for k, g in chart["grahas"].items()}}
    NATAL["naks"] = {
        "Lagna (Ascendant)": (lagna["nakshatra"], lagna["pada"]),
        **{k: (g["nakshatra"], g["pada"]) for k, g in chart["grahas"].items()},
    }
    planet_lons = {k: v for k, v in NATAL["lons"].items() if k != "Lagna (Ascendant)"}
    planet_naks = {k: v for k, v in NATAL["naks"].items() if k != "Lagna (Ascendant)"}

    st.divider()
    st.subheader(f"{T('horoscope_of_north' if CHART_STYLE == 'north' else 'horoscope_of')} — {kundli['display_name']}")
    st.caption(kundli["caption"])
    if kundli["chart"].get("dst_note"):
        st.warning(T(f"dst_{kundli['chart']['dst_note']}"))
    if kundli["chart"].get("tz_usual"):
        st.error(t_fmt("tz_mismatch", LANG, used=kundli["chart"]["utc_offset_str"], usual=kundli["chart"]["tz_usual"]))
    if kundli["chart"].get("dst_hours") and st.session_state.get("f_dst", "auto") == "auto":
        st.info(
            f"{kundli['chart']['utc_offset_str']}: the time-zone history adds {kundli['chart']['dst_hours']:g} hour "
            "(daylight saving or wartime clock) for this date. If your birth time is standard time (IST), "
            "set Daylight saving to No in the birth details, and the Lagna can change."
        )

    m1, m2, m3, m4 = st.columns(4)
    m1.metric(T("m_lagna"), rasi_label(lagna["rasi"], RASIS, LANG), format_dms(lagna["deg"]))
    m2.metric(T("m_sun"), rasi_label(sun["rasi"], RASIS, LANG), format_dms(sun["deg"]))
    m3.metric(T("m_moon"), rasi_label(moon["rasi"], RASIS, LANG), format_dms(moon["deg"]))
    m4.metric(T("m_nak"), f"{moon['nakshatra']} P{moon['pada']}")
    if LANG != "en":
        st.caption(T("tables_note"))
    show_html(f'<div class="fva-swipe-hint">{T("swipe_hint")}</div>')
    components.html(SWIPE_JS, height=0)

    try:
        _pd_lang = "kn" if LANG == "kn" else "en"  # the PDF exists in Kannada and English
        _pd_birth = chart["local_dt"]
        _pd_periods = compute_vimshottari_periods(moon["lon"], _pd_birth)
        _pd_mangal = mangal_dosha(chart)
        _pd_details = {
            "Name": Raw(kundli["display_name"]),
            "Gender": tr_text("g_" + inputs["gender"], _pd_lang) if inputs.get("gender") else "-",
            "Date of Birth": inputs["birth_date"],
            "Time of Birth": inputs["birth_time"],
            "Age": (age_text_en if _pd_lang == "en" else age_text)(datetime.date.fromisoformat(inputs["birth_date"]), datetime.date.today()),
            "Place": Raw(clean_address(inputs.get("address") or inputs.get("city_query") or "", inputs.get("pincode") or "") or "-"),
            "Latitude": format_coordinate(float(inputs["lat"]), True),
            "Longitude": format_coordinate(float(inputs["lon"]), False),
            "Time Zone": chart["utc_offset_str"],
            "Lagna": f"{lagna['rasi']} {format_dms(lagna['deg'])}",
            "Rashi (Moon Sign)": moon["rasi"],
            "Sun Sign (sidereal)": sun["rasi"],
            "Janma Nakshatra": f"{moon['nakshatra']} Pada {moon['pada']}",
            "Mangal Dosha": mangal_summary(_pd_mangal, _pd_lang),
            "Kala Sarpa Dosha": sarpa_summary(kala_sarpa(chart), _pd_lang),
        }
        _pd_args = (
            kundli["display_name"], _pd_details, chart, mangal_summary(_pd_mangal, _pd_lang),
            mangal_items(_pd_mangal, _pd_lang), _pd_periods,
        )
        _pd_key = repr(sorted((k, str(v)) for k, v in inputs.items())) + str(kundli["display_name"]) + _pd_lang
        _pd_cache = st.session_state.get("pdf_cache")
        if not _pd_cache or _pd_cache[0] != _pd_key:  # build once per kundli, not on every click
            _pd_extras = complete_sections(
                chart, float(inputs["lat"]), float(inputs["lon"]), datetime.date.fromisoformat(inputs["birth_date"]),
                kundli["ayanamsa_mode"], kundli["node_mode"], lang=_pd_lang,
            )
            _pd_remedies = remedy_rows(find_doshas(chart, kundli["ayanamsa_mode"]), _pd_lang)
            _pd_cache = (_pd_key, {
                "summary": build_pdf("summary", *_pd_args, lang=_pd_lang),
                "full": build_pdf("full", *_pd_args, lang=_pd_lang, remedies=_pd_remedies),
                "complete": build_pdf("complete", *_pd_args, _pd_extras, lang=_pd_lang, remedies=_pd_remedies),
            })
            # Each PDF also carries the birth details, so "Open a saved kundli" can read it
            _pd_cache = (_pd_key, {k: add_to_pdf(v, inputs) for k, v in _pd_cache[1].items()})
            st.session_state["pdf_cache"] = _pd_cache
        _pd_pdfs = _pd_cache[1]
        dl1, dl2, dl3 = st.columns(3)
        dl1.download_button(
            tr_text("pdf_one", LANG), data=_pd_pdfs["summary"], file_name=file_name(kundli["display_name"], inputs["birth_date"], "Summary", "pdf"),
            mime="application/pdf", key="dl_pdf_one", use_container_width=True,
        )
        dl2.download_button(
            tr_text("pdf_full", LANG), data=_pd_pdfs["full"], file_name=file_name(kundli["display_name"], inputs["birth_date"], "Full", "pdf"),
            mime="application/pdf", key="dl_pdf_full", use_container_width=True,
        )
        dl3.download_button(
            tr_text("pdf_all", LANG), data=_pd_pdfs["complete"], file_name=file_name(kundli["display_name"], inputs["birth_date"], "Complete", "pdf"),
            mime="application/pdf", key="dl_pdf_all", use_container_width=True,
        )
        st.caption(T("pdf_reopen"))
    except Exception as _pdf_err:  # the PDF is a convenience: never break the page
        st.caption(f"PDF could not be prepared ({type(_pdf_err).__name__}).")

    sec_over, sec_charts, sec_time, sec_ashtaka, sec_str, sec_adv = st.tabs(
        [
            "🏵️ " + T("sec_overview"),
            "🪷 " + T("sec_charts"),
            "🔮 " + T("sec_timing"),
            "✨ " + T("tab_ashtaka"),
            "💪 " + T("sec_strength"),
            "🧭 " + T("sec_advanced"),
        ]
    )
    with sec_charts:
        tab_charts, tab_lagnas, tab_vargas, tab_d60, tab_bhava, tab_planets = st.tabs(
            [
                "🪷 " + T("tab_charts"),
                "🌅 " + T("tab_lagnas"),
                "🔢 " + T("tab_vargas"),
                "🕉️ " + T("d60_tab"),
                "🏠 " + T("tab_bhava"),
                "🪐 " + T("tab_planets"),
            ]
        )
    with sec_time:
        tab_predict, tab_dasha, tab_transit = st.tabs(
            [
                "🔮 " + T("tab_predict"),
                "⏳ " + T("tab_dasha"),
                "🌍 " + T("tab_transit"),
            ]
        )
    with sec_ashtaka:
        tab_ashtaka, tab_kakshya, tab_shodhya = st.tabs([
            "🔢 " + T("tab_ashtaka"), "🪜 " + L("Kakshya"), "🧮 " + L("Shodhya Pinda"),
        ])
    with sec_str:
        tab_yogas, tab_shadbala, tab_friend, tab_ghatak = st.tabs(
            [
                "👑 " + T("tab_yogas"),
                "💪 " + T("tab_shadbala"),
                "🤝 " + T("tab_friend"),
                "🍀 " + T("tab_ghatak"),
            ]
        )
    with sec_adv:
        tab_birth, tab_jaimini, tab_kp = st.tabs(
            [
                "📜 " + T("tab_birth"),
                "🧭 " + T("tab_jaimini"),
                "🔭 " + T("tab_kp"),
            ]
        )

    with sec_over:
        _o_birth = chart["local_dt"]
        _o_periods = compute_vimshottari_periods(moon["lon"], _o_birth)
        _o_now = datetime.datetime.now()
        _o_naive = lambda d: d.replace(tzinfo=None) if getattr(d, "tzinfo", None) else d  # noqa: E731
        _o_md = next((p for p in _o_periods if _o_naive(p["start"]) <= _o_now < _o_naive(p["end"])), None)
        _o_mangal = mangal_dosha(chart)
        _o_indu = chart["special_lagnas"]["indu"]
        _o_sri = RASIS[int(chart["special_lagnas"]["sri_lon"] // 30) % 12]
        ov1, ov2 = st.columns([1, 1])
        with ov1:
            render_chart(lagna["rasi"], chart["d1_placements"], T("c_d1"), chart["d1_degrees"], flags, "cream", om=True)
        with ov2:
            show_html(section_header_html("🏵️ " + T("sec_overview"), "gold", kundli["display_name"]))
            _ov_items = {
                "Lagna": f"{rasi_label(lagna['rasi'], RASIS, LANG)} {format_dms(lagna['deg'])}",
                "Rashi (Moon Sign)": rasi_label(moon["rasi"], RASIS, LANG),
                "Janma Nakshatra": f"{moon['nakshatra']} Pada {moon['pada']}",
                "Age": age_text(datetime.date.fromisoformat(inputs["birth_date"]), datetime.date.today()),
            }
            if _o_md:
                _ov_items[T("ov_current")] = (
                    f"{L(_o_md['lord'])} — {fmt_date(_o_md['start'])} → {fmt_date(_o_md['end'])}"
                )
            _ov_items["Mangal Dosha"] = mangal_summary(_o_mangal, LANG)
            _ov_items["Kala Sarpa Dosha"] = sarpa_summary(kala_sarpa(chart), LANG)
            _ov_items["Sri Lagna"] = rasi_label(_o_sri, RASIS, LANG)
            _ov_items["Indu Lagna"] = rasi_label(_o_indu["rasi"], RASIS, LANG)
            if chart["special_lagnas"]["hora"]:
                _ov_items["Hora Lagna"] = rasi_label(chart["special_lagnas"]["hora"]["rasi"], RASIS, LANG)
            show_html(key_value_table(_ov_items, "gold"))
            show_html(section_header_html("🌗 Janma Panchang", "peach", "At the moment of birth"))
            show_html(key_value_table(chart["panchang"], "peach"))
        show_html(section_header_html("🛕 " + T("jl_title"), "peach"))
        show_html(ishta_card(chart["grahas"], LANG))
        show_html(jyotirlinga_html(moon["rasi"], lagna["rasi"], LANG))
        st.caption(T("id_note") + " " + T("jl_note"))
        show_html(section_header_html("🪔 " + T("rm_title"), "mint"))
        show_html(remedies_html(find_doshas(chart, kundli["ayanamsa_mode"]), LANG))
        st.caption(T("rm_note"))
        cap(T("ov_hint"))

    with tab_charts:
        c1, c2 = st.columns(2)
        with c1:
            render_chart(lagna["rasi"], chart["d1_placements"], T("c_d1"), chart["d1_degrees"], flags, "cream", om=True)
        with c2:
            render_chart(lagna["d9_rasi"], chart["d9_placements"], T("c_d9"), flags=flags, theme="navamsha", om=True,
                         division=9)
        show_html(build_status_legend_html())
        show_html(build_degree_grid_html(lagna, chart["grahas"], chart["outer_planets"], flags))

        show_html(section_header_html("🪐 Planet Status", "peach"))
        show_html(status_cards_html(chart["status_lists"]))

        c3, c4 = st.columns(2)
        with c3:
            render_chart(lagna["rasi"], chart["chalit_placements"], T("c_chalit"), theme="mint", chalit=True)
        with c4:
            render_chart(lagna["d3_rasi"], chart["d3_placements"], T("c_d3"), theme="sky", division=3)
        show_html(drekkana_html(NATAL["lons"], LANG))

        c5, c6 = st.columns(2)
        with c5:
            _hora = chart["varga_charts"]["D-2"]
            render_chart(_hora["lagna_rasi"], _hora["placements"], T("c_d2"), theme="gold", division=2)
        with c6:
            show_html(section_header_html("💰 " + T("c_d2"), "gold"))
            for _label, _sign in (("hora_sun", 4), ("hora_moon", 3)):  # Simha = Sun's Hora, Karka = Moon's
                _in = [L(k) for k, g in chart["grahas"].items() if varga_sign_index(g["lon"], 2) == _sign]
                st.markdown(f"**{T(_label)}:** " + (", ".join(_in) or "—"))
            st.caption(T("hora_note"))
            _hl = chart["special_lagnas"]["hora"]
            if _hl:
                st.markdown(f"**{T('hora_lagna')}:** {rasi_label(_hl['rasi'], RASIS, LANG)} {_hl['degree']} · "
                            + t_fmt("hora_lagna_house", LANG, n=_hl["house"]))
                st.caption(T("hora_lagna_note"))

        cap(
            "Rashi (D-1) places planets strictly by 30° sign. "
            "Navamsha (D-9) places planets by 3°20' Nakshatra Pada. "
            "Bhava Chalit (Sripati) shows degree-based house shifts near sign boundaries."
        )

    with tab_predict:
        st.caption(T("pr_note"))
        pctx = prediction_context(chart, kundli["ayanamsa_mode"], kundli["node_mode"])
        today = datetime.date.today()
        year_options = list(range(today.year - 10, today.year + 21))
        this_year = year_options.index(today.year)
        p_month, p_year, p_5yr, p_shani = st.tabs(
            ["🗓️ " + T("pr_month"), "📅 " + T("pr_year"), "🧭 " + T("pr_5yr"), "🪐 " + T("sh_tab")]
        )

        with p_month:
            pm1, pm2 = st.columns(2)
            pr_m = pm1.selectbox(
                T("pr_pick_month"), list(range(1, 13)), index=today.month - 1,
                format_func=lambda m: month_name(m, LANG), key="pr_month",
            )
            pr_my = pm2.selectbox(T("pr_pick_year"), year_options, index=this_year, key="pr_month_year")
            m_res = predict_month(pctx, pr_my, pr_m)
            st.success(t_fmt("pr_dasha", LANG, chain=dasha_chain(m_res["path"], LANG, 3)))
            show_html(cards_html(m_res, LANG))

        with p_year:
            pr_y = st.selectbox(T("pr_pick_year"), year_options, index=this_year, key="pr_year")
            y_res = predict_year(pctx, pr_y)
            st.success(t_fmt("pr_dasha", LANG, chain=dasha_chain(y_res["path"], LANG, 2)))
            show_html(cards_html(y_res, LANG))
            show_html(section_header_html("🗓️ " + T("pr_months_table") + f" · {pr_y}", "gold"))
            month_rows = summary_rows(y_res["months"], [month_name(m, LANG) for m in range(1, 13)], LANG, 3)
            show_html(html_table(pd.DataFrame(month_rows), "gold"))

        with p_5yr:
            # Automatic: from this month (e.g. Dec 2026, then 2027 to 2030). Manual: any start month and year.
            pr_mode = st.radio(
                T("pr_start_mode"), ["auto", "manual"], horizontal=True, key="pr_5yr_mode",
                format_func=lambda m: t_fmt("pr_auto", LANG, month=f"{month_name(today.month, LANG)} {today.year}")
                if m == "auto" else T("pr_manual"),
            )
            if pr_mode == "auto":
                pr_5, first_month = today.year, today.month
            else:
                s1, s2 = st.columns(2)
                first_month = s1.selectbox(
                    T("pr_start_month"), list(range(1, 13)), index=0,
                    format_func=lambda m: month_name(m, LANG), key="pr_5yr_month",
                )
                pr_5 = s2.selectbox(T("pr_from_year"), year_options, index=this_year, key="pr_5yr")
            f_res = predict_years(pctx, pr_5, first_month)
            year_labels = [period_label(yr, LANG) for yr in f_res["years"]]
            show_html(section_header_html("📅 " + T("pr_years_table"), "teal"))
            show_html(html_table(pd.DataFrame(summary_rows(f_res["years"], year_labels, LANG, 2)), "teal"))

            # Pick a year for its detailed prediction
            pick = st.radio(
                "👉 " + T("pr_pick_detail"),
                list(range(len(f_res["years"]))),
                format_func=lambda i: f"{year_labels[i]}  {star_text(stars(f_res['years'][i]['overall']))}",
                horizontal=True,
                key="pr_5yr_pick",
            )
            yr = f_res["years"][pick]
            show_html(section_header_html("🔮 " + t_fmt("pr_detail_title", LANG, period=year_labels[pick]), "rose"))
            spans = dasha_spans(yr, LANG)
            st.markdown(
                f"**⏳ {T('pr_dasha_year')}**\n\n" + "\n".join(f"- {months}: **{chain}**" for months, chain in spans)
            )
            best, care = best_and_care_months(yr, LANG)
            if best:
                st.success(t_fmt("pr_best_months", LANG, months=", ".join(best)))
            if care:
                st.warning(t_fmt("pr_care_months", LANG, months=", ".join(care)))
            show_html(cards_html(yr, LANG))
            year_events = [e for e in f_res["events"] if e[0].year == yr["year"]]
            st.markdown(f"**🔄 {T('pr_events_year')}**")
            st.markdown("\n".join(f"- {event_text(e, LANG)}" for e in year_events) or T("pr_no_events"))
            if len(yr["months"]) > 1:
                show_html(section_header_html("🗓️ " + T("pr_months_table") + f" · {year_labels[pick]}", "gold"))
                detail_rows = summary_rows(
                    yr["months"], [month_name(m, LANG) for m in yr["month_numbers"]], LANG, 3
                )
                show_html(html_table(pd.DataFrame(detail_rows), "gold"))

            show_html(section_header_html("🔄 " + T("pr_turning"), "teal", T("pr_turning_note")))
            st.markdown("\n".join(f"- {event_text(e, LANG)}" for e in f_res["events"]) or T("pr_no_events"))

        with p_shani:
            sh = shani_periods(chart, kundli["ayanamsa_mode"])
            st.caption(t_fmt("sh_moon", LANG, sign=rasi_label(moon["rasi"], RASIS, LANG)) + " " + T("sh_note"))
            now_lines = shani_running_now(sh, today, LANG)
            if now_lines:
                st.warning(f"**{T('sh_now_title')}**\n\n" + "\n".join(f"- {x}" for x in now_lines))
            else:
                st.success(T("sh_none_now"))
            next_lines = shani_next_up(sh, today, LANG)
            if next_lines:
                st.info(f"**{T('sh_next_title')}**\n\n" + "\n".join(f"- {x}" for x in next_lines))
            for (kind, _), theme in zip(SHANI_KINDS, ("rose", "sky", "peach", "lavender", "teal")):
                show_html(section_header_html("🪐 " + T("sh_" + kind), theme, T("sh_d_" + kind)))
                show_html(html_table(pd.DataFrame(shani_rows(kind, sh[kind], today, LANG)), theme))

    with tab_birth:
        b1, b2 = st.columns(2)
        birth_dt = chart["local_dt"]
        _b_periods = compute_vimshottari_periods(moon["lon"], birth_dt)
        _b_bal = next((p for p in _b_periods if p["start"] <= birth_dt < p["end"]), _b_periods[0])
        _b_bal_years = (_b_bal["end"] - birth_dt).total_seconds() / 86400.0 / YEAR_DAYS
        mangal = mangal_dosha(chart)
        _gender = inputs.get("gender") or ""
        with b1:
            show_html(section_header_html("📜 Birth Details", "cream"))
            birth_items = {
                "Name": kundli["display_name"],
                "Gender": T("g_" + _gender) if _gender else "—",
                "Date of Birth": inputs["birth_date"],
                "Time of Birth": inputs["birth_time"],
                "Age": age_text(datetime.date.fromisoformat(inputs["birth_date"]), datetime.date.today()),
                "Place": place_text(inputs),
                **({"Pincode": inputs["pincode"]} if inputs.get("pincode") else {}),
                "Latitude": coord_text(float(inputs["lat"]), True),
                "Longitude": coord_text(float(inputs["lon"]), False),
                "Coordinates from": inputs.get("coords_source", "—"),
                "Time Zone": chart["utc_offset_str"],
                "Daylight saving": (
                    f"Yes (+{chart['dst_hours']:g} hour)" if chart.get("dst_hours") else "No"
                ),
                "UTC Time": chart["utc_dt"].strftime("%Y-%m-%d %H:%M:%S"),
                "Ayanamsa": f"{inputs['ayanamsa']} — {format_dms(chart['ayanamsa_deg'])}",
                "Rahu/Ketu": inputs["node_mode"],
                "Lagna": f"{lagna['rasi']} {format_dms(lagna['deg'])}",
                "Rashi (Moon Sign)": moon["rasi"],
                "Sun Sign (sidereal)": sun["rasi"],
                "Janma Nakshatra": f"{moon['nakshatra']} Pada {moon['pada']}",
                "Balance Dasha at Birth": f"{L(_b_bal['lord'])} Mahadasha — {L(span_text(_b_bal_years))}",
                "Mangal Dosha": mangal_summary(mangal, LANG),
                "Kala Sarpa Dosha": sarpa_summary(kala_sarpa(chart), LANG),
            }
            show_html(key_value_table(birth_items, "cream"))
        with b2:
            show_html(section_header_html("🌗 Janma Panchang", "peach", "At the moment of birth"))
            show_html(key_value_table(chart["panchang"], "peach"))
            show_html(section_header_html("🔴 " + T("md_title"), "rose", T("md_note")))
            show_html(key_value_table(mangal_items(mangal, LANG), "rose"))
            show_html(section_header_html("🐍 " + T("ks_title"), "teal", T("ks_note")))
            show_html(key_value_table(sarpa_items(kala_sarpa(chart), LANG), "teal"))

    with tab_planets:
        show_html(section_header_html("🪐 Planets — Sign, Degree, Nakshatra, Pada", "sky"))
        show_html(html_table(chart["table"], "sky"))
        cap("Dignity: Exalted / Debilitated / Moolatrikona / Own Sign. Status: Combust, Vargottama.")

    with tab_bhava:
        bh1, bh2 = st.columns([1, 1])
        with bh1:
            render_chart(lagna["rasi"], chart["chalit_placements"], T("c_chalit"), theme="mint", chalit=True)
        with bh2:
            cap(
                "**Bhava Chalit** places planets by house cusps instead of whole signs. "
                "A planet near the edge of a sign can move into the neighbouring house here."
            )
        show_html(section_header_html("🏠 Bhava Madhya & Chalit Table (Sripati)", "mint"))
        show_html(html_table(chart["bhava_table"], "mint"))
        show_html(section_header_html("📐 Bhava Madhya aspects", "mint", "CN conjunction, OP opposition, TR trine, SQ square, SX sextile, SS semi-sextile, NN novile, SSQ semi-square, QI quintile, QC quincunx. Weight 1.00 = exact."))
        show_html(html_table(chart["bhava_aspects"], "mint"))
        show_html(section_header_html("🌟 Sri Lagna, Indu Lagna & Hora Lagna", "gold"))
        show_html(html_table(chart["special_lagnas"]["table"], "gold"))
        cap(
            "**Sri Lagna** is a special ascendant for prosperity and status. Take how far the Moon has travelled "
            "through its nakshatra (as a fraction) and add that fraction of 360° to the Lagna. The sign it falls in, "
            "and that sign's lord, show how well wealth and honour can grow.\n\n"
            "**Indu Lagna** is a special ascendant for money and the flow of income. Each planet has a fixed value "
            "(Sun 30, Moon 16, Mars 6, Mercury 8, Jupiter 10, Venus 12, Saturn 1). Add the values of the 9th lords "
            "counted from the Lagna and from the Moon, divide by 12, and count the remainder from the Moon's sign "
            "(the Moon's sign is 1). Planets in or aspecting this sign, and its lord, point to the sources and "
            "strength of income.\n\n"
            "**Hora Lagna** is a special ascendant for wealth. It starts from the Sun's place at sunrise and moves "
            "one sign every hour (2.5 ghatis) until birth. A birth before sunrise counts from the previous sunrise.\n\n"
            "All three are read together with the ordinary Lagna and the 2nd and 11th houses, not on their own."
        )

    with tab_lagnas:
        st.caption(T("lg_note"))
        _lagnas = natal_lagnas(chart)
        for (_grp, _keys), _theme in zip(GROUPS, ("gold", "peach", "rose", "lavender")):
            show_html(section_header_html(T(_grp), _theme))
            show_html(group_html(_lagnas, _keys, LANG))

        # Prashna and Muhurta: the sign rising at a chosen place and moment. The keys change with each
        # kundli, so one person's place is not shown to the next.
        show_html(section_header_html("🕉️ " + T("lg_moment"), "teal", T("lg_moment_note")))
        _lg_n = st.session_state.get("gen_count", 0)
        _home = clean_address(inputs.get("address") or inputs.get("city_query") or "", inputs.get("pincode") or "")
        _lg_place = st.text_input(T("lg_place"), value=_home, key=f"lg_place_{_lg_n}").strip()
        if _lg_place == _home:
            _lg_loc = {"lat": float(inputs["lat"]), "lon": float(inputs["lon"])}
        else:
            try:
                _lg_loc = cached_location(_lg_place) if _lg_place else None
            except Exception:
                _lg_loc = None
        _lg_tz = timezone_for(_lg_loc["lat"], _lg_loc["lon"]) if _lg_loc else None

        def _moment_card(key: str, when: datetime.datetime | None) -> str:
            if when is None:
                return lagna_card(key, LANG)
            lon_now = lagna_at(when, _lg_loc["lat"], _lg_loc["lon"], kundli["ayanamsa_mode"])
            return lagna_card(key, LANG, rasi_label(RASIS[int(lon_now // 30) % 12], RASIS, LANG),
                              format_dms(lon_now % 30), f"{when:%d-%m-%Y %H:%M} · {_lg_place}")

        if not _lg_tz:
            st.error(T("lg_no_place"))
        else:
            _zone = pytz.timezone(_lg_tz)
            if st.button(T("lg_ask"), key="lg_ask", type="primary"):
                st.session_state["prashna_at"] = (_lg_n, _lg_place, datetime.datetime.now(datetime.timezone.utc))
            _asked = st.session_state.get("prashna_at")
            _asked = _asked[2].astimezone(_zone) if _asked and _asked[:2] == (_lg_n, _lg_place) else None
            _mc1, _mc2 = st.columns(2)
            _m_date = _mc1.date_input(T("lg_date"), value=None, format="DD/MM/YYYY", key=f"lg_date_{_lg_n}")
            _m_time = _mc2.time_input(T("lg_time"), value=None, step=datetime.timedelta(minutes=1), key=f"lg_time_{_lg_n}")
            _start = _zone.localize(datetime.datetime.combine(_m_date, _m_time)) if _m_date and _m_time else None
            show_html(lagna_cards_html([_moment_card("prashna", _asked), _moment_card("muhurta", _start)]))

    with tab_vargas:
        labels = [f"{code} — {nm}" for code, nm, _ in SHODASHAVARGA]
        pick = st.multiselect(
            L("Charts to display"),
            options=labels,
            format_func=L,
            default=labels[:4],
            key="varga_pick",
        )
        picked = [lbl.split(" — ")[0] for lbl in pick]
        varga_names = {c: n for c, n, _ in SHODASHAVARGA}
        varga_order = [c for c, _, _ in SHODASHAVARGA]
        for i in range(0, len(picked), 2):
            cols = st.columns(2)
            for col, code in zip(cols, picked[i : i + 2]):
                vc = chart["varga_charts"][code]
                theme = CHART_THEME_CYCLE[varga_order.index(code) % len(CHART_THEME_CYCLE)]
                with col:
                    render_chart(vc["lagna_rasi"], vc["placements"], f"{varga_names[code]} ({code})", theme=theme,
                                 division=int(code[2:]))
                    cap(f"{code}: {VARGA_SIGNIFICATION[code]}")
        show_html(section_header_html("🔢 Shodashavarga Table — sign of each graha", "lavender"))
        show_html(html_table(chart["varga_table"], "lavender"))
        show_html(
            section_header_html(
                "🏠 Shodashavarga Bhav Table — house of each graha", "rose", "Counted from the Lagna of each varga"
            )
        )
        show_html(html_table(chart["varga_house_table"], "rose"))

    with tab_d60:
        show_html(section_header_html("Shashtiamsha (D-60) deities", "gold"))
        show_html(html_table(devate_table(chart, LANG), "gold"))
        st.caption(T("d60_note"))
        d60 = chart["varga_charts"]["D-60"]
        render_chart(d60["lagna_rasi"], d60["placements"], "Shashtiamsha (D-60)", theme="gold", division=60)
        with st.expander(L("All 60 Shashtiamsha deities")):
            show_html(html_table(reference_table(LANG), "cream"))

    with tab_yogas:
        show_html(section_header_html("👑 Rajyogas", "gold", "From the Rashi (D-1) chart"))
        if chart["yogas"]:
            st.success(t_fmt("yogas_found", LANG, n=len(chart["yogas"])))
            show_html(html_table(pd.DataFrame(chart["yogas"]), "gold"))
        else:
            st.info(L("None of the checked yogas are present in this chart."))
        with st.expander(L("Yogas checked")):
            st.markdown(bullet_list(CHECKED_YOGAS))

    with tab_transit:
        t_date = st.date_input(L("Transit date"), value=datetime.date.today(), key="transit_date")
        if t_date == datetime.date.today():
            when = datetime.datetime.now(datetime.timezone.utc)
        else:
            # Local noon in the birth time zone, converted to UTC
            when = datetime.datetime.combine(t_date, datetime.time(12, 0), tzinfo=chart["local_dt"].tzinfo)
            when = when.astimezone(datetime.timezone.utc)
        tr = calculate_transits(
            when, lagna["rasi"], moon["rasi"], kundli["ayanamsa_mode"], kundli["node_mode"]
        )
        st.caption(t_fmt("transit_caption", LANG, when=when.strftime("%Y-%m-%d %H:%M")))
        sat_msg = t_fmt(
            "saturn_msg",
            LANG,
            status=tr["saturn_status"],
            h=tr["saturn_from_moon"],
            moon=rasi_label(moon["rasi"], RASIS, LANG),
        )
        in_sade_sati = tr["saturn_from_moon"] in (12, 1, 2)
        (st.warning if in_sade_sati else st.info)(sat_msg)
        tc1, tc2 = st.columns(2)
        with tc1:
            render_chart(lagna["rasi"], chart["d1_placements"], "Natal Rashi (D-1)", chart["d1_degrees"], theme="cream")
        with tc2:
            render_chart(lagna["rasi"], tr["placements"], "Transit (Gochar)", theme="rose",
                         lons=tr["lons"], naks=tr["naks"])
        show_html(section_header_html("🌍 Transit Positions", "rose"))
        show_html(html_table(tr["table"], "rose"))

    with tab_dasha:
        show_html(section_header_html("⏳ Vimshottari Dasha", "teal"))
        birth_dt = chart["local_dt"]
        now = datetime.datetime.now(birth_dt.tzinfo)
        periods = compute_vimshottari_periods(moon["lon"], birth_dt)
        balance = next((p for p in periods if p["start"] <= birth_dt < p["end"]), periods[0])
        bal_years = (balance["end"] - birth_dt).total_seconds() / 86400.0 / YEAR_DAYS
        st.info(
            t_fmt(
                "dasha_birth",
                LANG,
                nak=L(moon["nakshatra"]),
                lord=L(balance["lord"]),
                bal=L(span_text(bal_years)),
            )
        )
        current = running_path(periods, now)
        if current:
            chain = " › ".join(
                f"{L(p['lord'])} {L(lvl)}" for p, lvl in zip(current, ("Mahadasha", "Antardasha", "Pratyantar"))
            )
            st.success(t_fmt("running_now", LANG, chain=chain, date=fmt_date(current[-1]["end"])))

        show_html(
            html_table(
                pd.DataFrame(periods_rows(periods, birth_dt, now, "Mahadasha")), "teal", "All 9 Mahadashas"
            )
        )

        show_html(
            section_header_html(
                "🔹 Antardasha & Pratyantar Dasha",
                "mint",
                "Click a Mahadasha below to see all its Antardashas and Pratyantar dashas",
            )
        )
        md_tabs = st.tabs([L(md["lord"]) if LANG != "en" else f"{md['lord']} MD" for md in periods])
        for md_tab, md in zip(md_tabs, periods):
            with md_tab:
                st.markdown(
                    t_fmt(
                        "md_line",
                        LANG,
                        lord=L(md["lord"]),
                        s=fmt_date(md["start"]),
                        e=fmt_date(md["end"]),
                        span=L(span_text(md["years"])),
                    )
                )
                show_html(
                    html_table(
                        pd.DataFrame(periods_rows(md["subs"], birth_dt, now, "Antardasha")),
                        "mint",
                        f"{md['lord']} Mahadasha — Antardashas",
                    )
                )
                for i in range(0, len(md["subs"]), 2):
                    cols = st.columns(2)
                    for col, ad in zip(cols, md["subs"][i : i + 2]):
                        with col:
                            show_html(
                                html_table(
                                    pd.DataFrame(periods_rows(ad["subs"], birth_dt, now, "Pratyantar")),
                                    "peach",
                                    f"Pratyantar: {md['lord']} › {ad['lord']} "
                                    f"({fmt_date(ad['start'])} – {fmt_date(ad['end'])})",
                                )
                            )
        cap(
            "Vimshottari dasha from the Moon's Nakshatra at birth. A dasha year is taken as 365.2425 days. "
            "Each Antardasha = Mahadasha years × Antardasha lord years ÷ 120; "
            "each Pratyantar is split again in the same proportion."
        )

    with tab_ashtaka:
        av = compute_ashtakavarga(chart["grahas"], lagna["rasi"])
        show_html(
            section_header_html(
                "🔢 Sarvashtakavarga (SAV)", "gold", t_fmt("sav_subtitle", LANG, n=sum(av["sav"]))
            )
        )
        a1, a2 = st.columns(2)
        with a1:
            render_chart(lagna["rasi"], points_placements(av["sav"]), "Sarvashtakavarga", theme="gold", ordered=False)
        with a2:
            show_html(html_table(sav_by_house_table(av), "gold", "SAV by house from Lagna"))

        show_html(
            section_header_html(
                "🌟 Bhinnashtakavarga (BAV)", "sky", "Points each planet receives in every sign"
            )
        )
        show_html(html_table(bav_table(av), "sky"))
        for i in range(0, len(AV_PLANETS), 2):
            cols = st.columns(2)
            for col, p in zip(cols, AV_PLANETS[i : i + 2]):
                with col:
                    render_chart(
                        lagna["rasi"],
                        points_placements(av["bav"][p]),
                        f"{AV_SHORT[p]} BAV ({sum(av['bav'][p])})",
                        theme=CHART_THEME_CYCLE[i % len(CHART_THEME_CYCLE)],
                        ordered=False,
                    )

        show_html(
            section_header_html(
                "🧮 Prastharashtakavarga",
                "lavender",
                "● = a bindu given by that contributor to that sign",
            )
        )
        pr_tabs = st.tabs([AV_SHORT[p] for p in AV_PLANETS])
        for pr_tab, p in zip(pr_tabs, AV_PLANETS):
            with pr_tab:
                show_html(html_table(prastara_table(av, p), "lavender", f"Prastharashtakavarga of {AV_SHORT[p]}"))
        cap(
            "Parashari Ashtakavarga (BPHS) from the Rashi (D-1) chart: Sun to Saturn and the Lagna give bindus. "
            "Totals: Sun 48, Moon 49, Mars 39, Mercury 54, Jupiter 56, Venus 52, Saturn 39, SAV 337."
        )

    with tab_kakshya:
        k_date = st.date_input(L("Transit date"), value=datetime.date.today(), key="kakshya_date")
        if k_date == datetime.date.today():
            k_when = datetime.datetime.now(datetime.timezone.utc)
        else:
            # Local noon in the birth time zone, as in the transit tab
            k_when = datetime.datetime.combine(k_date, datetime.time(12, 0), tzinfo=chart["local_dt"].tzinfo)
            k_when = k_when.astimezone(datetime.timezone.utc)
        k_lons = calculate_transits(
            k_when, lagna["rasi"], moon["rasi"], kundli["ayanamsa_mode"], kundli["node_mode"]
        )["lons"]
        st.caption(t_fmt("transit_caption", LANG, when=k_when.strftime("%Y-%m-%d %H:%M")))
        show_html(section_header_html("Kakshya - planets in transit", "teal"))
        show_html(html_table(kakshya_table(av, k_lons), "teal"))
        show_html(html_table(kakshya_grid(av, k_lons), "sky", "The 8 Kakshyas of each planet's present sign"))
        st.caption(T("kk_note"))

    with tab_shodhya:
        sp = shodhya_pinda(av)
        show_html(section_header_html("Shodhya Pinda", "gold"))
        show_html(html_table(pinda_table(sp), "gold"))
        st.caption(T("sp_note"))
        show_html(html_table(reduced_table(sp, "trikona"), "sky", "After Trikona Shodhana"))
        show_html(html_table(reduced_table(sp, "reduced"), "mint", "After Ekadhipatya Shodhana (final)"))

    with tab_jaimini:
        jk = compute_karakamsha(chart["grahas"], chart["d1_placements"], chart["d9_placements"])
        st.info(
            t_fmt(
                "atmakaraka_info",
                LANG,
                ak=L(jk["atmakaraka"]),
                k=rasi_label(jk["karakamsha_rasi"], RASIS, LANG),
            )
        )
        k1, k2 = st.columns(2)
        with k1:
            render_chart(
                jk["karakamsha_chart"]["lagna_rasi"],
                jk["karakamsha_chart"]["placements"],
                "Karakamsha (D-1 from Karakamsha)",
                flags=flags,
                theme="rose",
                lons=planet_lons,
                naks=planet_naks,
            )
        with k2:
            render_chart(
                jk["swamsha_chart"]["lagna_rasi"],
                jk["swamsha_chart"]["placements"],
                "Swamsha (D-9 from Karakamsha)",
                flags=flags,
                theme="lavender",
                division=9,
                lons=planet_lons,
                naks=planet_naks,
            )
        show_html(section_header_html("🧭 Chara Karakas (Jaimini, 7 karakas)", "teal"))
        show_html(html_table(karaka_table(chart["grahas"], jk["karakas"]), "teal"))
        cap(
            "Karakamsha chart: Rashi (D-1) planets with the Karakamsha sign marked as Lagna. "
            "Swamsha chart: Navamsha (D-9) planets with the Karakamsha sign marked as Lagna. "
            "Chara Karakas use the 7-planet scheme (Sun to Saturn, Rahu and Ketu excluded)."
        )

    with tab_friend:
        ft = friendship_tables(chart["grahas"])
        st.markdown(L("Read each row as **how the row planet sees the column planet**."))
        show_html(
            section_header_html(
                "🤝 Panchadha Maitri — Five-fold (Combined) Friendship", "rose", "Natural + Temporal"
            )
        )
        show_html(html_table(ft["combined"], "rose"))
        f1, f2 = st.columns(2)
        with f1:
            show_html(section_header_html("🌿 Naisargika — Natural Friendship", "mint", "Fixed for all charts"))
            show_html(html_table(ft["natural"], "mint"))
        with f2:
            show_html(
                section_header_html(
                    "⏱️ Tatkalika — Temporal Friendship", "sky", "From this chart's sign positions"
                )
            )
            show_html(html_table(ft["temporal"], "sky"))
        cap(
            "Temporal friend: the other planet is in the 2nd, 3rd, 4th, 10th, 11th or 12th sign from it; "
            "otherwise temporal enemy. Combined: Friend + Friend = Great Friend, Friend + Enemy = Neutral, "
            "Neutral + Friend = Friend, Neutral + Enemy = Enemy, Enemy + Enemy = Great Enemy."
        )

    with tab_kp:
        show_html(
            section_header_html(
                "🔭 KP Planets — Sign Lord, Star Lord, Sub Lord", "teal", t_fmt("kp_sub", LANG, a=inputs["ayanamsa"])
            )
        )
        show_html(html_table(kp_table(lagna["lon"], chart["grahas"], chart["outer_planets"]), "teal"))
        cap(
            "Each Nakshatra (13°20') is divided among the 9 Vimshottari lords in proportion to their dasha "
            "years, starting from the Nakshatra lord; each sub is divided again the same way for the sub-sub lord. "
            "For classic KP, choose the KP (Krishnamurti) ayanamsa in Family Astrology Settings."
        )

    with tab_shadbala:
        sb = compute_shadbala(chart, float(inputs["lat"]), float(inputs["lon"]))
        ctx = sb["context"]
        show_html(
            section_header_html(
                "💪 Shadbala — Six-fold Planetary Strength", "peach", "Values in virupas · 60 virupas = 1 rupa"
            )
        )
        show_html(html_table(summary_table(sb), "peach"))
        strongest = min(sb["planets"], key=lambda p: sb["planets"][p]["rank"])
        st.info(t_fmt("strongest", LANG, p=L(strongest)))
        s1, s2 = st.columns(2)
        with s1:
            show_html(section_header_html("📍 Sthana Bala (positional)", "gold"))
            show_html(html_table(detail_table(sb, "sthana"), "gold"))
        with s2:
            show_html(section_header_html("🕰️ Kala Bala (temporal)", "sky"))
            show_html(html_table(detail_table(sb, "kala"), "sky"))
        show_html(section_header_html("⚖️ Ishta & Kashta Phala", "mint"))
        show_html(html_table(ishta_kashta_table(sb), "mint"))
        b1, b2 = st.columns(2)
        with b1:
            show_html(
                strength_bars_html(
                    [
                        (SB_SHORT[p], r["rupas"], r["rank"])
                        for p, r in sb["planets"].items()
                    ],
                    "peach",
                    "Shadbala — strength in rupas",
                    " R",
                )
            )
        bhava_rows = compute_bhava_bala(chart, sb, chart.get("bhava_madhya"))
        with b2:
            show_html(
                strength_bars_html(
                    [(f"{L('House')} {r['house']}", r["total"] / 60.0, r["rank"]) for r in bhava_rows],
                    "teal",
                    "Bhav Bala — house strength in rupas",
                    " R",
                )
            )
        show_html(
            section_header_html(
                "🏠 Bhav Bala — House Strength", "teal", "Bhavadhipati + Dig + Drishti, from the Sripati mid-points"
            )
        )
        show_html(html_table(bhava_bala_table(bhava_rows), "teal"))
        cap(
            f"Birth was in the {'day' if ctx['is_day'] else 'night'}. "
            f"Lords used — Year (Abda): {ctx['abda_lord']}, Month (Masa): {ctx['masa_lord']}, "
            f"Day (Vara): {ctx['vara_lord']}, Hour (Hora): {ctx['hora_lord']}. "
            "Method: BPHS as explained in B.V. Raman's Graha and Bhava Balas. Yuddha bala (planetary war) "
            "is not applied. Small differences from other software are normal because methods for "
            "Cheshta bala and the year/month lords vary."
            " Bhav Bala follows Raman: house lord's Shadbala + directional strength of the sign kind + "
            "aspects on the house mid-point."
        )

    with tab_ghatak:
        g1, g2 = st.columns([1, 2])
        with g1:
            show_html(
                section_header_html("⚠️ Ghatak (Ghataka Chakra)", "rose", t_fmt("ghatak_sub", LANG, r=rasi_label(moon["rasi"], RASIS, LANG)))
            )
            gt = ghatak_table(moon["rasi"])
            gt.loc[gt["Ghatak"] == "Bad Month", "Value"] = gt.loc[gt["Ghatak"] == "Bad Month", "Value"].map(month_label)
            show_html(html_table(gt, "rose"))
        with g2:
            show_html(section_header_html("🍀 Favourable Points", "mint", "From the lord of the Rashi and the Lagna"))
            show_html(
                '<div style="background:#fff4d6;border-left:6px solid #e0a800;border-radius:8px;'
                'padding:10px 14px;margin:4px 0 10px;color:#5c4400;font-size:14px;">'
                + T("fav_note")
                + "</div>"
            )
            show_html(html_table(favourable_table(moon["rasi"], lagna["rasi"]), "mint"))
            show_html(section_header_html("🔢 Numerology Points", "gold", "From the date of birth"))
            show_html(html_table(numerology_table(chart["local_dt"].date()), "gold"))
        cap(
            "Ghatak: times and factors traditionally considered unfavourable for the native, from the Ghataka "
            "Chakra by Moon sign (texts differ slightly). Favourable points: number, day, gem, metal and colour "
            "of the sign lord, with its natural friends."
        )
