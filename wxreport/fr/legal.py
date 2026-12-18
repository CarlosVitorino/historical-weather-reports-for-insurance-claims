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

from .. import BRAND, DOMAIN, SUPPORT_EMAIL
from ..config import Settings
from ..content import Page
from ..legal import _address, _block, _owner, _run_by
from . import PREFIX, price_label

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
    price = price_label(cfg.price_cents_fr)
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
<li><b>Resend</b> envoie l'e-mail contenant votre relevé.</li>
<li><b>Recherche d'adresse :</b> ce que vous tapez est envoyé à la Géoplateforme de l'IGN (Base Adresse Nationale).</li>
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
