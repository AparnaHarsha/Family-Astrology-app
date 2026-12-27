"""PDF kundli: a one-page summary or the full report, built in memory (nothing is stored).

English uses the standard PDF fonts; Kannada uses the bundled Noto Sans Kannada font with text shaping,
so that joined letters come out right. Charts are drawn directly as South Indian grids.
"""

from __future__ import annotations

import datetime
import re
from pathlib import Path

from fpdf import FPDF

from .constants import GRAHA_SHORT, RASIS, SOUTH_INDIAN_GRID
from .i18n import graha_label, rasi_label, t
from .i18n_render import month_label
from .jyotirlinga import suggestions, temple_for
from .lagnas import pdf_rows as lagna_rows
from .pdf_kannada import to_kannada
from .remedies import headers as remedy_headers, ishta_devata

INK = (59, 42, 26)
ACCENT = (194, 65, 12)
SOFT = (248, 233, 210)
GRID = (150, 120, 90)
PDF_LANGS = ("en", "kn")
FONT_DIR = Path(__file__).parent.parent / "static"  # also served to the browser, see app_style.py
_FIX = {"★": "*", "☆": "-", "′": "'", "″": '"', "—": "-", "–": "-", "→": "->", "’": "'", "“": '"', "”": '"', "•": "-", "↑": "^", "↓": "v", "›": ">"}


class Raw(str):
    """Text that must be printed as typed (a person's name, a place), never translated."""


def _tidy(x) -> str:
    """Replace symbols the fonts do not have, and drop emoji."""
    text = str(x)
    for a, b in _FIX.items():
        text = text.replace(a, b)
    return re.sub("[\u2190-\u2BFF\U0001F000-\U0001FFFF\uFE0F]", "", text)


def clean(x) -> str:
    return _tidy(x).encode("latin-1", "replace").decode("latin-1")


def age_text_en(born: datetime.date, today: datetime.date) -> str:
    if born > today:
        return "-"
    y, m, d = today.year - born.year, today.month - born.month, today.day - born.day
    if d < 0:
        m -= 1
        d += 30
    if m < 0:
        y, m = y - 1, m + 12
    return f"{y} years {m} months {d} days"


class _Pdf(FPDF):
    def __init__(self, lang: str = "en"):
        super().__init__(orientation="P", unit="mm", format="A4")
        self.lang = lang if lang in PDF_LANGS else "en"
        self.family = "Helvetica"
        self.leading = 0.47  # line height in mm per point of font size
        self._chars = None
        if self.lang == "kn":
            self.family = "NotoKannada"
            self.leading = 0.54  # room for the letters written below the line
            self.add_font(self.family, "", str(FONT_DIR / "NotoSansKannada-Regular.ttf"))
            self.add_font(self.family, "B", str(FONT_DIR / "NotoSansKannada-Bold.ttf"))
            # The script is fixed: a cell that starts with a Latin letter must still join its Kannada letters
            self.set_text_shaping(True, script="knda", language="kan")
            self.set_font(self.family, "", 8)
            self._chars = set(self.current_font.cmap)

    def font(self, style: str, size: float) -> None:
        if self.lang != "en":
            style = style.replace("I", "")  # the Kannada font has no italic
        self.set_font(self.family, style, size)

    def txt(self, x) -> str:
        """Text ready to print: translated to the PDF's language, with only characters its font has."""
        if self.lang == "en":
            return clean(x)
        text = _tidy(x if isinstance(x, Raw) else to_kannada(str(x)))
        return "".join(c if ord(c) in self._chars else "?" for c in text).strip()

    def date(self, d) -> str:
        if self.lang == "en":
            return f"{d:%d %b %Y}"
        from .prediction import month_name

        return f"{d.day:02d} {month_name(d.month, self.lang)} {d.year}"

    def footer(self):
        self.set_y(-10)
        self.font("I", 7)
        self.set_text_color(*GRID)
        self.cell(0, 5, self.txt("Family Vedic Astrology - Lahiri sidereal, Parashari method"), align="C")


