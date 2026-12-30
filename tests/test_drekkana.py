"""Adi / Madhya / Antya Drekkana columns."""

import pytest

from vedic_engine.constants import RASIS
from vedic_engine.drekkana import cards_html, drekkana_groups, text
from vedic_engine.i18n_render import set_lang

LAST_SECOND = 29 + 59 / 60 + 59 / 3600


def lon(rasi, degrees, minutes=0):
    return RASIS.index(rasi) * 30 + degrees + (minutes + 0.5) / 60  # half a minute in, so rounding cannot drop one


SAMPLE = {
    "Lagna (Ascendant)": lon("Mithuna", 18, 52),
    "Surya (Sun)": lon("Simha", 12, 34),
    "Chandra (Moon)": lon("Karka", 0, 20),
    "Mangala (Mars)": lon("Kanya", 22, 34),
    "Budha (Mercury)": lon("Karka", 26, 52),
    "Guru (Jupiter)": lon("Karka", 5, 10),
    "Shukra (Venus)": lon("Kanya", 28, 38),
    "Shani (Saturn)": lon("Simha", 10, 42),
    "Rahu (North Node)": lon("Kanya", 4, 14),
    "Ketu (South Node)": lon("Meena", 4, 14),
}


@pytest.mark.parametrize("degrees, part", [(0, 0), (10, 1), (20, 2), (LAST_SECOND, 2)])
def test_edges_in_every_sign(degrees, part):
    for sign in range(12):
        groups = drekkana_groups({"x": sign * 30 + degrees})
        assert [len(g) for g in groups] == [int(i == part) for i in range(3)]
        assert groups[part][0][3] == RASIS[(sign + 4 * part) % 12]


def test_sample_chart():
    names = [[m[0].split(" (")[0] for m in g] for g in drekkana_groups(SAMPLE)]
    assert names == [
        ["Chandra", "Guru", "Rahu", "Ketu"],
        ["Lagna", "Surya", "Shani"],
        ["Mangala", "Budha", "Shukra"],
    ]


@pytest.mark.parametrize("lang", ["en", "kn", "te", "ta", "hi"])
def test_cards_in_every_language(lang):
    set_lang(lang)
    try:
        page = cards_html(SAMPLE, lang)
        empty = cards_html({}, lang)
    finally:
        set_lang("en")
    for key in ("heading", "intro", "adi", "madhya", "antya", "narada", "agastya", "durvasa", "note"):
        assert text(key, lang) in page
    assert empty.count(text("none", lang)) == 3
    if lang == "en":
        assert "<b>Surya (Sun)</b>: Simha 12°34" in page and "<b>Dhanu</b>" in page
