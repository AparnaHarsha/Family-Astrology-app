"""Constants for Vedic Rasis, Nakshatras, Grahas, Dashas, and South Indian Chart Grid."""

import swisseph as swe

RASIS = [
    "Mesha",
    "Vrishabha",
    "Mithuna",
    "Karka",
    "Simha",
    "Kanya",
    "Tula",
    "Vrischika",
    "Dhanu",
    "Makara",
    "Kumbha",
    "Meena",
]

RASI_ENGLISH = {
    "Mesha": "Aries",
    "Vrishabha": "Taurus",
    "Mithuna": "Gemini",
    "Karka": "Cancer",
    "Simha": "Leo",
    "Kanya": "Virgo",
    "Tula": "Libra",
    "Vrischika": "Scorpio",
    "Dhanu": "Sagittarius",
    "Makara": "Capricorn",
    "Kumbha": "Aquarius",
    "Meena": "Pisces",
}

RASI_LORDS = {
    "Mesha": "Mangala (Mars)",
    "Vrishabha": "Shukra (Venus)",
    "Mithuna": "Budha (Mercury)",
    "Karka": "Chandra (Moon)",
    "Simha": "Surya (Sun)",
    "Kanya": "Budha (Mercury)",
    "Tula": "Shukra (Venus)",
    "Vrischika": "Mangala (Mars)",
    "Dhanu": "Guru (Jupiter)",
    "Makara": "Shani (Saturn)",
    "Kumbha": "Shani (Saturn)",
    "Meena": "Guru (Jupiter)",
}

GRAHA_SHORT = {
    "Surya (Sun)": "Su",
    "Chandra (Moon)": "Mo",
    "Mangala (Mars)": "Ma",
    "Budha (Mercury)": "Me",
    "Guru (Jupiter)": "Ju",
    "Shukra (Venus)": "Ve",
    "Shani (Saturn)": "Sa",
    "Rahu (North Node)": "Ra",
    "Ketu (South Node)": "Ke",
}

GRAHAS = [
    ("Surya (Sun)", swe.SUN),
    ("Chandra (Moon)", swe.MOON),
    ("Mangala (Mars)", swe.MARS),
    ("Budha (Mercury)", swe.MERCURY),
    ("Guru (Jupiter)", swe.JUPITER),
    ("Shukra (Venus)", swe.VENUS),
    ("Shani (Saturn)", swe.SATURN),
    ("Rahu (North Node)", swe.MEAN_NODE),
]

BASE_GRAHAS = GRAHAS[:-1]

AYANAMSA_OPTIONS = {
    "Lahiri / Chitrapaksha (AstroSage Default)": swe.SIDM_LAHIRI,
    "True Chitrapaksha": swe.SIDM_TRUE_CITRA,
    "KP (Krishnamurti)": swe.SIDM_KRISHNAMURTI,
    "B.V. Raman": swe.SIDM_RAMAN,
}

NODE_MODE_OPTIONS = {
    "Mean Node (AstroSage Default)": swe.MEAN_NODE,
    "True Node": swe.TRUE_NODE,
}

NAKSHATRAS = [
    "Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra",
    "Punarvasu", "Pushya", "Ashlesha", "Magha", "Purva Phalguni", "Uttara Phalguni",
    "Hasta", "Chitra", "Swati", "Vishakha", "Anuradha", "Jyeshtha",
    "Mula", "Purva Ashadha", "Uttara Ashadha", "Shravana", "Dhanishta", "Shatabhisha",
    "Purva Bhadrapada", "Uttara Bhadrapada", "Revati",
]

NAKSHATRA_LORDS = [
    "Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury",
] * 3

# Vimshottari Mahadasha sequence and years
VIMSHOTTARI_SEQUENCE = [
    ("Ketu", 7),
    ("Venus", 20),
    ("Sun", 6),
    ("Moon", 10),
    ("Mars", 7),
    ("Rahu", 18),
    ("Jupiter", 16),
    ("Saturn", 19),
    ("Mercury", 17),
]

# Fixed 4x4 South Indian Kundli perimeter layout
SOUTH_INDIAN_GRID = [
    [(0, 0, "Meena"),   (0, 1, "Mesha"),     (0, 2, "Vrishabha"), (0, 3, "Mithuna")],
    [(1, 0, "Kumbha"),  None,                None,                (1, 3, "Karka")],
    [(2, 0, "Makara"),  None,                None,                (2, 3, "Simha")],
    [(3, 0, "Dhanu"),   (3, 1, "Vrischika"), (3, 2, "Tula"),      (3, 3, "Kanya")],
]