def _wrap(pdf: _Pdf, text: str, width: float) -> list:
    """Split printable text into lines that fit the width (a single long word stays whole)."""
    avail = width - 1.8
    if pdf.get_string_width(text) <= avail:
        return [text]
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}" if line else word
        if line and pdf.get_string_width(trial) > avail:
            lines.append(line)
            line = word
        else:
            line = trial
    return lines + [line] if line else lines or [""]


def _line(pdf: _Pdf, x: float, y: float, w: float, h: float, text: str, align: str = "L") -> None:
    """One line of printable text; a word wider than the space is made smaller, never cut."""
    size = pdf.font_size_pt
    width = pdf.get_string_width(text)
    if width > w - 1.8:
        pdf.set_font_size(max(3.5, size * (w - 2) / width))
    pdf.set_xy(x, y)
    pdf.cell(w, h, text, align=align)
    pdf.set_font_size(size)


def _row(pdf: _Pdf, x: float, y: float, cells: list, widths: list, fills: list, styles: list, size: float,
         pad: float = 1.4) -> float:
    """Draw one row whose cells wrap; returns its height."""
    step = size * pdf.leading
    height = step * max(len(c) for c in cells) + pad
    for lines, w, fill, style in zip(cells, widths, fills, styles):
        if fill:
            pdf.set_fill_color(*fill)
            pdf.rect(x, y, w, height, style="F")
        pdf.font(style, size)
        for i, text in enumerate(lines):
            _line(pdf, x, y + pad / 2 + i * step, w, step, text)
        x += w
    return height


def _heading(pdf: _Pdf, text: str) -> None:
    if pdf.get_y() > 258:
        pdf.add_page()
    pdf.ln(2)
    pdf.font("B", 11)
    pdf.set_text_color(*ACCENT)
    _line(pdf, pdf.l_margin, pdf.get_y(), pdf.w - pdf.l_margin - pdf.r_margin, 6, pdf.txt(text))
    pdf.ln(6)
    pdf.set_draw_color(*ACCENT)
    pdf.line(pdf.l_margin, pdf.get_y(), pdf.w - pdf.r_margin, pdf.get_y())
    pdf.ln(1.5)
    pdf.set_text_color(*INK)


def _paragraph(pdf: _Pdf, text: str, style: str = "", size: float = 9) -> None:
    pdf.font(style, size)
    width = pdf.w - pdf.l_margin - pdf.r_margin
    lines = _wrap(pdf, pdf.txt(text), width)
    if pdf.get_y() + size * pdf.leading * len(lines) + 1.4 > 286:
        pdf.add_page()
    y = pdf.get_y()
    y += _row(pdf, pdf.l_margin, y, [lines], [width], [None], [style], size)
    pdf.set_xy(pdf.l_margin, y)


def _key_values(pdf: _Pdf, items: dict, cols: int = 2, size: float = 8.5) -> None:
    rows = list(items.items())
    per = (len(rows) + cols - 1) // cols
    col_w = (pdf.w - pdf.l_margin - pdf.r_margin) / cols
    widths = [col_w * 0.38, col_w * 0.62 - 2]
    top = bottom = pdf.get_y()
    for c in range(cols):
        y = top
        for k, v in rows[c * per:(c + 1) * per]:
            pdf.font("B", size)
            key = _wrap(pdf, pdf.txt(k), widths[0])
            pdf.font("", size)
            value = _wrap(pdf, pdf.txt(v), widths[1])
            y += _row(pdf, pdf.l_margin + c * col_w, y, [key, value], widths, [SOFT, None], ["B", ""], size) + 0.4
        bottom = max(bottom, y)
    pdf.set_xy(pdf.l_margin, bottom + 1)


