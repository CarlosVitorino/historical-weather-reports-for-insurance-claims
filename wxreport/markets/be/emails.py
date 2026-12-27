"""The email that delivers a Belgian report, in the language of the pages the buyer ordered from."""
from ... import SUPPORT_EMAIL
from ...mailer import attachment, esc
from . import lang_of

# Confirms on a durable medium the consent given on the confirm page (Code de droit économique art. VI.53, 13°,
# and VI.45 §2 for the confirmation).
TEXT = {
    "fr": {
        "ready": "Votre relevé météo est prêt.", "date": "date", "ref": "Référence",
        "download": "Télécharger le relevé (PDF)", "attached": "le PDF est aussi joint à ce message.",
        "about": "Le relevé reprend les données publiques de l'Institut royal météorologique (IRM), sous licence "
                 "CC BY 4.0. Ce n'est pas une attestation délivrée par l'IRM ni une expertise. Conservez la "
                 "référence : elle désigne toujours le même fichier.",
        "waiver": "Avant de payer, vous avez demandé la fourniture immédiate de ce contenu numérique et reconnu perdre "
                  "votre droit de rétractation dès sa livraison (article VI.53, 13°, du Code de droit économique).",
        "help": "Une question ou un problème ? Répondez à ce message ou écrivez à",
        "subject": "Votre relevé météo du {day}",
    },
    "nl": {
        "ready": "Uw weerrapport is klaar.", "date": "datum", "ref": "Referentie",
        "download": "Rapport downloaden (pdf)", "attached": "de pdf zit ook als bijlage bij dit bericht.",
        "about": "Het rapport neemt de open data van het Koninklijk Meteorologisch Instituut (KMI) over, onder "
                 "licentie CC BY 4.0. Het is geen attest van het KMI en geen expertise. Bewaar de referentie: ze "
                 "verwijst altijd naar hetzelfde bestand.",
        "waiver": "Voor de betaling hebt u gevraagd om deze digitale inhoud meteen te leveren en erkend dat u uw "
                  "herroepingsrecht verliest zodra ze geleverd is (artikel VI.53, 13°, van het Wetboek van "
                  "economisch recht).",
        "help": "Een vraag of een probleem? Antwoord op dit bericht of schrijf naar",
        "subject": "Uw weerrapport van {day}",
    },
    "en": {
        "ready": "Your weather report is ready.", "date": "date", "ref": "Reference",
        "download": "Download the report (PDF)", "attached": "the PDF is also attached.",
        "about": "The report compiles the open data of the Royal Meteorological Institute of Belgium (RMI), under the "
                 "CC BY 4.0 licence. It is not an attestation issued by the RMI or an expert opinion. Keep the "
                 "reference: it always designates the same file.",
        "waiver": "Before paying, you asked for this digital content to be delivered immediately and acknowledged "
                  "losing your right of withdrawal once it is delivered (article VI.53, 13° of the Belgian Code of "
                  "Economic Law).",
        "help": "A question or a problem? Reply to this message or write to",
        "subject": "Your weather report for {day}",
    },
}


def report_email(order: dict, where: str, pdf: bytes, link: str) -> dict:
    x = TEXT[lang_of(order.get("lang"))]
    d = order["loss_date"]
    day = f"{d[8:10]}/{d[5:7]}/{d[:4]}"
    rid = order["report_id"]
    grey = 'style="color:#5b6675;font-size:13px"'
    html = f"""<p>{x['ready']}</p>
<p><b>{esc(where)}</b> · {x['date']} : {day}<br>
{x['ref']} : {rid}</p>
<p><a href="{link}">{x['download']}</a> — {x['attached']}</p>
<p {grey}>{x['about']}</p>
<p {grey}>{x['waiver']}</p>
<p {grey}>{x['help']} <a href="mailto:{SUPPORT_EMAIL}">{SUPPORT_EMAIL}</a>.</p>"""
    if lang_of(order.get("lang")) != "fr":
        html = html.replace(" : ", ": ")
    sep = " : " if lang_of(order.get("lang")) == "fr" else ": "
    text = f"""{x['ready']}

{where} · {x['date']}{sep}{day}
{x['ref']}{sep}{rid}

{x['download']}{sep}{link}
{x['attached'][0].upper() + x['attached'][1:]}

{x['about']}

{x['waiver']}

{x['help']} {SUPPORT_EMAIL}.
"""
    return {"to": [order["email"]], "subject": x["subject"].format(day=day) + f" — {rid}", "html": html, "text": text,
            "attachments": [attachment(f"{rid}.pdf", pdf)]}
