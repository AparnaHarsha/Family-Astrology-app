"""Engine checks against a reference chart: 18 Jan 1980, 18:40, Bangalore Rural (13N06, 77E13), UTC+5:30, Lahiri."""

import datetime

import pytest
import swisseph as swe

from vedic_engine.ashtakavarga import PLANETS, compute_ashtakavarga
from vedic_engine.constants import AYANAMSA_OPTIONS
from vedic_engine.dasha import compute_vimshottari_periods, running_path
from vedic_engine.ephemeris import calculate_vedic_chart
from vedic_engine.friendship import friendship_tables
from vedic_engine.ghatak import ghatak_table, numerology_points
from vedic_engine.jaimini import compute_karakamsha
from vedic_engine.kp import kp_lords
from vedic_engine.location import format_coordinate, parse_coordinate, timezone_for
from vedic_engine.shadbala import compute_shadbala
from vedic_engine.transit import calculate_transits

LAT = parse_coordinate("13N06", True)
LON = parse_coordinate("77E13", False)


@pytest.fixture(scope="module")
def chart():
    return calculate_vedic_chart(
        birth_date=datetime.date(1980, 1, 18),
        birth_time=datetime.time(18, 40),
        lat=LAT,
        lon=LON,
        tz_name="Asia/Kolkata",
        ayanamsa_mode=swe.SIDM_LAHIRI,
        node_mode=swe.MEAN_NODE,
        utc_offset_hours=5.5,
    )


def dms(d, m, s):
    return d + m / 60 + s / 3600


# Values the app showed for this chart (checked against AstroSage: all within 3').
REFERENCE = {
    "Surya (Sun)": ("Makara", dms(4, 1, 13)),
    "Chandra (Moon)": ("Makara", dms(12, 57, 5)),
    "Mangala (Mars)": ("Simha", dms(21, 44, 12)),
    "Budha (Mercury)": ("Makara", dms(2, 11, 6)),
    "Guru (Jupiter)": ("Simha", dms(15, 49, 49)),
    "Shukra (Venus)": ("Kumbha", dms(9, 21, 9)),
    "Shani (Saturn)": ("Kanya", dms(3, 19, 14)),
    "Rahu (North Node)": ("Simha", dms(7, 23, 27)),
    "Ketu (South Node)": ("Kumbha", dms(7, 23, 27)),
}
TOLERANCE = 1 / 60  # one arc-minute


def test_lagna(chart):
    assert chart["lagna"]["rasi"] == "Karka"
    assert abs(chart["lagna"]["deg"] - dms(10, 34, 32)) < TOLERANCE


@pytest.mark.parametrize("planet", list(REFERENCE))
def test_planet_positions(chart, planet):
    rasi, deg = REFERENCE[planet]
    g = chart["grahas"][planet]
    assert g["rasi"] == rasi
    assert abs(g["deg"] - deg) < TOLERANCE


def test_retrograde_and_combust(chart):
    assert chart["grahas"]["Mangala (Mars)"]["is_retro"]
    assert chart["grahas"]["Guru (Jupiter)"]["is_retro"]
    assert chart["grahas"]["Shani (Saturn)"]["is_retro"]
    assert "C" in chart["planet_status"]["Chandra (Moon)"]["flags"]


def test_all_sixteen_vargas(chart):
    assert len(chart["varga_charts"]) == 16
    assert chart["varga_charts"]["D-1"]["lagna_rasi"] == "Karka"


def test_ashtakavarga_totals(chart):
    av = compute_ashtakavarga(chart["grahas"], chart["lagna"]["rasi"])
    expected = [48, 49, 39, 54, 56, 52, 39]
    assert [sum(av["bav"][p]) for p in PLANETS] == expected
    assert sum(av["sav"]) == 337


# B.V. Raman's Standard Horoscope: bindus before and after both reductions, Mesha to Meena, Sun to Saturn
RAMAN = """5 0 5 2 4 0 4 0 3 0 7 4 5 2
3 3 3 1 3 2 6 2 4 0 4 0 2 0
5 2 5 2 4 3 4 1 7 3 4 0 4 3
4 0 5 1 3 0 5 2 6 2 3 0 4 2
4 0 3 0 4 1 5 1 4 1 3 0 3 0
4 4 2 0 1 0 5 1 4 0 4 0 3 1
3 0 3 0 1 0 3 0 6 2 5 1 5 4
5 1 4 0 5 2 6 3 4 0 3 0 2 0
5 0 6 1 3 0 4 0 5 2 4 1 3 0
0 0 5 3 2 0 4 0 5 1 5 1 3 1
5 2 3 0 5 4 5 2 4 0 4 0 1 0
5 0 5 1 4 1 3 0 4 0 6 1 4 2"""


def test_shodhya_pinda_published_example():
    from vedic_engine.kakshya_pinda import pinda_table, reduced_table, shodhya_pinda

    rows = [[int(n) for n in line.split()] for line in RAMAN.splitlines()]
    positions = dict(zip(PLANETS, [5, 10, 7, 6, 2, 5, 4]))
    sp = shodhya_pinda({"bav": {p: [r[2 * i] for r in rows] for i, p in enumerate(PLANETS)}, "positions": positions})
    for i, p in enumerate(PLANETS):
        assert sp[p]["reduced"] == [r[2 * i + 1] for r in rows], p
    # Sun, by hand: 3x10 + 2x8 + 4x5 + 1x8 + 2x11 = 96; Virgo 4x(5+7), Aquarius 2x5, Scorpio 1x8, Gemini 2x10 = 86
    sun = sp["Surya (Sun)"]
    assert (sun["rashi"], sun["graha"], sun["total"]) == (96, 86, 182)
    assert list(pinda_table(sp)["Shodhya Pinda"])[0] == 182 and len(reduced_table(sp, "trikona")) == 13


def test_kakshya(chart):
    from vedic_engine.kakshya_pinda import kakshya_at, kakshya_grid, kakshya_table

    assert kakshya_at(0) == (0, 0) and kakshya_at(3.74) == (0, 0) and kakshya_at(3.75) == (0, 1)
    assert kakshya_at(359.999) == (11, 7) and kakshya_at(45) == (1, 4)
    av = compute_ashtakavarga(chart["grahas"], chart["lagna"]["rasi"])
    lons = {p: 40.0 * i + 1.0 for i, p in enumerate(PLANETS)}
    table, grid = kakshya_table(av, lons), kakshya_grid(av, lons)
    assert list(table["Planet"]) == ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]
    assert table.loc[0, "Kakshya lord"] == "Saturn" and table.loc[1, "Kakshya lord"] == "Mars"  # 1 and 11 degrees
    for i in range(7):
        cells = [str(v) for v in grid.iloc[i, 2:]]
        assert sum("●" in c for c in cells) == table.loc[i, "Bindus in sign"]
        assert ("●" in next(c for c in cells if "[" in c)) == (table.loc[i, "Bindu"] == "Yes")


