"""The 32 Lagnas: 30 from the birth chart, plus Prashna and Muhurta Lagna for a chosen moment.

Rules used where books differ:
- Bhava, Hora, Ghatika and Vighati Lagna start from the Sun's place at sunrise (BPHS, special ascendants) and
  move one sign in 5 ghatis, 2.5 ghatis, 1 ghati and 1 vighati.
- Pranapada: one sign in 15 vighatis, added to the Sun; plus 240 degrees when the Sun is in a fixed sign and
  120 degrees in a dual sign (BPHS).
- Arudha Padas: as far from the lord as the lord is from the house. When that falls in the house itself or in
  the 7th from it, the 10th from there is taken. Scorpio is ruled by Mars and Aquarius by Saturn.
- Varnada: Lagna and Hora Lagna counted from Mesha (odd sign) or back from Meena (even sign); the counts are added
  when both signs are odd or both even, otherwise subtracted. The result is counted from Mesha when the Lagna is
  odd and back from Meena when it is even. (Using the result's own parity instead can only ever give odd signs.)
- Bhrigu Bindu: the middle point going from Rahu forward to the Moon.
- Swamsha: the Karakamsha sign read in the Navamsha, as in this app's Jaimini tab.
"""

from __future__ import annotations

import datetime
import html

import swisseph as swe

from .constants import RASI_LORDS, RASIS
from .i18n import _TEXT, rasi_label, t
from .jaimini import compute_karakamsha
from .special_lagnas import _dms
from .swe_lock import with_swe_lock

_TEXT.update({
    "tab_lagnas": ("32 Lagnas", "32 ಲಗ್ನಗಳು", "32 లగ్నాలు", "32 லக்னங்கள்", "32 लग्न"),
    "lg_shows": ("What it shows", "ಏನು ಸೂಚಿಸುತ್ತದೆ", "ఏమి సూచిస్తుంది", "எதைக் காட்டுகிறது", "क्या बताता है"),
    "lg_main": ("Main Lagnas", "ಮುಖ್ಯ ಲಗ್ನಗಳು", "ముఖ్య లగ్నాలు", "முக்கிய லக்னங்கள்", "मुख्य लग्न"),
    "lg_special": ("Special Lagnas", "ವಿಶೇಷ ಲಗ್ನಗಳು", "ప్రత్యేక లగ్నాలు", "சிறப்பு லக்னங்கள்", "विशेष लग्न"),
    "lg_arudha": ("Arudha Lagna and Padas", "ಆರೂಢ ಲಗ್ನ ಮತ್ತು ಪದಗಳು", "ఆరూఢ లగ్నం, పదాలు", "ஆரூட லக்னம், பதங்கள்", "आरूढ़ लग्न और पद"),
    "lg_jaimini": ("Jaimini and divisional Lagnas", "ಜೈಮಿನಿ ಮತ್ತು ವರ್ಗ ಲಗ್ನಗಳು", "జైమిని, వర్గ లగ్నాలు", "ஜைமினி, வர்க்க லக்னங்கள்", "जैमिनी और वर्ग लग्न"),
    "lg_moment": ("Prashna and Muhurta Lagna", "ಪ್ರಶ್ನ ಮತ್ತು ಮುಹೂರ್ತ ಲಗ್ನ", "ప్రశ్న, ముహూర్త లగ్నం", "பிரசன்ன, முகூர்த்த லக்னம்", "प्रश्न और मुहूर्त लग्न"),
    "lg_note": (
        "Read these together with the Janma Lagna, not on their own. Books and apps use slightly different rules for some of them, mainly Varnada, Pranapada, Bhrigu Bindu and the Arudha Padas. Vighati, Pranapada and Ghatika Lagna need a very exact birth time.",
        "ಇವುಗಳನ್ನು ಜನ್ಮ ಲಗ್ನದ ಜೊತೆಗೆ ನೋಡಿ, ಒಂದನ್ನೇ ನೋಡಿ ನಿರ್ಧರಿಸಬೇಡಿ. ವರ್ಣದ, ಪ್ರಾಣಪದ, ಭೃಗು ಬಿಂದು ಮತ್ತು ಆರೂಢ ಪದಗಳಿಗೆ ಗ್ರಂಥಗಳಲ್ಲಿ ಸ್ವಲ್ಪ ಬೇರೆ ನಿಯಮಗಳಿವೆ. ವಿಘಟಿ, ಪ್ರಾಣಪದ ಮತ್ತು ಘಟಿಕಾ ಲಗ್ನಕ್ಕೆ ಬಹಳ ನಿಖರವಾದ ಜನ್ಮ ಸಮಯ ಬೇಕು.",
        "వీటిని జన్మ లగ్నంతో కలిపి చూడండి, ఒక్కదానితోనే నిర్ణయించవద్దు. వర్ణద, ప్రాణపద, భృగు బిందు, ఆరూఢ పదాలకు గ్రంథాల్లో కొద్దిగా వేరు నియమాలు ఉన్నాయి. విఘటి, ప్రాణపద, ఘటికా లగ్నాలకు చాలా ఖచ్చితమైన జన్మ సమయం కావాలి.",
        "இவற்றை ஜன்ம லக்னத்துடன் சேர்த்துப் பார்க்கவும், தனியாக முடிவு செய்ய வேண்டாம். வர்ணத, பிராணபத, பிருகு பிந்து, ஆரூட பதங்களுக்கு நூல்களில் சற்று மாறுபட்ட விதிகள் உள்ளன. விகடி, பிராணபத, கடிகா லக்னங்களுக்கு மிகத் துல்லியமான பிறப்பு நேரம் தேவை.",
        "इन्हें जन्म लग्न के साथ मिलाकर देखें, अकेले नहीं। वर्णद, प्राणपद, भृगु बिंदु और आरूढ़ पदों के नियम ग्रंथों में थोड़े अलग मिलते हैं। विघटी, प्राणपद और घटिका लग्न के लिए बहुत सटीक जन्म समय चाहिए।",
    ),
    "lg_moment_note": (
        "These two do not come from the birth chart. They are the sign rising at a chosen place and moment.",
        "ಇವೆರಡೂ ಜನ್ಮ ಜಾತಕದಿಂದ ಬರುವುದಿಲ್ಲ. ಆಯ್ದ ಸ್ಥಳ ಮತ್ತು ಸಮಯದಲ್ಲಿ ಉದಯಿಸುವ ರಾಶಿಯೇ ಈ ಲಗ್ನ.",
        "ఈ రెండూ జన్మ జాతకం నుండి రావు. ఎంచుకున్న స్థలం, సమయంలో ఉదయించే రాశే ఈ లగ్నం.",
        "இவை இரண்டும் பிறப்பு ஜாதகத்திலிருந்து வருவதில்லை. தேர்ந்தெடுத்த இடத்திலும் நேரத்திலும் உதிக்கும் ராசியே இந்த லக்னம்.",
        "ये दोनों जन्म कुंडली से नहीं आते। चुने हुए स्थान और समय पर उदय होने वाली राशि ही यह लग्न है।",
    ),
    "lg_place": ("Place now (city, country)", "ಈಗಿನ ಸ್ಥಳ (ನಗರ, ದೇಶ)", "ప్రస్తుత స్థలం (నగరం, దేశం)", "தற்போதைய இடம் (நகரம், நாடு)", "अभी का स्थान (शहर, देश)"),
    "lg_ask": ("Show Prashna Lagna for this moment", "ಈ ಕ್ಷಣದ ಪ್ರಶ್ನ ಲಗ್ನ ತೋರಿಸಿ", "ఈ క్షణపు ప్రశ్న లగ్నం చూపించు", "இந்த நொடியின் பிரசன்ன லக்னம் காட்டு", "इस क्षण का प्रश्न लग्न दिखाएँ"),
    "lg_date": ("Muhurta date", "ಮುಹೂರ್ತದ ದಿನಾಂಕ", "ముహూర్తపు తేదీ", "முகூர்த்த தேதி", "मुहूर्त की तारीख"),
    "lg_time": ("Muhurta time", "ಮುಹೂರ್ತದ ಸಮಯ", "ముహూర్తపు సమయం", "முகூர்த்த நேரம்", "मुहूर्त का समय"),
    "lg_no_place": (
        "This place was not found. Please check the spelling.", "ಈ ಸ್ಥಳ ಸಿಗಲಿಲ್ಲ. ದಯವಿಟ್ಟು ಕಾಗುಣಿತ ಪರಿಶೀಲಿಸಿ.",
        "ఈ స్థలం దొరకలేదు. దయచేసి స్పెల్లింగ్ చూడండి.", "இந்த இடம் கிடைக்கவில்லை. எழுத்துப்பிழை உள்ளதா எனப் பார்க்கவும்.",
        "यह स्थान नहीं मिला। कृपया वर्तनी जाँचें।",
    ),
})

