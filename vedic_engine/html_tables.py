"""Colour themes and HTML builders for themed tables, section headers, and info cards."""

import html

from .i18n_render import L

THEMES = {
    "cream": {"header": "#8c6d46", "bg": "#fffaf0", "stripe": "#f6ecd9", "line": "#e8d9bf", "accent": "#8c6d46"},
    "mint": {"header": "#2f7d5b", "bg": "#f2fbf6", "stripe": "#e0f3e9", "line": "#c7e6d5", "accent": "#2f7d5b"},
    "lavender": {"header": "#6b4fa3", "bg": "#f7f3fd", "stripe": "#ebe3f8", "line": "#d9cdef", "accent": "#6b4fa3"},
    "peach": {"header": "#c0622c", "bg": "#fff5ee", "stripe": "#fde3d2", "line": "#f6cfb6", "accent": "#c0622c"},
    "sky": {"header": "#2c6aa0", "bg": "#f1f7fd", "stripe": "#dcebf8", "line": "#c3dbf0", "accent": "#2c6aa0"},
    "rose": {"header": "#b03a64", "bg": "#fdf2f6", "stripe": "#f8dde8", "line": "#efc4d5", "accent": "#b03a64"},
    "gold": {"header": "#9a7b1c", "bg": "#fffbea", "stripe": "#f8efc6", "line": "#ecdc9f", "accent": "#9a7b1c"},
    "teal": {"header": "#0f766e", "bg": "#f0fbfa", "stripe": "#d5f2ef", "line": "#b5e3de", "accent": "#0f766e"},
}

# Chart (South Indian grid) themes: cell background, border, centre panel, sign-label colour
CHART_THEMES = {
    "cream": {"cell": "#fffdf9", "border": "#8c6d46", "center": "#faf5ec", "center_fg": "#5a4328", "label": "#7a6248"},
    "lavender": {"cell": "#fbf9ff", "border": "#7e63b5", "center": "#efe8fb", "center_fg": "#4a3578", "label": "#6b4fa3"},
    "mint": {"cell": "#f8fdfa", "border": "#3d8f6a", "center": "#e3f4eb", "center_fg": "#24583f", "label": "#2f7d5b"},
    "sky": {"cell": "#f8fbff", "border": "#3f7cb5", "center": "#e2eef9", "center_fg": "#234f78", "label": "#2c6aa0"},
    "peach": {"cell": "#fffaf6", "border": "#cf7740", "center": "#fde8da", "center_fg": "#7a3a14", "label": "#c0622c"},
    "rose": {"cell": "#fffafc", "border": "#bf5079", "center": "#fbe4ed", "center_fg": "#6e2140", "label": "#b03a64"},
    "gold": {"cell": "#fffef7", "border": "#a98a2a", "center": "#fbf3d2", "center_fg": "#5e4a0c", "label": "#9a7b1c"},
    "teal": {"cell": "#f7fdfc", "border": "#1c8a80", "center": "#dcf3f0", "center_fg": "#0d4f49", "label": "#0f766e"},
    # Navamsha: maroon frame, lotus-pink to lavender gradient, matching the temple palette
    "navamsha": {
        "cell": "#fffbf7", "border": "#8e3b5e", "center": "#f6e3ec", "center_fg": "#5b1230", "label": "#8e3b6e",
        "cell_bg": "linear-gradient(160deg, #fffdf9 0%, #fbeef4 100%)",
        "center_bg": "radial-gradient(circle at 50% 40%, #fff4e6 0%, #f8dcea 55%, #e9d8f5 100%)",
    },
}

CHART_THEME_CYCLE = ["cream", "lavender", "mint", "sky", "peach", "rose", "gold", "teal"]


def _esc(v) -> str:
    """Escape text for HTML, translated into the current language."""
    return html.escape("" if v is None else str(L(str(v))))


def section_header_html(title: str, theme: str = "cream", subtitle: str = "") -> str:
    t = THEMES[theme]
    sub = f'<div style="font-size:12px;font-weight:400;opacity:.9;">{_esc(subtitle)}</div>' if subtitle else ""
    return (
        f'<div style="background:linear-gradient(90deg,{t["header"]},{t["header"]}cc);color:#fff;'
        f'padding:8px 14px;border-radius:10px;margin:14px 0 8px;font-family:FvaKannada,sans-serif;'
        f'font-weight:700;font-size:16px;">{_esc(title)}{sub}</div>'
    )


