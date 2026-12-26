"""Location geocoding and timezone lookup helpers."""

import re

from geopy.geocoders import Nominatim
from timezonefinder import TimezoneFinder

_TF = TimezoneFinder()


def parse_coordinate(text: str, is_latitude: bool) -> float:
    """
    Parse degrees-minutes (13N06) or decimal coordinates into signed decimal degrees.
    Accepts e.g. "13N06", "13N6", "77E13", "13°06'N", "13 06 N", "13.1", "-77.2167".
    """
    raw = str(text).strip().upper()
    if not raw:
        raise ValueError("empty coordinate")
    hemis = [c for c in raw if c in "NSEW"]
    if len(hemis) > 1:
        raise ValueError(f"'{text}' has more than one direction letter")
    if hemis:
        h = hemis[0]
        if is_latitude and h not in "NS":
            raise ValueError(f"latitude '{text}' must use N or S")
        if not is_latitude and h not in "EW":
            raise ValueError(f"longitude '{text}' must use E or W")
    nums = re.findall(r"\d+(?:\.\d+)?", raw)
    if not nums or len(nums) > 3:
        raise ValueError(f"could not read '{text}'")
    deg = float(nums[0])
    minutes = float(nums[1]) if len(nums) > 1 else 0.0
    seconds = float(nums[2]) if len(nums) > 2 else 0.0
    if minutes >= 60 or seconds >= 60:
        raise ValueError(f"minutes/seconds must be below 60 in '{text}'")
    value = deg + minutes / 60.0 + seconds / 3600.0
    negative = raw.startswith("-") or (hemis and hemis[0] in "SW")
    value = -value if negative else value
    limit = 90.0 if is_latitude else 180.0
    if abs(value) > limit:
        raise ValueError(f"'{text}' is out of range")
    return value


def format_coordinate(value: float, is_latitude: bool) -> str:
    """Format decimal degrees as degrees-minutes, e.g. 13.1 -> 13N06."""
    hemi = ("N" if value >= 0 else "S") if is_latitude else ("E" if value >= 0 else "W")
    total_min = int(round(abs(value) * 60))
    d, m = divmod(total_min, 60)
    return f"{d}{hemi}{m:02d}"


_ALIASES = (("orissa", "odisha"), ("bangalore", "bengaluru"), ("mysore", "mysuru"), ("bombay", "mumbai"),
            ("madras", "chennai"), ("calcutta", "kolkata"))


def _candidates(query: str) -> list:
    """The typed place first, then other readings of it, so near-misses are still found:
    'A or B' is tried as A and as B, old names get their new spelling, the most specific part
    is dropped, India is added, and a single e/a slip in the first word is tried last."""
    q = re.sub(r"\s+", " ", str(query)).strip(" ,")
    base = [q]
    for alt in re.split(r"\s+(?:or|/)\s+", q, flags=re.I):
        base.append(alt.strip(" ,"))
    for item in list(base):
        for old, new in _ALIASES:
            if old in item.lower():
                base.append(re.sub(old, new, item, flags=re.I))
    out = []
    for item in base:
        out.append(item)
        parts = [p.strip() for p in item.split(",") if p.strip()]
        if len(parts) > 1:
            out.append(", ".join(parts[1:]))
        if "india" not in item.lower():
            out.append(f"{item}, India")
    first = q.split(",")[0].split(" ")[0]
    rest = q[len(first):]
    for i, ch in enumerate(first):
        if i and ch.lower() in "ea":
            slip = first[:i] + ("a" if ch.lower() == "e" else "e") + first[i + 1:]
            out.append(f"{slip}{rest}, India")
    seen, unique = set(), []
    for item in out:
        if item and item.lower() not in seen:
            seen.add(item.lower())
            unique.append(item)
    return unique[:14]


def _geocode(city_query: str, language: str | None = None):
    geolocator = Nominatim(user_agent="family_astrology_app_2026", timeout=10)
    for candidate in _candidates(city_query):
        location = geolocator.geocode(candidate, language=language) if language else geolocator.geocode(candidate)
        if location:
            return location
    return None


_LAT = re.compile(r"(\d{1,2}(?:\.\d+)?\s*°?\s*[NS]\s*\d{0,2}(?:\.\d+)?)", re.I)
_LON = re.compile(r"(\d{1,3}(?:\.\d+)?\s*°?\s*[EW]\s*\d{0,2}(?:\.\d+)?)", re.I)
_PAIR = re.compile(r"^\s*(-?\d{1,2}\.\d+)\s*[,;/ ]\s*(-?\d{1,3}\.\d+)\s*$")


def coords_from_text(text: str):
    """(lat, lon) when the place box holds coordinates, e.g. '18N42 and 82E55' or '18.7, 82.9'; else None."""
    s = str(text or "")
    try:
        pair = _PAIR.match(s)
        if pair:
            return parse_coordinate(pair.group(1), True), parse_coordinate(pair.group(2), False)
        lat, lon = _LAT.search(s), _LON.search(s)
        if lat and lon:
            return parse_coordinate(lat.group(1), True), parse_coordinate(lon.group(1), False)
    except ValueError:
        pass
    return None


def lookup_location_details(city_query: str):
    typed = coords_from_text(city_query)
    if typed:
        lat, lon = typed
        return {"address": f"{format_coordinate(lat, True)}, {format_coordinate(lon, False)}",
                "lat": lat, "lon": lon, "timezone": _TF.timezone_at(lng=lon, lat=lat)}
    location = _geocode(city_query)
    if not location:
        return None
    tz_name = _TF.timezone_at(lng=location.longitude, lat=location.latitude)
    return {
        "address": location.address,
        "lat": float(location.latitude),
        "lon": float(location.longitude),
        "timezone": tz_name,
    }


def timezone_for(lat: float, lon: float):
    """Time zone name (e.g. 'Asia/Kolkata') for coordinates. Works offline."""
    return _TF.timezone_at(lng=float(lon), lat=float(lat))


_POSTAL = re.compile(r"(?:\bpin\s*(?:code)?\W*)?(?<!\d)(?:\d{5,6}|\d{3}[\s-]\d{3})(?!\d)", re.I)


def clean_address(address: str, pincode: str = "") -> str:
    """Drop postal codes from an address: parts made only of digits, codes written next to a name
    ("Bengaluru 560001"), and the given pincode in any form."""
    text = str(address or "")
    if len(str(pincode or "").strip()) >= 4:
        text = re.sub(re.escape(str(pincode).strip()), " ", text, flags=re.I)
    parts = (re.sub(r"\s+", " ", _POSTAL.sub(" ", p)).strip(" -–:.()") for p in text.split(","))
    return ", ".join(p for p in parts if p and not re.fullmatch(r"[\d\s-]+", p))


def localized_address(city_query: str, lang: str):
    """The same place's address written in another language (e.g. 'kn'), or None."""
    location = _geocode(city_query, lang)
    return location.address if location else None
