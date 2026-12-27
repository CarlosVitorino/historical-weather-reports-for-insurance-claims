"""The email that delivers a French report, in the language of the pages the buyer ordered from."""
from ... import SUPPORT_EMAIL
from ...mailer import attachment, esc


# Confirms on a durable medium the buyer's consent given on the confirm page (Code de la consommation L221-13).
WAIVER_FR = ("Avant de payer, vous avez demandé la fourniture immédiate de ce contenu numérique et reconnu perdre votre "
             "droit de rétractation dès sa livraison (article L221-28, 13° du Code de la consommation).")


WAIVER_EN = ("Before paying, you asked for this digital content to be delivered immediately and acknowledged losing your "
             "right of withdrawal once it is delivered (article L221-28, 13° of the French Consumer Code).")


def report_email(order: dict, where: str, pdf: bytes, link: str) -> dict:
    d = order["loss_date"]
    day = f"{d[8:10]}/{d[5:7]}/{d[:4]}"
    if order.get("lang") == "en":
        return _report_en(order, where, pdf, link, day)
    html = f"""<p>Votre relevé météo est prêt.</p>
<p><b>{esc(where)}</b> · date : {day}<br>
Référence : {order['report_id']}</p>
<p><a href="{link}">Télécharger le relevé (PDF)</a> — le PDF est aussi joint à ce message.</p>
<p style="color:#5b6675;font-size:13px">Le relevé reprend les données publiques de Météo-France. Ce n'est pas un
certificat délivré par Météo-France ni une expertise. Conservez la référence : elle désigne toujours le même fichier.</p>
<p style="color:#5b6675;font-size:13px">{WAIVER_FR}</p>
<p style="color:#5b6675;font-size:13px">Une question ou un problème ? Répondez à ce message ou écrivez à
<a href="mailto:{SUPPORT_EMAIL}">{SUPPORT_EMAIL}</a>.</p>"""
    text = f"""Votre relevé météo est prêt.

{where} · date : {day}
Référence : {order['report_id']}

Télécharger le relevé (PDF) : {link}
Le PDF est aussi joint à ce message.

Le relevé reprend les données publiques de Météo-France. Ce n'est pas un certificat délivré par Météo-France ni
une expertise. Conservez la référence : elle désigne toujours le même fichier.

{WAIVER_FR}

Une question ou un problème ? Répondez à ce message ou écrivez à {SUPPORT_EMAIL}.
"""
    return {"to": [order["email"]], "subject": f"Votre relevé météo du {day} — {order['report_id']}",
            "html": html, "text": text,
            "attachments": [attachment(f"{order['report_id']}.pdf", pdf)]}


def _report_en(order: dict, where: str, pdf: bytes, link: str, day: str) -> dict:
    """The same email for a buyer who ordered from the English pages of the France edition."""
    html = f"""<p>Your weather report is ready.</p>
<p><b>{esc(where)}</b> · date: {day}<br>
Reference: {order['report_id']}</p>
<p><a href="{link}">Download the report (PDF)</a> — the PDF is also attached. It is in French, for your French
insurer.</p>
<p style="color:#5b6675;font-size:13px">The report compiles Météo-France public data. It is not a certificate issued
by Météo-France or an expert opinion. Keep the reference: it always designates the same file.</p>
<p style="color:#5b6675;font-size:13px">{WAIVER_EN}</p>
<p style="color:#5b6675;font-size:13px">A question or a problem? Reply to this message or write to
<a href="mailto:{SUPPORT_EMAIL}">{SUPPORT_EMAIL}</a>.</p>"""
    text = f"""Your weather report is ready.

{where} · date: {day}
Reference: {order['report_id']}

Download the report (PDF): {link}
The PDF is also attached. It is in French, for your French insurer.

The report compiles Météo-France public data. It is not a certificate issued by Météo-France or an expert opinion.
Keep the reference: it always designates the same file.

{WAIVER_EN}

A question or a problem? Reply to this message or write to {SUPPORT_EMAIL}.
"""
    return {"to": [order["email"]], "subject": f"Your weather report for {day} — {order['report_id']}",
            "html": html, "text": text,
            "attachments": [attachment(f"{order['report_id']}.pdf", pdf)]}
