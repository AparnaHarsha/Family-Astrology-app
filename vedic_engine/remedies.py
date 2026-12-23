"""Ishta Devata, and simple remedies for the doshas this app finds. Free remedies come first.

Ishta Devata: the 12th sign from the Karakamsha in the Navamsha (BPHS, effects of the 12th from Karakamsha:
Sun - Shiva, Moon - Gauri, Mars - Subrahmanya, Venus - Lakshmi, Rahu - Durga, Ketu - Ganesha). Mercury and
Saturn - Vishnu, Jupiter - Samba Shiva, and using the sign's lord when it is empty, follow common Jaimini practice.
"""

from __future__ import annotations

import datetime
import html

from .constants import RASI_LORDS, RASIS
from .i18n import _ORDER, _TEXT, t
from .i18n_render import L
from .jaimini import compute_chara_karakas
from .mangal import mangal_dosha
from .planet_status import EXALTATION, JUPITER, MARS, MERCURY, MOON, OWN_SIGNS, SATURN, SUN, VENUS

_SHIVA_MANTRA = ("Om Namah Shivaya", "ಓಂ ನಮಃ ಶಿವಾಯ", "ఓం నమః శివాయ", "ஓம் நமசிவாய", "ॐ नमः शिवाय")
_VISHNU = (("Vishnu", "ವಿಷ್ಣು", "విష్ణువు", "விஷ்ணு", "विष्णु"),
           ("Om Namo Narayanaya", "ಓಂ ನಮೋ ನಾರಾಯಣಾಯ", "ఓం నమో నారాయణాయ", "ஓம் நமோ நாராயணாய", "ॐ नमो नारायणाय"))

# planet: (deity, mantra), each in 5 languages
ISHTA = {
    SUN: (("Shiva", "ಶಿವ", "శివుడు", "சிவன்", "शिव"), _SHIVA_MANTRA),
    MOON: (("Gauri (Parvati)", "ಗೌರಿ (ಪಾರ್ವತಿ)", "గౌరి (పార్వతి)", "கௌரி (பார்வதி)", "गौरी (पार्वती)"),
           ("Om Gauryai Namah", "ಓಂ ಗೌರ್ಯೈ ನಮಃ", "ఓం గౌర్యై నమః", "ஓம் கௌர்யை நமஹ", "ॐ गौर्यै नमः")),
    MARS: (("Subrahmanya", "ಸುಬ್ರಹ್ಮಣ್ಯ", "సుబ్రహ్మణ్యుడు", "முருகன்", "कार्तिकेय (सुब्रह्मण्य)"),
           ("Om Sharavanabhavaya Namah", "ಓಂ ಶರವಣಭವಾಯ ನಮಃ", "ఓం శరవణభవాయ నమః", "ஓம் சரவணபவாய நமஹ", "ॐ शरवणभवाय नमः")),
    MERCURY: _VISHNU,
    JUPITER: (("Samba Shiva (Shiva with Parvati)", "ಸಾಂಬ ಶಿವ (ಪಾರ್ವತಿ ಸಮೇತ ಶಿವ)", "సాంబ శివుడు (పార్వతీ సమేత శివుడు)",
               "சாம்ப சிவன் (பார்வதியுடன் சிவன்)", "सांब शिव (पार्वती सहित शिव)"), _SHIVA_MANTRA),
    VENUS: (("Lakshmi", "ಲಕ್ಷ್ಮಿ", "లక్ష్మి", "லட்சுமி", "लक्ष्मी"),
            ("Om Mahalakshmyai Namah", "ಓಂ ಮಹಾಲಕ್ಷ್ಮ್ಯೈ ನಮಃ", "ఓం మహాలక్ష్మ్యై నమః", "ஓம் மகாலட்சுமியை நமஹ", "ॐ महालक्ष्म्यै नमः")),
    SATURN: _VISHNU,
    "Rahu (North Node)": (("Durga", "ದುರ್ಗಾ", "దుర్గ", "துர்க்கை", "दुर्गा"),
                          ("Om Durgayai Namah", "ಓಂ ದುರ್ಗಾಯೈ ನಮಃ", "ఓం దుర్గాయై నమః", "ஓம் துர்காயை நமஹ", "ॐ दुर्गायै नमः")),
    "Ketu (South Node)": (("Ganesha", "ಗಣೇಶ", "గణేశుడు", "விநாயகர்", "गणेश"),
                          ("Om Gam Ganapataye Namah", "ಓಂ ಗಂ ಗಣಪತಯೇ ನಮಃ", "ఓం గం గణపతయే నమః", "ஓம் கம் கணபதயே நமஹ", "ॐ गं गणपतये नमः")),
}

