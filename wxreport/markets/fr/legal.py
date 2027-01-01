"""French legal pages: CGV (with the withdrawal-right waiver for digital content), privacy, mentions légales.

Mirrors wxreport/legal.py for French buyers. Consumer law that matters here:
* Article L221-28 13° Code de la consommation: no 14-day withdrawal for digital content supplied immediately, once
  the buyer has expressly asked for it and acknowledged losing the right. The confirm page asks for both
  (a required checkbox), and the order records it (event "consent_fr").
* Mentions légales (LCEN art. 6): who runs the site and who hosts it.
Until LEGAL_OWNER and LEGAL_ADDRESS are set the pages say they are drafts. To be reviewed by a lawyer before launch.
"""
from datetime import date
from html import escape

from ... import BRAND, DOMAIN, SUPPORT_EMAIL
from ...config import Settings
from ...content import Page
from ...legal import _address, _block, _owner, _run_by
from . import PREFIX, link, price_label, price_text

UPDATED = date(2026, 12, 11)
MAIL = f'<a href="mailto:{SUPPORT_EMAIL}">{SUPPORT_EMAIL}</a>'


def _draft(cfg: Settings) -> str:
    return "" if cfg.legal_owner and cfg.legal_address and cfg.legal_host else '<p class="err">Projet : non encore relu.</p>'


def _lines(v: str) -> list[str]:
    return [escape(x.strip()) for x in v.split("|") if x.strip()]


def _host(cfg: Settings) -> str:
    return "<br>".join(_lines(cfg.legal_host))


def _mediation(cfg: Settings) -> str:
    """Consumer mediation (Code de la consommation L612-1, L616-1): name the mediator, or say plainly there is none."""
    m = _lines(cfg.legal_mediator)
    if m:
        site = f' (<a href="{m[1]}" rel="noopener">{m[1]}</a>)' if len(m) > 1 and m[1].startswith("https://") else ""
        return (f"<p>En cas de litige non résolu avec nous, vous pouvez recourir gratuitement au médiateur de la "
                f"consommation : {m[0]}{site}, après nous avoir adressé une réclamation écrite.</p>")
    return ("<p>Nous ne participons pas à une procédure de règlement des litiges devant un organisme de médiation de "
            "la consommation. Vous pouvez toujours saisir le tribunal compétent.</p>")


