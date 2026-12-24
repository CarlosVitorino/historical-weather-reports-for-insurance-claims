"""The markets we sell in, by code. Register a new country here; shared code finds it through MARKETS."""
from .base import Market
from .fr.market import MARKET as FR
from .us.market import MARKET as US

MARKETS: dict[str, Market] = {m.code: m for m in (US, FR)}


def of(order: dict) -> Market:
    """The market an order was placed in."""
    return MARKETS[order["market"]]
