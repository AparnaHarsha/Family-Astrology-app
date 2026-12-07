"""South Indian fixed 4x4 Kundli grid HTML renderer."""

from .constants import GRAHA_SHORT, SOUTH_INDIAN_GRID


def build_south_indian_html(
    lagna_rasi: str,
    graha_placements: dict,
    chart_title: str = "Rashi (D-1)",
) -> str:
    cell_style = (
        "border: 1px solid #8c6d46; width: 25%; height: 88px; "
        "vertical-align: top; padding: 6px; font-family: sans-serif; "
        "background-color: #fffdf9;"
    )
    center_style = (
        "border: 1px solid #d8cbb8; background-color: #faf5ec; "
        "text-align: center; vertical-align: middle; font-family: sans-serif; "
        "color: #5a4328; font-weight: 600;"
    )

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
            tokens = []
            if lagna_rasi == rasi_name:
                tokens.append('<strong style="color:#b22222;">Lag</strong>')

            for graha_label, is_retro in graha_placements.get(rasi_name, []):
                short = GRAHA_SHORT.get(graha_label, graha_label[:2])
                suffix = "(R)" if is_retro else ""
                tokens.append(f"<span>{short}{suffix}</span>")

            occupants_html = "<br>".join(tokens) if tokens else '<span style="color:#bbb;">—</span>'
            lagna_border = "box-shadow: inset 0 0 0 2px #b22222;" if lagna_rasi == rasi_name else ""

            tds.append(
                f'<td style="{cell_style}{lagna_border}">'
                f'<div style="font-size:11px;color:#7a6248;margin-bottom:4px;">{rasi_name}</div>'
                f'<div style="font-size:13px;line-height:1.35;">{occupants_html}</div>'
                f'</td>'
            )
        rows_html.append(f"<tr>{''.join(tds)}</tr>")

    return (
        '<table style="width:100%;max-width:460px;border-collapse:collapse;margin:8px auto;">'
        f"{''.join(rows_html)}"
        "</table>"
    )
