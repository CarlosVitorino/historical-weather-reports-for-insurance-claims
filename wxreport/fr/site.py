"""The French pages (weatherevidence.com/fr): header, footer, landing page, order form and order pages.

Same look as the US site (site.CSS); text written for French claims (storm, hail, rain and floods, frost and snow,
road accidents), not translated from the US pages.
Wording rules: never call the report a "certificat" or "officiel", never imply Météo-France issues or endorses it;
say what it contains and where each value comes from. Search terms like "certificat d'intempérie" appear where we
explain what that document is and how ours differs.
"""
import json
from datetime import date, timedelta
from html import escape
from pathlib import Path

from .. import BRAND, DOMAIN, SUPPORT_EMAIL
from ..brand import mark_svg
from ..site import CHEVRON, LOGO, PIN_ICON, asset, region_links, region_switch, NAV_SCRIPT
from . import KINDS, MIN_DATE, PREFIX, THRESHOLDS_KMH, kind_of, price_label
from .releves import BY_PATH as RELEVE_PAGES, MENU as REPORT_MENU, RELEVES

SAMPLE_PDF = "/static/fr/exemple-releve.pdf"     # shown once a real sample has been generated (scripts/fr_sample.py)
SAMPLE_MAP = Path(__file__).resolve().parent.parent / "static" / "fr" / "site-map.json"


def _sample_card() -> str | None:
    """The landing card: page 1 of the real sample report as a live map plus its key facts (like the US home)."""
    if not SAMPLE_MAP.exists():
        return None
    d = json.loads(SAMPLE_MAP.read_text())
    facts = "".join(f"<div><dt>{escape(k)}</dt><dd><b>{escape(v)}</b>{escape(n)}</dd></div>" for k, v, n in d["facts"])
    return f"""<div class="rp">
<div class="rp-head">{mark_svg(24)}<div><div class="k">Exemple de relevé · page 1</div>
<b>{escape(d["address"])}</b><span>Date du sinistre : {escape(d["date"])} (tempête Ciarán)</span></div></div>
<div id="hero-map" data-src="{asset("fr/site-map.json")}" role="img" aria-label="Carte des stations Météo-France autour de l'adresse"></div>
<ul class="mc-legend"><li><i class="lg lg-site"></i>Adresse</li><li><i class="lg lg-strong"></i>Rafale de 100 km/h ou plus</li>
<li><i class="lg lg-weak"></i>Rafale inférieure</li><li>Rafale max en km/h · cercles tous les {d["ring_step"]:g} km</li></ul>
<dl class="facts">{facts}</dl>
<div class="rp-foot"><span>Vraies mesures, vrai relevé</span><a href="{d["pdf"]}" target="_blank" rel="noopener">Ouvrir
l'exemple complet →</a></div>
</div>"""


def nav(price: str) -> str:
    links = (f'<a href="{PREFIX}/guides">Guides</a><a href="{PREFIX}/methodologie">Méthode</a>'
             f'<a href="{SAMPLE_PDF}">Exemple de relevé</a>')
    reports = "".join(f'<a href="{p}"><b>{escape(n)}</b><small>{escape(t)}</small></a>' for n, p, t in REPORT_MENU)
    desktop = (region_switch("fr") +
               f'<details class="ndrop"><summary>Relevés{CHEVRON}</summary><div class="ndrop-panel">{reports}</div></details>'
               f'<a class="hide-sm" href="{PREFIX}/tempetes">Tempêtes</a>'
               f'<details class="ndrop"><summary>Ressources{CHEVRON}</summary><div class="ndrop-panel">{links}</div></details>')
    mobile = (f'<details class="mnav"><summary aria-label="Menu"><span></span><span></span><span></span></summary>'
              f'<div class="mnav-panel"><p class="mnav-h">Relevés</p>'
              + "".join(f'<a href="{p}">{escape(n)}</a>' for n, p, _ in REPORT_MENU) +
              f'<p class="mnav-h">Ressources</p><a href="{PREFIX}/tempetes">Tempêtes</a>{links}'
              f'<p class="mnav-h">Région</p>{region_links("fr")}</div></details>{NAV_SCRIPT}')
    return f'{desktop}<a class="btn btn-amber" href="{PREFIX}/commande">Commander · {price}</a>{mobile}'


