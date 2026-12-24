"""Belgian legal pages in French, Dutch and English: terms of sale, privacy, legal notice.

Consumer law that matters here (Code de droit économique / Wetboek van economisch recht, book VI):
* Art. VI.53, 13°: no 14-day withdrawal for digital content supplied immediately, once the buyer has expressly asked
  for it and acknowledged losing the right. The confirm page asks for both (a required checkbox) and the order records
  it (event "consent_be"); the delivery email confirms it on a durable medium (VI.45 §2).
* Art. III.74 and VI.45: who sells, how to reach them, the price including VAT.
* Book XVI: out-of-court settlement. Without a sector mediator, the federal Consumer Mediation Service
  (mediationconsommateur.be / consumentenombudsdienst.be) is the residual body.
* RMI open data is CC BY 4.0: the source is named next to the data (report) and in the legal notice.
Until LEGAL_OWNER, LEGAL_ADDRESS and LEGAL_HOST are set the pages say they are drafts. To be reviewed by a lawyer
before launch.
"""
from datetime import date
from html import escape

from ... import BRAND, DOMAIN, SUPPORT_EMAIL
from ...config import Settings
from ...content import Page
from ...legal import _address, _block, _owner, _run_by
from . import LANGS, PATHS, PREFIX, price_text, tx

UPDATED = date(2026, 12, 24)
MAIL = f'<a href="mailto:{SUPPORT_EMAIL}">{SUPPORT_EMAIL}</a>'
RMI_LICENCE = "https://creativecommons.org/licenses/by/4.0/"


def _draft(cfg: Settings, lang: str) -> str:
    if cfg.legal_owner and cfg.legal_address and cfg.legal_host:
        return ""
    return f'<p class="err">{tx(lang)("Projet : non encore relu.", "Ontwerp: nog niet nagelezen.", "Draft: not yet reviewed.")}</p>'


def _lines(v: str) -> list[str]:
    return [escape(x.strip()) for x in v.split("|") if x.strip()]


def _mediation(cfg: Settings, lang: str) -> str:
    t = tx(lang)
    m = _lines(cfg.legal_mediator)
    if m:
        site = f' (<a href="{m[1]}" rel="noopener">{m[1]}</a>)' if len(m) > 1 and m[1].startswith("https://") else ""
        return t(f"<p>Si nous ne trouvons pas de solution ensemble, vous pouvez vous adresser gratuitement à {m[0]}{site}.</p>",
                 f"<p>Vinden we samen geen oplossing, dan kunt u zich gratis wenden tot {m[0]}{site}.</p>",
                 f"<p>If we cannot settle it together, you can turn to {m[0]}{site}, free of charge.</p>")
    return t('<p>Si nous ne trouvons pas de solution ensemble, vous pouvez vous adresser au Service de médiation pour '
             'le consommateur (<a href="https://mediationconsommateur.be" rel="noopener">mediationconsommateur.be</a>), '
             "qui traite gratuitement votre plainte ou la transmet à l'organisme compétent. Vous pouvez toujours saisir "
             "le tribunal compétent.</p>",
             '<p>Vinden we samen geen oplossing, dan kunt u terecht bij de Consumentenombudsdienst '
             '(<a href="https://consumentenombudsdienst.be" rel="noopener">consumentenombudsdienst.be</a>), die uw '
             "klacht gratis behandelt of doorstuurt naar de bevoegde instantie. U kunt altijd naar de bevoegde "
             "rechtbank stappen.</p>",
             '<p>If we cannot settle it together, you can turn to the Belgian Consumer Mediation Service '
             '(<a href="https://mediationconsommateur.be" rel="noopener">mediationconsommateur.be</a>), which handles '
             "your complaint free of charge or passes it to the competent body. You can always go to the competent "
             "court.</p>")


