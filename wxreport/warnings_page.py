"""The /warnings page (US site, English) and /fr/alertes-meteo (French site): official warnings on a map and a list.

The page is a shell: static/warnings.js draws the map and the list from /api/warnings.json. The shell carries a
plain list of the strongest warnings too, for readers without JavaScript and for search engines.
"""
import json
from html import escape

from .assets import asset
from .wxwarnings import COUNTRIES, STATES

US_PATH = "/warnings"
FR_PATH = "/fr/alertes-meteo"
API_PATH = "/api/warnings.json"

HAZARDS = {
    "en": {"wind": "Wind", "rain": "Heavy rain", "storm": "Thunderstorm / hail", "snow": "Snow and ice",
           "cold": "Extreme cold", "heat": "Heat", "flood": "Flood", "coastal": "Coastal", "fog": "Fog",
           "fire": "Fire risk", "other": "Other"},
    "fr": {"wind": "Vent", "rain": "Fortes pluies", "storm": "Orages / grêle", "snow": "Neige et verglas",
           "cold": "Grand froid", "heat": "Canicule", "flood": "Inondation", "coastal": "Littoral", "fog": "Brouillard",
           "fire": "Feux de forêt", "other": "Autre"},
}
LEVELS = {
    "en": {"eu": {2: "Yellow", 3: "Orange", 4: "Red"}, "us": {2: "Advisory / Watch", 3: "Warning", 4: "Extreme"}},
    "fr": {"eu": {2: "Jaune", 3: "Orange", 4: "Rouge"}, "us": {2: "Avis / veille", 3: "Alerte", 4: "Extrême"}},
}


