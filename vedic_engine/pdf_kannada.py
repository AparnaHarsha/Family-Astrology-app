"""Kannada wording that only the PDF needs: headings, yoga sentences and short notes.

Everything else (planets, signs, nakshatras, table headers) comes from the app's own translator L().
"""

from __future__ import annotations

import re

from .constants import RASI_ENGLISH
from .i18n import _GRAHA_KEYS, graha_label
from .i18n_render import _PLANETS, L

# Whole strings
_EXACT = {
    "Family Vedic Astrology - Lahiri sidereal, Parashari method": "ಕುಟುಂಬ ವೈದಿಕ ಜ್ಯೋತಿಷ್ಯ - ಲಾಹಿರಿ ನಿರಯನ, ಪರಾಶರಿ ಪದ್ಧತಿ",
    "Birth Details": "ಜನ್ಮ ವಿವರಗಳು",
    "Rashi (D-1) and Navamsha (D-9) charts": "ರಾಶಿ (D-1) ಮತ್ತು ನವಾಂಶ (D-9) ಕುಂಡಲಿ",
    "Rashi Kundli (D-1)": "ರಾಶಿ ಕುಂಡಲಿ (D-1)",
    "Navamsha (D-9)": "ನವಾಂಶ (D-9)",
    "Janma Panchang (at birth)": "ಜನ್ಮ ಪಂಚಾಂಗ",
    "Current Mahadasha": "ಈಗಿನ ಮಹಾದಶೆ",
    "Sri Lagna, Indu Lagna and Hora Lagna": "ಶ್ರೀ ಲಗ್ನ, ಇಂದು ಲಗ್ನ ಮತ್ತು ಹೋರಾ ಲಗ್ನ",
    "Hora Lagna": "ಹೋರಾ ಲಗ್ನ",
    "Sri Lagna": "ಶ್ರೀ ಲಗ್ನ",
    "Indu Lagna": "ಇಂದು ಲಗ್ನ",
    "Mangal (Kuja) Dosha": "ಕುಜ ದೋಷ (ಮಂಗಳ ದೋಷ)",
    "Vimshottari Mahadasha": "ವಿಂಶೋತ್ತರಿ ಮಹಾದಶೆ",
    "Yogas": "ಯೋಗಗಳು",
    "Vedic Kundli": "ವೈದಿಕ ಜಾತಕ",
    "Generated on": "ಸಿದ್ಧಪಡಿಸಿದ ದಿನ:",
    "From": "ಆರಂಭ",
    "To": "ಅಂತ್ಯ",
    "BAV total": "ಒಟ್ಟು",
    "SAV": "ಸರ್ವಾಷ್ಟಕ",
    # Section titles of the complete report
    "Bhava Madhya and Chalit table (Sripati)": "ಭಾವ ಮಧ್ಯ ಮತ್ತು ಚಲಿತ ಕೋಷ್ಟಕ (ಶ್ರೀಪತಿ)",
    "Bhava Madhya aspects": "ಭಾವ ಮಧ್ಯದ ಮೇಲೆ ಗ್ರಹ ದೃಷ್ಟಿ",
    "Divisional charts (Vargas) - positions": "ಷೋಡಶವರ್ಗ - ಗ್ರಹಗಳ ರಾಶಿ",
    "Bhinnashtakavarga - points of each planet in every sign": "ಭಿನ್ನಾಷ್ಟಕವರ್ಗ - ಪ್ರತಿ ರಾಶಿಯಲ್ಲಿ ಗ್ರಹಗಳ ಅಂಕಗಳು",
    "Shadbala - six-fold strength (virupas)": "ಷಡ್ಬಲ - ಆರು ವಿಧದ ಗ್ರಹ ಬಲ (ವಿರೂಪ)",
    "Shadbala - Ishta and Kashta phala": "ಷಡ್ಬಲ - ಇಷ್ಟ ಮತ್ತು ಕಷ್ಟ ಫಲ",
    "Panchadha Maitri - five-fold friendship": "ಪಂಚಧಾ ಮೈತ್ರಿ - ಒಟ್ಟು ಗ್ರಹ ಮೈತ್ರಿ",
    "Naisargika - natural friendship": "ನೈಸರ್ಗಿಕ ಮೈತ್ರಿ",
    "Tatkalika - temporal friendship": "ತಾತ್ಕಾಲಿಕ ಮೈತ್ರಿ",
    "KP - sign, star and sub lords": "ಕೆ.ಪಿ. - ರಾಶಿ, ನಕ್ಷತ್ರ ಮತ್ತು ಉಪ ಅಧಿಪತಿಗಳು",
    "Ghatak - inauspicious points for the Moon sign": "ಘಾತಕ - ಜನ್ಮ ರಾಶಿಗೆ ಅಶುಭ ಅಂಶಗಳು",
    "Favourable points": "ಶುಭ ಅಂಶಗಳು",
    "Numerology": "ಸಂಖ್ಯಾಶಾಸ್ತ್ರ",
    "Predictions - year by year (next five years)": "ಭವಿಷ್ಯ - ವರ್ಷವಾರು (ಮುಂದಿನ ಐದು ವರ್ಷ)",
    # Saturn's transit status
    "Sade Sati — 1st phase (rising)": "ಸಾಡೇಸಾತಿ - 1ನೇ ಹಂತ (ಆರಂಭ)",
    "Sade Sati — 2nd phase (peak, over the Moon)": "ಸಾಡೇಸಾತಿ - 2ನೇ ಹಂತ (ಶಿಖರ, ಚಂದ್ರನ ಮೇಲೆ)",
    "Sade Sati — 3rd phase (setting)": "ಸಾಡೇಸಾತಿ - 3ನೇ ಹಂತ (ಮುಕ್ತಾಯ)",
    "Kantaka / Ardhashtama Shani (4th from Moon)": "ಕಂಟಕ / ಅರ್ಧಾಷ್ಟಮ ಶನಿ (ಚಂದ್ರನಿಂದ 4ನೇ ಮನೆ)",
    "Ashtama Shani (8th from Moon)": "ಅಷ್ಟಮ ಶನಿ (ಚಂದ್ರನಿಂದ 8ನೇ ಮನೆ)",
    "No Sade Sati": "ಸಾಡೇಸಾತಿ ಇಲ್ಲ",
}