FOOTER = f"""<footer><div class="wrap"><div><a class="brand" href="{PREFIX}" style="margin-bottom:14px">{LOGO}<span>{BRAND}</span></a>
<p>Weather Evidence n'est pas affilié à Météo-France ni à aucun organisme public. Les relevés reprennent des données
publiques ; ce ne sont pas des certificats officiels ni des expertises.</p></div>
<div><p class="links"><a href="{PREFIX}/methodologie">Méthode</a><a href="{PREFIX}/guides">Guides</a>
<a href="{PREFIX}/tempetes">Tempêtes</a><a href="{PREFIX}#faq">Questions</a><a href="{PREFIX}/commande">Commander</a></p>
<p class="links"><a href="{PREFIX}/cgv">CGV</a><a href="{PREFIX}/confidentialite">Confidentialité</a>
<a href="{PREFIX}/mentions-legales">Mentions légales</a><a href="/" hreflang="en">USA (English)</a></p>
<p>Contact : <a href="mailto:{SUPPORT_EMAIL}">{SUPPORT_EMAIL}</a></p>
<p>{DOMAIN} · Paiement géré par Creem, notre revendeur (merchant of record)</p></div></div></footer>"""


def kind_options(selected: str | None) -> str:
    sel = kind_of("fr-" + (selected or ""))
    return "".join(f'<option value="{k}"{" selected" if k == sel else ""}>{escape(label)}</option>'
                   for k, (label, _) in KINDS.items())


def order_form(v: dict, error: str = "", ask_coords: bool = False) -> str:
    g = lambda k: escape(str(v.get(k) or ""), quote=True)  # noqa: E731
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    show_coords = ask_coords or bool(v.get("lat"))
    err = f'<p class="err" role="alert">{escape(error)}</p>' if error else ""
    return f"""<div class="form-card" id="order">{err}
<form method="post" action="{PREFIX}/commande" id="order-form" novalidate>
<label for="address" style="margin-top:0">Adresse du bien</label>
<div class="ac"><input id="address" name="address" autocomplete="off" value="{g('address')}" role="combobox"
 aria-autocomplete="list" aria-expanded="false" aria-controls="ac-list" placeholder="Commencez à taper l'adresse">
<ul id="ac-list" role="listbox" hidden></ul></div>
<p class="fine" id="addr-hint" aria-live="polite"></p>
<div id="map-wrap" hidden><div class="locate"><span class="fine" style="margin:0">Ou cliquez sur la carte. L'adresse
et le point restent synchronisés.</span><span class="pinned" id="pinned">{PIN_ICON}<span>Point placé</span></span></div>
<div id="map"></div><p class="fine" id="map-note" aria-live="polite">Tapez l'adresse ci-dessus ou cliquez sur le bien
sur la carte.</p></div>
<div id="coords" class="row2" {"" if show_coords else "hidden"}><label>Latitude<input name="lat" id="lat" inputmode="decimal"
 value="{g('lat')}" placeholder="48.39040"></label><label>Longitude<input name="lon" id="lon" inputmode="decimal"
 value="{g('lon')}" placeholder="-4.48610"></label></div>
<label for="type">Type de sinistre</label>
<select id="type" name="type">{kind_options(v.get("type"))}</select>
<p class="fine">Il décide seulement de ce que la première page montre en premier : chaque relevé contient toutes les
mesures (vent, pluie, orage et grêle, gel et neige, brouillard, vigilances).</p>
<div class="row2"><label>Date du sinistre<input type="date" name="loss_date" required min="{MIN_DATE.isoformat()}"
max="{yesterday}" value="{g('loss_date')}"></label>
<label>E-mail de réception<input type="email" name="email" required autocomplete="email" value="{g('email')}"
placeholder="vous@exemple.fr"></label></div>
<button class="btn btn-amber btn-block" type="submit">Continuer</button>
<p class="fine">France métropolitaine et Corse, dates depuis {MIN_DATE.year} jusqu'à hier. Vous verrez l'emplacement
exact avant de payer.</p>
</form></div>"""


