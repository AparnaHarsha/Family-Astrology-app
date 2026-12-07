"""Vimshottari Dasha calculation from natal Moon sidereal longitude."""

import datetime

from .constants import NAKSHATRA_LORDS, VIMSHOTTARI_SEQUENCE
from .nakshatra import NAKSHATRA_SPAN


def compute_vimshottari_overview(moon_sidereal_lon: float):
    lon = float(moon_sidereal_lon) % 360.0
    nak_index = max(0, min(26, int(lon // NAKSHATRA_SPAN)))
    offset_in_nak = lon % NAKSHATRA_SPAN
    elapsed_fraction = offset_in_nak / NAKSHATRA_SPAN
    remaining_fraction = 1.0 - elapsed_fraction

    birth_lord = NAKSHATRA_LORDS[nak_index]
    seq_names = [name for name, _ in VIMSHOTTARI_SEQUENCE]
    start_pos = seq_names.index(birth_lord)

    rows = []
    for offset in range(len(VIMSHOTTARI_SEQUENCE)):
        lord, full_years = VIMSHOTTARI_SEQUENCE[(start_pos + offset) % len(VIMSHOTTARI_SEQUENCE)]
        effective_years = round(full_years * remaining_fraction, 2) if offset == 0 else float(full_years)
        rows.append(
            {
                "Order": offset + 1,
                "Mahadasha Lord": lord,
                "Standard Span (Yrs)": full_years,
                "Birth / Cycle Years": effective_years,
                "Note": "Balance at birth" if offset == 0 else "Full cycle",
            }
        )
    return birth_lord, round(remaining_fraction * 100.0, 1), rows


# ---------------------------------------------------------------------------
# Dated Vimshottari periods: Mahadasha > Antardasha > Pratyantar dasha
# ---------------------------------------------------------------------------

YEAR_DAYS = 365.2425  # length of one dasha year in days (solar year)
TOTAL_YEARS = 120
_LORD_YEARS = dict(VIMSHOTTARI_SEQUENCE)
_LORD_NAMES = [name for name, _ in VIMSHOTTARI_SEQUENCE]


def _order_from(lord: str):
    i = _LORD_NAMES.index(lord)
    return _LORD_NAMES[i:] + _LORD_NAMES[:i]


def _sub_periods(parent_lord: str, start, parent_years: float, depth: int):
    """Split a period into 9 sub-periods, starting with the parent's own lord."""
    out = []
    t = start
    for sub in _order_from(parent_lord):
        years = parent_years * _LORD_YEARS[sub] / TOTAL_YEARS
        end = t + datetime.timedelta(days=years * YEAR_DAYS)
        period = {"lord": sub, "start": t, "end": end, "years": years}
        if depth > 1:
            period["subs"] = _sub_periods(sub, t, years, depth - 1)
        out.append(period)
        t = end
    return out


def compute_vimshottari_periods(moon_sidereal_lon: float, birth_dt, levels: int = 3):
    """
    Full 120-year Vimshottari cycle with dates.
    The first Mahadasha starts before birth: the part of the birth Nakshatra the
    Moon has already crossed is treated as already elapsed.
    Each period: {lord, start, end, years, subs}. levels=3 gives MD > AD > PD.
    """
    lon = float(moon_sidereal_lon) % 360.0
    nak_index = max(0, min(26, int(lon // NAKSHATRA_SPAN)))
    elapsed_fraction = (lon % NAKSHATRA_SPAN) / NAKSHATRA_SPAN
    birth_lord = NAKSHATRA_LORDS[nak_index]
    first_years = _LORD_YEARS[birth_lord]
    cycle_start = birth_dt - datetime.timedelta(days=elapsed_fraction * first_years * YEAR_DAYS)

    periods = []
    t = cycle_start
    for lord in _order_from(birth_lord):
        years = float(_LORD_YEARS[lord])
        end = t + datetime.timedelta(days=years * YEAR_DAYS)
        periods.append(
            {"lord": lord, "start": t, "end": end, "years": years, "subs": _sub_periods(lord, t, years, levels - 1)}
        )
        t = end
    return periods


def running_path(periods, when):
    """The chain of periods (MD, AD, PD, ...) running at `when`."""
    path = []
    level = periods
    while level:
        hit = next((p for p in level if p["start"] <= when < p["end"]), None)
        if hit is None:
            break
        path.append(hit)
        level = hit.get("subs")
    return path


def span_parts(years: float):
    """Duration split into whole (years, months, days)."""
    days = years * YEAR_DAYS
    y = int(days // YEAR_DAYS)
    rem = days - y * YEAR_DAYS
    month_days = YEAR_DAYS / 12.0
    m = int(rem // month_days)
    d = int(round(rem - m * month_days))
    if d >= 30:
        m, d = m + 1, 0
    if m >= 12:
        y, m = y + 1, 0
    return y, m, d


def span_text(years: float) -> str:
    """Duration as text, e.g. '2 Years 4 Months 12 Days'."""
    y, m, d = span_parts(years)
    return f"{y} Years {m} Months {d} Days"


def fmt_date(dt) -> str:
    return dt.strftime("%d-%m-%Y")


def periods_rows(periods, birth_dt, now, label: str):
    """Table rows for one level of periods."""
    rows = []
    for p in periods:
        y, m, d = span_parts(p["years"])
        notes = []
        if p["end"] <= birth_dt:
            notes.append("Before birth")
        elif p["start"] < birth_dt:
            balance = (p["end"] - birth_dt).total_seconds() / 86400.0 / YEAR_DAYS
            notes.append(f"Balance at birth {span_text(balance)}")
        if p["start"] <= now < p["end"]:
            notes.append("▶ Running now")
        elif birth_dt < p["end"] <= now:
            notes.append("Completed")
        status = " · ".join(notes)
        rows.append(
            {
                label: p["lord"],
                "Start": fmt_date(p["start"]),
                "End": fmt_date(p["end"]),
                "Years": y,
                "Months": m,
                "Days": d,
                "Status": status,
            }
        )
    return rows