_RELATION = {"conjunct": "ಯುತಿ", "sign exchange": "ಪರಿವರ್ತನೆ", "mutual aspect": "ಪರಸ್ಪರ ದೃಷ್ಟಿ"}
_DIGNITY = {"exalted": "ಉಚ್ಚ", "own sign": "ಸ್ವಕ್ಷೇತ್ರ", "moolatrikona": "ಮೂಲತ್ರಿಕೋಣ"}
_WEAK = {"combust": "ಅಸ್ತ", "debilitated": "ನೀಚ", "combust and debilitated": "ಅಸ್ತ ಮತ್ತು ನೀಚ"}

# Sentences with values in them. Planet and sign names left in English here are translated by L() afterwards.
_PATTERNS = [(re.compile(p), r) for p, r in [
    # titles
    (r"^Sarvashtakavarga by house \(total (\d+)\)$", r"ಸರ್ವಾಷ್ಟಕವರ್ಗ - ಭಾವವಾರು (ಒಟ್ಟು \1)"),
    (r"^Jaimini Chara Karakas \(Atmakaraka (.+), Karakamsha (\w+)\)$", r"ಜೈಮಿನಿ ಚರ ಕಾರಕಗಳು (ಆತ್ಮಕಾರಕ \1, ಕಾರಕಾಂಶ \2)"),
    (r"^Predictions - month by month, (\d+)$", r"ಭವಿಷ್ಯ - ತಿಂಗಳವಾರು, \1"),
    # Sri / Indu Lagna notes
    (r"Moon is ([\d.]+)% through its nakshatra, so Lagna \+ ([\d.]+)°",
     r"ಚಂದ್ರ ತನ್ನ ನಕ್ಷತ್ರದಲ್ಲಿ \1% ಸಾಗಿದೆ, ಆದ್ದರಿಂದ ಲಗ್ನ + \2°"),
    (r"9th lords (\w+) \+ (\w+) = (\d+) kala; remainder (\d+) signs from the Moon",
     r"9ನೇ ಅಧಿಪತಿಗಳು \1 + \2 = \3 ಕಲಾ; ಚಂದ್ರನಿಂದ \4ನೇ ರಾಶಿ"),
    (r"Sun at sunrise ([\d.]+)° \+ ([\d.]+) hours after sunrise \(30° per hour\)",
     r"ಸೂರ್ಯೋದಯದಲ್ಲಿ ಸೂರ್ಯ \1° + ಸೂರ್ಯೋದಯದ ನಂತರ \2 ಗಂಟೆ (ಗಂಟೆಗೆ 30°)"),
    # yoga details
    (r" \((\w+) is (combust and debilitated|combust|debilitated), so the yoga is weakened\)",
     lambda m: f" ({m[1]} {_WEAK[m[2]]}, ಆದ್ದರಿಂದ ಯೋಗ ದುರ್ಬಲ)"),
    (r"(\w+) is (exalted|own sign|moolatrikona) in (\w+), house (\d+) \(a kendra\)\.",
     lambda m: f"{m[1]} - {_DIGNITY[m[2]]}, {m[3]} ರಾಶಿ, {m[4]}ನೇ ಮನೆ (ಕೇಂದ್ರ)."),
    (r"Jupiter is in house (\d+) from the Moon\.", r"ಚಂದ್ರನಿಂದ \1ನೇ ಮನೆಯಲ್ಲಿ ಗುರು ಇದ್ದಾನೆ."),
    (r"(\w+) and (\w+) together in (\w+), house (\d+)\.", r"\1 ಮತ್ತು \2 ಒಟ್ಟಿಗೆ: \3 ರಾಶಿ, \4ನೇ ಮನೆ."),
    (r"(\w+) rules houses (\d+) \(kendra\) and (\d+) \(trikona\); placed in house (\d+)\.",
     r"\1: \2ನೇ (ಕೇಂದ್ರ) ಮತ್ತು \3ನೇ (ತ್ರಿಕೋಣ) ಮನೆಗಳ ಅಧಿಪತಿ; ಇರುವುದು \4ನೇ ಮನೆಯಲ್ಲಿ."),
    (r"Lord of ([\d, ]+) \((\w+)\) and lord of ([\d, ]+) \((\w+)\) are in (conjunct|sign exchange|mutual aspect)\.",
     lambda m: f"{m[1]}ನೇ ಮನೆಯ ಅಧಿಪತಿ ({m[2]}) ಮತ್ತು {m[3]}ನೇ ಮನೆಯ ಅಧಿಪತಿ ({m[4]}): {_RELATION[m[5]]}."),
    (r"Lord of house (\d+) \((\w+)\) is placed in house (\d+)\.", r"\1ನೇ ಮನೆಯ ಅಧಿಪತಿ (\2) \3ನೇ ಮನೆಯಲ್ಲಿದ್ದಾನೆ."),
    (r"^Debilitated (\w+): ", r"ನೀಚ \1: "),
    (r"\(lord of its exaltation sign\)", "(ಉಚ್ಚ ರಾಶಿಯ ಅಧಿಪತಿ)"),
    (r"\(lord of (\w+)\)", r"(\1 ರಾಶಿಯ ಅಧಿಪತಿ)"),
    (r"\(exalted in (\w+)\)", r"(\1 ರಾಶಿಯಲ್ಲಿ ಉಚ್ಚ)"),
    (r" is in a kendra from Lagna or Moon", " ಲಗ್ನ ಅಥವಾ ಚಂದ್ರನಿಂದ ಕೇಂದ್ರದಲ್ಲಿದೆ"),
    # yoga names
    (r"\bBhadra Yoga\b", "ಭದ್ರ ಯೋಗ"),
    (r"\bRuchaka\b", "ರುಚಕ"),
    (r"\bHamsa\b", "ಹಂಸ"),
    (r"\bMalavya\b", "ಮಾಲವ್ಯ"),
    (r"\bShasha\b", "ಶಶ"),
    (r"\bPancha Mahapurusha\b", "ಪಂಚ ಮಹಾಪುರುಷ"),
    (r"\bGaja Kesari\b", "ಗಜಕೇಸರಿ"),
    (r"\bBudha-Aditya\b", "ಬುಧಾದಿತ್ಯ"),
    (r"\bChandra-Mangala\b", "ಚಂದ್ರ-ಮಂಗಳ"),
    (r"\bYogakaraka Planet\b", "ಯೋಗಕಾರಕ ಗ್ರಹ"),
    (r"\bKendra-Trikona\b", "ಕೇಂದ್ರ-ತ್ರಿಕೋಣ"),
    (r"\bDharma-Karmadhipati\b", "ಧರ್ಮ-ಕರ್ಮಾಧಿಪತಿ"),
    (r"\bNeecha Bhanga\b", "ನೀಚಭಂಗ"),
    (r"\bHarsha Viparita\b", "ಹರ್ಷ ವಿಪರೀತ"),
    (r"\bSarala Viparita\b", "ಸರಳ ವಿಪರೀತ"),
    (r"\bVimala Viparita\b", "ವಿಮಲ ವಿಪರೀತ"),
    (r"\bRaja Yoga\b", "ರಾಜಯೋಗ"),
    # small marks
    (r" \((?:" + "|".join(RASI_ENGLISH.values()) + r")\)", ""),
    (r"\(P(\d)\)", r"(ಪಾದ \1)"),
]]

# "Surya", "Guru" … without the English name in brackets
_SHORT = {en.split(" (")[0]: kn for en, kn, *_ in _PLANETS if " (" in en}
_SHORT_RE = re.compile(r"\b(" + "|".join(_SHORT) + r")\b")
_CODE_RE = re.compile(r"\b(" + "|".join(k for k in _GRAHA_KEYS if k != "Lag") + r")\b")  # Su, Mo, Ma …


def to_kannada(text: str) -> str:
    hit = _EXACT.get(text)
    if hit is not None:
        return hit
    for pattern, repl in _PATTERNS:
        text = pattern.sub(repl, text)
    m = re.match(r"^Transit \(Gochar\) positions today - Saturn: (.*)$", text)
    if m:
        return "ಇಂದಿನ ಗೋಚಾರ - ಶನಿ: " + _EXACT.get(m[1], m[1])
    text = L(text, "kn")
    text = _SHORT_RE.sub(lambda k: _SHORT[k[1]], text)
    return _CODE_RE.sub(lambda k: graha_label(k[1], "kn"), text)