# planet: (mantra, at home, temple), each in 5 languages. Temples: the Navagraha temples of the Kaveri region.
REMEDY = {
    SUN: (
        ("Om Suryaya Namah", "ಓಂ ಸೂರ್ಯಾಯ ನಮಃ", "ఓం సూర్యాయ నమః", "ஓம் சூர்யாய நமஹ", "ॐ सूर्याय नमः"),
        ("Sunday: offer water to the rising Sun, read Aditya Hridayam",
         "ಭಾನುವಾರ: ಉದಯ ಸೂರ್ಯನಿಗೆ ಅರ್ಘ್ಯ ಕೊಡಿ, ಆದಿತ್ಯ ಹೃದಯ ಓದಿ",
         "ఆదివారం: ఉదయించే సూర్యునికి అర్ఘ్యం ఇవ్వండి, ఆదిత్య హృదయం చదవండి",
         "ஞாயிறு: உதய சூரியனுக்கு நீர் அர்ப்பணியுங்கள், ஆதித்ய ஹிருதயம் படியுங்கள்",
         "रविवार: उगते सूर्य को जल दें, आदित्य हृदय पढ़ें"),
        ("Suryanar Kovil, Tamil Nadu", "ಸೂರ್ಯನಾರ್ ಕೋವಿಲ್, ತಮಿಳುನಾಡು", "సూర్యనార్ కోవిల్, తమిళనాడు", "சூரியனார் கோவில், தமிழ்நாடு", "सूर्यनार कोविल, तमिलनाडु")),
    MOON: (
        ("Om Chandraya Namah", "ಓಂ ಚಂದ್ರಾಯ ನಮಃ", "ఓం చంద్రాయ నమః", "ஓம் சந்திராய நமஹ", "ॐ चन्द्राय नमः"),
        ("Monday: pray to Shiva and Parvati", "ಸೋಮವಾರ: ಶಿವ-ಪಾರ್ವತಿಯರನ್ನು ಪ್ರಾರ್ಥಿಸಿ", "సోమవారం: శివపార్వతులను ప్రార్థించండి",
         "திங்கள்: சிவன், பார்வதியை வணங்குங்கள்", "सोमवार: शिव-पार्वती की प्रार्थना करें"),
        ("Thingalur, Tamil Nadu", "ತಿಂಗಳೂರು, ತಮಿಳುನಾಡು", "తింగళూరు, తమిళనాడు", "திங்களூர், தமிழ்நாடு", "तिंगलूर, तमिलनाडु")),
    MARS: (
        ("Om Mangalaya Namah", "ಓಂ ಮಂಗಳಾಯ ನಮಃ", "ఓం మంగళాయ నమః", "ஓம் மங்களாய நமஹ", "ॐ मङ्गलाय नमः"),
        ("Tuesday: read Hanuman Chalisa or pray to Subrahmanya", "ಮಂಗಳವಾರ: ಹನುಮಾನ್ ಚಾಲೀಸಾ ಓದಿ ಅಥವಾ ಸುಬ್ರಹ್ಮಣ್ಯನನ್ನು ಪ್ರಾರ್ಥಿಸಿ",
         "మంగళవారం: హనుమాన్ చాలీసా చదవండి లేదా సుబ్రహ్మణ్యుని ప్రార్థించండి",
         "செவ்வாய்: அனுமன் சாலீசா படியுங்கள் அல்லது முருகனை வணங்குங்கள்",
         "मंगलवार: हनुमान चालीसा पढ़ें या कार्तिकेय की प्रार्थना करें"),
        ("Vaitheeswaran Koil, Tamil Nadu", "ವೈತೀಶ್ವರನ್ ಕೋವಿಲ್, ತಮಿಳುನಾಡು", "వైదీశ్వరన్ కోవిల్, తమిళనాడు", "வைத்தீஸ்வரன் கோவில், தமிழ்நாடு", "वैदीश्वरन कोविल, तमिलनाडु")),
    MERCURY: (
        ("Om Budhaya Namah", "ಓಂ ಬುಧಾಯ ನಮಃ", "ఓం బుధాయ నమః", "ஓம் புதாய நமஹ", "ॐ बुधाय नमः"),
        ("Wednesday: read or listen to Vishnu Sahasranama", "ಬುಧವಾರ: ವಿಷ್ಣು ಸಹಸ್ರನಾಮ ಓದಿ ಅಥವಾ ಕೇಳಿ",
         "బుధవారం: విష్ణు సహస్రనామం చదవండి లేదా వినండి", "புதன்: விஷ்ணு சகஸ்ரநாமம் படியுங்கள் அல்லது கேளுங்கள்",
         "बुधवार: विष्णु सहस्रनाम पढ़ें या सुनें"),
        ("Thiruvenkadu, Tamil Nadu", "ತಿರುವೆಂಕಾಡು, ತಮಿಳುನಾಡು", "తిరువెంకాడు, తమిళనాడు", "திருவெண்காடு, தமிழ்நாடு", "तिरुवेंकाडु, तमिलनाडु")),
    JUPITER: (
        ("Om Gurave Namah", "ಓಂ ಗುರವೇ ನಮಃ", "ఓం గురవే నమః", "ஓம் குரவே நமஹ", "ॐ गुरवे नमः"),
        ("Thursday: pray to Dakshinamurthy or your Guru", "ಗುರುವಾರ: ದಕ್ಷಿಣಾಮೂರ್ತಿ ಅಥವಾ ನಿಮ್ಮ ಗುರುವನ್ನು ಪ್ರಾರ್ಥಿಸಿ",
         "గురువారం: దక్షిణామూర్తిని లేదా మీ గురువును ప్రార్థించండి", "வியாழன்: தட்சிணாமூர்த்தியை அல்லது உங்கள் குருவை வணங்குங்கள்",
         "गुरुवार: दक्षिणामूर्ति या अपने गुरु की प्रार्थना करें"),
        ("Alangudi, Tamil Nadu", "ಆಲಂಗುಡಿ, ತಮಿಳುನಾಡು", "ఆలంగుడి, తమిళనాడు", "ஆலங்குடி, தமிழ்நாடு", "आलंगुडी, तमिलनाडु")),
    VENUS: (
        ("Om Shukraya Namah", "ಓಂ ಶುಕ್ರಾಯ ನಮಃ", "ఓం శుక్రాయ నమః", "ஓம் சுக்ராய நமஹ", "ॐ शुक्राय नमः"),
        ("Friday: read Mahalakshmi Ashtakam", "ಶುಕ್ರವಾರ: ಮಹಾಲಕ್ಷ್ಮಿ ಅಷ್ಟಕ ಓದಿ", "శుక్రవారం: మహాలక్ష్మి అష్టకం చదవండి",
         "வெள்ளி: மகாலட்சுமி அஷ்டகம் படியுங்கள்", "शुक्रवार: महालक्ष्मी अष्टक पढ़ें"),
        ("Kanjanur, Tamil Nadu", "ಕಂಜನೂರು, ತಮಿಳುನಾಡು", "కంజనూరు, తమిళనాడు", "கஞ்சனூர், தமிழ்நாடு", "कंजनूर, तमिलनाडु")),
    SATURN: (
        ("Om Shanaishcharaya Namah", "ಓಂ ಶನೈಶ್ಚರಾಯ ನಮಃ", "ఓం శనైశ్చరాయ నమః", "ஓம் சனைச்சராய நமஹ", "ॐ शनैश्चराय नमः"),
        ("Saturday: read Hanuman Chalisa, light a sesame-oil lamp, help someone in need",
         "ಶನಿವಾರ: ಹನುಮಾನ್ ಚಾಲೀಸಾ ಓದಿ, ಎಳ್ಳೆಣ್ಣೆ ದೀಪ ಹಚ್ಚಿ, ಕಷ್ಟದಲ್ಲಿರುವವರಿಗೆ ಸಹಾಯ ಮಾಡಿ",
         "శనివారం: హనుమాన్ చాలీసా చదవండి, నువ్వుల నూనె దీపం వెలిగించండి, అవసరంలో ఉన్నవారికి సహాయం చేయండి",
         "சனி: அனுமன் சாலீசா படியுங்கள், நல்லெண்ணெய் விளக்கேற்றுங்கள், தேவையுள்ளவருக்கு உதவுங்கள்",
         "शनिवार: हनुमान चालीसा पढ़ें, तिल के तेल का दीया जलाएँ, ज़रूरतमंद की मदद करें"),
        ("Thirunallar, Karaikal", "ತಿರುನಳ್ಳಾರ್, ಕಾರೈಕಲ್", "తిరునళ్ళార్, కారైకాల్", "திருநள்ளாறு, காரைக்கால்", "तिरुनल्लार, कराईकल")),
}