def order_page(form: str, price: str) -> str:
    items = "".join(f"<li>{x}</li>" for x in ["Vent, pluie, grêle, gel, brouillard", "Pluie à l'adresse heure par heure",
                                              "Vigilances Météo-France", "PDF en une minute"])
    return f"""<div class="order-wrap"><ol class="stepper"><li class="on">1 · Adresse et date</li>
<li>2 · Vérification et paiement</li><li>3 · Téléchargement</li></ol>
<h1>Où et quand le sinistre a-t-il eu lieu ?</h1>
<p class="lede">Indiquez l'adresse du bien ou placez un point sur la carte, puis la date du sinistre. {price} le relevé.</p>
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
ART = Path(__file__).resolve().parent.parent / "static" / "fr" / "art.json"


def _art() -> dict | None:
    return json.loads(ART.read_text()) if ART.exists() else None


def _peril_card(k, title, pic, text, when, guide) -> str:
    items = "".join(f"<li>{escape(x)}</li>" for x in when)
    page = next((r.path for r in RELEVES if r.kind == k), None)
    href, link = (page, "Voir ce relevé") if page else (f"{PREFIX}/commande?type={k}", "Commander ce relevé")
    return f"""<a class="rt-card" href="{href}"><span class="rt-ph"><img loading="lazy" width="800"
height="500" src="{asset(pic)}" alt=""><b>{escape(title)}</b></span>
<span class="rt-body"><span class="rt-text">{escape(text)}</span><ul class="rt-when">{items}</ul>
<span class="rt-link">{link} <i aria-hidden="true">→</i></span></span></a>"""


def other_cards(kind: str) -> str:
    """The claim cards for a claim-type page: the others, then the full report."""
    out = "".join(_peril_card(*p) for p in PERILS if p[0] not in (kind, "autre"))
    a = next(p for p in PERILS if p[0] == "autre")
    full = ("autre", "Relevé complet", a[2], "Toutes les mesures de la veille, du jour et du lendemain, pour tout "
            "sinistre ou pour contester un refus.", a[4], a[5])
    return out + _peril_card(*full).replace(f'href="{PREFIX}/commande?type=autre"', f'href="{PREFIX}"').replace(
        "Commander ce relevé", "Voir ce relevé")


def _credits() -> str:
    from ..report_pages import PHOTOS
    used = ("car-hail-damage", "frozen-pipes", "car-accident")

    def one(p):
        lic = f'<a href="{p[4]}" rel="noopener license" target="_blank">{p[2]}</a>' if p[4] else p[2]
        return f'<a href="{p[3]}" rel="noopener" target="_blank">{p[1]}</a> ({lic})'
    return (f'<p class="rt-credit">Photos recadrées et teintées : {", ".join(one(PHOTOS[u]) for u in used)}. '
            "Les autres visuels sont tracés à partir des mesures d'un vrai relevé (Brest, tempête Ciarán).</p>")


def landing(price: str, has_sample: bool) -> str:
    sample_btn = (f'<a class="btn btn-ghost-dark" href="{SAMPLE_PDF}" target="_blank" rel="noopener">Voir un exemple</a>'
                  if has_sample else f'<a class="btn btn-ghost-dark" href="#contenu">Ce que contient le relevé</a>')
    card = _sample_card() or f"""<div class="rp rp-auto"><div class="rp-head">{mark_svg(24)}<div><div class="k">Ce que dit la première page</div>
