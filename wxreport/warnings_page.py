"""The weather warnings pages of every site: official warnings on a map and a list.

Each site opens on its own country (/warnings the US, /fr/alertes-meteo France, /be/alertes-meteo Belgium); Europe and
the US are one tab away under it (/fr/alertes-meteo/europe, /be/alertes-meteo/etats-unis...), then each country and state.

The page is a shell: static/warnings.js draws the map and the list from /api/warnings.json. The shell carries a
plain list of the strongest warnings too, for readers without JavaScript and for search engines; with JavaScript a
skeleton shows in its place until the map is drawn.
"""
import json
import re
import unicodedata
from datetime import date, datetime, timezone
from functools import lru_cache
from html import escape
from urllib.parse import parse_qsl, urlencode

from .assets import STATIC, asset
from .wxwarnings import COUNTRIES, STATES

US_PATH = "/warnings"
FR_PATH = "/fr/alertes-meteo"
API_PATH = "/api/warnings.json"
SEG = {"en": {"us": "us", "eu": "europe"}, "fr": {"us": "etats-unis", "eu": "europe"},
       "nl": {"us": "verenigde-staten", "eu": "europa"}}
HOME = {"us": "", "fr": "FR", "be": "BE"}     # the European country a site opens on ("": the whole US)
# The Belgian site's pages (wxreport/markets/be), in French, Dutch and English.
BE_PATHS = {"fr": "/be/alertes-meteo", "nl": "/be/nl/weerwaarschuwingen", "en": "/be/en/weather-warnings"}
ORDER = {"us": "/order", "fr": {"fr": "/fr/commande", "en": "/fr/en/order"},
         "be": {"fr": "/be/commande", "nl": "/be/nl/bestellen", "en": "/be/en/order"}}
LOCALES = {("en", ""): "en-US", ("fr", ""): "fr-FR", ("fr", "be"): "fr-BE", ("nl", "be"): "nl-BE", ("en", "be"): "en-BE"}


def slugify(name: str) -> str:
    ascii_ = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", ascii_.lower()).strip("-")


# Country names in Dutch, for the Belgian site's Dutch page (COUNTRIES has English and French).
NL_COUNTRIES = {
    "AT": "Oostenrijk", "BA": "Bosnië en Herzegovina", "BE": "België", "BG": "Bulgarije", "CH": "Zwitserland",
    "CY": "Cyprus", "CZ": "Tsjechië", "DE": "Duitsland", "DK": "Denemarken", "EE": "Estland", "ES": "Spanje",
    "FI": "Finland", "FR": "Frankrijk", "GB": "Verenigd Koninkrijk", "GR": "Griekenland", "HR": "Kroatië",
    "HU": "Hongarije", "IE": "Ierland", "IL": "Israël", "IS": "IJsland", "IT": "Italië", "LT": "Litouwen",
    "LU": "Luxemburg", "LV": "Letland", "MD": "Moldavië", "ME": "Montenegro", "MK": "Noord-Macedonië", "MT": "Malta",
    "NL": "Nederland", "NO": "Noorwegen", "PL": "Polen", "PT": "Portugal", "RO": "Roemenië", "RS": "Servië",
    "SE": "Zweden", "SI": "Slovenië", "SK": "Slowakije",
}


def country_name(c: tuple, lang: str) -> str:
    return c[2] if lang == "fr" else NL_COUNTRIES.get(c[0], c[1]) if lang == "nl" else c[1]


def region_name(tab: str, code: str, lang: str) -> str:
    if tab == "us":
        return STATES[code]
    c = next(c for c in COUNTRIES.values() if c[0] == code)
    return country_name(c, lang)


def region_codes(tab: str) -> list[str]:
    return sorted(STATES) if tab == "us" else sorted(c[0] for c in COUNTRIES.values())


def site_of(lang: str, market: str = "") -> str:
    """The site a page is on; without one, the French site for French and the US site for English."""
    return market or {"fr": "fr", "nl": "be"}.get(lang, "us")


def home_path(lang: str, market: str = "") -> str:
    market = site_of(lang, market)
    return BE_PATHS[lang] if market == "be" else FR_PATH if market == "fr" else US_PATH


def hub_path(lang: str, tab: str, market: str = "") -> str:
    """All of Europe or all of the US on one map: /warnings (the US site's own home), /fr/alertes-meteo/europe..."""
    base = home_path(lang, market)
    return base if tab == "us" and site_of(lang, market) == "us" else f"{base}/{SEG[lang][tab]}"


def region_path(lang: str, tab: str, code: str, market: str = "") -> str:
    """/warnings/us/california, /fr/alertes-meteo/europe/espagne; a site's own country is its home page."""
    base = home_path(lang, market)
    if tab == "eu" and code == HOME[site_of(lang, market)]:
        return base
    return f"{base}/{SEG[lang][tab]}/{slugify(region_name(tab, code, lang))}"


def tab_from_path(lang: str, seg: str) -> str | None:
    return next((t for t, sg in SEG[lang].items() if sg == seg), None)


def old_tab_url(lang: str, query: str) -> str | None:
    """Where an address from before the tabs had their own pages (?tab=us) leads now."""
    q = parse_qsl(query)
    tab = dict(q).get("tab")
    if tab not in ("us", "eu"):
        return None
    rest = urlencode([(k, v) for k, v in q if k != "tab"])
    return hub_path(lang, tab) + (f"?{rest}" if rest else "")


def region_from_path(lang: str, seg: str, slug: str) -> tuple[str, str] | None:
    tab = tab_from_path(lang, seg)
    if not tab:
        return None
    code = next((c for c in region_codes(tab) if slugify(region_name(tab, c, lang)) == slug), None)
    return (tab, code) if code else None


def all_region_paths(lang: str) -> list[str]:
    return [region_path(lang, tab, c) for tab in ("us", "eu") for c in region_codes(tab)]


def sitemap_part(base: str, lang: str, state: dict) -> tuple[list[tuple[str, date]], dict]:
    """The US or French site's warnings page for the sitemap (no hreflang: one is the US, the other France). The Europe,
    US, state and country pages are noindex (docs/warnings.md, Search engines). lastmod is when the warnings in force
    last changed, not the time of the last fetch."""
    changed = state.get("changed") or state.get("updated")
    day = date.fromisoformat(changed[:10]) if changed else datetime.now(timezone.utc).date()
    return [(home_path(lang), day)], {}