def html_table(df, theme: str = "cream", title: str = "", first_col_bold: bool = True) -> str:
    """Render a DataFrame as a themed, mobile-scrollable HTML table."""
    t = THEMES[theme]
    head = "".join(
        f'<th style="padding:7px 10px;text-align:left;white-space:nowrap;font-weight:600;">{_esc(c)}</th>'
        for c in df.columns
    )
    rows = []
    for i, row in enumerate(df.itertuples(index=False)):
        bg = t["stripe"] if i % 2 else t["bg"]
        tds = []
        for j, v in enumerate(row):
            style = f'padding:6px 10px;border-bottom:1px solid {t["line"]};white-space:nowrap;'
            if j == 0 and first_col_bold:
                style += f'font-weight:600;color:{t["accent"]};'
            tds.append(f'<td style="{style}">{_esc(v)}</td>')
        rows.append(f'<tr style="background:{bg};">{"".join(tds)}</tr>')
    title_html = (
        f'<div style="background:{t["stripe"]};color:{t["accent"]};font-weight:700;padding:7px 12px;'
        f'border-bottom:1px solid {t["line"]};">{_esc(title)}</div>'
        if title
        else ""
    )
    return (
        f'<div style="border:1px solid {t["line"]};border-radius:10px;overflow:hidden;margin:6px 0 16px;'
        f'background:{t["bg"]};font-family:FvaKannada,sans-serif;">{title_html}'
        f'<div style="overflow-x:auto;"><table style="border-collapse:collapse;width:100%;font-size:13.5px;color:#2b2b2b;">'
        f'<thead><tr style="background:{t["header"]};color:#fff;">{head}</tr></thead>'
        f'<tbody>{"".join(rows)}</tbody></table></div></div>'
    )


def key_value_table(items: dict, theme: str = "cream", title: str = "") -> str:
    """Two-column themed table for label/value pairs (birth details, panchang)."""
    import pandas as pd

    df = pd.DataFrame([{"Item": k, "Value": v} for k, v in items.items()])
    return html_table(df, theme=theme, title=title)


def status_cards_html(lists: dict) -> str:
    """Five coloured cards for Retrograde / Combust / Vargottama / Exalted / Debilitated."""
    spec = [
        ("Retrograde", "*", "sky"),
        ("Combust", "^", "peach"),
        ("Vargottama", "□", "lavender"),
        ("Exalted", "↑", "mint"),
        ("Debilitated", "↓", "rose"),
    ]
    cards = []
    for key, sym, theme in spec:
        t = THEMES[theme]
        items = lists.get(key, [])
        body = (
            "".join(f'<li style="margin:3px 0;">{_esc(i)}</li>' for i in items)
            if items
            else f'<li style="list-style:none;color:#888;">{_esc("None")}</li>'
        )
        cards.append(
            f'<div style="background:{t["bg"]};border:1px solid {t["line"]};border-top:4px solid {t["header"]};'
            f'border-radius:10px;padding:8px 10px;">'
            f'<div style="color:{t["header"]};font-weight:700;margin-bottom:4px;">{sym} {_esc(key)}</div>'
            f'<ul style="margin:0;padding-left:18px;font-size:13px;color:#333;">{body}</ul></div>'
        )
    return (
        '<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:8px;'
        f'font-family:FvaKannada,sans-serif;margin:6px 0 14px;">{"".join(cards)}</div>'
    )


def strength_bars_html(items, theme: str = "peach", title: str = "", unit: str = "") -> str:
    """Horizontal strength bars. items: list of (label, value, rank). Longest bar = highest value."""
    t = THEMES[theme]
    vmax = max((v for _, v, _ in items), default=1) or 1
    rows = []
    for label, value, rank in items:
        pct = max(4.0, 100.0 * max(value, 0.0) / vmax)
        rows.append(
            '<div style="display:flex;align-items:center;margin:5px 0;">'
            f'<div style="width:72px;font-weight:700;color:{t["accent"]};font-size:13px;">{_esc(label)}</div>'
            f'<div style="flex:1;background:{t["stripe"]};border-radius:999px;height:22px;position:relative;">'
            f'<div style="width:{pct:.1f}%;height:100%;border-radius:999px;'
            f'background:linear-gradient(90deg,{t["line"]},{t["header"]});"></div>'
            f'<span style="position:absolute;right:10px;top:2px;font-size:12px;color:#3a2e22;font-weight:600;">'
            f"{value:.2f}{_esc(unit)} · {_esc('Rank')} {rank}</span></div></div>"
        )
    head = (
        f'<div style="font-weight:700;color:{t["accent"]};margin-bottom:6px;">{_esc(title)}</div>' if title else ""
    )
    return (
        f'<div style="border:1px solid {t["line"]};border-radius:12px;padding:12px 14px;margin:6px 0 16px;'
        f'background:{t["bg"]};font-family:FvaKannada,sans-serif;">{head}{"".join(rows)}</div>'
    )