_TEXT.update({
    "id_label": ("Ishta Devata", "ಇಷ್ಟ ದೇವತೆ", "ఇష్ట దైవం", "இஷ்ட தெய்வம்", "इष्ट देवता"),
    "id_note": (
        "Ishta Devata: the 12th sign from the Karakamsha in the Navamsha (Parashara and Jaimini). Traditions differ on some deities; "
        "if your family already has a deity, continue with that worship.",
        "ಇಷ್ಟ ದೇವತೆ: ನವಾಂಶದಲ್ಲಿ ಕಾರಕಾಂಶದಿಂದ 12ನೇ ರಾಶಿ (ಪರಾಶರ, ಜೈಮಿನಿ). ಕೆಲವು ದೇವತೆಗಳ ವಿಷಯದಲ್ಲಿ ಸಂಪ್ರದಾಯಗಳು ಬೇರೆಯಾಗಿವೆ; "
        "ನಿಮ್ಮ ಮನೆದೇವರಿದ್ದರೆ ಆ ಪೂಜೆಯನ್ನೇ ಮುಂದುವರಿಸಿ.",
        "ఇష్ట దైవం: నవాంశలో కారకాంశ నుండి 12వ రాశి (పరాశర, జైమిని). కొన్ని దేవతల విషయంలో సంప్రదాయాలు వేరు; "
        "మీకు కులదైవం ఉంటే ఆ పూజనే కొనసాగించండి.",
        "இஷ்ட தெய்வம்: நவாம்சத்தில் காரகாம்சத்திலிருந்து 12வது ராசி (பராசரர், ஜைமினி). சில தெய்வங்களில் மரபுகள் மாறுபடும்; "
        "உங்களுக்குக் குலதெய்வம் இருந்தால் அந்த வழிபாட்டையே தொடருங்கள்.",
        "इष्ट देवता: नवांश में कारकांश से 12वीं राशि (पराशर, जैमिनि)। कुछ देवताओं पर परंपराएँ अलग हैं; "
        "यदि आपके कुलदेवता हैं तो वही पूजा जारी रखें।"),
    "rm_title": ("Simple remedies", "ಸರಳ ಪರಿಹಾರಗಳು", "సులభ పరిహారాలు", "எளிய பரிகாரங்கள்", "सरल उपाय"),
    "rm_for": ("For", "ಯಾವುದಕ್ಕೆ", "దేనికి", "எதற்கு", "किसके लिए"),
    "rm_mantra": ("Mantra (free)", "ಮಂತ್ರ (ಉಚಿತ)", "మంత్రం (ఉచితం)", "மந்திரம் (இலவசம்)", "मंत्र (निःशुल्क)"),
    "rm_home": ("At home (free)", "ಮನೆಯಲ್ಲಿ (ಉಚಿತ)", "ఇంట్లో (ఉచితం)", "வீட்டில் (இலவசம்)", "घर पर (निःशुल्क)"),
    "rm_temple": ("Temple (optional)", "ದೇವಸ್ಥಾನ (ಐಚ್ಛಿಕ)", "ఆలయం (ఐచ్ఛికం)", "கோவில் (விருப்பம்)", "मंदिर (वैकल्पिक)"),
    "rm_none": (
        "None of the doshas checked here needs a remedy now. Daily prayer to your Ishta Devata is enough.",
        "ಇಲ್ಲಿ ಪರಿಶೀಲಿಸಿದ ಯಾವ ದೋಷಕ್ಕೂ ಈಗ ಪರಿಹಾರ ಬೇಕಿಲ್ಲ. ಇಷ್ಟ ದೇವತೆಯ ನಿತ್ಯ ಪ್ರಾರ್ಥನೆ ಸಾಕು.",
        "ఇక్కడ పరిశీలించిన ఏ దోషానికీ ఇప్పుడు పరిహారం అవసరం లేదు. ఇష్ట దైవానికి నిత్య ప్రార్థన చాలు.",
        "இங்கே பார்த்த எந்த தோஷத்திற்கும் இப்போது பரிகாரம் தேவையில்லை. இஷ்ட தெய்வத்தின் தினசரி வழிபாடு போதும்.",
        "यहाँ जाँचे गए किसी दोष के लिए अभी उपाय की ज़रूरत नहीं है। इष्ट देवता की नित्य प्रार्थना पर्याप्त है।"),
    "rm_note": (
        "Checked: Mangal Dosha, Sade Sati, Ardhashtama and Ashtama Shani, and debilitated planets. "
        "The free remedies are enough: say the mantra 108 times, or as many as you can. Any nearby temple is fine, and no costly pooja "
        "is needed. These are acts of faith, not a guarantee, and do not replace a doctor or other expert help.",
        "ಪರಿಶೀಲಿಸಿದ್ದು: ಕುಜ ದೋಷ, ಸಾಡೇಸಾತಿ, ಅರ್ಧಾಷ್ಟಮ ಮತ್ತು ಅಷ್ಟಮ ಶನಿ, ನೀಚ ಗ್ರಹಗಳು. "
        "ಉಚಿತ ಪರಿಹಾರಗಳೇ ಸಾಕು: ಮಂತ್ರವನ್ನು 108 ಬಾರಿ ಅಥವಾ ಸಾಧ್ಯವಾದಷ್ಟು ಜಪಿಸಿ. ಹತ್ತಿರದ ಯಾವ ದೇವಸ್ಥಾನವಾದರೂ ಸರಿ, ದುಬಾರಿ ಪೂಜೆ ಬೇಕಿಲ್ಲ. "
        "ಇವು ನಂಬಿಕೆಯ ಆಚರಣೆಗಳು, ಖಾತರಿಯಲ್ಲ; ವೈದ್ಯರ ಅಥವಾ ತಜ್ಞರ ಸಹಾಯಕ್ಕೆ ಬದಲಿ ಅಲ್ಲ.",
        "పరిశీలించినవి: కుజ దోషం, ఏలినాటి శని, అర్ధాష్టమ, అష్టమ శని, నీచ గ్రహాలు. "
        "ఉచిత పరిహారాలే చాలు: మంత్రాన్ని 108 సార్లు లేదా వీలైనన్ని సార్లు జపించండి. దగ్గరలోని ఏ ఆలయమైనా సరే, ఖరీదైన పూజ అవసరం లేదు. "
        "ఇవి విశ్వాస ఆచారాలు, హామీ కాదు; వైద్యుల లేదా నిపుణుల సహాయానికి ప్రత్యామ్నాయం కాదు.",
        "பார்த்தவை: செவ்வாய் தோஷம், ஏழரைச் சனி, அர்த்தாஷ்டம, அஷ்டமச் சனி, நீச கிரகங்கள். "
        "இலவசப் பரிகாரங்களே போதும்: மந்திரத்தை 108 முறை அல்லது முடிந்தவரை ஜபியுங்கள். அருகிலுள்ள எந்தக் கோவிலும் போதும், செலவான பூஜை தேவையில்லை. "
        "இவை நம்பிக்கை வழிபாடுகள், உத்தரவாதம் அல்ல; மருத்துவர் அல்லது நிபுணர் உதவிக்கு மாற்றல்ல.",
        "जाँचे गए: मंगल दोष, साढ़ेसाती, अर्धाष्टम और अष्टम शनि, नीच ग्रह। "
        "निःशुल्क उपाय ही पर्याप्त हैं: मंत्र 108 बार या जितना हो सके जपें। पास का कोई भी मंदिर ठीक है, महँगी पूजा की ज़रूरत नहीं। "
        "ये श्रद्धा के कार्य हैं, गारंटी नहीं; डॉक्टर या विशेषज्ञ की मदद का विकल्प नहीं।"),
})


