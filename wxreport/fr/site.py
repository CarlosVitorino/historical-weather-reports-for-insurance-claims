"""The France pages (weatherevidence.com/fr, and in English /fr/en): header, footer, landing page, order form and
order pages.

Same look as the US site (site.CSS); text written for French claims (storm, hail, rain and floods, frost and snow,
road accidents), not translated from the US pages. Every function takes the page's language: t(français, English)
keeps the two texts side by side. The report itself is always in French: it goes to a French insurer.
Wording rules: never call the report a "certificat" or "officiel", never imply Météo-France issues or endorses it;
say what it contains and where each value comes from. Search terms like "certificat d'intempérie" appear where we
explain what that document is and how ours differs.
"""
import json
from datetime import date, timedelta
from html import escape
from pathlib import Path

from .. import BRAND, DOMAIN, SUPPORT_EMAIL, adclicks
from ..brand import mark_svg
from ..site import CHEVRON, LOGO, NAV_SCRIPT, PIN_ICON, asset, region_menu, region_switch
from . import KINDS, MIN_DATE, PREFIX, THRESHOLDS_KMH, home, kind_label, kind_of, link, order_path, tr
from . import check as fr_check
from . import releves
from .releves import INDEX as REPORTS_INDEX, RELEVES, menu as report_menu

SAMPLE_PDF = "/static/fr/exemple-releve.pdf"     # shown once a real sample has been generated (scripts/fr_sample.py)
SAMPLE_MAP = Path(__file__).resolve().parent.parent / "static" / "fr" / "site-map.json"


def _sample_card(lang: str = "fr") -> str | None:
    """The landing card: page 1 of the real sample report as a live map plus its key facts (like the US home)."""
    if not SAMPLE_MAP.exists():
        return None
    t = tr(lang)
    d = json.loads(SAMPLE_MAP.read_text())
    facts = "".join(f"<div><dt>{escape(k)}</dt><dd><b>{escape(v)}</b>{escape(n)}</dd></div>" for k, v, n in d["facts"])
    when = t(f"Date du sinistre : {escape(d['date'])} (tempête Ciarán)", "Date of loss: 2 November 2023 (Storm Ciarán)")
    return f"""<div class="rp">
<div class="rp-head">{mark_svg(24)}<div><div class="k">{t("Exemple de relevé · page 1", "Sample report · page 1 (in French)")}</div>
<b>{escape(d["address"])}</b><span>{when}</span></div></div>
<div id="hero-map" data-src="{asset("fr/site-map.json")}"{' data-site-label="Address"' if lang == "en" else ""} role="img" aria-label="{t("Carte des stations Météo-France autour de l'adresse", "Map of the Météo-France stations around the address")}"></div>
<ul class="mc-legend"><li><i class="lg lg-site"></i>{t("Adresse", "Address")}</li><li><i class="lg lg-strong"></i>{t("Rafale de 100 km/h ou plus", "Gust of 100 km/h or more")}</li>
<li><i class="lg lg-weak"></i>{t("Rafale inférieure", "Lower gust")}</li><li>{t(f"Rafale max en km/h · cercles tous les {d['ring_step']:g} km", f"Highest gust in km/h · rings every {d['ring_step']:g} km")}</li></ul>
<dl class="facts">{facts}</dl>
<div class="rp-foot"><span>{t("Vraies mesures, vrai relevé", "Real measurements, real report")}</span><a href="{d["pdf"]}" target="_blank" rel="noopener">{t("Ouvrir l'exemple complet", "Open the full sample")} →</a></div>
</div>"""


def nav(price: str, lang: str = "fr", alt: dict | None = None) -> str:
    """alt: this page's French and English addresses, for the language switch (the two home pages if None)."""
    t = tr(lang)
    fr_only = "" if lang == "fr" else '<small>In French</small>'    # the sample is the French report itself
    links = (f'<a href="{link(PREFIX + "/guides", lang)}"><b>Guides</b></a><a href="{link(PREFIX + "/methodologie", lang)}">'
             f'<b>{t("Méthode", "Method")}</b></a>'
             f'<a href="{SAMPLE_PDF}"><b>{t("Exemple de relevé", "Sample report")}</b>{fr_only}</a>')
    menu = report_menu(lang)
    reports = "".join(f'<a href="{p}"><b>{escape(n)}</b><small>{escape(x)}</small></a>' for n, p, x in menu) + \
        f'<a class="ndrop-all" href="{REPORTS_INDEX[lang]}">{t("Tous les relevés", "All reports")}</a>'
    desktop = (f'<details class="ndrop"><summary>{t("Relevés", "Reports")}{CHEVRON}</summary><div class="ndrop-panel">'
               f'{reports}</div></details>'
               f'<a class="hide-sm" href="{link(PREFIX + "/tempetes", lang)}">{t("Tempêtes", "Storms")}</a>'
               f'<a class="hide-sm" href="{PREFIX}/alertes-meteo">{t("Alertes", "Warnings")}</a>'
               f'<details class="ndrop"><summary>{t("Ressources", "Resources")}{CHEVRON}</summary>'
               f'<div class="ndrop-panel">{links}</div></details>')
    mobile = (f'<details class="mnav"><summary aria-label="Menu"><span></span><span></span><span></span></summary>'
              f'<div class="mnav-panel">{region_menu("fr", lang, alt)}<p class="mnav-h">{t("Relevés", "Reports")}</p>'
              + "".join(f'<a href="{p}">{escape(n)}</a>' for n, p, _ in menu) +
              f'<p class="mnav-h">{t("Ressources", "Resources")}</p><a href="{link(PREFIX + "/tempetes", lang)}">{t("Tempêtes", "Storms")}</a>'
              f'<a href="{PREFIX}/alertes-meteo">{t("Alertes météo", "Weather warnings")}</a>'
              f'<a href="{link(PREFIX + "/guides", lang)}">Guides</a><a href="{link(PREFIX + "/methodologie", lang)}">{t("Méthode", "Method")}</a>'
              f'</div></details>{NAV_SCRIPT}')
    return (f'{desktop}<a class="btn btn-amber" href="{order_path(lang)}">{t("Commander", "Order")}<span class="nav-price"> · {price}</span></a>'
            f'{region_switch("fr", lang, alt)}{mobile}')