def cgv(cfg: Settings) -> Page:
    price = price_label(cfg.price_cents("fr"))
    return Page(
        path=f"{PREFIX}/cgv", title=f"Conditions générales de vente — {BRAND}", h1="Conditions générales de vente",
        eyebrow="Informations légales", updated=UPDATED,
        description=f"Les conditions d'achat d'un relevé {BRAND} : un PDF pour une adresse et une date, {price} TTC, "
                    "paiement par Creem.",
        body=f"""{_draft(cfg)}
<p>Ces conditions s'appliquent à toute commande passée sur {DOMAIN}{PREFIX}. En commandant, vous les acceptez, ainsi
que notre <a href="{PREFIX}/confidentialite">politique de confidentialité</a>.</p>
<h2>Vendeur</h2>
<p>{BRAND} ({DOMAIN}){f" est exploité par {_run_by(cfg)}" if _run_by(cfg) else ""}. Contact : {MAIL}. Nous
répondons sous 3 jours ouvrés.</p>
<h2>Ce que vous achetez</h2>
<p>Un relevé au format PDF pour une adresse en France métropolitaine et une date. Il reprend les données publiques de
Météo-France (mesures horaires des stations), de la Base Adresse Nationale et de Géorisques, et indique pour chaque
mesure la station, sa distance et sa direction par rapport à l'emplacement que vous avez confirmé avant de payer. Le
relevé est généralement prêt en une minute environ ; vous le téléchargez depuis la page de votre commande et nous
l'envoyons à l'adresse e-mail indiquée.</p>
<h2>Ce que le relevé n'est pas</h2>
<ul><li>Ce n'est pas un certificat délivré par Météo-France, ni une expertise, ni un conseil juridique ou
d'assurance. {BRAND} n'est pas affilié à Météo-France.</li>
<li>Il ne décide pas d'une indemnisation : l'assureur décide, selon votre contrat.</li>
<li>Il montre ce que contiennent les données publiques. Les stations peuvent être à plusieurs kilomètres du bien, et
les données récentes peuvent ne pas être encore validées par Météo-France. Le relevé l'indique.</li></ul>
<h2>Prix et paiement</h2>
<ul><li>Chaque relevé coûte {price} TTC, payé une fois. Pas d'abonnement.</li>
<li>La commande est traitée par notre revendeur Creem (creem.io), marchand officiel (merchant of record) : Creem
encaisse le paiement, calcule la TVA, émet votre reçu et gère avec nous les questions de paiement et les
remboursements. Les conditions de Creem s'appliquent aussi à l'achat.</li></ul>
<h2>Droit de rétractation</h2>
<p>Le relevé est un contenu numérique fourni immédiatement après le paiement. Avant de payer, vous demandez
expressément cette fourniture immédiate et reconnaissez perdre votre droit de rétractation de 14 jours dès la
livraison (article L221-28, 13°, du Code de la consommation). Sans cet accord, la commande ne peut pas être payée.</p>
<h2>Remboursements</h2>
<ul><li><b>Relevé impossible à produire :</b> nous sommes prévenus automatiquement et vous livrons le relevé ou vous
remboursons intégralement.</li>
<li><b>Relevé défectueux :</b> si le PDF ne s'ouvre pas, porte sur un autre lieu ou une autre date que ceux confirmés,
ou présente des sections manquantes à cause d'une erreur de notre part, écrivez-nous sous 14 jours : nous le
refaisons ou le remboursons.</li>
<li>Un relevé livré conformément à la commande n'est pas remboursable, y compris s'il montre des vents faibles.</li></ul>
<h2>Garantie légale de conformité</h2>
<p>Le relevé est un contenu numérique. Vous bénéficiez de la garantie légale de conformité des contenus numériques
(articles L224-25-12 et suivants du Code de la consommation) : en cas de défaut de conformité, vous pouvez obtenir sa
mise en conformité ou, à défaut, son remboursement. Cette garantie s'ajoute aux engagements de remboursement
ci-dessus.</p>
<p>Pour toute demande, écrivez à {MAIL} depuis l'adresse utilisée pour la commande, avec la référence du relevé.</p>
<h2>Utilisation du relevé</h2>
<p>Vous pouvez utiliser le relevé pour votre dossier et le transmettre aux personnes concernées (assureur, expert,
avocat, artisan). Vous ne pouvez pas revendre les relevés ni les proposer comme votre propre produit.</p>
<h2>Responsabilité</h2>
<p>Dans les limites permises par la loi, notre responsabilité est limitée au prix payé pour le relevé concerné. Rien
ici ne limite les droits que vous tenez du droit de la consommation.</p>
<h2>Réclamations, médiation et droit applicable</h2>
<p>En cas de litige, écrivez-nous d'abord à {MAIL} : nous cherchons une solution avec vous.</p>
{_mediation(cfg)}
<p>Ces conditions sont régies par le droit de {escape(cfg.legal_law)} ; en tant que consommateur, vous conservez la
protection des règles impératives de la loi française si vous résidez en France.</p>""")


