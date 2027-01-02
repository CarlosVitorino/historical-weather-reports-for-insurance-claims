"""Every word table has every key of its default language, and every {field} the default text uses."""
from string import Formatter

import pytest

from wxreport.components import WORDS as COMPONENT_WORDS
from wxreport.i18n import Messages
from wxreport.markets import MARKETS, WORDS as MARKET_WORDS
from wxreport.markets.be import WORDS as BE_WORDS
from wxreport.markets.fr import WORDS as FR_WORDS
from wxreport.multiday.pdf import WORDS as MULTIDAY_WORDS
from wxreport.report.sections import WORDS

CATALOGS = {"wxreport.report": WORDS, "wxreport.markets": MARKET_WORDS, "wxreport.markets.fr": FR_WORDS,
            "wxreport.markets.be": BE_WORDS, "wxreport.multiday": MULTIDAY_WORDS, "wxreport.components": COMPONENT_WORDS}


def _fields(text: str) -> set[str]:
    return {f for _, f, _, _ in Formatter().parse(text) if f}


@pytest.mark.parametrize("name", CATALOGS)
def test_every_language_has_every_key(name):
    assert CATALOGS[name].missing() == {}


@pytest.mark.parametrize("name", CATALOGS)
def test_translations_use_the_same_fields(name):
    words = CATALOGS[name]
    default = words.tables[words.default]
    for lang, table in words.tables.items():
        for key, text in table.items():
            assert key in default, f"{lang}: {key} is not in the default table"
            assert _fields(text) == _fields(default[key]), f"{lang}: {key}"


def test_lookup_falls_back_to_the_default_language():
    words = Messages({"en": {"a": "A {n}", "b": "B"}, "fr": {"a": "A fr {n}"}}, default="en")
    assert words("fr")("a", n=2) == "A fr 2" and words("fr")("b") == "B" and words("de")("b") == "B"
    assert words.missing() == {"fr": ["b"]}
    with pytest.raises(ValueError):
        Messages({"fr": {}}, default="en")


def test_a_regional_variant_holds_only_what_differs():
    words = Messages({"en": {"a": "A", "b": "B"}, "fr": {"a": "A fr", "b": "B fr"}, "fr-BE": {"a": "A be"}}, default="en")
    assert words("fr-BE")("a") == "A be" and words("fr-BE")("b") == "B fr" and words("nl-BE")("b") == "B"
    assert words.missing() == {} and words.languages == ("en", "fr")
    t = COMPONENT_WORDS("fr-BE")
    assert "avertissement" in t("now.calm_check", c="19h00") and t("now.today") == "Aujourd’hui"
    assert "vigilance" in COMPONENT_WORDS("fr")("now.calm_check", c="19 h")


def test_france_reads_its_words_from_the_catalogs():
    from wxreport.markets.fr import kind_label, site, storm_pages
    assert kind_label("eau", "fr") == "Pluie, dégât des eaux, inondation"
    assert kind_label("eau", "en") == "Rain, water damage, flooding"
    title, body = site.status_text("building", "en")
    assert title.startswith("Payment received") and "{email}" in body
    assert site.status_text("wait_pay")[0] == "En attente du paiement…"
    assert storm_pages.colour(4) == "rouge" and storm_pages.colour(4, "en") == "red"
    labels = storm_pages.filter_labels("kind", storm_pages.KINDS, "en")
    assert labels["vent"] == f"Gusts {storm_pages.STORM_KMH} km/h+"
    assert storm_pages.filter_labels("period", storm_pages.PERIODS, "fr")["all"] == \
        f"Depuis {storm_pages.HISTORY_FROM.year}"


def test_every_market_is_named_in_every_language():
    for lang, table in MARKET_WORDS.tables.items():
        assert all(f"market.{code}" in table for code in MARKETS), lang