def test_karakamsha(chart):
    jk = compute_karakamsha(chart["grahas"], chart["d1_placements"], chart["d9_placements"])
    assert jk["atmakaraka"] == "Mangala (Mars)"
    assert jk["karakamsha_rasi"] == "Tula"


def test_dasha(chart):
    periods = compute_vimshottari_periods(chart["grahas"]["Chandra (Moon)"]["lon"], chart["local_dt"])
    assert periods[0]["lord"] == "Moon"
    assert len(periods) == 9 and all(len(md["subs"]) == 9 for md in periods)
    total_years = (periods[-1]["end"] - periods[0]["start"]).days / 365.2425
    assert abs(total_years - 120) < 0.01
    balance = (periods[0]["end"] - chart["local_dt"]).days / 365.2425
    assert 7.6 < balance < 8.0  # about 7 years 9 months
    path = running_path(periods, chart["local_dt"] + datetime.timedelta(days=1))
    assert [p["lord"] for p in path][0] == "Moon" and len(path) == 3


def test_kp_moon(chart):
    lords = kp_lords(chart["grahas"]["Chandra (Moon)"]["lon"])
    assert (lords["Sign Lord"], lords["Star Lord"], lords["Sub Lord"], lords["Sub-Sub Lord"]) == (
        "Saturn",
        "Moon",
        "Rahu",
        "Mercury",
    )


def test_friendship_shapes(chart):
    ft = friendship_tables(chart["grahas"])
    for df in ft.values():
        assert df.shape == (7, 8)


def test_shadbala(chart):
    sb = compute_shadbala(chart, LAT, LON)
    ranks = {p: r["rank"] for p, r in sb["planets"].items()}
    assert sorted(ranks.values()) == list(range(1, 8))
    assert sb["context"]["hora_lord"] == "Mangala (Mars)"


def test_ghatak_and_numerology():
    rows = dict(ghatak_table("Makara").values.tolist())
    assert rows["Bad Yoga"] == "Ganda" and rows["Bad Rasi"] == "Simha"
    assert rows["Bad Planets"] == "Sun, Moon, Mars"
    num = numerology_points(datetime.date(1980, 1, 18))
    assert num["Lucky number (destiny)"].startswith("1 ")
    assert num["Good numbers"] == "1, 2, 3, 9"
    assert num["Good years (age)"] == "18, 27, 36, 45, 54"


def test_transit_runs():
    tr = calculate_transits(
        datetime.datetime(2026, 1, 1, 6, 30, tzinfo=datetime.timezone.utc),
        "Karka",
        "Makara",
        AYANAMSA_OPTIONS[next(iter(AYANAMSA_OPTIONS))],
        swe.MEAN_NODE,
    )
    assert 1 <= tr["saturn_from_moon"] <= 12


def test_coordinates_round_trip():
    assert format_coordinate(LAT, True) == "13N06"
    assert format_coordinate(LON, False) == "77E13"
    with pytest.raises(ValueError):
        parse_coordinate("13E06", True)


def test_india_war_time_zone():
    """India used UTC+06:30 from 1942 to 1945; the automatic time zone must know this."""
    assert timezone_for(LAT, LON) == "Asia/Kolkata"
    kw = dict(birth_time=datetime.time(12, 0), lat=LAT, lon=LON, tz_name="Asia/Kolkata")
    war = calculate_vedic_chart(birth_date=datetime.date(1943, 6, 1), **kw)
    peace = calculate_vedic_chart(birth_date=datetime.date(1950, 6, 1), **kw)
    assert war["utc_offset_str"] == "UTC+06:30"
    assert peace["utc_offset_str"] == "UTC+05:30"


def test_bhava_bala(chart):
    from vedic_engine.shadbala import compute_bhava_bala

    sb = compute_shadbala(chart, LAT, LON)
    rows = compute_bhava_bala(chart, sb, chart["bhava_madhya"])
    assert len(rows) == 12
    assert sorted(r["rank"] for r in rows) == list(range(1, 13))
    assert all(0 <= r["dig"] <= 60 for r in rows)


def test_om_on_lagna_chart(chart):
    from vedic_engine.south_indian_chart import build_south_indian_html

    html = build_south_indian_html(chart["lagna"]["rasi"], chart["d1_placements"], om=True)
    assert "ॐ" in html
    assert "ॐ" not in build_south_indian_html(chart["lagna"]["rasi"], chart["d1_placements"])


def test_banner_has_real_om():
    from vedic_engine.app_style import APP_CSS, HERO_HTML

    assert "ॐ" in APP_CSS and "ॐ" in HERO_HTML
    assert "\x00" not in APP_CSS  # no stray null character (showed as "?950")


def test_every_language_has_every_label():
    from vedic_engine.i18n import _TEXT, GRAHA_LOCAL, LANGUAGES, RASI_LOCAL

    assert len(LANGUAGES) == 5
    for key, values in _TEXT.items():
        assert len(values) == 5, key
    assert all(len(v) == 12 for v in RASI_LOCAL.values())
    assert all(len(v) == 10 for v in GRAHA_LOCAL.values())


def test_rendered_text_translates():
    from vedic_engine.i18n_render import _NAK_LOCAL, _PHRASES, _PLANETS, _WORDS, L, get_lang, set_lang

    for rows in (_PLANETS, _WORDS, _PHRASES):
        assert all(len(r) == 5 for r in rows)
    assert all(len(v) == 27 for v in _NAK_LOCAL.values())
    assert L("Sarvashtakavarga", "kn") == "ಸರ್ವಾಷ್ಟಕವರ್ಗ"
    assert L("🪐 Planet Status", "kn") == "🪐 ಗ್ರಹ ಸ್ಥಿತಿ"
    assert L("Jupiter (Retrograde)", "hi") == "गुरु (वक्री)"
    assert L("Purva Ashadha Pada 2", "ta") == "பூராடம் பாதம் 2"
    assert L("Karka 10°34′", "en") == "Karka 10°34′"
    set_lang("kn")
    try:
        assert get_lang() == "kn" and L("Moon") == "ಚಂದ್ರ"
    finally:
        set_lang("en")


