"""Saturn (Shani) periods counted from the natal Moon sign, with start and end dates.

Sade Sati      : Saturn in the 12th, 1st and 2nd from the Moon (about 7½ years, three phases)
Ardhashtama    : Saturn in the 4th from the Moon (about 2½ years)
Ashtama        : Saturn in the 8th from the Moon (about 2½ years)
Kantaka        : Saturn in a kendra (1st, 4th, 7th or 10th) from the Moon
Shashtashtama  : Saturn and the Moon in a 6/8 relation (Saturn 6th or 8th from the Moon)

Saturn's sidereal sign is followed day by day, so retrograde back-and-forth across a sign
border is caught. A retrograde break shorter than MERGE_DAYS is joined into one period.
"""

from __future__ import annotations

import datetime
import functools

import swisseph as swe

from .constants import RASIS
from .dasha import fmt_date
from .i18n import _TEXT, rasi_label
from .i18n_render import t_fmt
from .swe_lock import with_swe_lock

MERGE_DAYS = 400
KINDS = (
    ("sadesati", (12, 1, 2)),
    ("ardhashtama", (4,)),
    ("ashtama", (8,)),
    ("kantaka", (1, 4, 7, 10)),
    ("shashtashtama", (6, 8)),
)


@functools.lru_cache(maxsize=16)
def saturn_timeline(start_year: int, end_year: int, ayanamsa_mode: int) -> tuple:
    """((start_jd, end_jd, sign_idx), ...) for Saturn from 1 Jan start_year to 1 Jan end_year+1."""
    return _timeline(start_year, end_year, ayanamsa_mode)


