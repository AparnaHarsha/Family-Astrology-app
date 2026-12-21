"""PDF kundli: a one-page summary or the full report, built in memory (nothing is stored).

English only, in the standard PDF fonts. Charts are drawn directly as South Indian grids.
"""

from __future__ import annotations

import datetime
import re

from fpdf import FPDF

from .constants import GRAHA_SHORT, RASIS, SOUTH_INDIAN_GRID

INK = (59, 42, 26)
ACCENT = (194, 65, 12)
SOFT = (248, 233, 210)
GRID = (150, 120, 90)
_FIX = {"★": "*", "☆": "-", "′": "'", "″": '"', "—": "-", "–": "-", "→": "->", "’": "'", "“": '"', "”": '"', "•": "-", "↑": "^", "↓": "v"}


def clean(x) -> str:
    text = str(x)
    for a, b in _FIX.items():
        text = text.replace(a, b)
    text = re.sub("[\u2190-\u2BFF\U0001F000-\U0001FFFF\uFE0F]", "", text)
    return text.encode("latin-1", "replace").decode("latin-1")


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
    def footer(self):
        self.set_y(-10)
        self.set_font("Helvetica", "I", 7)
        self.set_text_color(*GRID)
        self.cell(0, 5, "Family Vedic Astrology - Lahiri sidereal, Parashari method", align="C")


def _fit(pdf: FPDF, text: str, width: float) -> str:
    text = clean(text)
    while text and pdf.get_string_width(text) > width - 1.6:
        text = text[:-1]
    return text


def _heading(pdf: FPDF, text: str) -> None:
    if pdf.get_y() > 262:
        pdf.add_page()
    pdf.ln(2)
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(*ACCENT)
    pdf.cell(0, 6, clean(text), new_x="LMARGIN", new_y="NEXT")
    pdf.set_draw_color(*ACCENT)
    pdf.line(pdf.l_margin, pdf.get_y(), pdf.w - pdf.r_margin, pdf.get_y())
    pdf.ln(1.5)
    pdf.set_text_color(*INK)


def _key_values(pdf: FPDF, items: dict, cols: int = 2, size: float = 8.5) -> None:
    rows = list(items.items())
    per = (len(rows) + cols - 1) // cols
    col_w = (pdf.w - pdf.l_margin - pdf.r_margin) / cols
    key_w = col_w * 0.38
    top = pdf.get_y()
    bottom = top
    for c in range(cols):
        pdf.set_xy(pdf.l_margin + c * col_w, top)
        for k, v in rows[c * per:(c + 1) * per]:
            x = pdf.get_x()
            pdf.set_font("Helvetica", "B", size)
            pdf.set_fill_color(*SOFT)
            pdf.cell(key_w, 5.2, _fit(pdf, k, key_w), fill=True)
            pdf.set_font("Helvetica", "", size)
            pdf.cell(col_w - key_w - 2, 5.2, _fit(pdf, v, col_w - key_w - 2))
            pdf.set_xy(x, pdf.get_y() + 5.6)
        bottom = max(bottom, pdf.get_y())
    pdf.set_xy(pdf.l_margin, bottom + 1)


def _table(pdf: FPDF, header: list, rows: list, widths: list, size: float = 8) -> None:
    def head():
        pdf.set_font("Helvetica", "B", size)
        pdf.set_fill_color(*ACCENT)
        pdf.set_text_color(255, 255, 255)
        for h, w in zip(header, widths):
            pdf.cell(w, 5.5, _fit(pdf, h, w), fill=True)
        pdf.ln(5.5)
        pdf.set_text_color(*INK)

    head()
    for i, row in enumerate(rows):
        if pdf.get_y() > 275:
            pdf.add_page()
            head()
        pdf.set_font("Helvetica", "", size)
        pdf.set_fill_color(*(SOFT if i % 2 == 0 else (255, 255, 255)))
        for v, w in zip(row, widths):
            pdf.cell(w, 5.2, _fit(pdf, v, w), fill=True)
        pdf.ln(5.2)