def footer(lang: str = "fr") -> str:
    t = tr(lang)
    return f"""<footer><div class="wrap"><div><a class="brand" href="{home(lang)}" style="margin-bottom:14px">{LOGO}<span>{BRAND}</span></a>
<p>{t("Weather Evidence n'est pas affilié à Météo-France ni à aucun organisme public. Les relevés reprennent des données "
      "publiques ; ce ne sont pas des certificats officiels ni des expertises.",
      "Weather Evidence is not affiliated with Météo-France or any public body. Reports compile public data; they are "
      "not official certificates or expert opinions.")}</p></div>
<div><p class="links"><a href="{link(PREFIX + "/methodologie", lang)}">{t("Méthode", "Method")}</a><a href="{link(PREFIX + "/guides", lang)}">Guides</a>
<a href="{link(PREFIX + "/tempetes", lang)}">{t("Tempêtes", "Storms")}</a><a href="{home(lang)}#faq">{t("Questions", "Questions")}</a><a href="{order_path(lang)}">{t("Commander", "Order")}</a></p>
<p class="links"><a href="{link(PREFIX + "/cgv", lang)}">{t("CGV", "Terms of sale")}</a><a href="{link(PREFIX + "/confidentialite", lang)}">{t("Confidentialité", "Privacy")}</a>
<a href="{link(PREFIX + "/mentions-legales", lang)}">{t("Mentions légales", "Legal notice")}</a><a href="/" hreflang="en">USA (English)</a></p>
<p>{t("Contact :", "Contact:")} <a href="mailto:{SUPPORT_EMAIL}">{SUPPORT_EMAIL}</a></p>
<p>{DOMAIN} · {t("Paiement géré par Creem, notre revendeur (merchant of record)", "Payments processed by Creem, our merchant of record")}</p></div></div></footer>"""


FOOTER = footer("fr")


def kind_options(selected: str | None, lang: str = "fr") -> str:
    sel = kind_of("fr-" + (selected or ""))
    return "".join(f'<option value="{k}"{" selected" if k == sel else ""}>{escape(kind_label(k, lang))}</option>'
                   for k in KINDS)


def order_form(v: dict, error: str = "", ask_coords: bool = False, lang: str = "fr") -> str:
    t = tr(lang)
    g = lambda k: escape(str(v.get(k) or ""), quote=True)  # noqa: E731
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    show_coords = ask_coords or bool(v.get("lat"))
    err = f'<p class="err" role="alert">{escape(error)}</p>' if error else ""
    return f"""<div class="form-card" id="order">{err}
<form method="post" action="{order_path(lang)}" id="order-form" novalidate>
<label for="address" style="margin-top:0">{t("Adresse du bien", "Property address")}</label>
<div class="ac"><input id="address" name="address" autocomplete="off" value="{g('address')}" role="combobox"
 aria-autocomplete="list" aria-expanded="false" aria-controls="ac-list" placeholder="{t("Commencez à taper l'adresse", "Start typing the address")}">
<ul id="ac-list" role="listbox" hidden></ul></div>
<p class="fine" id="addr-hint" aria-live="polite"></p>
<div id="map-wrap" hidden><div class="locate"><span class="fine" style="margin:0">{t("Ou cliquez sur la carte. L'adresse et le point restent synchronisés.", "Or click the map. The address and the pin stay in sync.")}</span><span class="pinned" id="pinned">{PIN_ICON}<span>{t("Point placé", "Pin placed")}</span></span></div>
<div id="map"></div><p class="fine" id="map-note" aria-live="polite">{t("Tapez l'adresse ci-dessus ou cliquez sur le bien sur la carte.", "Type the address above or click the property on the map.")}</p></div>
<div id="coords" class="row2" {"" if show_coords else "hidden"}><label>Latitude<input name="lat" id="lat" inputmode="decimal"
 value="{g('lat')}" placeholder="48.39040"></label><label>Longitude<input name="lon" id="lon" inputmode="decimal"
 value="{g('lon')}" placeholder="-4.48610"></label></div>
<label for="type">{t("Type de sinistre", "Type of claim")}</label>
<select id="type" name="type">{kind_options(v.get("type"), lang)}</select>
<p class="fine">{t("Il décide seulement de ce que la première page montre en premier : chaque relevé contient toutes les mesures (vent, pluie, orage et grêle, gel et neige, brouillard, vigilances).",
                   "It only decides what page 1 shows first: every report holds all the measurements (wind, rain, thunderstorms and hail, frost and snow, fog, warnings).")}</p>
<div class="row2"><label>{t("Date du sinistre", "Date of loss")}<input type="date" name="loss_date" required min="{MIN_DATE.isoformat()}"
max="{yesterday}" value="{g('loss_date')}"></label>
<label>{t("E-mail de réception", "Email for the report")}<input type="email" name="email" required autocomplete="email" value="{g('email')}"
placeholder="{t("vous@exemple.fr", "you@example.com")}"></label></div>
<button class="btn btn-amber btn-block" type="submit">{t("Continuer", "Continue")}</button>
<p class="fine">{t(f"France métropolitaine et Corse, dates depuis {MIN_DATE.year} jusqu'à hier. Vous verrez l'emplacement exact avant de payer.",
                   f"Mainland France and Corsica, dates from {MIN_DATE.year} to yesterday. You see the exact location before paying. The report is in French, the language your insurer reads.")}</p>
</form></div>"""


def order_page(form: str, price: str, lang: str = "fr") -> str:
    t = tr(lang)
    items = "".join(f"<li>{x}</li>" for x in (
        [t("Vent, pluie, grêle, gel, brouillard", "Wind, rain, hail, frost, fog"),
         t("Pluie à l'adresse heure par heure", "Rain at the address, hour by hour"),
         t("Vigilances Météo-France", "Météo-France warnings"), t("PDF en une minute", "PDF in about a minute")]))
    return f"""<div class="page page-form order-wrap"><ol class="stepper"><li class="on">1 · {t("Adresse et date", "Address and date")}</li>
<li>2 · {t("Vérification et paiement", "Check and pay")}</li><li>3 · {t("Téléchargement", "Download")}</li></ol>
<h1>{t("Où et quand le sinistre a-t-il eu lieu ?", "Where and when did the loss happen?")}</h1>
<p class="lede">{t(f"Indiquez l'adresse du bien ou placez un point sur la carte, puis la date du sinistre. {price} le relevé.",
                   f"Enter the property's address in France or place a pin on the map, then the date of loss. {price} per report.")}</p>
{form}
<ul class="includes">{items}</ul></div>"""


