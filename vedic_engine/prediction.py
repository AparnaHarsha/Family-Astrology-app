"""Rule-based Parashari predictions (monthly, yearly, 5-year), split by life area.

Each period is scored from two classical sources:
  * Vimshottari dasha: the Mahadasha, Antardasha and Pratyantar lords running. A lord is
    judged by its dignity, the house it sits in and the houses it rules (from the Lagna), and
    counts fully for a life area when it rules, occupies or signifies (karaka) that area.
  * Gochar (transit) counted from the natal Moon sign, with the transiting planet's own
    Ashtakavarga points in the sign it is passing through. Sade Sati, Kantaka and Ashtama
    Shani are marked. Benefics passing through an area's houses help it; malefics help only
    in the upachaya houses (3, 6, 10, 11).
Monthly views include the fast planets (Sun, Mars, Mercury, Venus); yearly and 5-year views
use only the slow ones (Jupiter, Saturn, Rahu, Ketu), since the fast ones average out.
"""

from __future__ import annotations

import datetime
import html

import swisseph as swe

from .ashtakavarga import compute_ashtakavarga
from .constants import RASI_LORDS, RASIS
from .dasha import compute_vimshottari_periods, fmt_date, running_path
from .i18n import _ORDER, _TEXT, rasi_label, t
from .i18n_render import L
from .swe_lock import with_swe_lock

SUN, MOON, MARS = "Surya (Sun)", "Chandra (Moon)", "Mangala (Mars)"
MERCURY, JUPITER, VENUS = "Budha (Mercury)", "Guru (Jupiter)", "Shukra (Venus)"
SATURN, RAHU, KETU = "Shani (Saturn)", "Rahu (North Node)", "Ketu (South Node)"
SHORT_TO_FULL = {
    "Sun": SUN, "Moon": MOON, "Mars": MARS, "Mercury": MERCURY, "Jupiter": JUPITER,
    "Venus": VENUS, "Saturn": SATURN, "Rahu": RAHU, "Ketu": KETU,
}

# Life areas: houses counted from the Lagna, and natural significators (karakas)
AREAS = {
    "career": {"houses": (10, 6, 11), "karakas": (SUN, SATURN), "icon": "💼"},
    "money": {"houses": (2, 11), "karakas": (JUPITER,), "icon": "💰"},
    "health": {"houses": (1, 6, 8), "karakas": (SUN,), "icon": "🩺"},
    "family": {"houses": (4, 2), "karakas": (MOON,), "icon": "🏡"},
    "marriage": {"houses": (7,), "karakas": (VENUS,), "icon": "💞"},
    "education": {"houses": (4, 5), "karakas": (MERCURY, JUPITER), "icon": "📚"},
}

# Favourable transit houses counted from the natal Moon (classical Gochar)
GOCHAR_GOOD = {
    SUN: (3, 6, 10, 11),
    MARS: (3, 6, 11),
    MERCURY: (2, 4, 6, 8, 10, 11),
    JUPITER: (2, 5, 7, 9, 11),
    VENUS: (1, 2, 3, 4, 5, 8, 9, 11, 12),
    SATURN: (3, 6, 11),
    RAHU: (3, 6, 11),
    KETU: (3, 6, 11),
}
# (weight when favourable, penalty when not)
GOCHAR_WEIGHT = {
    JUPITER: (1.2, 0.6), SATURN: (1.2, 0.4), RAHU: (0.6, 0.4), KETU: (0.5, 0.4),
    SUN: (0.5, 0.5), MARS: (0.5, 0.5), MERCURY: (0.3, 0.3), VENUS: (0.3, 0.3),
}
SATURN_HARD = (12, 1, 2, 4, 8)  # Sade Sati, Kantaka (4th) and Ashtama (8th) Shani
SLOW = (JUPITER, SATURN, RAHU, KETU)
FAST = (SUN, MARS, MERCURY, VENUS)
BENEFICS = {JUPITER, VENUS, MERCURY}
LEVEL_WEIGHTS = (0.3, 0.4, 0.3)
LEVEL_NAMES = ("Mahadasha", "Antardasha", "Pratyantar")
_SWE_IDS = ((SUN, swe.SUN), (MARS, swe.MARS), (MERCURY, swe.MERCURY), (JUPITER, swe.JUPITER),
            (VENUS, swe.VENUS), (SATURN, swe.SATURN))


def _house(from_idx: int, to_idx: int) -> int:
    return (to_idx - from_idx) % 12 + 1


def ruled_houses(planet: str, lagna_idx: int) -> list:
    return [h for h in range(1, 13) if RASI_LORDS[RASIS[(lagna_idx + h - 1) % 12]] == planet]


def _rulership_score(planet: str, lagna_idx: int) -> float:
    s = 0.0
    for h in ruled_houses(planet, lagna_idx):
        if h in (1, 5, 9):
            s += 1.0
        elif h in (4, 7, 10):
            s += 0.4
        elif h in (6, 8, 12):
            s -= 0.75
    return s


def lord_quality(planet: str, chart: dict) -> float:
    """How well a dasha lord can give results, from -2 (weak) to +2 (strong)."""
    lagna_idx = RASIS.index(chart["lagna"]["rasi"])
    g = chart["grahas"][planet]
    status = chart.get("planet_status", {}).get(planet, {})
    q = {"Exalted": 1.5, "Moolatrikona": 1.0, "Own Sign": 1.0, "Debilitated": -1.5}.get(
        status.get("dignity") or "", 0.0
    )
    if status.get("combust"):
        q -= 0.5
    h = _house(lagna_idx, RASIS.index(g["rasi"]))
    q += {1: 1, 5: 1, 9: 1, 4: 0.5, 7: 0.5, 10: 0.5, 11: 0.5, 2: 0, 3: 0, 6: -1, 8: -1, 12: -1}[h]
    if planet in (RAHU, KETU):
        q += 0.5 * _rulership_score(RASI_LORDS[g["rasi"]], lagna_idx)
    else:
        q += _rulership_score(planet, lagna_idx)
    return max(-2.0, min(2.0, q))


def _relevance(planet: str, area: str, chart: dict, lagna_idx: int) -> float:
    spec = AREAS[area]
    houses = set(spec["houses"])
    g = chart["grahas"][planet]
    if planet in spec["karakas"]:
        return 1.0
    if _house(lagna_idx, RASIS.index(g["rasi"])) in houses:
        return 1.0
    node = planet in (RAHU, KETU)
    ruler = RASI_LORDS[g["rasi"]] if node else planet
    if houses & set(ruled_houses(ruler, lagna_idx)):
        return 0.7 if node else 1.0
    return 0.35