def _south_chart(pdf: FPDF, x: float, y: float, size: float, title: str, lagna_rasi: str, placements: dict) -> None:
    pdf.set_xy(x, y)
    pdf.set_font("Helvetica", "B", 9.5)
    pdf.set_text_color(*ACCENT)
    pdf.cell(size, 5, clean(title), align="C")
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
            pdf.set_font("Helvetica", "", 5.5)
            pdf.set_text_color(*GRID)
            pdf.set_xy(cx + 0.8, cy + 0.5)
            pdf.cell(cell - 1.6, 2.6, sign[:3])
            names = []
            if sign == lagna_rasi:
                names.append("Asc")
            for label, retro in placements.get(sign, []):
                if label.startswith("Lagna"):
                    continue
                names.append(GRAHA_SHORT.get(label, label[:2]) + ("(R)" if retro else ""))
            lines = [" ".join(names[i:i + 2]) for i in range(0, len(names), 2)]
            pdf.set_font("Helvetica", "B", 7.5)
            pdf.set_text_color(*INK)
            top = cy + 3.6
            for ln in lines[:5]:
                pdf.set_xy(cx, top)
                pdf.cell(cell, 3.6, ln, align="C")
                top += 3.8
    pdf.set_text_color(*INK)
    pdf.set_xy(pdf.l_margin, y + size + 1)


def _sorted_placements(placements: dict, lons: dict, division: int) -> dict:
    seg = 30.0 / division
    return {
        sign: sorted(items, key=lambda it: (lons.get(it[0], 0.0) % seg) / seg * 30.0)
        for sign, items in placements.items()
    }




def _df_table(pdf: FPDF, df) -> None:
    """Any DataFrame as a table; very wide ones are split into column groups that repeat the first column."""
    import pandas as pd

    if not isinstance(df.index, pd.RangeIndex):
        df = df.reset_index()
    df = df.fillna("")
    cols = [str(c) for c in df.columns]
    data = [[clean(v) for v in row] for row in df.astype(str).values.tolist()]
    usable = pdf.w - pdf.l_margin - pdf.r_margin
    groups = [list(range(len(cols)))] if len(cols) <= 13 else [
        [0] + list(range(i, min(i + 10, len(cols)))) for i in range(1, len(cols), 10)
    ]
    for g in groups:
        sub_cols = [cols[i] for i in g]
        size = 8 if len(g) <= 6 else 7 if len(g) <= 9 else 6 if len(g) <= 12 else 5.2
        lens = [max([len(sub_cols[j])] + [len(r[i]) for r in data] + [3]) for j, i in enumerate(g)]
        lens = [min(max(n, 4), 40) for n in lens]
        widths = [usable * n / sum(lens) for n in lens]
        _table(pdf, sub_cols, [[r[i] for i in g] for r in data], widths, size=size)
        pdf.ln(2)


