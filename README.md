# Family Vedic Astrology Engine

Modular Streamlit + Swiss Ephemeris (`pysweph`) South Indian horoscope application.

## Structure
- `streamlit_app.py`: UI layout, form state, and chart tabs
- `requirements.txt`: Python dependencies for Streamlit Community Cloud
- `pyproject.toml`: Python `>=3.11` project metadata
- `vedic_engine/`:
  - `constants.py`: Rasis, Nakshatras, Grahas, Dasha lords, South Indian 4x4 grid
  - `location.py`: Geocoding and timezone lookup
  - `nakshatra.py`: Nakshatra and Pada calculations
  - `divisions.py`: Rashi (D-1), Drekkana (D-3), and Navamsha (D-9) helpers
  - `dasha.py`: Vimshottari Mahadasha overview
  - `ephemeris.py`: Lahiri sidereal longitudes and chart builder
  - `south_indian_chart.py`: Fixed 4x4 South Indian Kundli HTML renderer
