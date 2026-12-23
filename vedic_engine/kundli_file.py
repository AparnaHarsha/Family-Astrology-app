"""Kundli files that can be opened again: names that are easy to find, and PDFs that carry the birth details.

The details inside a PDF are the ones printed on its first page. They sit in a PDF comment, which
PDF viewers ignore, so the same PDF can be read, shared and opened again in this app.
"""

from __future__ import annotations

import base64
import json
import re

from .location import clean_address

FILE_APP = "family-vedic-astrology"
_MARK = b"%FVA-KUNDLI:"


def file_name(display_name: str, kind: str, ext: str) -> str:
    """Kundli_Name_Kind.ext: always starts with "Kundli", keeps names written in Indian scripts."""
    name = re.sub(r'[\x00-\x1f\\/:*?"<>|\s.,;%#&\'_]+', "_", display_name).strip("_")[:60]
    return "_".join(p for p in ("Kundli", name, kind) if p) + "." + ext


def add_to_pdf(pdf: bytes, inputs: dict) -> bytes:
    """The same PDF, with the birth details added so the app can open it. The PIN code is left out."""
    keep = {k: v for k, v in inputs.items() if k != "pincode"}
    for k in ("address", "city_query"):
        if keep.get(k):
            keep[k] = clean_address(keep[k])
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