def privacy(cfg: Settings) -> Page:
    rows = [
        ("Votre adresse e-mail", "Livrer le relevé et vous répondre sur la commande", "Avec la commande"),
        ("L'adresse, le point sur la carte et la date indiqués", "Produire le relevé", "Avec la commande"),
        ("Le relevé et les données dont il est issu", "Vous permettre de le retélécharger ; une référence désigne "
         "toujours le même fichier", "Avec la commande"),
        ("Si vous demandez à être prévenu de la publication d'une journée : votre e-mail, l'adresse, la date, et si vous "
         "avez ouvert le lien", "Vous envoyer l'unique e-mail demandé, avec le résultat", "90 jours au plus, ou "
         "jusqu'à ce que vous l'effaciez par le lien de l'e-mail"),
        ("Votre achat : montant, date, numéro de commande Creem", "Notre comptabilité", "Durée légale"),
        ("Un identifiant de visiteur aléatoire, les pages vues, le site d'origine", "Comprendre comment on trouve "
         "le site et où la commande échoue", "Jusqu'à suppression des anciennes statistiques"),
        ("Si vous venez d'une de nos annonces Google : le code de clic que Google ajoute au lien (gclid)",
         "Indiquer à Google Ads qu'un achat vient de son annonce, seulement si vous cochez la case prévue avant de "
         "payer", "90 jours après le clic"),
    ]
    table = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in rows)
    return Page(
        path=f"{PREFIX}/confidentialite", title=f"Politique de confidentialité — {BRAND}",
        h1="Politique de confidentialité", eyebrow="Informations légales", updated=UPDATED,
        description=f"Les données que {BRAND} conserve et pourquoi : e-mail, détails de commande, un identifiant "
                    "aléatoire. Aucun traceur publicitaire.",
        body=f"""{_draft(cfg)}
<p>{_owner(cfg) + " exploite" if _owner(cfg) else "Nous exploitons"} {DOMAIN} et {"est responsable" if _owner(cfg) else "sommes responsables"} du traitement de vos données (RGPD) :<br>
{_block(_owner(cfg), _address(cfg), MAIL)}</p>
<h2>Ce que nous conservons, et pourquoi</h2>
<table class="ctable"><thead><tr><th>Quoi</th><th>Pourquoi</th><th>Durée</th></tr></thead><tbody>{table}</tbody></table>
<p>Nous ne conservons pas votre adresse IP. Base légale : l'exécution du contrat, et notre intérêt légitime à faire
fonctionner et améliorer le site.</p>
<h2>Cookies</h2>
<p>Un seul cookie interne, contenant un identifiant aléatoire, conservé un an, pour compter les visites et relier une
commande à la visite d'origine. Aucun cookie publicitaire ou de suivi tiers.</p>
<h2>Statistiques de visite</h2>
<p>Nous comptons les visites des pages publiques avec Umami, installé sur notre propre serveur. Umami ne dépose aucun
cookie et ne conserve pas votre adresse IP. Il enregistre la page, le site d'origine, le navigateur, le type
d'appareil, le pays et quelques clics (comme l'ouverture de la page de commande). Si vous arrivez par l'une de nos
annonces, il enregistre aussi la campagne et les mots de recherche qui l'ont affichée (les balises « utm » du lien).
Quand un paiement aboutit, il enregistre un seul événement « achat » avec le montant et la devise, sous une adresse
générique. Il ne voit jamais votre adresse, votre e-mail ni votre commande : les pages de commande ne sont pas
comptées. Nous ne transmettons ni votre visite ni votre achat aux plateformes publicitaires, sauf dans le cas décrit
ci-dessous.</p>
<h2>Mesure des achats issus de Google Ads</h2>
<p>Quand vous arrivez par l'une de nos annonces Google, Google ajoute un code de clic au lien (gclid). Notre serveur
le note avec votre identifiant de visiteur ; rien n'est déposé ni lu dans votre navigateur pour cela. Si vous achetez
ensuite un relevé, l'étape de paiement propose une case non cochée pour indiquer à Google Ads que l'achat vient de
son annonce. Seulement si vous la cochez, nous envoyons à Google le code de clic, l'heure de l'achat, le montant et
la devise, pour qu'il compte la vente sur l'annonce. Google ne reçoit jamais votre e-mail, votre adresse, votre
commande ni votre relevé, et nous ne nous en servons ni pour la personnalisation des annonces ni pour le
reciblage. Base légale : votre consentement (art. 6.1.a du RGPD). Vous pouvez le retirer à tout moment en écrivant à
{MAIL} ; le relevé est le même que vous cochiez la case ou non. Google agit en responsable de traitement indépendant
pour ce qu'il reçoit (<a href="https://business.safety.google/adsservices/" rel="noopener">conditions de Google
relatives aux données publicitaires</a>). Les codes de clic sont supprimés au bout de 90 jours, quand Google ne les
accepte plus.</p>
<h2>Qui d'autre voit vos données</h2>
<ul><li><b>Creem</b> traite le paiement comme marchand officiel. Nous ne voyons jamais vos données de carte.</li>
<li><b>Resend</b> envoie l'e-mail contenant votre relevé, ou celui que vous avez demandé.</li>
<li><b>Recherche d'adresse :</b> ce que vous tapez est envoyé à la Géoplateforme de l'IGN (Base Adresse Nationale).</li>
<li><b>« Autour de moi » :</b> votre position n'est demandée que si vous appuyez sur ce bouton. Votre navigateur
l'arrondit à environ 1 km ; elle sert seulement à trouver votre commune, sur notre serveur.</li>
<li><b>Cartes :</b> votre navigateur charge les fonds de carte d'OpenStreetMap et de l'IGN.</li>
<li><b>Données météo :</b> data.gouv.fr (Météo-France) et Géorisques reçoivent le lieu et la date, jamais votre e-mail.</li>
<li><b>Notre hébergeur</b> exploite le serveur où le site et vos commandes sont stockés.</li></ul>
<h2>Vos droits</h2>
<p>Vous pouvez demander à accéder à vos données, les rectifier, les exporter ou les supprimer en écrivant à {MAIL}.
Vous pouvez aussi saisir la CNIL ou l'autorité de protection des données de votre pays.</p>""")