def _table(pdf: _Pdf, header: list, rows: list, widths: list, size: float = 8) -> None:
    n = len(widths)

    def head():
        y = pdf.get_y()
        pdf.font("B", size)
        cells = [_wrap(pdf, pdf.txt(h), w) for h, w in zip(header, widths)]
        pdf.set_text_color(255, 255, 255)
        y += _row(pdf, pdf.l_margin, y, cells, widths, [ACCENT] * n, ["B"] * n, size)
        pdf.set_text_color(*INK)
        pdf.set_xy(pdf.l_margin, y)

    head()
    for i, row in enumerate(rows):
        pdf.font("", size)
        cells = [_wrap(pdf, pdf.txt(v), w) for v, w in zip(row, widths)]
        if pdf.get_y() + size * pdf.leading * max(len(c) for c in cells) + 1.4 > 283:
            pdf.add_page()
            head()
        y = pdf.get_y()
        fill = SOFT if i % 2 == 0 else (255, 255, 255)
        y += _row(pdf, pdf.l_margin, y, cells, widths, [fill] * n, [""] * n, size)
        pdf.set_xy(pdf.l_margin, y)


def _south_chart(pdf: _Pdf, x: float, y: float, size: float, title: str, lagna_rasi: str, placements: dict) -> None:
    pdf.font("B", 9.5)
    pdf.set_text_color(*ACCENT)
    _line(pdf, x, y, size, 5, pdf.txt(title), align="C")
    y += 6
    cell = size / 4
    pdf.set_draw_color(*GRID)
    pdf.set_line_width(0.3)
    for r, row in enumerate(SOUTH_INDIAN_GRID):
        for c, item in enumerate(row):
            if item is None:
                continue
            sign = item[2]
            cx, cy = x + c * cell, y + r * cell
            if sign == lagna_rasi:
                pdf.set_fill_color(*SOFT)
                pdf.rect(cx, cy, cell, cell, style="DF")
                pdf.line(cx, cy, cx + 5, cy)
                pdf.line(cx, cy, cx, cy + 5)
            else:
                pdf.rect(cx, cy, cell, cell)
            pdf.font("", 5.5)
            pdf.set_text_color(*GRID)
            _line(pdf, cx + 0.3, cy + 0.5, cell - 1, 2.6, sign[:3] if pdf.lang == "en" else rasi_label(sign, RASIS, pdf.lang))
            names = []
            if sign == lagna_rasi:
                names.append("Asc" if pdf.lang == "en" else graha_label("Lag", pdf.lang))
            for label, retro in placements.get(sign, []):
                if label.startswith("Lagna"):
                    continue
                short = graha_label(GRAHA_SHORT.get(label, label[:2]), pdf.lang)
                names.append(short + (("(R)" if pdf.lang == "en" else "(ವ)") if retro else ""))
            lines = [" ".join(names[i:i + 2]) for i in range(0, len(names), 2)]
            pdf.font("B", 7.5)
            pdf.set_text_color(*INK)
            for i, ln in enumerate(lines[:5]):
                _line(pdf, cx, cy + 3.6 + i * 3.8, cell, 3.6, ln, align="C")
    pdf.set_text_color(*INK)
    pdf.set_xy(pdf.l_margin, y + size + 1)


def _sorted_placements(placements: dict, lons: dict, division: int) -> dict:
    seg = 30.0 / division
    return {
        sign: sorted(items, key=lambda it: (lons.get(it[0], 0.0) % seg) / seg * 30.0)
        for sign, items in placements.items()
    }


def _df_table(pdf: _Pdf, df) -> None:
    """Any DataFrame as a table; very wide ones are split into column groups that repeat the first column."""
    import pandas as pd

    if not isinstance(df.index, pd.RangeIndex):
        df = df.reset_index()
    df = df.fillna("")
    cols = [pdf.txt(c) for c in df.columns]
    data = [[pdf.txt(v) for v in row] for row in df.astype(str).values.tolist()]
    usable = pdf.w - pdf.l_margin - pdf.r_margin
    groups = [list(range(len(cols)))] if len(cols) <= 13 else [
        [0] + list(range(i, min(i + 10, len(cols)))) for i in range(1, len(cols), 10)
    ]
    for g in groups:
        sub_cols = [cols[i] for i in g]
        size = 8 if len(g) <= 6 else 7 if len(g) <= 9 else 6 if len(g) <= 12 else 5.2
        lens = [max([len(sub_cols[j])] + [len(r[i]) for r in data] + [3]) for j, i in enumerate(g)]
        floor = 9 if pdf.lang == "kn" and len(g) <= 9 else 4  # room for one-word Kannada headers
        lens = [4 if n <= 3 else min(max(n, floor), 40) for n in lens]
        widths = [usable * n / sum(lens) for n in lens]
        _table(pdf, sub_cols, [[r[i] for i in g] for r in data], widths, size=size)
        pdf.ln(2)


