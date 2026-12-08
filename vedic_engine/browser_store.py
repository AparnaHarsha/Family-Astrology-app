"""Keep the last kundli's birth details in the browser on this device (localStorage).

If a phone or tablet closes the app by accident, the details come back when it is opened
again, for KEEP_DAYS days after the last use. The data stays in that browser only.
"""

from __future__ import annotations

import datetime
import json
import pathlib

import streamlit.components.v1 as components

KEEP_DAYS = 30

_component = components.declare_component(
    "fva_browser_store", path=str(pathlib.Path(__file__).parent / "browser_store_frontend")
)


def browser_store(save: str | None = None, clear: str | None = None, key: str = "fva_store"):
    """Save `save` (if given), remove the stored copy when `clear` changes, and return what was
    stored when the page opened: None before the browser answers, "" when nothing is stored."""
    return _component(save=save, clear=clear, key=key, default=None)


def make_payload(inputs: dict, lang: str | None, style: str | None, today: datetime.date) -> str:
    return json.dumps(
        {"saved_on": today.isoformat(), "inputs": inputs, "lang": lang, "style": style},
        ensure_ascii=False, sort_keys=True,
    )


def read_payload(text: str, today: datetime.date) -> dict | None:
    """The stored details if they are valid and not older than KEEP_DAYS, else None."""
    try:
        data = json.loads(text)
        saved = datetime.date.fromisoformat(data["saved_on"])
        inputs = data["inputs"]
        if not isinstance(inputs, dict) or "birth_date" not in inputs or "birth_time" not in inputs:
            return None
    except Exception:
        return None
    if (today - saved).days > KEEP_DAYS:
        return None
    return data
