"""Belgium: reports, pages and data for Belgian addresses (weatherevidence.com/be), in French, Dutch and English.

Everything Belgian lives in this package; shared code reaches it through MARKETS["be"] (market.py).

Data (licences checked on each source's own pages, see README.md):
- RMI / KMI / IRM (Royal Meteorological Institute) open data, CC BY 4.0: the automatic weather stations (AWS,
  10-minute values with 3-second gusts) and the synoptic stations (SYNOP, hourly, with peak gusts per period).
- Addresses: the three regional address services (Flanders: Geolocation API, Brussels: UrbIS, Wallonia: ICAR).
- Map: drawn in the PDF from the province outlines (MeteoAlarm areas, static/warnings/eu/BE.json); no tiles, because
  the NGI's CartoWeb.be is free for non-commercial use only. The browser map uses OpenStreetMap (ODbL).

Belgian fire policies follow the Royal Decree of 24 December 1992 on simple risks: a storm is a peak gust of at least
100 km/h at the nearest RMI station (THRESHOLD_KMH). That station-pinned rule is the report's first answer.
"""
from datetime import date

from ...i18n import Messages

MARKET = "be"
PREFIX = "/be"                  # French (the default language), then /be/nl and /be/en
LANGS = ("fr", "nl", "en")
HOMES = {"fr": "/be", "nl": "/be/nl", "en": "/be/en"}
HREFLANG = {"fr": "fr-BE", "nl": "nl-BE", "en": "en-BE"}
TZ = "Europe/Brussels"
ID_PREFIX = "WEBE"               # report IDs: WEBE-<date>-<12 hex>
RENDER_VERSION = "be-1"          # bump whenever the Belgian report's content or layout changes (part of the ID)
MIN_DATE = date(2004, 1, 1)      # the AWS network's 10-minute series are complete from here (most stations 2002-2004)
THRESHOLD_KMH = 100              # Royal Decree of 24 December 1992: storm = peak gust >= 100 km/h at the nearest station
LOWER_KMH = 80                   # many insurers already pay from here (Assuralia); shown as a second line
NEAR_KM = 30                     # "stations near the address"

WORDS = Messages.load(__name__, default="fr")   # Belgium's words: i18n/fr.py, i18n/nl.py, i18n/en.py

# Each page's address in each language. Keys are the page's role; values are per language.
PATHS = {
    "home": HOMES,
    "order": {"fr": "/be/commande", "nl": "/be/nl/bestellen", "en": "/be/en/order"},
    "check": {"fr": "/be/verifier", "nl": "/be/nl/controleren", "en": "/be/en/check"},
    "method": {"fr": "/be/methode", "nl": "/be/nl/methode", "en": "/be/en/method"},
    "attest": {"fr": "/be/attestation-irm-tempete", "nl": "/be/nl/attest-kmi-storm", "en": "/be/en/rmi-storm-certificate"},
    "terms": {"fr": "/be/conditions", "nl": "/be/nl/voorwaarden", "en": "/be/en/terms"},
    "privacy": {"fr": "/be/confidentialite", "nl": "/be/nl/privacy", "en": "/be/en/privacy"},
    "legal": {"fr": "/be/mentions-legales", "nl": "/be/nl/wettelijke-vermeldingen", "en": "/be/en/legal-notice"},
    "multiday": {"fr": "/be/plusieurs-jours", "nl": "/be/nl/meerdere-dagen", "en": "/be/en/several-days"},
    "guides": {"fr": "/be/guides", "nl": "/be/nl/gidsen", "en": "/be/en/guides"},
    "g_storm100": {"fr": "/be/guides/tempete-100-kmh-assurance", "nl": "/be/nl/gidsen/storm-100-kmu-verzekering",
                   "en": "/be/en/guides/storm-100-kmh-insurance"},
    "g_refused": {"fr": "/be/guides/refus-assurance-tempete", "nl": "/be/nl/gidsen/stormschade-geweigerd",
                  "en": "/be/en/guides/storm-claim-refused"},
    "g_station": {"fr": "/be/guides/station-irm-la-plus-proche", "nl": "/be/nl/gidsen/dichtstbijzijnde-kmi-station",
                  "en": "/be/en/guides/nearest-rmi-station"},
    "storms": {"fr": "/be/tempetes", "nl": "/be/nl/stormen", "en": "/be/en/storms"},
    "warnings": {"fr": "/be/alertes-meteo", "nl": "/be/nl/weerwaarschuwingen", "en": "/be/en/weather-warnings"},
}
REPORT_LANGS = LANGS            # the PDF can be printed in any of the three, whatever the page language


def lang_of(value: str | None) -> str:
    return value if value in LANGS else "fr"


def words(lang: str):
    """t = words(lang); t("home.title") → the text in the page's language."""
    return WORDS(lang_of(lang))


def path(role: str, lang: str) -> str:
    return PATHS[role][lang_of(lang)]


def alt(role: str) -> dict:
    """{lang: address} of one page in every language (hreflang, the language switch)."""
    return dict(PATHS[role])


def report_type(report_lang: str) -> str:
    """The order's report_type: 'be-nl' (part of the snapshot request, so each language has its own report ID)."""
    return f"be-{lang_of(report_lang)}"


def report_lang(report_type_value: str | None) -> str:
    return lang_of((report_type_value or "").removeprefix("be-"))


def price_text(cents: int, lang: str) -> str:
    """'9,99 €' (French and Dutch) or '€9.99' (English)."""
    if lang == "en":
        return f"€{cents // 100}.{cents % 100:02d}"
    return f"{cents // 100},{cents % 100:02d} €" if lang == "fr" else f"€ {cents // 100},{cents % 100:02d}"


def tx(lang: str):
    """t = tx(lang); t("français", "Nederlands", "English") → the page's text. Page prose stays side by side in the
    three languages; the report's words are in the catalogs (i18n/)."""
    i = LANGS.index(lang_of(lang))
    return lambda *texts: texts[i]