@with_swe_lock
def transit_signs(when_utc: datetime.datetime, ayanamsa_mode: int, node_mode: int) -> dict:
    """Sidereal sign index (0 = Mesha) of each transiting planet."""
    swe.set_sid_mode(ayanamsa_mode)
    hour = when_utc.hour + when_utc.minute / 60.0
    jd = swe.julday(when_utc.year, when_utc.month, when_utc.day, hour)
    out = {}
    for label, pid in _SWE_IDS + ((RAHU, node_mode),):
        lon = float(swe.calc_ut(jd, pid, swe.FLG_SIDEREAL)[0][0]) % 360.0
        out[label] = int(lon // 30) % 12
    out[KETU] = (out[RAHU] + 6) % 12
    return out


def build_context(chart: dict, ayanamsa_mode: int, node_mode: int) -> dict:
    """Everything that does not change with the date, computed once per kundli."""
    lagna_idx = RASIS.index(chart["lagna"]["rasi"])
    moon = chart["grahas"][MOON]
    av = compute_ashtakavarga(chart["grahas"], chart["lagna"]["rasi"])
    planets = list(SHORT_TO_FULL.values())
    return {
        "lagna_idx": lagna_idx,
        "moon_idx": RASIS.index(moon["rasi"]),
        "bav": av["bav"],
        "periods": compute_vimshottari_periods(moon["lon"], chart["local_dt"]),
        "quality": {p: lord_quality(p, chart) for p in planets},
        "relevance": {(p, a): _relevance(p, a, chart, lagna_idx) for p in planets for a in AREAS},
        "tz": chart["local_dt"].tzinfo,
        "ayanamsa_mode": ayanamsa_mode,
        "node_mode": node_mode,
    }


def _local_noon(ctx: dict, year: int, month: int, day: int) -> datetime.datetime:
    naive = datetime.datetime(year, month, day, 12, 0)
    tz = ctx["tz"]
    if hasattr(tz, "localize"):
        return tz.localize(naive)
    return naive.replace(tzinfo=tz)


def score_sample(ctx: dict, when: datetime.datetime, include_fast: bool) -> dict:
    """Scores for one moment. contrib[area] = list of (value, reason)."""
    path = running_path(ctx["periods"], when)
    signs = transit_signs(when.astimezone(datetime.timezone.utc), ctx["ayanamsa_mode"], ctx["node_mode"])
    contrib = {a: [] for a in AREAS}

    for level, p in enumerate(path[:3]):
        full = SHORT_TO_FULL[p["lord"]]
        q = ctx["quality"][full]
        for a in AREAS:
            v = LEVEL_WEIGHTS[level] * q * ctx["relevance"][(full, a)]
            contrib[a].append((v, ("dasha", p["lord"], LEVEL_NAMES[level])))

    for pl in SLOW + (FAST if include_fast else ()):
        s = signs[pl]
        hm = _house(ctx["moon_idx"], s)
        hl = _house(ctx["lagna_idx"], s)
        w, pen = GOCHAR_WEIGHT[pl]
        if pl == SATURN and hm in SATURN_HARD:
            g = -w
        else:
            g = w if hm in GOCHAR_GOOD[pl] else -pen
        if pl in ctx["bav"]:
            g += (ctx["bav"][pl][s] - 4) * 0.15 * w
        g *= 0.6
        if pl == SATURN and hm in (12, 1, 2):
            reason = ("sadesati",)
        elif pl == SATURN and hm == 8:
            reason = ("ashtama",)
        elif pl == SATURN and hm == 4:
            reason = ("kantaka",)
        else:
            reason = ("transit", pl, hm)
        for a in AREAS:
            v = g
            if hl in AREAS[a]["houses"]:
                if pl in BENEFICS:
                    v += 0.4 * w
                elif hl in (3, 6, 10, 11):
                    v += 0.25 * w
                else:
                    v -= 0.3 * w
            if reason[0] in ("sadesati", "ashtama") and a == "health":
                v -= 0.3
            contrib[a].append((v, reason))

    scores = {a: sum(v for v, _ in contrib[a]) for a in AREAS}
    return {"path": path, "signs": signs, "scores": scores, "contrib": contrib}


def stars(score: float) -> int:
    return max(1, min(5, int(round(3 + score * 0.9))))


def rating_key(n_stars: int) -> str:
    return "good" if n_stars >= 4 else ("avg" if n_stars == 3 else "bad")


def _combine(samples: list) -> dict:
    """Average several samples into one result."""
    n = len(samples)
    scores = {a: sum(s["scores"][a] for s in samples) / n for a in AREAS}
    reasons = {}
    for a in AREAS:
        agg = {}
        for s in samples:
            for v, r in s["contrib"][a]:
                agg[r] = agg.get(r, 0.0) + v / n
        ranked = sorted(agg.items(), key=lambda kv: -abs(kv[1]))
        reasons[a] = [(r, v) for r, v in ranked if abs(v) >= 0.12][:3]
    overall = sum(scores.values()) / len(scores)
    mid = samples[n // 2]
    return {"scores": scores, "overall": overall, "reasons": reasons, "path": mid["path"], "signs": mid["signs"]}


def predict_month(ctx: dict, year: int, month: int) -> dict:
    samples = [score_sample(ctx, _local_noon(ctx, year, month, d), True) for d in (1, 8, 15, 22, 28)]
    return _combine(samples)


def predict_year(ctx: dict, year: int, first_month: int = 1) -> dict:
    """One calendar year (or its remaining months from first_month), sampled on the 15th of each month."""
    month_numbers = list(range(first_month, 13))
    monthly = [score_sample(ctx, _local_noon(ctx, year, m, 15), False) for m in month_numbers]
    result = _combine(monthly)
    result["months"] = [_combine([s]) for s in monthly]
    result["month_numbers"] = month_numbers
    result["year"] = year
    return result


def predict_years(ctx: dict, start_year: int, first_month: int = 1, end_year: int | None = None) -> dict:
    """From first_month of start_year to the end of end_year (default: 4 more years, e.g. Dec 2026 to 2030)."""
    end_year = end_year if end_year is not None else start_year + 4
    years = [predict_year(ctx, y, first_month if y == start_year else 1) for y in range(start_year, end_year + 1)]
    events = []
    # Antardasha changes: exact dates
    start = _local_noon(ctx, start_year, first_month, 1)
    end = _local_noon(ctx, end_year + 1, 1, 1)
    for md in ctx["periods"]:
        for ad in md["subs"]:
            if start <= ad["start"] < end:
                events.append((ad["start"], ("ad", md["lord"], ad["lord"])))
    # Slow planets changing sign: month of change (from the monthly samples)
    prev = None
    for yr in years:
        for m, mres in zip(yr["month_numbers"], yr["months"]):
            signs = mres["signs"]
            if prev is not None:
                for pl in (JUPITER, SATURN, RAHU):
                    if signs[pl] != prev[pl]:
                        when = _local_noon(ctx, yr["year"], m, 15)
                        events.append((when, ("sign", pl, signs[pl], _house(ctx["moon_idx"], signs[pl]))))
            prev = signs
    events.sort(key=lambda e: e[0])
    return {"years": years, "events": events}


def period_label(res: dict, lang: str = "en") -> str:
    """'2027', or 'December 2026' / 'September–December 2026' for a part year."""
    months = res["month_numbers"]
    if months[0] == 1 and months[-1] == 12:
        return str(res["year"])
    if len(months) == 1:
        return f"{month_name(months[0], lang)} {res['year']}"
    return f"{month_name(months[0], lang)}–{month_name(months[-1], lang)} {res['year']}"


def dasha_spans(res: dict, lang: str = "en") -> list:
    """Mahadasha › Antardasha running in each stretch of months: [(months text, chain)]."""
    spans = []
    for m, mres in zip(res["month_numbers"], res["months"]):
        chain = dasha_chain(mres["path"], lang, 2)
        if spans and spans[-1][2] == chain:
            spans[-1][1] = m
        else:
            spans.append([m, m, chain])
    out = []
    for a, b, chain in spans:
        months = month_name(a, lang) if a == b else f"{month_name(a, lang)}–{month_name(b, lang)}"
        out.append((months, chain))
    return out


def best_and_care_months(res: dict, lang: str = "en", count: int = 2):
    """Best months and months needing care, by the overall score."""
    if len(res["months"]) < 4:
        return [], []
    ranked = sorted(zip(res["month_numbers"], res["months"]), key=lambda mr: mr[1]["overall"])
    best = [month_name(m, lang) for m, r in reversed(ranked[-count:]) if stars(r["overall"]) >= 3]
    care = [month_name(m, lang) for m, r in ranked[:count] if stars(r["overall"]) <= 3]
    return best, care


# ---------------------------------------------------------------------------
# Text (English, Kannada, Telugu, Tamil, Hindi)
# ---------------------------------------------------------------------------

_TEXT.update({
    "tab_predict": ("Predictions", "ಭವಿಷ್ಯ", "భవిష్య ఫలాలు", "பலன்கள்", "भविष्यफल"),
    "pr_month": ("Monthly", "ಮಾಸಿಕ", "నెలవారీ", "மாத பலன்", "मासिक"),
    "pr_year": ("Yearly", "ವಾರ್ಷಿಕ", "వార్షిక", "வருட பலன்", "वार्षिक"),
    "pr_5yr": ("5 Years", "5 ವರ್ಷ", "5 సంవత్సరాలు", "5 ஆண்டுகள்", "5 वर्ष"),
    "pr_pick_month": ("Month", "ತಿಂಗಳು", "నెల", "மாதம்", "महीना"),
    "pr_pick_year": ("Year", "ವರ್ಷ", "సంవత్సరం", "ஆண்டு", "वर्ष"),
    "pr_from_year": ("Starting year", "ಆರಂಭದ ವರ್ಷ", "ప్రారంభ సంవత్సరం", "தொடக்க ஆண்டு", "आरंभ वर्ष"),
    "pr_dasha": ("Dasha running: {chain}", "ನಡೆಯುತ್ತಿರುವ ದಶೆ: {chain}", "నడుస్తున్న దశ: {chain}",
                 "நடப்பு தசை: {chain}", "चल रही दशा: {chain}"),
    "pr_note": (
        "These predictions follow classical Parashari rules: Vimshottari dasha, Gochar counted from the Moon sign, "
        "and Ashtakavarga points. They show tendencies, not certainties.",
        "ಈ ಭವಿಷ್ಯ ಶಾಸ್ತ್ರೀಯ ಪರಾಶರ ನಿಯಮಗಳನ್ನು ಅನುಸರಿಸುತ್ತದೆ: ವಿಂಶೋತ್ತರಿ ದಶೆ, ಚಂದ್ರ ರಾಶಿಯಿಂದ ಗೋಚಾರ ಮತ್ತು ಅಷ್ಟಕವರ್ಗ ಬಿಂದುಗಳು. "
        "ಇವು ಸಾಧ್ಯತೆಗಳು, ಖಚಿತ ಫಲವಲ್ಲ.",
        "ఈ ఫలాలు శాస్త్రీయ పరాశర నియమాల ఆధారంగా: వింశోత్తరి దశ, చంద్ర రాశి నుండి గోచారం, అష్టకవర్గ బిందువులు. "
        "ఇవి సూచనలు మాత్రమే, ఖచ్చితమైనవి కావు.",
        "இந்தப் பலன்கள் பாரம்பரிய பராசர விதிகளின்படி: விம்சோத்தரி தசை, சந்திர ராசியிலிருந்து கோச்சாரம், அஷ்டகவர்க்கப் புள்ளிகள். "
        "இவை போக்குகள் மட்டுமே, உறுதியானவை அல்ல.",
        "ये भविष्यफल शास्त्रीय पाराशरी नियमों पर आधारित हैं: विंशोत्तरी दशा, चंद्र राशि से गोचर और अष्टकवर्ग अंक। "
        "ये संकेत हैं, निश्चित फल नहीं।",
    ),
    "pr_months_table": ("Month by month", "ತಿಂಗಳವಾರು", "నెలవారీగా", "மாதவாரியாக", "माह-दर-माह"),
    "pr_years_table": ("Year by year", "ವರ್ಷವಾರು", "సంవత్సరం వారీగా", "ஆண்டுவாரியாக", "वर्ष-दर-वर्ष"),
    "pr_turning": ("Key turning points", "ಮುಖ್ಯ ಬದಲಾವಣೆಯ ಸಮಯಗಳು", "ముఖ్యమైన మలుపులు", "முக்கிய திருப்புமுனைகள்",
                   "मुख्य बदलाव के समय"),
    "pr_turning_note": ("Sign changes are to the nearest month.", "ರಾಶಿ ಬದಲಾವಣೆಗಳು ಹತ್ತಿರದ ತಿಂಗಳಿಗೆ.",
                        "రాశి మార్పులు సమీప నెలకు.", "ராசி மாற்றங்கள் அருகிலுள்ள மாதத்திற்கு.",
                        "राशि परिवर्तन निकटतम महीने तक।"),
    "pr_start_mode": ("Start of the 5 years", "5 ವರ್ಷಗಳ ಆರಂಭ", "5 సంవత్సరాల ప్రారంభం", "5 ஆண்டுகளின் தொடக்கம்",
                      "5 वर्षों की शुरुआत"),
    "pr_auto": ("Automatic (from now: {month})", "ಸ್ವಯಂಚಾಲಿತ (ಈಗಿನಿಂದ: {month})", "ఆటోమేటిక్ (ఇప్పటి నుండి: {month})",
                "தானியங்கி (இப்போதிலிருந்து: {month})", "स्वचालित (अभी से: {month})"),
    "pr_manual": ("Choose myself", "ನಾನೇ ಆಯ್ಕೆ ಮಾಡುತ್ತೇನೆ", "నేనే ఎంచుకుంటాను", "நானே தேர்வு செய்கிறேன்", "मैं खुद चुनूँगा"),
    "pr_start_month": ("Starting month", "ಆರಂಭದ ತಿಂಗಳು", "ప్రారంభ నెల", "தொடக்க மாதம்", "आरंभ माह"),
    "pr_pick_detail": ("Click a year to see its detailed prediction",
                       "ವಿವರವಾದ ಭವಿಷ್ಯ ನೋಡಲು ವರ್ಷದ ಮೇಲೆ ಕ್ಲಿಕ್ ಮಾಡಿ",
                       "వివరమైన ఫలాల కోసం సంవత్సరంపై క్లిక్ చేయండి",
                       "விரிவான பலன்களுக்கு ஆண்டைக் கிளிக் செய்யுங்கள்",
                       "विस्तृत भविष्यफल देखने के लिए वर्ष पर क्लिक करें"),
    "pr_detail_title": ("Detailed prediction: {period}", "ವಿವರವಾದ ಭವಿಷ್ಯ: {period}", "వివరమైన ఫలాలు: {period}",
                        "விரிவான பலன்கள்: {period}", "विस्तृत भविष्यफल: {period}"),
    "pr_dasha_year": ("Dasha during this period", "ಈ ಅವಧಿಯ ದಶೆಗಳು", "ఈ కాలంలో దశలు", "இந்தக் காலத்தின் தசைகள்",
                      "इस अवधि की दशाएँ"),
    "pr_best_months": ("🌟 Best months: {months}", "🌟 ಉತ್ತಮ ತಿಂಗಳುಗಳು: {months}", "🌟 మంచి నెలలు: {months}",
                       "🌟 சிறந்த மாதங்கள்: {months}", "🌟 सबसे अच्छे महीने: {months}"),
    "pr_care_months": ("⚠️ Months needing care: {months}", "⚠️ ಎಚ್ಚರಿಕೆ ಬೇಕಾದ ತಿಂಗಳುಗಳು: {months}",
                       "⚠️ జాగ్రత్త అవసరమైన నెలలు: {months}", "⚠️ கவனம் தேவைப்படும் மாதங்கள்: {months}",
                       "⚠️ सावधानी वाले महीने: {months}"),
    "pr_events_year": ("Changes during this period", "ಈ ಅವಧಿಯ ಬದಲಾವಣೆಗಳು", "ఈ కాలంలో మార్పులు",
                       "இந்தக் காலத்தின் மாற்றங்கள்", "इस अवधि के बदलाव"),
    "pr_no_events": ("No major dasha or sign changes in this period.", "ಈ ಅವಧಿಯಲ್ಲಿ ದೊಡ್ಡ ದಶೆ ಅಥವಾ ರಾಶಿ ಬದಲಾವಣೆಗಳಿಲ್ಲ.",
                     "ఈ కాలంలో పెద్ద దశ లేదా రాశి మార్పులు లేవు.", "இந்தக் காலத்தில் பெரிய தசை அல்லது ராசி மாற்றங்கள் இல்லை.",
                     "इस अवधि में कोई बड़ा दशा या राशि परिवर्तन नहीं।"),
    "pr_col_period": ("Period", "ಅವಧಿ", "కాలం", "காலம்", "अवधि"),
    "pr_col_dasha": ("Dasha", "ದಶೆ", "దశ", "தசை", "दशा"),
    "pr_why": ("Why", "ಕಾರಣ", "కారణం", "காரணம்", "कारण"),
    "pr_area_overall": ("Overall", "ಒಟ್ಟಾರೆ", "మొత్తం", "ஒட்டுமொத்தம்", "कुल मिलाकर"),
    "pr_area_career": ("Career & work", "ಉದ್ಯೋಗ ಮತ್ತು ಕೆಲಸ", "ఉద్యోగం & వృత్తి", "தொழில் & வேலை", "करियर और काम"),
    "pr_area_money": ("Money & wealth", "ಹಣ ಮತ್ತು ಸಂಪತ್ತು", "ధనం & ఆస్తి", "பணம் & செல்வம்", "धन और संपत्ति"),
    "pr_area_health": ("Health", "ಆರೋಗ್ಯ", "ఆరోగ్యం", "உடல்நலம்", "स्वास्थ्य"),
    "pr_area_family": ("Family & home", "ಕುಟುಂಬ ಮತ್ತು ಮನೆ", "కుటుంబం & ఇల్లు", "குடும்பம் & வீடு", "परिवार और घर"),
    "pr_area_marriage": ("Marriage & partnership", "ವಿವಾಹ ಮತ್ತು ಸಂಗಾತಿ", "వివాహం & భాగస్వామ్యం", "திருமணம் & கூட்டு",
                         "विवाह और साझेदारी"),
    "pr_area_education": ("Education & learning", "ವಿದ್ಯೆ ಮತ್ತು ಕಲಿಕೆ", "విద్య & అభ్యాసం", "கல்வி & கற்றல்",
                          "शिक्षा और अध्ययन"),
    "pr_rate_good": ("Good", "ಶುಭ", "శుభం", "நல்லது", "शुभ"),
    "pr_rate_avg": ("Average", "ಸಾಧಾರಣ", "సాధారణం", "சராசரி", "सामान्य"),
    "pr_rate_bad": ("Difficult", "ಕಷ್ಟಕರ", "కష్టం", "சிரமம்", "कठिन"),
    # Reasons
    "pr_r_dasha_good": ("{lord} {level} supports this", "{lord} {level} ಇದಕ್ಕೆ ಬೆಂಬಲ", "{lord} {level} దీనికి అనుకూలం",
                        "{lord} {level} இதற்குச் சாதகம்", "{lord} {level} इसके लिए अनुकूल"),
    "pr_r_dasha_bad": ("{lord} {level} is weak for this", "{lord} {level} ಇದಕ್ಕೆ ದುರ್ಬಲ", "{lord} {level} దీనికి బలహీనం",
                       "{lord} {level} இதற்குப் பலவீனம்", "{lord} {level} इसके लिए कमज़ोर"),
    "pr_r_tr_good": ("{planet} transiting the {h} house from the Moon (favourable)",
                     "{planet} ಚಂದ್ರನಿಂದ {h}ನೇ ಮನೆಯಲ್ಲಿ ಗೋಚಾರ (ಶುಭ)", "{planet} చంద్రుని నుండి {h}వ ఇంట గోచారం (శుభం)",
                     "{planet} சந்திரனிலிருந்து {h}-ஆம் வீட்டில் கோச்சாரம் (சாதகம்)", "{planet} चंद्र से {h} भाव में गोचर (शुभ)"),
    "pr_r_tr_bad": ("{planet} transiting the {h} house from the Moon (unfavourable)",
                    "{planet} ಚಂದ್ರನಿಂದ {h}ನೇ ಮನೆಯಲ್ಲಿ ಗೋಚಾರ (ಅಶುಭ)", "{planet} చంద్రుని నుండి {h}వ ఇంట గోచారం (అశుభం)",
                    "{planet} சந்திரனிலிருந்து {h}-ஆம் வீட்டில் கோச்சாரம் (பாதகம்)", "{planet} चंद्र से {h} भाव में गोचर (अशुभ)"),
    "pr_r_sadesati": ("Saturn's Sade Sati is running", "ಶನಿ ಸಾಡೇಸಾತಿ ನಡೆಯುತ್ತಿದೆ", "ఏలినాటి శని నడుస్తోంది",
                      "ஏழரைச் சனி நடக்கிறது", "शनि की साढ़ेसाती चल रही है"),
    "pr_r_ashtama": ("Ashtama Shani (Saturn 8th from the Moon)", "ಅಷ್ಟಮ ಶನಿ (ಚಂದ್ರನಿಂದ 8ನೇ ಮನೆ)",
                     "అష్టమ శని (చంద్రుని నుండి 8వ ఇల్లు)", "அஷ்டமச் சனி (சந்திரனிலிருந்து 8-ஆம் வீடு)",
                     "अष्टम शनि (चंद्र से 8वाँ भाव)"),
    "pr_r_kantaka": ("Ardhashtama Shani (Saturn 4th from the Moon)", "ಅರ್ಧಾಷ್ಟಮ ಶನಿ (ಚಂದ್ರನಿಂದ 4ನೇ ಮನೆ)",
                     "అర్ధాష్టమ శని (చంద్రుని నుండి 4వ ఇల్లు)", "அர்த்தாஷ்டமச் சனி (சந்திரனிலிருந்து 4-ஆம் வீடு)",
                     "अर्धाष्टम शनि (चंद्र से 4था भाव)"),
    "pr_ev_ad": ("{date}: {md} Mahadasha – {ad} Antardasha begins", "{date}: {md} ಮಹಾದಶೆ – {ad} ಅಂತರ್ದಶೆ ಆರಂಭ",
                 "{date}: {md} మహాదశ – {ad} అంతర్దశ ప్రారంభం", "{date}: {md} மகாதசை – {ad} புக்தி தொடக்கம்",
                 "{date}: {md} महादशा – {ad} अंतर्दशा आरंभ"),
    "pr_ev_sign": ("{date}: {planet} moves into {sign} ({h} house from the Moon)",
                   "{date}: {planet} {sign} ರಾಶಿಗೆ ಪ್ರವೇಶ (ಚಂದ್ರನಿಂದ {h}ನೇ ಮನೆ)",
                   "{date}: {planet} {sign} రాశిలోకి ప్రవేశం (చంద్రుని నుండి {h}వ ఇల్లు)",
                   "{date}: {planet} {sign} ராசிக்குப் பெயர்ச்சி (சந்திரனிலிருந்து {h}-ஆம் வீடு)",
                   "{date}: {planet} का {sign} राशि में प्रवेश (चंद्र से {h} भाव)"),
})

# One short reading per area and rating
_SENTENCES = {
    ("career", "good"): (
        "A favourable time for work: progress, recognition or a new opportunity is likely. Put in effort and take initiative.",
        "ಕೆಲಸಕ್ಕೆ ಅನುಕೂಲಕರ ಸಮಯ: ಪ್ರಗತಿ, ಮನ್ನಣೆ ಅಥವಾ ಹೊಸ ಅವಕಾಶ ಸಿಗುವ ಸಾಧ್ಯತೆ ಇದೆ. ಶ್ರಮ ಹಾಕಿ ಮುಂದಾಗಿ.",
        "పనికి అనుకూల సమయం: పురోగతి, గుర్తింపు లేదా కొత్త అవకాశం రావచ్చు. శ్రమించి ముందడుగు వేయండి.",
        "வேலைக்கு சாதகமான நேரம்: முன்னேற்றம், அங்கீகாரம் அல்லது புதிய வாய்ப்பு கிடைக்கலாம். முயற்சி எடுத்து முன்னேறுங்கள்.",
        "काम के लिए अनुकूल समय: प्रगति, मान-सम्मान या नया अवसर मिल सकता है। मेहनत करें और पहल करें।",
    ),
    ("career", "avg"): (
        "Steady but ordinary results at work. Keep up regular effort; avoid sudden job changes without planning.",
        "ಕೆಲಸದಲ್ಲಿ ಸ್ಥಿರ ಆದರೆ ಸಾಧಾರಣ ಫಲ. ನಿಯಮಿತ ಶ್ರಮ ಮುಂದುವರಿಸಿ; ಯೋಜನೆ ಇಲ್ಲದೆ ಕೆಲಸ ಬದಲಾಯಿಸಬೇಡಿ.",
        "పనిలో స్థిరమైన కానీ సాధారణ ఫలితాలు. క్రమంగా శ్రమించండి; ప్రణాళిక లేకుండా ఉద్యోగం మార్చకండి.",
        "வேலையில் நிலையான ஆனால் சாதாரண பலன். தொடர்ந்து உழையுங்கள்; திட்டமின்றி வேலை மாற்ற வேண்டாம்.",
        "काम में स्थिर पर साधारण परिणाम। नियमित मेहनत जारी रखें; बिना योजना नौकरी न बदलें।",
    ),
    ("career", "bad"): (
        "Work may bring pressure, delays or disagreements with seniors. Be patient and avoid conflicts and big risks.",
        "ಕೆಲಸದಲ್ಲಿ ಒತ್ತಡ, ವಿಳಂಬ ಅಥವಾ ಮೇಲಧಿಕಾರಿಗಳೊಂದಿಗೆ ಭಿನ್ನಾಭಿಪ್ರಾಯ ಬರಬಹುದು. ತಾಳ್ಮೆ ಇರಲಿ; ಜಗಳ ಮತ್ತು ದೊಡ್ಡ ಅಪಾಯ ತಪ್ಪಿಸಿ.",
        "పనిలో ఒత్తిడి, ఆలస్యం లేదా పై అధికారులతో విభేదాలు రావచ్చు. ఓపికగా ఉండండి; గొడవలు, పెద్ద రిస్కులు వద్దు.",
        "வேலையில் அழுத்தம், தாமதம் அல்லது மேலதிகாரிகளுடன் கருத்து வேறுபாடு வரலாம். பொறுமையாக இருங்கள்; சண்டை, பெரிய ஆபத்துகளைத் தவிருங்கள்.",
        "काम में दबाव, देरी या वरिष्ठों से मतभेद हो सकते हैं। धैर्य रखें; झगड़े और बड़े जोखिम से बचें।",
    ),
    ("money", "good"): (
        "Good for income and savings; gains or a pending payment may come. A suitable time for planned investments.",
        "ಆದಾಯ ಮತ್ತು ಉಳಿತಾಯಕ್ಕೆ ಶುಭ; ಲಾಭ ಅಥವಾ ಬಾಕಿ ಹಣ ಬರಬಹುದು. ಯೋಜಿತ ಹೂಡಿಕೆಗೆ ಸೂಕ್ತ ಸಮಯ.",
        "ఆదాయం, పొదుపుకు శుభం; లాభం లేదా రావలసిన డబ్బు రావచ్చు. ప్రణాళికతో పెట్టుబడికి తగిన సమయం.",
        "வருமானம், சேமிப்புக்கு நல்லது; லாபம் அல்லது வர வேண்டிய பணம் வரலாம். திட்டமிட்ட முதலீட்டுக்கு ஏற்ற நேரம்.",
        "आय और बचत के लिए शुभ; लाभ या रुका हुआ पैसा मिल सकता है। सोच-समझकर निवेश के लिए उचित समय।",
    ),
    ("money", "avg"): (
        "Income and expenses stay balanced. Spend carefully and avoid lending large amounts.",
        "ಆದಾಯ ಮತ್ತು ಖರ್ಚು ಸಮತೋಲನದಲ್ಲಿರುತ್ತದೆ. ಎಚ್ಚರಿಕೆಯಿಂದ ಖರ್ಚು ಮಾಡಿ; ದೊಡ್ಡ ಮೊತ್ತ ಸಾಲ ಕೊಡಬೇಡಿ.",
        "ఆదాయం, ఖర్చు సమానంగా ఉంటాయి. జాగ్రత్తగా ఖర్చు చేయండి; పెద్ద మొత్తం అప్పు ఇవ్వకండి.",
        "வருமானமும் செலவும் சமமாக இருக்கும். கவனமாக செலவு செய்யுங்கள்; பெரிய தொகை கடன் கொடுக்க வேண்டாம்.",
        "आय और खर्च संतुलित रहेंगे। सोच-समझकर खर्च करें; बड़ी रकम उधार न दें।",
    ),
    ("money", "bad"): (
        "Expenses may rise or money may get stuck. Avoid speculation, loans and big purchases now.",
        "ಖರ್ಚು ಹೆಚ್ಚಬಹುದು ಅಥವಾ ಹಣ ಸಿಲುಕಬಹುದು. ಈಗ ಊಹಾಪೋಹದ ವ್ಯವಹಾರ, ಸಾಲ ಮತ್ತು ದೊಡ್ಡ ಖರೀದಿ ತಪ್ಪಿಸಿ.",
        "ఖర్చులు పెరగవచ్చు లేదా డబ్బు నిలిచిపోవచ్చు. ఇప్పుడు ఊహాజనిత పెట్టుబడులు, అప్పులు, పెద్ద కొనుగోళ్లు వద్దు.",
        "செலவு கூடலாம் அல்லது பணம் முடங்கலாம். இப்போது ஊக வணிகம், கடன், பெரிய வாங்குதல்களைத் தவிருங்கள்.",
        "खर्च बढ़ सकते हैं या पैसा अटक सकता है। अभी सट्टा, कर्ज़ और बड़ी खरीदारी से बचें।",
    ),
    ("health", "good"): (
        "Good energy and health. A good time to start healthy habits.",
        "ಉತ್ತಮ ಶಕ್ತಿ ಮತ್ತು ಆರೋಗ್ಯ. ಒಳ್ಳೆಯ ಅಭ್ಯಾಸಗಳನ್ನು ಆರಂಭಿಸಲು ಸೂಕ್ತ ಸಮಯ.",
        "మంచి శక్తి, ఆరోగ్యం. మంచి అలవాట్లు మొదలుపెట్టడానికి తగిన సమయం.",
        "நல்ல ஆற்றலும் உடல்நலமும். நல்ல பழக்கங்களைத் தொடங்க ஏற்ற நேரம்.",
        "अच्छी ऊर्जा और स्वास्थ्य। अच्छी आदतें शुरू करने का उचित समय।",
    ),
    ("health", "avg"): (
        "Health is generally fine; minor issues like tiredness or seasonal problems are possible. Keep regular rest and food.",
        "ಆರೋಗ್ಯ ಸಾಮಾನ್ಯವಾಗಿ ಚೆನ್ನಾಗಿರುತ್ತದೆ; ಆಯಾಸ ಅಥವಾ ಋತುಮಾನದ ಸಣ್ಣ ತೊಂದರೆ ಬರಬಹುದು. ಸರಿಯಾದ ವಿಶ್ರಾಂತಿ ಮತ್ತು ಆಹಾರ ಇರಲಿ.",
        "ఆరోగ్యం సాధారణంగా బాగుంటుంది; అలసట లేదా కాలానుగుణ చిన్న సమస్యలు రావచ్చు. సరైన విశ్రాంతి, ఆహారం పాటించండి.",
        "உடல்நலம் பொதுவாக நன்றாக இருக்கும்; சோர்வு அல்லது பருவகால சிறு பிரச்சினைகள் வரலாம். சரியான ஓய்வும் உணவும் அவசியம்.",
        "स्वास्थ्य सामान्यतः ठीक रहेगा; थकान या मौसमी छोटी परेशानियाँ हो सकती हैं। नियमित आराम और भोजन रखें।",
    ),
    ("health", "bad"): (
        "Take extra care of health; stress, low energy or an old problem may trouble you. Do not skip check-ups.",
        "ಆರೋಗ್ಯದ ಬಗ್ಗೆ ಹೆಚ್ಚಿನ ಕಾಳಜಿ ವಹಿಸಿ; ಒತ್ತಡ, ಶಕ್ತಿಹೀನತೆ ಅಥವಾ ಹಳೆಯ ತೊಂದರೆ ಕಾಡಬಹುದು. ತಪಾಸಣೆ ನಿರ್ಲಕ್ಷಿಸಬೇಡಿ.",
        "ఆరోగ్యంపై ఎక్కువ శ్రద్ధ పెట్టండి; ఒత్తిడి, నీరసం లేదా పాత సమస్య ఇబ్బంది పెట్టవచ్చు. పరీక్షలను నిర్లక్ష్యం చేయకండి.",
        "உடல்நலத்தில் கூடுதல் கவனம் தேவை; மன அழுத்தம், சோர்வு அல்லது பழைய பிரச்சினை தொந்தரவு தரலாம். பரிசோதனைகளைப் புறக்கணிக்க வேண்டாம்.",
        "स्वास्थ्य का विशेष ध्यान रखें; तनाव, कमज़ोरी या पुरानी समस्या परेशान कर सकती है। जाँच को नज़रअंदाज़ न करें।",
    ),
    ("family", "good"): (
        "A happy and peaceful time at home; good news, functions or support from family are likely.",
        "ಮನೆಯಲ್ಲಿ ಸಂತೋಷ ಮತ್ತು ಶಾಂತಿ; ಶುಭ ಸುದ್ದಿ, ಸಮಾರಂಭ ಅಥವಾ ಕುಟುಂಬದ ಬೆಂಬಲ ಸಿಗಬಹುದು.",
        "ఇంట్లో సంతోషం, శాంతి; శుభవార్త, వేడుకలు లేదా కుటుంబ మద్దతు లభించవచ్చు.",
        "வீட்டில் மகிழ்ச்சியும் அமைதியும்; நல்ல செய்தி, விழாக்கள் அல்லது குடும்ப ஆதரவு கிடைக்கலாம்.",
        "घर में सुख-शांति; शुभ समाचार, समारोह या परिवार का साथ मिल सकता है।",
    ),
    ("family", "avg"): (
        "Family life stays normal, with small ups and downs. Spend time together and talk things through.",
        "ಕುಟುಂಬ ಜೀವನ ಸಣ್ಣ ಏರಿಳಿತಗಳೊಂದಿಗೆ ಸಾಮಾನ್ಯವಾಗಿರುತ್ತದೆ. ಒಟ್ಟಿಗೆ ಸಮಯ ಕಳೆಯಿರಿ, ಮಾತನಾಡಿ ಬಗೆಹರಿಸಿ.",
        "కుటుంబ జీవితం చిన్న ఎత్తుపల్లాలతో సాధారణంగా ఉంటుంది. కలిసి సమయం గడపండి, మాట్లాడి పరిష్కరించుకోండి.",
        "குடும்ப வாழ்க்கை சிறு ஏற்ற இறக்கங்களுடன் சாதாரணமாக இருக்கும். ஒன்றாக நேரம் செலவிட்டு பேசித் தீர்த்துக் கொள்ளுங்கள்.",
        "पारिवारिक जीवन छोटे उतार-चढ़ाव के साथ सामान्य रहेगा। साथ समय बिताएँ और बात करके सुलझाएँ।",
    ),
    ("family", "bad"): (
        "Some tension or worry at home is possible, perhaps about an elder's health or property. Stay calm and avoid harsh words.",
        "ಮನೆಯಲ್ಲಿ ಸ್ವಲ್ಪ ಒತ್ತಡ ಅಥವಾ ಚಿಂತೆ ಇರಬಹುದು, ಹಿರಿಯರ ಆರೋಗ್ಯ ಅಥವಾ ಆಸ್ತಿ ಬಗ್ಗೆ. ಶಾಂತವಾಗಿರಿ, ಕಟು ಮಾತು ತಪ್ಪಿಸಿ.",
        "ఇంట్లో కొంత ఉద్రిక్తత లేదా ఆందోళన ఉండవచ్చు, పెద్దల ఆరోగ్యం లేదా ఆస్తి విషయంలో. ప్రశాంతంగా ఉండండి, కఠిన మాటలు వద్దు.",
        "வீட்டில் சிறிது பதற்றம் அல்லது கவலை இருக்கலாம், பெரியவர்களின் உடல்நலம் அல்லது சொத்து குறித்து. அமைதியாக இருங்கள், கடுஞ்சொற்களைத் தவிருங்கள்.",
        "घर में कुछ तनाव या चिंता हो सकती है, शायद बड़ों के स्वास्थ्य या संपत्ति को लेकर। शांत रहें, कटु वचन से बचें।",
    ),
    ("marriage", "good"): (
        "Harmony with spouse or partner; for the unmarried, marriage talks can move forward. Good for partnerships.",
        "ಸಂಗಾತಿಯೊಂದಿಗೆ ಸಾಮರಸ್ಯ; ಅವಿವಾಹಿತರಿಗೆ ವಿವಾಹ ಮಾತುಕತೆ ಮುಂದುವರಿಯಬಹುದು. ಪಾಲುದಾರಿಕೆಗೆ ಶುಭ.",
        "జీవిత భాగస్వామితో సామరస్యం; అవివాహితులకు పెళ్లి సంబంధాలు ముందుకు సాగవచ్చు. భాగస్వామ్యాలకు శుభం.",
        "வாழ்க்கைத் துணையுடன் இணக்கம்; திருமணம் ஆகாதவர்களுக்கு திருமணப் பேச்சு முன்னேறலாம். கூட்டுத் தொழிலுக்கு நல்லது.",
        "जीवनसाथी के साथ सामंजस्य; अविवाहितों के लिए विवाह की बात आगे बढ़ सकती है। साझेदारी के लिए शुभ।",
    ),
    ("marriage", "avg"): (
        "Relationships stay steady. Small misunderstandings can be solved with patience.",
        "ಸಂಬಂಧಗಳು ಸ್ಥಿರವಾಗಿರುತ್ತವೆ. ಸಣ್ಣ ತಪ್ಪುಗ್ರಹಿಕೆಗಳನ್ನು ತಾಳ್ಮೆಯಿಂದ ಬಗೆಹರಿಸಬಹುದು.",
        "సంబంధాలు స్థిరంగా ఉంటాయి. చిన్న అపార్థాలను ఓపికతో పరిష్కరించుకోవచ్చు.",
        "உறவுகள் நிலையாக இருக்கும். சிறு தவறான புரிதல்களைப் பொறுமையுடன் தீர்க்கலாம்.",
        "रिश्ते स्थिर रहेंगे। छोटी गलतफहमियाँ धैर्य से सुलझ सकती हैं।",
    ),
    ("marriage", "bad"): (
        "Differences with spouse or partner are possible; marriage plans may get delayed. Listen more and avoid ego clashes.",
        "ಸಂಗಾತಿಯೊಂದಿಗೆ ಭಿನ್ನಾಭಿಪ್ರಾಯ ಬರಬಹುದು; ವಿವಾಹ ಯೋಜನೆ ವಿಳಂಬವಾಗಬಹುದು. ಹೆಚ್ಚು ಕೇಳಿ, ಅಹಂಕಾರದ ಘರ್ಷಣೆ ತಪ್ಪಿಸಿ.",
        "భాగస్వామితో విభేదాలు రావచ్చు; పెళ్లి ప్రణాళికలు ఆలస్యం కావచ్చు. ఎక్కువగా వినండి, అహం గొడవలు వద్దు.",
        "துணையுடன் கருத்து வேறுபாடு வரலாம்; திருமணத் திட்டங்கள் தாமதமாகலாம். அதிகம் கேளுங்கள், அகங்கார மோதல்களைத் தவிருங்கள்.",
        "जीवनसाथी से मतभेद हो सकते हैं; विवाह की योजना में देरी हो सकती है। ज़्यादा सुनें, अहं के टकराव से बचें।",
    ),
    ("education", "good"): (
        "Good for study, exams and learning new skills; concentration and guidance from teachers are favourable.",
        "ಓದು, ಪರೀಕ್ಷೆ ಮತ್ತು ಹೊಸ ಕೌಶಲ್ಯ ಕಲಿಕೆಗೆ ಶುಭ; ಏಕಾಗ್ರತೆ ಮತ್ತು ಗುರುಗಳ ಮಾರ್ಗದರ್ಶನ ಅನುಕೂಲಕರ.",
        "చదువు, పరీక్షలు, కొత్త నైపుణ్యాలు నేర్చుకోవడానికి శుభం; ఏకాగ్రత, గురువుల మార్గదర్శనం అనుకూలం.",
        "படிப்பு, தேர்வுகள், புதிய திறன்கள் கற்க நல்லது; கவனமும் ஆசிரியர்களின் வழிகாட்டுதலும் சாதகம்.",
        "पढ़ाई, परीक्षा और नई कुशलता सीखने के लिए शुभ; एकाग्रता और गुरुओं का मार्गदर्शन अनुकूल।",
    ),
    ("education", "avg"): (
        "Studies go at a normal pace; regular practice brings results.",
        "ಓದು ಸಾಮಾನ್ಯ ವೇಗದಲ್ಲಿ ಸಾಗುತ್ತದೆ; ನಿಯಮಿತ ಅಭ್ಯಾಸದಿಂದ ಫಲ ಸಿಗುತ್ತದೆ.",
        "చదువు సాధారణ వేగంతో సాగుతుంది; క్రమమైన సాధనతో ఫలితం వస్తుంది.",
        "படிப்பு சாதாரண வேகத்தில் செல்லும்; தொடர் பயிற்சியால் பலன் கிடைக்கும்.",
        "पढ़ाई सामान्य गति से चलेगी; नियमित अभ्यास से परिणाम मिलेंगे।",
    ),
    ("education", "bad"): (
        "Distractions or obstacles in studies are possible. Keep a fixed timetable and avoid last-minute preparation.",
        "ಓದಿನಲ್ಲಿ ಗಮನ ಭಂಗ ಅಥವಾ ಅಡೆತಡೆ ಬರಬಹುದು. ನಿಗದಿತ ವೇಳಾಪಟ್ಟಿ ಇಟ್ಟುಕೊಳ್ಳಿ; ಕೊನೆ ಕ್ಷಣದ ತಯಾರಿ ತಪ್ಪಿಸಿ.",
        "చదువులో ఏకాగ్రత లోపం లేదా ఆటంకాలు రావచ్చు. నిర్ణీత టైమ్‌టేబుల్ పెట్టుకోండి; చివరి నిమిషం తయారీ వద్దు.",
        "படிப்பில் கவனச்சிதறல் அல்லது தடைகள் வரலாம். நிலையான கால அட்டவணை வைத்து, கடைசி நேரத் தயாரிப்பைத் தவிருங்கள்.",
        "पढ़ाई में ध्यान भटकना या बाधाएँ हो सकती हैं। तय समय-सारणी बनाएँ; आखिरी समय की तैयारी से बचें।",
    ),
    ("overall", "good"): (
        "Overall a favourable period. Use it for important starts and decisions.",
        "ಒಟ್ಟಾರೆ ಅನುಕೂಲಕರ ಅವಧಿ. ಮುಖ್ಯ ಕಾರ್ಯಾರಂಭ ಮತ್ತು ನಿರ್ಧಾರಗಳಿಗೆ ಇದನ್ನು ಬಳಸಿ.",
        "మొత్తం మీద అనుకూల కాలం. ముఖ్యమైన ప్రారంభాలు, నిర్ణయాలకు ఉపయోగించుకోండి.",
        "ஒட்டுமொத்தமாக சாதகமான காலம். முக்கிய தொடக்கங்கள், முடிவுகளுக்கு பயன்படுத்துங்கள்.",
        "कुल मिलाकर अनुकूल समय। महत्वपूर्ण शुरुआत और निर्णयों के लिए इसका उपयोग करें।",
    ),
    ("overall", "avg"): (
        "A mixed period: some things go well, others need patience. Plan carefully.",
        "ಮಿಶ್ರ ಫಲದ ಅವಧಿ: ಕೆಲವು ಕೆಲಸ ಚೆನ್ನಾಗಿ ಆಗುತ್ತವೆ, ಕೆಲವಕ್ಕೆ ತಾಳ್ಮೆ ಬೇಕು. ಎಚ್ಚರಿಕೆಯಿಂದ ಯೋಜಿಸಿ.",
        "మిశ్రమ ఫలితాల కాలం: కొన్ని బాగా జరుగుతాయి, కొన్నింటికి ఓపిక కావాలి. జాగ్రత్తగా ప్రణాళిక వేయండి.",
        "கலவையான காலம்: சில நன்றாக நடக்கும், சிலவற்றுக்குப் பொறுமை தேவை. கவனமாகத் திட்டமிடுங்கள்.",
        "मिला-जुला समय: कुछ काम अच्छे होंगे, कुछ में धैर्य चाहिए। सोच-समझकर योजना बनाएँ।",
    ),
    ("overall", "bad"): (
        "A testing period. Go slow on big decisions, stay patient, and keep up the prayers or remedies you believe in.",
        "ಪರೀಕ್ಷೆಯ ಅವಧಿ. ದೊಡ್ಡ ನಿರ್ಧಾರಗಳಲ್ಲಿ ನಿಧಾನವಾಗಿರಿ, ತಾಳ್ಮೆ ಇರಲಿ; ನಿಮ್ಮ ನಂಬಿಕೆಯ ಪ್ರಾರ್ಥನೆ ಅಥವಾ ಪರಿಹಾರ ಮುಂದುವರಿಸಿ.",
        "పరీక్షా కాలం. పెద్ద నిర్ణయాల్లో నెమ్మదిగా ఉండండి, ఓపిక పట్టండి; మీరు నమ్మే ప్రార్థనలు లేదా పరిహారాలు కొనసాగించండి.",
        "சோதனையான காலம். பெரிய முடிவுகளில் நிதானமாக இருங்கள், பொறுமை காத்து, நம்பும் பிரார்த்தனை அல்லது பரிகாரங்களைத் தொடருங்கள்.",
        "परीक्षा का समय। बड़े निर्णयों में जल्दबाज़ी न करें, धैर्य रखें और अपनी आस्था के अनुसार प्रार्थना या उपाय जारी रखें।",
    ),
}

MONTHS = {
    "en": ["January", "February", "March", "April", "May", "June", "July", "August", "September",
           "October", "November", "December"],
    "kn": ["ಜನವರಿ", "ಫೆಬ್ರವರಿ", "ಮಾರ್ಚ್", "ಏಪ್ರಿಲ್", "ಮೇ", "ಜೂನ್", "ಜುಲೈ", "ಆಗಸ್ಟ್", "ಸೆಪ್ಟೆಂಬರ್",
           "ಅಕ್ಟೋಬರ್", "ನವೆಂಬರ್", "ಡಿಸೆಂಬರ್"],
    "te": ["జనవరి", "ఫిబ్రవరి", "మార్చి", "ఏప్రిల్", "మే", "జూన్", "జూలై", "ఆగస్టు", "సెప్టెంబర్",
           "అక్టోబర్", "నవంబర్", "డిసెంబర్"],
    "ta": ["ஜனவரி", "பிப்ரவரி", "மார்ச்", "ஏப்ரல்", "மே", "ஜூன்", "ஜூலை", "ஆகஸ்ட்", "செப்டம்பர்",
           "அக்டோபர்", "நவம்பர்", "டிசம்பர்"],
    "hi": ["जनवरी", "फ़रवरी", "मार्च", "अप्रैल", "मई", "जून", "जुलाई", "अगस्त", "सितंबर",
           "अक्टूबर", "नवंबर", "दिसंबर"],
}

RATING_STYLE = {
    "good": ("#1B5E20", "#E8F5E9", "#66BB6A"),
    "avg": ("#8A5300", "#FFF4E0", "#F0B44C"),
    "bad": ("#9B1C1C", "#FDECEA", "#E57373"),
}


def month_name(month: int, lang: str = "en") -> str:
    return MONTHS.get(lang, MONTHS["en"])[month - 1]


def _ordinal(n: int, lang: str) -> str:
    if lang == "en":
        suffix = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
        return f"{n}{suffix}"
    if lang == "hi":
        return f"{n}{'वाँ' if n != 4 else 'था'}"
    return str(n)


def sentence(area: str, rating: str, lang: str = "en") -> str:
    values = _SENTENCES[(area, rating)]
    idx = _ORDER.index(lang) if lang in _ORDER else 0
    return values[idx]


def star_text(n: int) -> str:
    return "★" * n + "☆" * (5 - n)


def reason_text(reason: tuple, value: float, lang: str = "en") -> str:
    kind = reason[0]
    good = value > 0
    if kind == "dasha":
        key = "pr_r_dasha_good" if good else "pr_r_dasha_bad"
        return t(key, lang).format(lord=L(reason[1], lang), level=L(reason[2], lang))
    if kind == "transit":
        key = "pr_r_tr_good" if good else "pr_r_tr_bad"
        return t(key, lang).format(planet=L(reason[1], lang), h=_ordinal(reason[2], lang))
    return t(f"pr_r_{kind}", lang)


def dasha_chain(path: list, lang: str = "en", levels: int = 3) -> str:
    return " › ".join(L(p["lord"], lang) for p in path[:levels])


def event_text(event: tuple, lang: str = "en") -> str:
    when, data = event
    if data[0] == "ad":
        return t("pr_ev_ad", lang).format(date=fmt_date(when), md=L(data[1], lang), ad=L(data[2], lang))
    _, planet, sign_idx, h = data
    date = f"{month_name(when.month, lang)} {when.year}"
    return t("pr_ev_sign", lang).format(
        date=date, planet=L(planet, lang), sign=rasi_label(RASIS[sign_idx], RASIS, lang), h=_ordinal(h, lang)
    )


def _card(icon: str, title: str, n: int, text: str, reasons: list, lang: str, big: bool = False) -> str:
    rating = rating_key(n)
    fg, bg, edge = RATING_STYLE[rating]
    why = ""
    if reasons:
        items = "".join(f"<li>{html.escape(reason_text(r, v, lang))}</li>" for r, v in reasons)
        why = (
            f'<div style="font-size:12px;color:#555;margin-top:6px;"><b>{html.escape(t("pr_why", lang))}:</b>'
            f'<ul style="margin:2px 0 0 16px;padding:0;">{items}</ul></div>'
        )
    size = "17px" if big else "15px"
    return (
        f'<div style="background:{bg};border:1px solid {edge};border-left:6px solid {fg};border-radius:12px;'
        f'padding:10px 12px;font-family:FvaKannada,sans-serif;{"grid-column:1/-1;" if big else ""}">'
        f'<div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;">'
        f'<span style="font-weight:700;font-size:{size};color:#4A1626;">{icon} {html.escape(title)}</span>'
        f'<span style="color:{fg};font-weight:700;white-space:nowrap;">{star_text(n)} '
        f'{html.escape(t("pr_rate_" + rating, lang))}</span></div>'
        f'<div style="margin-top:6px;font-size:14px;color:#2B2B2B;line-height:1.45;">{html.escape(text)}</div>'
        f"{why}</div>"
    )


def cards_html(result: dict, lang: str = "en") -> str:
    """Overall card on top, then one card per life area."""
    n_all = stars(result["overall"])
    parts = [_card("🔮", t("pr_area_overall", lang), n_all, sentence("overall", rating_key(n_all), lang), [],
                   lang, big=True)]
    for area, spec in AREAS.items():
        n = stars(result["scores"][area])
        parts.append(
            _card(spec["icon"], t("pr_area_" + area, lang), n, sentence(area, rating_key(n), lang),
                  result["reasons"][area], lang)
        )
    return (
        '<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:10px;margin:8px 0;">'
        + "".join(parts)
        + "</div>"
    )


def summary_rows(results: list, labels: list, lang: str = "en", dasha_levels: int = 2) -> list:
    """Table rows: period, dasha, overall stars, stars per area."""
    rows = []
    for label, res in zip(labels, results):
        row = {
            t("pr_col_period", lang): label,
            t("pr_col_dasha", lang): dasha_chain(res["path"], lang, dasha_levels),
            t("pr_area_overall", lang): star_text(stars(res["overall"])),
        }
        for area, spec in AREAS.items():
            row[spec["icon"] + " " + t("pr_area_" + area, lang)] = star_text(stars(res["scores"][area]))
        rows.append(row)
    return rows
