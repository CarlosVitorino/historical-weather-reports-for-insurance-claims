"""The multi-day report: one address, every day from a first to a last date (1 to 31 days), at one flat price.

What it is for: a claim or a dispute about a stretch of weather rather than one moment. A builder who justifies
delay days, a homeowner who checks them, a leak or damp that built up over a wet fortnight, a storm that ran over
several days. Day by day, at the nearest stations, with each station's distance and direction: lowest and highest
temperature, rain, highest gust; how many days crossed the usual thresholds; the official warnings of the period.

model.py   the report in SI units and UTC, for every market (Period, StationDays, Day)
days.py    hours → one row per local day, with missing never counted as zero
pdf.py     the PDF, in English, French or Dutch, in the market's units
pages.py   the page, the confirm and status steps and the email, in the market's languages
web.py     the routes; each market describes itself with a Spec (markets/<code>/multiday.py)

An order is a multi-day order when its report_type starts with "multi-day" (multi-day-en, multi-day-fr...: the report's
language) and end_date holds the last day; loss_date holds the first.
"""
from datetime import date

from ..config import MULTIDAY   # noqa: F401  (re-exported)

MAX_DAYS = 31
TYPE = "multi-day"


def is_multiday(order: dict | None) -> bool:
    return bool(order) and (order.get("report_type") or "").startswith(TYPE) and bool(order.get("end_date"))


def product_of(order: dict) -> str:
    """The creem product an order is charged through: "" (the market's report) or MULTIDAY."""
    return MULTIDAY if is_multiday(order) else ""


def report_type(lang: str) -> str:
    return f"{TYPE}-{lang}"


def report_lang(order: dict, default: str = "en") -> str:
    rt = order.get("report_type") or ""
    return rt.removeprefix(TYPE + "-") if rt.startswith(TYPE + "-") else default


def days_between(start: date, end: date) -> int:
    """Days covered, both ends included."""
    return (end - start).days + 1


def menu_words(lang: str) -> tuple[str, str]:
    """(name, a few words) for a market's report menu."""
    from ..i18n import Messages
    t = Messages.load(__name__, default="en")(lang)
    return t("name"), t("menu")