_SUNRISE = lambda en, kn, te, ta, hi: (  # noqa: E731 - "from the Sun at sunrise, one sign every ..."
    f"From the Sun's place at sunrise, one sign every {en}",
    f"ಸೂರ್ಯೋದಯದ ಸೂರ್ಯನ ಸ್ಥಾನದಿಂದ, ಪ್ರತಿ {kn} ಒಂದು ರಾಶಿ",
    f"సూర్యోదయ సమయ సూర్యుని స్థానం నుండి, ప్రతి {te} ఒక రాశి",
    f"சூரிய உதயத்தின் சூரியன் இடத்திலிருந்து, ஒவ்வொரு {ta} ஒரு ராசி",
    f"सूर्योदय के सूर्य के स्थान से, हर {hi} में एक राशि",
)


def _arudha(n: int) -> tuple:
    return (f"Count from house {n} to its lord, then the same distance from the lord",
            f"{n}ನೇ ಮನೆಯಿಂದ ಅದರ ಅಧಿಪತಿಯವರೆಗೆ ಎಣಿಸಿ, ಅಧಿಪತಿಯಿಂದ ಅಷ್ಟೇ ದೂರ",
            f"{n}వ ఇంటి నుండి దాని అధిపతి వరకు లెక్కించి, అధిపతి నుండి అంతే దూరం",
            f"{n}ஆம் வீட்டிலிருந்து அதன் அதிபதி வரை எண்ணி, அதிபதியிலிருந்து அதே தூரம்",
            f"भाव {n} से उसके स्वामी तक गिनें, फिर स्वामी से उतनी ही दूरी")


