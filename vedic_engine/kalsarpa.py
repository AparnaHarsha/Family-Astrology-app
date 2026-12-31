"""Kala Sarpa yoga (dosha).

Present when all seven grahas, Surya to Shani, lie on one side of the Rahu-Ketu axis, judged by
degree. One graha outside breaks it, even if it shares a sign with Rahu or Ketu. The Lagna is not
counted. The type is named from Rahu's whole-sign house from the Lagna.

This is a later tradition (it is not in Brihat Parashara Hora Shastra) and astrologers differ on it.
"""

from __future__ import annotations

from .constants import RASIS
from .i18n import _ORDER, _TEXT, t

RAHU, KETU = "Rahu (North Node)", "Ketu (South Node)"
SEVEN = ("Surya (Sun)", "Chandra (Moon)", "Mangala (Mars)", "Budha (Mercury)", "Guru (Jupiter)",
         "Shukra (Venus)", "Shani (Saturn)")

TYPES = (  # by Rahu's house, 1 to 12: English, Kannada, Telugu, Tamil, Hindi
    ("Ananta", "ಅನಂತ", "అనంత", "அனந்த", "अनंत"),
    ("Kulika", "ಕುಳಿಕ", "కుళిక", "குளிக", "कुलिक"),
    ("Vasuki", "ವಾಸುಕಿ", "వాసుకి", "வாசுகி", "वासुकि"),
    ("Shankhapala", "ಶಂಖಪಾಲ", "శంఖపాల", "சங்கபால", "शंखपाल"),
    ("Padma", "ಪದ್ಮ", "పద్మ", "பத்ம", "पद्म"),
    ("Mahapadma", "ಮಹಾಪದ್ಮ", "మహాపద్మ", "மகாபத்ம", "महापद्म"),
    ("Takshaka", "ತಕ್ಷಕ", "తక్షక", "தட்சக", "तक्षक"),
    ("Karkotaka", "ಕಾರ್ಕೋಟಕ", "కర్కోటక", "கார்க்கோடக", "कर्कोटक"),
    ("Shankhachuda", "ಶಂಖಚೂಡ", "శంఖచూడ", "சங்கசூட", "शंखचूड़"),
    ("Ghataka", "ಘಾತಕ", "ఘాతక", "காதக", "घातक"),
    ("Vishadhara", "ವಿಷಧರ", "విషధర", "விஷதர", "विषधर"),
    ("Sheshanaga", "ಶೇಷನಾಗ", "శేషనాగ", "சேஷநாக", "शेषनाग"),
)


def kala_sarpa(chart: dict) -> dict:
    """{'present': bool, 'side': 'rahu'|'ketu'|None, 'house': Rahu's house, 'outside': [grahas]}

    'side' says which node the grahas follow in zodiac order. 'outside' lists the grahas on the
    smaller side, the ones that break the yoga.
    """
    grahas = chart["grahas"]
    rahu = grahas[RAHU]["lon"]
    arc = {p: (grahas[p]["lon"] - rahu) % 360.0 for p in SEVEN}  # 0..180 is from Rahu to Ketu
    after_rahu = [p for p in SEVEN if 0.0 < arc[p] < 180.0]
    after_ketu = [p for p in SEVEN if 180.0 < arc[p]]
    side, outside = None, []
    if not after_ketu:
        side = "rahu"
    elif not after_rahu:
        side = "ketu"
    else:
        outside = after_ketu if len(after_ketu) <= len(after_rahu) else after_rahu
    house = (RASIS.index(grahas[RAHU]["rasi"]) - RASIS.index(chart["lagna"]["rasi"])) % 12 + 1
    return {"present": side is not None, "side": side, "house": house, "outside": outside}


def type_name(house: int, lang: str = "en") -> str:
    return TYPES[house - 1][_ORDER.index(lang) if lang in _ORDER else 0]


def summary_text(ks: dict, lang: str = "en") -> str:
    """One line for the birth details table."""
    if not ks["present"]:
        return t("ks_none", lang)
    return f"{t('ks_present', lang)} — {type_name(ks['house'], lang)}"


