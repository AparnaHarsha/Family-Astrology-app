"""Jyotirlinga suggested for the Janma Rashi (Moon sign) and the Lagna.

A devotional tradition, not a rule of the Parashari texts, and lists differ. This is the commonest one:
each temple follows the planet exalted in the sign (Rameshwaram - Sun - Mesha, Somnath - Moon - Vrishabha ...).
"""

from __future__ import annotations

import html

from .constants import RASIS
from .i18n import _ORDER, _TEXT, rasi_label, t

# In sign order from Mesha: (temple in 5 languages, place in 5 languages)
TEMPLES = [
    (("Rameshwaram", "ರಾಮೇಶ್ವರ", "రామేశ్వరం", "ராமேஸ்வரம்", "रामेश्वरम"),
     ("Rameswaram, Tamil Nadu", "ರಾಮೇಶ್ವರಂ, ತಮಿಳುನಾಡು", "రామేశ్వరం, తమిళనాడు", "ராமேஸ்வரம், தமிழ்நாடு", "रामेश्वरम, तमिलनाडु")),
    (("Somnath", "ಸೋಮನಾಥ", "సోమనాథ్", "சோமநாதர்", "सोमनाथ"),
     ("Veraval, Gujarat", "ವೇರಾವಲ್, ಗುಜರಾತ್", "వేరావల్, గుజరాత్", "வேராவல், குஜராத்", "वेरावल, गुजरात")),
    (("Nageshwar", "ನಾಗೇಶ್ವರ", "నాగేశ్వర్", "நாகேஸ்வரர்", "नागेश्वर"),
     ("near Dwarka, Gujarat", "ದ್ವಾರಕಾ ಹತ್ತಿರ, ಗುಜರಾತ್", "ద్వారక దగ్గర, గుజరాత్", "துவாரகை அருகில், குஜராத்", "द्वारका के पास, गुजरात")),
    (("Omkareshwar", "ಓಂಕಾರೇಶ್ವರ", "ఓంకారేశ్వర్", "ஓம்காரேஸ்வரர்", "ओंकारेश्वर"),
     ("Khandwa, Madhya Pradesh", "ಖಂಡ್ವಾ, ಮಧ್ಯಪ್ರದೇಶ", "ఖండ్వా, మధ్యప్రదేశ్", "கண்ட்வா, மத்தியப் பிரதேசம்", "खंडवा, मध्य प्रदेश")),
    (("Vaidyanath", "ವೈದ್ಯನಾಥ", "వైద్యనాథ్", "வைத்தியநாதர்", "वैद्यनाथ"),
     ("Deoghar, Jharkhand", "ದೇವಘರ್, ಜಾರ್ಖಂಡ್", "దేవఘర్, జార్ఖండ్", "தேவ்கர், ஜார்க்கண்ட்", "देवघर, झारखंड")),
    (("Mallikarjuna", "ಮಲ್ಲಿಕಾರ್ಜುನ", "మల్లికార్జున", "மல்லிகார்ஜுனர்", "मल्लिकार्जुन"),
     ("Srisailam, Andhra Pradesh", "ಶ್ರೀಶೈಲ, ಆಂಧ್ರಪ್ರದೇಶ", "శ్రీశైలం, ఆంధ్రప్రదేశ్", "ஸ்ரீசைலம், ஆந்திரப் பிரதேசம்", "श्रीशैलम, आंध्र प्रदेश")),
    (("Mahakaleshwar", "ಮಹಾಕಾಳೇಶ್ವರ", "మహాకాళేశ్వర్", "மகாகாலேஸ்வரர்", "महाकालेश्वर"),
     ("Ujjain, Madhya Pradesh", "ಉಜ್ಜಯಿನಿ, ಮಧ್ಯಪ್ರದೇಶ", "ఉజ్జయిని, మధ్యప్రదేశ్", "உஜ்ஜைன், மத்தியப் பிரதேசம்", "उज्जैन, मध्य प्रदेश")),
    (("Grishneshwar", "ಘೃಷ್ಣೇಶ್ವರ", "ఘృష్ణేశ్వర్", "கிருஷ்ணேஸ்வரர்", "घृष्णेश्वर"),
     ("Ellora, Maharashtra", "ಎಲ್ಲೋರಾ, ಮಹಾರಾಷ್ಟ್ರ", "ఎల్లోరా, మహారాష్ట్ర", "எல்லோரா, மகாராஷ்டிரா", "एलोरा, महाराष्ट्र")),
    (("Kashi Vishwanath", "ಕಾಶಿ ವಿಶ್ವನಾಥ", "కాశీ విశ్వనాథ్", "காசி விஸ்வநாதர்", "काशी विश्वनाथ"),
     ("Varanasi, Uttar Pradesh", "ವಾರಾಣಸಿ, ಉತ್ತರಪ್ರದೇಶ", "వారణాసి, ఉత్తరప్రదేశ్", "வாரணாசி, உத்தரப் பிரதேசம்", "वाराणसी, उत्तर प्रदेश")),
    (("Bhimashankar", "ಭೀಮಾಶಂಕರ", "భీమశంకర్", "பீமாசங்கர்", "भीमाशंकर"),
     ("near Pune, Maharashtra", "ಪುಣೆ ಹತ್ತಿರ, ಮಹಾರಾಷ್ಟ್ರ", "పుణె దగ్గర, మహారాష్ట్ర", "புனே அருகில், மகாராஷ்டிரா", "पुणे के पास, महाराष्ट्र")),
    (("Kedarnath", "ಕೇದಾರನಾಥ", "కేదార్‌నాథ్", "கேதார்நாத்", "केदारनाथ"),
     ("Rudraprayag, Uttarakhand", "ರುದ್ರಪ್ರಯಾಗ, ಉತ್ತರಾಖಂಡ", "రుద్రప్రయాగ, ఉత్తరాఖండ్", "ருத்ரபிரயாக், உத்தராகண்ட்", "रुद्रप्रयाग, उत्तराखंड")),
    (("Trimbakeshwar", "ತ್ರ್ಯಂಬಕೇಶ್ವರ", "త్ర్యంబకేశ్వర్", "திரியம்பகேஸ்வரர்", "त्र्यंबकेश्वर"),
     ("near Nashik, Maharashtra", "ನಾಸಿಕ್ ಹತ್ತಿರ, ಮಹಾರಾಷ್ಟ್ರ", "నాసిక్ దగ్గర, మహారాష్ట్ర", "நாசிக் அருகில், மகாராஷ்டிரா", "नासिक के पास, महाराष्ट्र")),
]

