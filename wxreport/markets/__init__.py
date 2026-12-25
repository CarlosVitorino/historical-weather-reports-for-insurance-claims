"""The markets we sell in, by code. Register a new country here; shared code finds it through MARKETS."""
from ..i18n import Messages
from .base import Market
from .be.market import MARKET as BE
from .fr.market import MARKET as FR
from .us.market import MARKET as US

MARKETS: dict[str, Market] = {m.code: m for m in (US, FR, BE)}
WORDS = Messages.load(__name__, default="en")       # market names and the region picker: i18n/<lang>.py
LANGUAGE_NAMES = {"en": "English", "fr": "Français", "nl": "Nederlands"}  # each in its own language, as a language switch shows them


def home_alternates(base: str) -> list[tuple[str, str]]:
    """hreflang links between the home pages of every market and language (the site's main home is x-default)."""
    primary = next(m for m in MARKETS.values() if m.primary)
    return [(h, f"{base}{path}") for m in MARKETS.values() for h, path in m.homes] + \
        [("x-default", f"{base}{primary.homes[0][1]}")]


def of(order: dict) -> Market:
    """The market an order was placed in."""
    return MARKETS[order["market"]]


def home_paths(m: Market) -> dict[str, str]:
    """Language → the market's home page in it: {"fr": "/fr", "en": "/fr/en"}."""
    return {h.split("-")[0]: path for h, path in m.homes}
