"""North Indian (diamond) Kundli: houses are fixed, the Lagna is always the top diamond, signs move."""

from __future__ import annotations

import html

from .constants import GRAHA_SHORT, RASIS
from .html_tables import CHART_THEMES
from .i18n import graha_label as _gl, t as _t
from .i18n_render import L as _L
from .south_indian_chart import FLAG_SYMBOLS, GRAHA_COLORS

S = 400  # drawing size (viewBox units)

# Text anchor of each house (1-12), counter-clockwise from the top diamond
HOUSE_CENTER = {
    1: (200, 95), 2: (100, 38), 3: (36, 100), 4: (100, 200), 5: (36, 300), 6: (100, 362),
    7: (200, 305), 8: (300, 362), 9: (364, 300), 10: (300, 200), 11: (364, 100), 12: (300, 38),
}
# Where the sign number sits: near the inner corner of each house
SIGN_NUM_POS = {
    1: (200, 182), 2: (100, 88), 3: (86, 104), 4: (182, 204), 5: (86, 304), 6: (100, 322),
    7: (200, 232), 8: (300, 322), 9: (314, 304), 10: (218, 204), 11: (314, 104), 12: (300, 88),
}
# Houses that are triangles have less room
TRIANGLES = {2, 3, 5, 6, 8, 9, 11, 12}

LAGNA_DIAMOND = "200,0 300,100 200,200 100,100"


LAGNA = "Lagna (Ascendant)"


def _house_tokens(rasi, lagna_rasi, graha_placements, graha_degrees, graha_flags, lang, graha_naks=None):
    """List of (text, colour, small_text, nakshatra_text) for everything in one sign, in the order given."""
    occupants = list(graha_placements.get(rasi, []))
    if rasi == lagna_rasi and not any(lbl == LAGNA for lbl, _ in occupants):
        occupants.insert(0, (LAGNA, False))
    tokens = []
    for graha_label, is_retro in occupants:
        nak = ""
        if graha_naks and graha_label in graha_naks:
            n, pada = graha_naks[graha_label]
            nak = f"{_L(n, lang)}-{pada}"
        deg = (graha_degrees or {}).get(graha_label, "")
        if graha_label == LAGNA:
            tokens.append((_gl("Lag", lang), "#b22222", deg, nak))
            continue
        short = _gl(GRAHA_SHORT.get(graha_label, graha_label[:2]), lang)
        marks = ("*" if is_retro else "") + "".join(
            FLAG_SYMBOLS[f] for f in (graha_flags or {}).get(graha_label, []) if f in FLAG_SYMBOLS
        )
        tokens.append((short + marks, GRAHA_COLORS.get(graha_label, "#333"), deg, nak))
    return tokens


def _house_text(house, tokens):
    """SVG <text> lines for one house, centred on its anchor."""
    if not tokens:
        return ""
    x, y = HOUSE_CENTER[house]
    small = house in TRIANGLES
    with_nak = any(tok[3] for tok in tokens)
    font = 11.5 if small else 13
    if with_nak:
        font -= 1.5 if len(tokens) <= 2 else 2.5
    line_h = font + 2
    # Each line: list of (text, colour, degree, is_nakshatra_line)
    lines = []
    if with_nak:
        for txt, colour, deg, nak in tokens:
            lines.append([(txt, colour, deg, False)])
            if nak:
                lines.append([(nak, "#8a7660", "", True)])
    else:
        # Two tokens per line when a triangle gets crowded
        per_line = 2 if small and len(tokens) > 3 else 1
        for i in range(0, len(tokens), per_line):
            lines.append([(txt, colour, deg, False) for txt, colour, deg, _ in tokens[i : i + per_line]])
    top = y - (len(lines) - 1) * line_h / 2
    out = []
    for i, line in enumerate(lines):
        spans = []
        for j, (txt, colour, deg, is_nak) in enumerate(line):
            gap = " " if j else ""
            if is_nak:
                spans.append(f'<tspan fill="{colour}" font-size="{font - 2}">{html.escape(txt)}</tspan>')
                continue
            spans.append(f'<tspan fill="{colour}" font-weight="700">{gap}{html.escape(txt)}</tspan>')
            if deg:
                spans.append(f'<tspan fill="#666" font-size="{font - 2.5}"> {html.escape(str(deg))}</tspan>')
        out.append(
            f'<text x="{x}" y="{top + i * line_h:.1f}" text-anchor="middle" dominant-baseline="middle" '
            f'font-size="{font}">{"".join(spans)}</text>'
        )
    return "".join(out)


def build_north_indian_html(
    lagna_rasi: str,
    graha_placements: dict,
    chart_title: str = "Rashi (D-1)",
    graha_degrees: dict | None = None,
    show_houses: bool = True,
    graha_flags: dict | None = None,
    theme: str = "cream",
    om: bool = False,
    lang: str = "en",
    graha_naks: dict | None = None,
) -> str:
    th = CHART_THEMES.get(theme, CHART_THEMES["cream"])
    lagna_idx = RASIS.index(lagna_rasi) if lagna_rasi in RASIS else 0
    line = th["border"]

    parts = [
        f'<rect x="1" y="1" width="{S - 2}" height="{S - 2}" fill="{th["cell"]}" stroke="{line}" stroke-width="2"/>',
        f'<polygon points="{LAGNA_DIAMOND}" fill="{th["center"]}" opacity="0.55"/>',
        f'<line x1="0" y1="0" x2="{S}" y2="{S}" stroke="{line}" stroke-width="1.5"/>',
        f'<line x1="{S}" y1="0" x2="0" y2="{S}" stroke="{line}" stroke-width="1.5"/>',
        f'<polygon points="200,0 400,200 200,400 0,200" fill="none" stroke="{line}" stroke-width="1.5"/>',
    ]
    for house in range(1, 13):
        rasi = RASIS[(lagna_idx + house - 1) % 12]
        nx, ny = SIGN_NUM_POS[house]
        colour = "#b22222" if house == 1 else th["label"]
        parts.append(
            f'<text x="{nx}" y="{ny}" text-anchor="middle" dominant-baseline="middle" font-size="12" '
            f'font-weight="700" fill="{colour}">{RASIS.index(rasi) + 1}</text>'
        )
        tokens = _house_tokens(rasi, lagna_rasi, graha_placements, graha_degrees, graha_flags, lang, graha_naks)
        parts.append(_house_text(house, tokens))

    om_html = '<span style="font-family:serif;font-size:22px;color:#c2410c;margin-right:6px;">ॐ</span>' if om else ""
    title = (
        f'<div style="background:{th.get("center_bg", th["center"])};color:{th["center_fg"]};font-weight:700;font-family:FvaKannada,sans-serif;'
        f'text-align:center;padding:6px 8px;">{om_html}{html.escape(_L(chart_title))}'
        f'<span style="font-size:12px;font-weight:400;"> · {html.escape(_t("grid_north", lang))}</span></div>'
    )
    svg = (
        f'<svg viewBox="0 0 {S} {S}" width="100%" style="display:block;font-family:FvaKannada,sans-serif;" '
        f'xmlns="http://www.w3.org/2000/svg">{"".join(parts)}</svg>'
    )
    return (
        '<div style="max-width:520px;margin:10px auto;border-radius:14px;overflow:hidden;'
        f"border:2px solid {th['border']};box-shadow:0 6px 18px rgba(123,30,58,0.14);background:{th['cell']};\">"
        f"{title}{svg}</div>"
    )
