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
RENDER_VERSION = "fr-4"

# Contract thresholds most French home policies use for "tempête" (wind), in km/h. Policies differ: the report shows
# the measured values against both and says that the policy's own definition decides.
THRESHOLDS_KMH = (100, 80)
NEAR_KM_DEFAULT = 30     # "stations near the address" in the short answer


# Claim types. Every report holds all the data; the claim type only decides what page 1 puts first.
# (slug, label on the order form, the phenomena in the order page 1 shows them)
KINDS = {
    "tempete": ("Tempête, coup de vent", ("vent", "orage", "pluie", "vigilance", "froid", "visibilite", "catnat")),
    "grele": ("Grêle, orage, foudre", ("orage", "vent", "pluie", "vigilance", "froid", "visibilite", "catnat")),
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