def mentions(cfg: Settings) -> Page:
    phone = f"<br>Téléphone : {escape(cfg.legal_phone)}" if cfg.legal_phone else ""
    vat = f"<p>Numéro de TVA : {escape(cfg.legal_vat_id)}</p>" if cfg.legal_vat_id else ""
    return Page(
        path=f"{PREFIX}/mentions-legales", title=f"Mentions légales — {BRAND}", h1="Mentions légales",
        eyebrow="Informations légales", updated=UPDATED, description=f"Qui exploite {BRAND} ({DOMAIN}) et comment le "
        "contacter.",
        body=f"""{_draft(cfg)}
<h2>Éditeur du site</h2>
<p>{_block(_owner(cfg), _address(cfg), f"E-mail : {MAIL}")}{phone}</p>{vat}
{f"<p>Directeur de la publication : {_owner(cfg)}</p>" if _owner(cfg) else ""}
{f"<h2>Hébergement</h2><p>{_host(cfg)}</p>" if _host(cfg) else ""}
<h2>Paiements</h2>
<p>Les commandes sont vendues et facturées par notre revendeur Creem (creem.io), marchand officiel.</p>
<h2>Données</h2>
<p>Données météorologiques : Météo-France, Licence Ouverte / Etalab 2.0. Adresses : Base Adresse Nationale (IGN),
Licence Ouverte. Catastrophes naturelles : Géorisques. {BRAND} n'est pas affilié à Météo-France ni à aucun organisme
public.</p>""")


PAGES = {f"{PREFIX}/cgv": cgv, f"{PREFIX}/confidentialite": privacy, f"{PREFIX}/mentions-legales": mentions}


# -- the same three pages in English (/fr/en/terms, /privacy, /legal-notice) -----------------------------------------
# A translation for English speakers: the French text above is the one that binds, and each page says so. Change
# both together.
EN_NOTE = (f'<p class="fine">This English translation is provided for convenience. The French version '
           f'(<a href="{{fr}}" hreflang="fr">{{name}}</a>) is the one that applies.</p>')


def _note(fr_path: str, name: str) -> str:
    return EN_NOTE.format(fr=fr_path, name=name)


def _mediation_en(cfg: Settings) -> str:
    m = _lines(cfg.legal_mediator)
    if m:
        site = f' (<a href="{m[1]}" rel="noopener">{m[1]}</a>)' if len(m) > 1 and m[1].startswith("https://") else ""
        return (f"<p>If a dispute with us is not resolved, you can refer it free of charge to the consumer mediator: "
                f"{m[0]}{site}, after sending us a written complaint.</p>")
    return ("<p>We do not take part in dispute resolution proceedings before a consumer mediation body. You can always "
            "bring the matter before the competent court.</p>")


def _draft_en(cfg: Settings) -> str:
    return "" if _draft(cfg) == "" else '<p class="err">Draft: not yet reviewed.</p>'