def _idx(lang: str) -> int:
    return _ORDER.index(lang) if lang in _ORDER else 0


def ishta_planet(grahas: dict) -> str:
    """The planet that shows the Ishta Devata: in the 12th from the Karakamsha (D-9), else that sign's lord."""
    atmakaraka = compute_chara_karakas(grahas)[0][1]
    sign = RASIS[(RASIS.index(grahas[atmakaraka]["d9_rasi"]) - 1) % 12]
    there = [p for p in ISHTA if p in grahas and grahas[p]["d9_rasi"] == sign]
    if not there:
        return RASI_LORDS[sign]
    # Several planets: exalted there first, then own sign, then the most advanced in degree
    return max(there, key=lambda p: (EXALTATION[p][0] == sign, sign in OWN_SIGNS.get(p, ()), grahas[p]["lon"] % 30.0))


def ishta_devata(grahas: dict, lang: str = "en") -> tuple:
    """(deity, mantra)"""
    deity, mantra = ISHTA[ishta_planet(grahas)]
    return deity[_idx(lang)], mantra[_idx(lang)]


def find_doshas(chart: dict, ayanamsa_mode: int, today: datetime.date | None = None) -> list:
    """[(planet, [reason keys])] for what needs a remedy now. Cancelled doshas are left out."""
    from .shani import shani_periods, status

    today = today or datetime.date.today()
    found = {}
    if mangal_dosha(chart)["result"] == "md_present":
        found.setdefault(MARS, []).append("md_title")
    periods = shani_periods(chart, ayanamsa_mode)
    for kind in ("sadesati", "ardhashtama", "ashtama"):
        if any(status(p, today) == "running" for p in periods[kind]):
            found.setdefault(SATURN, []).append("sh_" + kind)
    cancelled = {y["Planets"] for y in chart.get("yogas") or [] if y["Yoga"].startswith("Neecha Bhanga")}
    for planet in REMEDY:
        english = planet.split("(")[1].rstrip(")")
        if chart["planet_status"][planet]["dignity"] == "Debilitated" and english not in cancelled:
            found.setdefault(planet, []).append("debilitated")
    return list(found.items())


