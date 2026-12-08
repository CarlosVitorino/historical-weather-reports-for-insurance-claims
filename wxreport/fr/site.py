"""The French pages (weatherevidence.com/fr): header, footer, landing page, order form and order pages.

Same look as the US site (site.CSS); text written for French storm claims, not translated from the US pages.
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
from ..site import CHEVRON, LOGO, PIN_ICON, asset
from . import MIN_DATE, PREFIX, THRESHOLDS_KMH, price_label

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
             f'<a href="{PREFIX}/tempetes">Tempêtes</a>')
    desktop = (f'<details class="ndrop"><summary>Ressources{CHEVRON}</summary><div class="ndrop-panel">{links}'
               f'<a href="/">Weather Evidence (USA, English)</a></div></details>')
    mobile = (f'<details class="mnav"><summary aria-label="Menu"><span></span><span></span><span></span></summary>'
              f'<div class="mnav-panel"><p class="mnav-h">Relevé</p><a href="{PREFIX}/commande">Commander</a>'
              f'<p class="mnav-h">Ressources</p>{links}<a href="/">USA (English)</a></div></details>')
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
<div class="row2"><label>Date du sinistre<input type="date" name="loss_date" required min="{MIN_DATE.isoformat()}"
max="{yesterday}" value="{g('loss_date')}"></label>
<label>E-mail de réception<input type="email" name="email" required autocomplete="email" value="{g('email')}"
placeholder="vous@exemple.fr"></label></div>
<button class="btn btn-amber btn-block" type="submit">Continuer</button>
<p class="fine">France métropolitaine et Corse, dates depuis {MIN_DATE.year} jusqu'à hier. Vous verrez l'emplacement
exact avant de payer.</p>
</form></div>"""


def order_page(form: str, price: str) -> str:
    items = "".join(f"<li>{x}</li>" for x in ["Rafales station par station", f"Seuils de {THRESHOLDS_KMH[0]} et "
                                              f"{THRESHOLDS_KMH[1]} km/h", "Heure par heure", "PDF en une minute"])
    return f"""<div class="order-wrap"><ol class="stepper"><li class="on">1 · Adresse et date</li>
<li>2 · Vérification et paiement</li><li>3 · Téléchargement</li></ol>
<h1>Où et quand le sinistre a-t-il eu lieu ?</h1>
<p class="lede">Indiquez l'adresse du bien ou placez un point sur la carte, puis la date du sinistre. {price} le relevé.</p>
{form}
<ul class="includes">{items}</ul></div>"""