HAZARDS = {
    "en": {"wind": "Wind", "rain": "Heavy rain", "storm": "Thunderstorm / hail", "snow": "Snow and ice",
           "cold": "Extreme cold", "heat": "Heat", "flood": "Flood", "coastal": "Coastal", "fog": "Fog",
           "fire": "Fire risk", "other": "Other"},
    "fr": {"wind": "Vent", "rain": "Fortes pluies", "storm": "Orages / grêle", "snow": "Neige et verglas",
           "cold": "Grand froid", "heat": "Canicule", "flood": "Inondation", "coastal": "Littoral", "fog": "Brouillard",
           "fire": "Feux de forêt", "other": "Autre"},
    "nl": {"wind": "Wind", "rain": "Zware regen", "storm": "Onweer / hagel", "snow": "Sneeuw en ijzel",
           "cold": "Strenge koude", "heat": "Hitte", "flood": "Overstroming", "coastal": "Kust", "fog": "Mist",
           "fire": "Brandgevaar", "other": "Andere"},
}
LEVELS = {
    "en": {"eu": {2: "Yellow", 3: "Orange", 4: "Red"}, "us": {2: "Advisory / Watch", 3: "Warning", 4: "Extreme"}},
    "fr": {"eu": {2: "Jaune", 3: "Orange", 4: "Rouge"}, "us": {2: "Avis / veille", 3: "Alerte", 4: "Extrême"}},
    "nl": {"eu": {2: "Geel", 3: "Oranje", 4: "Rood"}, "us": {2: "Advies / waakzaamheid", 3: "Waarschuwing", 4: "Extreem"}},
}

# The page in Dutch (Belgian site): each English string of strings() and page(), in Dutch.
NL = {
    "Active and upcoming": "Nu en binnenkort", "Advisory+": "Advies+", "All": "Alle", "All areas": "Alle zones",
    "All countries": "Alle landen", "All days": "Alle dagen", "All states": "Alle staten",
    "By NWS warning zone · click a state to see its warnings": "Per NWS-zone · klik op een staat voor de waarschuwingen",
    "By country · click one to see its warnings": "Per land · klik op een land voor de waarschuwingen",
    "Clear all": "Alles wissen", "Click an area to list only its warnings": "Klik op een zone om alleen die waarschuwingen te tonen",
    "Close": "Sluiten", "Coming": "Komend", "Countries": "Landen", "Details": "Details", "Done": "Klaar",
    "Ended": "Afgelopen", "Ended (last 3 days)": "Afgelopen (3 dagen)", "Ended in the last 3 days": "Afgelopen in de laatste 3 dagen",
    "Europe": "Europa", "Extreme": "Extreem", "Filters": "Filters", "Hazard": "Fenomeen", "List": "Lijst",
    "Loading the map…": "Kaart laden…", "Map": "Kaart", "Map of Europe": "Kaart van Europa",
    "Map of the US": "Kaart van de VS", "Map of the warning areas": "Kaart van de waarschuwingszones",
    "Map of warnings in Europe by country": "Kaart van de waarschuwingen in Europa per land",
    "Map of warnings in the US by zone": "Kaart van de waarschuwingen in de VS per zone",
    "Minimum level": "Minimumniveau", "No ended warnings match these filters.": "Geen afgelopen waarschuwingen voor deze filters.",
    "No fresh update for: {list}.": "Geen recente update voor: {list}.", "No match": "Geen resultaat",
    "No warnings": "Geen waarschuwingen", "No warnings match these filters.": "Geen waarschuwingen voor deze filters.",
    "Official text": "Officiële tekst", "Orange+": "Oranje+", "Record of that day": "Rapport van die dag", "Red": "Rood",
    "Remove": "Verwijderen", "Search a country": "Zoek een land", "Search a state": "Zoek een staat",
    "See the list ({n})": "Bekijk de lijst ({n})", "See {n} warnings": "Bekijk {n} waarschuwingen",
    "Show more ({n} left)": "Meer tonen (nog {n})", "States": "Staten",
    "The NWS is not answering: showing the warnings from the last successful update.":
        "De NWS antwoordt niet: waarschuwingen van de laatste geslaagde update.",
    "The warnings could not be loaded. Please try again in a few minutes.":
        "De waarschuwingen konden niet worden geladen. Probeer het over enkele minuten opnieuw.",
    "Time zone": "Tijdzone", "Times in": "Uren:", "Times in {tz}": "Uren in {tz}", "Today": "Vandaag", "Tomorrow": "Morgen",
    "United States": "Verenigde Staten", "Updated {t}": "Bijgewerkt {t}", "View": "Weergave", "Warning+": "Waarschuwing+",
    "When": "Wanneer", "Yellow+": "Geel+", "Your time: {tz}": "Uw tijd: {tz}", "and up": "en hoger", "from": "van",
    "highest:": "hoogste:", "issued": "uitgegeven", "to": "tot", "until": "tot", "{n} selected": "{n} geselecteerd",
    "Warnings that ended in the last 3 days (orange and red, and all of France's). For an address in France, the report "
    "shows what was actually measured that day.":
        "Afgelopen waarschuwingen van de laatste 3 dagen (oranje en rood, en alle Franse en Belgische). Voor een adres in "
        "België of Frankrijk toont het rapport wat er die dag echt is gemeten.",
    "Warnings that ended in the last 3 days. The report shows what was actually measured and reported at an address that "
    "day.": "Afgelopen waarschuwingen van de laatste 3 dagen. Het rapport toont wat er die dag op een adres echt is "
            "gemeten en gemeld.",
    "{n} warning": "{n} waarschuwing", "{n} warnings": "{n} waarschuwingen", "{n}d": "{n} d",
}


def _t(lang: str):
    """t(french, english) → the text in the page's language (Dutch from NL, keyed by the English)."""
    if lang == "fr":
        return lambda f, e: f
    if lang == "nl":
        return lambda f, e: NL.get(e, e)
    return lambda f, e: e


def tx3(lang: str, fr: str, nl: str, en: str) -> str:
    return {"fr": fr, "nl": nl}.get(lang, en)


