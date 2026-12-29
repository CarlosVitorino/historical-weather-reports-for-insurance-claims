"""What a market tells the multi-day report about itself: where its data comes from, how it finds an address, and how
its pages look. One Spec per market, in markets/<code>/multiday.py; shared code never names a country."""
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

from ..report.sections import Units


class AddressNotFound(Exception):
    pass


class AddressServiceDown(Exception):
    pass


class OutsideMarket(Exception):
    pass


@dataclass(frozen=True)
class Located:
    lat: float
    lon: float
    matched: str              # the address as the market's geocoder matched it
    area: str = ""            # county, commune...: shown under it on the confirm page
    tz: str = "UTC"
    method: str = ""


@dataclass(frozen=True)
class Spec:
    market: str                                   # Market.code
    langs: tuple[str, ...]                        # page languages, the first the default
    paths: dict[str, str]                         # the page in each language
    min_date: date
    units: Units
    # (snapshot folder, address, lat, lon) → Located; raises AddressNotFound, AddressServiceDown or OutsideMarket
    locate: Callable[[Path, str, float | None, float | None], Located]
    # (order, snapshot folder) → Period; the PDF is printed in report_langs[...] the buyer chose
    gather: Callable[[dict, Path], Any]
    # (request, lang, title, body, **kw) → the market's page shell (header, menu, footer) around body
    shell: Callable[..., Any]
    price_text: Callable[[int, str], str]         # (cents, lang) → "$29.99", "29,99 €"
    report_langs: tuple[str, ...] = ("en",)
    warnings: bool = True                         # the market's report reads official warnings
    eu: bool = False                              # prices include VAT; a withdrawal waiver is ticked before paying
    consent: dict[str, str] = field(default_factory=dict)       # lang → the waiver's words
    consent_error: dict[str, str] = field(default_factory=dict)
    consent_event: tuple[str, str] = ("", "")
    terms: dict[str, str] = field(default_factory=dict)          # lang → terms of sale
    checkout_path: str = "checkout"               # what the market's order steps call the pay step
    map_cfg: Callable[[str], str] | None = None   # lang → static/order.js's data-cfg (escaped JSON), if the market has one
    single: dict[str, str] = field(default_factory=dict)         # lang → the market's one-day report page
    single_price: Callable[[Any, str], str] | None = None        # (cfg, lang) → that report's price
    sources: str = ""                             # the public sources, named in the email
    # The page's market-specific words, per page language: who buys the report and why (title, who, text), the other
    # ways to get the same data (name, cost and time, text), the public sample's story (static/multiday/samples.json
    # holds its figures; scripts/multiday_sample.py builds it) and the names of the public sources.
    uses: dict[str, tuple[tuple[str, str, str], ...]] = field(default_factory=dict)
    others: dict[str, tuple[tuple[str, str, str], ...]] = field(default_factory=dict)
    story: dict[str, str] = field(default_factory=dict)
    source_names: str = ""
    lat_ph: str = "48.39040"
    lon_ph: str = "-4.48610"

    def render(self, period, order: dict) -> bytes:
        from . import report_lang
        from .pdf import render
        lang = report_lang(order, self.report_langs[0])
        return render(period, lang if lang in self.report_langs else self.report_langs[0], self.units, self.warnings)

    def lang_of(self, value: str | None) -> str:
        return value if value in self.langs else self.langs[0]