# Claim cards on the landing page: (claim type, title, picture, what the report shows, situations, guide).
# Pictures: open-licence photos shared with the US cards (credited under the grid), or a header drawn from the
# sample's own data (static/fr/carte-<kind>.svg, scripts/fr_sample.py).
PERILS = [
    ("tempete", "Tempête, coup de vent", "fr/carte-tempete.svg",
     f"La rafale maximale de chaque station proche, son heure, sa distance, et le seuil de {THRESHOLDS_KMH[0]} km/h "
     f"(ou {THRESHOLDS_KMH[1]} km/h) de votre contrat.",
     ["Toiture, tuiles, cheminée", "Arbre tombé, clôture, portail", "Véranda, volets, antenne"],
     "tempete-100-km-h-assurance"),
    ("grele", "Grêle, orage", "photo-car-hail-damage.webp",
     "La grêle et les orages observés par les stations principales, la vigilance orages, les rafales et la pluie "
     "intense heure par heure.",
     ["Carrosserie, pare-brise", "Toiture, velux, panneaux solaires", "Dégâts après un orage"],
     "grele-assurance-preuve"),
    ("eau", "Fortes pluies, inondation", "fr/carte-eau.svg",
     "La pluie tombée à votre adresse même, heure par heure (maille de 1 km), la vigilance pluie et crues, les "
     "arrêtés de catastrophe naturelle.",
     ["Dégât des eaux, infiltration", "Sous-sol, garage inondé", "Ruissellement, coulée de boue"],
     "pluie-degat-des-eaux-inondation"),
    ("gel", "Gel, canalisations gelées", "photo-frozen-pipes.webp",
     "Les températures heure par heure sur la semaine, les heures sous 0 °C, la plus longue période de gel, la neige.",
     ["Canalisation ou compteur gelé", "Chaudière, piscine", "Poids de la neige"],
     "gel-canalisations-assurance"),
    ("route", "Accident de la route", "photo-car-accident.webp",
     "La visibilité et le brouillard, la température de l'air et de la chaussée, le verglas, la pluie et le vent "
     "à l'heure de l'accident.",
     ["Verglas, plaque de glace", "Brouillard, visibilité réduite", "Chaussée mouillée, aquaplaning"],
     "accident-verglas-brouillard-meteo"),
    ("autre", "Refus, autre sinistre", "fr/carte-autre.svg",
     "Toutes les mesures de la veille, du jour et du lendemain, station par station, pour vérifier ce que retient "
     "l'assureur.",
     ["Contester un refus d'indemnisation", "Dater un épisode", "Je ne sais pas quel type choisir"],
     "refus-assurance-tempete"),
]
# The same cards in English: claim type → (title, text, situations).
PERILS_EN = {
    "tempete": ("Storm, high wind",
                f"The highest gust at each nearby station, its time and distance, and your policy's "
                f"{THRESHOLDS_KMH[0]} km/h (or {THRESHOLDS_KMH[1]} km/h) threshold.",
                ["Roof, tiles, chimney", "Fallen tree, fence, gate", "Conservatory, shutters, aerial"]),
    "grele": ("Hail, thunderstorm",
              "Hail and thunderstorms observed by the main stations, the thunderstorm warning, gusts and heavy rain "
              "hour by hour.", ["Car body, windscreen", "Roof, skylights, solar panels", "Damage after a storm"]),
    "eau": ("Heavy rain, flooding",
            "The rain that fell on your address itself, hour by hour (1 km grid), rain and flood warnings, natural "
            "disaster decrees.", ["Water damage, leaks", "Flooded basement or garage", "Runoff, mudslide"]),
    "gel": ("Frost, frozen pipes",
            "Hour-by-hour temperatures over the week, hours below 0 °C, the longest frost spell, snow.",
            ["Frozen pipe or water meter", "Boiler, swimming pool", "Weight of snow"]),
    "route": ("Road accident",
              "Visibility and fog, air and road surface temperature, ice, rain and wind at the time of the accident.",
              ["Black ice", "Fog, poor visibility", "Wet road, aquaplaning"]),
    "autre": ("Refused claim, other",
              "Every measurement for the day before, the day and the day after, station by station, to check what "
              "the insurer relied on.", ["Challenge a refused claim", "Date an event", "Not sure which type to pick"]),
}
ART = Path(__file__).resolve().parent.parent / "static" / "fr" / "art.json"


def _art() -> dict | None:
    return json.loads(ART.read_text()) if ART.exists() else None


def _peril_card(k, title, pic, text, when, guide, lang: str = "fr") -> str:
    t = tr(lang)
    if lang == "en":
        title, text, when = PERILS_EN.get(k, (title, text, when))
    items = "".join(f"<li>{escape(x)}</li>" for x in when)
    page = next((r.url(lang) for r in RELEVES if r.kind == k), None)
    href, link = ((page, t("Voir ce relevé", "See this report")) if page else
                  (f"{order_path(lang)}?type={k}", t("Commander ce relevé", "Order this report")))
    return f"""<a class="rt-card" href="{href}"><span class="rt-ph"><img loading="lazy" width="800"
height="500" src="{asset(pic)}" alt=""><b>{escape(title)}</b></span>
<span class="rt-body"><span class="rt-text">{escape(text)}</span><ul class="rt-when">{items}</ul>
<span class="rt-link">{link} <i aria-hidden="true">→</i></span></span></a>"""