def test_birth_detail_values_translate():
    from vedic_engine.i18n_render import L, month_label
    from vedic_engine.location import clean_address

    assert clean_address("Bangalore Rural, Karnataka, 562110, India") == "Bangalore Rural, Karnataka, India"
    assert L("Dwitiya (45% remaining)", "kn") == "ಬಿದಿಗೆ (45% ಉಳಿದಿದೆ)"
    assert L("Somavara (Monday)", "kn") == "ಸೋಮವಾರ"
    assert L("Lahiri / Chitrapaksha (Default) — 23°35′", "kn") == "ಲಾಹಿರಿ / ಚಿತ್ರಾಪಕ್ಷ — 23°35′"
    assert L("Gold, Copper", "te") == "బంగారం, రాగి"
    assert month_label("Magha", "kn") == "ಮಾಘ" and L("Magha", "kn") == "ಮಘ"


def test_north_indian_chart():
    from vedic_engine.north_indian_chart import build_north_indian_html

    out = build_north_indian_html(
        "Karka", {"Karka": [("Shani (Saturn)", True)], "Simha": [("Surya (Sun)", False)]}, "Rashi (D-1)", om=True
    )
    assert "<svg" in out and "ॐ" in out and "North Indian Chart" in out
    # House 1 (top diamond) shows sign 4 (Karka) in red; house 2 shows sign 5 (Simha)
    assert 'x="200" y="182"' in out and ">4</text>" in out and ">5</text>" in out
    assert "Sa*" in out and "Su" in out
    hi = build_north_indian_html("Karka", {"Karka": [("Shani (Saturn)", False)]}, "Rashi (D-1)", lang="hi")
    assert "उत्तर भारतीय चक्र" in hi


def test_daylight_saving():
    from datetime import datetime as dt

    from vedic_engine.ephemeris import resolve_local_time

    # New York summer: DST on automatically (UTC-4); "no" forces standard time (UTC-5)
    d, h, note = resolve_local_time(dt(1990, 7, 1, 12, 0), "America/New_York")
    assert d.utcoffset().total_seconds() == -4 * 3600 and h == 1 and note == ""
    d, h, _ = resolve_local_time(dt(1990, 7, 1, 12, 0), "America/New_York", dst="no")
    assert d.utcoffset().total_seconds() == -5 * 3600 and h == 0
    # Winter, user says DST was on: +1 hour on standard time
    d, h, _ = resolve_local_time(dt(1990, 1, 1, 12, 0), "America/New_York", dst="yes")
    assert d.utcoffset().total_seconds() == -4 * 3600 and h == 1
    # Clocks went back on 28 Oct 1990: 01:30 happened twice
    _, _, note = resolve_local_time(dt(1990, 10, 28, 1, 30), "America/New_York")
    assert note == "ambiguous"
    # Clocks went forward on 1 Apr 1990: 02:30 never happened
    _, _, note = resolve_local_time(dt(1990, 4, 1, 2, 30), "America/New_York")
    assert note == "nonexistent"
    # India has no DST now; the 1942-45 war time shows as +1 hour
    _, h, _ = resolve_local_time(dt(1980, 1, 18, 18, 40), "Asia/Kolkata")
    assert h == 0
    d, h, _ = resolve_local_time(dt(1943, 6, 1, 12, 0), "Asia/Kolkata")
    assert d.utcoffset().total_seconds() == 6.5 * 3600 and h == 1
    # Manual offset: DST "yes" adds an hour
    d, h, _ = resolve_local_time(dt(1990, 7, 1, 12, 0), "UTC", utc_offset_hours=1.0, dst="yes")
    assert d.utcoffset().total_seconds() == 2 * 3600 and h == 1


def test_predictions(chart):
    from vedic_engine.prediction import (
        AREAS, build_context, cards_html, event_text, predict_month, predict_year, predict_years, stars, summary_rows,
    )

    ctx = build_context(chart, swe.SIDM_LAHIRI, swe.MEAN_NODE)
    m = predict_month(ctx, 2026, 12)
    assert set(m["scores"]) == set(AREAS) and m["path"]
    assert all(1 <= stars(v) <= 5 for v in m["scores"].values())
    y = predict_year(ctx, 2026)
    assert len(y["months"]) == 12
    f = predict_years(ctx, 2026)
    assert len(f["years"]) == 5 and f["events"]
    # Saturn and Jupiter both change sign within 5 years
    kinds = {e[1][0] for e in f["events"]}
    assert "sign" in kinds
    for lang in ("en", "kn", "te", "ta", "hi"):
        out = cards_html(m, lang)
        assert out.count("★") + out.count("☆") == 35
        assert event_text(f["events"][0], lang)
        assert len(summary_rows(y["months"], list(range(12)), lang)) == 12
    assert "Career" in cards_html(m, "en") and "ಆರೋಗ್ಯ" in cards_html(m, "kn")


def test_five_year_from_current_month(chart):
    from vedic_engine.prediction import (
        best_and_care_months, build_context, dasha_spans, period_label, predict_years,
    )

    ctx = build_context(chart, swe.SIDM_LAHIRI, swe.MEAN_NODE)
    # Dec 2026, then 2027, 2028, 2029, 2030
    f = predict_years(ctx, 2026, first_month=12)
    labels = [period_label(y) for y in f["years"]]
    assert labels == ["December 2026", "2027", "2028", "2029", "2030"]
    assert f["years"][0]["month_numbers"] == [12] and len(f["years"][1]["months"]) == 12
    assert all(e[0].year >= 2026 and (e[0].year, e[0].month) >= (2026, 12) for e in f["events"])
    assert period_label(f["years"][0], "kn") == "ಡಿಸೆಂಬರ್ 2026"
    spans = dasha_spans(f["years"][1])
    assert spans and all(" › " in chain for _, chain in spans)
    best, care = best_and_care_months(f["years"][1])
    assert len(best) <= 2 and len(care) <= 2
    assert best_and_care_months(f["years"][0]) == ([], [])


def test_chart_shows_nakshatra_pada_in_given_order():
    from vedic_engine.north_indian_chart import build_north_indian_html
    from vedic_engine.south_indian_chart import build_south_indian_html

    placements = {"Makara": [("Budha (Mercury)", False), ("Surya (Sun)", False), ("Chandra (Moon)", False)]}
    naks = {"Budha (Mercury)": ("Uttara Ashadha", 2), "Surya (Sun)": ("Uttara Ashadha", 3),
            "Chandra (Moon)": ("Shravana", 1), "Lagna (Ascendant)": ("Pushya", 4)}
    for build in (build_south_indian_html, build_north_indian_html):
        out = build("Karka", placements, "Rashi (D-1)", graha_naks=naks)
        assert out.index("Uttara Ashadha-2") < out.index("Uttara Ashadha-3") < out.index("Shravana-1")
        assert "Pushya-4" in out
        kn = build("Karka", placements, "Rashi (D-1)", graha_naks=naks, lang="kn")
        assert "Uttara Ashadha" not in kn