def strings(lang: str, market: str = "") -> dict:
    fr = lang == "fr"
    t = _t(lang)
    return {
        "hazards": HAZARDS[lang], "levels": LEVELS[lang],
        "regions": {"eu": {c[0]: country_name(c, lang) for c in COUNTRIES.values()}, "us": dict(STATES)},
        "views": {"active": t("En cours et à venir", "Active and upcoming"), "ended": t("Terminées (3 jours)", "Ended (last 3 days)")},
        "when": t("Quand", "When"),
        "whens": {"today": t("Aujourd'hui", "Today"), "tomorrow": t("Demain", "Tomorrow"), "all": t("Tous les jours", "All days"),
                  "past": t("Terminées ces 3 derniers jours", "Ended in the last 3 days"), "ended": t("Terminées", "Ended")},
        "lvShort": {"eu": {2: t("Jaune+", "Yellow+"), 3: t("Orange+", "Orange+"), 4: t("Rouge", "Red")},
                    "us": {2: t("Avis+", "Advisory+"), 3: t("Alerte+", "Warning+"), 4: t("Extrême", "Extreme")}},
        "coming": t("À venir", "Coming"), "allShort": t("Tous", "All"), "nDays": t("{n} j", "{n}d"),
        "areaMapLabel": t("Carte des zones d'alerte", "Map of the warning areas"),
        "areaHint": t("Cliquez sur une zone pour n'afficher que ses alertes", "Click an area to list only its warnings"),
        "allAreas": t("Toutes les zones", "All areas"),
        "back": {"eu": t("Carte de l'Europe", "Map of Europe"), "us": t("Carte des États-Unis", "Map of the US")},
        "paths": {tab: {c: region_path(lang, tab, c, market) for c in region_codes(tab)} for tab in ("us", "eu")},
        "hubs": {tab: hub_path(lang, tab, market) for tab in ("us", "eu")},
        "locale": LOCALES.get((lang, market), LOCALES[(lang if lang in ("fr", "en") else "en", "")]),
        "until": t("jusqu'à", "until"), "starts": t("à partir de", "from"), "official": t("Texte officiel", "Official text"),
        "details": t("Détails", "Details"),
        "pick": {"all": {"eu": t("Tous les pays", "All countries"), "us": t("Tous les États", "All states")},
                 "some": t("{n} sélectionné(s)", "{n} selected"),
                 "title": {"eu": t("Pays", "Countries"), "us": t("États", "States")},
                 "search": {"eu": t("Chercher un pays", "Search a country"), "us": t("Chercher un État", "Search a state")},
                 "clear": t("Tout effacer", "Clear all"), "done": t("Valider", "Done")},
        "hint": {"eu": t("Par pays · cliquez pour voir ses alertes", "By country · click one to see its warnings"),
                 "us": t("Par zone d'alerte NWS · cliquez sur un État", "By NWS warning zone · click a state to see its warnings")},
        "mapLabel": {"eu": t("Carte des alertes en Europe par pays", "Map of warnings in Europe by country"),
                     "us": t("Carte des alertes aux États-Unis par zone", "Map of warnings in the US by zone")},
        "endNote": {
            "eu": t("Alertes terminées ces 3 derniers jours (orange et rouge, toutes celles de France). Pour une adresse "
                    "en France, le relevé montre ce qui a réellement été mesuré ce jour-là.",
                    "Warnings that ended in the last 3 days (orange and red, and all of France's). For an address in "
                    "France, the report shows what was actually measured that day."),
            "fr": tx3(lang, "Alertes terminées ces 3 derniers jours. Pour une adresse en France, le relevé montre ce qui a "
                      "réellement été mesuré ce jour-là.",
                      "Afgelopen waarschuwingen van de laatste 3 dagen. Voor een adres in Frankrijk toont het rapport wat "
                      "er die dag echt is gemeten.",
                      "Warnings that ended in the last 3 days. For an address in France, the report shows what was "
                      "actually measured that day."),
            "be": tx3(lang, "Alertes terminées ces 3 derniers jours. Pour une adresse en Belgique, le relevé montre les "
                      "rafales réellement mesurées par l'IRM ce jour-là.",
                      "Afgelopen waarschuwingen van de laatste 3 dagen. Voor een adres in België toont het rapport de "
                      "windstoten die het KMI die dag echt heeft gemeten.",
                      "Warnings that ended in the last 3 days. For an address in Belgium, the report shows the gusts the "
                      "RMI actually measured that day."),
            "us": t("Alertes terminées ces 3 derniers jours. Le rapport montre ce qui a réellement été mesuré et "
                    "signalé à une adresse ce jour-là.",
                    "Warnings that ended in the last 3 days. The report shows what was actually measured and reported "
                    "at an address that day.")},
        "filters": t("Filtres", "Filters"), "close": t("Fermer", "Close"), "show": t("Affichage", "View"),
        "mode": {"map": t("Carte", "Map"), "list": t("Liste", "List")},
        "hazard": t("Phénomène", "Hazard"), "level": t("Niveau minimum", "Minimum level"), "andUp": t("et plus", "and up"),
        "seeResults": t("Voir {n} alertes", "See {n} warnings"), "seeList": t("Voir la liste ({n})", "See the list ({n})"),
        "order": {"us": ORDER["us"], "fr": ORDER["fr"]["fr" if fr else "en"], "be": ORDER["be"].get(lang, ORDER["be"]["en"])},
        "report": t("Relevé de ce jour-là", "Record of that day"),
        "from": t("du", "from"), "to": t("au", "to"), "ended": t("Terminée", "Ended"), "issued": t("émise", "issued"),
        "times": t("Heures en {tz}", "Times in {tz}"), "timesIn": t("Heures :", "Times in"), "tzPick": t("Fuseau horaire", "Time zone"),
        "tzMine": t("Votre heure : {tz}", "Your time: {tz}"), "tzGroups": {"us": t("États-Unis", "United States"), "eu": t("Europe", "Europe")}, "count": t("{n} alertes", "{n} warnings"), "countOne": t("{n} alerte", "{n} warning"),
        "highest": t("niveau max :", "highest:"), "noneHere": t("Aucune alerte", "No warnings"),
        "remove": t("Retirer", "Remove"), "none": t("Aucun résultat", "No match"),
        "more": t("Afficher plus ({n} restantes)", "Show more ({n} left)"),
        "empty": t("Aucune alerte ne correspond à ces filtres.", "No warnings match these filters."),
        "emptyEnded": t("Aucune alerte terminée ne correspond à ces filtres.", "No ended warnings match these filters."),
        "loading": t("Chargement de la carte…", "Loading the map…"),
        "updated": t("Mis à jour {t}", "Updated {t}"),
        "failed": t("Les alertes n'ont pas pu être chargées. Réessayez dans quelques minutes.",
                    "The warnings could not be loaded. Please try again in a few minutes."),
        "stale": {"us": t("Le NWS ne répond pas : alertes de la dernière mise à jour réussie.",
                          "The NWS is not answering: showing the warnings from the last successful update."),
                  "eu": t("Pas de mise à jour récente pour : {list}.", "No fresh update for: {list}.")},
    }


