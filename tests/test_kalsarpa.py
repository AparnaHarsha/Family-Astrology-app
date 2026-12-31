import pytest

from vedic_engine.constants import RASIS
from vedic_engine.kalsarpa import KETU, RAHU, SEVEN, TYPES, detail_items, kala_sarpa, summary_text


def make(seven, rahu=10.0, lagna="Mesha"):
    def at(lon):
        return {"lon": lon % 360.0, "rasi": RASIS[int(lon % 360.0 // 30)]}

    grahas = {p: at(x) for p, x in zip(SEVEN, seven)}
    grahas[RAHU], grahas[KETU] = at(rahu), at(rahu + 180)
    return {"lagna": {"rasi": lagna}, "grahas": grahas}


def test_all_on_either_side():
    ks = kala_sarpa(make([20, 50, 80, 110, 140, 170, 189]))
    assert ks["present"] and ks["side"] == "rahu" and ks["house"] == 1 and ks["outside"] == []
    ks = kala_sarpa(make([200, 230, 260, 290, 320, 350, 5]))
    assert ks["present"] and ks["side"] == "ketu"


def test_one_graha_outside_breaks_it_even_in_the_node_sign():
    ks = kala_sarpa(make([20, 50, 80, 110, 140, 170, 9]))  # Rahu at 10, Shani at 9: same sign
    assert not ks["present"] and ks["outside"] == [SEVEN[6]]


def test_graha_on_a_node_degree_counts_inside():
    assert kala_sarpa(make([10, 190, 80, 110, 140, 170, 100]))["side"] == "rahu"


@pytest.mark.parametrize("house", range(1, 13))
def test_type_follows_rahu_house(house):
    rahu = (house - 1) * 30 + 10.0
    ks = kala_sarpa(make([rahu + x for x in (5, 30, 60, 90, 120, 150, 170)], rahu=rahu))
    assert ks["house"] == house
    assert summary_text(ks) == f"Present — {TYPES[house - 1][0]}"


@pytest.mark.parametrize("lang", ["en", "kn", "te", "ta", "hi"])
def test_every_language(lang):
    present = kala_sarpa(make([20, 50, 80, 110, 140, 170, 189]))
    absent = kala_sarpa(make([20, 50, 80, 110, 140, 170, 9]))
    for ks, rows in ((present, 4), (absent, 3)):
        assert summary_text(ks, lang) and len(detail_items(ks, lang)) == rows
        assert all(detail_items(ks, lang).values())