def terms(cfg: Settings, lang: str) -> Page:
    t = tx(lang)
    price = price_text(cfg.price_cents("be"), lang)
    run_by = _run_by(cfg)
    return Page(
        path=PATHS["terms"][lang],
        title=t(f"Conditions générales de vente — {BRAND}", f"Algemene verkoopvoorwaarden — {BRAND}",
                f"Terms of sale (Belgium) — {BRAND}"),
        h1=t("Conditions générales de vente", "Algemene verkoopvoorwaarden", "Terms of sale"),
        eyebrow=t("Informations légales", "Wettelijke informatie", "Legal"), updated=UPDATED,
        description=t(f"Les conditions d'achat d'un relevé {BRAND} pour une adresse en Belgique : un PDF, {price} TVA "
                      "comprise, paiement par Creem.",
                      f"De voorwaarden voor de aankoop van een {BRAND}-rapport voor een adres in België: één pdf, "
                      f"{price} incl. btw, betaling via Creem.",
                      f"The terms for buying a {BRAND} report for an address in Belgium: one PDF, {price} incl. VAT, "
                      "paid through Creem."),
        body=_draft(cfg, lang) + t(f"""
<p>Ces conditions s'appliquent à toute commande passée sur {DOMAIN}{PREFIX}. En commandant, vous les acceptez, ainsi
que notre <a href="{PATHS['privacy']['fr']}">politique de confidentialité</a>.</p>
<h2>Vendeur</h2>
<p>{BRAND} ({DOMAIN}){f" est exploité par {run_by}" if run_by else ""}. Contact : {MAIL}. Nous répondons sous
3 jours ouvrables.</p>
<h2>Ce que vous achetez</h2>
<p>Un relevé au format PDF pour une adresse en Belgique et une date. Il reprend les données ouvertes de l'Institut
royal météorologique (IRM) : les mesures de ses stations automatiques (toutes les 10 minutes) et synoptiques (toutes
les heures), et indique pour chaque mesure la station, sa distance et sa direction par rapport à l'emplacement que
vous avez confirmé avant de payer. Vous choisissez la langue du relevé (français, néerlandais ou anglais). Il est
généralement prêt en une minute ; vous le téléchargez depuis la page de votre commande et nous l'envoyons à l'adresse
e-mail indiquée.</p>
<h2>Ce que le relevé n'est pas</h2>
<ul><li>Ce n'est pas une attestation délivrée par l'IRM, ni une expertise, ni un conseil juridique ou d'assurance.
{BRAND} n'est pas affilié à l'IRM.</li>
<li>Il ne décide pas d'une indemnisation : l'assureur décide, selon votre contrat.</li>
<li>Il montre ce que contiennent les données publiques. Les stations peuvent être à plusieurs kilomètres du bien, et
les données récentes peuvent ne pas encore être validées par l'IRM. Le relevé l'indique.</li></ul>
<h2>Prix et paiement</h2>
<ul><li>Chaque relevé coûte {price} TVA comprise, payé une fois. Pas d'abonnement.</li>
<li>La commande est traitée par notre revendeur Creem (creem.io), vendeur officiel (merchant of record) : Creem
encaisse le paiement, applique la TVA, émet votre reçu et gère avec nous les questions de paiement et les
remboursements. Les conditions de Creem s'appliquent aussi à l'achat.</li></ul>
<h2>Droit de rétractation</h2>
<p>Le relevé est un contenu numérique fourni immédiatement après le paiement. Avant de payer, vous demandez
expressément cette fourniture immédiate et reconnaissez perdre votre droit de rétractation de 14 jours dès la
livraison (article VI.53, 13°, du Code de droit économique). Sans cet accord, la commande ne peut pas être payée.
L'e-mail de livraison vous le confirme.</p>
<h2>Remboursements</h2>
<ul><li><b>Relevé impossible à produire :</b> nous sommes prévenus automatiquement et vous livrons le relevé ou vous
remboursons intégralement.</li>
<li><b>Relevé défectueux :</b> si le PDF ne s'ouvre pas, porte sur un autre lieu ou une autre date que ceux confirmés,
ou présente des sections manquantes à cause d'une erreur de notre part, écrivez-nous : nous le refaisons ou le
remboursons.</li>
<li>Un relevé livré conformément à la commande n'est pas remboursable, y compris s'il montre des vents faibles.</li></ul>
<h2>Garantie légale de conformité</h2>
<p>Vous bénéficiez de la garantie légale pour les contenus numériques (articles 1701/1 et suivants de l'ancien Code
civil) : en cas de défaut de conformité, vous pouvez obtenir sa mise en conformité ou, à défaut, une réduction du prix
ou son remboursement. Elle s'ajoute aux engagements ci-dessus. Écrivez à {MAIL} depuis l'adresse utilisée pour la
commande, avec la référence du relevé.</p>
<h2>Utilisation du relevé</h2>
<p>Vous pouvez utiliser le relevé pour votre dossier et le transmettre aux personnes concernées (assureur, expert,
courtier, avocat, entrepreneur). Vous ne pouvez pas revendre les relevés ni les proposer comme votre propre produit.
Les données de l'IRM qu'il contient restent sous licence CC BY 4.0.</p>
<h2>Responsabilité</h2>
<p>Dans les limites permises par la loi, notre responsabilité est limitée au prix payé pour le relevé concerné. Rien
ici ne limite les droits que vous tenez du droit de la consommation.</p>
<h2>Plaintes, médiation et droit applicable</h2>
<p>En cas de problème, écrivez-nous d'abord à {MAIL} : nous cherchons une solution avec vous.</p>
{_mediation(cfg, "fr")}
<p>Ces conditions sont régies par le droit du pays du vendeur ({escape(cfg.legal_law)}) ; en tant que consommateur,
vous conservez la protection des règles impératives du droit belge si vous résidez en Belgique.</p>""", f"""
<p>Deze voorwaarden gelden voor elke bestelling op {DOMAIN}{PREFIX}. Door te bestellen aanvaardt u ze, net als ons
<a href="{PATHS['privacy']['nl']}">privacybeleid</a>.</p>
<h2>Verkoper</h2>
<p>{BRAND} ({DOMAIN}){f" wordt uitgebaat door {run_by}" if run_by else ""}. Contact: {MAIL}. We antwoorden binnen
3 werkdagen.</p>
<h2>Wat u koopt</h2>
<p>Een rapport in pdf voor een adres in België en een datum. Het neemt de open data van het Koninklijk
Meteorologisch Instituut (KMI) over: de metingen van zijn automatische stations (elke 10 minuten) en synoptische
stations (elk uur), en geeft bij elke meting het station, de afstand en de richting tot de locatie die u vóór de
betaling bevestigde. U kiest de taal van het rapport (Nederlands, Frans of Engels). Het is meestal binnen een minuut
klaar; u downloadt het via de pagina van uw bestelling en we sturen het naar het opgegeven e-mailadres.</p>
<h2>Wat het rapport niet is</h2>
<ul><li>Het is geen attest van het KMI, geen expertise en geen juridisch of verzekeringsadvies. {BRAND} is niet
verbonden aan het KMI.</li>
<li>Het beslist niet over een vergoeding: de verzekeraar beslist, volgens uw polis.</li>
<li>Het toont wat de openbare gegevens bevatten. Stations kunnen enkele kilometers van het pand liggen, en recente
gegevens zijn misschien nog niet gevalideerd door het KMI. Het rapport vermeldt dat.</li></ul>
<h2>Prijs en betaling</h2>
<ul><li>Elk rapport kost {price} incl. btw, eenmalig betaald. Geen abonnement.</li>
<li>De bestelling wordt verwerkt door onze wederverkoper Creem (creem.io), officiële verkoper (merchant of record):
Creem int de betaling, past de btw toe, stelt uw ontvangstbewijs op en behandelt samen met ons vragen over betaling
en terugbetaling. De voorwaarden van Creem gelden ook voor de aankoop.</li></ul>
<h2>Herroepingsrecht</h2>
<p>Het rapport is digitale inhoud die meteen na de betaling geleverd wordt. Vóór de betaling vraagt u uitdrukkelijk
om die onmiddellijke levering en erkent u dat u uw herroepingsrecht van 14 dagen verliest zodra het rapport geleverd
is (artikel VI.53, 13°, van het Wetboek van economisch recht). Zonder dat akkoord kan de bestelling niet betaald
worden. De leveringsmail bevestigt het.</p>
<h2>Terugbetalingen</h2>
<ul><li><b>Rapport kan niet gemaakt worden:</b> we worden automatisch verwittigd en leveren het rapport of betalen u
volledig terug.</li>
<li><b>Gebrekkig rapport:</b> opent de pdf niet, gaat hij over een andere plaats of datum dan bevestigd, of
ontbreken er delen door een fout van ons, schrijf ons dan: we maken het opnieuw of betalen het terug.</li>
<li>Een rapport dat volgens de bestelling geleverd is, wordt niet terugbetaald, ook niet als het zwakke wind
toont.</li></ul>
<h2>Wettelijke conformiteitsgarantie</h2>
<p>U geniet de wettelijke garantie voor digitale inhoud (artikelen 1701/1 en volgende van het oud Burgerlijk Wetboek):
bij een gebrek aan overeenstemming kunt u herstel vragen of, als dat niet lukt, een prijsvermindering of
terugbetaling. Ze komt bovenop de toezeggingen hierboven. Schrijf naar {MAIL} vanaf het adres van de bestelling, met
de referentie van het rapport.</p>
<h2>Gebruik van het rapport</h2>
<p>U mag het rapport gebruiken voor uw dossier en het bezorgen aan wie erbij betrokken is (verzekeraar, expert,
makelaar, advocaat, aannemer). U mag de rapporten niet doorverkopen of als uw eigen product aanbieden. De KMI-gegevens
erin blijven onder licentie CC BY 4.0.</p>
<h2>Aansprakelijkheid</h2>
<p>Voor zover de wet het toelaat, is onze aansprakelijkheid beperkt tot de prijs van het betrokken rapport. Niets
hier beperkt de rechten die u als consument hebt.</p>
<h2>Klachten, bemiddeling en toepasselijk recht</h2>
<p>Bij een probleem schrijft u ons eerst op {MAIL}: we zoeken samen een oplossing.</p>
{_mediation(cfg, "nl")}
<p>Deze voorwaarden vallen onder het recht van het land van de verkoper ({escape(cfg.legal_law)}); als consument met
woonplaats in België behoudt u de bescherming van de dwingende regels van het Belgisch recht.</p>""", f"""
<p>These terms apply to every order placed on {DOMAIN}{PREFIX}. By ordering you accept them and our
<a href="{PATHS['privacy']['en']}">privacy policy</a>.</p>
<h2>Seller</h2>
<p>{BRAND} ({DOMAIN}){f" is run by {run_by}" if run_by else ""}. Contact: {MAIL}. We answer within 3 working
days.</p>
<h2>What you buy</h2>
<p>A PDF report for one address in Belgium and one date. It compiles the open data of the Royal Meteorological
Institute of Belgium (RMI): the readings of its automatic stations (every 10 minutes) and synoptic stations (every
hour), and gives for each reading the station, its distance and its direction from the location you confirmed before
paying. You choose the report's language (French, Dutch or English). It is usually ready within a minute; you
download it from your order's page and we email it to the address you gave.</p>
<h2>What the report is not</h2>
<ul><li>It is not an attestation issued by the RMI, an expert opinion, or legal or insurance advice. {BRAND} is not
affiliated with the RMI.</li>
<li>It does not decide a payout: the insurer decides, under your policy.</li>
<li>It shows what the public data holds. Stations can be several kilometres from the property, and recent data may
not yet be validated by the RMI. The report says so.</li></ul>
<h2>Price and payment</h2>
<ul><li>Each report costs {price} including VAT, paid once. No subscription.</li>
<li>Orders are processed by our reseller Creem (creem.io), the merchant of record: Creem takes the payment, applies
VAT, issues your receipt and handles payment and refund questions with us. Creem's terms also apply to the
purchase.</li></ul>
<h2>Right of withdrawal</h2>
<p>The report is digital content supplied immediately after payment. Before paying, you expressly ask for immediate
supply and acknowledge that you lose your 14-day right of withdrawal once it is delivered (article VI.53, 13° of the
Belgian Code of Economic Law). Without that consent the order cannot be paid. The delivery email confirms it.</p>
<h2>Refunds</h2>
<ul><li><b>Report cannot be produced:</b> we are alerted automatically and deliver the report or refund you in
full.</li>
<li><b>Faulty report:</b> if the PDF does not open, covers another place or date than the ones you confirmed, or has
missing sections because of an error on our side, write to us: we redo it or refund it.</li>
<li>A report delivered as ordered is not refundable, including when it shows light winds.</li></ul>
<h2>Legal guarantee of conformity</h2>
<p>You have the legal guarantee for digital content (articles 1701/1 and following of the former Belgian Civil Code):
if the content does not conform, you can have it brought into conformity or, failing that, a price reduction or a
refund. It comes on top of the commitments above. Write to {MAIL} from the address used for the order, with the
report's reference.</p>
<h2>Using the report</h2>
<p>You may use the report for your claim and send it to whoever is involved (insurer, loss adjuster, broker, lawyer,
contractor). You may not resell reports or offer them as your own product. The RMI data it contains stays under the
CC BY 4.0 licence.</p>
<h2>Liability</h2>
<p>As far as the law allows, our liability is limited to the price paid for the report concerned. Nothing here limits
your rights as a consumer.</p>
<h2>Complaints, mediation and governing law</h2>
<p>If something goes wrong, write to us first at {MAIL}: we look for a solution with you.</p>
{_mediation(cfg, "en")}
<p>These terms are governed by the law of the seller's country ({escape(cfg.legal_law)}); as a consumer living in
Belgium you keep the protection of the mandatory rules of Belgian law.</p>"""))