CSS = """<style>
.wn-head{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:12px}
.wn-eyebrow{margin:0}
.wn-head h1{margin:4px 0 0}
.wn-short{display:none}
.wn-tabs{display:inline-flex;background:#e8ecf1;border-radius:var(--r-sm);padding:4px;gap:4px}
.wn-tabs a{padding:8px 18px;border-radius:var(--r-xs);font-weight:600;color:var(--muted);text-decoration:none;white-space:nowrap}
.wn-tabs a:hover{color:var(--ink)}
.wn-tabs a.on{background:#fff;color:var(--ink);box-shadow:0 1px 3px rgba(0,0,0,.1)}
.wn-ic{width:17px;height:17px;flex:none;fill:none;stroke:currentColor;stroke-width:1.9;stroke-linecap:round;stroke-linejoin:round}
.wn-lv{display:inline-block;width:10px;height:10px;border-radius:3px;flex:none;background:#e6ebf0}
.wn-lv.k2{background:#f5cc3d}.wn-lv.k3{background:#f08a24}.wn-lv.k4{background:#c8372d}
.wn-layout{display:grid;grid-template-columns:292px 1fr;gap:28px;margin-top:20px;align-items:start}
.wn-side{position:sticky;top:76px;max-height:calc(100vh - 92px);overflow:auto;padding-right:14px;scrollbar-width:thin;scrollbar-color:#cfd7e0 transparent}
.wn-side::-webkit-scrollbar{width:6px}.wn-side::-webkit-scrollbar-thumb{background:#cfd7e0;border-radius:var(--r-xs)}
.wn-regions{scrollbar-width:thin;scrollbar-color:#cfd7e0 transparent;padding-right:6px}
.wn-side h4{font:600 .72rem/1.3 var(--sans);text-transform:uppercase;letter-spacing:.07em;color:var(--muted);margin:var(--sg,14px) 0 6px;display:flex;justify-content:space-between;align-items:center}
.wn-side h4:first-of-type{margin-top:0}
.wn-sideh,.wn-sidef,.wn-mbar{display:none}
.wn-seg{display:flex;background:#e8ecf1;border-radius:var(--r-sm);padding:3px;gap:3px;margin:0 0 8px}
.wn-seg button{flex:1 1 auto;border:0;background:none;padding:6px 8px;white-space:nowrap;border-radius:var(--r-xs);font:inherit;font-size:.88rem;font-weight:600;color:var(--muted);cursor:pointer}
.wn-seg button.on{background:#fff;color:var(--ink);box-shadow:0 1px 3px rgba(0,0,0,.1)}
.wn-days{display:grid;gap:4px;margin:0 0 6px}
.wn-days button{border:1px solid var(--rule);background:#fff;border-radius:var(--r-sm);padding:7px 0;font:inherit;cursor:pointer;display:flex;flex-direction:column;align-items:center;line-height:1.15;color:var(--ink);min-width:0}
.wn-days button b{font-size:1.02rem;font-weight:650}.wn-days button small{font-size:.68rem;color:var(--faint);white-space:nowrap;overflow:hidden;max-width:100%}
.wn-days button small:first-child{text-transform:uppercase;letter-spacing:.03em;font-weight:600;color:var(--muted)}
.wn-days button:hover{border-color:#b7c2cf}.wn-days button.zero{opacity:.5}
.wn-days button.today{box-shadow:inset 0 3px 0 var(--amber)}
.wn-days button.on{background:var(--navy-800);border-color:var(--navy-800);color:#fff}.wn-days button.on small{color:#c9d4e1}
.wn-wtabs{display:flex;gap:16px;border-bottom:1px solid var(--rule);margin:0 0 8px}
.wn-wtabs button{border:0;background:none;padding:0 0 6px;font:inherit;font-size:.86rem;font-weight:500;color:var(--muted);cursor:pointer}
.wn-wtabs button.on{color:var(--ink);font-weight:650;box-shadow:inset 0 -2px 0 var(--navy-800)}.wn-wtabs button:hover{color:var(--ink)}
.wn-days .wn-dall b{font-size:.8rem;padding:1px 0}
.wn-days button.past{background:#f1f3f6;border-style:dashed;color:var(--muted)}
.wn-days button.past.on{background:#5b6675;border-color:#5b6675;border-style:solid;color:#fff}.wn-days button.past.on small{color:#e3e7ec}
.wn-hz{display:grid;grid-template-columns:1fr;column-gap:10px}
.wn-hz .wn-opt{font-size:.86rem;min-width:0}.wn-hz .wn-opt span:not(.n){white-space:nowrap;overflow:hidden;text-overflow:ellipsis;min-width:0}
.wn-hz .wn-opt input{display:none}.wn-hz .wn-opt{border-radius:var(--r-xs);padding:var(--hp,4px) 6px}.wn-hz .wn-opt.on{background:#e8ecf1;color:var(--ink);font-weight:600}
.wn-hz .wn-opt:hover{background:#f0f3f6}
.wn-lvseg button{display:inline-flex;align-items:center;justify-content:center;gap:4px;font-size:.76rem;padding:6px 3px}
.wn-opt{display:flex;gap:8px;align-items:center;padding:4px 2px;font-size:.9rem;cursor:pointer;color:var(--body)}
.wn-opt input{margin:0;accent-color:var(--ink)}.wn-opt .wn-ic{color:var(--navy-800,#12263f)}
.wn-opt .n{margin-left:auto;color:var(--faint);font-variant-numeric:tabular-nums;font-size:.84rem}
.wn-psearch{width:100%;padding:7px 10px;border:1px solid var(--rule);border-radius:var(--r-sm);font:inherit;font-size:.88rem;margin:0 0 4px;background:#fff}
.wn-regions{max-height:280px;overflow:auto}
.wn-link{border:0;background:none;color:var(--muted);font:inherit;font-size:.8rem;cursor:pointer;text-decoration:underline;text-transform:none;letter-spacing:0;padding:0}
.wn-empty{color:var(--faint);font-size:.88rem;margin:6px 2px}
.wn-chip{border:1px solid var(--rule);background:#fff;border-radius:var(--r-sm);padding:8px 16px;font:inherit;font-size:.88rem;cursor:pointer;color:var(--ink)}
.wn-badge{display:inline-grid;place-items:center;min-width:20px;height:20px;padding:0 5px;border-radius:var(--r-xs);background:var(--amber);color:#1b1205;font-size:.74rem;font-weight:700}
.wn-main{min-width:0}
.wn-mainh{display:flex;justify-content:space-between;align-items:baseline;gap:12px;margin:0 0 10px}
.wn-mainh b{color:var(--ink);margin-right:auto}.wn-mainh>span{font-size:.78rem;color:var(--faint);white-space:nowrap}
.wn-tz{font-size:.78rem;color:var(--faint);white-space:nowrap;display:inline-flex;align-items:baseline;gap:4px}
.wn-mainh .wn-tzsel{position:relative;display:inline-flex;align-items:center;gap:4px;color:var(--ink);font-weight:600;border:1px solid var(--rule);background:#fff;border-radius:var(--r-xs);padding:2px 22px 2px 8px;cursor:pointer}
.wn-tzsel::after{content:'';position:absolute;right:8px;top:50%;width:6px;height:6px;border:solid var(--muted);border-width:0 1.5px 1.5px 0;transform:translateY(-70%) rotate(45deg);pointer-events:none}
.wn-tzsel:hover{border-color:#b7c2cf}.wn-tzsel select{position:absolute;inset:0;opacity:0;cursor:pointer;font-size:16px}
.wn-list{background:#fff;border:1px solid var(--rule);border-radius:var(--r-md);overflow:hidden}
.wn-grp{display:flex;align-items:center;gap:8px;padding:9px 14px;background:#f6f8fa;border-top:1px solid var(--rule);font-size:.8rem;font-weight:700;color:var(--ink);text-transform:uppercase;letter-spacing:.05em}
.wn-grp:first-child{border-top:0}.wn-grp .n{margin-left:auto;font-weight:500;color:var(--faint);letter-spacing:0;text-transform:none}
.wn-row{border-top:1px solid #eef1f4}.wn-row:first-child{border-top:0}
.wn-row>summary{list-style:none;display:grid;grid-template-columns:4px 20px minmax(0,1fr) auto 14px;gap:10px;align-items:center;padding:9px 14px 9px 10px;cursor:pointer}
.wn-row>summary::-webkit-details-marker{display:none}
.wn-row>summary:hover{background:#fafbfc}
.wn-bar{align-self:stretch;border-radius:var(--r-xs);background:#f5cc3d}.wn-bar.k3{background:#f08a24}.wn-bar.k4{background:#c8372d}
.wn-row .wn-ic{color:var(--navy-800)}
.wn-rt{min-width:0}.wn-rt b{display:block;color:var(--ink);font-size:.92rem;font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.wn-rt span{display:block;font-size:.82rem;color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.wn-tm{font-size:.8rem;color:var(--muted);text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}
.wn-areas{color:var(--muted);font-size:.82rem}
.wn-chev{width:14px;height:14px;fill:none;stroke:var(--faint);stroke-width:2;transition:transform .15s}
.wn-row[open] .wn-chev{transform:rotate(180deg)}
.wn-det{padding:2px 14px 14px 54px;font-size:.86rem;color:var(--body);line-height:1.5}
.wn-det p{margin:0 0 8px}.wn-det .wn-by{margin:0 0 8px}
.wn-det a{font-weight:600}
.wn-acts{display:flex;gap:16px;flex-wrap:wrap}
.wn-pill{margin-left:auto;font-size:.68rem;font-weight:700;padding:2px 7px;border-radius:var(--r-xs);text-transform:uppercase;letter-spacing:.04em;white-space:nowrap}
.wn-pill.k2{background:#fdf3cf;color:#7a5b00}.wn-pill.k3{background:#fde4cc;color:#8a4300}.wn-pill.k4{background:#f7d6d2;color:#8b1e14}
.wn-stale,.wn-endnote{font-size:.86rem;margin:0 0 10px;padding:8px 12px;border-radius:var(--r-sm)}
.wn-stale{background:#fdf3cf;color:#6b5000}.wn-endnote{background:var(--green-50);color:#1d5c3c}
.wn-map{background:#fff;border:1px solid var(--rule);border-radius:var(--r-md);position:relative;overflow:hidden}.wn-mapin{position:relative;min-height:240px}
.wn-map svg{display:block;width:100%;height:auto;max-height:calc(100vh - 290px);min-height:220px;margin:0 auto}
.wn-sea{fill:#f4f8fb}
.wn-land{fill:#e9edf2;stroke:#fff;stroke-width:.8;cursor:pointer;transition:fill .15s}
.wn-land.wn-out{fill:#f1f3f5;cursor:default}
.wn-land.k2,.wn-zone.k2{fill:#f5cc3d}.wn-land.k3,.wn-zone.k3{fill:#f08a24}.wn-land.k4,.wn-zone.k4{fill:#c8372d}
.wn-land:hover,.wn-zone:hover{filter:brightness(.92)}.wn-land.dim,.wn-zone.dim{opacity:.35}
.wn-land.sel{stroke:var(--ink);stroke-width:2}
.wn-zone{stroke:rgba(255,255,255,.6);stroke-width:.4;cursor:pointer}
.wn-borders{fill:none;stroke:#fff;stroke-width:1.1;pointer-events:none}
.wn-selline{fill:none;stroke:var(--ink);stroke-width:2;pointer-events:none}
.wn-tip{position:absolute;pointer-events:none;background:var(--ink);color:#fff;font-size:.8rem;padding:7px 10px;border-radius:var(--r-sm);max-width:240px;line-height:1.35;z-index:5}
.wn-tip b{display:block}
.wn-legend{display:flex;gap:14px;align-items:center;font-size:.78rem;color:var(--muted);padding:8px 14px;border-top:1px solid var(--rule)}
.wn-legend span{display:inline-flex;gap:5px;align-items:center}
.wn-hint{position:absolute;right:12px;top:10px;font-size:.75rem;color:var(--faint);background:rgba(255,255,255,.9);padding:3px 8px;border-radius:var(--r-xs)}
/* While the warnings load: the page's own layout in grey (the plain list stays in the HTML for readers without JavaScript). */
.wn-sk{background:linear-gradient(90deg,#e9edf2 25%,#f4f6f9 50%,#e9edf2 75%);background-size:200% 100%;animation:shimmer 1.4s linear infinite;border-radius:var(--r-sm)}
.wn-skmap{width:100%;max-height:calc(100vh - 290px);min-height:220px;border-radius:0}
.wn-skside i,.wn-skrow i,.wn-skh{display:block}
.wn-skside i{height:16px;margin:0 0 12px}.wn-skside i.b{height:44px;margin-bottom:24px}.wn-skside i.s{width:45%;height:11px}
.wn-skh{height:20px;width:180px;margin:0 0 14px}
.wn-skrow{display:grid;grid-template-columns:20px minmax(0,1fr) 90px;gap:14px;align-items:center;padding:14px;border-top:1px solid #eef1f4}
.wn-skrow:first-child{border-top:0}.wn-skrow i{height:14px}.wn-skrow i:nth-child(1){height:20px}.wn-skrow:nth-child(even) i:nth-child(2){width:62%}.wn-skrow:nth-child(odd) i:nth-child(2){width:44%}
.wn-body>.wn-static{display:none}
@media (prefers-reduced-motion:reduce){.wn-sk{animation:none}}
.wn-ev{color:var(--ink);font-weight:600;font-size:.93rem;text-decoration:none}.wn-ev:hover{text-decoration:underline}
.wn-ar{font-size:.86rem;color:var(--body);margin:4px 0}.wn-by{font-size:.76rem;color:var(--faint);margin-top:2px}
.wn-rep{display:inline-block;font-size:.84rem;font-weight:600;color:var(--amber-ink);text-decoration:none}
.wn-rep:hover{text-decoration:underline}
.wn-more{padding:14px;border-top:1px solid #eef1f4;text-align:center;color:var(--muted);font-size:.88rem}
.wn-cmap{margin:0 0 14px}
.wn-area.k0{fill:#e9edf2;cursor:default}.wn-base{fill:#e9edf2;cursor:default}.wn-area.sel{stroke:var(--ink);stroke-width:1.6}
.wn-areachip{margin-left:auto;font-weight:600;color:var(--ink);display:inline-flex;gap:8px;align-items:center}
.wn-hint2{margin-left:auto;color:var(--faint)}
.wn-back{display:inline-flex;align-items:center;gap:6px;font-size:.88rem;font-weight:600;color:var(--ink);text-decoration:none;border:1px solid var(--rule);background:#fff;border-radius:var(--r-sm);padding:6px 12px}
.wn-back:hover{border-color:#b7c2cf}
.wn-grp a{color:inherit;text-decoration:none}.wn-grp a:hover{text-decoration:underline}
.wn-wopt small{color:var(--faint);font-size:.78rem;margin-left:2px}
.wn-wsep{border-top:1px solid var(--rule);margin:4px 0}
.wn-src{margin-top:18px;padding-top:12px;border-top:1px solid var(--rule);font-size:.8rem;color:var(--faint);line-height:1.5}
.wn-src a{color:var(--muted)}
.wn-static{margin-top:18px}.wn-static li{margin:4px 0;font-size:.9rem}
.wn-sh{font-size:1rem;margin:0 0 8px}.wn-none{color:var(--muted)}
.wn-rec{margin-top:18px;font-size:.9rem;color:var(--muted)}.wn-rec a{font-weight:600}
.wn-legend .wn-link{margin-left:auto;font-size:.82rem}
@media (max-width:960px){
 .wn-skside i{display:none}.wn-skside i.b{display:block;height:40px;margin:0}
 .wn-hz{grid-template-columns:1fr 1fr}.wn-mainh .wn-back{display:none}.wn-hint2{display:none}.wn-legend{flex-wrap:wrap}.wn-mbar .wn-back{min-height:40px}.wn-mbar .wn-back+.wn-filterbtn{margin-left:auto}
 .wn-layout{grid-template-columns:1fr;gap:12px}
 .wn-mbar{display:flex;gap:10px;align-items:center;order:-1}.wn-mbar .wn-seg{margin:0;flex:1;max-width:220px;margin-left:auto}.wn-mbar .wn-seg button{min-height:34px}
 .wn-filterbtn{min-height:40px;padding:0 16px;font-size:.92rem}
 .wn-side{display:none;position:fixed;inset:0;top:auto;max-height:85vh;z-index:60;background:#fff;border-radius:var(--r-md) var(--r-md) 0 0;box-shadow:0 -10px 40px rgba(7,17,31,.25);padding:0 18px 0}
 .wn-side.open{display:block;box-shadow:0 0 0 100vmax rgba(7,17,31,.45)}
 .wn-sideh{display:flex;justify-content:space-between;align-items:center;position:sticky;top:0;background:#fff;padding:14px 0 10px;z-index:1}
 .wn-sideh b{color:var(--ink);font-size:1.05rem}.wn-close{border:0;background:none;font-size:1.6rem;line-height:1;cursor:pointer;color:var(--muted)}
 .wn-sidef{display:block;position:sticky;bottom:0;background:#fff;padding:12px 0 16px;margin-top:12px}.wn-sidef .btn{width:100%}
 .wn-regions{max-height:none}
 .wn-legend .wn-link{display:none}.wn-legend span{white-space:nowrap}
}
@media (max-width:640px){.wn-eyebrow{font-size:.62rem}.wn-tabs a{padding:7px 12px}.wn-long{display:none}.wn-short{display:inline}.wn-det{padding-left:14px}.wn-row>summary{grid-template-columns:4px 18px minmax(0,1fr);row-gap:1px;padding-right:12px}.wn-row .wn-bar{grid-row:span 2}.wn-row .wn-ic{grid-row:span 2}.wn-tm{grid-column:3;text-align:left;font-size:.76rem}.wn-chev{display:none}.wn-layout{margin-top:14px}.wn-hint{display:none}.wn-tz{font-size:.74rem}}
</style>"""