<b>Votre adresse, la date du sinistre</b><span>Heure de Paris, de 0 h à 24 h</span></div></div>
<dl class="facts">
<div><dt>Vent</dt><dd><b>Rafale maximale</b>à la station la plus proche, avec sa distance et l'heure</dd></div>
<div><dt>Pluie</dt><dd><b>À votre adresse</b>heure par heure, maille de 1 km</dd></div>
<div><dt>Orage, grêle, gel, brouillard</dt><dd><b>Observés ou non</b>aux stations principales proches</dd></div>
<div><dt>Vigilance</dt><dd><b>Jaune, orange, rouge</b>en vigueur dans le département ce jour-là</dd></div></dl>
<div class="rp-foot"><span>Données publiques Météo-France</span><a href="{PREFIX}/methodologie">Comment c'est fait →</a></div>
</div>"""
    hero = f"""<section class="hero"><div class="wrap hero-main">
<div><p class="eyebrow">Relevé météo · toute adresse en France</p>
<h1>Quel temps faisait-il chez vous le jour du sinistre ?</h1>
<p class="lede">Vent, pluie, orage et grêle, gel, neige, verglas, brouillard : ce que Météo-France a mesuré et observé
autour de votre adresse ce jour-là, la pluie tombée sur votre adresse même et les vigilances en vigueur. Un PDF daté
et sourcé, pour votre déclaration de sinistre ou pour contester un refus.</p>
<div class="cta-row"><a class="btn btn-amber" href="{PREFIX}/commande">Obtenir mon relevé — {price}</a>{sample_btn}</div>
<ul class="assure"><li>France métropolitaine et Corse</li><li>Toute date depuis {MIN_DATE.year}</li><li>PDF en une minute environ</li></ul></div>
{card}</div>
<div class="hero-strip"><div class="wrap"><span>Construit à partir des données publiques de</span><b>Météo-France</b>
<b>Base Adresse Nationale</b><b>Géorisques</b></div></div></section>"""

    art = _art()
    if art:
        obs = "".join(f'<div class="rowi"><span>{t}</span><span class="chip">{escape(c)}</span></div>'
                      for t, c in art["rows"])
        what = f"""<section id="contenu"><div class="wrap">
<div class="section-head"><p class="eyebrow">Ce que vous obtenez</p><h2>Les réponses aux trois questions de tout sinistre météo.</h2></div>
<div class="grid3">
<article class="q"><div class="vis">{art["wind"]}<div class="vis-cap">{escape(art["wind_cap"])}</div></div>
<h3>Quelle était la force du vent ?</h3><p>Rafales, vent moyen, pluie et température mesurés heure par heure aux
stations Météo-France les plus proches. Chaque mesure nomme sa station, sa distance et sa direction.</p></article>
<article class="q"><div class="vis">{art["rain"]}<div class="vis-cap">{escape(art["rain_cap"])}</div></div>
<h3>Combien de pluie chez vous ?</h3><p>La pluie tombée sur votre adresse même, heure par heure, d'après la
réanalyse radar et pluviomètres de Météo-France (maille de 1 km), avec les pluviomètres proches.</p></article>
<article class="q"><div class="vis"><div class="rows">{obs}</div></div>
<h3>Qu'a signalé Météo-France ?</h3><p>Les vigilances en vigueur dans le département, la grêle, les orages, le
verglas et le brouillard observés par les stations principales, et les arrêtés de catastrophe naturelle.</p></article>
</div>
<div class="also"><span>Dans chaque relevé :</span><span class="t">Carte des stations</span>
<span class="t">Veille et lendemain</span><span class="t">Température de la chaussée</span>
<span class="t">Lignes Météo-France brutes</span><span class="t">Empreintes des sources</span></div></div></section>"""
    else:
        what = ""

    perils = "".join(_peril_card(*p) for p in PERILS)
    guides = " · ".join(f'<a href="{PREFIX}/guides/{p[5]}">{escape(p[1])}</a>' for p in PERILS)
    claims = f"""<section id="sinistres" class="alt"><div class="wrap">
