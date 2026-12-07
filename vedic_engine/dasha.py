"""Vimshottari Dasha calculation from natal Moon sidereal longitude."""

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