def other_cards(kind: str, lang: str = "fr") -> str:
    """The claim cards for a claim-type page: the others, then the full report (the landing page)."""
    t = tr(lang)
    out = "".join(_peril_card(*p, lang=lang) for p in PERILS if p[0] not in (kind, "autre"))
    a = next(p for p in PERILS if p[0] == "autre")
    title = t("Relevé complet", "Full report")
    text = t("Toutes les mesures de la veille, du jour et du lendemain, pour tout sinistre ou pour contester un refus.",
             "Every measurement for the day before, the day and the day after, for any claim or to challenge a refusal.")
    card = _peril_card("full", title, a[2], text, PERILS_EN["autre"][2] if lang == "en" else a[4], a[5], lang=lang)
    return out + card.replace(f'href="{order_path(lang)}?type=full"', f'href="{home(lang)}"').replace(
        t("Commander ce relevé", "Order this report"), t("Voir ce relevé", "See this report"))


def credits(lang: str = "fr") -> str:
    from ..report_pages import PHOTOS
    t = tr(lang)
    used = ("car-hail-damage", "frozen-pipes", "car-accident")

    def one(p):
        lic = f'<a href="{p[4]}" rel="noopener license" target="_blank">{p[2]}</a>' if p[4] else p[2]
        return f'<a href="{p[3]}" rel="noopener" target="_blank">{p[1]}</a> ({lic})'
    return (f'<p class="rt-credit">{t("Photos recadrées et teintées", "Photos, cropped and toned")} : '
            f'{", ".join(one(PHOTOS[u]) for u in used)}. '
            + t("Les autres visuels sont tracés à partir des mesures d'un vrai relevé (Brest, tempête Ciarán).",
                "The other pictures are drawn from the measurements of a real report (Brest, Storm Ciarán).")
            + "</p>")


_credits = credits