def landing(price: str, has_sample: bool) -> str:
    t1, t2 = THRESHOLDS_KMH
    sample_btn = (f'<a class="btn btn-ghost-dark" href="{SAMPLE_PDF}" target="_blank" rel="noopener">Voir un exemple</a>'
                  if has_sample else f'<a class="btn btn-ghost-dark" href="#contenu">Ce que contient le relevé</a>')
    card = _sample_card() or f"""<div class="rp rp-auto"><div class="rp-head">{mark_svg(24)}<div><div class="k">Ce que dit la première page</div>
<b>Votre adresse, la date du sinistre</b><span>Heure de Paris, de 0 h à 24 h</span></div></div>
<dl class="facts">
<div><dt>Station la plus proche qui mesure le vent</dt><dd><b>Nom, distance, direction</b>ex. 7,1 km au sud-ouest</dd></div>
<div><dt>Rafale maximale ce jour-là</dt><dd><b>En km/h et en m/s</b>avec l'heure de la rafale</dd></div>
<div><dt>Seuil de {t1} km/h</dt><dd><b>Atteint ou non</b>à la station la plus proche, et à combien de stations à moins de 30 km</dd></div>
<div><dt>Catastrophe naturelle</dt><dd><b>Arrêtés pour la commune</b>autour de la date</dd></div></dl>
<div class="rp-foot"><span>Données publiques Météo-France</span><a href="{PREFIX}/methodologie">Comment c'est fait →</a></div>
</div>"""
    hero = f"""<section class="hero"><div class="wrap hero-main">
<div><p class="eyebrow">Relevé météo · toute adresse en France</p>
<h1>Quelle était la force du vent chez vous ?</h1>
<p class="lede">Les rafales mesurées par les stations Météo-France les plus proches de votre adresse, le jour du
sinistre, avec la distance et la direction de chaque station. Pour votre déclaration de sinistre tempête.</p>
<div class="cta-row"><a class="btn btn-amber" href="{PREFIX}/commande">Obtenir mon relevé — {price}</a>{sample_btn}</div>
<ul class="assure"><li>France métropolitaine et Corse</li><li>PDF en une minute environ</li><li>Sans abonnement</li></ul></div>
{card}</div>
<div class="hero-strip"><div class="wrap"><span>Construit à partir des données publiques de</span><b>Météo-France</b>
<b>Base Adresse Nationale</b><b>Géorisques</b></div></div></section>"""

    what = f"""<section id="contenu"><div class="wrap">
<div class="section-head"><p class="eyebrow">Ce que vous obtenez</p><h2>Les trois questions que pose un sinistre tempête.</h2></div>
<div class="grid3">
<article class="q"><h3>Le vent a-t-il atteint {t1} km/h ?</h3><p>La plupart des contrats définissent la tempête par des
vents d'au moins {t1} km/h (parfois {t2} km/h). Le relevé donne la rafale maximale de chaque station proche et dit si
le seuil est atteint.</p></article>
<article class="q"><h3>À quelle distance était la station ?</h3><p>La station la plus proche peut être à 10 ou 20 km.
Chaque mesure indique sa station, sa distance et sa direction par rapport à votre adresse, pour juger de sa
pertinence.</p></article>
<article class="q"><h3>À quelle heure ?</h3><p>Heure par heure à la station la plus proche : vent moyen, rafales et
heure exacte de la plus forte, pluie et température. Plus la veille et le lendemain, car une tempête passe souvent
minuit.</p></article></div>
<div class="also"><span>Aussi dans chaque relevé :</span><span class="t">Arrêtés de catastrophe naturelle</span>
<span class="t">Codes qualité Météo-France</span><span class="t">Heure de Paris</span><span class="t">Empreintes des
sources</span></div></div></section>"""

    rows = [
        ("Prix", "Gratuit", f"<b>{price}</b>", "Environ 60 à 75 €"),
        ("Délai", "Immédiat", "Une minute environ", "Plusieurs jours"),
        ("Pour une adresse précise", "no", "yes", "yes"),
        ("Distance et direction de chaque station", "no", "yes", "Selon le document"),
        ("Seuils de 100 et 80 km/h vérifiés", "no", "yes", "Selon le document"),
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
<p class="lede">Les mesures de Météo-France sont publiques, mais publiées en fichiers de plusieurs millions de lignes.
Le relevé en extrait ce qui compte pour votre adresse et votre date. Si votre assureur exige le certificat délivré par
Météo-France, le relevé vous dit d'avance ce que les stations ont mesuré.</p></div>
<table class="compare"><thead><tr><th></th><th>Fichiers bruts (data.gouv.fr)</th><th class="us">{BRAND}</th>
<th>Certificat Météo-France</th></tr></thead><tbody>{body}</tbody></table>
<div class="cmp-cards">{card(1, "Fichiers bruts")}{card(2, BRAND, True)}{card(3, "Certificat Météo-France")}</div>
</div></section>"""

    how = """<section id="how"><div class="wrap">
<div class="section-head"><p class="eyebrow">Comment ça marche</p><h2>Commandé en une minute, livré dans la suivante.</h2></div>
<ol class="steps">
<li><div><b>Indiquez l'adresse et la date</b><span>Choisissez l'adresse dans les suggestions, ou placez un point sur
la carte pour un bien isolé ou récent.</span></div></li>
<li><div><b>Vérifiez l'emplacement et payez</b><span>Vous voyez le point exact sur la carte avant de payer. Paiement
sécurisé par Creem.</span></div></li>
<li><div><b>Téléchargez le PDF</b><span>Construit à partir des données Météo-France pendant que vous patientez,
et envoyé par e-mail.</span></div></li></ol></div></section>"""

    faq_items = [
        ("Est-ce un certificat d'intempérie officiel ?",
         "Non. Le relevé reprend les mesures publiées par Météo-France, station par station, avec la distance et la "
         "direction de chaque station. Il n'est pas délivré par Météo-France et n'est pas une expertise. Si votre "
         "assureur exige le certificat de Météo-France, demandez-le-lui directement ; notre "
         f'<a href="{PREFIX}/guides/certificat-intemperie">guide du certificat d\'intempérie</a> explique comment.'),
        ("Mon assureur l'acceptera-t-il ?",
         "C'est l'assureur qui décide, selon votre contrat. Le relevé donne les mesures officielles des stations les "
         "plus proches, avec leur source, de quoi appuyer votre déclaration ou une contestation. Il ne garantit pas "
         "l'indemnisation."),
        ("À quelle distance sont les stations ?",
         "Cela dépend du lieu : souvent quelques kilomètres, parfois 15 ou 20 km à la campagne. Le relevé liste toutes "
         "les stations à moins de 50 km avec leur distance et leur direction."),
        ("Quelles dates puis-je demander ?",
         f"Tout jour terminé depuis {MIN_DATE.year}. Pour les jours très récents, les données peuvent être encore "
         "« brutes, non validées » : le relevé l'indique pour chaque valeur."),
        ("Et la grêle ou les inondations ?",
         "Le relevé donne la pluie heure par heure et les arrêtés de catastrophe naturelle de la commune. Les stations "
         "ne mesurent pas la taille des grêlons."),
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
    cta = f"""<section class="cta"><div class="wrap"><h2>Le vent mesuré près de chez vous, le jour du sinistre.</h2>
<p>{price} le relevé. Toute adresse en France métropolitaine.</p><a class="btn btn-amber" href="{PREFIX}/commande">
Commencer</a></div></section>"""
    return hero + what + compare + how + faq_html + cta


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
<dt>Relevé</dt><dd>Vent et intempéries, journée complète</dd>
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
