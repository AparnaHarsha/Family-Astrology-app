"""Devate (deity) of each planet's Shashtiamsha, the half-degree part it occupies in the Rashi chart.

Names and order: BPHS, chapter on the sixteen divisions. In odd signs they run from 0 degrees, in even signs
backwards from 30 degrees. Parashara does not label each name; the nature follows R. Santhanam's notes, except
Ardra (26), which lists disagree about and is shown as mixed.
"""

from __future__ import annotations

import pandas as pd

from .constants import RASIS
from .vargas import varga_rasi

_LANGS = ("en", "kn", "te", "ta", "hi")
_N = {
    "ghora": ("Ghora", "ಘೋರ", "ఘోర", "கோர", "घोर"),
    "rakshasa": ("Rakshasa", "ರಾಕ್ಷಸ", "రాక్షస", "ராக்ஷச", "राक्षस"),
    "deva": ("Deva", "ದೇವ", "దేవ", "தேவ", "देव"),
    "kubera": ("Kubera", "ಕುಬೇರ", "కుబేర", "குபேர", "कुबेर"),
    "yaksha": ("Yaksha", "ಯಕ್ಷ", "యక్ష", "யக்ஷ", "यक्ष"),
    "kinnara": ("Kinnara", "ಕಿನ್ನರ", "కిన్నర", "கின்னர", "किन्नर"),
    "bhrashta": ("Bhrashta", "ಭ್ರಷ್ಟ", "భ్రష్ట", "பிரஷ்ட", "भ्रष्ट"),
    "kulaghna": ("Kulaghna", "ಕುಲಘ್ನ", "కులఘ్న", "குலக்ன", "कुलघ्न"),
    "garala": ("Garala", "ಗರಳ", "గరళ", "கரள", "गरल"),
    "vahni": ("Vahni (Agni)", "ವಹ್ನಿ (ಅಗ್ನಿ)", "వహ్ని (అగ్ని)", "வஹ்னி (அக்னி)", "वह्नि (अग्नि)"),
    "maya": ("Maya", "ಮಾಯಾ", "మాయా", "மாயா", "माया"),
    "purishaka": ("Purishaka", "ಪುರೀಷಕ", "పురీషక", "புரீஷக", "पुरीषक"),
    "apampati": ("Apampati (Varuna)", "ಅಪಾಂಪತಿ (ವರುಣ)", "అపాంపతి (వరుణ)", "அபாம்பதி (வருண)", "अपांपति (वरुण)"),
    "marutvan": ("Marutvan", "ಮರುತ್ವಾನ್", "మరుత్వాన్", "மருத்வான்", "मरुत्वान्"),
    "kala": ("Kaala", "ಕಾಲ", "కాల", "கால", "काल"),
    "sarpa": ("Sarpa", "ಸರ್ಪ", "సర్ప", "சர்ப", "सर्प"),
    "amrita": ("Amrita", "ಅಮೃತ", "అమృత", "அமிர்த", "अमृत"),
    "indu": ("Indu", "ಇಂದು", "ఇందు", "இந்து", "इंदु"),
    "mridu": ("Mridu", "ಮೃದು", "మృదు", "மிருது", "मृदु"),
    "komala": ("Komala", "ಕೋಮಲ", "కోమల", "கோமள", "कोमल"),
    "heramba": ("Heramba (Ganesha)", "ಹೇರಂಬ (ಗಣೇಶ)", "హేరంబ (గణేశ)", "ஹேரம்ப (கணேச)", "हेरंब (गणेश)"),
    "brahma": ("Brahma", "ಬ್ರಹ್ಮ", "బ్రహ్మ", "பிரம்ம", "ब्रह्मा"),
    "vishnu": ("Vishnu", "ವಿಷ್ಣು", "విష్ణు", "விஷ்ணு", "विष्णु"),
    "maheshwara": ("Maheshwara", "ಮಹೇಶ್ವರ", "మహేశ్వర", "மகேஸ்வர", "महेश्वर"),
    "ardra": ("Ardra", "ಆರ್ದ್ರ", "ఆర్ద్ర", "ஆர்த்ர", "आर्द्र"),
    "kalinasha": ("Kalinasha", "ಕಲಿನಾಶ", "కలినాశ", "கலிநாச", "कलिनाश"),
    "kshitisha": ("Kshitisha", "ಕ್ಷಿತೀಶ", "క్షితీశ", "க்ஷிதீச", "क्षितीश"),
    "kamalakara": ("Kamalakara", "ಕಮಲಾಕರ", "కమలాకర", "கமலாகர", "कमलाकर"),
    "gulika": ("Gulika", "ಗುಳಿಕ", "గుళిక", "குளிக", "गुलिक"),
    "mrityu": ("Mrityu", "ಮೃತ್ಯು", "మృత్యు", "மிருத்யு", "मृत्यु"),
    "davagni": ("Davagni", "ದಾವಾಗ್ನಿ", "దావాగ్ని", "தாவாக்னி", "दावाग्नि"),
    "yama": ("Yama", "ಯಮ", "యమ", "யம", "यम"),
    "kantaka": ("Kantaka", "ಕಂಟಕ", "కంటక", "கண்டக", "कंटक"),
    "sudha": ("Sudha", "ಸುಧಾ", "సుధా", "சுதா", "सुधा"),
    "purnachandra": ("Purnachandra", "ಪೂರ್ಣಚಂದ್ರ", "పూర్ణచంద్ర", "பூர்ணசந்திர", "पूर्णचंद्र"),
    "vishadagdha": ("Vishadagdha", "ವಿಷದಗ್ಧ", "విషదగ్ధ", "விஷதக்த", "विषदग्ध"),
    "kulanasha": ("Kulanasha", "ಕುಲನಾಶ", "కులనాశ", "குலநாச", "कुलनाश"),
    "vamshakshaya": ("Vamshakshaya", "ವಂಶಕ್ಷಯ", "వంశక్షయ", "வம்சக்ஷய", "वंशक्षय"),
    "utpata": ("Utpata", "ಉತ್ಪಾತ", "ఉత్పాత", "உத்பாத", "उत्पात"),
    "saumya": ("Saumya", "ಸೌಮ್ಯ", "సౌమ్య", "சௌம்ய", "सौम्य"),
    "sheetala": ("Sheetala", "ಶೀತಲ", "శీతల", "சீதள", "शीतल"),
    "karala": ("Karaladamshtra", "ಕರಾಳದಂಷ್ಟ್ರ", "కరాళదంష్ట్ర", "கராளதம்ஷ்ட்ர", "करालदंष्ट्र"),
    "chandramukhi": ("Chandramukhi", "ಚಂದ್ರಮುಖಿ", "చంద్రముఖి", "சந்திரமுகி", "चंद्रमुखी"),
    "praveena": ("Praveena", "ಪ್ರವೀಣ", "ప్రవీణ", "பிரவீண", "प्रवीण"),
    "kalapavaka": ("Kalapavaka", "ಕಾಲಪಾವಕ", "కాలపావక", "காலபாவக", "कालपावक"),
    "dandayudha": ("Dandayudha", "ದಂಡಾಯುಧ", "దండాయుధ", "தண்டாயுத", "दंडायुध"),
    "nirmala": ("Nirmala", "ನಿರ್ಮಲ", "నిర్మల", "நிர்மல", "निर्मल"),
    "krura": ("Krura", "ಕ್ರೂರ", "క్రూర", "குரூர", "क्रूर"),
    "atisheetala": ("Atisheetala", "ಅತಿಶೀತಲ", "అతిశీతల", "அதிசீதள", "अतिशीतल"),
    "payodhi": ("Payodhi", "ಪಯೋಧಿ", "పయోధి", "பயோதி", "पयोधि"),
    "bhramana": ("Bhramana", "ಭ್ರಮಣ", "భ్రమణ", "பிரமண", "भ्रमण"),
    "chandrarekha": ("Chandrarekha", "ಚಂದ್ರರೇಖಾ", "చంద్రరేఖా", "சந்திரரேகா", "चंद्ररेखा"),
}
ORDER = (
    "ghora rakshasa deva kubera yaksha kinnara bhrashta kulaghna garala vahni "
    "maya purishaka apampati marutvan kala sarpa amrita indu mridu komala "
    "heramba brahma vishnu maheshwara deva ardra kalinasha kshitisha kamalakara gulika "
    "mrityu kala davagni ghora yama kantaka sudha amrita purnachandra vishadagdha "
    "kulanasha vamshakshaya utpata kala saumya komala sheetala karala chandramukhi praveena "
    "kalapavaka dandayudha nirmala saumya krura atisheetala amrita payodhi bhramana chandrarekha"
).split()
_MALEFIC = set(
    "ghora rakshasa bhrashta kulaghna garala vahni maya purishaka kala sarpa gulika mrityu davagni yama kantaka "
    "vishadagdha kulanasha vamshakshaya utpata karala kalapavaka dandayudha krura bhramana".split()
)