def landing(price: str, has_sample: bool, lang: str = "fr") -> str:
    t = tr(lang)
    order = order_path(lang)
    sample_href = "#exemple" if has_sample else "#contenu"
    card = _sample_card(lang) or f"""<div class="rp rp-auto"><div class="rp-head">{mark_svg(24)}<div><div class="k">Ce que dit la première page</div>
<b>Votre adresse, la date du sinistre</b><span>Heure de Paris, de 0 h à 24 h</span></div></div>
<div class="rp-foot"><span>Données publiques Météo-France</span><a href="{PREFIX}/methodologie">Comment c'est fait →</a></div>
</div>"""
    hero = f"""<section class="hero"><div class="wrap hero-main">
<div><p class="eyebrow">{t("Relevé météo · toute adresse en France", "Weather report · any address in France")}</p>
<h1>{t("Quel temps faisait-il chez vous le jour du sinistre ?", "What was the weather at your home on the day of the loss?")}</h1>
<p class="lede">{t("Vérifiez gratuitement ce que Météo-France a mesuré près de votre adresse ce jour-là : "
                   "températures, pluie, rafales, orage, grêle. Si c'est utile pour votre dossier, le relevé PDF complet (station, "
                   "distance, heure de la rafale, pluie à l'adresse, gel, neige) est à " + price + ".",
                   "Check for free what Météo-France measured near your address that day: temperatures, rain, gusts, "
                   "thunderstorms, hail. If it helps your claim, the full PDF report (station, distance, time of the gust, rain "
                   "at the address, frost, snow) is " + price + ", in French, the language of your claim.")}</p>
<div class="hero-check">{fr_check.hero(lang, sample_href=sample_href, order_href=order)}</div>
<ul class="assure"><li>{t("France métropolitaine et Corse", "Mainland France and Corsica")}</li><li>{t("Résultat en secondes", "Answer in seconds")}</li><li>{t(f"Relevé PDF dès {MIN_DATE.year}", f"Reports from {MIN_DATE.year}")}</li></ul></div>
{card}</div>
<div class="hero-strip"><div class="wrap"><span>{t("Construit à partir des données publiques de", "Built from public data by")}</span><b>Météo-France</b>
<b>Base Adresse Nationale</b><b>Géorisques</b></div></div></section>"""

    art = _art()
    if art:
        sfx = "_en" if lang == "en" and "rows_en" in art else ""
        obs = "".join(f'<div class="rowi"><span>{x}</span><span class="chip">{escape(c)}</span></div>'
                      for x, c in art["rows" + sfx])
        what = f"""<section id="contenu"><div class="wrap">
<div class="section-head"><p class="eyebrow">{t("Ce que vous obtenez", "What you get")}</p><h2>{t("Les réponses aux trois questions de tout sinistre météo.", "Answers to the three questions every weather claim asks.")}</h2></div>
<div class="grid3">
<article class="q"><div class="vis">{art["wind" + sfx]}<div class="vis-cap">{escape(art["wind_cap" + sfx])}</div></div>
<h3>{t("Quelle était la force du vent ?", "How strong was the wind?")}</h3><p>{t(
    "Rafales, vent moyen, pluie et température mesurés heure par heure aux stations Météo-France les plus proches. "
    "Chaque mesure nomme sa station, sa distance et sa direction.",
    "Gusts, mean wind, rain and temperature measured hour by hour at the nearest Météo-France stations. Each reading "
    "names its station, its distance and its direction.")}</p></article>
<article class="q"><div class="vis">{art["rain" + sfx]}<div class="vis-cap">{escape(art["rain_cap" + sfx])}</div></div>
<h3>{t("Combien de pluie chez vous ?", "How much rain fell at your home?")}</h3><p>{t(
    "La pluie tombée sur votre adresse même, heure par heure, d'après la réanalyse radar et pluviomètres de "
    "Météo-France (maille de 1 km), avec les pluviomètres proches.",
    "The rain that fell on your address itself, hour by hour, from Météo-France's radar and rain-gauge reanalysis "
    "(1 km grid), with the nearby gauges.")}</p></article>
<article class="q"><div class="vis"><div class="rows">{obs}</div></div>
<h3>{t("Qu'a signalé Météo-France ?", "What did Météo-France report?")}</h3><p>{t(
    "Les vigilances en vigueur dans le département, la grêle, les orages, le verglas et le brouillard observés par les "
    "stations principales, et les arrêtés de catastrophe naturelle.",
    "The weather warnings in force in the département, hail, thunderstorms, ice and fog observed by the main "
    "stations, and natural disaster decrees.")}</p></article>
</div>
<div class="also"><span>{t("Dans chaque relevé :", "In every report:")}</span><span class="t">{t("Carte des stations", "Station map")}</span>
<span class="t">{t("Veille et lendemain", "Day before and after")}</span><span class="t">{t("Température de la chaussée", "Road surface temperature")}</span>
<span class="t">{t("Lignes Météo-France brutes", "Raw Météo-France rows")}</span><span class="t">{t("Empreintes des sources", "Source fingerprints")}</span></div></div></section>"""
    else:
        what = ""

    perils = "".join(_peril_card(*p, lang=lang) for p in PERILS)
    guides = " · ".join(f'<a href="{link(PREFIX + "/guides/" + p[5], lang)}">{escape(PERILS_EN[p[0]][0] if lang == "en" else p[1])}</a>'
                        for p in PERILS)
    claims = f"""<section id="sinistres" class="alt"><div class="wrap">
<div class="section-head"><p class="eyebrow">{t("Votre sinistre", "Your claim")}</p><h2>{t("Un relevé pour chaque sinistre lié à la météo.", "A report for every weather-related claim.")}</h2>
<p class="lede">{t("Vous choisissez le type de sinistre à la commande : la première page commence par lui. Chaque relevé "
                   "contient pourtant toutes les mesures, parce qu'un dégât des eaux vient parfois d'un orage de grêle, "
                   "et qu'un refus se conteste souvent avec une mesure qu'on n'attendait pas.",
                   "You pick the type of claim when you order: page 1 starts with it. Every report still holds all the "
                   "measurements, because water damage sometimes comes from a hailstorm, and a refusal is often "
                   "challenged with a reading nobody expected.")}</p></div>
<div class="rt-grid rt-three rt-compact">{perils}</div>{credits(lang)}
<p class="guides-line"><b>{t("Les guides :", "Guides:")}</b> {guides}</p></div></section>"""

    sample = ""
    if art and art.get("gallery"):
        pdf = asset("fr/exemple-releve.pdf")
        thumbs = "".join(
            f'<a href="{pdf}#page={g[0]}" target="_blank" rel="noopener"><div class="thumb">'
            f'<img loading="lazy" src="{asset(f"fr/exemple-p{g[0]}.webp")}" alt="{t("Page", "Page")} {g[0]} : '
            f'{escape(g[2] if lang == "en" and len(g) > 2 else g[1], quote=True)}" width="935" height="1210"></div>'
            f'<span>{escape(g[2] if lang == "en" and len(g) > 2 else g[1])}</span>Page {g[0]}</a>'
            for g in art["gallery"])
        sample = f"""<section id="exemple"><div class="wrap">
<div class="section-head"><p class="eyebrow">{t("Exemple de relevé", "Sample report")}</p><h2>{t("Lisez un vrai relevé avant d'acheter.", "Read a real report before you buy.")}</h2>
<p class="lede">{t(f"Le relevé complet de {art['pages']} pages pour le 10 rue de Siam à Brest, le 2 novembre 2023 (tempête Ciarán), sans retouche.",
                   f"The full {art['pages']}-page report for 10 rue de Siam in Brest on 2 November 2023 (Storm Ciarán), unedited and in French, as your insurer receives it.")}</p></div>
<div class="gallery">{thumbs}</div>
<div class="actions-row"><a class="btn btn-navy" href="{pdf}" target="_blank" rel="noopener">{t("Ouvrir l'exemple PDF", "Open the sample PDF")}</a></div>
</div></section>"""

    rows = [
        (t("Prix", "Price"), t("Gratuit", "Free"), f"<b>{price}</b>", t("30 à 40 € environ", "About €30 to €40"),
         t("Environ 75 à 80 €", "About €75 to €80")),
        (t("Délai", "Turnaround"), t("Immédiat", "Instant"), t("Une minute environ", "About a minute"),
         t("Quelques minutes à 48 h", "A few minutes to 48 h"), t("Plusieurs jours", "Several days")),
        (t("Pour une adresse précise", "For one exact address"), "no", "yes", "yes", "yes"),
        (t("Distance et direction de chaque station", "Distance and direction of every station"), "no", "yes",
         t("Selon le document", "Depends on the document"), t("Selon le document", "Depends on the document")),
        (t("Pluie à l'adresse heure par heure (1 km)", "Rain at the address hour by hour (1 km)"), "no", "yes",
         t("Selon le document", "Depends on the document"), t("Selon le document", "Depends on the document")),
        (t("Vent, pluie, gel, grêle et vigilance réunis", "Wind, rain, frost, hail and warnings together"), "no", "yes",
         t("Souvent un phénomène par document", "Often one phenomenon per document"),
         t("Selon le document", "Depends on the document")),
        (t("Délivré par Météo-France", "Issued by Météo-France"), "no", "no", "no", "yes"),
    ]
    raw, cert = t("Fichiers bruts", "Raw files"), t("Certificat Météo-France", "Météo-France certificate")
    priv = t("Prestataires privés", "Private providers")

    def cell(v):
        return {"yes": f'<span class="yes">{t("Oui", "Yes")}</span>', "no": f'<span class="no">{t("Non", "No")}</span>'}.get(
            v, f"<span>{v}</span>")

    body = "".join(f"<tr><td>{a}</td><td data-label='{raw}'>{cell(b)}</td><td class='us' data-label='{BRAND}'>"
                   f"{cell(c)}</td><td data-label='{priv}'>{cell(d)}</td><td data-label='{cert}'>{cell(e)}</td></tr>"
                   for a, b, c, d, e in rows)

    def card(i, title, us=False):
        items = "".join(f"<li><span class='k'>{r[0]}</span><span class='v'>{cell(r[i])}</span></li>" for r in rows)
        return f"<article class='cmp-card{' us' if us else ''}'><h3>{title}</h3><ul>{items}</ul></article>"

    compare = f"""<section id="compare" class="alt"><div class="wrap">
<div class="section-head"><p class="eyebrow">{t("Comparer", "Compare")}</p><h2>{t("Face aux données brutes et aux certificats.", "Against the raw data and the certificates.")}</h2>
<p class="lede">{t("Les données de Météo-France sont publiques, mais dispersées : fichiers de stations de plusieurs "
                   "millions de lignes, grilles radar, archives de vigilance. Le relevé en extrait ce qui compte pour "
                   "votre adresse et votre date. Si votre assureur exige le certificat délivré par Météo-France, le "
                   "relevé vous dit d'avance ce que les mesures montrent.",
                   "Météo-France's data is public but scattered: station files of several million rows, radar grids, "
                   "warning archives. The report pulls out what matters for your address and date. If your insurer "
                   "requires the certificate issued by Météo-France, the report tells you beforehand what the "
                   "measurements show.")}</p></div>
<table class="compare"><thead><tr><th></th><th>{t("Fichiers bruts (data.gouv.fr)", "Raw files (data.gouv.fr)")}</th><th class="us">{BRAND}</th>
<th>{t("Prestataires privés (certificat ou attestation)", "Private providers (certificate)")}</th><th>{cert}</th></tr></thead><tbody>{body}</tbody></table>
<div class="cmp-cards">{card(2, BRAND, True)}{card(3, priv)}{card(4, cert)}{card(1, raw).replace("cmp-card'", "cmp-card cmp-minor'", 1)}</div>
</div></section>"""

    how = f"""<section id="how"><div class="wrap">
<div class="section-head"><p class="eyebrow">{t("Comment ça marche", "How it works")}</p><h2>{t("Commandé en une minute, livré dans la suivante.", "Ordered in a minute, delivered in another.")}</h2></div>
<ol class="steps">
<li><div><b>{t("Indiquez l'adresse, la date et le type de sinistre", "Enter the address, the date and the type of claim")}</b><span>{t(
    "Choisissez l'adresse dans les suggestions, ou placez un point sur la carte pour un bien isolé ou le lieu d'un accident.",
    "Pick the address from the suggestions, or place a pin on the map for an isolated property or an accident site.")}</span></div></li>
<li><div><b>{t("Vérifiez l'emplacement et payez", "Check the location and pay")}</b><span>{t(
    "Vous voyez le point exact sur la carte avant de payer. Paiement sécurisé par Creem.",
    "You see the exact spot on the map before paying. Secure checkout by Creem.")}</span></div></li>
<li><div><b>{t("Téléchargez le PDF", "Download the PDF")}</b><span>{t(
    "Construit à partir des données Météo-France pendant que vous patientez, et envoyé par e-mail.",
    "Built from Météo-France data while you wait, and sent by email.")}</span></div></li></ol></div></section>"""

    if lang == "en":
        faq_items = [
            ("Is it an official weather certificate?",
             "No. The report compiles the data Météo-France publishes, with the station, distance and direction of each "
             "reading. It is not issued by Météo-France and is not an expert opinion. If your insurer requires "
             f'Météo-France\'s own certificate, ask Météo-France for it; our <a href="{link(PREFIX + "/guides/certificat-intemperie", "en")}">'
             'guide to the certificate</a> explains how.'),
            ("Why is the report in French?",
             "It goes to a French insurer, so it uses the terms of French policies and of Météo-France: rafale (gust), "
             "vigilance (warning), arrêté de catastrophe naturelle (natural disaster decree). Its numbers, maps and "
             "charts read the same in any language."),
            ("Will my insurer accept it?",
             "The insurer decides, under your policy. The report gives the official measurements of the nearest "
             "stations and the rain at the address, with their sources, to support your claim or a challenge. It "
             "does not guarantee a payout."),
            ("Which type of claim should I pick?",
             "The one you are declaring. It only decides what page 1 shows first: every report holds all the "
             "measurements. If unsure, pick \"Other, or not sure\"."),
            ("How far away are the stations?",
             "It depends on the place: often a few kilometres, sometimes 15 or 20 km in the countryside. The report "
             "lists every station within 50 km with its distance and direction. Rain is given at your address itself, "
             "on a 1 km grid."),
            ("Which dates can I order?",
             f"Any finished day since {MIN_DATE.year}. Rain at the address (COMEPHORE reanalysis) is published one to "
             "two months after each month: for a more recent date the report uses the nearby rain gauges. Warnings "
             "are archived from 28 November 2022."),
            ("What if the report can't be produced?",
             "We are alerted automatically and deliver the report or refund you. See the "
             f'<a href="{link(PREFIX + "/cgv", "en")}">terms of sale</a>.'),
            ("Who takes the payment?",
             "Creem (creem.io), our reseller. It takes the payment, handles VAT and sends you the receipt. Questions "
             f'about an order: <a href="mailto:{SUPPORT_EMAIL}">{SUPPORT_EMAIL}</a>.'),
        ]
    else:
        faq_items = [
            ("Est-ce un certificat d'intempérie officiel ?",
             "Non. Le relevé reprend les données publiées par Météo-France, avec la station, la distance et la "
             "direction de chaque mesure. Il n'est pas délivré par Météo-France et n'est pas une expertise. Si votre "
             f'assureur exige le certificat de Météo-France, demandez-le-lui directement ; notre <a href="{PREFIX}/'
             'guides/certificat-intemperie">guide du certificat d\'intempérie</a> explique comment.'),
            ("Mon assureur l'acceptera-t-il ?",
             "C'est l'assureur qui décide, selon votre contrat. Le relevé donne les mesures officielles des stations "
             "les plus proches et la pluie à l'adresse, avec leurs sources : de quoi appuyer votre déclaration ou une "
             "contestation. Il ne garantit pas l'indemnisation."),
            ("Quel type de sinistre choisir ?",
             "Celui de votre déclaration. Il décide seulement de ce que la première page montre en premier : chaque "
             "relevé contient toutes les mesures. En cas de doute, choisissez « Autre, ou je ne sais pas »."),
            ("Le relevé prouve-t-il qu'il a grêlé chez moi ?",
             "Il dit si les stations principales proches ont observé de la grêle ou un orage ce jour-là, avec les "
             "rafales, la pluie à votre adresse heure par heure et la vigilance orages. La grêle tombe en couloirs "
             "étroits : une station peut ne pas l'avoir vue. Les stations ne mesurent pas la taille des grêlons, et "
             "les données de foudre détaillées sont commerciales."),
            ("À quelle distance sont les stations ?",
             "Cela dépend du lieu : souvent quelques kilomètres, parfois 15 ou 20 km à la campagne. Le relevé liste "
             "toutes les stations à moins de 50 km avec leur distance et leur direction. La pluie, elle, est donnée à "
             "votre adresse même, sur une maille de 1 km."),
            ("Quelles dates puis-je demander ?",
             f"Tout jour terminé depuis {MIN_DATE.year}. La pluie à l'adresse (réanalyse COMEPHORE) est publiée "
             "environ un à deux mois après chaque mois : pour une date plus récente, le relevé donne les pluviomètres "
             "proches. Les vigilances sont archivées depuis le 28 novembre 2022."),
            ("Que se passe-t-il si le relevé ne peut pas être produit ?",
             f"Nous sommes prévenus automatiquement et vous livrons le relevé ou vous remboursons. Voir les "
             f'<a href="{PREFIX}/cgv">conditions générales</a>.'),
            ("Qui encaisse le paiement ?",
             "Creem (creem.io), notre revendeur. Il encaisse le paiement, calcule la TVA et vous envoie le reçu. "
             f'Question sur une commande : <a href="mailto:{SUPPORT_EMAIL}">{SUPPORT_EMAIL}</a>.'),
        ]
    faq = "".join(f"<details><summary>{escape(q)}</summary><p>{a}</p></details>" for q, a in faq_items)
    faq_html = f"""<section class="alt" id="faq"><div class="wrap">
<div class="section-head center"><p class="eyebrow">Questions</p><h2>{t("Questions fréquentes.", "Common questions.")}</h2></div>
<div class="faq">{faq}</div></div></section>"""
    cta = f"""<section class="cta cta-check"><div class="wrap"><h2>{t("Le temps qu'il faisait chez vous, le jour du sinistre.", "The weather at your home, on the day of the loss.")}</h2>
<p>{t(f"Vérifiez gratuitement. Le relevé complet est à {price}, pour toute adresse en France métropolitaine.",
      f"Check for free. The full report is {price}, for any address in mainland France.")}</p>
{fr_check.check_form(fr_check.path(lang), fr_check.words(lang), fr_check.api(lang), variant="plain")}</div></section>"""
    return hero + what + claims + sample + compare + how + faq_html + cta