def cgv_en(cfg: Settings) -> Page:
    price = price_text(cfg.price_cents("fr"), "en")
    return Page(
        path=link(f"{PREFIX}/cgv", "en"), title=f"Terms of sale (France) — {BRAND}", h1="Terms of sale",
        eyebrow="Legal", updated=UPDATED,
        description=f"The terms for buying a {BRAND} report for an address in France: one PDF for one address and "
                    f"date, {price} including VAT, paid through Creem.",
        body=f"""{_draft_en(cfg)}{_note(f"{PREFIX}/cgv", "Conditions générales de vente")}
<p>These terms apply to every order placed on {DOMAIN}{PREFIX}. By ordering you accept them, and our
<a href="{link(f"{PREFIX}/confidentialite", "en")}">privacy policy</a>.</p>
<h2>Seller</h2>
<p>{BRAND} ({DOMAIN}){f" is run by {_run_by(cfg)}" if _run_by(cfg) else ""}. Contact: {MAIL}. We answer within 3
working days.</p>
<h2>What you buy</h2>
<p>One PDF report for one address in mainland France and one date. It compiles the public data of Météo-France
(hourly station measurements), the Base Adresse Nationale and Géorisques, and gives for each measurement the station,
its distance and its direction from the location you confirmed before paying. The report is usually ready in about a
minute; you download it from your order page and we send it to the email address you gave. The report is in
French.</p>
<h2>What the report is not</h2>
<ul><li>It is not a certificate issued by Météo-France, nor an expert opinion, nor legal or insurance advice.
{BRAND} is not affiliated with Météo-France.</li>
<li>It does not decide a payout: the insurer decides, under your policy.</li>
<li>It shows what the public data contain. Stations may be several kilometres from the property, and recent data may
not yet be validated by Météo-France. The report says so.</li></ul>
<h2>Price and payment</h2>
<ul><li>Each report costs {price} including VAT, paid once. No subscription.</li>
<li>The order is processed by our reseller Creem (creem.io), the merchant of record: Creem takes the payment,
calculates VAT, issues your receipt and handles payment questions and refunds with us. Creem's terms also apply to
the purchase.</li></ul>
<h2>Right of withdrawal</h2>
<p>The report is digital content supplied immediately after payment. Before paying, you expressly ask for this
immediate supply and acknowledge that you lose your 14-day right of withdrawal on delivery (article L221-28, 13°, of
the French Consumer Code). Without this agreement the order cannot be paid.</p>
<h2>Refunds</h2>
<ul><li><b>Report that can't be produced:</b> we are alerted automatically and either deliver the report or refund you
in full.</li>
<li><b>Faulty report:</b> if the PDF doesn't open, covers a different place or date from those you confirmed, or has
missing sections because of an error on our side, write to us within 14 days: we redo it or refund it.</li>
<li>A report delivered as ordered is not refundable, including when it shows light winds.</li></ul>
<h2>Legal guarantee of conformity</h2>
<p>The report is digital content. You benefit from the legal guarantee of conformity for digital content (articles
L224-25-12 and following of the French Consumer Code): if it does not conform, you can have it brought into conformity
or, failing that, refunded. This guarantee is in addition to the refund commitments above.</p>
<p>For any request, write to {MAIL} from the address used for the order, with the report's reference.</p>
<h2>Using the report</h2>
<p>You may use the report for your claim and pass it to the people concerned (insurer, loss adjuster, lawyer,
tradesperson). You may not resell reports or offer them as your own product.</p>
<h2>Liability</h2>
<p>To the extent permitted by law, our liability is limited to the price paid for the report concerned. Nothing here
limits the rights you hold under consumer law.</p>
<h2>Complaints, mediation and governing law</h2>
<p>In case of a dispute, write to us first at {MAIL}: we will look for a solution with you.</p>
{_mediation_en(cfg)}
<p>These terms are governed by the law of {escape(cfg.legal_law)}; as a consumer, you keep the protection of the
mandatory rules of French law if you live in France.</p>""")