# key: (name, what it shows, how it is found), each in 5 languages (English, Kannada, Telugu, Tamil, Hindi)
INFO = {
    "janma": (
        ("Janma Lagna", "ಜನ್ಮ ಲಗ್ನ", "జన్మ లగ్నం", "ஜன்ம லக்னம்", "जन्म लग्न"),
        ("Self, body, health and the whole life", "ಸ್ವಂತ ವ್ಯಕ್ತಿತ್ವ, ದೇಹ, ಆರೋಗ್ಯ ಮತ್ತು ಇಡೀ ಜೀವನ", "స్వయం, శరీరం, ఆరోగ్యం, మొత్తం జీవితం", "தன்னிலை, உடல், ஆரோக்கியம், முழு வாழ்க்கை", "स्वयं, शरीर, स्वास्थ्य और पूरा जीवन"),
        ("The sign rising in the east at birth", "ಜನನ ಸಮಯದಲ್ಲಿ ಪೂರ್ವದಲ್ಲಿ ಉದಯಿಸುವ ರಾಶಿ", "జనన సమయంలో తూర్పున ఉదయించే రాశి", "பிறப்பின் போது கிழக்கில் உதிக்கும் ராசி", "जन्म के समय पूर्व में उदय होने वाली राशि")),
    "chandra": (
        ("Chandra Lagna", "ಚಂದ್ರ ಲಗ್ನ", "చంద్ర లగ్నం", "சந்திர லக்னம்", "चंद्र लग्न"),
        ("Mind, feelings and daily comfort", "ಮನಸ್ಸು, ಭಾವನೆಗಳು ಮತ್ತು ದಿನನಿತ್ಯದ ನೆಮ್ಮದಿ", "మనస్సు, భావాలు, రోజువారీ సుఖం", "மனம், உணர்வுகள், அன்றாட நிம்மதி", "मन, भावनाएँ और रोज़ का सुख"),
        ("The sign of the Moon", "ಚಂದ್ರ ಇರುವ ರಾಶಿ", "చంద్రుడు ఉన్న రాశి", "சந்திரன் இருக்கும் ராசி", "चंद्र की राशि")),
    "surya": (
        ("Surya Lagna", "ಸೂರ್ಯ ಲಗ್ನ", "సూర్య లగ్నం", "சூரிய லக்னம்", "सूर्य लग्न"),
        ("Soul, confidence, father and authority", "ಆತ್ಮ, ಆತ್ಮವಿಶ್ವಾಸ, ತಂದೆ ಮತ್ತು ಅಧಿಕಾರ", "ఆత్మ, ఆత్మవిశ్వాసం, తండ్రి, అధికారం", "ஆன்மா, தன்னம்பிக்கை, தந்தை, அதிகாரம்", "आत्मा, आत्मविश्वास, पिता और अधिकार"),
        ("The sign of the Sun", "ಸೂರ್ಯ ಇರುವ ರಾಶಿ", "సూర్యుడు ఉన్న రాశి", "சூரியன் இருக்கும் ராசி", "सूर्य की राशि")),
    "indu": (
        ("Indu Lagna", "ಇಂದು ಲಗ್ನ", "ఇందు లగ్నం", "இந்து லக்னம்", "इंदु लग्न"),
        ("Money and the flow of income", "ಹಣ ಮತ್ತು ಆದಾಯದ ಹರಿವು", "డబ్బు, ఆదాయ ప్రవాహం", "பணம், வருமான ஓட்டம்", "धन और आय का प्रवाह"),
        ("Kala values of the 9th lords from Lagna and Moon, counted from the Moon", "ಲಗ್ನ ಮತ್ತು ಚಂದ್ರನಿಂದ 9ನೇ ಅಧಿಪತಿಗಳ ಕಲೆಗಳನ್ನು ಕೂಡಿ, ಚಂದ್ರನಿಂದ ಎಣಿಕೆ", "లగ్నం, చంద్రుని నుండి 9వ అధిపతుల కళలు కలిపి, చంద్రుని నుండి లెక్క", "லக்னம், சந்திரனிலிருந்து 9ஆம் அதிபதிகளின் கலைகளைக் கூட்டி, சந்திரனிலிருந்து எண்ணிக்கை", "लग्न और चंद्र से 9वें स्वामियों की कलाएँ जोड़कर, चंद्र से गिनती")),
    "sri": (
        ("Sri Lagna", "ಶ್ರೀ ಲಗ್ನ", "శ్రీ లగ్నం", "ஸ்ரீ லக்னம்", "श्री लग्न"),
        ("Prosperity and Lakshmi's grace", "ಸಮೃದ್ಧಿ ಮತ್ತು ಲಕ್ಷ್ಮಿಯ ಕೃಪೆ", "సమృద్ధి, లక్ష్మీ కటాక్షం", "செழிப்பு, லட்சுமி கடாட்சம்", "समृद्धि और लक्ष्मी कृपा"),
        ("Lagna plus the Moon's progress in its nakshatra", "ಲಗ್ನಕ್ಕೆ ಚಂದ್ರನು ನಕ್ಷತ್ರದಲ್ಲಿ ಸಾಗಿದ ಭಾಗವನ್ನು ಕೂಡಿಸಿ", "లగ్నానికి చంద్రుడు నక్షత్రంలో సాగిన భాగం కలపాలి", "லக்னத்துடன் சந்திரன் நட்சத்திரத்தில் கடந்த பகுதியைக் கூட்டவும்", "लग्न में चंद्र द्वारा नक्षत्र में तय किया भाग जोड़ें")),
    "hora": (
        ("Hora Lagna", "ಹೋರಾ ಲಗ್ನ", "హోర లగ్నం", "ஹோரை லக்னம்", "होरा लग्न"),
        ("Wealth and savings", "ಸಂಪತ್ತು ಮತ್ತು ಉಳಿತಾಯ", "సంపద, పొదుపు", "செல்வம், சேமிப்பு", "धन और बचत"),
        _SUNRISE("hour", "ಗಂಟೆಗೆ", "గంటకు", "மணிக்கு", "घंटे")),
    "ghati": (
        ("Ghatika Lagna", "ಘಟಿಕಾ ಲಗ್ನ", "ఘటికా లగ్నం", "கடிகா லக்னம்", "घटिका लग्न"),
        ("Power, position and authority", "ಅಧಿಕಾರ, ಸ್ಥಾನ ಮತ್ತು ಪ್ರಭಾವ", "అధికారం, పదవి, ప్రభావం", "அதிகாரம், பதவி, செல்வாக்கு", "सत्ता, पद और अधिकार"),
        _SUNRISE("24 minutes", "24 ನಿಮಿಷಕ್ಕೆ", "24 నిమిషాలకు", "24 நிமிடத்திற்கு", "24 मिनट")),
    "bhava": (
        ("Bhava Lagna", "ಭಾವ ಲಗ್ನ", "భావ లగ్నం", "பாவ லக்னம்", "भाव लग्न"),
        ("Body, character and general life", "ದೇಹ, ಸ್ವಭಾವ ಮತ್ತು ಸಾಮಾನ್ಯ ಜೀವನ", "శరీరం, స్వభావం, సాధారణ జీవితం", "உடல், குணம், பொது வாழ்க்கை", "शरीर, स्वभाव और सामान्य जीवन"),
        _SUNRISE("2 hours", "2 ಗಂಟೆಗೆ", "2 గంటలకు", "2 மணி நேரத்திற்கு", "2 घंटे")),
    "vighati": (
        ("Vighati Lagna", "ವಿಘಟಿ ಲಗ್ನ", "విఘటి లగ్నం", "விகடி லக்னம்", "विघटी लग्न"),
        ("Fine details; only with an exact birth time", "ಸೂಕ್ಷ್ಮ ವಿವರಗಳು; ನಿಖರ ಜನ್ಮ ಸಮಯ ಇದ್ದರೆ ಮಾತ್ರ", "సూక్ష్మ వివరాలు; ఖచ్చితమైన జన్మ సమయం ఉంటేనే", "நுண்ணிய விவரங்கள்; துல்லியமான நேரம் இருந்தால் மட்டும்", "सूक्ष्म विवरण; केवल सटीक जन्म समय पर"),
        _SUNRISE("24 seconds", "24 ಸೆಕೆಂಡಿಗೆ", "24 సెకన్లకు", "24 வினாடிக்கு", "24 सेकंड")),
    "a1": (
        ("Arudha Lagna", "ಆರೂಢ ಲಗ್ನ", "ఆరూఢ లగ్నం", "ஆரூட லக்னம்", "आरूढ़ लग्न"),
        ("Public image: how the world sees you", "ಜನರ ಕಣ್ಣಿನಲ್ಲಿ ನಿಮ್ಮ ವ್ಯಕ್ತಿತ್ವ", "ప్రజల దృష్టిలో మీ రూపం", "உலகம் உங்களைப் பார்க்கும் விதம்", "समाज में आपकी छवि"), _arudha(1)),
    "a2": (
        ("Dhana Pada", "ಧನ ಪದ", "ధన పదం", "தன பதம்", "धन पद"),
        ("Visible wealth, family and speech", "ಕಾಣುವ ಸಂಪತ್ತು, ಕುಟುಂಬ ಮತ್ತು ಮಾತು", "కనిపించే సంపద, కుటుంబం, మాట", "வெளிப்படும் செல்வம், குடும்பம், பேச்சு", "दिखने वाला धन, परिवार और वाणी"), _arudha(2)),
    "a3": (
        ("Vikrama Pada", "ವಿಕ್ರಮ ಪದ", "విక్రమ పదం", "விக்ரம பதம்", "विक्रम पद"),
        ("Courage, effort, brothers and sisters", "ಧೈರ್ಯ, ಪ್ರಯತ್ನ, ಸಹೋದರ ಸಹೋದರಿಯರು", "ధైర్యం, ప్రయత్నం, తోబుట్టువులు", "தைரியம், முயற்சி, உடன்பிறப்புகள்", "साहस, प्रयास, भाई-बहन"), _arudha(3)),
    "a4": (
        ("Matri / Sukha Pada", "ಮಾತೃ / ಸುಖ ಪದ", "మాతృ / సుఖ పదం", "மாத்ரு / சுக பதம்", "मातृ / सुख पद"),
        ("Mother, home, land, vehicles and comfort", "ತಾಯಿ, ಮನೆ, ಭೂಮಿ, ವಾಹನ ಮತ್ತು ಸುಖ", "తల్లి, ఇల్లు, భూమి, వాహనాలు, సుఖం", "தாய், வீடு, நிலம், வாகனம், சுகம்", "माता, घर, भूमि, वाहन और सुख"), _arudha(4)),
    "a5": (
        ("Mantra Pada", "ಮಂತ್ರ ಪದ", "మంత్ర పదం", "மந்திர பதம்", "मंत्र पद"),
        ("Children, learning and mantra", "ಮಕ್ಕಳು, ವಿದ್ಯೆ ಮತ್ತು ಮಂತ್ರ", "సంతానం, విద్య, మంత్రం", "குழந்தைகள், கல்வி, மந்திரம்", "संतान, विद्या और मंत्र"), _arudha(5)),
    "a6": (
        ("Roga / Shatru Pada", "ರೋಗ / ಶತ್ರು ಪದ", "రోగ / శత్రు పదం", "ரோக / சத்ரு பதம்", "रोग / शत्रु पद"),
        ("Illness, rivals, debts and service", "ರೋಗ, ಶತ್ರು, ಸಾಲ ಮತ್ತು ಸೇವೆ", "అనారోగ్యం, శత్రువులు, అప్పులు, సేవ", "நோய், எதிரிகள், கடன், சேவை", "रोग, शत्रु, ऋण और सेवा"), _arudha(6)),
    "a7": (
        ("Dara Pada", "ದಾರ ಪದ", "దార పదం", "தார பதம்", "दार पद"),
        ("Partner, relationships and business", "ಸಂಗಾತಿ, ಸಂಬಂಧಗಳು ಮತ್ತು ವ್ಯಾಪಾರ", "భాగస్వామి, సంబంధాలు, వ్యాపారం", "துணை, உறவுகள், வியாபாரம்", "साथी, संबंध और व्यापार"), _arudha(7)),
    "a8": (
        ("Mrityu Pada", "ಮೃತ್ಯು ಪದ", "మృత్యు పదం", "மிருத்யு பதம்", "मृत्यु पद"),
        ("Obstacles, sudden changes and hidden matters; not a death prediction", "ಅಡೆತಡೆ, ಹಠಾತ್ ಬದಲಾವಣೆ, ಗುಪ್ತ ವಿಷಯಗಳು; ಇದು ಮರಣದ ಭವಿಷ್ಯವಲ್ಲ", "ఆటంకాలు, ఆకస్మిక మార్పులు, రహస్య విషయాలు; ఇది మరణ సూచన కాదు", "தடைகள், திடீர் மாற்றங்கள், மறைவான விஷயங்கள்; இது மரண கணிப்பு அல்ல", "बाधाएँ, अचानक बदलाव, गुप्त बातें; यह मृत्यु की भविष्यवाणी नहीं है"), _arudha(8)),
    "a9": (
        ("Bhagya Pada", "ಭಾಗ್ಯ ಪದ", "భాగ్య పదం", "பாக்கிய பதம்", "भाग्य पद"),
        ("Fortune, father, guru and dharma", "ಭಾಗ್ಯ, ತಂದೆ, ಗುರು ಮತ್ತು ಧರ್ಮ", "అదృష్టం, తండ్రి, గురువు, ధర్మం", "பாக்கியம், தந்தை, குரு, தர்மம்", "भाग्य, पिता, गुरु और धर्म"), _arudha(9)),
    "a10": (
        ("Rajya Pada", "ರಾಜ್ಯ ಪದ", "రాజ్య పదం", "ராஜ்ய பதம்", "राज्य पद"),
        ("Career, work and standing", "ವೃತ್ತಿ, ಕೆಲಸ ಮತ್ತು ಗೌರವ", "వృత్తి, పని, హోదా", "தொழில், வேலை, மதிப்பு", "करियर, कार्य और प्रतिष्ठा"), _arudha(10)),
    "a11": (
        ("Labha Pada", "ಲಾಭ ಪದ", "లాభ పదం", "லாப பதம்", "लाभ पद"),
        ("Gains, income and friends", "ಲಾಭ, ಆದಾಯ ಮತ್ತು ಸ್ನೇಹಿತರು", "లాభాలు, ఆదాయం, స్నేహితులు", "லாபம், வருமானம், நண்பர்கள்", "लाभ, आय और मित्र"), _arudha(11)),
    "ul": (
        ("Upapada Lagna", "ಉಪಪದ ಲಗ್ನ", "ఉపపద లగ్నం", "உபபத லக்னம்", "उपपद लग्न"),
        ("Marriage, spouse and the spouse's family", "ವಿವಾಹ, ಸಂಗಾತಿ ಮತ್ತು ಸಂಗಾತಿಯ ಕುಟುಂಬ", "వివాహం, జీవిత భాగస్వామి, వారి కుటుంబం", "திருமணம், வாழ்க்கைத் துணை, அவர் குடும்பம்", "विवाह, जीवनसाथी और उनका परिवार"), _arudha(12)),
    "paka": (
        ("Paka Lagna", "ಪಾಕ ಲಗ್ನ", "పాక లగ్నం", "பாக லக்னம்", "पाक लग्न"),
        ("Where your energy and intelligence go", "ನಿಮ್ಮ ಶಕ್ತಿ ಮತ್ತು ಬುದ್ಧಿ ಸಾಗುವ ದಿಕ್ಕು", "మీ శక్తి, బుద్ధి సాగే దిశ", "உங்கள் ஆற்றலும் அறிவும் செல்லும் திசை", "आपकी ऊर्जा और बुद्धि की दिशा"),
        ("The sign where the Lagna lord sits", "ಲಗ್ನಾಧಿಪತಿ ಇರುವ ರಾಶಿ", "లగ్నాధిపతి ఉన్న రాశి", "லக்னாதிபதி இருக்கும் ராசி", "लग्नेश जिस राशि में है")),
    "karakamsha": (
        ("Karakamsha Lagna", "ಕಾರಕಾಂಶ ಲಗ್ನ", "కారకాంశ లగ్నం", "காரகாம்ச லக்னம்", "कारकांश लग्न"),
        ("The soul's purpose and talents, read in the Rashi chart", "ಆತ್ಮದ ಉದ್ದೇಶ ಮತ್ತು ಪ್ರತಿಭೆ, ರಾಶಿ ಚಕ್ರದಲ್ಲಿ ನೋಡಲಾಗುತ್ತದೆ", "ఆత్మ లక్ష్యం, ప్రతిభ; రాశి చక్రంలో చూస్తారు", "ஆன்மாவின் நோக்கம், திறமை; ராசிக் கட்டத்தில் பார்ப்பது", "आत्मा का उद्देश्य और प्रतिभा, राशि कुंडली में देखें"),
        ("Navamsha sign of the Atmakaraka", "ಆತ್ಮಕಾರಕ ಗ್ರಹದ ನವಾಂಶ ರಾಶಿ", "ఆత్మకారకుని నవాంశ రాశి", "ஆத்மகாரகனின் நவாம்ச ராசி", "आत्मकारक की नवांश राशि")),
    "swamsha": (
        ("Swamsha Lagna", "ಸ್ವಾಂಶ ಲಗ್ನ", "స్వాంశ లగ్నం", "ஸ்வாம்ச லக்னம்", "स्वांश लग्न"),
        ("Spiritual path and inner nature, read in the Navamsha", "ಆಧ್ಯಾತ್ಮಿಕ ಮಾರ್ಗ ಮತ್ತು ಅಂತರಂಗ, ನವಾಂಶದಲ್ಲಿ ನೋಡಲಾಗುತ್ತದೆ", "ఆధ్యాత్మిక మార్గం, అంతరంగం; నవాంశలో చూస్తారు", "ஆன்மீகப் பாதை, உள்ளியல்பு; நவாம்சத்தில் பார்ப்பது", "आध्यात्मिक मार्ग और अंतर्मन, नवांश में देखें"),
        ("The same sign as the Karakamsha, used as Lagna in the Navamsha", "ಕಾರಕಾಂಶದ ಅದೇ ರಾಶಿ, ನವಾಂಶದಲ್ಲಿ ಲಗ್ನವಾಗಿ", "కారకాంశ రాశే, నవాంశలో లగ్నంగా", "காரகாம்சத்தின் அதே ராசி, நவாம்சத்தில் லக்னமாக", "कारकांश की ही राशि, नवांश में लग्न के रूप में")),
    "atmakaraka": (
        ("Atmakaraka Lagna", "ಆತ್ಮಕಾರಕ ಲಗ್ನ", "ఆత్మకారక లగ్నం", "ஆத்மகாரக லக்னம்", "आत्मकारक लग्न"),
        ("The soul's deepest wish and lessons", "ಆತ್ಮದ ಆಳವಾದ ಬಯಕೆ ಮತ್ತು ಪಾಠಗಳು", "ఆత్మ యొక్క లోతైన కోరిక, పాఠాలు", "ஆன்மாவின் ஆழ்ந்த விருப்பம், பாடங்கள்", "आत्मा की गहरी इच्छा और सीख"),
        ("Rashi sign of the planet with the highest degree", "ಅತಿ ಹೆಚ್ಚು ಅಂಶ ಇರುವ ಗ್ರಹದ ರಾಶಿ", "అత్యధిక డిగ్రీ ఉన్న గ్రహం రాశి", "அதிக பாகை கொண்ட கிரகத்தின் ராசி", "सबसे अधिक अंश वाले ग्रह की राशि")),
    "varnada": (
        ("Varnada Lagna", "ವರ್ಣದ ಲಗ್ನ", "వర్ణద లగ్నం", "வர்ணத லக்னம்", "वर्णद लग्न"),
        ("Work, social role and company you keep", "ಕೆಲಸ, ಸಾಮಾಜಿಕ ಪಾತ್ರ ಮತ್ತು ಸಹವಾಸ", "పని, సామాజిక పాత్ర, సహవాసం", "வேலை, சமூகப் பங்கு, சேர்க்கை", "कार्य, सामाजिक भूमिका और संगति"),
        ("From the Lagna and the Hora Lagna together", "ಲಗ್ನ ಮತ್ತು ಹೋರಾ ಲಗ್ನ ಎರಡರಿಂದ", "లగ్నం, హోర లగ్నం రెండింటి నుండి", "லக்னம், ஹோரை லக்னம் இரண்டிலிருந்தும்", "लग्न और होरा लग्न दोनों से")),
    "navamsha": (
        ("Navamsha Lagna", "ನವಾಂಶ ಲಗ್ನ", "నవాంశ లగ్నం", "நவாம்ச லக்னம்", "नवांश लग्न"),
        ("Marriage, dharma and inner strength", "ವಿವಾಹ, ಧರ್ಮ ಮತ್ತು ಆಂತರಿಕ ಬಲ", "వివాహం, ధర్మం, అంతర్గత బలం", "திருமணம், தர்மம், உள் பலம்", "विवाह, धर्म और आंतरिक बल"),
        ("Lagna of the Navamsha (D-9) chart", "ನವಾಂಶ (D-9) ಚಕ್ರದ ಲಗ್ನ", "నవాంశ (D-9) చక్రం లగ్నం", "நவாம்ச (D-9) கட்டத்தின் லக்னம்", "नवांश (D-9) कुंडली का लग्न")),
    "dashamsha": (
        ("Dashamsha Lagna", "ದಶಾಂಶ ಲಗ್ನ", "దశాంశ లగ్నం", "தசாம்ச லக்னம்", "दशांश लग्न"),
        ("Career and achievements", "ವೃತ್ತಿ ಮತ್ತು ಸಾಧನೆಗಳು", "వృత్తి, విజయాలు", "தொழில், சாதனைகள்", "करियर और उपलब्धियाँ"),
        ("Lagna of the Dashamsha (D-10) chart", "ದಶಾಂಶ (D-10) ಚಕ್ರದ ಲಗ್ನ", "దశాంశ (D-10) చక్రం లగ్నం", "தசாம்ச (D-10) கட்டத்தின் லக்னம்", "दशांश (D-10) कुंडली का लग्न")),
    "bhrigu": (
        ("Bhrigu Bindu", "ಭೃಗು ಬಿಂದು", "భృగు బిందు", "பிருகு பிந்து", "भृगु बिंदु"),
        ("Destiny point: events come when planets transit it", "ಭಾಗ್ಯ ಬಿಂದು: ಗ್ರಹಗಳು ಇಲ್ಲಿ ಸಂಚರಿಸಿದಾಗ ಘಟನೆಗಳು", "భాగ్య బిందువు: గ్రహాలు ఇక్కడ సంచరించినప్పుడు సంఘటనలు", "விதிப் புள்ளி: கிரகங்கள் இதைக் கடக்கும்போது நிகழ்வுகள்", "भाग्य बिंदु: ग्रहों के गोचर पर घटनाएँ"),
        ("The middle point from Rahu to the Moon", "ರಾಹುವಿನಿಂದ ಚಂದ್ರನವರೆಗಿನ ಮಧ್ಯ ಬಿಂದು", "రాహువు నుండి చంద్రుని వరకు మధ్య బిందువు", "ராகுவிலிருந்து சந்திரன் வரை நடுப்புள்ளி", "राहु से चंद्र तक का मध्य बिंदु")),
    "pranapada": (
        ("Pranapada Lagna", "ಪ್ರಾಣಪದ ಲಗ್ನ", "ప్రాణపద లగ్నం", "பிராணபத லக்னம்", "प्राणपद लग्न"),
        ("Life force, breath and vitality", "ಪ್ರಾಣ ಶಕ್ತಿ, ಉಸಿರು ಮತ್ತು ಚೈತನ್ಯ", "ప్రాణ శక్తి, శ్వాస, చైతన్యం", "பிராண சக்தி, மூச்சு, உயிர்ப்பு", "प्राण शक्ति, श्वास और ऊर्जा"),
        ("From the Sun, one sign every 6 minutes after sunrise", "ಸೂರ್ಯನಿಂದ, ಸೂರ್ಯೋದಯದ ನಂತರ ಪ್ರತಿ 6 ನಿಮಿಷಕ್ಕೆ ಒಂದು ರಾಶಿ", "సూర్యుని నుండి, సూర్యోదయం తర్వాత ప్రతి 6 నిమిషాలకు ఒక రాశి", "சூரியனிலிருந்து, உதயத்திற்குப் பின் ஒவ்வொரு 6 நிமிடத்திற்கும் ஒரு ராசி", "सूर्य से, सूर्योदय के बाद हर 6 मिनट में एक राशि")),
    "prashna": (
        ("Prashna Lagna", "ಪ್ರಶ್ನ ಲಗ್ನ", "ప్రశ్న లగ్నం", "பிரசன்ன லக்னம்", "प्रश्न लग्न"),
        ("Answers one question, without a birth time", "ಜನ್ಮ ಸಮಯವಿಲ್ಲದೆ ಒಂದು ಪ್ರಶ್ನೆಗೆ ಉತ್ತರ ನೋಡಲು", "జన్మ సమయం లేకుండా ఒక ప్రశ్నకు సమాధానం చూడటానికి", "பிறப்பு நேரம் இல்லாமல் ஒரு கேள்விக்கு விடை பார்க்க", "जन्म समय के बिना एक प्रश्न का उत्तर देखने के लिए"),
        ("The sign rising when the question is asked", "ಪ್ರಶ್ನೆ ಕೇಳಿದ ಕ್ಷಣದಲ್ಲಿ ಉದಯಿಸುವ ರಾಶಿ", "ప్రశ్న అడిగిన క్షణంలో ఉదయించే రాశి", "கேள்வி கேட்கும் நொடியில் உதிக்கும் ராசி", "प्रश्न पूछने के क्षण उदय होने वाली राशि")),
    "muhurta": (
        ("Muhurta Lagna", "ಮುಹೂರ್ತ ಲಗ್ನ", "ముహూర్త లగ్నం", "முகூர்த்த லக்னம்", "मुहूर्त लग्न"),
        ("Choosing the time to begin something new; tithi, nakshatra and weekday also matter", "ಶುಭ ಕಾರ್ಯ ಆರಂಭದ ಸಮಯ ಆಯ್ಕೆಗೆ; ತಿಥಿ, ನಕ್ಷತ್ರ, ವಾರವನ್ನೂ ನೋಡಬೇಕು", "శుభకార్యం మొదలుపెట్టే సమయం ఎంపికకు; తిథి, నక్షత్రం, వారం కూడా చూడాలి", "சுப காரியம் தொடங்கும் நேரம் தேர்வுக்கு; திதி, நட்சத்திரம், கிழமையும் பார்க்க வேண்டும்", "शुभ कार्य शुरू करने का समय चुनने के लिए; तिथि, नक्षत्र, वार भी देखें"),
        ("The sign rising when the work begins", "ಕಾರ್ಯ ಆರಂಭದ ಸಮಯದಲ್ಲಿ ಉದಯಿಸುವ ರಾಶಿ", "పని మొదలైనప్పుడు ఉదయించే రాశి", "காரியம் தொடங்கும் போது உதிக்கும் ராசி", "कार्य शुरू होते समय उदय होने वाली राशि")),
}

