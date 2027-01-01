"""Email through Resend (https://resend.com): the report to the buyer, and alerts to the operator.

Sender: RESEND_FROM, default "Weather Evidence <report@weatherevidence.com>". Replies go to SUPPORT_EMAIL.
Alerts go to ALERT_EMAIL, default SUPPORT_EMAIL. weatherevidence.com must be a verified domain in Resend.
"""
import base64

import requests

from . import BRAND, SUPPORT_EMAIL
from .config import Settings

RESEND = "https://api.resend.com/emails"


def _send(cfg: Settings, body: dict, key: str = "") -> tuple[bool, str]:
    """key: Resend sends a repeated key once (kept 24 h), so a retry after a lost answer is not a second email."""
    if not cfg.email_ready:
        return False, "email not configured"
    try:
        r = requests.post(RESEND, json={"from": cfg.resend_from, "reply_to": SUPPORT_EMAIL, **body}, timeout=30,
                          headers={"Authorization": f"Bearer {cfg.resend_api_key}"}
                          | ({"Idempotency-Key": key} if key else {}))
    except requests.RequestException as e:
        return False, f"Resend unreachable: {e}"
    if r.status_code >= 300:
        return False, f"Resend {r.status_code}: {r.text[:300]}"
    return True, r.json().get("id", "")


def send_report(cfg: Settings, order: dict, pdf: bytes, link: str) -> tuple[bool, str]:
    """The report to the buyer, in the words of the market the order was placed in."""
    from .markets import of
    from .multiday import is_multiday
    where = order.get("matched_address") or order["address"]
    if is_multiday(order):
        from .multiday.pages import report_email
        return _send(cfg, report_email(order, where, pdf, link))
    return _send(cfg, of(order).report_email(order, where, pdf, link))


def send_notice(cfg: Settings, body: dict, key: str) -> tuple[bool, str]:
    """An email a visitor asked for (markets/fr/notify.py)."""
    return _send(cfg, body, key)


def send_alert(cfg: Settings, subject: str, text: str) -> tuple[bool, str]:
    """A plain-text note to the operator: a failed report or email, a refund, a dispute, a new sale."""
    return _send(cfg, {"to": [cfg.alert_email or SUPPORT_EMAIL], "subject": f"[{BRAND}] {subject}",
                       "text": f"{text}\n\nAdmin: {cfg.base_url}/admin#orders\n"})


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def attachment(name: str, pdf: bytes) -> dict:
    return {"filename": name, "content": base64.b64encode(pdf).decode()}