def _fmt(iso: str | None) -> str:
    return (iso or "")[:16].replace("T", " ") + (" UTC" if iso else "")


def static_list(state: dict, tab: str, lang: str, limit: int = 30, region: str | None = None) -> str:
    """Plain HTML list of the strongest warnings now, for readers without JavaScript and for search engines."""
    names = strings(lang)["regions"][tab]
    lv = LEVELS[lang][tab]
    rows = [r for r in (state.get(tab) or {}).get("active", []) if not region or r["region"] == region][:limit]
    if not rows:
        return ""
    def title(r: dict) -> str:   # MeteoAlarm's titles are in English ("Orange wind warning"): say the hazard instead
        return HAZARDS[lang].get(r["haz"], r["title"]) if tab == "eu" and lang != "en" else r["title"]
    def area(r: dict) -> str:
        return ((r.get("loc") or {}).get(lang) or {}).get("area") or r["area"]
    items = "".join(f'<li><b>{escape(lv.get(r["level"], ""))}</b> · {escape(title(r))}: {escape(area(r)[:140])}, '
                    f'{escape(names.get(r["region"], r["region"]))} ({escape(_fmt(r["onset"]))} → {escape(_fmt(r["ends"]))})</li>'
                    for r in rows)
    return f'<ul>{items}</ul>'