def test_outer_planets_sub_lords_and_bhava_columns(chart):
    from vedic_engine.kp import kp_table

    table = chart["table"]
    for name in ("Uranus", "Neptune", "Pluto"):
        row = table[table["Graha"] == name].iloc[0]
        assert row["Nakshatra"] and 1 <= int(row["Pada"]) <= 4 and row["Nak Lord"]
        assert row["Sub Lord"] and row["Sub-Sub Lord"]
    cols = list(table.columns)
    assert cols.index("Nak Lord") + 1 == cols.index("Sub Lord") and table["Sub Lord"].notna().all()
    assert list(chart["bhava_table"].columns) == ["Bhava", "Bh. Sign", "Bh. Begin", "Sign", "Mid Bhava", "Planets (Chalit)"]
    kp = kp_table(chart["lagna"]["lon"], chart["grahas"], chart["outer_planets"])
    assert {"Uranus", "Neptune", "Pluto"} <= set(kp["Planet"]) and "Pada" in kp.columns


def test_shani_periods(chart):
    from vedic_engine.shani import KINDS, next_up, period_rows, running_now, shani_periods

    res = shani_periods(chart, swe.SIDM_LAHIRI)
    assert chart["grahas"]["Chandra (Moon)"]["rasi"] == "Makara"
    # Makara Moon: Sade Sati from Saturn entering Dhanu (Jan 2017) to leaving Kumbha (Mar 2025),
    # the Jun-Oct 2017 retrograde dip back into Vrischika is joined in
    ss = next(p for p in res["sadesati"] if p["start"].year == 2017)
    assert ss["start"].month == 1 and (ss["end"].year, ss["end"].month) == (2025, 3)
    assert set(ss["phases"]) == {12, 1, 2}
    assert ss["phases"][12][0] == ss["start"] and ss["phases"][2][1] == ss["end"]
    assert all(p["houses"] == [8] for p in res["ashtama"])
    assert all(set(p["houses"]) <= {1, 4, 7, 10} for p in res["kantaka"])
    assert all(set(p["houses"]) <= {6, 8} for p in res["shashtashtama"])
    assert len(res["sadesati"]) >= 3
    today = datetime.date(2023, 6, 1)
    assert any("Sade Sati" in x for x in running_now(res, today, "en"))
    assert next_up(res, today, "en")
    for lang in ("en", "kn", "te", "ta", "hi"):
        for kind, _ in KINDS:
            rows = period_rows(kind, res[kind], today, lang)
            assert rows and all(len(r) == len(rows[0]) for r in rows)


def test_swipe_script_and_hint():
    from vedic_engine.app_style import APP_CSS, SWIPE_JS
    import vedic_engine.i18n_render  # noqa: F401  (adds the hint text)
    from vedic_engine.i18n import t

    assert "touchstart" in SWIPE_JS and "touchend" in SWIPE_JS and "pointerdown" in SWIPE_JS and "__fvaSwipe" in SWIPE_JS
    assert "visibleInnerTabs" in SWIPE_JS and "\\uD83D\\uDD2E" in SWIPE_JS  # Predictions: Monthly, Yearly, 5 Years, Shani
    assert ".fva-swipe-hint" in APP_CSS and "any-pointer: coarse" in APP_CSS
    assert all(t("swipe_hint", lang) for lang in ("en", "kn", "te", "ta", "hi"))


def test_browser_store_locks_with_pin():
    from vedic_engine.browser_store import (
        KEEP_DAYS, lock, make_payload, new_key, read_payload, stored_state, unlock, valid_pin,
    )

    inputs = {"name": "Private Test Name", "birth_date": "1980-01-18", "birth_time": "18:40:00", "lat": 13.1, "lon": 77.2}
    day = datetime.date(2026, 12, 8)
    plain = make_payload(inputs, "English", "south", day)
    key, salt = new_key("4321")
    blob = lock(plain, key, salt, day)
    # The kept text does not show the birth details
    import base64
    import json

    # (long pieces only: a short one can turn up in random text by chance)
    raw = b"".join(base64.b64decode(json.loads(blob)[k]) for k in ("salt", "nonce", "ct"))
    for secret in ("Private Test Name", "1980-01-18", "18:40:00", "birth_date"):
        assert secret not in blob and secret.encode() not in raw, secret
    assert set(json.loads(blob)) == {"v", "saved_on", "salt", "nonce", "ct"}
    assert stored_state(blob, day) == "locked"
    assert stored_state(blob, day + datetime.timedelta(days=KEEP_DAYS + 1)) == "remove"
    assert stored_state(plain, day) == "remove"  # an old copy without a PIN is removed
    assert stored_state("", day) == "none" and stored_state("junk", day) == "remove"
    assert unlock(blob, "1234") is None
    res = unlock(blob, "4321")
    assert res and read_payload(res[0])["inputs"] == inputs and res[1] == key
    assert valid_pin("1234") and valid_pin("12345678")
    assert not valid_pin("123") and not valid_pin("12a4") and not valid_pin("123456789")


def test_mangal_dosha_rules():
    from vedic_engine.mangal import JUPITER, MARS, MOON, VENUS, detail_items, mangal_dosha, summary_text

    def make(mars, jup, lagna="Mesha", moon="Mesha", venus="Mesha"):
        return {"lagna": {"rasi": lagna},
                "grahas": {MARS: {"rasi": mars}, MOON: {"rasi": moon}, VENUS: {"rasi": venus}, JUPITER: {"rasi": jup}}}

    md = mangal_dosha(make("Tula", "Vrishabha"))  # Mars 7th from all three, no cancellation
    assert md["result"] == "md_present" and md["dosha_from"] == ["lagna", "moon", "venus"]
    assert mangal_dosha(make("Tula", "Mesha"))["cancel"] == ["md_c_jup_aspect"]  # Jupiter's 7th aspect
    assert mangal_dosha(make("Tula", "Mesha"))["result"] == "md_cancelled"
    assert "md_c_own" in mangal_dosha(make("Vrischika", "Vrishabha"))["cancel"]  # 8th, but own sign
    assert mangal_dosha(make("Mithuna", "Vrishabha"))["result"] == "md_none"  # 3rd from all
    for lang in ("en", "kn", "te", "ta", "hi"):
        assert summary_text(md, lang) and len(detail_items(md, lang)) == 5
    assert summary_text(md, "en").startswith("Present — from: Lagna (7th)")


