"""What search engines read: structured data (schema.org JSON-LD), sitemap.xml and robots.txt.

Indexed: each market's home page, order page, content pages and sample PDF (the market lists them). Everything personal (orders, status,
downloads) is noindex, and /admin, /api and /webhooks are disallowed.
"""
from datetime import date
from xml.sax.saxutils import escape as xml_escape

from . import BRAND, DOMAIN
from .content import Page


def organization(base: str) -> dict:
    return {"@context": "https://schema.org", "@type": "Organization", "@id": f"{base}/#org", "name": BRAND,
            "url": f"{base}/", "logo": f"{base}/static/apple-touch-icon.png"}


def website(base: str) -> dict:
    return {"@context": "https://schema.org", "@type": "WebSite", "@id": f"{base}/#site", "name": BRAND,
            "alternateName": DOMAIN, "url": f"{base}/", "publisher": {"@id": f"{base}/#org"}}


def delivery_and_returns(base: str, country: str, currency: str, policy_path: str) -> dict:
    """Offer fields Google's merchant listings ask for, stated truthfully for an emailed PDF: no shipping cost, sent
    the same day, and no return once delivered as ordered (a report that fails is redone or refunded: policy_path)."""
    return {"shippingDetails": {"@type": "OfferShippingDetails",
                                "shippingRate": {"@type": "MonetaryAmount", "value": "0", "currency": currency},
                                "shippingDestination": {"@type": "DefinedRegion", "addressCountry": country},
                                "deliveryTime": {"@type": "ShippingDeliveryTime",
                                                 "handlingTime": {"@type": "QuantitativeValue", "minValue": 0,
                                                                  "maxValue": 0, "unitCode": "DAY"},
                                                 "transitTime": {"@type": "QuantitativeValue", "minValue": 0,
                                                                 "maxValue": 0, "unitCode": "DAY"}}},
            "hasMerchantReturnPolicy": {"@type": "MerchantReturnPolicy", "applicableCountry": country,
                                        "returnPolicyCategory": "https://schema.org/MerchantReturnNotPermitted",
                                        "merchantReturnLink": f"{base}{policy_path}"}}


def breadcrumbs(base: str, trail: list[tuple[str, str]]) -> dict:
    return {"@context": "https://schema.org", "@type": "BreadcrumbList",
            "itemListElement": [{"@type": "ListItem", "position": i, "name": name, "item": f"{base}{path}"}
                                for i, (name, path) in enumerate(trail, 1)]}


def article(base: str, page: Page) -> list[dict]:
    parent = [page.parent] if page.parent else [("Guides", "/guides")] if page.guide else []
    trail = [("Home", "/"), *parent, (page.h1, page.path)]
    return [{"@context": "https://schema.org", "@type": "Article", "headline": page.h1,
             "description": page.description, "url": f"{base}{page.path}",
             "dateModified": page.updated.isoformat(), "image": f"{base}/static/sample-p1.webp",
             "author": {"@type": "Organization", "name": BRAND, "url": f"{base}/"},
             "publisher": {"@type": "Organization", "name": BRAND, "url": f"{base}/"}},
            breadcrumbs(base, trail)]


def sitemap(base: str, entries: list[tuple[str, date]], alternates: dict | None = None) -> str:
    """entries: (path, last change) of every page to index, from every market. alternates: path → [(hreflang,
    absolute url)] for pages that have language equivalents."""
    alternates = alternates or {}

    def alt(path: str) -> str:
        return "".join(f'<xhtml:link rel="alternate" hreflang="{h}" href="{xml_escape(u)}"/>'
                       for h, u in alternates.get(path, ()))

    urls = "".join(f"<url><loc>{xml_escape(base + path)}</loc><lastmod>{d.isoformat()}</lastmod>{alt(path)}</url>"
                   for path, d in entries)
    return ('<?xml version="1.0" encoding="UTF-8"?>'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">'
            f'{urls}</urlset>')


def robots(base: str) -> str:
    # /api/warnings.json stays open: the warnings page draws its map and list from it, and Google renders the page.
    return ("User-agent: *\nDisallow: /admin\nAllow: /api/warnings.json\nDisallow: /api/\nDisallow: /webhooks/\n"
            f"\nSitemap: {base}/sitemap.xml\n")