_TEXT.update({
    "jl_title": ("Ishta Devata & Jyotirlinga for you", "ನಿಮ್ಮ ಇಷ್ಟ ದೇವತೆ ಮತ್ತು ಜ್ಯೋತಿರ್ಲಿಂಗ", "మీ ఇష్ట దైవం & జ్యోతిర్లింగం",
                 "உங்கள் இஷ்ட தெய்வம் & ஜோதிர்லிங்கம்", "आपके इष्ट देवता और ज्योतिर्लिंग"),
    "jl_moon": ("Jyotirlinga by Janma Rashi", "ಜ್ಯೋತಿರ್ಲಿಂಗ, ಜನ್ಮ ರಾಶಿಯಿಂದ", "జ్యోతిర్లింగం, జన్మ రాశి ద్వారా", "ஜோதிர்லிங்கம், ஜன்ம ராசிப்படி", "ज्योतिर्लिंग, जन्म राशि से"),
    "jl_lagna": ("Jyotirlinga by Lagna", "ಜ್ಯೋತಿರ್ಲಿಂಗ, ಲಗ್ನದಿಂದ", "జ్యోతిర్లింగం, లగ్నం ద్వారా", "ஜோதிர்லிங்கம், லக்னப்படி", "ज्योतिर्लिंग, लग्न से"),
    "jl_both": ("By both Janma Rashi and Lagna", "ಜನ್ಮ ರಾಶಿ ಮತ್ತು ಲಗ್ನ ಎರಡರಿಂದಲೂ", "జన్మ రాశి, లగ్నం రెండింటి ద్వారా",
                "ஜன்ம ராசி, லக்னம் இரண்டின்படியும்", "जन्म राशि और लग्न दोनों से"),
    "jl_note": (
        "The Jyotirlinga list is a devotional tradition, not a rule from the Parashari texts, and some lists differ. "
        "Benefit is a matter of faith, not a guarantee. Anyone may visit any of the 12 Jyotirlingas.",
        "ಜ್ಯೋತಿರ್ಲಿಂಗ ಪಟ್ಟಿ ಭಕ್ತಿ ಸಂಪ್ರದಾಯ, ಪರಾಶರಿ ಗ್ರಂಥಗಳ ನಿಯಮವಲ್ಲ; ಕೆಲವು ಪಟ್ಟಿಗಳು ಬೇರೆಯಾಗಿವೆ. "
        "ಫಲವು ನಂಬಿಕೆಯ ವಿಷಯ, ಖಾತರಿಯಲ್ಲ. 12 ಜ್ಯೋತಿರ್ಲಿಂಗಗಳಲ್ಲಿ ಯಾವುದನ್ನಾದರೂ ಯಾರು ಬೇಕಾದರೂ ದರ್ಶಿಸಬಹುದು.",
        "జ్యోతిర్లింగ జాబితా భక్తి సంప్రదాయం, పరాశరి గ్రంథాల నియమం కాదు; కొన్ని జాబితాలు వేరుగా ఉంటాయి. "
        "ఫలితం విశ్వాసానికి సంబంధించినది, హామీ కాదు. 12 జ్యోతిర్లింగాలలో దేనినైనా ఎవరైనా దర్శించవచ్చు.",
        "ஜோதிர்லிங்கப் பட்டியல் பக்தி மரபு, பராசரி நூல்களின் விதி அல்ல; சில பட்டியல்கள் மாறுபடும். "
        "பலன் நம்பிக்கையைப் பொறுத்தது, உத்தரவாதம் அல்ல. 12 ஜோதிர்லிங்கங்களில் எதையும் யாரும் தரிசிக்கலாம்.",
        "ज्योतिर्लिंग सूची भक्ति परंपरा है, पाराशरी ग्रंथों का नियम नहीं; कुछ सूचियाँ अलग हैं। "
        "फल श्रद्धा का विषय है, गारंटी नहीं। 12 ज्योतिर्लिंगों में से किसी के भी दर्शन कोई भी कर सकता है।",
    ),
})