def test_bhava_aspect_table():
    from vedic_engine.bhava_aspects import bhava_aspect_table

    df = bhava_aspect_table([10.0, 40.0], {"Surya (Sun)": 10.0, "Chandra (Moon)": 130.5})
    sun = df[(df["Bhava"] == 1) & (df["Graha"] == "Su")] if "Su" in set(df["Graha"]) else df.iloc[:1]
    assert list(df.columns) == ["Bhava", "Graha", "Aspect", "Degree", "Orb", "Weight"]
    assert df.iloc[0]["Aspect"] == "CN" and df.iloc[0]["Weight"] == "1.00"
    assert ((df["Bhava"] == 1) & (df["Aspect"] == "TR")).any()  # 130.5 is 120.5 from 10


def test_location_candidates():
    from vedic_engine.location import _candidates

    c = _candidates("Sunebeda orissa or koraput")
    assert c[0] == "Sunebeda orissa or koraput" and "koraput" in c and "Sunebeda odisha" in c
    assert "Sunabeda orissa or koraput, India" in c or any(x.startswith("Sunabeda") for x in c)
    assert len(c) <= 14


def test_coordinates_typed_in_place_box():
    from vedic_engine.location import coords_from_text

    lat, lon = coords_from_text("18N42 and 82E55")
    assert abs(lat - 18.7) < 1e-9 and abs(lon - (82 + 55 / 60)) < 1e-9
    assert coords_from_text("18.7, 82.9") == (18.7, 82.9)
    assert coords_from_text("Bagepalli, Karnataka") is None


def test_hora_lagna(chart):
    from vedic_engine.special_lagnas import hora_lagna_lon

    # Santhanam's BPHS example: 12 ghatis 30 vighatis (5 hours) after sunrise, Sun at 132 -> Makara 12
    assert abs(hora_lagna_lon(132.0, 5.0) - 282.0) < 1e-9
    # 18 Jan 1980, 18:40, Bangalore: sunrise about 06:45, so nearly 12 signs from the Sun
    hl = chart["special_lagnas"]["hora"]
    sun = chart["grahas"]["Surya (Sun)"]["lon"]
    assert 11.7 < ((hl["lon"] - sun) % 360) / 30 < 12.0
    # Born before sunrise: counted from the previous day's sunrise
    early = calculate_vedic_chart(
        birth_date=datetime.date(1980, 1, 18), birth_time=datetime.time(5, 45), lat=LAT, lon=LON,
        tz_name="Asia/Kolkata", ayanamsa_mode=swe.SIDM_LAHIRI, node_mode=swe.MEAN_NODE, utc_offset_hours=5.5)
    gone = ((early["special_lagnas"]["hora"]["lon"] - early["grahas"]["Surya (Sun)"]["lon"]) % 360) / 30
    assert 10.7 < gone < 11.2  # 23 hours = 23 signs = 11 signs past a full round
    # No sunrise found (polar night): the other two are still shown
    from vedic_engine.special_lagnas import special_lagnas

    polar = special_lagnas(10.0, 100.0, None)
    assert polar["hora"] is None and len(polar["table"]) == 2


def test_sri_and_indu_lagna():
    from vedic_engine.special_lagnas import indu_lagna, sri_lagna_lon

    # Moon halfway through a nakshatra adds 180 degrees
    assert abs(sri_lagna_lon(10.0, 360 / 27 / 2) - 190.0) < 1e-9
    # Lagna Mesha (9th lord Jupiter 10), Moon Karka (9th Meena, Jupiter 10): 20 % 12 = 8 -> 8th sign from Karka (Karka = 1) = Kumbha
    r = indu_lagna("Mesha", "Karka")
    assert r["total"] == 20 and r["count"] == 8 and r["rasi"] == "Kumbha"


def test_pdf_reports(chart):
    from vedic_engine.mangal import detail_items, mangal_dosha, summary_text
    from vedic_engine.pdf_report import build_pdf

    md = mangal_dosha(chart)
    periods = compute_vimshottari_periods(chart["grahas"]["Chandra (Moon)"]["lon"], chart["local_dt"])
    args = ("Test Person", {"Name": "Test Person", "Lagna": chart["lagna"]["rasi"]}, chart,
            summary_text(md, "en"), detail_items(md, "en"), periods)
    one = build_pdf("summary", *args)
    full = build_pdf("full", *args)
    assert one[:5] == b"%PDF-" and full[:5] == b"%PDF-"
    assert one.count(b"/Type /Page\n") + one.count(b"/Type /Page ") >= 1
    assert len(full) > len(one)


def test_complete_pdf(chart):
    from vedic_engine.mangal import detail_items, mangal_dosha, summary_text
    from vedic_engine.pdf_report import build_pdf, complete_sections

    md = mangal_dosha(chart)
    periods = compute_vimshottari_periods(chart["grahas"]["Chandra (Moon)"]["lon"], chart["local_dt"])
    args = ("Test Person", {"Name": "Test Person"}, chart, summary_text(md, "en"), detail_items(md, "en"), periods)
    extras = complete_sections(chart, 13.1, 77.6, datetime.date(1980, 1, 18))
    assert len(extras) >= 12
    full, complete = build_pdf("full", *args), build_pdf("complete", *args, extras)
    assert complete[:5] == b"%PDF-" and len(complete) > 2 * len(full) // 2 and len(complete) > len(full)


def test_complete_pdf_has_predictions(chart):
    from vedic_engine.pdf_report import clean, complete_sections

    titles = [t for t, _ in complete_sections(chart, LAT, LON, datetime.date(1980, 1, 18),
                                             swe.SIDM_LAHIRI, swe.MEAN_NODE, datetime.date(2026, 12, 21))]
    assert any("month by month" in t for t in titles) and any("Shani" in t for t in titles)
    assert any("Transit" in t for t in titles)
    assert clean("★★☆ 🌟Sun — 5°") == "**- Sun - 5°"


