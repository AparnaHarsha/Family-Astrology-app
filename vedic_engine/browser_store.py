"""Keep the last kundli's birth details on this device, locked with the person's own PIN.

The details are encrypted (AES-256-GCM, key made from the PIN with PBKDF2-SHA256) before they
are put in the browser's storage, so another person using the same phone or tablet, or anyone
reading the browser's storage, sees only scrambled text. The PIN itself is never stored, and
nothing is kept on the server. Kept copies expire KEEP_DAYS days after the last use.
"""

from __future__ import annotations

import base64
import datetime
import hashlib
import json
import os
import pathlib

import streamlit.components.v1 as components
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

KEEP_DAYS = 30
MAX_TRIES = 5
_ITERATIONS = 300_000
_AAD = b"family-vedic-astrology/v2"

_component = components.declare_component(
    "fva_browser_store", path=str(pathlib.Path(__file__).parent / "browser_store_frontend")
)


def browser_store(save: str | None = None, clear: str | None = None, key: str = "fva_store"):
    """Save `save` (if given), remove the stored copy when `clear` changes, and return what was
    stored when the page opened: None before the browser answers, "" when nothing is stored."""
    return _component(save=save, clear=clear, key=key, default=None)


def valid_pin(pin: str) -> bool:
    return isinstance(pin, str) and pin.isdigit() and 4 <= len(pin) <= 8


def derive_key(pin: str, salt: bytes) -> bytes:
    return hashlib.pbkdf2_hmac("sha256", pin.encode("utf-8"), salt, _ITERATIONS, 32)


def new_key(pin: str) -> tuple:
    """(key, salt) for a newly chosen PIN."""
    salt = os.urandom(16)
    return derive_key(pin, salt), salt


def make_payload(inputs: dict, lang: str | None, style: str | None, today: datetime.date) -> str:
    return json.dumps(
        {"saved_on": today.isoformat(), "inputs": inputs, "lang": lang, "style": style},
        ensure_ascii=False, sort_keys=True,
    )


def lock(plain: str, key: bytes, salt: bytes, today: datetime.date) -> str:
    """Encrypted text to put in the browser. Only the date (for expiry) is readable."""
    nonce = os.urandom(12)
    ct = AESGCM(key).encrypt(nonce, plain.encode("utf-8"), _AAD)
    b64 = lambda b: base64.b64encode(b).decode("ascii")  # noqa: E731
    return json.dumps({"v": 2, "saved_on": today.isoformat(), "salt": b64(salt), "nonce": b64(nonce), "ct": b64(ct)})


def stored_state(text: str | None, today: datetime.date) -> str:
    """'none', 'locked' (a valid PIN-locked copy), or 'remove' (old, unlocked or damaged copy)."""
    if not text:
        return "none"
    try:
        data = json.loads(text)
        if data.get("v") != 2 or not all(k in data for k in ("salt", "nonce", "ct")):
            return "remove"
        saved = datetime.date.fromisoformat(data["saved_on"])
    except Exception:
        return "remove"
    return "remove" if (today - saved).days > KEEP_DAYS else "locked"


def unlock(text: str, pin: str):
    """(plain payload text, key, salt) when the PIN is right, else None."""
    try:
        data = json.loads(text)
        salt = base64.b64decode(data["salt"])
        nonce = base64.b64decode(data["nonce"])
        ct = base64.b64decode(data["ct"])
        key = derive_key(pin, salt)
        plain = AESGCM(key).decrypt(nonce, ct, _AAD).decode("utf-8")
    except (InvalidTag, ValueError, KeyError, TypeError):
        return None
    return plain, key, salt


def read_payload(plain: str) -> dict | None:
    """The unlocked details if they hold a usable birth date and time."""
    try:
        data = json.loads(plain)
        inputs = data["inputs"]
        if isinstance(inputs, dict) and "birth_date" in inputs and "birth_time" in inputs:
            return data
    except Exception:
        pass
    return None