def static_block(state: dict, tab: str, lang: str, region: str | None, rname: str) -> str:
    """The list as plain HTML, in the page itself: what search engines and readers without JavaScript see, and what
    shows until warnings.js has drawn the map (it replaces the whole block)."""
    rows = static_list(state, tab, lang, 100 if region else 30, region)
    if rows:
        head = tx3(lang, f"Alertes en cours : {rname}", f"Waarschuwingen van kracht: {rname}", f"Warnings in force in {rname}") \
            if region else tx3(lang, "Les alertes les plus fortes en ce moment", "De sterkste waarschuwingen op dit moment",
                               "The strongest warnings right now")
        return f'<div class="wn-static"><h2 class="wn-sh">{escape(head)}</h2>{rows}</div>'
    where = rname or (tx3(lang, "États-Unis", "Verenigde Staten", "the United States") if tab == "us" else
                      tx3(lang, "Europe", "Europa", "Europe"))
    none = tx3(lang, f"Aucune alerte officielle en cours ({where}) à cette heure.",
               f"Op dit moment geen officiële waarschuwingen van kracht ({where}).",
               f"No official warnings in force in {where} right now.")
    return f'<div class="wn-static"><p class="wn-none">{escape(none)}</p></div>'


def records_line(lang: str, tab: str, region: str | None) -> str:
    """Links to the storm records: what happened, next to what may happen. Always in the page, also when there is no
    warning, so a page is never an empty shell."""
    from .markets.fr import link
    from .markets.us.storm_pages import SECTION as US_STORMS
    fr_storms = link("/fr/tempetes", lang)
    us = f'<a href="{US_STORMS}">{"États-Unis" if lang == "fr" else "United States"}</a>'
    fr = f'<a href="{fr_storms}">France</a>'
    if region == "FR":
        links = fr
    elif tab == "us" and region:
        links = us
    else:
        links = f"{us} · {fr}" if tab == "us" else f"{fr} · {us}"
    label = ("Tempêtes passées, relevés des stations à l'appui :" if lang == "fr"
             else "Past storms, with the station records:")
    return f'<p class="wn-rec">{label} {links}</p>'