def _kannada_pdf_inputs(chart):
    from vedic_engine.mangal import detail_items, mangal_dosha, summary_text
    from vedic_engine.pdf_report import Raw, complete_sections

    md = mangal_dosha(chart)
    periods = compute_vimshottari_periods(chart["grahas"]["Chandra (Moon)"]["lon"], chart["local_dt"])
    details = {"Name": Raw("Test Moon"), "Place": Raw("Bangalore"), "Lagna": f"{chart['lagna']['rasi']} 05°10'00\"",
               "Mangal Dosha": summary_text(md, "kn"), "Kala Sarpa Dosha": "ಇಲ್ಲ"}
    args = ("Test Moon", details, chart, summary_text(md, "kn"), detail_items(md, "kn"), periods)
    extras = complete_sections(chart, LAT, LON, datetime.date(1980, 1, 18), swe.SIDM_LAHIRI, swe.MEAN_NODE,
                               datetime.date(2026, 12, 21), lang="kn")
    return args, extras


def _pages(pdf_bytes):
    import re

    return int(re.search(rb"/Type /Pages[^>]*?/Count (\d+)|/Count (\d+)", pdf_bytes).group(0).split()[-1])


def test_kannada_pdf_builds(chart):
    from vedic_engine.pdf_report import build_pdf

    args, extras = _kannada_pdf_inputs(chart)
    one = build_pdf("summary", *args, lang="kn")
    full = build_pdf("full", *args, lang="kn")
    complete = build_pdf("complete", *args, extras, lang="kn")
    for data in (one, full, complete):
        assert data[:5] == b"%PDF-" and b"NotoSansKannada" in data and b"Helvetica" not in data
    assert _pages(one) == 1
    assert 2 <= _pages(full) < _pages(complete) <= 40


def test_kannada_pdf_has_no_english_or_missing_letters(chart, monkeypatch):
    import re

    from vedic_engine import pdf_report

    printed = []
    original = pdf_report._Pdf.txt

    def spy(self, x):
        out = original(self, x)
        if x not in ("Test Moon", "Bangalore"):
            printed.append(out)
        return out

    monkeypatch.setattr(pdf_report._Pdf, "txt", spy)
    args, extras = _kannada_pdf_inputs(chart)
    from vedic_engine.remedies import REMEDY, remedy_rows

    rows = remedy_rows([(p, ["Debilitated"]) for p in REMEDY], "kn")
    pdf_report.build_pdf("complete", *args, extras, lang="kn", remedies=rows)
    assert not [p for p in printed if "?" in p][:5]
    allowed = {"UTC", "AM", "PM", "D", "N", "S", "E", "W", "AK", "AmK", "BK", "MK", "PK", "GK", "DK", "PiK", "KP"}
    aspects = {"CN", "OP", "TR", "SQ", "SX", "SS", "NN", "QI", "SSQ", "QC", "BQ"}
    left = {w for p in printed for w in re.findall(r"[A-Za-z]+", p)} - allowed - aspects
    assert not left, " ".join(sorted(left))


def test_kannada_yoga_sentences():
    from vedic_engine.pdf_kannada import to_kannada

    for text in (
        "Mars is own sign in Mesha, house 10 (a kendra).",
        "Jupiter is in house 4 from the Moon. (Jupiter is combust and debilitated, so the yoga is weakened)",
        "Sun and Mercury together in Makara, house 7.",
        "Mars rules houses 10 (kendra) and 5 (trikona); placed in house 2. (Mars is debilitated, so the yoga is weakened)",
        "Lord of 1, 4 (Moon) and lord of 5 (Mars) are in sign exchange.",
        "Lord of house 6 (Jupiter) is placed in house 8.",
        "Debilitated Mars: Moon (lord of Karka) is in a kendra from Lagna or Moon; Saturn (lord of its exaltation sign) "
        "is in a kendra from Lagna or Moon; Jupiter (exalted in Karka) is in a kendra from Lagna or Moon.",
        "Ruchaka Yoga (Pancha Mahapurusha)", "Bhadra Yoga (Pancha Mahapurusha)", "Hamsa Yoga (Pancha Mahapurusha)",
        "Malavya Yoga (Pancha Mahapurusha)", "Shasha Yoga (Pancha Mahapurusha)", "Gaja Kesari Yoga",
        "Budha-Aditya Yoga", "Chandra-Mangala Yoga", "Yogakaraka Planet", "Dharma-Karmadhipati Raja Yoga",
        "Kendra-Trikona Raja Yoga", "Harsha Viparita Raja Yoga", "Sarala Viparita Raja Yoga",
        "Vimala Viparita Raja Yoga", "Neecha Bhanga Raja Yoga",
    ):
        out = to_kannada(text)
        assert not any("a" <= c.lower() <= "z" for c in out), (text, out)


def test_kannada_letters_join():
    """ಕ್ಷ, ತ್ರ and similar must be drawn as joined letters, also in a cell that begins with Latin text."""
    from vedic_engine.pdf_report import _Pdf

    pdf = _Pdf("kn")
    text = "D-9 ನಕ್ಷತ್ರ"
    glyphs, _ = pdf.current_font.perform_harfbuzz_shaping(text, 10, pdf.text_shaping)
    assert len(glyphs) < len(text) and all(g.codepoint != 0 for g in glyphs)


def test_kannada_ghatak_for_every_moon_sign():
    from vedic_engine.constants import RASIS
    from vedic_engine.ghatak import favourable_table
    from vedic_engine.i18n_render import month_label
    from vedic_engine.pdf_kannada import to_kannada

    left = set()
    for rasi in RASIS:
        values = list(ghatak_table(rasi)["Value"])
        values[0] = month_label(values[0], "kn")
        fav = favourable_table(rasi, rasi)
        for v in values + [x for row in fav.astype(str).values.tolist() for x in row]:
            out = to_kannada(v)
            if any("a" <= c.lower() <= "z" for c in out):
                left.add(out)
    assert month_label("Magha", "kn") == "ಮಾಘ"
    assert not left, " | ".join(sorted(left))


def test_jyotirlinga_for_every_sign():
    from vedic_engine.constants import RASIS
    from vedic_engine.jyotirlinga import TEMPLES, suggestions, temple_for

    assert len(TEMPLES) == 12 and all(len(names) == len(places) == 5 for names, places in TEMPLES)
    assert [temple_for(r)[0] for r in RASIS] == [
        "Rameshwaram", "Somnath", "Nageshwar", "Omkareshwar", "Vaidyanath", "Mallikarjuna",
        "Mahakaleshwar", "Grishneshwar", "Kashi Vishwanath", "Bhimashankar", "Kedarnath", "Trimbakeshwar"]
    assert temple_for("Makara", "kn")[0] == "ಭೀಮಾಶಂಕರ"
    assert suggestions("Mesha", "Mesha") == [("jl_both", "Mesha")]
    assert [s for _, s in suggestions("Makara", "Karka")] == ["Makara", "Karka"]


