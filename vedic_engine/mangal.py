"""Mangal (Kuja) Dosha, the common South Indian way.

Mars in the 1st, 2nd, 4th, 7th, 8th or 12th house counted from the Lagna, the Moon and Venus.
The dosha is treated as cancelled by these classical exceptions:
  - Mars in its own sign (Mesha, Vrischika) or exalted (Makara)
  - Mars together with Jupiter, or aspected by Jupiter (Jupiter's 5th, 7th and 9th aspects)
  - Mars from the Lagna in these sign-house pairs: 2nd in Mithuna/Kanya, 4th in Mesha/Vrischika,
    7th in Makara/Karka, 8th in Dhanu/Meena, 12th in Vrishabha/Tula
"""

from __future__ import annotations

from .constants import RASIS
from .i18n import _TEXT, t

MARS, MOON, VENUS, JUPITER = "Mangala (Mars)", "Chandra (Moon)", "Shukra (Venus)", "Guru (Jupiter)"
DOSHA_HOUSES = (1, 2, 4, 7, 8, 12)
_OWN_OR_EXALTED = ("Mesha", "Vrischika", "Makara")
_HOUSE_SIGN_EXCEPTIONS = {
    2: ("Mithuna", "Kanya"),
    4: ("Mesha", "Vrischika"),
    7: ("Makara", "Karka"),
    8: ("Dhanu", "Meena"),
    12: ("Vrishabha", "Tula"),
}


def _house(from_sign: str, to_sign: str) -> int:
    return (RASIS.index(to_sign) - RASIS.index(from_sign)) % 12 + 1


def mangal_dosha(chart: dict) -> dict:
    """{'from': {'lagna'|'moon'|'venus': house}, 'dosha_from': [...], 'cancel': [reason keys], 'result': key}"""
    mars = chart["grahas"][MARS]["rasi"]
    refs = {
        "lagna": chart["lagna"]["rasi"],
        "moon": chart["grahas"][MOON]["rasi"],
        "venus": chart["grahas"][VENUS]["rasi"],
    }
    houses = {ref: _house(sign, mars) for ref, sign in refs.items()}
    dosha_from = [ref for ref, h in houses.items() if h in DOSHA_HOUSES]

    cancel = []
    if dosha_from:
        if mars in _OWN_OR_EXALTED:
            cancel.append("md_c_own" if mars != "Makara" else "md_c_exalted")
        jup = chart["grahas"][JUPITER]["rasi"]
        jh = _house(jup, mars)
        if jh == 1:
            cancel.append("md_c_jup_with")
        elif jh in (5, 7, 9):
            cancel.append("md_c_jup_aspect")
        if mars in _HOUSE_SIGN_EXCEPTIONS.get(houses["lagna"], ()):
            cancel.append("md_c_sign")

    if not dosha_from:
        result = "md_none"
    elif cancel:
        result = "md_cancelled"
    else:
        result = "md_present"
    return {"houses": houses, "dosha_from": dosha_from, "cancel": cancel, "result": result}


def _ordinal(n: int, lang: str) -> str:
    from .prediction import _ordinal as ordinal

    return ordinal(n, lang)


def summary_text(md: dict, lang: str = "en") -> str:
    """One line for the birth details table."""
    text = t(md["result"], lang)
    if md["dosha_from"]:
        where = ", ".join(
            f"{t('md_' + ref, lang)} ({_ordinal(md['houses'][ref], lang)})" for ref in md["dosha_from"]
        )
        text += f" — {t('md_from', lang)}: {where}"
    return text


def detail_items(md: dict, lang: str = "en") -> dict:
    """Rows for the Mangal Dosha card: Mars's house from each reference, cancellations and result."""
    items = {}
    for ref in ("lagna", "moon", "venus"):
        h = md["houses"][ref]
        mark = t("md_yes", lang) if h in DOSHA_HOUSES else t("md_no", lang)
        items[t("md_mars_from_" + ref, lang)] = f"{_ordinal(h, lang)} — {mark}"
    if md["dosha_from"]:
        items[t("md_cancel_title", lang)] = "; ".join(t(c, lang) for c in md["cancel"]) or t("md_no_cancel", lang)
    items[t("md_result", lang)] = t(md["result"], lang)
    return items


