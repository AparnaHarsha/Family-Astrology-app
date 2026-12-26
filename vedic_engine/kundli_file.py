"""Kundli files that can be opened again: names that are easy to find, and PDFs that carry the birth details.

A PDF carries the birth details printed on its first page, the calculation settings, and the exact
latitude and longitude (the page rounds them to the minute; the exact ones keep the chart identical).
They sit in a PDF comment, which PDF viewers ignore.
"""

from __future__ import annotations

import base64
import json
import re

from .location import clean_address

FILE_APP = "family-vedic-astrology"
_MARK = b"%FVA-KUNDLI:"


def file_name(display_name: str, birth_date: str, kind: str, ext: str) -> str:
    """Kundli_Name_Date_Kind.ext: always starts with "Kundli", keeps names written in Indian scripts."""
    name = re.sub(r'[\x00-\x1f\\/:*?"<>|\s.,;%#&\'_]+', "_", display_name).strip("_")[:60].strip("_")
    return "_".join(p for p in ("Kundli", name, birth_date, kind) if p) + "." + ext


def add_to_pdf(pdf: bytes, inputs: dict) -> bytes:
    """The same PDF, with the birth details added so the app can open it.

    The place is stored as printed, without the postal code and without the text typed for the map
    lookup. The coordinates are marked as fixed, so a later edit never looks up a shortened place."""
    keep = {k: v for k, v in inputs.items() if k != "pincode"}
    place = clean_address(inputs.get("address") or inputs.get("city_query") or "", inputs.get("pincode") or "")
    keep.update(address=place, city_query=place, coords_source="manual")
    data = json.dumps({"app": FILE_APP, "inputs": keep}, ensure_ascii=False).encode("utf-8")
    # Repeat the PDF's own ending, because viewers look for it in the last bytes of the file
    ending = pdf[pdf.rindex(b"startxref"):]
    return pdf.rstrip() + b"\n" + _MARK + base64.b64encode(data) + b"\n" + ending


def read_kundli_file(raw: bytes) -> dict | None:
    """The saved data of a kundli file (.json or .pdf), or None when it has none."""
    try:
        if raw.lstrip()[:5] == b"%PDF-":
            at = raw.rfind(_MARK)
            if at < 0:
                return None
            raw = base64.b64decode(raw[at + len(_MARK):].split(None, 1)[0], validate=True)
        data = json.loads(raw.decode("utf-8-sig"))
    except (ValueError, IndexError):
        return None
    ok = isinstance(data, dict) and data.get("app") == FILE_APP and isinstance(data.get("inputs"), dict)
    return data if ok else None