def shani_title(kind: str, lang: str) -> str:
    if lang == "en":
        return f"Shani periods - {kind}"
    return f"{t('sh_tab', lang)} - {t('sh_' + kind, lang)}"


def complete_sections(chart: dict, lat: float, lon: float, birth_date: datetime.date,
                      ayanamsa_mode: int | None = None, node_mode: int | None = None,
                      today: datetime.date | None = None, lang: str = "en") -> list:
    """(title, DataFrame) for every analysis tab that is a table, for the complete PDF."""
    import pandas as pd

    from . import ashtakavarga as av_mod, ghatak, jaimini, kakshya_pinda, kp, shadbala
    from .friendship import friendship_tables
    from .shashtiamsha import devate_table

    grahas = chart["grahas"]
    lagna_rasi = chart["lagna"]["rasi"]
    sections = [
        ("Bhava Madhya and Chalit table (Sripati)", chart["bhava_table"]),
        ("Bhava Madhya aspects", chart["bhava_aspects"]),
        ("Divisional charts (Vargas) - positions", chart["varga_table"]),
        ("Shashtiamsha (D-60) deities", devate_table(chart, lang)),
    ]
    av = av_mod.compute_ashtakavarga(grahas, lagna_rasi)
    sections += [
        (f"Sarvashtakavarga by house (total {sum(av['sav'])})", av_mod.sav_by_house_table(av)),
        ("Bhinnashtakavarga - points of each planet in every sign", av_mod.bav_table(av)),
    ]
    sp = kakshya_pinda.shodhya_pinda(av)
    sections += [
        ("Shodhya Pinda", kakshya_pinda.pinda_table(sp)),
        ("After Trikona Shodhana", kakshya_pinda.reduced_table(sp, "trikona")),
        ("After Ekadhipatya Shodhana (final)", kakshya_pinda.reduced_table(sp, "reduced")),
    ]
    sb = shadbala.compute_shadbala(chart, lat, lon)
    sections += [
        ("Shadbala - six-fold strength (virupas)", shadbala.summary_table(sb)),
        ("Shadbala - Ishta and Kashta phala", shadbala.ishta_kashta_table(sb)),
    ]
    jk = jaimini.compute_karakamsha(grahas, chart["d1_placements"], chart["d9_placements"])
    sections.append((f"Jaimini Chara Karakas (Atmakaraka {jk['atmakaraka']}, Karakamsha {jk['karakamsha_rasi']})",
                     jaimini.karaka_table(grahas, jk["karakas"])))
    ft = friendship_tables(grahas)
    sections += [
        ("Panchadha Maitri - five-fold friendship", ft["combined"]),
        ("Naisargika - natural friendship", ft["natural"]),
        ("Tatkalika - temporal friendship", ft["temporal"]),
    ]
    sections.append(("KP - sign, star and sub lords",
                     kp.kp_table(chart["lagna"]["lon"], grahas, chart.get("outer_planets"))))
    moon_rasi = grahas["Chandra (Moon)"]["rasi"]
    ghatak_df = ghatak.ghatak_table(moon_rasi)
    ghatak_df.loc[0, "Value"] = month_label(ghatak_df.loc[0, "Value"], lang)  # "Magha" is also a nakshatra
    sections += [
        ("Ghatak - inauspicious points for the Moon sign", ghatak_df),
        ("Favourable points", ghatak.favourable_table(moon_rasi, lagna_rasi)),
        ("Numerology", ghatak.numerology_table(birth_date)),
    ]
    if ayanamsa_mode is not None and node_mode is not None:
        from . import prediction, shani, transit

        today = today or datetime.date.today()
        pctx = prediction.build_context(chart, ayanamsa_mode, node_mode)
        months = [prediction.month_name(m, lang) for m in range(1, 13)]
        y_res = prediction.predict_year(pctx, today.year)
        sections.append((f"Predictions - month by month, {today.year}",
                         pd.DataFrame(prediction.summary_rows(y_res["months"], months, lang, 3))))
        f_res = prediction.predict_years(pctx, today.year, today.month)
        labels = [prediction.period_label(r, lang) for r in f_res["years"]]
        sections.append(("Predictions - year by year (next five years)",
                         pd.DataFrame(prediction.summary_rows(f_res["years"], labels, lang, 2))))
        sh = shani.shani_periods(chart, ayanamsa_mode)
        for kind, _ in shani.KINDS:
            rows = shani.period_rows(kind, sh[kind], today, lang)
            if rows:
                sections.append((shani_title(kind, lang), pd.DataFrame(rows)))
        when = datetime.datetime.now(datetime.timezone.utc)
        tr = transit.calculate_transits(when, lagna_rasi, moon_rasi, ayanamsa_mode, node_mode)
        sections.append((f"Transit (Gochar) positions today - Saturn: {tr['saturn_status']}", tr["table"]))
        sections.append(("Kakshya - planets in transit today", kakshya_pinda.kakshya_table(av, tr["lons"])))
    return sections