<div class="section-head"><p class="eyebrow">Votre sinistre</p><h2>Un relevé pour chaque sinistre lié à la météo.</h2>
<p class="lede">Vous choisissez le type de sinistre à la commande : la première page commence par lui. Chaque relevé
contient pourtant toutes les mesures, parce qu'un dégât des eaux vient parfois d'un orage de grêle, et qu'un refus
se conteste souvent avec une mesure qu'on n'attendait pas.</p></div>
<div class="rt-grid rt-three">{perils}</div>{_credits()}
<p class="guides-line"><b>Les guides :</b> {guides}</p></div></section>"""

    sample = ""
    if art and art.get("gallery"):
        pdf = asset("fr/exemple-releve.pdf")
        thumbs = "".join(f'<a href="{pdf}#page={p}" target="_blank" rel="noopener"><div class="thumb">'
                         f'<img loading="lazy" src="{asset(f"fr/exemple-p{p}.webp")}" alt="Page {p} de l\'exemple : '
                         f'{escape(t, quote=True)}" width="935" height="1210"></div><span>{escape(t)}</span>Page {p}</a>'
                         for p, t in art["gallery"])
        sample = f"""<section id="exemple"><div class="wrap">
<div class="section-head"><p class="eyebrow">Exemple de relevé</p><h2>Lisez un vrai relevé avant d'acheter.</h2>
<p class="lede">Le relevé complet de {art["pages"]} pages pour le 10 rue de Siam à Brest, le 2 novembre 2023
(tempête Ciarán), sans retouche.</p></div>
<div class="gallery">{thumbs}</div>
<div class="actions-row"><a class="btn btn-navy" href="{pdf}" target="_blank" rel="noopener">Ouvrir l'exemple PDF</a>
<a href="{asset("fr/exemple-gel.pdf")}" target="_blank" rel="noopener">Exemple gel, canalisations</a>
<a href="{asset("fr/exemple-route.pdf")}" target="_blank" rel="noopener">Exemple accident de la route</a></div>
</div></section>"""

    rows = [
        ("Prix", "Gratuit", f"<b>{price}</b>", "Environ 60 à 75 €"),
        ("Délai", "Immédiat", "Une minute environ", "Plusieurs jours"),
        ("Pour une adresse précise", "no", "yes", "yes"),
        ("Distance et direction de chaque station", "no", "yes", "Selon le document"),
        ("Pluie à l'adresse heure par heure (1 km)", "no", "yes", "Selon le document"),
        ("Vent, pluie, gel, grêle et vigilance réunis", "no", "yes", "Selon le document"),
        ("Délivré par Météo-France", "no", "no", "yes"),
    ]

    def cell(v):
        return {"yes": '<span class="yes">Oui</span>', "no": '<span class="no">Non</span>'}.get(v, f"<span>{v}</span>")

    body = "".join(f"<tr><td>{a}</td><td data-label='Fichiers bruts'>{cell(b)}</td><td class='us' data-label='{BRAND}'>"
                   f"{cell(c)}</td><td data-label='Certificat Météo-France'>{cell(d)}</td></tr>" for a, b, c, d in rows)

    def card(i, title, us=False):
        items = "".join(f"<li><span class='k'>{r[0]}</span><span class='v'>{cell(r[i])}</span></li>" for r in rows)
        return f"<article class='cmp-card{' us' if us else ''}'><h3>{title}</h3><ul>{items}</ul></article>"

    compare = f"""<section id="compare" class="alt"><div class="wrap">
