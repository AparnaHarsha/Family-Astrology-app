"""App-wide look: temple palette of deep maroon, saffron, gold and ivory."""

APP_CSS = """
<style>
.stApp {
  background:
    radial-gradient(circle at 8% 0%, rgba(234,138,40,0.10) 0, transparent 38%),
    radial-gradient(circle at 100% 12%, rgba(123,30,58,0.08) 0, transparent 34%),
    linear-gradient(180deg, #FFF8EE 0%, #FDF1E1 100%);
}
.block-container { padding-top: 1.6rem; }

/* Hero banner */
.fva-hero {
  background: linear-gradient(120deg, #5B1230 0%, #7B1E3A 38%, #B4461B 78%, #E07A1F 100%);
  border-radius: 18px; padding: 22px 26px; margin-bottom: 18px; color: #FFF3DC;
  box-shadow: 0 10px 28px rgba(91,18,48,0.28); position: relative; overflow: hidden;
}
.fva-hero:after {
  content: "ॐ"; position: absolute; right: 22px; top: -18px; font-size: 150px;
  color: rgba(255,214,140,0.16); font-family: serif;
}
.fva-hero .om { font-size: 44px; color: #FFD27A; font-family: serif; line-height: 1;
  text-shadow: 0 0 14px rgba(255,190,90,0.7); }
.fva-hero h1 { color: #FFF3DC !important; font-size: 2.0rem; margin: 6px 0 2px 0; padding: 0;
  letter-spacing: 0.4px; }
.fva-hero p { color: #FBD9A6; margin: 0; font-size: 0.98rem; }

/* Form card */
[data-testid="stForm"] {
  background: linear-gradient(180deg, #FFFDF8 0%, #FFF4E3 100%);
  border: 1px solid #EBC99A; border-top: 5px solid #C2410C; border-radius: 16px;
  box-shadow: 0 6px 18px rgba(123,30,58,0.08);
}

/* Buttons */
.stButton > button, .stFormSubmitButton > button, .stDownloadButton > button {
  background: linear-gradient(90deg, #7B1E3A 0%, #C2410C 100%); color: #FFF6E5;
  border: 0; border-radius: 999px; font-weight: 600;
  box-shadow: 0 3px 10px rgba(123,30,58,0.22);
}
.stButton > button:hover, .stFormSubmitButton > button:hover, .stDownloadButton > button:hover {
  background: linear-gradient(90deg, #5B1230 0%, #E07A1F 100%); color: #FFFFFF;
}

/* Folder tabs: every tab is a clear button with a border, all tabs wrap onto the screen
   (no hidden ones off to the right), and the chosen one joins the panel below.
   Uses role="tab" selectors, which work in every Streamlit version. */
.stTabs [role="tablist"] {
  display: flex !important; flex-wrap: wrap !important; gap: 4px !important;
  overflow: visible !important; border-bottom: 3px solid #7B1E3A !important;
  padding: 4px 6px 0 6px !important; align-items: flex-end;
}
.stTabs [role="tab"] {
  background: #F8E9D2 !important; border: 1px solid #DDB27A !important; border-bottom: none !important;
  border-radius: 8px 8px 0 0 !important; padding: 4px 9px !important; min-height: 0 !important; height: auto !important;
  margin: 0 !important; color: #6B3A1E !important; font-weight: 600 !important; white-space: nowrap;
  box-shadow: 0 -1px 4px rgba(123,30,58,0.08); transition: background .15s, transform .15s;
}
.stTabs [role="tab"] p { font-weight: 600 !important; font-size: 0.82rem !important; line-height: 1.3 !important; }
.stTabs [role="tab"]:hover { background: #FCE0BC !important; color: #7B1E3A !important; transform: translateY(-2px); }
.stTabs [role="tab"][aria-selected="true"] {
  background: linear-gradient(180deg, #7B1E3A, #9E2F2A) !important; color: #FFF6E5 !important;
  border-color: #7B1E3A !important; transform: none;
}
.stTabs [role="tab"][aria-selected="true"] p { color: #FFF6E5 !important; }
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] { display: none !important; }
.stTabs [role="tabpanel"] {
  background: #FFFDF8; border: 1px solid #EBC99A; border-top: none;
  border-radius: 0 0 14px 14px; padding: 16px 14px 10px !important;
  box-shadow: 0 6px 16px rgba(123,30,58,0.06);
}
/* Tabs inside a tab (e.g. dasha periods) stay lighter */
.stTabs .stTabs [role="tablist"] { border-bottom: 2px solid #C2410C !important; }
.stTabs .stTabs [role="tab"] { padding: 3px 8px !important; }
.stTabs .stTabs [role="tab"][aria-selected="true"] { background: #C2410C !important; border-color: #C2410C !important; }

/* Save button: quiet outline */
.stDownloadButton > button, .stDownloadButton > button:hover {
  background: #FFF8EE; color: #7B1E3A; border: 1px solid #EBC99A; box-shadow: none;
}
.stDownloadButton > button:hover { background: #FCE9CF; }

/* Popover button for opening a saved kundli: plain outline, not a big gradient */
[data-testid="stPopover"] button {
  background: #FFF8EE; color: #7B1E3A; border: 1px solid #EBC99A; border-radius: 999px; font-weight: 600;
}

/* Metric cards */
[data-testid="stMetric"] {
  background: linear-gradient(160deg, #FFFDF8 0%, #FCE9CF 100%);
  border: 1px solid #EBC99A; border-left: 5px solid #D4A017; border-radius: 14px;
  padding: 10px 14px; box-shadow: 0 4px 12px rgba(123,30,58,0.07);
}
[data-testid="stMetricLabel"] { color: #7B1E3A; font-weight: 700; }

/* Expanders */
[data-testid="stExpander"] details {
  border: 1px solid #EBC99A; border-radius: 12px; background: #FFFBF4;
}
[data-testid="stExpander"] summary { color: #7B1E3A; font-weight: 600; }

/* Headings */
h2, h3 { color: #7B1E3A !important; }
hr { border-color: #EBC99A !important; }
</style>
"""

HERO_HTML = (
    '<div class="fva-hero"><div class="om">ॐ</div>'
    "<h1>Family Vedic Astrology</h1>"
    "<p>South Indian Kundli · Parashari · Sidereal Lahiri · Shodashavarga · Dasha · Ashtakavarga · Shadbala</p>"
    "</div>"
)


def hero_html(title: str, subtitle: str) -> str:
    return (
        '<div class="fva-hero"><div class="om">ॐ</div>'
        f"<h1>{title}</h1><p>{subtitle}</p></div>"
    )