def be_records_line(lang: str, links: dict) -> str:
    """The Belgian page's link to what was measured: the Belgian storm pages when they exist, else the free check."""
    label, href, text = links[lang]
    return f'<p class="wn-rec">{label} <a href="{href}">{text}</a></p>'


def be_source(lang: str) -> str:
    return tx3(
        lang,
        "Source : <b>EUMETNET – MeteoAlarm</b> (<a href=\"https://meteoalarm.org\" rel=\"nofollow\">meteoalarm.org</a>), "
        "d'après l'Institut royal météorologique (IRM), licence équivalente à CC BY 4.0. Heures d'émission telles que "
        "publiées ; les alertes sont reproduites sans modification de leur niveau ni de leurs dates. Ces informations "
        "peuvent être incomplètes ou en retard : seuls les sites officiels font foi (meteo.be, meteoalarm.org). "
        "Zones : provinces MeteoAlarm.",
        "Bron: <b>EUMETNET – MeteoAlarm</b> (<a href=\"https://meteoalarm.org\" rel=\"nofollow\">meteoalarm.org</a>), "
        "op basis van het Koninklijk Meteorologisch Instituut (KMI), voorwaarden gelijkwaardig aan CC BY 4.0. "
        "Uitgiftetijden zoals gepubliceerd; de waarschuwingen worden getoond zonder hun niveau of tijden te wijzigen. "
        "Deze informatie kan onvolledig of vertraagd zijn: alleen de officiële sites zijn bindend (meteo.be, "
        "meteoalarm.org). Zones: provincies van MeteoAlarm.",
        "Source: <b>EUMETNET – MeteoAlarm</b> (<a href=\"https://meteoalarm.org\" rel=\"nofollow\">meteoalarm.org</a>), "
        "from the Royal Meteorological Institute of Belgium (RMI), under terms equivalent to CC BY 4.0. Issue times as "
        "published; warnings are shown without changing their level or times. This information may be incomplete or "
        "delayed: only the official sites are authoritative (meteo.be, meteoalarm.org). Areas: MeteoAlarm provinces.")


def skeleton(lang: str, region: str | None, size: tuple[int, int] | None) -> str:
    """The page's layout in grey while warnings.js loads the data: filters, map, and the list on a country's page."""
    label = tx3(lang, "Chargement des alertes…", "Waarschuwingen laden…", "Loading the warnings…")
    side = ('<i class="wn-sk s"></i><i class="wn-sk b"></i>' + '<i class="wn-sk s"></i>' + '<i class="wn-sk"></i>' * 6 +
            '<i class="wn-sk s"></i><i class="wn-sk"></i>')
    shape = (f'<div class="wn-map wn-cmap"><div class="wn-sk wn-skmap" style="aspect-ratio:{size[0]}/{size[1]}"></div></div>'
             if size else "")
    rows = f'<div class="wn-list">{"<div class=wn-skrow><i class=wn-sk></i><i class=wn-sk></i><i class=wn-sk></i></div>" * 6}</div>' \
        if region else ""
    return (f'<div class="wn-layout wn-skel" role="status" aria-label="{label}"><div class="wn-skside">{side}</div>'
            f'<div class="wn-main"><i class="wn-sk wn-skh"></i>{shape}{rows}</div></div>'
            f'<noscript><style>.wn-skel{{display:none}}.wn-body>.wn-static{{display:block}}</style></noscript>')


@lru_cache
def map_size(name: str) -> tuple[int, int] | None:
    """Width and height of a base map (static/warnings/<name>.json), or None when there is no such map."""
    f = STATIC / "warnings" / f"{name}.json"
    if not f.exists():
        return None
    d = json.loads(f.read_text())
    return d["w"], d["h"]