def privacy(cfg: Settings, lang: str) -> Page:
    t = tx(lang)
    rows = [
        (t("Votre adresse e-mail", "Uw e-mailadres", "Your email address"),
         t("Livrer le relevé et vous répondre sur la commande", "Het rapport leveren en u antwoorden over de bestelling",
           "Deliver the report and answer you about the order"),
         t("Avec la commande", "Met de bestelling", "With the order")),
        (t("L'adresse, le point sur la carte et la date indiqués", "Het adres, het punt op de kaart en de datum",
           "The address, map pin and date you gave"),
         t("Produire le relevé", "Het rapport maken", "Produce the report"),
         t("Avec la commande", "Met de bestelling", "With the order")),
        (t("Le relevé et les données dont il est issu", "Het rapport en de gegevens waarop het steunt",
           "The report and the data it was built from"),
         t("Vous permettre de le retélécharger ; une référence désigne toujours le même fichier",
           "U het opnieuw laten downloaden; een referentie verwijst altijd naar hetzelfde bestand",
           "Let you download it again; a reference always designates the same file"),
         t("Avec la commande", "Met de bestelling", "With the order")),
        (t("Votre achat : montant, date, numéro de commande Creem", "Uw aankoop: bedrag, datum, Creem-bestelnummer",
           "Your purchase: amount, date, Creem order number"),
         t("Notre comptabilité", "Onze boekhouding", "Our accounts"), t("Durée légale", "Wettelijke termijn",
                                                                        "Legal period")),
        (t("Un identifiant de visiteur aléatoire, les pages vues, le site d'origine",
           "Een willekeurige bezoekers-ID, de bekeken pagina's, de herkomstsite",
           "A random visitor ID, pages viewed, the referring site"),
         t("Comprendre comment on trouve le site et où la commande échoue",
           "Begrijpen hoe men de site vindt en waar een bestelling vastloopt",
           "Understand how people find the site and where ordering fails"),
         t("Jusqu'à suppression des anciennes statistiques", "Tot oude statistieken gewist worden",
           "Until old statistics are deleted")),
    ]
    table = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in rows)
    owner = _owner(cfg)
    who = _block(owner, _address(cfg), MAIL)
    heads = t("<th>Quoi</th><th>Pourquoi</th><th>Durée</th>", "<th>Wat</th><th>Waarom</th><th>Hoe lang</th>",
              "<th>What</th><th>Why</th><th>How long</th>")
    return Page(
        path=PATHS["privacy"][lang],
        title=t(f"Politique de confidentialité — {BRAND}", f"Privacybeleid — {BRAND}", f"Privacy policy (Belgium) — {BRAND}"),
        h1=t("Politique de confidentialité", "Privacybeleid", "Privacy policy"),
        eyebrow=t("Informations légales", "Wettelijke informatie", "Legal"), updated=UPDATED,
        description=t(f"Les données que {BRAND} conserve et pourquoi : e-mail, détails de commande, un identifiant "
                      "aléatoire. Aucun traceur publicitaire.",
                      f"Welke gegevens {BRAND} bewaart en waarom: e-mail, bestelgegevens, een willekeurige ID. Geen "
                      "advertentietrackers.",
                      f"What {BRAND} keeps and why: email, order details, a random ID. No advertising trackers."),
        body=_draft(cfg, lang) + t(f"""
<p>{owner + " exploite" if owner else "Nous exploitons"} {DOMAIN} et {"est responsable" if owner else "sommes responsables"} du traitement de vos données (RGPD) :<br>{who}</p>
<h2>Ce que nous conservons, et pourquoi</h2>""", f"""
<p>{owner + " baat" if owner else "Wij baten"} {DOMAIN} uit en {"is" if owner else "zijn"} verantwoordelijk voor de verwerking van uw gegevens (AVG):<br>{who}</p>
<h2>Wat we bewaren, en waarom</h2>""", f"""
<p>{owner + " runs" if owner else "We run"} {DOMAIN} and {"is" if owner else "are"} the controller of your data (GDPR):<br>{who}</p>
<h2>What we keep, and why</h2>""") + f'<table class="ctable"><thead><tr>{heads}</tr></thead><tbody>{table}</tbody></table>' + t("""
<p>Nous ne conservons pas votre adresse IP. Base légale : l'exécution du contrat, et notre intérêt légitime à faire
fonctionner et améliorer le site.</p>
<h2>Cookies</h2>
<p>Un seul cookie interne, contenant un identifiant aléatoire, conservé un an, pour compter les visites et relier une
commande à la visite d'origine. Aucun cookie publicitaire ou de suivi tiers.</p>
<h2>Statistiques de visite</h2>
<p>Nous comptons les visites des pages publiques avec Umami, installé sur notre propre serveur, sans cookie et sans
conserver votre adresse IP. Les pages de commande ne sont pas comptées.</p>
<h2>Qui d'autre voit vos données</h2>
<ul><li><b>Creem</b> traite le paiement comme vendeur officiel. Nous ne voyons jamais vos données de carte.</li>
<li><b>Resend</b> envoie l'e-mail contenant votre relevé.</li>
<li><b>Recherche d'adresse :</b> ce que vous tapez est envoyé aux services d'adresses publics des Régions (Flandre :
Digitaal Vlaanderen ; Bruxelles : UrbIS, paradigm.brussels ; Wallonie : géoservices du SPW).</li>
<li><b>Carte :</b> votre navigateur charge les fonds de carte d'OpenStreetMap.</li>
<li><b>Données météo :</b> l'IRM reçoit les stations et la période demandées, jamais votre adresse ni votre e-mail.</li>
<li><b>Notre hébergeur</b> exploite le serveur où le site et vos commandes sont stockés.</li></ul>
<h2>Vos droits</h2>""", """
<p>We bewaren uw IP-adres niet. Rechtsgrond: de uitvoering van de overeenkomst, en ons gerechtvaardigd belang om de
site te laten werken en te verbeteren.</p>
<h2>Cookies</h2>
<p>Eén interne cookie met een willekeurige ID, een jaar bewaard, om bezoeken te tellen en een bestelling aan het
oorspronkelijke bezoek te koppelen. Geen advertentie- of trackingcookies van derden.</p>
<h2>Bezoekstatistieken</h2>
<p>We tellen bezoeken aan de openbare pagina's met Umami, op onze eigen server, zonder cookie en zonder uw IP-adres
te bewaren. Bestelpagina's worden niet geteld.</p>
<h2>Wie uw gegevens nog ziet</h2>
<ul><li><b>Creem</b> verwerkt de betaling als officiële verkoper. Wij zien uw kaartgegevens nooit.</li>
<li><b>Resend</b> verstuurt de e-mail met uw rapport.</li>
<li><b>Adres zoeken:</b> wat u typt, gaat naar de openbare adresdiensten van de Gewesten (Vlaanderen: Digitaal
Vlaanderen; Brussel: UrbIS, paradigm.brussels; Wallonië: geodiensten van de SPW).</li>
<li><b>Kaart:</b> uw browser laadt de kaarttegels van OpenStreetMap.</li>
<li><b>Weergegevens:</b> het KMI krijgt de gevraagde stations en periode, nooit uw adres of e-mail.</li>
<li><b>Onze hostingprovider</b> beheert de server waarop de site en uw bestellingen staan.</li></ul>
<h2>Uw rechten</h2>""", """
<p>We do not keep your IP address. Legal basis: performing the contract, and our legitimate interest in running and
improving the site.</p>
<h2>Cookies</h2>
<p>One first-party cookie holding a random ID, kept for a year, to count visits and link an order to the visit it came
from. No advertising or third-party tracking cookies.</p>
<h2>Visit statistics</h2>
<p>We count visits to public pages with Umami, on our own server, without cookies and without keeping your IP
address. Order pages are not counted.</p>
<h2>Who else sees your data</h2>
<ul><li><b>Creem</b> processes the payment as merchant of record. We never see your card details.</li>
<li><b>Resend</b> sends the email with your report.</li>
<li><b>Address search:</b> what you type is sent to the regions' public address services (Flanders: Digitaal
Vlaanderen; Brussels: UrbIS, paradigm.brussels; Wallonia: SPW geoservices).</li>
<li><b>Map:</b> your browser loads map tiles from OpenStreetMap.</li>
<li><b>Weather data:</b> the RMI receives the stations and period requested, never your address or email.</li>
<li><b>Our web host</b> runs the server that stores the site and your orders.</li></ul>
<h2>Your rights</h2>""") + t(
            f"<p>Vous pouvez demander à accéder à vos données, les rectifier, les exporter ou les supprimer en écrivant "
            f"à {MAIL}. Vous pouvez aussi saisir l'Autorité de protection des données "
            '(<a href="https://www.autoriteprotectiondonnees.be" rel="noopener">autoriteprotectiondonnees.be</a>).</p>',
            f"<p>U kunt inzage, verbetering, overdracht of wissing van uw gegevens vragen door te schrijven naar "
            f"{MAIL}. U kunt ook terecht bij de Gegevensbeschermingsautoriteit "
            '(<a href="https://www.gegevensbeschermingsautoriteit.be" rel="noopener">gegevensbeschermingsautoriteit.be</a>).</p>',
            f"<p>You can ask to access, correct, export or delete your data by writing to {MAIL}. You can also "
            "complain to the Belgian Data Protection Authority "
            '(<a href="https://www.dataprotectionauthority.be" rel="noopener">dataprotectionauthority.be</a>).</p>'))


