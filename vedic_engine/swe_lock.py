"""One lock for Swiss Ephemeris.

swe.set_sid_mode() changes a setting shared by the whole server process. Streamlit runs
each visitor's session in its own thread, so two people generating charts with different
ayanamsas at the same moment could otherwise get each other's setting.
"""

import functools
import threading

SWE_LOCK = threading.RLock()


def with_swe_lock(fn):
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        with SWE_LOCK:
            return fn(*args, **kwargs)

    return wrapper