@pytest.mark.parametrize("lang", ["en", "kn"])
def test_pdf_summary_with_jyotirlinga_fits_one_page(chart, monkeypatch, lang):
    from vedic_engine import pdf_report
    from vedic_engine.mangal import detail_items, mangal_dosha, summary_text

    ends, printed = [], []
    original_output, original_txt = pdf_report._Pdf.output, pdf_report._Pdf.txt

    def output(self, *a, **k):
        ends.append(self.get_y())
        return original_output(self, *a, **k)

    def txt(self, x):
        printed.append(original_txt(self, x))
        return printed[-1]

    monkeypatch.setattr(pdf_report._Pdf, "output", output)
    monkeypatch.setattr(pdf_report._Pdf, "txt", txt)
    md = mangal_dosha(chart)
    periods = compute_vimshottari_periods(chart["grahas"]["Chandra (Moon)"]["lon"], chart["local_dt"])
    details = {k: "Some value" for k in (
        "Gender", "Date of Birth", "Time of Birth", "Age", "Latitude", "Longitude", "Time Zone", "Lagna",
        "Rashi (Moon Sign)", "Sun Sign (sidereal)", "Janma Nakshatra")}
    details = {"Name": pdf_report.Raw("A Fairly Long Test Person Name"), **details,
               "Place": pdf_report.Raw("Bagepalli, Bagepalli taluk, Chikkaballapura, Karnataka, India"),
               "Mangal Dosha": summary_text(md, lang), "Kala Sarpa Dosha": "-"}
    pdf_report.build_pdf("summary", "Test", details, chart, summary_text(md, lang), detail_items(md, lang), periods,
                         lang=lang)
    assert ends[0] <= 286, ends  # the footer starts at 287 mm
    assert any(("Bhimashankar" if lang == "en" else "ಭೀಮಾಶಂಕರ") in p for p in printed)


def test_ishta_devata_rule():
    from vedic_engine.constants import RASIS
    from vedic_engine.jaimini import KARAKA_PLANETS
    from vedic_engine.remedies import ishta_devata, ishta_planet

    # The Sun is Atmakaraka (28°) with Karakamsha Mesha, so the 12th is Meena
    g = {p: {"lon": 5.0 + i, "d9_rasi": "Simha"} for i, p in enumerate(KARAKA_PLANETS)}
    g["Rahu (North Node)"] = {"lon": 3.0, "d9_rasi": "Tula"}
    g["Ketu (South Node)"] = {"lon": 183.0, "d9_rasi": "Mesha"}
    g["Surya (Sun)"] = {"lon": 28.0, "d9_rasi": "Mesha"}
    assert ishta_planet(g) == "Guru (Jupiter)"  # empty Meena: its lord
    g["Chandra (Moon)"]["d9_rasi"] = "Meena"
    assert ishta_devata(g)[0].startswith("Gauri")
    g["Shukra (Venus)"]["d9_rasi"] = "Meena"  # exalted there, so it comes before the Moon
    assert ishta_devata(g) == ("Lakshmi", "Om Mahalakshmyai Namah")
    g["Surya (Sun)"]["d9_rasi"] = RASIS[7]  # 12th = Tula, with Rahu
    assert ishta_devata(g, "kn")[0] == "ದುರ್ಗಾ"


def test_remedies(chart):
    from vedic_engine.remedies import ISHTA, NORTH, REMEDY, SOUTH_2, find_doshas, remedies_html, remedy_rows

    assert set(REMEDY) == set(SOUTH_2) == set(NORTH) == set(ISHTA)
    assert all(len(x) == 5 for table in (SOUTH_2, NORTH) for x in table.values())

    assert all(len(x) == 5 for table in (ISHTA, REMEDY) for texts in table.values() for x in texts)
    # Moon in Makara: Sade Sati ran until 29-03-2025; Mangal Dosha is cancelled in this chart
    running = dict(find_doshas(chart, swe.SIDM_LAHIRI, datetime.date(2024, 1, 1)))
    assert running["Shani (Saturn)"] == ["sh_sadesati"] and "Mangala (Mars)" not in running
    later = dict(find_doshas(chart, swe.SIDM_LAHIRI, datetime.date(2026, 12, 23)))
    assert "Shani (Saturn)" not in later
    # Guru Mahadasha with Rahu Antardasha at the end of 2026; Rahu Mahadasha in 2000; Ketu Antardasha never shows as Rahu
    assert later["Rahu (North Node)"] == ["Antardasha"] and "Ketu (South Node)" not in later
    assert "Mahadasha" in dict(find_doshas(chart, swe.SIDM_LAHIRI, datetime.date(2000, 1, 1)))["Rahu (North Node)"]
    guru, kuja = remedy_rows([("Guru (Jupiter)", ["Debilitated"]), ("Mangala (Mars)", ["md_title"])])
    assert "Raghavendra" in guru[2] and "Guruvayur" in guru[3] and "Shirdi" in guru[4] and "Durga" in kuja[2]
    ketu = remedy_rows([("Ketu (South Node)", ["Mahadasha"])])[0]
    assert ketu[0].startswith("Ketu") and "Patala Ganapati" in ketu[3] and "Chintaman" in ketu[4]
    rows = remedy_rows([("Shani (Saturn)", ["sh_sadesati"]), ("Mangala (Mars)", ["md_title", "Debilitated"])])
    assert rows[0][0] == "Sade Sati" and "Hanuman Chalisa" in rows[0][2] and "Debilitated" in rows[1][0]
    assert "✅" in remedies_html([]) and "Thirunallar" in remedies_html([("Shani (Saturn)", ["sh_sadesati"])])


def test_kundli_file_names_are_easy_to_find():
    from vedic_engine.kundli_file import file_name

    assert file_name("Asha Rao", "1980-01-18", "Full", "pdf") == "Kundli_Asha_Rao_1980-01-18_Full.pdf"
    assert file_name("ಕೃಷ್ಣ", "1980-01-18", "Summary", "pdf") == "Kundli_ಕೃಷ್ಣ_1980-01-18_Summary.pdf"
    assert file_name("../a:b", "1980-01-18", "Saved", "json") == "Kundli_a_b_1980-01-18_Saved.json"
    assert file_name("", "1980-01-18", "Full", "pdf") == "Kundli_1980-01-18_Full.pdf"
    assert "__" not in file_name("a" * 59 + " bcd", "1980-01-18", "Full", "pdf")