def strings(lang: str) -> dict:
    fr = lang == "fr"
    t = (lambda f, e: f) if fr else (lambda f, e: e)
    return {
        "hazards": HAZARDS[lang], "levels": LEVELS[lang],
        "regions": {"eu": {c[0]: (c[2] if fr else c[1]) for c in COUNTRIES.values()}, "us": dict(STATES)},
        "views": {"active": t("En cours et à venir", "Active and upcoming"), "ended": t("Terminées (3 jours)", "Ended (last 3 days)")},
        "when": t("Quand", "When"),
        "whens": {"now": t("En ce moment", "Right now"), "today": t("Aujourd'hui", "Today"), "tomorrow": t("Demain", "Tomorrow"),
                  "3d": t("3 jours", "3 days"), "5d": t("5 jours", "5 days"), "past": t("Terminées", "Ended")},
        "until": t("jusqu'à", "until"), "starts": t("à partir de", "from"), "official": t("Texte officiel", "Official text"),
        "details": t("Détails", "Details"),
        "pick": {"all": {"eu": t("Tous les pays", "All countries"), "us": t("Tous les États", "All states")},
                 "some": t("{n} sélectionné(s)", "{n} selected"),
                 "title": {"eu": t("Pays", "Countries"), "us": t("États", "States")},
                 "search": {"eu": t("Chercher un pays", "Search a country"), "us": t("Chercher un État", "Search a state")},
                 "clear": t("Tout effacer", "Clear all"), "done": t("Valider", "Done")},
        "hint": {"eu": t("Par pays · cliquez pour filtrer", "By country · click to filter"),
                 "us": t("Par zone d'alerte NWS · cliquez pour filtrer", "By NWS warning zone · click to filter")},
        "mapLabel": {"eu": t("Carte des alertes en Europe par pays", "Map of warnings in Europe by country"),
                     "us": t("Carte des alertes aux États-Unis par zone", "Map of warnings in the US by zone")},
        "endNote": {
            "eu": t("Alertes terminées ces 3 derniers jours (orange et rouge, toutes celles de France). Pour une adresse "
                    "en France, le relevé montre ce qui a réellement été mesuré ce jour-là.",
                    "Warnings that ended in the last 3 days (orange and red, and all of France's). For an address in "
                    "France, the report shows what was actually measured that day."),
            "us": t("Alertes terminées ces 3 derniers jours. Le rapport montre ce qui a réellement été mesuré et "
                    "signalé à une adresse ce jour-là.",
                    "Warnings that ended in the last 3 days. The report shows what was actually measured and reported "
                    "at an address that day.")},
        "filters": t("Filtres", "Filters"), "close": t("Fermer", "Close"), "show": t("Affichage", "View"),
        "mode": {"map": t("Carte", "Map"), "list": t("Liste", "List")},
        "hazard": t("Phénomène", "Hazard"), "level": t("Niveau minimum", "Minimum level"), "andUp": t("et plus", "and up"),
        "seeResults": t("Voir {n} alertes", "See {n} warnings"), "seeList": t("Voir la liste ({n})", "See the list ({n})"),
        "order": {"us": "/order", "fr": "/fr/commande" if fr else "/fr/en/order"},
        "report": t("Relevé de ce jour-là", "Record of that day"),
        "from": t("du", "from"), "to": t("au", "to"), "ended": t("Terminée", "Ended"), "issued": t("émise", "issued"),
        "times": t("Heures en {tz}", "Times in {tz}"), "count": t("{n} alertes", "{n} warnings"),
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
.wn{max-width:1240px;margin:0 auto;padding:28px 24px 72px}
.wn-head{display:flex;justify-content:space-between;align-items:center;gap:12px}
.wn-eyebrow{margin:0}
.wn-head h1{font-size:clamp(1.5rem,3vw,2.1rem);margin:4px 0 0;line-height:1.1}
.wn-short{display:none}
.wn-tabs{display:inline-flex;background:#e8ecf1;border-radius:9px;padding:4px;gap:4px}
.wn-tabs button{border:0;background:none;padding:8px 18px;border-radius:6px;font:inherit;font-weight:600;color:var(--muted);cursor:pointer}
.wn-tabs button.on{background:#fff;color:var(--ink);box-shadow:0 1px 3px rgba(0,0,0,.1)}
.wn-ic{width:17px;height:17px;flex:none;fill:none;stroke:currentColor;stroke-width:1.9;stroke-linecap:round;stroke-linejoin:round}
.wn-lv{display:inline-block;width:10px;height:10px;border-radius:3px;flex:none;background:#e6ebf0}
.wn-lv.k2{background:#f5cc3d}.wn-lv.k3{background:#f08a24}.wn-lv.k4{background:#c8372d}
.wn-layout{display:grid;grid-template-columns:250px 1fr;gap:28px;margin-top:20px;align-items:start}
.wn-side{position:sticky;top:76px;max-height:calc(100vh - 92px);overflow:auto;padding-right:14px;scrollbar-width:thin;scrollbar-color:#cfd7e0 transparent}
.wn-side::-webkit-scrollbar{width:6px}.wn-side::-webkit-scrollbar-thumb{background:#cfd7e0;border-radius:6px}
.wn-regions{scrollbar-width:thin;scrollbar-color:#cfd7e0 transparent;padding-right:6px}
.wn-side h4{font:600 .72rem/1.3 var(--sans);text-transform:uppercase;letter-spacing:.07em;color:var(--muted);margin:18px 0 6px;display:flex;justify-content:space-between;align-items:center}
.wn-side h4:first-of-type{margin-top:0}
.wn-sideh,.wn-sidef,.wn-mbar{display:none}
.wn-seg{display:flex;background:#e8ecf1;border-radius:9px;padding:3px;gap:3px;margin:0 0 8px}
.wn-seg button{flex:1;border:0;background:none;padding:6px 0;border-radius:6px;font:inherit;font-size:.88rem;font-weight:600;color:var(--muted);cursor:pointer}
.wn-seg button.on{background:#fff;color:var(--ink);box-shadow:0 1px 3px rgba(0,0,0,.1)}
.wn-when{display:grid;grid-template-columns:repeat(3,1fr);gap:6px;margin:0 0 4px}
.wn-when button{border:1px solid var(--rule);background:#fff;border-radius:9px;padding:7px 4px 6px;font:inherit;font-size:.84rem;font-weight:600;color:var(--ink);cursor:pointer;line-height:1.15;display:flex;flex-direction:column;align-items:center;gap:2px}
.wn-when button small{font-weight:500;font-size:.72rem;color:var(--faint);font-variant-numeric:tabular-nums}
.wn-when button:hover{border-color:#b7c2cf}
.wn-when button.on{background:var(--navy-800);border-color:var(--navy-800);color:#fff}.wn-when button.on small{color:#c9d4e1}
.wn-when button:disabled{opacity:.45;cursor:default}
.wn-opt{display:flex;gap:8px;align-items:center;padding:4px 2px;font-size:.9rem;cursor:pointer;color:var(--body)}
.wn-opt input{margin:0;accent-color:var(--ink)}.wn-opt .wn-ic{color:var(--navy-800,#12263f)}
.wn-opt .n{margin-left:auto;color:var(--faint);font-variant-numeric:tabular-nums;font-size:.84rem}
.wn-psearch{width:100%;padding:7px 10px;border:1px solid var(--rule);border-radius:9px;font:inherit;font-size:.88rem;margin:0 0 4px;background:#fff}
.wn-regions{max-height:280px;overflow:auto}
.wn-link{border:0;background:none;color:var(--muted);font:inherit;font-size:.8rem;cursor:pointer;text-decoration:underline;text-transform:none;letter-spacing:0;padding:0}
.wn-empty{color:var(--faint);font-size:.88rem;margin:6px 2px}
.wn-chip{border:1px solid var(--rule);background:#fff;border-radius:9px;padding:8px 16px;font:inherit;font-size:.88rem;cursor:pointer;color:var(--ink)}
.wn-badge{display:inline-grid;place-items:center;min-width:20px;height:20px;padding:0 5px;border-radius:6px;background:var(--amber);color:#1b1205;font-size:.74rem;font-weight:700}
.wn-main{min-width:0}
.wn-mainh{display:flex;justify-content:space-between;align-items:baseline;gap:12px;margin:0 0 10px}
.wn-mainh b{color:var(--ink)}.wn-mainh span{font-size:.78rem;color:var(--faint);white-space:nowrap}
.wn-list{background:#fff;border:1px solid var(--rule);border-radius:12px;overflow:hidden}
.wn-grp{display:flex;align-items:center;gap:8px;padding:9px 14px;background:#f6f8fa;border-top:1px solid var(--rule);font-size:.8rem;font-weight:700;color:var(--ink);text-transform:uppercase;letter-spacing:.05em}
.wn-grp:first-child{border-top:0}.wn-grp .n{margin-left:auto;font-weight:500;color:var(--faint);letter-spacing:0;text-transform:none}
.wn-row{border-top:1px solid #eef1f4}
.wn-row>summary{list-style:none;display:grid;grid-template-columns:4px 20px minmax(0,1fr) auto 14px;gap:10px;align-items:center;padding:9px 14px 9px 10px;cursor:pointer}
.wn-row>summary::-webkit-details-marker{display:none}
.wn-row>summary:hover{background:#fafbfc}
.wn-bar{align-self:stretch;border-radius:6px;background:#f5cc3d}.wn-bar.k3{background:#f08a24}.wn-bar.k4{background:#c8372d}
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
.wn-pill{margin-left:auto;font-size:.68rem;font-weight:700;padding:2px 7px;border-radius:6px;text-transform:uppercase;letter-spacing:.04em;white-space:nowrap}
.wn-pill.k2{background:#fdf3cf;color:#7a5b00}.wn-pill.k3{background:#fde4cc;color:#8a4300}.wn-pill.k4{background:#f7d6d2;color:#8b1e14}
.wn-stale,.wn-endnote{font-size:.86rem;margin:0 0 10px;padding:8px 12px;border-radius:9px}
.wn-stale{background:#fdf3cf;color:#6b5000}.wn-endnote{background:var(--green-50);color:#1d5c3c}
.wn-map{background:#fff;border:1px solid var(--rule);border-radius:12px;position:relative;overflow:hidden}.wn-mapin{position:relative;min-height:240px}
.wn-map svg{display:block;width:100%;height:auto}
.wn-sea{fill:#f4f8fb}
.wn-land{fill:#e9edf2;stroke:#fff;stroke-width:.8;cursor:pointer;transition:fill .15s}
.wn-land.wn-out{fill:#f1f3f5;cursor:default}
.wn-land.k2,.wn-zone.k2{fill:#f5cc3d}.wn-land.k3,.wn-zone.k3{fill:#f08a24}.wn-land.k4,.wn-zone.k4{fill:#c8372d}
.wn-land:hover,.wn-zone:hover{filter:brightness(.92)}.wn-land.dim,.wn-zone.dim{opacity:.35}
.wn-land.sel{stroke:var(--ink);stroke-width:2}
.wn-zone{stroke:rgba(255,255,255,.6);stroke-width:.4;cursor:pointer}
.wn-borders{fill:none;stroke:#fff;stroke-width:1.1;pointer-events:none}
.wn-selline{fill:none;stroke:var(--ink);stroke-width:2;pointer-events:none}
.wn-tip{position:absolute;pointer-events:none;background:var(--ink);color:#fff;font-size:.8rem;padding:7px 10px;border-radius:9px;max-width:240px;line-height:1.35;z-index:5}
.wn-tip b{display:block}
.wn-legend{display:flex;gap:14px;align-items:center;font-size:.78rem;color:var(--muted);padding:8px 14px;border-top:1px solid var(--rule)}
.wn-legend span{display:inline-flex;gap:5px;align-items:center}
.wn-hint{position:absolute;right:12px;top:10px;font-size:.75rem;color:var(--faint);background:rgba(255,255,255,.9);padding:3px 8px;border-radius:6px}
.wn-maploading{padding:80px 20px;text-align:center;color:var(--faint)}
.wn-ev{color:var(--ink);font-weight:600;font-size:.93rem;text-decoration:none}.wn-ev:hover{text-decoration:underline}
.wn-ar{font-size:.86rem;color:var(--body);margin:4px 0}.wn-by{font-size:.76rem;color:var(--faint);margin-top:2px}
.wn-rep{display:inline-block;font-size:.84rem;font-weight:600;color:var(--amber-ink);text-decoration:none}
.wn-rep:hover{text-decoration:underline}
.wn-more{padding:14px;border-top:1px solid #eef1f4;text-align:center;color:var(--muted);font-size:.88rem}
.wn-src{margin-top:18px;padding-top:12px;border-top:1px solid var(--rule);font-size:.8rem;color:var(--faint);line-height:1.5}
.wn-src a{color:var(--muted)}
.wn-static{margin-top:18px}.wn-static li{margin:4px 0;font-size:.9rem}
.wn-legend .wn-link{margin-left:auto;font-size:.82rem}
@media (max-width:900px){
 .wn-layout{grid-template-columns:1fr;gap:12px}
 .wn-mbar{display:flex;gap:10px;align-items:center;order:-1}.wn-mbar .wn-seg{margin:0;flex:1;max-width:220px;margin-left:auto}.wn-mbar .wn-seg button{min-height:34px}
 .wn-filterbtn{min-height:40px;padding:0 16px;font-size:.92rem}
 .wn-side{display:none;position:fixed;inset:0;top:auto;max-height:85vh;z-index:60;background:#fff;border-radius:12px 12px 0 0;box-shadow:0 -10px 40px rgba(7,17,31,.25);padding:0 18px 0}
 .wn-side.open{display:block;box-shadow:0 0 0 100vmax rgba(7,17,31,.45)}
 .wn-sideh{display:flex;justify-content:space-between;align-items:center;position:sticky;top:0;background:#fff;padding:14px 0 10px;z-index:1}
 .wn-sideh b{color:var(--ink);font-size:1.05rem}.wn-close{border:0;background:none;font-size:1.6rem;line-height:1;cursor:pointer;color:var(--muted)}
 .wn-sidef{display:block;position:sticky;bottom:0;background:#fff;padding:12px 0 16px;margin-top:12px}.wn-sidef .btn{width:100%}
 .wn-regions{max-height:none}
 .wn-legend .wn-link{display:none}.wn-legend span{white-space:nowrap}
}
@media (max-width:560px){.wn{padding:16px 14px 56px}.wn-eyebrow{font-size:.62rem}.wn-head h1{font-size:1.45rem}.wn-tabs button{padding:7px 12px}.wn-long{display:none}.wn-short{display:inline}.wn-det{padding-left:14px}.wn-row>summary{grid-template-columns:4px 18px minmax(0,1fr);row-gap:1px;padding-right:12px}.wn-row .wn-bar{grid-row:span 2}.wn-row .wn-ic{grid-row:span 2}.wn-tm{grid-column:3;text-align:left;font-size:.76rem}.wn-chev{display:none}.wn-layout{margin-top:14px}.wn-hint{display:none}.wn-mainh span{display:none}}
</style>"""


def _fmt(iso: str | None) -> str:
    return (iso or "")[:16].replace("T", " ") + (" UTC" if iso else "")


def static_list(state: dict, tab: str, lang: str, limit: int = 30) -> str:
    """Plain HTML list of the strongest warnings now, for readers without JavaScript and for search engines."""
    names = strings(lang)["regions"][tab]
    lv = LEVELS[lang][tab]
    rows = (state.get(tab) or {}).get("active", [])[:limit]
    if not rows:
        return ""
    items = "".join(f'<li><b>{escape(lv.get(r["level"], ""))}</b> · {escape(r["title"])}: {escape(r["area"][:140])}, '
                    f'{escape(names.get(r["region"], r["region"]))} ({escape(_fmt(r["onset"]))} → {escape(_fmt(r["ends"]))})</li>'
                    for r in rows)
    return f'<ul>{items}</ul>'


def page(state: dict, lang: str = "en") -> str:
    fr = lang == "fr"
    tab = "eu" if fr else "us"
    t = (lambda f, e: f) if fr else (lambda f, e: e)
    i18n = escape(json.dumps(strings(lang), ensure_ascii=False, separators=(",", ":")), quote=True)
    other = "us" if tab == "eu" else "eu"
    tab_label = {"eu": "Europe", "us": t('États-Unis', '<span class="wn-long">United States</span><span class="wn-short">US</span>')}
    source = t(
        "Sources : Europe, <b>EUMETNET – MeteoAlarm</b> (<a href=\"https://meteoalarm.org\" rel=\"nofollow\">meteoalarm.org</a>), "
        "d'après les services météorologiques nationaux nommés sur chaque alerte, licence équivalente à CC BY 4.0. "
        "États-Unis, <b>National Weather Service</b> (api.weather.gov), domaine public ; produits marins non affichés. "
        "Heures d'émission telles que publiées. Les alertes sont reproduites sans modification de leur niveau ni de leurs "
        "dates. Ces informations peuvent être incomplètes ou en retard : seuls les sites officiels font foi "
        "(meteoalarm.org, vigilance.meteofrance.fr, weather.gov). Fonds de carte : Natural Earth, US Census Bureau, NWS.",
        "Sources: Europe, <b>EUMETNET – MeteoAlarm</b> (<a href=\"https://meteoalarm.org\" rel=\"nofollow\">meteoalarm.org</a>), "
        "from the national weather services named on each warning, under terms equivalent to CC BY 4.0. United States, "
        "<b>National Weather Service</b> (api.weather.gov), public domain; marine-only products are not shown. Issue "
        "times as published. Warnings are shown without changing their level or times. This information may be "
        "incomplete or delayed: only the official sites are authoritative (meteoalarm.org, weather.gov). Base maps: "
        "Natural Earth, US Census Bureau, NWS.")
    return f"""{CSS}<section class="wn" id="wn" data-lang="{lang}" data-tab="{tab}" data-i18n="{i18n}"
 data-src="{API_PATH}" data-map-eu="{asset("warnings/eu-countries.json")}" data-map-us="{asset("warnings/us-states.json")}">
<p class="eyebrow wn-eyebrow">{t("Alertes officielles · mises à jour toutes les 15 min", "Official warnings · updated every 15 min")}</p>
<div class="wn-head"><div><h1>{t("Alertes météo", "Weather warnings")}</h1></div>
<div class="wn-tabs" role="tablist"><button type="button" role="tab" data-tab="{tab}" class="on">{tab_label[tab]}</button><button type="button" role="tab" data-tab="{other}">{tab_label[other]}</button></div></div>
<div class="wn-body"><p class="wn-maploading">{t("Chargement des alertes…", "Loading the warnings…")}</p>
<noscript><div class="wn-static">{static_list(state, tab, lang)}</div></noscript></div>
<p class="wn-src">{source}</p>
</section><script defer src="{asset("warnings.js")}"></script>"""