<div class="section-head"><p class="eyebrow">Comparer</p><h2>Entre les données brutes et le certificat officiel.</h2>
<p class="lede">Les données de Météo-France sont publiques, mais dispersées : fichiers de stations de plusieurs
millions de lignes, grilles radar, archives de vigilance. Le relevé en extrait ce qui compte pour votre adresse et
votre date. Si votre assureur exige le certificat délivré par Météo-France, le relevé vous dit d'avance ce que les
mesures montrent.</p></div>
<table class="compare"><thead><tr><th></th><th>Fichiers bruts (data.gouv.fr)</th><th class="us">{BRAND}</th>
<th>Certificat Météo-France</th></tr></thead><tbody>{body}</tbody></table>
<div class="cmp-cards">{card(1, "Fichiers bruts")}{card(2, BRAND, True)}{card(3, "Certificat Météo-France")}</div>
</div></section>"""

    how = """<section id="how"><div class="wrap">
<div class="section-head"><p class="eyebrow">Comment ça marche</p><h2>Commandé en une minute, livré dans la suivante.</h2></div>
<ol class="steps">
<li><div><b>Indiquez l'adresse, la date et le type de sinistre</b><span>Choisissez l'adresse dans les suggestions, ou
placez un point sur la carte pour un bien isolé ou le lieu d'un accident.</span></div></li>
<li><div><b>Vérifiez l'emplacement et payez</b><span>Vous voyez le point exact sur la carte avant de payer. Paiement
sécurisé par Creem.</span></div></li>
<li><div><b>Téléchargez le PDF</b><span>Construit à partir des données Météo-France pendant que vous patientez,
et envoyé par e-mail.</span></div></li></ol></div></section>"""

    faq_items = [
        ("Est-ce un certificat d'intempérie officiel ?",
         "Non. Le relevé reprend les données publiées par Météo-France, avec la station, la distance et la direction "
         "de chaque mesure. Il n'est pas délivré par Météo-France et n'est pas une expertise. Si votre assureur exige "
         f'le certificat de Météo-France, demandez-le-lui directement ; notre <a href="{PREFIX}/guides/'
         'certificat-intemperie">guide du certificat d\'intempérie</a> explique comment.'),
        ("Mon assureur l'acceptera-t-il ?",
         "C'est l'assureur qui décide, selon votre contrat. Le relevé donne les mesures officielles des stations les "
         "plus proches et la pluie à l'adresse, avec leurs sources : de quoi appuyer votre déclaration ou une "
         "contestation. Il ne garantit pas l'indemnisation."),
        ("Quel type de sinistre choisir ?",
         "Celui de votre déclaration. Il décide seulement de ce que la première page montre en premier : chaque "
         "relevé contient toutes les mesures. En cas de doute, choisissez « Autre, ou je ne sais pas »."),
        ("Le relevé prouve-t-il qu'il a grêlé chez moi ?",
         "Il dit si les stations principales proches ont observé de la grêle ou un orage ce jour-là, avec les rafales, "
         "la pluie à votre adresse heure par heure et la vigilance orages. La grêle tombe en couloirs étroits : une "
         "station peut ne pas l'avoir vue. Les stations ne mesurent pas la taille des grêlons, et les données de "
         "foudre détaillées sont commerciales."),
        ("À quelle distance sont les stations ?",
         "Cela dépend du lieu : souvent quelques kilomètres, parfois 15 ou 20 km à la campagne. Le relevé liste toutes "
         "les stations à moins de 50 km avec leur distance et leur direction. La pluie, elle, est donnée à votre "
         "adresse même, sur une maille de 1 km."),
        ("Quelles dates puis-je demander ?",
         f"Tout jour terminé depuis {MIN_DATE.year}. La pluie à l'adresse (réanalyse COMEPHORE) est publiée environ "
         "un à deux mois après chaque mois : pour une date plus récente, le relevé donne les pluviomètres proches. "
         "Les vigilances sont archivées depuis le 28 novembre 2022."),
        ("Que se passe-t-il si le relevé ne peut pas être produit ?",
         f"Nous sommes prévenus automatiquement et vous livrons le relevé ou vous remboursons. Voir les "
         f'<a href="{PREFIX}/cgv">conditions générales</a>.'),
        ("Qui encaisse le paiement ?",
         "Creem (creem.io), notre revendeur. Il encaisse le paiement, calcule la TVA et vous envoie le reçu. Question "
         f'sur une commande : <a href="mailto:{SUPPORT_EMAIL}">{SUPPORT_EMAIL}</a>.'),
    ]
    faq = "".join(f"<details><summary>{escape(q)}</summary><p>{a}</p></details>" for q, a in faq_items)
    faq_html = f"""<section class="alt" id="faq"><div class="wrap">
