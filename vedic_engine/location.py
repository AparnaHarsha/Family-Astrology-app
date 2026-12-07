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


def lookup_location_details(city_query: str):
    geolocator = Nominatim(user_agent="family_astrology_app_2026", timeout=10)
    location = geolocator.geocode(city_query.strip())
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


def clean_address(address: str) -> str:
    """Drop postal codes (parts made only of digits) from a map address."""
    parts = [p.strip() for p in str(address or "").split(",")]
    return ", ".join(p for p in parts if p and not re.fullmatch(r"[\d\s-]+", p))


def localized_address(city_query: str, lang: str):
    """The same place's address written in another language (e.g. 'kn'), or None."""
    geolocator = Nominatim(user_agent="family_astrology_app_2026", timeout=10)
    location = geolocator.geocode(city_query.strip(), language=lang)
    return location.address if location else None
