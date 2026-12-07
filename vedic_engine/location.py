"""Location geocoding and timezone lookup helpers."""

from geopy.geocoders import Nominatim
from timezonefinder import TimezoneFinder

_TF = TimezoneFinder()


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
