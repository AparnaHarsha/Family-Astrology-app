"""South Indian fixed 4x4 Kundli grid HTML renderer."""

from .constants import GRAHA_SHORT, RASIS, RASI_ENGLISH, SOUTH_INDIAN_GRID
from .html_tables import CHART_THEMES
from .i18n import graha_label as _gl, rasi_label as _rl, t as _t
from .i18n_render import L as _L

# Status symbols (retrograde "*" is added from the is_retro flag)
FLAG_SYMBOLS = {"C": "^", "V": "□", "↑": "↑", "↓": "↓"}

# Colour per body for the degree grid
GRAHA_COLORS = {
    "Lagna (Ascendant)": "#c2410c",
    "Surya (Sun)": "#d97706",
    "Chandra (Moon)": "#0e7490",
    "Mangala (Mars)": "#dc2626",
    "Budha (Mercury)": "#15803d",
    "Guru (Jupiter)": "#a16207",
    "Shukra (Venus)": "#be185d",
    "Shani (Saturn)": "#1e3a8a",
    "Rahu (North Node)": "#6b21a8",
    "Ketu (South Node)": "#92400e",
    "Uranus": "#64748b",
    "Neptune": "#64748b",
    "Pluto": "#64748b",
}

OUTER_SHORT = {"Uranus": "Ur", "Neptune": "Ne", "Pluto": "Pl"}
LAGNA = "Lagna (Ascendant)"


def _dms_whole(deg: float) -> str:
    total = min(int(round(float(deg) * 3600)), 30 * 3600 - 1)
    d, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    return f"{d:02d}°{m:02d}′{s:02d}″"


def build_status_legend_html() -> str:
    items = [
        ("*", "Retrograde"),
        ("^", "Combust"),
        ("□", "Vargottama"),
        ("↑", "Exalted"),
        ("↓", "Debilitated"),
    ]
    spans = "".join(
        f'<span style="white-space:nowrap;margin:2px 14px 2px 0;">'
        f'<b style="color:#b25b00;">{sym}</b> {_L(txt)}</span>'
        for sym, txt in items
    )
    return (
        '<div style="background:#fde8d7;border-radius:8px;padding:8px 12px;margin:6px 0 10px;'
        'font-family:FvaKannada,sans-serif;font-size:14px;color:#5a2d0c;font-weight:600;'
        f'display:flex;flex-wrap:wrap;">{spans}</div>'
    )


def build_degree_grid_html(lagna: dict, grahas: dict, outer_planets: dict, graha_flags: dict) -> str:
    """Horizontal strip, one small box per graha: short name, degree within sign, sign. Wraps on phones."""
    bodies = [("Lagna (Ascendant)", "La", lagna["rasi"], lagna["deg"], False,
               ["V"] if lagna.get("d9_rasi") == lagna["rasi"] else [])]
    for label, g in grahas.items():
        bodies.append((label, GRAHA_SHORT.get(label, label[:2]), g["rasi"], g["deg"],
                       g["is_retro"], graha_flags.get(label, [])))
    for label, o in outer_planets.items():
        bodies.append((label, OUTER_SHORT[label], o["rasi"], o["deg"], o["is_retro"], []))

    cells = []
    for label, short, rasi, deg, retro, flags in bodies:
        color = GRAHA_COLORS.get(label, "#333")
        marks = ("*" if retro else "") + "".join(FLAG_SYMBOLS[f] for f in flags if f in FLAG_SYMBOLS)
        mark_html = f'<sup style="color:#b25b00;font-weight:700;">{marks}</sup>' if marks else ""
        cells.append(
            f'<div title="{label} - {rasi} ({RASI_ENGLISH[rasi]})" style="padding:4px 2px;border-radius:6px;background:#fffdf9;text-align:center;line-height:1.3;'
            f'border:1px solid #efe4d4;">'
            f'<div style="color:{color};font-weight:700;">'
            f'{short}{mark_html}</div>'
            f'<div style="color:{color};font-weight:600;font-size:12.5px;white-space:nowrap;font-variant-numeric:tabular-nums;">'
            f'{_dms_whole(deg)}</div>'
            f'<div style="font-size:11px;color:#8a7660;">{_L(rasi)}</div>'
            f'</div>'
        )
    return (
        '<div class="fva-degree-strip" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(72px,1fr));gap:4px;'
        f'font-family:FvaKannada,sans-serif;font-size:14px;margin:4px 0 10px;">{"".join(cells)}</div>'
    )


