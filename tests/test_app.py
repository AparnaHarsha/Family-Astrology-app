"""Run the whole Streamlit app headless: generate a chart and render every tab."""

import datetime

from streamlit.testing.v1 import AppTest


def _generate(at):
    button = next(b for b in at.button if b.label.startswith("Generate"))
    return button.click().run()


def test_app_generates_and_renders_all_tabs():
    at = AppTest.from_file("../streamlit_app.py", default_timeout=120).run()
    assert not at.exception

    at.number_input(key="birth_year").set_value(1980)
    at.selectbox(key="birth_month").set_value(1)
    at.number_input(key="birth_day").set_value(18)
    at.time_input[0].set_value(datetime.time(18, 40))
    at.selectbox(key="f_gender").set_value("female")
    at = _generate(at)

    assert not at.exception, at.exception
    assert not at.error, [e.value for e in at.error]
    kundli = at.session_state["kundli"]
    chart = kundli["chart"]
    assert chart["lagna"]["rasi"] == "Karka"
    assert chart["utc_offset_str"] == "UTC+05:30"  # found automatically, no manual offset
    assert len(at.tabs) >= 14
    # After generating, the details box folds and its label changes
    assert any(e.label.startswith("✏️") for e in at.expander)
    assert any("ॐ" in m.value and "<table" in m.value for m in at.markdown)  # Om on the Lagna chart
    # Grahas in a house follow nakshatra and pada order: Makara has Mercury (U.Ashadha 2), Sun (U.Ashadha 3), Moon (Shravana 1)
    d1 = next(m.value for m in at.markdown if "ॐ" in m.value and "<table" in m.value)
    # (order checked by each graha's colour: Mercury, Sun, Moon); nakshatra names are not shown
    assert d1.index("#15803d") < d1.index("#d97706") < d1.index("#0e7490")
    assert "Uttara Ashadha" not in d1
    # Navamsha also carries the Om, in its own lotus theme
    assert any("ॐ" in m.value and "#f8dcea" in m.value for m in at.markdown)
    # Degrees of the Lagna and all grahas: one horizontal strip
    strip = next(m.value for m in at.markdown if "fva-degree-strip" in m.value)
    assert strip.count("<div title=") == 13 and "auto-fit" in strip and "Karka" in strip
    # Adi / Madhya / Antya columns under the D-3 chart
    assert any("fva-drekkana" in m.value and "Narada" in m.value for m in at.markdown)
    # Hora (D-2) chart on the Charts tab: every graha sits in the Sun's or the Moon's Hora, once
    assert any("Hora (D-2)" in m.value and "<table" in m.value for m in at.markdown)
    hora = [m.value for m in at.markdown if m.value.startswith(("**☀️ Sun's Hora", "**🌙 Moon's Hora"))]
    assert len(hora) == 2 and all(sum(g in h for h in hora) == 1 for g in chart["grahas"])
    assert any(m.value.startswith("**🌅 Hora Lagna:**") for m in at.markdown)
    # 32 Lagnas: 30 from the birth chart, then Prashna and Muhurta for a chosen moment
    assert sum(m.value.count("border-left:4px solid #c2410c") for m in at.markdown if "fva-lagnas" in m.value) == 32
    at = at.button(key="lg_ask").click().run()
    at.date_input[-1 if "lg_date" in str(at.date_input[-1].key) else 0].set_value(datetime.date(2027, 1, 14))
    next(w for w in at.time_input if "lg_time" in str(w.key)).set_value(datetime.time(9, 30))
    at = at.run()
    assert not at.exception, at.exception
    moment = next(m.value for m in at.markdown if "Muhurta Lagna" in m.value and "fva-lagnas" in m.value)
    assert "14-01-2027 09:30" in moment and moment.count("font-size:17px") == 2
    # Jyotirlinga: Moon in Makara, Lagna Karka
    temple = next(m.value for m in at.markdown if "fva-jyotirlinga" in m.value)
    assert temple.index("Bhimashankar") < temple.index("Omkareshwar")
    assert any("matter of faith" in c.value for c in at.caption)
    assert any("fva-ishta" in m.value and "Om " in m.value for m in at.markdown)
    assert any("fva-remedies" in m.value for m in at.markdown)
    assert any("no costly pooja" in c.value for c in at.caption)
    # Predictions tab: monthly, yearly and 5-year cards
    page = " ".join(m.value for m in at.markdown)
    assert "Career &amp; work" in page or "Career & work" in page
    assert "Month by month" in page and "Year by year" in page
    assert "Detailed prediction" in page and any(r.key == "pr_5yr_pick" for r in at.radio)
    at.radio(key="pr_5yr_pick").set_value(2)
    at = at.run()
    assert not at.exception, at.exception
    # Manual start: March 2020 to the end of 2024
    at.radio(key="pr_5yr_mode").set_value("manual")
    at = at.run()
    at.selectbox(key="pr_5yr_month").set_value(3)
    at.selectbox(key="pr_5yr").set_value(2020)
    at = at.run()
    assert not at.exception, at.exception
    assert any("March" in str(o) and "2020" in str(o) for o in at.radio(key="pr_5yr_pick").options)
    at.radio(key="pr_5yr_mode").set_value("auto")
    at = at.run()
    page = " ".join(m.value for m in at.markdown)
    assert "fva-swipe-hint" in page
    for word in ("Female", "Age", "Balance Dasha at Birth", "Mangal Dosha", "Mars from Venus", "Kala Sarpa", "house from Lagna", "Sri Lagna", "Indu Lagna", "Current Mahadasha"):
        assert word in page, word
    # Keep the kundli on this device with a PIN
    at.text_input(key="keep_pin").set_value("2468")
    at.text_input(key="keep_pin2").set_value("2468")
    at = next(b for b in at.button if "Lock and keep" in b.label).click().run()
    assert not at.exception, at.exception
    assert at.session_state["store_key"] and at.session_state["kundli"]
    assert any(b.key == "forget_saved" for b in at.button)
    assert at.session_state["f_city"]  # boxes keep their values
    assert "Sade Sati" in page and "Ashtama Shani" in page and "Shashtashtama Shani" in page

    # North Indian chart style
    at.selectbox(key="chart_style").set_value("north")
    at = at.run()
    assert not at.exception, at.exception
    assert any("<svg" in m.value and "ॐ" in m.value for m in at.markdown)
    assert any(b.label.startswith("Generate North Indian") for b in at.button)
    assert any("North Indian Horoscope" in h.value for h in at.subheader)
    at.selectbox(key="chart_style").set_value("south")
    at = at.run()

    # Switch every language: the page must still render, with local sign names in the charts
    expected = {"ಕನ್ನಡ (Kannada)": "ಕರ್ಕಾಟಕ", "తెలుగు (Telugu)": "కర్కాటకం", "தமிழ் (Tamil)": "கடகம்", "हिन्दी (Hindi)": "कर्क"}
    for language, karka in expected.items():
        at.selectbox(key="ui_language").set_value(language)
        at = at.run()
        assert not at.exception, (language, at.exception)
        assert any(karka in m.value for m in at.markdown), language
        if language.startswith("ಕನ್ನಡ"):
            page = " ".join(m.value for m in at.markdown)
            for word in ("ಗ್ರಹ ಸ್ಥಿತಿ", "ಸರ್ವಾಷ್ಟಕವರ್ಗ", "ಜನ್ಮ ವಿವರಗಳು", "ಷಡ್ಬಲ", "ಉತ್ತರ", "ಪೂರ್ವ", "ಆರೋಗ್ಯ"):
                assert word in page, word
            assert "Sarvashtakavarga" not in page and "Kakshya" not in page and "Pinda" not in page
            assert "ಷಷ್ಟ್ಯಂಶ (D-60) ದೇವತೆಗಳು" in page and "ಪೂರ್ಣಚಂದ್ರ" in page
            assert "ಶೋಧ್ಯ ಪಿಂಡ" in page and "ಕಕ್ಷ್ಯಾಧಿಪತಿ" in page
            assert at.session_state["pdf_cache"][0].endswith("kn")
            assert b"NotoSansKannada" in at.session_state["pdf_cache"][1]["complete"]
    assert not any("PDF could not be prepared" in c.value for c in at.caption)

    # Every downloaded PDF can be opened again, without the postal code
    from vedic_engine.kundli_file import read_kundli_file

    for pdf in at.session_state["pdf_cache"][1].values():
        saved = read_kundli_file(pdf)["inputs"]
        assert saved["birth_date"] == "1980-01-18" and saved["birth_time"] == "18:40:00" and "pincode" not in saved

    # Start a new kundli: the old one closes, the boxes are empty again, the PIN-kept copy can still be unlocked
    at.selectbox(key="ui_language").set_value("English")
    at.text_input(key="f_name").set_value("Someone Private")
    at = at.run()
    at = at.button(key="new_kundli").click().run()
    assert not at.exception, at.exception
    assert "kundli" not in at.session_state and "store_key" not in at.session_state and "pdf_cache" not in at.session_state
    assert at.text_input(key="f_name").value == "" and at.selectbox(key="f_gender").value is None
    assert at.number_input(key="birth_year").value != 1980
    assert not any(b.key == "new_kundli" for b in at.button)
    # The button stays at the top with no kundli open, and clears whatever was typed
    at.text_input(key="f_name").set_value("Another Person")
    at.number_input(key="birth_year").set_value(1975)
    at = at.button(key="new_kundli_empty").click().run()
    assert not at.exception, at.exception
    assert at.text_input(key="f_name").value == "" and at.number_input(key="birth_year").value != 1975
    assert any("Ready for a new kundli" in s.value for s in at.success)
    assert any(t.key == "unlock_pin" for t in at.text_input)
    at.number_input(key="birth_year").set_value(1990)
    at.selectbox(key="birth_month").set_value(5)
    at.number_input(key="birth_day").set_value(5)
    at.time_input[0].set_value(datetime.time(6, 30))
    at = _generate(at)
    assert not at.exception, at.exception
    assert at.session_state["kundli"]["inputs"]["birth_date"] == "1990-05-05"
    assert "store_key" not in at.session_state  # the new person's details are not kept unless asked


def test_drekkana_columns_in_all_five_languages():
    from vedic_engine.drekkana import text
    from vedic_engine.i18n import LANGUAGES

    at = AppTest.from_file("../streamlit_app.py", default_timeout=120).run()
    at = _generate(at)
    for name, lang in LANGUAGES.items():
        at = at.selectbox(key="ui_language").set_value(name).run()
        assert not at.exception, at.exception
        page = next(m.value for m in at.markdown if "fva-drekkana" in m.value)
        assert text("heading", lang) in page and text("note", lang) in page
