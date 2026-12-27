"""What a market is: a country (or territory) we sell reports in, with its own data, pages, words and prices.

Shared code never names a country. It looks the order's market up (MARKETS[order["market"]]) and asks it: how to build
the report, where the order's pages are, what the email says. A new country is a new Market, not a new branch.
"""
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class Market:
    code: str                         # "us", "fr": stored on every order (orders.market) and in settings names
    name: str                         # "United States"
    prefix: str                       # URL prefix of the market's pages: "" (US) or "/fr"
    currency: str                     # ISO 4217, what creem charges in
    languages: tuple[str, ...]        # page languages; the first is the default
    confirm_base: str                 # the order's confirm-and-pay page: <confirm_base>/<id>/<token>
    status_base: str                  # the order's status and download page: <status_base>/<id>/<token>
    # (order row, snapshot folder) → the report context (it carries report_id); then context → PDF bytes
    gather: Callable[[dict, Path], Any]
    render: Callable[[Any], bytes]
    # (order row, matched address, PDF, download link) → a Resend message body without "from"
    report_email: Callable[[dict, str, bytes, str], dict]
    package: str = ""                 # its Python package: <package>.web registers its routes (register(app, ctx))
    homes: tuple[tuple[str, str], ...] = ()   # (hreflang, path) of each language's home page
    private_paths: tuple[str, ...] = ()       # path prefixes search engines must not index (orders, free check)
    primary: bool = False             # the site's main market: `wxreport check` fails while it cannot be paid
    prices_include_tax: bool = False  # the price shown is the price paid (EU consumer rules): creem must not add tax
    # Settings the market needs once it is on sale, beyond its creem product: cfg → (problems, warnings)
    setup_check: Callable[[Any], tuple[list[str], list[str]]] | None = None
    # The report in the common model (wxreport/report): report context → Report, and the units its readers expect
    # (report.sections.IMPERIAL or METRIC). The standard sections print it in any of the market's languages.
    standard: Callable[[Any], Any] | None = None
    units: Any = None

    @property
    def env_suffix(self) -> str:
        """How the market's settings are named: CREEM_PRODUCT_ID (primary market), CREEM_PRODUCT_ID_FR."""
        return "" if self.primary else f"_{self.code.upper()}"

    def confirm_path(self, oid: str, token: str) -> str:
        return f"{self.confirm_base}/{oid}/{token}"

    def status_path(self, oid: str, token: str) -> str:
        return f"{self.status_base}/{oid}/{token}"