FAQ_JSONLD_SOURCE = "landing"   # the FAQ above is visible on the page; no FAQPage markup (Google limits it)


def confirm(o: dict, price: str, oid: str, token: str, back: str, payments_ready: bool, error: str = "",
            lang: str = "fr") -> str:
    t = tr(lang)
    d = date.fromisoformat(o["loss_date"])
    how = (t(f"point sur la carte {o['lat']:.5f}, {o['lon']:.5f}", f"map pin {o['lat']:.5f}, {o['lon']:.5f}")
           if o["lat"] is not None else t("adresse trouvée dans la Base Adresse Nationale",
                                          "address found in the national address database"))
    lat, lon = o.get("site_lat"), o.get("site_lon")
    cmap = (f'<div id="confirm-map" data-lat="{lat}" data-lon="{lon}" role="img" '
            f'aria-label="{t("Carte de l&#39;emplacement du relevé", "Map of the report location")}"></div>'
            if lat is not None else "")
    unavailable = "" if payments_ready else (f'<p class="err">{t("Le paiement n&#39;est pas encore configuré sur ce serveur.", "Payments are not configured on this server yet.")}</p>')
    err = f'<p class="err" role="alert">{escape(error)}</p>' if error else ""
    kind = kind_of(o.get("report_type"))
    return f"""<div class="panel">{cmap}<dl>
<dt>{t("Emplacement", "Location")}</dt><dd><b>{escape(o['matched_address'] or o['address'])}</b><br><span class="fine">{escape(o['county'] or '')} · {how}</span></dd>
<dt>{t("Relevé", "Report")}</dt><dd>{t("Toutes les mesures de la journée ; en premier :", "Every measurement of the day; first:")} {escape(kind_label(kind, lang))}{t("", " (report in French)")}</dd>
<dt>{t("Date du sinistre", "Date of loss")}</dt><dd>{d.day:02d}/{d.month:02d}/{d.year}</dd><dt>{t("Envoi à", "Sent to")}</dt><dd>{escape(o['email'])}</dd>
<dt>{t("Prix", "Price")}</dt><dd><b>{price}</b> {t("TTC · un relevé, sans abonnement", "incl. VAT · one report, no subscription")}</dd></dl>{unavailable}{err}
<form method="post" action="{PREFIX}/commande/{oid}/{token}/paiement">
<label class="consent"><input type="checkbox" name="consent" value="1" required> {t(
    "Je demande la fourniture immédiate du relevé et je reconnais perdre mon droit de rétractation de 14 jours dès que "
    "le relevé m'est livré (article L221-28 du Code de la consommation).",
    "I ask for the report to be delivered immediately and I acknowledge that I lose my 14-day right of withdrawal once "
    "it is delivered (article L221-28 of the French Consumer Code).")}</label>
{adclicks.consent_box(lang) if any(o.get(k) for k in adclicks.KEYS) else ""}
<div class="actions"><button class="btn btn-amber" type="submit">{t("Commander et payer", "Order and pay")} {price}</button>
<a class="btn btn-ghost" href="{escape(back, quote=True)}">{t("Modifier", "Edit")}</a></div></form>
<p class="fine">{t("Le relevé est centré sur le point affiché. Si ce n'est pas le bien, choisissez Modifier et placez le point sur le bâtiment.",
                   "The report is centred on the pin shown. If it isn't the property, choose Edit and place the pin on the building.")}</p>
<p class="fine">{t(f'Le paiement est traité par Creem (creem.io), notre revendeur et marchand officiel (merchant of record), qui émet votre reçu. En payant, vous acceptez nos <a href="{PREFIX}/cgv">conditions générales de vente</a>. Le relevé est produit et livré immédiatement.',
                   f'Payment is processed by Creem (creem.io), our reseller and merchant of record, which issues your receipt. By paying you accept our <a href="{link(PREFIX + "/cgv", "en")}">terms of sale</a>. The report is produced and delivered immediately.')}</p></div>"""


