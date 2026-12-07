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
  - `dasha.py`: Vimshottari Mahadasha, Antardasha and Pratyantar dasha with dates
  - `ephemeris.py`: Lahiri sidereal longitudes and chart builder
  - `south_indian_chart.py`: Fixed 4x4 South Indian Kundli HTML renderer
  - `vargas.py`: Shodashavarga — all 16 Parashari divisional charts (D-1 … D-60)
  - `planet_status.py`: Retrograde, combust, vargottama, exalted / debilitated / own / moolatrikona
  - `yogas.py`: Rajyoga detection (Pancha Mahapurusha, Gaja Kesari, Kendra-Trikona, Viparita, Neecha Bhanga, …)
  - `transit.py`: Gochar positions from natal Lagna and Moon, Sade Sati status
  - `panchang.py`: Janma Panchang (Tithi, Vara, Nakshatra, Yoga, Karana, sunrise/sunset)
  - `html_tables.py`: Colour themes and themed HTML tables, headers and cards
  - `swe_lock.py`: One lock around Swiss Ephemeris so concurrent sessions do not mix ayanamsa settings
  - `app_style.py`: App-wide colours (maroon, saffron, gold, ivory), hero banner and CSS
  - `i18n.py`: Interface text in English, Kannada, Telugu, Tamil and Hindi (labels, tabs, sign and planet names in charts)
  - `ashtakavarga.py`: Bhinnashtakavarga, Sarvashtakavarga and Prastharashtakavarga (BPHS bindu tables)
  - `jaimini.py`: Chara Karakas, Karakamsha and Swamsha charts
  - `friendship.py`: Natural, temporal and five-fold combined planetary friendship
  - `kp.py`: KP sign lord, star lord, sub lord and sub-sub lord
  - `shadbala.py`: Shadbala six-fold strength, Ishta and Kashta Phala
  - `ghatak.py`: Ghataka Chakra and Favourable points

## Tests
`pytest` runs engine checks against a reference chart (18 Jan 1980, 18:40, Bangalore Rural) and a headless run of the whole app.
GitHub Actions runs them on every push to `main` (`.github/workflows/tests.yml`).
