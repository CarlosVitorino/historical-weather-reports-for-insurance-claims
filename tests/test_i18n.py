"""Every word table has every key of its default language, and every {field} the default text uses."""
from string import Formatter

import pytest

from wxreport.i18n import Messages
from wxreport.markets.fr import WORDS as FR_WORDS
from wxreport.report.sections import WORDS

CATALOGS = {"wxreport.report": WORDS, "wxreport.markets.fr": FR_WORDS}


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
