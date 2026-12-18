"""France: reports, pages and data for French addresses (weatherevidence.com/fr).

Everything French lives in this package so the US product and its pages stay exactly as they are. Shared pieces:
the snapshot store (determinism), the order store and fulfilment, creem payments and the PDF primitives.

Data: Météo-France public data (hourly station observations, Licence Ouverte / Etalab 2.0), the national address
service (Base Adresse Nationale via the Géoplateforme) and Géorisques (arrêtés de catastrophe naturelle).
"""
from datetime import date

MARKET = "fr"
PREFIX = "/fr"
TZ = "Europe/Paris"
REPORT_TYPE = "fr-tempete"          # stored in orders.report_type; the "fr-" prefix routes fulfilment here
PRODUCT_FR = "Relevé météo Weather Evidence"
ID_PREFIX_FR = "WEF"                # report IDs: WEF-<date>-<12 hex>
# Hourly station data on meteo.data.gouv.fr is complete for this period; earlier dates are not sold yet.
MIN_DATE = date(2000, 1, 1)
# Bump whenever the French report's content or layout changes (part of the report ID).
RENDER_VERSION = "fr-5"

# Contract thresholds most French home policies use for "tempête" (wind), in km/h. Policies differ: the report shows
# the measured values against both and says that the policy's own definition decides.
THRESHOLDS_KMH = (100, 80)
NEAR_KM_DEFAULT = 30     # "stations near the address" in the short answer


# Claim types. Every report holds all the data; the claim type only decides what page 1 puts first.
# (slug, label on the order form, the phenomena in the order page 1 shows them)
KINDS = {
    "tempete": ("Tempête, coup de vent", ("vent", "orage", "pluie", "vigilance", "froid", "visibilite", "catnat")),
    "grele": ("Grêle, orage", ("orage", "vent", "pluie", "vigilance", "froid", "visibilite", "catnat")),
    "eau": ("Pluie, dégât des eaux, inondation", ("pluie", "vigilance", "catnat", "orage", "vent", "froid",
                                                  "visibilite")),
    "gel": ("Gel, neige, canalisations gelées", ("froid", "vigilance", "pluie", "vent", "orage", "visibilite",
                                                 "catnat")),
    "route": ("Accident de la route (verglas, brouillard, pluie)", ("visibilite", "froid", "pluie", "vent", "orage",
                                                                    "vigilance", "catnat")),
    "autre": ("Autre, ou je ne sais pas", ("vent", "pluie", "orage", "froid", "visibilite", "vigilance", "catnat")),
}
DEFAULT_KIND = "autre"


def kind_of(report_type: str | None) -> str:
    """'fr-grele' → 'grele'; anything unknown → the general report."""
    k = (report_type or "").removeprefix("fr-")
    return k if k in KINDS else DEFAULT_KIND


def is_fr(report_type: str | None) -> bool:
    return bool(report_type) and report_type.startswith("fr-")


def price_label(cents: int) -> str:
    """999 → '9,99 €' (French format)."""
    return f"{cents // 100},{cents % 100:02d} €"


# The France edition also reads in English (/fr/en), for English speakers with a French address. Same report (in
# French: it goes to a French insurer), same order flow. Every public page has its English twin (EN_PATHS below).
LANGS = ("fr", "en")
EN_PREFIX = "/fr/en"
# English names of the claim types, for the order form and the confirm page.
KINDS_EN = {"tempete": "Storm, high wind", "grele": "Hail, thunderstorm", "eau": "Rain, water damage, flooding",
            "gel": "Frost, snow, frozen pipes", "route": "Road accident (ice, fog, rain)",
            "autre": "Other, or not sure"}


def lang_of(value: str | None) -> str:
    return value if value in LANGS else "fr"


def tr(lang: str):
    """t = tr(lang); t("français", "English") → the text for the page's language."""
    return (lambda fr, en: en) if lang == "en" else (lambda fr, en: fr)


def home(lang: str) -> str:
    return EN_PREFIX if lang == "en" else PREFIX


def order_path(lang: str) -> str:
    return f"{EN_PREFIX}/order" if lang == "en" else f"{PREFIX}/commande"


def price_text(cents: int, lang: str) -> str:
    """The price as each language writes it: '9,99 €' or '€9.99'."""
    return f"€{cents // 100}.{cents % 100:02d}" if lang == "en" else price_label(cents)


def kind_label(kind: str, lang: str) -> str:
    return KINDS_EN[kind] if lang == "en" else KINDS[kind][0]


# The English address of each French page (hreflang pairs, the header's language switch, links on English pages).
GUIDE_SLUGS_EN = {
    "certificat-intemperie": "weather-certificate",
    "tempete-100-km-h-assurance": "storm-100-kmh-insurance",
    "refus-assurance-tempete": "storm-claim-denied",
    "station-meteo-la-plus-proche": "nearest-weather-station",
    "historique-meteo-date": "past-weather-on-a-date",
    "grele-assurance-preuve": "hail-damage-proof",
    "gel-canalisations-assurance": "frozen-pipes-insurance",
    "pluie-degat-des-eaux-inondation": "heavy-rain-water-damage-flooding",
    "fuite-toiture-forte-pluie-assurance": "roof-leak-heavy-rain-insurance",
    "vigilance-orange-rouge-assurance": "orange-red-weather-warning",
    "accident-verglas-brouillard-meteo": "road-accident-ice-fog-weather",
}
STORMS = {"fr": f"{PREFIX}/tempetes", "en": f"{EN_PREFIX}/storms"}
EN_PATHS = {
    f"{PREFIX}/methodologie": f"{EN_PREFIX}/method",
    f"{PREFIX}/guides": f"{EN_PREFIX}/guides",
    **{f"{PREFIX}/guides/{fr}": f"{EN_PREFIX}/guides/{en}" for fr, en in GUIDE_SLUGS_EN.items()},
    f"{PREFIX}/cgv": f"{EN_PREFIX}/terms",
    f"{PREFIX}/confidentialite": f"{EN_PREFIX}/privacy",
    f"{PREFIX}/mentions-legales": f"{EN_PREFIX}/legal-notice",
}
FR_PATHS = {en: fr for fr, en in EN_PATHS.items()}


def link(fr_path: str, lang: str) -> str:
    """A French page's address in the page's language: /fr/cgv → /fr/en/terms, /fr/tempetes/x → /fr/en/storms/x."""
    if lang != "en":
        return fr_path
    path, sep, rest = fr_path.partition("#") if "#" in fr_path else fr_path.partition("?")
    if path in EN_PATHS:
        return EN_PATHS[path] + sep + rest
    if path == STORMS["fr"] or path.startswith(STORMS["fr"] + "/"):
        return STORMS["en"] + path[len(STORMS["fr"]):] + sep + rest
    return fr_path


def pair(path: str) -> dict:
    """{"fr": …, "en": …} for a page given by either of its addresses."""
    if path in FR_PATHS:
        return {"fr": FR_PATHS[path], "en": path}
    if path == STORMS["en"] or path.startswith(STORMS["en"] + "/"):
        return {"fr": STORMS["fr"] + path[len(STORMS["en"]):], "en": path}
    return {"fr": path, "en": link(path, "en")}