def nature(number: int) -> str:
    key = ORDER[number - 1]
    return "Mixed" if key == "ardra" else "Malefic" if key in _MALEFIC else "Benefic"


def devate_name(number: int, lang: str = "en") -> str:
    return _N[ORDER[number - 1]][_LANGS.index(lang)]


def devate_number(lon: float) -> int:
    """Place in the list of 60 (1-60) for a Rashi-chart longitude."""
    lon = lon % 360.0
    sign = int(lon // 30)
    part = min(59, int((lon - sign * 30) * 2))
    return part + 1 if sign % 2 == 0 else 60 - part


def devate_table(chart: dict, lang: str = "en") -> pd.DataFrame:
    """Lagna and the nine planets: Rashi-chart sign and degree, D-60 sign, devate and its nature."""
    rows = []
    for body, lon in [("Lagna", chart["lagna"]["lon"])] + [(g, v["lon"]) for g, v in chart["grahas"].items()]:
        lon = lon % 360.0
        n, minutes = devate_number(lon), int((lon % 30) * 60)
        rows.append({
            "Planet": body.split(" (")[0] if lang == "en" else body,
            "Sign": RASIS[int(lon // 30)],
            "Degree": f"{minutes // 60:02d}°{minutes % 60:02d}'",
            "Deity": devate_name(n, lang),
            "Nature": nature(n),
            "Number in list": n,
            "D-60 Sign": varga_rasi(lon, 60),
        })
    return pd.DataFrame(rows)


def _span(half_degrees: int) -> str:
    a, b = half_degrees, half_degrees + 1
    return f"{a // 2}°{a % 2 * 30:02d}' - {b // 2}°{b % 2 * 30:02d}'"


def reference_table(lang: str = "en") -> pd.DataFrame:
    """All 60 names with their degrees in odd and even signs."""
    return pd.DataFrame([
        {"Number in list": n, "Deity": devate_name(n, lang), "Nature": nature(n),
         "Odd signs": _span(n - 1), "Even signs": _span(60 - n)}
        for n in range(1, 61)
    ])