def test_pdf_can_be_opened_again():
    import io
    import json

    from fpdf import FPDF
    from pypdf import PdfReader

    from vedic_engine.kundli_file import FILE_APP, add_to_pdf, read_kundli_file

    pdf = FPDF()
    pdf.add_page()
    plain = bytes(pdf.output())
    inputs = {"name": "ಕೃಷ್ಣ", "birth_date": "1980-01-18", "pincode": "560001", "lat": 13.1,
              "address": "Bengaluru, Karnataka, 560001, India", "city_query": "Bengaluru" + " x" * 400}
    out = add_to_pdf(plain, inputs)
    assert len(PdfReader(io.BytesIO(out), strict=True).pages) == 1  # still a proper PDF
    assert b"%%EOF" in out[-20:] and b"startxref" in out[-60:]
    saved = read_kundli_file(out)["inputs"]
    assert saved["name"] == "ಕೃಷ್ಣ" and saved["lat"] == 13.1
    assert "560001" not in json.dumps(saved)
    # The place is the printed one, and its coordinates stay fixed when the details are edited later
    assert saved["city_query"] == saved["address"] == "Bengaluru, Karnataka, India" and saved["coords_source"] == "manual"
    for typed in ("Bengaluru 560001", "Bengaluru - 560 001", "560001, Bengaluru", "Bengaluru560001", "Bengaluru, PIN: 560001"):
        again = read_kundli_file(add_to_pdf(plain, {**inputs, "address": typed, "city_query": typed, "pincode": ""}))["inputs"]
        assert again["address"] == again["city_query"] == "Bengaluru", typed
    uk = read_kundli_file(add_to_pdf(plain, {**inputs, "address": "London sw1a 1aa, UK", "pincode": "SW1A 1AA"}))["inputs"]
    assert uk["address"] == "London, UK"
    assert read_kundli_file(json.dumps({"app": FILE_APP, "inputs": inputs}).encode())["inputs"] == inputs
    for bad in (plain, b"", b"hello", b"[]", b'{"app": "other", "inputs": {}}', b"%PDF-1.4 %FVA-KUNDLI:"):
        assert read_kundli_file(bad) is None


def test_arudha_varnada_and_points():
    from vedic_engine.lagnas import arudha, bhrigu_bindu_lon, pranapada_lon, varnada

    # Mesha house: lord in the 3rd -> 5th; own sign or 7th -> 10th; 4th or 10th -> 4th
    assert [arudha(0, s) for s in (2, 0, 6, 3, 9)] == [4, 9, 9, 3, 3]
    # Published example: Lagna Karka, Hora Lagna Meena -> Mithuna
    assert varnada(3, 11) == 2
    assert varnada(4, 0) == 5  # Simha 5 + Mesha 1 = 6, from Mesha: Kanya
    assert {varnada(a, b) for a in range(12) for b in range(12)} == set(range(12))
    # Sun at Mesha 15 (movable), 85 vighatis (34 minutes) after sunrise -> Tula 5
    assert abs(pranapada_lon(15.0, 34 / 60) - 185.0) < 1e-6
    assert abs(pranapada_lon(45.0, 0) - 285.0) < 1e-6 and abs(pranapada_lon(75.0, 0) - 195.0) < 1e-6
    assert bhrigu_bindu_lon(350.0, 10.0) == 0.0 and bhrigu_bindu_lon(10.0, 350.0) == 180.0


def test_all_32_lagnas(chart):
    from vedic_engine.lagnas import GROUPS, INFO, lagna_at, natal_lagnas

    assert len(INFO) == 32 and sum(len(k) for _, k in GROUPS) == 30
    assert all(len(part) == 5 and all(part) for v in INFO.values() for part in v)
    got = natal_lagnas(chart)
    assert set(got) == set(INFO) - {"prashna", "muhurta"}
    assert got["janma"]["rasi"] == "Karka" and got["janma"]["house"] == 1
    assert got["chandra"]["rasi"] == got["surya"]["rasi"] == "Makara" and got["chandra"]["house"] == 7
    assert got["paka"] == got["chandra"]  # Karka is ruled by the Moon
    assert got["a1"]["rasi"] == "Mesha"  # Moon in the 7th from Karka: the 10th from Karka
    assert got["karakamsha"]["rasi"] == got["swamsha"]["rasi"] == "Tula"
    hl = chart["special_lagnas"]["hora"]
    assert got["hora"]["rasi"] == hl["rasi"] and got["hora"]["degree"] == hl["degree"]
    assert got["dashamsha"]["rasi"] == chart["varga_charts"]["D-10"]["lagna_rasi"]
    # The Lagna of a moment agrees with the birth chart's own Lagna
    assert abs(lagna_at(chart["local_dt"], LAT, LON, swe.SIDM_LAHIRI) - chart["lagna"]["lon"]) < 1e-6
    # No sunrise: the six that need it are left out
    polar = natal_lagnas({**chart, "special_lagnas": {**chart["special_lagnas"], "sunrise": None}})
    assert set(got) - set(polar) == {"bhava", "hora", "ghati", "vighati", "pranapada", "varnada"}


def test_shashtiamsha_devate(chart):
    from vedic_engine.shashtiamsha import ORDER, devate_name, devate_number, devate_table, nature, reference_table
    from vedic_engine.vargas import varga_rasi

    assert len(ORDER) == 60
    assert [sum(nature(n) == k for n in range(1, 61)) for k in ("Benefic", "Malefic", "Mixed")] == [32, 27, 1]
    # 11 deg 10 min: Vishnu in Simha (odd), Amrita in Kanya (even)
    simha, kanya = 120 + 11 + 1 / 6, 150 + 11 + 1 / 6
    assert devate_name(devate_number(simha)) == "Vishnu" and varga_rasi(simha, 60) == "Mithuna"
    assert devate_name(devate_number(kanya)) == "Amrita"
    # Published example: Kanya 28 deg 42 min is Deva and goes to Mithuna
    assert devate_name(devate_number(178.7)) == "Deva" and varga_rasi(178.7, 60) == "Mithuna"
    assert devate_number(0) == 1 and devate_number(29.99) == 60 and devate_number(30) == 60 and devate_number(59.99) == 1
    ref = reference_table("kn")
    assert ref.loc[22, "Odd signs"] == "11°00' - 11°30'" and ref.loc[22, "Even signs"] == "18°30' - 19°00'"
    table = devate_table(chart, "kn")
    assert len(table) == 10
    d60 = chart["varga_charts"]["D-60"]
    assert table.loc[0, "D-60 Sign"] == d60["lagna_rasi"]
    placed = {label: rasi for rasi, items in d60["placements"].items() for label, _ in items}
    assert all(placed[r["Planet"]] == r["D-60 Sign"] for _, r in table.iloc[1:].iterrows())