@with_swe_lock
def _timeline(start_year: int, end_year: int, ayanamsa_mode: int) -> tuple:
    swe.set_sid_mode(ayanamsa_mode)

    def sign(jd: float) -> int:
        return int((float(swe.calc_ut(jd, swe.SATURN, swe.FLG_SIDEREAL)[0][0]) % 360.0) // 30) % 12

    jd = swe.julday(start_year, 1, 1, 0.0)
    end = swe.julday(end_year + 1, 1, 1, 0.0)
    cur, seg_start = sign(jd), jd
    segs = []
    while jd < end:
        nxt = min(jd + 5.0, end)
        s = sign(nxt)
        if s != cur:
            lo, hi = jd, nxt
            while hi - lo > 1.0 / 48:
                mid = (lo + hi) / 2
                if sign(mid) == cur:
                    lo = mid
                else:
                    hi = mid
            segs.append((seg_start, hi, cur))
            cur, seg_start = s, hi
        jd = nxt
    segs.append((seg_start, end, cur))
    return tuple(segs)


def _house(moon_idx: int, sign_idx: int) -> int:
    return (sign_idx - moon_idx) % 12 + 1


def _runs(segs, moon_idx: int, houses: tuple) -> list:
    """Joined stretches with Saturn in any of `houses`; short retrograde breaks are bridged."""
    runs = []
    for a, b, s in segs:
        h = _house(moon_idx, s)
        if h not in houses:
            continue
        if runs and a - runs[-1]["end"] < MERGE_DAYS:
            runs[-1]["end"] = b
            runs[-1]["parts"].append((a, b, h))
        else:
            runs.append({"start": a, "end": b, "parts": [(a, b, h)]})
    return runs


def _to_date(jd: float, tz) -> datetime.date:
    y, m, d, hour = swe.revjul(jd)
    utc = datetime.datetime(y, m, d, tzinfo=datetime.timezone.utc) + datetime.timedelta(hours=hour)
    return utc.astimezone(tz).date() if tz is not None else utc.date()


def shani_periods(chart: dict, ayanamsa_mode: int, years: int = 90) -> dict:
    """{kind: [period, ...]} from birth to `years` later. A period is a dict with start/end dates,
    the houses from the Moon, Saturn's sign(s), and for Sade Sati the three phase spans."""
    birth = chart["local_dt"]
    tz = birth.tzinfo
    moon_idx = RASIS.index(chart["grahas"]["Chandra (Moon)"]["rasi"])
    segs = saturn_timeline(birth.year, birth.year + years, ayanamsa_mode)
    birth_jd = swe.julday(birth.year, birth.month, birth.day, 0.0)
    out = {}
    for kind, houses in KINDS:
        if kind == "sadesati":
            groups = [_runs(segs, moon_idx, houses)]
        else:
            # each house on its own, so Kantaka 4th and 7th are separate rows
            groups = [_runs(segs, moon_idx, (h,)) for h in houses]
        periods = []
        for run in (r for g in groups for r in g):
            if run["end"] <= birth_jd:
                continue
            start = max(run["start"], birth_jd)
            p = {
                "start": _to_date(start, tz),
                "end": _to_date(run["end"], tz),
                "from_birth": run["start"] < birth_jd,
                "houses": sorted({h for _, _, h in run["parts"]}, key=houses.index),
                "signs": [],
            }
            for _, _, h in run["parts"]:
                sign = RASIS[(moon_idx + h - 1) % 12]
                if sign not in p["signs"]:
                    p["signs"].append(sign)
            if kind == "sadesati":
                p["phases"] = {}
                for a, b, h in run["parts"]:
                    a = max(a, birth_jd)
                    if b <= a:
                        continue
                    if h in p["phases"]:
                        p["phases"][h] = (p["phases"][h][0], _to_date(b, tz))
                    else:
                        p["phases"][h] = (_to_date(a, tz), _to_date(b, tz))
            periods.append(p)
        periods.sort(key=lambda p: p["start"])
        out[kind] = periods
    return out


def status(p: dict, today: datetime.date) -> str:
    if p["start"] <= today < p["end"]:
        return "running"
    return "over" if p["end"] <= today else "upcoming"


def _duration(start: datetime.date, end: datetime.date, lang: str) -> str:
    months = round((end - start).days / 30.4375)
    return t_fmt("sh_dur", lang, y=months // 12, m=months % 12)


def _ord(n: int, lang: str) -> str:
    from .prediction import _ordinal

    return _ordinal(n, lang)


def period_rows(kind: str, periods: list, today: datetime.date, lang: str = "en") -> list:
    """Table rows (dicts) for one kind of Shani period."""
    tx = lambda k: t_fmt(k, lang)  # noqa: E731
    rows = []
    for i, p in enumerate(periods, 1):
        start = fmt_date(p["start"]) + (" " + tx("sh_birth") if p["from_birth"] else "")
        row = {
            "#": i,
            tx("sh_col_start"): start,
            tx("sh_col_end"): fmt_date(p["end"]),
            tx("sh_col_dur"): _duration(p["start"], p["end"], lang),
        }
        if kind == "sadesati":
            for h, key in ((12, "sh_rising"), (1, "sh_peak"), (2, "sh_setting")):
                span = p["phases"].get(h)
                row[tx(key)] = f"{fmt_date(span[0])} → {fmt_date(span[1])}" if span else "—"
        else:
            row[tx("sh_col_sign")] = ", ".join(rasi_label(s, RASIS, lang) for s in p["signs"])
            row[tx("sh_col_house")] = ", ".join(_ord(h, lang) for h in p["houses"])
        row[tx("sh_col_status")] = tx("sh_" + status(p, today))
        rows.append(row)
    return rows


def running_now(result: dict, today: datetime.date, lang: str = "en") -> list:
    """Lines like 'Sade Sati: 26-01-2017 to 29-03-2025' for every period running today."""
    lines = []
    for kind, _ in KINDS:
        for p in result[kind]:
            if status(p, today) == "running":
                lines.append(t_fmt("sh_line", lang, kind=t_fmt("sh_" + kind, lang),
                                   start=fmt_date(p["start"]), end=fmt_date(p["end"])))
    return lines


def next_up(result: dict, today: datetime.date, lang: str = "en") -> list:
    """The next coming period of each kind."""
    lines = []
    for kind, _ in KINDS:
        nxt = next((p for p in result[kind] if p["start"] > today), None)
        if nxt:
            lines.append(t_fmt("sh_line", lang, kind=t_fmt("sh_" + kind, lang),
                               start=fmt_date(nxt["start"]), end=fmt_date(nxt["end"])))
    return lines


_TEXT.update({
    "sh_tab": ("Shani periods", "ಶನಿ ಕಾಲಗಳು", "శని కాలాలు", "சனி காலங்கள்", "शनि काल"),
    "sh_moon": ("Moon sign: {sign}. All Shani periods are counted from the Moon sign.",
                "ಚಂದ್ರ ರಾಶಿ: {sign}. ಎಲ್ಲ ಶನಿ ಕಾಲಗಳನ್ನು ಚಂದ್ರ ರಾಶಿಯಿಂದ ಎಣಿಸಲಾಗಿದೆ.",
                "చంద్ర రాశి: {sign}. అన్ని శని కాలాలు చంద్ర రాశి నుండి లెక్కించబడ్డాయి.",
                "சந்திர ராசி: {sign}. எல்லா சனி காலங்களும் சந்திர ராசியிலிருந்து கணக்கிடப்பட்டவை.",
                "चंद्र राशि: {sign}। सभी शनि काल चंद्र राशि से गिने गए हैं।"),
    "sh_note": ("Saturn's sign changes are worked out day by day, including retrograde back-and-forth. "
                "A short retrograde break is joined into one period. Shown from birth to age 90.",
                "ಶನಿಯ ರಾಶಿ ಬದಲಾವಣೆಯನ್ನು ವಕ್ರ ಚಲನೆಯನ್ನೂ ಸೇರಿಸಿ ದಿನದಿನಕ್ಕೆ ಲೆಕ್ಕಿಸಲಾಗಿದೆ. ಸಣ್ಣ ವಕ್ರ ವಿರಾಮವನ್ನು ಒಂದೇ ಕಾಲವಾಗಿ "
                "ಸೇರಿಸಲಾಗಿದೆ. ಜನ್ಮದಿಂದ 90 ವರ್ಷದವರೆಗೆ ತೋರಿಸಲಾಗಿದೆ.",
                "శని రాశి మార్పులు వక్ర గమనంతో సహా రోజువారీగా లెక్కించబడ్డాయి. చిన్న వక్ర విరామం ఒకే కాలంగా కలపబడింది. "
                "జన్మ నుండి 90 ఏళ్ల వరకు చూపబడింది.",
                "சனியின் ராசி மாற்றங்கள் வக்கிர நகர்வையும் சேர்த்து நாள்தோறும் கணக்கிடப்பட்டன. சிறிய வக்கிர இடைவெளி ஒரே "
                "காலமாக இணைக்கப்பட்டது. பிறப்பு முதல் 90 வயது வரை காட்டப்பட்டுள்ளது.",
                "शनि के राशि परिवर्तन वक्री आगे-पीछे सहित दिन-प्रतिदिन गणना किए गए हैं। छोटा वक्री अंतराल एक ही काल में "
                "जोड़ा गया है। जन्म से 90 वर्ष की आयु तक दिखाया गया है।"),
    "sh_now_title": ("Running now", "ಈಗ ನಡೆಯುತ್ತಿದೆ", "ఇప్పుడు నడుస్తోంది", "இப்போது நடப்பது", "अभी चल रहा है"),
    "sh_none_now": ("No Shani period is running now.", "ಈಗ ಯಾವುದೇ ಶನಿ ಕಾಲ ನಡೆಯುತ್ತಿಲ್ಲ.",
                    "ప్రస్తుతం ఏ శని కాలమూ నడవడం లేదు.", "இப்போது எந்தச் சனி காலமும் நடக்கவில்லை.",
                    "अभी कोई शनि काल नहीं चल रहा है।"),
    "sh_next_title": ("Coming next", "ಮುಂದೆ ಬರುವುದು", "తదుపరి రాబోయేవి", "அடுத்து வருபவை", "आगे आने वाले"),
    "sh_line": ("{kind}: {start} to {end}", "{kind}: {start} ರಿಂದ {end}", "{kind}: {start} నుండి {end}",
                "{kind}: {start} முதல் {end}", "{kind}: {start} से {end}"),
    "sh_sadesati": ("Sade Sati", "ಸಾಡೇಸಾತಿ (ಏಳೂವರೆ ಶನಿ)", "ఏలినాటి శని", "ஏழரைச் சனி", "साढ़ेसाती"),
    "sh_ardhashtama": ("Ardhashtama Shani", "ಅರ್ಧಾಷ್ಟಮ ಶನಿ", "అర్ధాష్టమ శని", "அர்த்தாஷ்டமச் சனி", "अर्धाष्टम शनि"),
    "sh_ashtama": ("Ashtama Shani", "ಅಷ್ಟಮ ಶನಿ", "అష్టమ శని", "அஷ்டமச் சனி", "अष्टम शनि"),
    "sh_kantaka": ("Kantaka Shani", "ಕಂಟಕ ಶನಿ", "కంటక శని", "கண்டகச் சனி", "कंटक शनि"),
    "sh_shashtashtama": ("Shashtashtama Shani", "ಷಷ್ಠಾಷ್ಟಮ ಶನಿ", "షష్ఠాష్టమ శని", "சஷ்டாஷ்டமச் சனி",
                         "षष्ठाष्टम शनि"),
    "sh_d_sadesati": ("Saturn in the 12th, 1st and 2nd houses from the Moon: about 7½ years in three phases "
                      "(rising, peak, setting).",
                      "ಚಂದ್ರನಿಂದ 12, 1 ಮತ್ತು 2ನೇ ಮನೆಯಲ್ಲಿ ಶನಿ: ಸುಮಾರು 7½ ವರ್ಷ, ಮೂರು ಹಂತಗಳು (ಆರಂಭ, ಶಿಖರ, ಮುಕ್ತಾಯ).",
                      "చంద్రుని నుండి 12, 1, 2వ ఇళ్లలో శని: సుమారు 7½ ఏళ్లు, మూడు దశలు (ప్రారంభం, శిఖరం, ముగింపు).",
                      "சந்திரனிலிருந்து 12, 1, 2-ஆம் வீடுகளில் சனி: சுமார் 7½ ஆண்டுகள், மூன்று கட்டங்கள் (விரயச் சனி, "
                      "ஜென்மச் சனி, பாதச் சனி).",
                      "चंद्र से 12वें, 1ले और 2रे भाव में शनि: लगभग 7½ वर्ष, तीन चरण (आरंभ, शिखर, अंत)।"),
    "sh_d_ardhashtama": ("Saturn in the 4th house from the Moon: about 2½ years (half of Ashtama). "
                         "Home, mother, peace of mind and vehicles need care.",
                         "ಚಂದ್ರನಿಂದ 4ನೇ ಮನೆಯಲ್ಲಿ ಶನಿ: ಸುಮಾರು 2½ ವರ್ಷ. ಮನೆ, ತಾಯಿ, ಮನಶ್ಶಾಂತಿ, ವಾಹನಗಳ ಬಗ್ಗೆ ಎಚ್ಚರ.",
                         "చంద్రుని నుండి 4వ ఇంట శని: సుమారు 2½ ఏళ్లు. ఇల్లు, తల్లి, మనశ్శాంతి, వాహనాల విషయంలో జాగ్రత్త.",
                         "சந்திரனிலிருந்து 4-ஆம் வீட்டில் சனி: சுமார் 2½ ஆண்டுகள். வீடு, தாய், மன அமைதி, வாகனங்களில் கவனம்.",
                         "चंद्र से 4थे भाव में शनि: लगभग 2½ वर्ष। घर, माता, मानसिक शांति और वाहन का ध्यान रखें।"),
    "sh_d_ashtama": ("Saturn in the 8th house from the Moon: about 2½ years. Health, delays and sudden obstacles "
                     "need care.",
                     "ಚಂದ್ರನಿಂದ 8ನೇ ಮನೆಯಲ್ಲಿ ಶನಿ: ಸುಮಾರು 2½ ವರ್ಷ. ಆರೋಗ್ಯ, ವಿಳಂಬ, ಅನಿರೀಕ್ಷಿತ ಅಡೆತಡೆಗಳ ಬಗ್ಗೆ ಎಚ್ಚರ.",
                     "చంద్రుని నుండి 8వ ఇంట శని: సుమారు 2½ ఏళ్లు. ఆరోగ్యం, ఆలస్యాలు, ఆకస్మిక అడ్డంకుల విషయంలో జాగ్రత్త.",
                     "சந்திரனிலிருந்து 8-ஆம் வீட்டில் சனி: சுமார் 2½ ஆண்டுகள். உடல்நலம், தாமதம், திடீர் தடைகளில் கவனம்.",
                     "चंद्र से 8वें भाव में शनि: लगभग 2½ वर्ष। स्वास्थ्य, देरी और अचानक बाधाओं का ध्यान रखें।"),
    "sh_d_kantaka": ("Saturn in a kendra from the Moon (1st, 4th, 7th or 10th house): each stay is about 2½ years.",
                     "ಚಂದ್ರನಿಂದ ಕೇಂದ್ರದಲ್ಲಿ (1, 4, 7, 10ನೇ ಮನೆ) ಶನಿ: ಪ್ರತಿ ಮನೆಯಲ್ಲಿ ಸುಮಾರು 2½ ವರ್ಷ.",
                     "చంద్రుని నుండి కేంద్రంలో (1, 4, 7, 10వ ఇల్లు) శని: ప్రతి ఇంట సుమారు 2½ ఏళ్లు.",
                     "சந்திரனிலிருந்து கேந்திரத்தில் (1, 4, 7, 10-ஆம் வீடு) சனி: ஒவ்வொரு வீட்டிலும் சுமார் 2½ ஆண்டுகள்.",
                     "चंद्र से केंद्र (1, 4, 7, 10वें भाव) में शनि: हर भाव में लगभग 2½ वर्ष।"),
    "sh_d_shashtashtama": ("Saturn and the Moon in a 6/8 relation: Saturn in the 6th or 8th house from the Moon.",
                           "ಶನಿ ಮತ್ತು ಚಂದ್ರ ಷಷ್ಠಾಷ್ಟಮ (6/8) ಸಂಬಂಧದಲ್ಲಿ: ಚಂದ್ರನಿಂದ 6 ಅಥವಾ 8ನೇ ಮನೆಯಲ್ಲಿ ಶನಿ.",
                           "శని, చంద్రుడు షష్ఠాష్టమ (6/8) సంబంధంలో: చంద్రుని నుండి 6 లేదా 8వ ఇంట శని.",
                           "சனியும் சந்திரனும் சஷ்டாஷ்டம (6/8) நிலையில்: சந்திரனிலிருந்து 6 அல்லது 8-ஆம் வீட்டில் சனி.",
                           "शनि और चंद्र षष्ठाष्टम (6/8) संबंध में: चंद्र से 6ठे या 8वें भाव में शनि।"),
    "sh_col_start": ("Start", "ಆರಂಭ", "ప్రారంభం", "தொடக்கம்", "आरंभ"),
    "sh_col_end": ("End", "ಅಂತ್ಯ", "ముగింపు", "முடிவு", "अंत"),
    "sh_col_dur": ("Duration", "ಅವಧಿ", "వ్యవధి", "காலம்", "अवधि"),
    "sh_col_sign": ("Saturn in", "ಶನಿ ರಾಶಿ", "శని రాశి", "சனி ராசி", "शनि राशि"),
    "sh_col_house": ("House from Moon", "ಚಂದ್ರನಿಂದ ಮನೆ", "చంద్రుని నుండి ఇల్లు", "சந்திரனிலிருந்து வீடு", "चंद्र से भाव"),
    "sh_col_status": ("Status", "ಸ್ಥಿತಿ", "స్థితి", "நிலை", "स्थिति"),
    "sh_rising": ("Rising (12th)", "ಆರಂಭ (12ನೇ)", "ప్రారంభం (12వ)", "விரயச் சனி (12)", "आरंभ (12वाँ)"),
    "sh_peak": ("Peak (1st)", "ಶಿಖರ (1ನೇ)", "శిఖరం (1వ)", "ஜென்மச் சனி (1)", "शिखर (1ला)"),
    "sh_setting": ("Setting (2nd)", "ಮುಕ್ತಾಯ (2ನೇ)", "ముగింపు (2వ)", "பாதச் சனி (2)", "अंत (2रा)"),
    "sh_running": ("▶ Running now", "▶ ಈಗ ನಡೆಯುತ್ತಿದೆ", "▶ ఇప్పుడు నడుస్తోంది", "▶ இப்போது நடக்கிறது", "▶ अभी चल रहा है"),
    "sh_over": ("Over", "ಮುಗಿದಿದೆ", "ముగిసింది", "முடிந்தது", "समाप्त"),
    "sh_upcoming": ("Upcoming", "ಮುಂದೆ ಬರಲಿದೆ", "రాబోతోంది", "வரவிருக்கிறது", "आगामी"),
    "sh_birth": ("(at birth)", "(ಜನ್ಮದಲ್ಲೇ)", "(జన్మ సమయానికే)", "(பிறப்பிலேயே)", "(जन्म से)"),
    "sh_dur": ("{y} y {m} m", "{y} ವ {m} ತಿ", "{y} సం {m} నె", "{y} ஆ {m} மா", "{y} व {m} मा"),
})