<div class="section-head center"><p class="eyebrow">Questions</p><h2>Questions fréquentes.</h2></div>
<div class="faq">{faq}</div></div></section>"""
    cta = f"""<section class="cta"><div class="wrap"><h2>Le temps qu'il faisait chez vous, le jour du sinistre.</h2>
<p>{price} le relevé. Toute adresse en France métropolitaine, toute date depuis {MIN_DATE.year}.</p>
<a class="btn btn-amber" href="{PREFIX}/commande">Commencer</a></div></section>"""
    return hero + what + claims + sample + compare + how + faq_html + cta


FAQ_JSONLD_SOURCE = "landing"   # the FAQ above is visible on the page; no FAQPage markup (Google limits it)


def confirm(o: dict, price: str, oid: str, token: str, back: str, payments_ready: bool, error: str = "") -> str:
    d = date.fromisoformat(o["loss_date"])
    how = (f"point sur la carte {o['lat']:.5f}, {o['lon']:.5f}" if o["lat"] is not None
           else "adresse trouvée dans la Base Adresse Nationale")
    lat, lon = o.get("site_lat"), o.get("site_lon")
    cmap = (f'<div id="confirm-map" data-lat="{lat}" data-lon="{lon}" role="img" '
            f'aria-label="Carte de l\'emplacement du relevé"></div>') if lat is not None else ""
    unavailable = "" if payments_ready else '<p class="err">Le paiement n\'est pas encore configuré sur ce serveur.</p>'
    err = f'<p class="err" role="alert">{escape(error)}</p>' if error else ""
    return f"""<div class="panel">{cmap}<dl>
<dt>Emplacement</dt><dd><b>{escape(o['matched_address'] or o['address'])}</b><br><span class="fine">{escape(o['county'] or '')} · {how}</span></dd>
<dt>Relevé</dt><dd>Toutes les mesures de la journée ; en premier : {escape(KINDS[kind_of(o.get("report_type"))][0])}</dd>
<dt>Date du sinistre</dt><dd>{d.day:02d}/{d.month:02d}/{d.year}</dd><dt>Envoi à</dt><dd>{escape(o['email'])}</dd>
<dt>Prix</dt><dd><b>{price}</b> TTC · un relevé, sans abonnement</dd></dl>{unavailable}{err}
<form method="post" action="{PREFIX}/commande/{oid}/{token}/paiement">
<label class="consent"><input type="checkbox" name="consent" value="1" required> Je demande la fourniture immédiate du
relevé et je reconnais perdre mon droit de rétractation de 14 jours dès que le relevé m'est livré (article L221-28
du Code de la consommation).</label>
<div class="actions"><button class="btn btn-amber" type="submit">Commander et payer {price}</button>
<a class="btn btn-ghost" href="{escape(back, quote=True)}">Modifier</a></div></form>
<p class="fine">Le relevé est centré sur le point affiché. Si ce n'est pas le bien, choisissez Modifier et placez le
point sur le bâtiment.</p>
<p class="fine">Le paiement est traité par Creem (creem.io), notre revendeur et marchand officiel (merchant of record),
qui émet votre reçu. En payant, vous acceptez nos <a href="{PREFIX}/cgv">conditions générales de vente</a>. Le relevé
est produit et livré immédiatement.</p></div>"""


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