GROUPS = (
    ("lg_main", ("janma", "chandra", "surya")),
    ("lg_special", ("indu", "sri", "hora", "ghati", "bhava", "vighati", "varnada", "pranapada", "bhrigu")),
    ("lg_arudha", ("a1", "a2", "a3", "a4", "a5", "a6", "a7", "a8", "a9", "a10", "a11", "ul")),
    ("lg_jaimini", ("paka", "karakamsha", "swamsha", "atmakaraka", "navamsha", "dashamsha")),
)


def arudha(house_sign: int, lord_sign: int) -> int:
    """Arudha Pada (sign index) of the house in `house_sign` whose lord sits in `lord_sign`."""
    pada = (2 * lord_sign - house_sign) % 12
    return (pada + 9) % 12 if (pada - house_sign) % 12 in (0, 6) else pada


def varnada(lagna_sign: int, hora_lagna_sign: int) -> int:
    """Varnada Lagna (sign index)."""
    odd = lambda s: s % 2 == 0  # noqa: E731 - index 0 is Mesha, an odd sign
    a, b = (s + 1 if odd(s) else 12 - s for s in (lagna_sign, hora_lagna_sign))
    n = ((a + b) if odd(lagna_sign) == odd(hora_lagna_sign) else abs(a - b)) % 12 or 12
    return n - 1 if odd(lagna_sign) else 12 - n