STATUS_TEXT = {
    "wait_pay": ("En attente du paiement…", "<p class=\"fine\">Cette page se met à jour toute seule. Si vous avez fermé "
                 "la page de paiement sans payer, rien n'a été débité.</p>"),
    "building": ("Paiement reçu — production du relevé", "<p>Lecture des fichiers de stations Météo-France autour de "
                 "votre adresse. Une minute environ, parfois plus si les fichiers du département doivent être "
                 "téléchargés.</p><p class=\"fine\">Cette page se met à jour toute seule, et nous vous envoyons le "
                 "relevé à {email}.</p>"),
    "refunded": ("Cette commande a été remboursée", ""),
    "failed": ("Votre paiement est en sécurité, mais le relevé a rencontré un problème",
               "<p>Nous sommes prévenus et vous enverrons le relevé ou un remboursement à {email}.</p>"),
}
STATUS_TEXT_EN = {
    "wait_pay": ("Waiting for payment…", "<p class=\"fine\">This page updates by itself. If you closed the payment "
                 "page without paying, nothing was charged.</p>"),
    "building": ("Payment received — building your report", "<p>Reading the Météo-France station files around your "
                 "address. About a minute, sometimes more if the département's files must be downloaded first.</p>"
                 "<p class=\"fine\">This page updates by itself, and we email the report to {email}.</p>"),
    "refunded": ("This order was refunded", ""),
    "failed": ("Your payment is safe, but the report ran into a problem",
               "<p>We have been alerted and will send the report or a refund to {email}.</p>"),
}