def complete_sections(chart: dict, lat: float, lon: float, birth_date: datetime.date,
                      ayanamsa_mode: int | None = None, node_mode: int | None = None,
                      today: datetime.date | None = None) -> list:
    """(title, DataFrame) for every analysis tab that is a table, for the complete PDF."""
    import pandas as pd

    from . import ashtakavarga as av_mod, ghatak, jaimini, kp, shadbala
    from .friendship import friendship_tables

    grahas = chart["grahas"]
    lagna_rasi = chart["lagna"]["rasi"]
    sections = [
        ("Bhava Madhya and Chalit table (Sripati)", chart["bhava_table"]),
        ("Bhava Madhya aspects", chart["bhava_aspects"]),
        ("Divisional charts (Vargas) - positions", chart["varga_table"]),
    ]
    av = av_mod.compute_ashtakavarga(grahas, lagna_rasi)
    sections += [
        (f"Sarvashtakavarga by house (total {sum(av['sav'])})", av_mod.sav_by_house_table(av)),
        ("Bhinnashtakavarga - points of each planet in every sign", av_mod.bav_table(av)),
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
    sections += [
        ("Ghatak - inauspicious points for the Moon sign", ghatak.ghatak_table(moon_rasi)),
        ("Favourable points", ghatak.favourable_table(moon_rasi, lagna_rasi)),
        ("Numerology", ghatak.numerology_table(birth_date)),
    ]
    if ayanamsa_mode is not None and node_mode is not None:
        from . import prediction, shani, transit

        today = today or datetime.date.today()
        pctx = prediction.build_context(chart, ayanamsa_mode, node_mode)
        months = [prediction.month_name(m) for m in range(1, 13)]
        y_res = prediction.predict_year(pctx, today.year)
        sections.append((f"Predictions - month by month, {today.year}",
                         pd.DataFrame(prediction.summary_rows(y_res["months"], months, "en", 3))))
        f_res = prediction.predict_years(pctx, today.year, today.month)
        labels = [prediction.period_label(r) for r in f_res["years"]]
        sections.append(("Predictions - year by year (next five years)",
                         pd.DataFrame(prediction.summary_rows(f_res["years"], labels, "en", 2))))
        sh = shani.shani_periods(chart, ayanamsa_mode)
        for kind, _ in shani.KINDS:
            rows = shani.period_rows(kind, sh[kind], today)
            if rows:
                sections.append((f"Shani periods - {kind}", pd.DataFrame(rows)))
        when = datetime.datetime.now(datetime.timezone.utc)
        tr = transit.calculate_transits(when, lagna_rasi, moon_rasi, ayanamsa_mode, node_mode)
        sections.append((f"Transit (Gochar) positions today - Saturn: {tr['saturn_status']}", tr["table"]))
    return sections
def build_pdf(kind: str, name: str, details: dict, chart: dict, mangal_summary: str, mangal_items: dict,
              periods: list, extras: list | None = None, today: datetime.date | None = None) -> bytes:
    """kind: "summary" (one page), "full", or "complete" (full plus every table in `extras`)."""
    today = today or datetime.date.today()
    pdf = _Pdf(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=False)
    pdf.set_margins(12, 12, 12)
    pdf.add_page()

    pdf.set_fill_color(*ACCENT)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 15)
    pdf.cell(0, 10, clean("Vedic Kundli - " + name), fill=True, align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(*INK)
    pdf.set_font("Helvetica", "I", 8)
    pdf.cell(0, 5, f"Generated on {today.strftime('%d %b %Y')}", align="C", new_x="LMARGIN", new_y="NEXT")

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

    if kind == "summary":
        now_md = next((p for p in periods if p["start"].replace(tzinfo=None) <= datetime.datetime.now() < p["end"].replace(tzinfo=None)), None)
        if now_md:
            _heading(pdf, "Current Mahadasha")
            pdf.set_font("Helvetica", "", 9)
            pdf.cell(0, 5, clean(f"{now_md['lord']}: {now_md['start']:%d %b %Y} to {now_md['end']:%d %b %Y}"),
                     new_x="LMARGIN", new_y="NEXT")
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
    _heading(pdf, "Sri Lagna and Indu Lagna")
    _table(pdf, ["Lagna", "Sign", "Degree", "House"],
           [[r["Lagna"], r["Sign"], r["Degree"], str(r["House from Lagna"])] for _, r in sl.iterrows()],
           [40, 40, 40, 30])
    pdf.set_font("Helvetica", "I", 7.5)
    for _, r in sl.iterrows():
        pdf.cell(0, 4.5, _fit(pdf, f"{r['Lagna']}: {r['How']}", 186), new_x="LMARGIN", new_y="NEXT")

    _heading(pdf, "Mangal (Kuja) Dosha")
    pdf.set_font("Helvetica", "B", 9)
    pdf.cell(0, 5, _fit(pdf, mangal_summary, 186), new_x="LMARGIN", new_y="NEXT")
    _key_values(pdf, mangal_items, cols=1)

    _heading(pdf, "Vimshottari Mahadasha")
    _table(pdf, ["Mahadasha", "From", "To", "Years"],
           [[p["lord"], f"{p['start']:%d %b %Y}", f"{p['end']:%d %b %Y}", f"{p['years']:.2f}"] for p in periods[:10]],
           [50, 40, 40, 30])

    _heading(pdf, "Yogas")
    yogas = chart.get("yogas") or []
    if yogas:
        _table(pdf, ["Yoga", "Planets", "Details"],
               [[y.get("Yoga", ""), y.get("Planets", ""), y.get("Details", "")] for y in yogas], [45, 45, 96], size=7.5)
    else:
        pdf.set_font("Helvetica", "", 9)
        pdf.cell(0, 5, "None of the checked yogas are present in this chart.", new_x="LMARGIN", new_y="NEXT")

    if kind == "complete":
        for title, df in extras or []:
            _heading(pdf, title)
            _df_table(pdf, df)

    return bytes(pdf.output())