def temple_for(rasi: str, lang: str = "en") -> tuple:
    """(temple, place) for a sign."""
    idx = _ORDER.index(lang) if lang in _ORDER else 0
    name, place = TEMPLES[RASIS.index(rasi)]
    return name[idx], place[idx]


def suggestions(moon_rasi: str, lagna_rasi: str) -> list:
    """[(text key, sign)]: the Moon sign first, then the Lagna; one entry when both are the same sign."""
    if moon_rasi == lagna_rasi:
        return [("jl_both", moon_rasi)]
    return [("jl_moon", moon_rasi), ("jl_lagna", lagna_rasi)]


def cards_html(moon_rasi: str, lagna_rasi: str, lang: str = "en") -> str:
    cards = []
    for key, rasi in suggestions(moon_rasi, lagna_rasi):
        name, place = temple_for(rasi, lang)
        cards.append(
            '<div style="background:#fff5ee;border:1px solid #f6cfb6;border-left:5px solid #c2410c;'
            'border-radius:10px;padding:10px 14px;">'
            f'<div style="font-size:12.5px;color:#8a5a3c;">{html.escape(t(key, lang))}: '
            f'<b>{html.escape(rasi_label(rasi, RASIS, lang))}</b></div>'
            f'<div style="font-size:19px;font-weight:700;color:#c2410c;margin:2px 0;">{html.escape(name)}</div>'
            f'<div style="font-size:13.5px;color:#3b2a1a;">📍 {html.escape(place)}</div></div>'
        )
    return (
        '<div class="fva-jyotirlinga" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));'
        f'gap:8px;font-family:FvaKannada,sans-serif;margin:6px 0 8px;">{"".join(cards)}</div>'
    )
