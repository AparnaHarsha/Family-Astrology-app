"""Adi, Madhya and Antya Drekkana: which third of its sign the Lagna and each graha occupy.

The D-3 sign comes from get_drekkana_rasi (Parashari: same, 5th and 9th sign).
"""

from __future__ import annotations

import html

from .constants import RASIS
from .divisions import get_drekkana_rasi, get_rasi_from_longitude
from .ephemeris import format_dm
from .i18n import rasi_label
from .i18n_render import L

_LANGS = ("en", "kn", "te", "ta", "hi")

# (English, Kannada, Telugu, Tamil, Hindi)
_TEXT = {
    "heading": ("What is Drekkana?", "ದ್ರೇಕ್ಕಾಣ ಎಂದರೇನು?", "ద్రేక్కాణం అంటే ఏమిటి?", "திரேக்காணம் என்றால் என்ன?",
                "द्रेष्काण क्या है?"),
    "intro": (
        "Each sign has 30 degrees, split into three parts of 10. D-3 is traditionally read for siblings, "
        "courage and initiative.",
        "ಪ್ರತಿ ರಾಶಿಯಲ್ಲಿ 30 ಅಂಶಗಳಿದ್ದು, ಅದನ್ನು 10 ಅಂಶಗಳ ಮೂರು ಭಾಗಗಳಾಗಿ ವಿಂಗಡಿಸಲಾಗುತ್ತದೆ. D-3 ಅನ್ನು ಸಾಂಪ್ರದಾಯಿಕವಾಗಿ "
        "ಒಡಹುಟ್ಟಿದವರು, ಧೈರ್ಯ ಮತ್ತು ಉಪಕ್ರಮಕ್ಕಾಗಿ ನೋಡಲಾಗುತ್ತದೆ.",
        "ప్రతి రాశిలో 30 డిగ్రీలు ఉంటాయి, వాటిని 10 డిగ్రీల మూడు భాగాలుగా విభజిస్తారు. D-3 ను సంప్రదాయంగా తోబుట్టువులు, "
        "ధైర్యం మరియు చొరవ కోసం చూస్తారు.",
        "ஒவ்வொரு ராசியும் 30 பாகைகள் கொண்டது; அது 10 பாகைகள் கொண்ட மூன்று பகுதிகளாகப் பிரிக்கப்படுகிறது. D-3 மரபாக "
        "உடன்பிறப்புகள், தைரியம் மற்றும் முன்முயற்சிக்காகப் பார்க்கப்படுகிறது.",
        "हर राशि में 30 अंश होते हैं, जिन्हें 10-10 अंशों के तीन भागों में बाँटा जाता है। D-3 को परंपरा से भाई-बहन, साहस "
        "और पहल के लिए देखा जाता है।",
    ),
    "adi": ("Adi", "ಆದಿ", "ఆది", "ஆதி", "आदि"),
    "madhya": ("Madhya", "ಮಧ್ಯ", "మధ్య", "மத்திய", "मध्य"),
    "antya": ("Antya", "ಅಂತ್ಯ", "అంత్య", "அந்திய", "अंत्य"),
    "adi_sign": ("Same sign as D-1", "D-1 ರಾಶಿಯೇ", "D-1 రాశియే", "D-1 ராசியே", "D-1 वाली ही राशि"),
    "madhya_sign": (
        "5th sign, counting the D-1 sign as 1", "D-1 ರಾಶಿಯನ್ನು 1 ಎಂದು ಎಣಿಸಿದಾಗ 5ನೇ ರಾಶಿ",
        "D-1 రాశిని 1 గా లెక్కిస్తే 5వ రాశి", "D-1 ராசியை 1 என எண்ணினால் 5வது ராசி",
        "D-1 राशि को 1 गिनने पर 5वीं राशि",
    ),
    "antya_sign": (
        "9th sign, counting the D-1 sign as 1", "D-1 ರಾಶಿಯನ್ನು 1 ಎಂದು ಎಣಿಸಿದಾಗ 9ನೇ ರಾಶಿ",
        "D-1 రాశిని 1 గా లెక్కిస్తే 9వ రాశి", "D-1 ராசியை 1 என எண்ணினால் 9வது ராசி",
        "D-1 राशि को 1 गिनने पर 9वीं राशि",
    ),
    "deity": ("Deity", "ದೇವತೆ", "దేవత", "தேவதை", "देवता"),
    "narada": ("Narada", "ನಾರದ", "నారదుడు", "நாரதர்", "नारद"),
    "agastya": ("Agastya", "ಅಗಸ್ತ್ಯ", "అగస్త్యుడు", "அகத்தியர்", "अगस्त्य"),
    "durvasa": ("Durvasa", "ದೂರ್ವಾಸ", "దూర్వాసుడు", "துர்வாசர்", "दुर्वासा"),
    "none": ("No planets here", "ಇಲ್ಲಿ ಯಾವುದೇ ಗ್ರಹಗಳಿಲ್ಲ", "ఇక్కడ గ్రహాలు లేవు", "இங்கே கிரகங்கள் இல்லை",
             "यहाँ कोई ग्रह नहीं है"),
    "note": (
        "Adi, Madhya and Antya only show which part of the sign a planet is in. None is good or bad by itself.",
        "ಆದಿ, ಮಧ್ಯ ಮತ್ತು ಅಂತ್ಯ ಗ್ರಹವು ರಾಶಿಯ ಯಾವ ಭಾಗದಲ್ಲಿದೆ ಎಂಬುದನ್ನು ಮಾತ್ರ ತೋರಿಸುತ್ತವೆ. ಯಾವುದೂ ತಾನಾಗಿಯೇ ಒಳ್ಳೆಯದು "
        "ಅಥವಾ ಕೆಟ್ಟದು ಅಲ್ಲ.",
        "ఆది, మధ్య, అంత్య అనేవి గ్రహం రాశిలోని ఏ భాగంలో ఉందో మాత్రమే చూపుతాయి. ఏదీ దానంతట అదే మంచిది లేదా చెడ్డది కాదు.",
        "ஆதி, மத்திய, அந்திய ஆகியவை கிரகம் ராசியின் எந்தப் பகுதியில் உள்ளது என்பதை மட்டுமே காட்டுகின்றன. எதுவும் "
        "தானாகவே நல்லதோ கெட்டதோ அல்ல.",
        "आदि, मध्य और अंत्य केवल यह बताते हैं कि ग्रह राशि के किस भाग में है। इनमें से कोई अपने आप में अच्छा या बुरा "
        "नहीं है।",
    ),
}

