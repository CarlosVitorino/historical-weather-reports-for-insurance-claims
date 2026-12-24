"""What search engines read about the US site: the report as a product, and the US pages in the sitemap."""
from datetime import date

from ... import BRAND
from ...seo import delivery_and_returns
from . import report_pages
from .content import GUIDES, PAGES
from .legal import PATHS as LEGAL_PATHS, UPDATED as LEGAL_UPDATED

SITE_UPDATED = date(2026, 11, 6)   # bump when the home or order page changes meaningfully


def product(base: str, price_cents: int) -> dict:
    """The report as a product. No ratings or reviews: there are none yet, and fake ones break Google's rules."""
    return {"@context": "https://schema.org", "@type": "Product", "@id": f"{base}/#report",
            "name": f"{BRAND} report", "brand": {"@type": "Brand", "name": BRAND},
            "image": f"{base}/static/sample-p1.webp",
            "description": "Historical weather report for one US address and date of loss: measured wind and rain at "
                           "named stations, NWS warnings with a warning-area check, storm reports, NOAA Storm Events, "
                           "radar hail and lightning, each with its distance and direction from the property. PDF.",
            "offers": {"@type": "Offer", "price": f"{price_cents / 100:.2f}", "priceCurrency": "USD",
                       "availability": "https://schema.org/InStock", "url": f"{base}/order",
                       "seller": {"@id": f"{base}/#org"},
                       **delivery_and_returns(base, "US", "USD", "/refunds")}}


def sitemap_entries() -> list[tuple[str, date]]:
    """The US pages that don't depend on data (Storm Reports and warnings are added by the web module)."""
    return [("/", SITE_UPDATED), ("/order", SITE_UPDATED), ("/guides", max(g.updated for g in GUIDES)),
            ("/reports", report_pages.UPDATED),
            *((p.path, p.updated) for p in [*PAGES.values(), *report_pages.PAGES.values()]),
            *((p, LEGAL_UPDATED) for p in LEGAL_PATHS), ("/static/sample-report.pdf", SITE_UPDATED)]