_TEXT.update({
    "md_title": ("Mangal (Kuja) Dosha", "ಕುಜ ದೋಷ (ಮಂಗಳ ದೋಷ)", "కుజ దోషం (మంగళ దోషం)", "செவ்வாய் தோஷம்",
                 "मंगल दोष"),
    "md_note": ("Mars in the 1st, 2nd, 4th, 7th, 8th or 12th house from the Lagna, the Moon or Venus, "
                "with the classical cancellations.",
                "ಲಗ್ನ, ಚಂದ್ರ ಅಥವಾ ಶುಕ್ರನಿಂದ 1, 2, 4, 7, 8, 12ನೇ ಮನೆಯಲ್ಲಿ ಕುಜ; ಶಾಸ್ತ್ರೀಯ ಪರಿಹಾರ ನಿಯಮಗಳೊಂದಿಗೆ.",
                "లగ్నం, చంద్రుడు లేదా శుక్రుని నుండి 1, 2, 4, 7, 8, 12వ ఇంట కుజుడు; శాస్త్రీయ మినహాయింపులతో.",
                "லக்னம், சந்திரன் அல்லது சுக்கிரனிலிருந்து 1, 2, 4, 7, 8, 12-ஆம் வீட்டில் செவ்வாய்; பாரம்பரிய விலக்குகளுடன்.",
                "लग्न, चंद्र या शुक्र से 1, 2, 4, 7, 8, 12वें भाव में मंगल; शास्त्रीय परिहार नियमों के साथ।"),
    "md_present": ("Present", "ಇದೆ", "ఉంది", "உள்ளது", "है"),
    "md_none": ("Not present", "ಇಲ್ಲ", "లేదు", "இல்லை", "नहीं है"),
    "md_cancelled": ("Present but cancelled", "ಇದೆ, ಆದರೆ ಪರಿಹಾರವಾಗಿದೆ", "ఉంది, కానీ రద్దయింది",
                     "உள்ளது, ஆனால் விலக்கு பெற்றது", "है, पर निरस्त"),
    "md_from": ("from", "ಇಂದ", "నుండి", "இலிருந்து", "से"),
    "md_lagna": ("Lagna", "ಲಗ್ನ", "లగ్నం", "லக்னம்", "लग्न"),
    "md_moon": ("Moon", "ಚಂದ್ರ", "చంద్రుడు", "சந்திரன்", "चंद्र"),
    "md_venus": ("Venus", "ಶುಕ್ರ", "శుక్రుడు", "சுக்கிரன்", "शुक्र"),
    "md_mars_from_lagna": ("Mars from Lagna", "ಲಗ್ನದಿಂದ ಕುಜ", "లగ్నం నుండి కుజుడు", "லக்னத்திலிருந்து செவ்வாய்",
                           "लग्न से मंगल"),
    "md_mars_from_moon": ("Mars from Moon", "ಚಂದ್ರನಿಂದ ಕುಜ", "చంద్రుని నుండి కుజుడు", "சந்திரனிலிருந்து செவ்வாய்",
                          "चंद्र से मंगल"),
    "md_mars_from_venus": ("Mars from Venus", "ಶುಕ್ರನಿಂದ ಕುಜ", "శుక్రుని నుండి కుజుడు", "சுக்கிரனிலிருந்து செவ்வாய்",
                           "शुक्र से मंगल"),
    "md_yes": ("dosha", "ದೋಷ", "దోషం", "தோஷம்", "दोष"),
    "md_no": ("no dosha", "ದೋಷವಿಲ್ಲ", "దోషం లేదు", "தோஷம் இல்லை", "दोष नहीं"),
    "md_cancel_title": ("Cancellation", "ಪರಿಹಾರ / ಭಂಗ", "దోష భంగం", "தோஷ விலக்கு", "दोष भंग"),
    "md_no_cancel": ("None", "ಇಲ್ಲ", "లేదు", "இல்லை", "कोई नहीं"),
    "md_result": ("Result", "ಫಲಿತಾಂಶ", "ఫలితం", "முடிவு", "परिणाम"),
    "md_c_own": ("Mars is in its own sign", "ಕುಜ ಸ್ವಕ್ಷೇತ್ರದಲ್ಲಿದ್ದಾನೆ", "కుజుడు స్వక్షేత్రంలో ఉన్నాడు",
                 "செவ்வாய் சொந்த வீட்டில் உள்ளார்", "मंगल स्वराशि में है"),
    "md_c_exalted": ("Mars is exalted (Makara)", "ಕುಜ ಉಚ್ಚನಾಗಿದ್ದಾನೆ (ಮಕರ)", "కుజుడు ఉచ్ఛలో ఉన్నాడు (మకరం)",
                     "செவ்வாய் உச்சம் (மகரம்)", "मंगल उच्च का है (मकर)"),
    "md_c_jup_with": ("Jupiter is with Mars", "ಗುರು ಕುಜನೊಂದಿಗಿದ್ದಾನೆ", "గురువు కుజునితో ఉన్నాడు",
                      "குரு செவ்வாயுடன் உள்ளார்", "गुरु मंगल के साथ है"),
    "md_c_jup_aspect": ("Jupiter aspects Mars", "ಗುರು ದೃಷ್ಟಿ ಕುಜನ ಮೇಲಿದೆ", "గురు దృష్టి కుజునిపై ఉంది",
                        "குருவின் பார்வை செவ்வாய் மீது உள்ளது", "गुरु की दृष्टि मंगल पर है"),
    "md_c_sign": ("Mars's sign cancels it for that house", "ಆ ಮನೆಗೆ ಕುಜನ ರಾಶಿಯಿಂದ ಭಂಗ",
                  "ఆ ఇంటికి కుజుని రాశి వల్ల భంగం", "அந்த வீட்டிற்கு செவ்வாயின் ராசியால் விலக்கு",
                  "उस भाव के लिए मंगल की राशि से भंग"),
})