# (name key, degrees, sign rule key, deity key, background, border)
_PARTS = (
    ("adi", "0°–10°", "adi_sign", "narada", "#eef7ff", "#b9d9f2"),
    ("madhya", "10°–20°", "madhya_sign", "agastya", "#f1fbef", "#c2e3bb"),
    ("antya", "20°–30°", "antya_sign", "durvasa", "#fff5ee", "#f6cfb6"),
)


def text(key: str, lang: str = "en") -> str:
    return _TEXT[key][_LANGS.index(lang) if lang in _LANGS else 0]


def drekkana_groups(lons: dict) -> list:
    """[Adi, Madhya, Antya] lists of (name, D-1 sign, degree in sign, D-3 sign), keeping the given order."""
    groups = [[], [], []]
    for name, lon in lons.items():
        _, rasi, deg = get_rasi_from_longitude(lon)
        d3_rasi, part = get_drekkana_rasi(lon)
        groups[part - 1].append((name, rasi, deg, d3_rasi))
    return groups


def cards_html(lons: dict, lang: str = "en") -> str:
    """Intro, three cards that wrap on a phone, and a closing note."""
    cards = []
    for (part, degrees, rule, deity, bg, line), members in zip(_PARTS, drekkana_groups(lons)):
        rows = "".join(
            f'<div style="margin:3px 0;"><b>{html.escape(L(name))}</b>: {html.escape(rasi_label(rasi, RASIS, lang))} '
            f"{format_dm(deg)} → <b>{html.escape(rasi_label(d3_rasi, RASIS, lang))}</b></div>"
            for name, rasi, deg, d3_rasi in members
        ) or f'<div style="color:#888;">{html.escape(text("none", lang))}</div>'
        cards.append(
            f'<div style="background:{bg};border:1px solid {line};border-radius:10px;padding:10px 12px;">'
            f'<div style="font-size:17px;font-weight:700;color:#5a2d0c;">{html.escape(text(part, lang))} '
            f'<span style="font-size:13px;font-weight:400;">{degrees}</span></div>'
            f'<div style="font-size:12.5px;color:#6b4a30;">{html.escape(text(rule, lang))}<br>'
            f'{html.escape(text("deity", lang))}: <b>{html.escape(text(deity, lang))}</b></div>'
            f'<div style="font-size:13.5px;color:#3b2a1a;margin-top:6px;">{rows}</div></div>'
        )
    return (
        '<div class="fva-drekkana" style="font-family:FvaKannada,sans-serif;margin:6px 0 10px;">'
        f'<div style="font-weight:700;color:#5a2d0c;">{html.escape(text("heading", lang))}</div>'
        f'<div style="font-size:14px;margin:2px 0 8px;">{html.escape(text("intro", lang))}</div>'
        '<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:8px;">'
        f'{"".join(cards)}</div>'
        f'<div style="font-size:13px;color:#6b4a30;margin-top:6px;">{html.escape(text("note", lang))}</div></div>'
    )
