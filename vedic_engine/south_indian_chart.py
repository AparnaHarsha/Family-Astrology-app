"""South Indian fixed 4x4 Kundli grid HTML renderer."""

from .constants import GRAHA_SHORT, RASIS, SOUTH_INDIAN_GRID


def build_south_indian_html(
    lagna_rasi: str,
    graha_placements: dict,
    chart_title: str = "Rashi (D-1)",
    graha_degrees: dict | None = None,
    show_houses: bool = True,
    graha_flags: dict | None = None,
) -> str:
    cell_style = (
        "border: 1px solid #8c6d46; width: 25%; height: 96px; "
        "vertical-align: top; padding: 6px; font-family: sans-serif; "
        "background-color: #fffdf9;"
    )
    center_style = (
        "border: 1px solid #d8cbb8; background-color: #faf5ec; "
        "text-align: center; vertical-align: middle; font-family: sans-serif; "
        "color: #5a4328; font-weight: 600;"
    )

    lagna_idx = RASIS.index(lagna_rasi) if lagna_rasi in RASIS else 0
    rows_html = []
    center_rendered = False

    for row in SOUTH_INDIAN_GRID:
        tds = []
        for cell in row:
            if cell is None:
                if not center_rendered:
                    tds.append(
                        f'<td colspan="2" rowspan="2" style="{center_style}">'
                        f'{chart_title}<br><span style="font-size:12px;font-weight:400;">'
                        f'South Indian Grid</span></td>'
                    )
                    center_rendered = True
                continue

            _, _, rasi_name = cell
            house_num = ((RASIS.index(rasi_name) - lagna_idx) % 12) + 1
            tokens = []
            if lagna_rasi == rasi_name:
                lag_deg = (
                    f" <span style='color:#888;font-weight:400;font-size:11px;'>{graha_degrees['Lagna (Ascendant)']}</span>"
                    if graha_degrees and "Lagna (Ascendant)" in graha_degrees
                    else ""
                )
                tokens.append(f'<strong style="color:#b22222;">Lag</strong>{lag_deg}')

            for graha_label, is_retro in graha_placements.get(rasi_name, []):
                short = GRAHA_SHORT.get(graha_label, graha_label[:2])
                suffix = "(R)" if is_retro else ""
                extra = [f for f in (graha_flags or {}).get(graha_label, []) if f != "R"]
                if extra:
                    suffix += (
                        "<sup style='color:#b25b00;font-weight:600;'>"
                        f"{' '.join(extra)}</sup>"
                    )
                deg_html = (
                    f" <span style='color:#666;font-size:11px;'>{graha_degrees[graha_label]}</span>"
                    if graha_degrees and graha_label in graha_degrees
                    else ""
                )
                tokens.append(f"<span>{short}{suffix}{deg_html}</span>")

            occupants_html = "<br>".join(tokens) if tokens else '<span style="color:#bbb;">—</span>'
            lagna_border = "box-shadow: inset 0 0 0 2px #b22222;" if lagna_rasi == rasi_name else ""
            house_color = "#b22222" if house_num == 1 else "#9c8568"
            house_badge = (
                f'<span style="float:right;font-size:10px;color:{house_color};font-weight:600;">H{house_num}</span>'
                if show_houses
                else ""
            )

            tds.append(
                f'<td style="{cell_style}{lagna_border}">'
                f'<div style="font-size:11px;color:#7a6248;margin-bottom:4px;">{rasi_name}{house_badge}</div>'
                f'<div style="font-size:12.5px;line-height:1.35;">{occupants_html}</div>'
                f'</td>'
            )
        rows_html.append(f"<tr>{''.join(tds)}</tr>")

    return (
        '<table style="width:100%;max-width:520px;border-collapse:collapse;margin:8px auto;">'
        f"{''.join(rows_html)}"
        "</table>"
    )