def remedy_rows(doshas: list, lang: str = "en") -> list:
    """Table rows: what it is for, mantra, home practice, temple."""
    rows = []
    for planet, reasons in doshas:
        why = ", ".join(f"{L(planet, lang)} - {L('Debilitated', lang)}" if r == "debilitated" else t(r, lang) for r in reasons)
        rows.append([why] + [text[_idx(lang)] for text in REMEDY[planet]])
    return rows


def headers(lang: str = "en") -> list:
    return [t(k, lang) for k in ("rm_for", "rm_mantra", "rm_home", "rm_temple")]


def ishta_card(grahas: dict, lang: str = "en") -> str:
    deity, mantra = ishta_devata(grahas, lang)
    return (
        '<div class="fva-ishta" style="background:#fffbea;border:1px solid #ecdc9f;border-left:5px solid #9a7b1c;'
        'border-radius:10px;padding:10px 14px;margin:6px 0 8px;font-family:sans-serif;">'
        f'<div style="font-size:12.5px;color:#7a6118;">{html.escape(t("id_label", lang))}</div>'
        f'<div style="font-size:19px;font-weight:700;color:#9a7b1c;margin:2px 0;">{html.escape(deity)}</div>'
        f'<div style="font-size:14px;color:#3b2a1a;">📿 {html.escape(mantra)}</div></div>'
    )


