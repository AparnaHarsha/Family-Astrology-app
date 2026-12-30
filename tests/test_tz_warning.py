"""Warning when a hand-typed UTC offset does not fit the birth place."""

import datetime

import pytest

from vedic_engine.ephemeris import resolve_local_time, usual_offset_if_different


@pytest.mark.parametrize(
    "tz_name, when, offset, dst, expected",
    [
        ("America/Chicago", (1980, 1, 18), 5.5, "yes", "UTC-06:00"),
        ("America/Chicago", (1980, 7, 18), 5.5, "auto", "UTC-05:00"),
        ("America/Chicago", (1980, 1, 18), -6.0, "auto", ""),
        ("Asia/Kolkata", (1980, 1, 18), 5.5, "auto", ""),
        ("Asia/Kolkata", (1943, 6, 1), 5.5, "auto", "UTC+06:30"),
        ("UTC", (1980, 1, 18), 5.5, "auto", ""),
    ],
)
def test_manual_offset_against_birth_place(tz_name, when, offset, dst, expected):
    local_dt = resolve_local_time(datetime.datetime(*when, 12, 0), tz_name, offset, dst)[0]
    assert usual_offset_if_different(local_dt, tz_name) == expected