def detail_items(ks: dict, lang: str = "en") -> dict:
    """Rows for the Kala Sarpa card."""
    from .i18n_render import L
    from .prediction import _ordinal

    items = {t("ks_result", lang): t("ks_present" if ks["present"] else "ks_none", lang)}
    if ks["present"]:
        items[t("ks_type", lang)] = type_name(ks["house"], lang)
        items[t("ks_side", lang)] = t("ks_side_" + ks["side"], lang)
    else:
        items[t("ks_outside", lang)] = ", ".join(L(p, lang) for p in ks["outside"])
    items[t("ks_rahu_house", lang)] = _ordinal(ks["house"], lang)
    return items


_TEXT.update({
    "ks_title": ("Kala Sarpa Yoga / Dosha", "ಕಾಳಸರ್ಪ ಯೋಗ / ದೋಷ", "కాలసర్ప యోగం / దోషం",
                 "காலசர்ப்ப யோகம் / தோஷம்", "कालसर्प योग / दोष"),
    "ks_note": ("All seven grahas on one side of the Rahu-Ketu axis, judged by degree. A later tradition; "
                "astrologers differ on its effect.",
                "ಎಲ್ಲಾ ಏಳು ಗ್ರಹಗಳು ರಾಹು-ಕೇತು ಅಕ್ಷದ ಒಂದೇ ಬದಿಯಲ್ಲಿ (ಅಂಶದ ಪ್ರಕಾರ). ಇದು ನಂತರದ ಸಂಪ್ರದಾಯ; "
                "ಇದರ ಫಲದ ಬಗ್ಗೆ ಜ್ಯೋತಿಷಿಗಳಲ್ಲಿ ಭಿನ್ನಾಭಿಪ್ರಾಯವಿದೆ.",
                "ఏడు గ్రహాలూ రాహు-కేతు అక్షానికి ఒకే వైపున (డిగ్రీల ప్రకారం). ఇది తరువాతి సంప్రదాయం; "
                "దీని ఫలితంపై జ్యోతిష్కుల అభిప్రాయాలు వేరు.",
                "ஏழு கிரகங்களும் ராகு-கேது அச்சின் ஒரே பக்கத்தில் (பாகை அடிப்படையில்). இது பிற்கால மரபு; "
                "இதன் பலன் குறித்து ஜோதிடர்களிடையே கருத்து வேறுபாடு உண்டு.",
                "सातों ग्रह राहु-केतु अक्ष के एक ही ओर (अंश के अनुसार)। यह बाद की परंपरा है; "
                "इसके फल पर ज्योतिषियों में मतभेद है।"),
    "ks_present": ("Present", "ಇದೆ", "ఉంది", "உள்ளது", "है"),
    "ks_none": ("Not present", "ಇಲ್ಲ", "లేదు", "இல்லை", "नहीं है"),
    "ks_result": ("Result", "ಫಲಿತಾಂಶ", "ఫలితం", "முடிவு", "परिणाम"),
    "ks_type": ("Type", "ಪ್ರಕಾರ", "రకం", "வகை", "प्रकार"),
    "ks_side": ("Grahas lie", "ಗ್ರಹಗಳ ಸ್ಥಿತಿ", "గ్రహాల స్థితి", "கிரகங்களின் நிலை", "ग्रहों की स्थिति"),
    "ks_side_rahu": ("from Rahu to Ketu", "ರಾಹುವಿನಿಂದ ಕೇತುವಿನವರೆಗೆ", "రాహువు నుండి కేతువు వరకు",
                     "ராகுவிலிருந்து கேது வரை", "राहु से केतु तक"),
    "ks_side_ketu": ("from Ketu to Rahu", "ಕೇತುವಿನಿಂದ ರಾಹುವಿನವರೆಗೆ", "కేతువు నుండి రాహువు వరకు",
                     "கேதுவிலிருந்து ராகு வரை", "केतु से राहु तक"),
    "ks_outside": ("Outside the axis", "ಅಕ್ಷದ ಹೊರಗಿರುವ ಗ್ರಹಗಳು", "అక్షం వెలుపలి గ్రహాలు",
                   "அச்சுக்கு வெளியே உள்ள கிரகங்கள்", "अक्ष से बाहर के ग्रह"),
    "ks_rahu_house": ("Rahu's house from Lagna", "ಲಗ್ನದಿಂದ ರಾಹುವಿನ ಮನೆ", "లగ్నం నుండి రాహువు ఇల్లు",
                      "லக்னத்திலிருந்து ராகுவின் வீடு", "लग्न से राहु का भाव"),
})