def pranapada_lon(sun_lon: float, hours_since_sunrise: float) -> float:
    extra = (0.0, 240.0, 120.0)[int(sun_lon // 30) % 3]  # movable, fixed, dual sign
    return (sun_lon + hours_since_sunrise * 300.0 + extra) % 360.0


def bhrigu_bindu_lon(rahu_lon: float, moon_lon: float) -> float:
    return (rahu_lon + ((moon_lon - rahu_lon) % 360.0) / 2.0) % 360.0


def natal_lagnas(chart: dict) -> dict:
    """key -> {"rasi", "degree" (text or a dash), "house"}. Those counted from sunrise are left out if there is none."""
    grahas = chart["grahas"]
    lagna_lon = chart["lagna"]["lon"]
    li = int(lagna_lon // 30) % 12
    sun, moon = grahas["Surya (Sun)"]["lon"], grahas["Chandra (Moon)"]["lon"]
    rahu = next(g["lon"] for k, g in grahas.items() if k.startswith("Rahu"))
    sl = chart["special_lagnas"]
    jk = compute_karakamsha(grahas, chart["d1_placements"], chart["d9_placements"])

    lons = {"janma": lagna_lon, "chandra": moon, "surya": sun, "sri": sl["sri_lon"],
            "atmakaraka": grahas[jk["atmakaraka"]]["lon"], "bhrigu": bhrigu_bindu_lon(rahu, moon),
            "paka": grahas[RASI_LORDS[RASIS[li]]]["lon"]}
    signs = {"indu": sl["indu"]["rasi"], "karakamsha": jk["karakamsha_rasi"], "swamsha": jk["karakamsha_rasi"],
             "navamsha": chart["lagna"]["d9_rasi"], "dashamsha": chart["varga_charts"]["D-10"]["lagna_rasi"]}
    if sl["sunrise"]:
        rise_sun, hours = sl["sunrise"]
        for key, rate in (("bhava", 15.0), ("hora", 30.0), ("ghati", 75.0), ("vighati", 4500.0)):  # degrees per hour
            lons[key] = (rise_sun + hours * rate) % 360.0
        lons["pranapada"] = pranapada_lon(sun, hours)
        signs["varnada"] = RASIS[varnada(li, int(lons["hora"] // 30) % 12)]
    for n in range(12):
        house = (li + n) % 12
        lord = int(grahas[RASI_LORDS[RASIS[house]]]["lon"] // 30) % 12
        signs["ul" if n == 11 else f"a{n + 1}"] = RASIS[arudha(house, lord)]

    out = {}
    for _, keys in GROUPS:
        for key in keys:
            if key in lons:
                rasi, degree = RASIS[int(lons[key] // 30) % 12], _dms(lons[key] % 30)
            elif key in signs:
                rasi, degree = signs[key], "—"
            else:
                continue
            out[key] = {"rasi": rasi, "degree": degree, "house": (RASIS.index(rasi) - li) % 12 + 1}
    return out


@with_swe_lock
def lagna_at(when: datetime.datetime, lat: float, lon: float, ayanamsa_mode: int) -> float:
    """Sidereal longitude rising at a place at a moment (timezone-aware): for Prashna and Muhurta."""
    swe.set_sid_mode(ayanamsa_mode)
    u = when.astimezone(datetime.timezone.utc)
    jd = swe.julday(u.year, u.month, u.day, u.hour + u.minute / 60.0 + u.second / 3600.0)
    return float(swe.houses_ex(jd, lat, lon, b"P", flags=swe.FLG_SIDEREAL)[1][0]) % 360.0


def info(key: str, lang: str = "en") -> tuple[str, str, str]:
    """(name, what it shows, how it is found)"""
    i = ("en", "kn", "te", "ta", "hi").index(lang)
    return tuple(part[i] for part in INFO[key])


def lagna_card(key: str, lang: str, sign: str = "", degree: str = "", where: str = "") -> str:
    name, shows, how = (html.escape(x) for x in info(key, lang))
    place = f'<div style="font-size:14px;color:#6b4a2a;">{html.escape(where)}</div>' if where else ""
    value = ""
    if sign:
        value = (f'<div style="font-size:17px;font-weight:700;color:#3b2a1a;">{html.escape(sign)}'
                 + (f' <span style="font-size:13px;font-weight:500;">{html.escape(degree)}</span>' if degree not in ("", "—") else "")
                 + "</div>")
    return (
        '<div style="background:#fffaf0;border:1px solid #e8d9bf;border-left:4px solid #c2410c;border-radius:10px;'
        'padding:9px 12px;font-family:FvaKannada,sans-serif;">'
        f'<div style="font-weight:700;color:#7b1e3a;font-size:18px;line-height:1.5;">{name}</div>{value}{place}'
        f'<div style="font-size:15px;color:#2b2b2b;margin-top:4px;">{shows}</div>'
        f'<div style="font-size:14px;color:#54453a;margin-top:3px;">{how}</div></div>'
    )


def cards_html(cards: list[str]) -> str:
    return ('<div class="fva-lagnas" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,250px),1fr));'
            f'gap:9px;margin:4px 0 16px;">{"".join(cards)}</div>')


def group_html(lagnas: dict, keys: tuple, lang: str) -> str:
    return cards_html([
        lagna_card(k, lang, rasi_label(lagnas[k]["rasi"], RASIS, lang), lagnas[k]["degree"],
                   t("hora_lagna_house", lang).format(n=lagnas[k]["house"]))
        for k in keys if k in lagnas
    ])


def pdf_rows(chart: dict, lang: str) -> list[list[str]]:
    """Name, sign, degree, house and meaning of the 30 birth-chart Lagnas."""
    lagnas = natal_lagnas(chart)
    return [[info(k, lang)[0], v["rasi"], v["degree"], str(v["house"]), info(k, lang)[1]] for k, v in lagnas.items()]