def status_text(key: str, lang: str = "fr") -> tuple[str, str]:
    return (STATUS_TEXT_EN if lang == "en" else STATUS_TEXT)[key]


def releves_index(price: str, lang: str = "fr") -> str:
    """/fr/releves (/fr/en/reports): every report, like the US /reports page."""
    t = tr(lang)
    art = json.loads((Path(__file__).resolve().parent.parent / "static" / "fr" / "art.json").read_text())
    rows = [(t("Relevé complet", "Full report"), home(lang),
             t("Toutes les mesures de la veille, du jour et du lendemain, pour tout sinistre",
               "Every measurement of the day before, the day and the day after, for any claim"))]
    rows += [(r.name if lang == "fr" else releves._en(r, "name"), r.url(lang),
              r.menu if lang == "fr" else releves._en(r, "menu")) for r in RELEVES]
    table = "".join(f'<tr><th scope="row"><a href="{p}">{escape(n)}</a></th><td>{escape(x)}</td></tr>' for n, p, x in rows)
    cards = other_cards("", lang)    # the five claim types and the full report: two rows of three
    order = order_path(lang)
    note = "" if lang == "fr" else '<p class="fine">The reports themselves are in French, the language of French claims.</p>'
    return f"""<div class="rx"><div class="wrap"><nav class="crumbs" aria-label="{t("Fil d'Ariane", "Breadcrumb")}"><a
href="{home(lang)}">{t("Accueil", "Home")}</a> / {t("Relevés", "Reports")}</nav>
<p class="eyebrow">{t("Relevés", "Reports")}</p><h1>{t("Un relevé pour votre sinistre", "A report for your claim")}</h1>
<p class="lede">{t("Chaque relevé est construit à partir des données publiques de Météo-France. Le relevé complet "
                   "contient tout pour une adresse et une date ; les autres mettent en avant ce que votre sinistre "
                   "demande. " + price + " le PDF.",
                   "Every report is built from Météo-France's public data. The full report holds everything for an "
                   "address and a date; the others lead with what your claim needs. " + price + " for one PDF.")}</p>
{note}</div></div>
<section class="rs"><div class="wrap"><div class="rx-main"><div><p class="eyebrow">{t("Notre relevé de base", "Our standard report")}</p>
<h2>{t("Relevé complet", "Full report")}</h2>
<p class="lede">{t("Vent, pluie à l'adresse heure par heure, orage et grêle observés, gel, neige, verglas, brouillard et "
                   "vigilances, station par station avec distance et direction.",
                   "Wind, hourly rain at the address, observed thunderstorms and hail, frost, snow, ice, fog and "
                   "warnings, station by station with distance and direction.")} {art.get("pages", "")}
{t("pages dans l'exemple.", "pages in the sample.")}</p>
<div class="cta-row"><a class="btn btn-amber" href="{fr_check.path(lang)}">{t("Vérifier une adresse gratuitement", "Check an address for free")}</a>
<a class="btn btn-ghost" href="{order}">{t("Commander le relevé", "Order the report")} — {price}</a></div></div>
<a href="{SAMPLE_PDF}" target="_blank" rel="noopener"><img src="{asset("fr/exemple-p1.webp")}" width="935" height="1322"
alt="{t("Page 1 de l'exemple de relevé", "Page 1 of the sample report")}"></a></div>
<div class="section-head" style="margin:64px 0 28px"><p class="eyebrow">{t("Par type de sinistre", "By type of claim")}</p>
<h2>{t("Un relevé pour chaque type de sinistre.", "A report for each type of claim.")}</h2></div>
<div class="rt-grid rt-three">{cards}</div>{credits(lang)}</div></section>
<section class="rs alt"><div class="wrap"><div class="section-head"><p class="eyebrow">{t("Comparer", "Compare")}</p>
<h2>{t("Ce que chaque relevé met en avant.", "What each report leads with.")}</h2></div>
<table class="rs-tbl"><thead><tr><th scope="col">{t("Relevé", "Report")}</th><th scope="col">{t("Pour", "For")}</th>
</tr></thead><tbody>{table}</tbody></table>
<p class="fine">{t("Tous les relevés contiennent toutes les mesures du jour : seul l'ordre change.",
                   "Every report holds every measurement of the day: only the order changes.")}</p></div></section>
<section class="cta"><div class="wrap"><h2>{t("Vous ne savez pas lequel choisir ?", "Not sure which one you need?")}</h2>
<p>{t("Vérifiez d'abord votre adresse gratuitement. Le relevé complet couvre toute la journée, à toute adresse en France.",
      "Check your address for free first. The full report covers the whole day at any address in France.")}</p>
{fr_check.check_form(fr_check.path(lang), fr_check.words(lang), fr_check.api(lang), variant="plain")}</div></section>"""
