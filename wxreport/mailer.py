"""Email through Resend (https://resend.com): the report to the buyer, and alerts to the operator.

Sender: RESEND_FROM, default "Weather Evidence <report@weatherevidence.com>". Replies go to SUPPORT_EMAIL.
Alerts go to ALERT_EMAIL, default SUPPORT_EMAIL. weatherevidence.com must be a verified domain in Resend.
"""
import base64

import requests

from . import BRAND, PRODUCT, SUPPORT_EMAIL
from .config import Settings

RESEND = "https://api.resend.com/emails"


def _send(cfg: Settings, body: dict) -> tuple[bool, str]:
    if not cfg.email_ready:
        return False, "email not configured"
    try:
        r = requests.post(RESEND, json={"from": cfg.resend_from, "reply_to": SUPPORT_EMAIL, **body}, timeout=30,
                          headers={"Authorization": f"Bearer {cfg.resend_api_key}"})
    except requests.RequestException as e:
        return False, f"Resend unreachable: {e}"
    if r.status_code >= 300:
        return False, f"Resend {r.status_code}: {r.text[:300]}"
    return True, r.json().get("id", "")


def send_report(cfg: Settings, order: dict, pdf: bytes, link: str) -> tuple[bool, str]:
    where = order.get("matched_address") or order["address"]
    if (order.get("report_type") or "").startswith("fr-"):
        return _send(cfg, _report_fr(order, where, pdf, link))
    html = f"""<p>Your {PRODUCT} is ready.</p>
<p><b>{_esc(where)}</b> · loss date {order['loss_date']}<br>
Report ID: {order['report_id']}</p>
<p><a href="{link}">Download the report (PDF)</a> — the PDF is also attached.</p>
<p style="color:#5b6675;font-size:13px">The report compiles public US government weather records. It is not a
certified government record or expert opinion. Keep the report ID: the same ID always identifies the same file.</p>
<p style="color:#5b6675;font-size:13px">Questions or a problem with the report? Reply to this email or write to
<a href="mailto:{SUPPORT_EMAIL}">{SUPPORT_EMAIL}</a>.</p>"""
    text = f"""Your {PRODUCT} is ready.

{where} · loss date {order['loss_date']}
Report ID: {order['report_id']}

Download the report (PDF): {link}
The PDF is also attached.

The report compiles public US government weather records. It is not a certified government record or expert
opinion. Keep the report ID: the same ID always identifies the same file.

Questions or a problem with the report? Reply to this email or write to {SUPPORT_EMAIL}.
"""
    return _send(cfg, {"to": [order["email"]],
                       "subject": f"Your weather report for {order['loss_date']} — {order['report_id']}",
                       "html": html, "text": text,
                       "attachments": [{"filename": f"{order['report_id']}.pdf",
                                        "content": base64.b64encode(pdf).decode()}]})


def send_alert(cfg: Settings, subject: str, text: str) -> tuple[bool, str]:
    """A plain-text note to the operator: a failed report or email, a refund, a dispute, a new sale."""
    return _send(cfg, {"to": [cfg.alert_email or SUPPORT_EMAIL], "subject": f"[{BRAND}] {subject}",
                       "text": f"{text}\n\nAdmin: {cfg.base_url}/admin#orders\n"})


def _esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# Confirms on a durable medium the buyer's consent given on the confirm page (Code de la consommation L221-13).
WAIVER_FR = ("Avant de payer, vous avez demandé la fourniture immédiate de ce contenu numérique et reconnu perdre votre "
             "droit de rétractation dès sa livraison (article L221-28, 13° du Code de la consommation).")


WAIVER_EN = ("Before paying, you asked for this digital content to be delivered immediately and acknowledged losing your "
             "right of withdrawal once it is delivered (article L221-28, 13° of the French Consumer Code).")


def _report_fr(order: dict, where: str, pdf: bytes, link: str) -> dict:
    d = order["loss_date"]
    day = f"{d[8:10]}/{d[5:7]}/{d[:4]}"
    if order.get("lang") == "en":
        return _report_fr_en(order, where, pdf, link, day)
    html = f"""<p>Votre relevé météo est prêt.</p>
<p><b>{_esc(where)}</b> · date : {day}<br>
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
            "attachments": [{"filename": f"{order['report_id']}.pdf", "content": base64.b64encode(pdf).decode()}]}


def _report_fr_en(order: dict, where: str, pdf: bytes, link: str, day: str) -> dict:
    """The same email for a buyer who ordered from the English pages of the France edition."""
    html = f"""<p>Your weather report is ready.</p>
<p><b>{_esc(where)}</b> · date: {day}<br>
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
            "attachments": [{"filename": f"{order['report_id']}.pdf", "content": base64.b64encode(pdf).decode()}]}
