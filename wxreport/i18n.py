"""Words by key, one table per language, so a market with three languages is three tables, not three arguments.

A table is a Python module <package>/i18n/<lang>.py holding MESSAGES = {key: text}; text may hold {named} fields.
    words = Messages.load("wxreport.report", default="en")
    t = words("fr")
    t("cover.title")                     # the French text, or the default language's while it has none
    t("stations.count", n=3)
tests/test_i18n.py checks that every table has every key of the default one.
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
        tables = {m.name: importlib.import_module(f"{pkg.__name__}.{m.name}").MESSAGES
                  for m in pkgutil.iter_modules(pkg.__path__)}
        return cls(tables, default)

    @property
    def languages(self) -> tuple[str, ...]:
        return tuple(sorted(self.tables))

    def __call__(self, lang: str) -> Callable[..., str]:
        table, fallback = self.tables.get(lang, {}), self.tables[self.default]

        def t(key: str, **fields) -> str:
            text = table.get(key, fallback[key])
            return text.format(**fields) if fields else text
        return t

    def missing(self) -> dict[str, list[str]]:
        """Language → the default table's keys it lacks (empty when complete)."""
        keys = set(self.tables[self.default])
        return {lang: sorted(keys - set(t)) for lang, t in self.tables.items() if keys - set(t)}
