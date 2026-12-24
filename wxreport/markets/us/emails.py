"""The email that delivers a US report."""
from ... import PRODUCT, SUPPORT_EMAIL
from ...mailer import attachment, esc


def report_email(order: dict, where: str, pdf: bytes, link: str) -> dict:
    html = f"""<p>Your {PRODUCT} is ready.</p>
<p><b>{esc(where)}</b> · loss date {order['loss_date']}<br>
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
    return {"to": [order["email"]],
            "subject": f"Your weather report for {order['loss_date']} — {order['report_id']}",
            "html": html, "text": text,
            "attachments": [attachment(f"{order['report_id']}.pdf", pdf)]}