def build_pdf(kind: str, name: str, details: dict, chart: dict, mangal_summary: str, mangal_items: dict,
              periods: list, extras: list | None = None, today: datetime.date | None = None,
              lang: str = "en", remedies: list | None = None) -> bytes:
    """kind: "summary" (one page), "full", or "complete" (full plus every table in `extras`). lang: "en" or "kn".
    remedies: rows from remedies.remedy_rows (an empty list prints that none is needed)."""
    today = today or datetime.date.today()
    pdf = _Pdf(lang)
    pdf.set_auto_page_break(auto=False)
    pdf.set_margins(12, 12, 12)
    pdf.add_page()

    pdf.set_fill_color(*ACCENT)
    pdf.set_text_color(255, 255, 255)
    pdf.font("B", 15)
    y = pdf.get_y()
    width = pdf.w - pdf.l_margin - pdf.r_margin
    pdf.rect(pdf.l_margin, y, width, 10, style="F")
    _line(pdf, pdf.l_margin, y, width, 10, pdf.txt("Vedic Kundli") + " - " + pdf.txt(Raw(name)), align="C")
    pdf.ln(10)
    pdf.set_text_color(*INK)
    pdf.font("I", 8)
    pdf.cell(0, 5, f"{pdf.txt('Generated on')} {pdf.date(today)}", align="C", new_x="LMARGIN", new_y="NEXT")

    _heading(pdf, "Birth Details")
    _key_values(pdf, details)

    lagna = chart["lagna"]
    lons = {"Lagna (Ascendant)": lagna["lon"], **{k: g["lon"] for k, g in chart["grahas"].items()}}
    d1 = {r: list(v) for r, v in chart["d1_placements"].items()}
    d9 = {r: list(v) for r, v in chart["d9_placements"].items()}
    d1 = _sorted_placements(d1, lons, 1)
    d9 = _sorted_placements(d9, lons, 9)

    _heading(pdf, "Rashi (D-1) and Navamsha (D-9) charts")
    size = (pdf.w - pdf.l_margin - pdf.r_margin - 8) / 2
    y0 = pdf.get_y()
    _south_chart(pdf, pdf.l_margin, y0, size, "Rashi Kundli (D-1)", lagna["rasi"], d1)
    _south_chart(pdf, pdf.l_margin + size + 8, y0, size, "Navamsha (D-9)", lagna["d9_rasi"], d9)

    _heading(pdf, "Janma Panchang (at birth)")
    _key_values(pdf, {k: v for k, v in chart["panchang"].items()})

    _heading(pdf, t("jl_title", pdf.lang))
    temples = suggestions(chart["grahas"]["Chandra (Moon)"]["rasi"], lagna["rasi"])
    _key_values(pdf, {t("id_label", pdf.lang): Raw(" - ".join(ishta_devata(chart["grahas"], pdf.lang)))}, cols=1)
    _key_values(pdf, {t(key, pdf.lang): Raw(" - ".join(temple_for(rasi, pdf.lang))) for key, rasi in temples})
    _paragraph(pdf, t("jl_note", pdf.lang), "I", 7)

    if kind == "summary":
        now_md = next((p for p in periods if p["start"].replace(tzinfo=None) <= datetime.datetime.now() < p["end"].replace(tzinfo=None)), None)
        if now_md:
            _heading(pdf, "Current Mahadasha")
            _paragraph(pdf, f"{now_md['lord']}: {pdf.date(now_md['start'])} - {pdf.date(now_md['end'])}")
        return bytes(pdf.output())

    # ---- full report ----
    pdf.add_page()
    _heading(pdf, "Planets")
    rows = []
    for _, r in chart["table"].iterrows():
        rows.append([str(r.get("Graha", "")).split("(")[0].strip(), str(r.get("Rashi (D-1)", "")),
                     str(r.get("Degree", "")), str(r.get("Nakshatra", "")), str(r.get("Pada", "")),
                     str(r.get("House", "")), str(r.get("Navamsha (D-9)", ""))])
    _table(pdf, ["Graha", "Rashi", "Degree", "Nakshatra", "Pada", "House", "Navamsha"], rows,
           [24, 40, 28, 38, 12, 14, 30])

    sl = chart["special_lagnas"]["table"]
    _heading(pdf, "Sri Lagna, Indu Lagna and Hora Lagna")
    _table(pdf, ["Lagna", "Sign", "Degree", "House"],
           [[r["Lagna"], r["Sign"], r["Degree"], str(r["House from Lagna"])] for _, r in sl.iterrows()],
           [40, 40, 40, 30])
    pdf.ln(1)
    for _, r in sl.iterrows():
        _paragraph(pdf, f"{pdf.txt(r['Lagna'])}: {pdf.txt(r['How'])}", "I", 7.5)

    _heading(pdf, t("lg_special", pdf.lang) + " - " + t("lg_arudha", pdf.lang))
    _table(pdf, [Raw("Lagna") if pdf.lang == "en" else "Lagna", "Sign", "Degree", "House", t("lg_shows", pdf.lang)],
           [[Raw(name), sign, degree, house, Raw(shows)] for name, sign, degree, house, shows in lagna_rows(chart, pdf.lang)],
           [38, 26, 22, 14, 86])
    pdf.ln(1)
    _paragraph(pdf, Raw(t("lg_note", pdf.lang)), "I", 7)

    _heading(pdf, "Mangal (Kuja) Dosha")
    _paragraph(pdf, mangal_summary, "B", 9)
    _key_values(pdf, mangal_items, cols=1)

    _heading(pdf, "Vimshottari Mahadasha")
    _table(pdf, ["Mahadasha", "From", "To", "Years"],
           [[p["lord"], pdf.date(p["start"]), pdf.date(p["end"]), f"{p['years']:.2f}"] for p in periods[:10]],
           [50, 40, 40, 30])

    _heading(pdf, "Yogas")
    yogas = chart.get("yogas") or []
    if yogas:
        _table(pdf, ["Yoga", "Planets", "Details"],
               [[y.get("Yoga", ""), y.get("Planets", ""), y.get("Details", "")] for y in yogas], [45, 45, 96], size=7.5)
    else:
        _paragraph(pdf, "None of the checked yogas are present in this chart.")

    if remedies is not None:
        _heading(pdf, t("rm_title", pdf.lang))
        if remedies:
            _table(pdf, remedy_headers(pdf.lang), [[Raw(v) for v in row] for row in remedies], [32, 34, 44, 42, 34])
        else:
            _paragraph(pdf, t("rm_none", pdf.lang))
        pdf.ln(1)
        _paragraph(pdf, t("rm_note", pdf.lang), "I", 7.5)

    if kind == "complete":
        for title, df in extras or []:
            _heading(pdf, title)
            _df_table(pdf, df)

    return bytes(pdf.output())