def privacy_en(cfg: Settings) -> Page:
    rows = [
        ("Your email address", "Deliver the report and answer you about the order", "With the order"),
        ("The address, the point on the map and the date you gave", "Produce the report", "With the order"),
        ("The report and the data it comes from", "Let you download it again; a reference always means the same "
         "file", "With the order"),
        ("If you ask to be told when a day is published: your email, the address, the date, and whether you opened the "
         "link", "Send the one email you asked for, with the result", "90 days at most, or until you erase it with the "
         "link in the email"),
        ("Your purchase: amount, date, Creem order number", "Our accounts", "Legal period"),
        ("A random visitor id, the pages viewed, the referring site", "Understand how people find the site and where "
         "ordering fails", "Until old statistics are deleted"),
        ("If you came from one of our Google ads: the click code Google adds to the link (gclid)",
         "Tell Google Ads that a purchase came from its ad, only if you tick the box offered before paying",
         "90 days after the click"),
    ]
    table = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in rows)
    owner = _owner(cfg)
    return Page(
        path=link(f"{PREFIX}/confidentialite", "en"), title=f"Privacy policy (France) — {BRAND}",
        h1="Privacy policy", eyebrow="Legal", updated=UPDATED,
        description=f"What {BRAND} keeps and why: email, order details, a random id. No advertising trackers.",
        body=f"""{_draft_en(cfg)}{_note(f"{PREFIX}/confidentialite", "Politique de confidentialité")}
<p>{owner + " runs" if owner else "We run"} {DOMAIN} and {"is" if owner else "are"} responsible for your data (the
controller under the GDPR):<br>{_block(owner, _address(cfg), MAIL)}</p>
<h2>What we keep, and why</h2>
<table class="ctable"><thead><tr><th>What</th><th>Why</th><th>How long</th></tr></thead><tbody>{table}</tbody></table>
<p>We don't store your IP address. Legal basis: performance of the contract, and our legitimate interest in running
and improving the site.</p>
<h2>Cookies</h2>
<p>A single first-party cookie, holding a random id, kept for one year, to count visits and link an order to the
visit it came from. No third-party advertising or tracking cookies.</p>
<h2>Visit statistics</h2>
<p>We count visits to public pages with Umami, installed on our own server. Umami sets no cookie and does not keep
your IP address. It records the page, the referring site, the browser, the device type, the country and a few clicks
(such as opening the order page). If you arrive through one of our ads, it also records the campaign and the search
words that showed it (the link's "utm" tags). When a payment succeeds, it records a single "purchase" event with the
amount and currency, under a generic address. It never sees your address, your email or your order: order pages are
not counted. We pass neither your visit nor your purchase to advertising platforms, except in the case described
below.</p>
<h2>Measuring purchases from Google Ads</h2>
<p>When you arrive through one of our Google ads, Google adds a click code to the link (gclid). Our server notes it
with your visitor id; nothing is set or read in your browser for this. If you then buy a report, the payment step
offers an unticked box to tell Google Ads that the purchase came from its ad. Only if you tick it do we send Google
the click code, the time of purchase, the amount and the currency, so it can count the sale against the ad. Google
never receives your email, your address, your order or your report, and we use it neither for ad personalisation
nor for retargeting. Legal basis: your consent (art. 6.1.a GDPR). You can withdraw it at any time by writing to
{MAIL}; the report is the same whether you tick the box or not. Google acts as an independent controller for what it
receives (<a href="https://business.safety.google/adsservices/" rel="noopener">Google's ads data terms</a>). Click
codes are deleted after 90 days, when Google no longer accepts them.</p>
<h2>Who else sees your data</h2>
<ul><li><b>Creem</b> processes the payment as merchant of record. We never see your card details.</li>
<li><b>Resend</b> sends the email containing your report, or the one you asked for.</li>
<li><b>Address search:</b> what you type is sent to the IGN Géoplateforme (Base Adresse Nationale).</li>
<li><b>“Near me”:</b> your position is asked for only if you press that button. Your browser rounds it to about 1 km;
it is used only to find your town, on our server.</li>
<li><b>Maps:</b> your browser loads map tiles from OpenStreetMap and IGN.</li>
<li><b>Weather data:</b> data.gouv.fr (Météo-France) and Géorisques receive the place and date, never your email.</li>
<li><b>Our web host</b> runs the server where the site and your orders are stored.</li></ul>
<h2>Your rights</h2>
<p>You can ask to access, correct, export or delete your data by writing to {MAIL}. You can also complain to the
CNIL or to the data protection authority of your country.</p>""")


def mentions_en(cfg: Settings) -> Page:
    phone = f"<br>Phone: {escape(cfg.legal_phone)}" if cfg.legal_phone else ""
    vat = f"<p>VAT number: {escape(cfg.legal_vat_id)}</p>" if cfg.legal_vat_id else ""
    return Page(
        path=link(f"{PREFIX}/mentions-legales", "en"), title=f"Legal notice (France) — {BRAND}", h1="Legal notice",
        eyebrow="Legal", updated=UPDATED, description=f"Who runs {BRAND} ({DOMAIN}) and how to contact them.",
        body=f"""{_draft_en(cfg)}{_note(f"{PREFIX}/mentions-legales", "Mentions légales")}
<h2>Publisher</h2>
<p>{_block(_owner(cfg), _address(cfg), f"Email: {MAIL}")}{phone}</p>{vat}
{f"<p>Publication director: {_owner(cfg)}</p>" if _owner(cfg) else ""}
{f"<h2>Hosting</h2><p>{_host(cfg)}</p>" if _host(cfg) else ""}
<h2>Payments</h2>
<p>Orders are sold and invoiced by our reseller Creem (creem.io), the merchant of record.</p>
<h2>Data</h2>
<p>Weather data: Météo-France, Licence Ouverte / Etalab 2.0. Addresses: Base Adresse Nationale (IGN), Licence
Ouverte. Natural disasters: Géorisques. {BRAND} is not affiliated with Météo-France or any public body.</p>""")


PAGES_EN = {link(f"{PREFIX}/cgv", "en"): cgv_en, link(f"{PREFIX}/confidentialite", "en"): privacy_en,
            link(f"{PREFIX}/mentions-legales", "en"): mentions_en}
