"""App-wide look: temple palette of deep maroon, saffron, gold and ivory."""

APP_CSS = """
<style>
/* The same clear Kannada letters on every device: Windows draws the vowel sign in words like ಭೃಗು too small.
   Only Kannada letters use this font. */
@font-face { font-family: FvaKannada; font-weight: 400; font-display: swap;
  src: url("app/static/NotoSansKannada-Regular.ttf") format("truetype"); unicode-range: U+0C80-0CFF, U+200C-200D; }
@font-face { font-family: FvaKannada; font-weight: 600 700; font-display: swap;
  src: url("app/static/NotoSansKannada-Bold.ttf") format("truetype"); unicode-range: U+0C80-0CFF, U+200C-200D; }
.stApp, .stApp [data-testid="stMarkdownContainer"], .stApp [data-testid="stMarkdownContainer"] :is(h1, h2, h3, h4),
.stApp [data-testid="stCaptionContainer"], .stApp button, .stApp input, .stApp label, .stApp summary,
.stApp [data-baseweb="select"], [data-baseweb="popover"], [data-baseweb="popover"] li {
  font-family: FvaKannada, "Source Sans", "Source Sans Pro", sans-serif;
}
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

/* Swipe hint: any device with a touch screen (phones, iPads, tablets, touch laptops) */
.fva-swipe-hint { display: none; }
@media (any-pointer: coarse) {
  .fva-swipe-hint { display: block; text-align: center; font-size: 0.8rem; color: #8c6d46; margin: 2px 0 4px; }
}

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


# Touch swipe between the main topics (Kundli charts -> Predictions -> Birth details ...).
# Runs inside a zero-height component frame and listens on the app page itself. A swipe that
# starts on a table or chart that scrolls sideways scrolls that instead; inputs are left alone.
SWIPE_JS = """
<script>
(function () {
  var win = window.parent, doc = win.document;
  if (win.__fvaSwipe) return;
  win.__fvaSwipe = true;

  var css = doc.createElement('style');
  css.textContent =
    '@keyframes fvaInL{from{opacity:.2;transform:translateX(40px)}to{opacity:1;transform:none}}' +
    '@keyframes fvaInR{from{opacity:.2;transform:translateX(-40px)}to{opacity:1;transform:none}}' +
    '.fva-in-left{animation:fvaInL .28s ease-out}.fva-in-right{animation:fvaInR .28s ease-out}';
  doc.head.appendChild(css);

  var sx = 0, sy = 0, st = 0, target = null;

  function scrollsSideways(el) {
    for (; el && el !== doc.body; el = el.parentElement) {
      var ox = win.getComputedStyle(el).overflowX;
      if ((ox === 'auto' || ox === 'scroll') && el.scrollWidth > el.clientWidth + 4) return true;
      var tag = el.tagName;
      if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT' || el.getAttribute('role') === 'slider' ||
          el.getAttribute('role') === 'listbox') return true;
    }
    return false;
  }

  function outerTabs(el) {
    // The top-level tab bar: the outermost .stTabs that holds the touched element
    var found = null;
    for (; el && el !== doc.body; el = el.parentElement) {
      if (el.classList && el.classList.contains('stTabs')) found = el;
    }
    return found;
  }

  // Phones, iPads, tablets and touch-screen laptops all send touch events; a few laptop
  // browsers send only pointer events (finger or pen), so those are handled too.
  var lastX = 0, lastY = 0, gotTouch = false;

  function begin(x, y, el) {
    sx = lastX = x; sy = lastY = y; st = Date.now(); target = el;
  }

  doc.addEventListener('touchstart', function (e) {
    gotTouch = true;
    if (e.touches.length !== 1) { target = null; return; }
    begin(e.touches[0].clientX, e.touches[0].clientY, e.target);
  }, {passive: true});

  doc.addEventListener('touchend', function (e) {
    var t = e.changedTouches[0];
    finish(t.clientX, t.clientY);
  }, {passive: true});

  function isFinger(e) { return e.pointerType === 'touch' || e.pointerType === 'pen'; }
  doc.addEventListener('pointerdown', function (e) {
    if (gotTouch || !isFinger(e) || !e.isPrimary) return;
    begin(e.clientX, e.clientY, e.target);
  }, {passive: true});
  doc.addEventListener('pointermove', function (e) {
    if (gotTouch || !isFinger(e) || !target) return;
    lastX = e.clientX; lastY = e.clientY;
  }, {passive: true});
  doc.addEventListener('pointerup', function (e) {
    if (gotTouch || !isFinger(e)) return;
    finish(e.clientX, e.clientY);
  }, {passive: true});
  doc.addEventListener('pointercancel', function (e) {
    if (gotTouch || !isFinger(e)) return;
    finish(lastX, lastY);
  }, {passive: true});

  function finish(x, y) {
    if (!target) return;
    var dx = x - sx, dy = y - sy, el = target;
    target = null;
    if (Date.now() - st > 800 || Math.abs(dx) < 70 || Math.abs(dx) < 1.8 * Math.abs(dy)) return;
    if (scrollsSideways(el)) return;
    var box = outerTabs(el);
    if (!box) return;
    var dir = dx < 0 ? 1 : -1;
    // In Predictions, a swipe first moves through Monthly, Yearly, 5 Years and Shani periods;
    // past the last (or before the first) of those it moves to the next (or previous) topic.
    var outerSel = tabsOf(box)[selectedIndex(box)];
    if (outerSel && outerSel.textContent.indexOf('\\uD83D\\uDD2E') >= 0) {
      var inner = visibleInnerTabs(box);
      if (inner && move(inner, dir)) return;
    }
    move(box, dir);
  }

  function tabsOf(b) {
    return Array.prototype.slice.call(b.querySelector('[role="tablist"]').querySelectorAll('[role="tab"]'));
  }
  function selectedIndex(b) {
    return tabsOf(b).findIndex(function (t) { return t.getAttribute('aria-selected') === 'true'; });
  }
  function nearestTabs(el) {
    for (el = el.parentElement; el && el !== doc.body; el = el.parentElement) {
      if (el.classList && el.classList.contains('stTabs')) return el;
    }
    return null;
  }
  function visibleInnerTabs(b) {
    var all = b.querySelectorAll('.stTabs');
    for (var i = 0; i < all.length; i++) if (all[i].offsetParent !== null) return all[i];
    return null;
  }

  function move(b, dir) {
    var tabs = tabsOf(b), cur = selectedIndex(b), next = cur + dir;
    if (cur < 0 || next < 0 || next >= tabs.length) return false;
    tabs[next].click();
    tabs[next].scrollIntoView({block: 'nearest', inline: 'center'});
    setTimeout(function () {
      var panels = b.querySelectorAll('[role="tabpanel"]');
      for (var i = 0; i < panels.length; i++) {
        var p = panels[i];
        if (nearestTabs(p) === b && !p.hidden && p.offsetParent !== null) {
          p.classList.remove('fva-in-left', 'fva-in-right');
          void p.offsetWidth;
          p.classList.add(dir > 0 ? 'fva-in-left' : 'fva-in-right');
          break;
        }
      }
      var bar = b.querySelector('[role="tablist"]');
      if (bar.getBoundingClientRect().top < 0) bar.scrollIntoView({behavior: 'smooth', block: 'start'});
    }, 60);
    return true;
  }
})();
</script>
"""