def remedies_html(doshas: list, lang: str = "en") -> str:
    """One card per planet; text wraps, so nothing needs sideways scrolling on a phone."""
    if not doshas:
        return (f'<div class="fva-remedies" style="background:#f2fbf6;border:1px solid #c7e6d5;border-radius:10px;padding:10px 14px;'
                f'font-family:sans-serif;color:#1f5c42;">✅ {html.escape(t("rm_none", lang))}</div>')
    cards = []
    _, *labels = headers(lang)
    for why, *texts in remedy_rows(doshas, lang):
        lines = "".join(
            f'<div style="margin-top:5px;">{icon} <b>{html.escape(label)}:</b> {html.escape(text)}</div>'
            for icon, label, text in zip("📿🏠🛕", labels, texts)
        )
        cards.append(
            '<div style="background:#f2fbf6;border:1px solid #c7e6d5;border-left:5px solid #2f7d5b;border-radius:10px;'
            f'padding:10px 14px;font-size:14px;color:#2b2b2b;"><div style="font-weight:700;color:#2f7d5b;font-size:15.5px;">'
            f'{html.escape(why)}</div>{lines}</div>'
        )
    return ('<div class="fva-remedies" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:8px;'
            f'font-family:sans-serif;margin:6px 0 8px;">{"".join(cards)}</div>')
