"""Words by key, one table per language, so a market with three languages is three tables, not three arguments.

A table is a Python module <package>/i18n/<lang>.py holding MESSAGES = {key: text}; text may hold {named} fields.
    words = Messages.load("wxreport.report", default="en")
    t = words("fr")
    t("cover.title")                     # the French text, or the default language's while it has none
    t("stations.count", n=3)
tests/test_i18n.py checks that every table has every key of the default one.

Regional variants: a module named <lang>_<REGION> (fr_BE.py) is the table "fr-BE". It holds only the words that differ
from its language (Belgian French says "avertissement" where France says "vigilance"); every other key falls back to
"fr", then to the default language. Components take the page's locale ("fr-BE") where they take a language.
"""
import importlib
import pkgutil
from collections.abc import Callable


class Messages:
    def __init__(self, tables: dict[str, dict[str, str]], default: str):
        if default not in tables:
            raise ValueError(f"no table for the default language {default!r}")
        self.tables, self.default = tables, default

    @classmethod
    def load(cls, package: str, default: str) -> "Messages":
        pkg = importlib.import_module(f"{package}.i18n")
        tables = {m.name.replace("_", "-"): importlib.import_module(f"{pkg.__name__}.{m.name}").MESSAGES
                  for m in pkgutil.iter_modules(pkg.__path__)}
        return cls(tables, default)

    @property
    def languages(self) -> tuple[str, ...]:
        return tuple(sorted(k for k in self.tables if "-" not in k))

    def __call__(self, lang: str) -> Callable[..., str]:
        """lang: a language ("fr") or a locale ("fr-BE"): its own words, then its language's, then the default's."""
        chain = [self.tables[k] for k in dict.fromkeys((lang, lang.split("-")[0], self.default)) if k in self.tables]

        def t(key: str, **fields) -> str:
            text = next((tb[key] for tb in chain if key in tb), None)
            if text is None:
                raise KeyError(f"no word {key!r} for {lang!r}")
            return text.format(**fields) if fields else text
        return t

    def missing(self) -> dict[str, list[str]]:
        """Language → the default table's keys it lacks (empty when complete). A regional variant lacks none: it
        holds only what differs."""
        keys = set(self.tables[self.default])
        return {lang: sorted(keys - set(t)) for lang, t in self.tables.items() if "-" not in lang and keys - set(t)}