def build_south_indian_html(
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
    """graha_naks: {label: (nakshatra, pada)} shown under each graha. Grahas appear in the order given."""
    th = CHART_THEMES.get(theme, CHART_THEMES["cream"])
    cell_style = (
        f"border: 1px solid {th['border']}; width: 25%; height: 96px; "
        "vertical-align: top; padding: 6px; font-family: FvaKannada,sans-serif; "
        f"background: {th.get('cell_bg', th['cell'])};"
    )
    center_style = (
        f"border: 1px solid {th['border']}; background: {th.get('center_bg', th['center'])}; "
        "text-align: center; vertical-align: middle; font-family: FvaKannada,sans-serif; "
        f"color: {th['center_fg']}; font-weight: 600;"
    )

    lagna_idx = RASIS.index(lagna_rasi) if lagna_rasi in RASIS else 0
    rows_html = []
    center_rendered = False

    for row in SOUTH_INDIAN_GRID:
        tds = []
        for cell in row:
            if cell is None:
                if not center_rendered:
                    om_html = (
                        '<div style="font-size:46px;line-height:1;color:#c2410c;'
                        "text-shadow:0 1px 0 #fff,0 0 12px rgba(234,138,40,0.45);margin-bottom:6px;"
                        'font-family:serif;">ॐ</div>'
                        if om
                        else ""
                    )
                    tds.append(
                        f'<td colspan="2" rowspan="2" style="{center_style}">'
                        f'{om_html}{_L(chart_title)}<br><span style="font-size:12px;font-weight:400;">'
                        f'{_t("grid", lang)}</span></td>'
                    )
                    center_rendered = True
                continue

            _, _, rasi_name = cell
            house_num = ((RASIS.index(rasi_name) - lagna_idx) % 12) + 1
            occupants = list(graha_placements.get(rasi_name, []))
            if lagna_rasi == rasi_name and not any(lbl == LAGNA for lbl, _ in occupants):
                occupants.insert(0, (LAGNA, False))
            tokens = []
            for graha_label, is_retro in occupants:
                nak_html = ""
                if graha_naks and graha_label in graha_naks:
                    nak, pada = graha_naks[graha_label]
                    nak_html = (
                        f"<div style='font-size:10px;color:#8a7660;line-height:1.15;'>{_L(nak, lang)}-{pada}</div>"
                    )
                if graha_label == LAGNA:
                    lag_deg = (
                        f" <span style='color:#888;font-weight:400;font-size:11px;'>{graha_degrees[LAGNA]}</span>"
                        if graha_degrees and LAGNA in graha_degrees
                        else ""
                    )
                    tokens.append(
                        f'<div style="margin-bottom:2px;"><strong style="color:#b22222;">{_gl("Lag", lang)}</strong>'
                        f"{lag_deg}{nak_html}</div>"
                    )
                    continue
                short = _gl(GRAHA_SHORT.get(graha_label, graha_label[:2]), lang)
                suffix = "*" if is_retro else ""
                extra = [FLAG_SYMBOLS[f] for f in (graha_flags or {}).get(graha_label, []) if f in FLAG_SYMBOLS]
                if extra:
                    suffix += (
                        "<sup style='color:#b25b00;font-weight:600;'>"
                        f"{''.join(extra)}</sup>"
                    )
                deg_html = (
                    f" <span style='color:#666;font-size:11px;'>{graha_degrees[graha_label]}</span>"
                    if graha_degrees and graha_label in graha_degrees
                    else ""
                )
                color = GRAHA_COLORS.get(graha_label, "#333")
                tokens.append(
                    f"<div style='margin-bottom:2px;'><span style='color:{color};font-weight:600;'>{short}{suffix}</span>"
                    f"{deg_html}{nak_html}</div>"
                )

            occupants_html = "".join(tokens) if tokens else '<span style="color:#bbb;">—</span>'
            lagna_border = "box-shadow: inset 0 0 0 2px #b22222;" if lagna_rasi == rasi_name else ""
            house_color = "#b22222" if house_num == 1 else "#9c8568"
            house_badge = (
                f'<span style="float:right;font-size:10px;color:{house_color};font-weight:600;">H{house_num}</span>'
                if show_houses
                else ""
            )

            tds.append(
                f'<td style="{cell_style}{lagna_border}">'
                f'<div style="font-size:11px;color:{th["label"]};margin-bottom:4px;">{_rl(rasi_name, RASIS, lang)}{house_badge}</div>'
                f'<div style="font-size:12.5px;line-height:1.35;">{occupants_html}</div>'
                f'</td>'
            )
        rows_html.append(f"<tr>{''.join(tds)}</tr>")

    return (
        '<div style="max-width:520px;margin:10px auto;border-radius:14px;overflow:hidden;'
        f"border:2px solid {th['border']};box-shadow:0 6px 18px rgba(123,30,58,0.14);\">"
        '<table style="width:100%;border-collapse:collapse;">'
        f"{''.join(rows_html)}"
        "</table></div>"
    )