def tabs(lang: str, market: str, tab: str, region: str | None) -> str:
    """The site's own country, Europe and the US: on every warnings page, so each is one click from the others."""
    us = tx3(lang, "États-Unis", "Verenigde Staten", "United States")
    short = tx3(lang, "USA", "VS", "US")
    own = HOME[market]
    items = [(home_path(lang, market), region_name("eu", own, lang), region == own)] if own else []
    both = [(hub_path(lang, "eu", market), tx3(lang, "Europe", "Europa", "Europe"), tab == "eu" and not (own and region == own)),
            (hub_path(lang, "us", market), f'<span class="wn-long">{us}</span><span class="wn-short">{short}</span>', tab == "us")]
    items += both if own else both[::-1]
    links = "".join(f'<a href="{p}"{" class=on" if on else ""}{" aria-current=true" if on else ""}>{n}</a>' for p, n, on in items)
    return f'<nav class="wn-tabs" aria-label="{tx3(lang, "Zone", "Gebied", "Area")}">{links}</nav>'


def heading(lang: str, rname: str, tab: str) -> str:
    if not rname:
        return tx3(lang, "Alertes météo en Europe", "Weerwaarschuwingen in Europa", "Weather warnings in Europe") \
            if tab == "eu" else tx3(lang, "Alertes météo aux États-Unis", "Weerwaarschuwingen in de Verenigde Staten",
                                    "Weather warnings in the United States")
    if rname in ("France", "Belgique"):
        return f"Alertes météo en {rname}" if lang == "fr" else f"Weather warnings in {rname}"
    return tx3(lang, f"Alertes météo : {rname}", f"Weerwaarschuwingen in {rname}", f"Weather warnings in {rname}")


def source(lang: str) -> str:
    """The attribution of the pages that are not Belgium's alone (be_source)."""
    return tx3(
        lang,
        "Sources : Europe, <b>EUMETNET – MeteoAlarm</b> (<a href=\"https://meteoalarm.org\" rel=\"nofollow\">meteoalarm.org</a>), "
        "d'après les services météorologiques nationaux nommés sur chaque alerte, licence équivalente à CC BY 4.0. "
        "États-Unis, <b>National Weather Service</b> (api.weather.gov), domaine public ; produits marins non affichés. "
        "Heures d'émission telles que publiées. Les alertes sont reproduites sans modification de leur niveau ni de leurs "
        "dates. Ces informations peuvent être incomplètes ou en retard : seuls les sites officiels font foi "
        "(meteoalarm.org, vigilance.meteofrance.fr, weather.gov). Fonds de carte : Natural Earth, US Census Bureau, NWS, zones d'alerte MeteoAlarm.",
        "Bronnen: Europa, <b>EUMETNET – MeteoAlarm</b> (<a href=\"https://meteoalarm.org\" rel=\"nofollow\">meteoalarm.org</a>), "
        "op basis van de nationale weerdiensten die bij elke waarschuwing staan, voorwaarden gelijkwaardig aan CC BY 4.0. "
        "Verenigde Staten, <b>National Weather Service</b> (api.weather.gov), publiek domein; waarschuwingen alleen voor de "
        "scheepvaart staan er niet bij. Uitgiftetijden zoals gepubliceerd. De waarschuwingen worden getoond zonder hun "
        "niveau of tijden te wijzigen. Deze informatie kan onvolledig of vertraagd zijn: alleen de officiële sites zijn "
        "bindend (meteoalarm.org, meteo.be, weather.gov). Kaarten: Natural Earth, US Census Bureau, NWS, zones van MeteoAlarm.",
        "Sources: Europe, <b>EUMETNET – MeteoAlarm</b> (<a href=\"https://meteoalarm.org\" rel=\"nofollow\">meteoalarm.org</a>), "
        "from the national weather services named on each warning, under terms equivalent to CC BY 4.0. United States, "
        "<b>National Weather Service</b> (api.weather.gov), public domain; marine-only products are not shown. Issue "
        "times as published. Warnings are shown without changing their level or times. This information may be "
        "incomplete or delayed: only the official sites are authoritative (meteoalarm.org, weather.gov). Base maps: "
        "Natural Earth, US Census Bureau, NWS, MeteoAlarm warning areas.")


def page(state: dict, lang: str = "en", region: tuple[str, str] | None = None, tab: str = "", market: str = "",
         records: dict | None = None) -> str:
    """One warnings page. region=(tab, code): one state or country; else tab: all of Europe or all of the US; neither:
    the site's own page. records: the Belgian site's link to what was measured (be_records_line)."""
    market = site_of(lang, market)
    if not region and not tab and HOME[market]:
        region = ("eu", HOME[market])
    tab = region[0] if region else tab or "us"
    code = region[1] if region else ""
    rname = region_name(tab, code, lang) if region else ""
    i18n = escape(json.dumps(strings(lang, "be" if market == "be" else ""), ensure_ascii=False, separators=(",", ":")), quote=True)
    size = map_size(f"eu/{code}" if code and tab == "eu" else "us-states" if tab == "us" else "eu-countries") \
        if tab == "eu" or not code else None      # a US state's page is its list alone
    area_map = asset(f"warnings/eu/{code}.json") if code and size else ""
    belgium = tab == "eu" and code == "BE"
    eyebrow = tx3(lang, "Alertes officielles de l'IRM · mises à jour toutes les 15 min",
                  "Officiële waarschuwingen van het KMI · elke 15 min bijgewerkt", "Official RMI warnings · updated every 15 min") \
        if belgium and market == "be" else \
        tx3(lang, "Alertes officielles · mises à jour toutes les 15 min", "Officiële waarschuwingen · elke 15 min bijgewerkt",
            "Official warnings · updated every 15 min")
    data = f"{API_PATH}?tab={tab}" + (f"&amp;region={code}" if code else "")
    return f"""{CSS}<section class="page page-tool wn" id="wn" data-lang="{lang}" data-market="{"be" if market == "be" else ""}" data-tab="{tab}" data-region="{code}" data-map-area="{area_map}" data-map-size="{f"{size[0]}/{size[1]}" if size else ""}" data-i18n="{i18n}"
 data-src="{data}" data-map-eu="{asset("warnings/eu-countries.json")}" data-map-us="{asset("warnings/us-states.json")}">
<p class="eyebrow wn-eyebrow">{eyebrow}</p>
<div class="wn-head"><div><h1>{escape(heading(lang, rname, tab))}</h1></div>
{tabs(lang, market, tab, code or None)}</div>
<div class="wn-body">{skeleton(lang, code or None, size)}{static_block(state, tab, lang, code or None, rname)}</div>
{be_records_line(lang, records) if records else records_line(lang, tab, code or None)}
<p class="wn-src">{be_source(lang) if belgium and market == "be" else source(lang)}</p>
</section><script defer src="{asset("warnings.js")}"></script>"""