def legal_notice(cfg: Settings, lang: str) -> Page:
    t = tx(lang)
    host = "<br>".join(_lines(cfg.legal_host))
    phone = f"<br>{t('Téléphone', 'Telefoon', 'Phone')} : {escape(cfg.legal_phone)}" if cfg.legal_phone else ""
    vat = f"<p>{t('Numéro de TVA', 'Btw-nummer', 'VAT number')} : {escape(cfg.legal_vat_id)}</p>" if cfg.legal_vat_id else ""
    if lang != "fr":
        phone, vat = phone.replace(" : ", ": "), vat.replace(" : ", ": ")
    cc = f'<a href="{RMI_LICENCE}" rel="noopener license">CC BY 4.0</a>'
    return Page(
        path=PATHS["legal"][lang],
        title=t(f"Mentions légales — {BRAND}", f"Wettelijke vermeldingen — {BRAND}", f"Legal notice (Belgium) — {BRAND}"),
        h1=t("Mentions légales", "Wettelijke vermeldingen", "Legal notice"),
        eyebrow=t("Informations légales", "Wettelijke informatie", "Legal"), updated=UPDATED,
        description=t(f"Qui exploite {BRAND} ({DOMAIN}), comment le contacter, et d'où viennent les données.",
                      f"Wie {BRAND} ({DOMAIN}) uitbaat, hoe u contact opneemt, en waar de gegevens vandaan komen.",
                      f"Who runs {BRAND} ({DOMAIN}), how to reach them, and where the data comes from."),
        body=_draft(cfg, lang) + f"""
<h2>{t("Éditeur du site", "Uitgever van de site", "Publisher")}</h2>
<p>{_block(_owner(cfg), _address(cfg), f"E-mail{' :' if lang == 'fr' else ':'} {MAIL}")}{phone}</p>{vat}
{f"<h2>{t('Hébergement', 'Hosting', 'Hosting')}</h2><p>{host}</p>" if host else ""}
<h2>{t("Paiements", "Betalingen", "Payments")}</h2>
<p>{t("Les commandes sont vendues et facturées par notre revendeur Creem (creem.io), vendeur officiel (merchant of record).",
      "Bestellingen worden verkocht en gefactureerd door onze wederverkoper Creem (creem.io), officiële verkoper (merchant of record).",
      "Orders are sold and invoiced by our reseller Creem (creem.io), the merchant of record.")}</p>
<h2>{t("Données et licences", "Gegevens en licenties", "Data and licences")}</h2>
<ul><li>{t(f"Données météorologiques : Institut royal météorologique de Belgique (IRM), opendata.meteo.be, licence {cc}. "
           "Les relevés les traitent (sélection des stations, conversion en km/h, agrégation horaire) ; l'IRM n'est pas "
           "responsable de ce traitement.",
           f"Weergegevens: Koninklijk Meteorologisch Instituut van België (KMI), opendata.meteo.be, licentie {cc}. "
           "De rapporten verwerken ze (selectie van stations, omzetting naar km/u, uurlijkse samenvatting); het KMI is "
           "niet verantwoordelijk voor die verwerking.",
           f"Weather data: Royal Meteorological Institute of Belgium (RMI), opendata.meteo.be, licence {cc}. The "
           "reports process it (choice of stations, conversion to km/h, hourly summaries); the RMI is not responsible "
           "for that processing.")}</li>
<li>{t("Adresses : Digitaal Vlaanderen (Geolocation API, Modellicentie Gratis Hergebruik), paradigm.brussels (UrbIS, "
       "CC0), Service public de Wallonie (géoservices ICAR).",
       "Adressen: Digitaal Vlaanderen (Geolocation API, Modellicentie Gratis Hergebruik), paradigm.brussels (UrbIS, "
       "CC0), Service public de Wallonie (ICAR-geodiensten).",
       "Addresses: Digitaal Vlaanderen (Geolocation API, Free Reuse Model Licence), paradigm.brussels (UrbIS, CC0), "
       "Service public de Wallonie (ICAR geoservices).")}</li>
<li>{t("Contours des provinces sur la carte du relevé : MeteoAlarm (EUMETNET). Carte du site : © les contributeurs "
       "d'OpenStreetMap (ODbL).",
       "Provinciegrenzen op de kaart van het rapport: MeteoAlarm (EUMETNET). Kaart op de site: © OpenStreetMap-"
       "bijdragers (ODbL).",
       "Province outlines on the report's map: MeteoAlarm (EUMETNET). Site map: © OpenStreetMap contributors "
       "(ODbL).")}</li></ul>
<p>{t(f"{BRAND} n'est pas affilié à l'IRM ni à aucun organisme public.",
      f"{BRAND} is niet verbonden aan het KMI of aan enige overheidsinstantie.",
      f"{BRAND} is not affiliated with the RMI or any public body.")}</p>""")


PAGES = {PATHS[role][lang]: (fn, lang) for role, fn in (("terms", terms), ("privacy", privacy),
                                                         ("legal", legal_notice)) for lang in LANGS}


def role_of(page_path: str) -> str:
    return next(role for role in ("terms", "privacy", "legal") if page_path in PATHS[role].values())
