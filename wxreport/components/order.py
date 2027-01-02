"""The order steps' pages, for every country and product: the form (address, map, date, email), the page around it,
confirm and pay, the status page and "payment unavailable". The steps themselves are wxreport/orders.py.

A country or product gives what differs as data: the labels that name its claim (Form.place_label, Form.date_label),
fields of its own (Form.extra before the dates, Form.beside the date), its rows on the confirm page, the box a buyer
must tick in the EU (Confirm.consent), what "building" says. Everything else, words included, is shared.
"""
from dataclasses import dataclass
from datetime import date, timedelta
from html import escape

from .. import adclicks
from ..site import PIN_ICON, status_block
from . import WORDS

LANG_LABEL = {"fr": "Français", "nl": "Nederlands", "en": "English"}


@dataclass(frozen=True)
class Form:
    action: str
    min_date: date
    fine: str                           # under the button (HTML)
    lat_ph: str = ""                    # the coordinates' placeholders: a point in the country
    lon_ph: str = ""
    place_label: str = ""               # default: "Address"
    date_label: str = ""                # default: "Date of loss"
    dates: str = ""                     # fields that replace the one date (the multi-day report's first and last day)
    extra: str = ""                     # fields between the map and the dates (HTML)
    beside: str = ""                    # a field beside the date (HTML); the email then gets its own line
    hidden: str = ""                    # hidden inputs (HTML)
    title: str = ""                     # a heading inside the card
    cfg: str = ""                       # the map's data-cfg
    step: bool = False                  # phones: the address first, Continue opens the rest (docs/mobile-guide.md)


def form(locale: str, f: Form, v: dict, error: str = "", ask_coords: bool = False) -> str:
    t = WORDS(locale)
    g = lambda k: escape(str(v.get(k) or ""), quote=True)  # noqa: E731
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    show_coords = ask_coords or bool(v.get("lat"))
    err = f'<p class="err" role="alert">{escape(error)}</p>' if error else ""
    cfg = f' data-cfg="{f.cfg}"' if f.cfg else ""
    step = f.step and not (error or v.get("address") or v.get("lat"))    # a form sent back shows every field at once
    title = f"<h2>{escape(f.title)}</h2>" if f.title else ""
    email = (f'<label>{t("order.email")}<input type="email" name="email" required autocomplete="email" '
             f'value="{g("email")}" placeholder="{t("order.email_ph")}"></label>')
    dates = f.dates or (f'<label>{escape(f.date_label or t("order.date"))}<input type="date" name="loss_date" required '
                        f'min="{f.min_date.isoformat()}" max="{yesterday}" value="{g("loss_date")}"></label>')
    if f.dates:
        rows = f'<div class="row2">{dates}</div>' + (f'<div class="row2">{f.beside}{email}</div>' if f.beside else email)
    else:
        rows = f'<div class="row2">{dates}{f.beside}</div>{email}' if f.beside else f'<div class="row2">{dates}{email}</div>'
    nxt = f'<button class="btn btn-amber btn-block step-next" type="button">{t("order.continue")}</button><div class="step-rest">' \
        if f.step else ""
    return f"""<div class="form-card" id="order"{cfg}{" data-step-form" if step else ""}>{title}{err}
<form method="post" action="{f.action}" id="order-form" novalidate>{f.hidden}
<label for="address" style="margin-top:0">{escape(f.place_label or t("order.address"))}</label>
<div class="ac"><input id="address" name="address" autocomplete="off" value="{g('address')}" role="combobox"
 aria-autocomplete="list" aria-expanded="false" aria-controls="ac-list" placeholder="{t("order.address_ph")}">
<ul id="ac-list" role="listbox" hidden></ul></div>
<p class="fine" id="addr-hint" aria-live="polite"></p>{nxt}
<div id="map-wrap" hidden><div class="locate"><span class="fine" style="margin:0">{t("order.map_hint")}</span>
<span class="pinned" id="pinned">{PIN_ICON}<span>{t("order.pinned")}</span></span></div>
<div id="map"></div><p class="fine" id="map-note" aria-live="polite">{t("order.map_note")}</p></div>
<div id="coords" class="row2" {"" if show_coords else "hidden"}><label>{t("order.lat")}<input name="lat" id="lat"
 inputmode="decimal" value="{g('lat')}" placeholder="{f.lat_ph}"></label><label>{t("order.lon")}<input name="lon"
 id="lon" inputmode="decimal" value="{g('lon')}" placeholder="{f.lon_ph}"></label></div>
{f.extra}{rows}
<button class="btn btn-amber btn-block" type="submit">{t("order.continue")}</button>
<p class="fine">{f.fine}</p>{"</div>" if f.step else ""}
</form></div>"""


def language_field(locale: str, langs: tuple[str, ...], selected: str | None, default: str) -> str:
    """The report's language, for a country whose report prints in several."""
    sel = selected if selected in langs else default if default in langs else langs[0]
    opts = "".join(f'<option value="{x}"{" selected" if x == sel else ""}>{LANG_LABEL[x]}</option>' for x in langs)
    return f'<label>{WORDS(locale)("order.report_lang")}<select name="report_lang">{opts}</select></label>'


def page(locale: str, form_html: str, heading: str, lede: str, includes: list[str]) -> str:
    """Step 1: the stepper, the question, the form and what the report holds."""
    t = WORDS(locale)
    items = "".join(f"<li>{escape(x)}</li>" for x in includes)
    return (f'<div class="page page-form order-wrap"><ol class="stepper"><li class="on">1 · {t("order.step1")}</li>'
            f'<li>2 · {t("order.step2")}</li><li>3 · {t("order.step3")}</li></ol>\n<h1>{escape(heading)}</h1>\n'
            f'<p class="lede">{escape(lede)}</p>\n{form_html}\n<ul class="includes">{items}</ul></div>')


@dataclass(frozen=True)
class Confirm:
    action: str
    back: str
    price: str
    ready: bool                             # payments configured (or fake payments)
    rows: list[tuple[str, str]]             # (name, HTML) after the location
    how: str                                # how the location was found, under it
    terms: str                              # the terms page (or pages, HTML) the note links
    price_note: str = ""                    # default: "one report, no subscription"
    vat: bool = False                       # the price includes VAT (EU)
    consent: str = ""                       # the box a buyer must tick (EU: the waiver of the right of withdrawal)
    cfg: str = ""                           # the map's data-cfg
    ads: bool = True                        # the ad-click consent box, for an order that came from an ad


def confirm(locale: str, c: Confirm, o: dict, error: str = "") -> str:
    """Step 2: where the report is centred, what it is, the price; tick and pay, or go back."""
    t = WORDS(locale)
    lat, lon = o.get("site_lat"), o.get("site_lon")
    cfg = f' data-cfg="{c.cfg}"' if c.cfg else ""
    cmap = (f'<div id="confirm-map" data-lat="{lat}" data-lon="{lon}"{cfg} role="img" '
            f'aria-label="{escape(t("order.confirm.map"), quote=True)}"></div>') if lat is not None else ""
    how = t("order.confirm.how_pin", lat=f"{o['lat']:.5f}", lon=f"{o['lon']:.5f}") if o["lat"] is not None else c.how
    area = f'<br><span class="fine">{escape(o["county"] + " · ") if o.get("county") else ""}{escape(how)}</span>'
    rows = "".join(f"<dt>{escape(k)}</dt><dd>{v}</dd>" for k, v in c.rows)
    vat = f' {t("order.confirm.vat")}' if c.vat else ""
    consent = (f'<label class="consent"><input type="checkbox" name="consent" value="1" required> {escape(c.consent)}</label>'
               if c.consent else "")
    lang = locale.split("-")[0]
    ads = adclicks.consent_box(lang) if c.ads and lang in ("fr", "en") and any(o.get(k) for k in adclicks.KEYS) else ""
    unavailable = "" if c.ready else f'<p class="err">{t("order.confirm.not_ready")}</p>'
    err = f'<p class="err" role="alert">{escape(error)}</p>' if error else ""
    return f"""<div class="panel">{cmap}<dl>
<dt>{t("order.confirm.location")}</dt><dd><b>{escape(o['matched_address'] or o['address'])}</b>{area}</dd>{rows}
<dt>{t("order.confirm.to")}</dt><dd>{escape(o['email'])}</dd>
<dt>{t("order.confirm.price")}</dt><dd><b>{escape(c.price)}</b>{vat} · {escape(c.price_note or t("order.no_subscription"))}</dd></dl>{unavailable}{err}
<form method="post" action="{c.action}">{consent}{ads}<div class="actions">
<button class="btn btn-amber" type="submit">{t("order.confirm.pay", price=escape(c.price))}</button>
<a class="btn btn-ghost" href="{escape(c.back, quote=True)}">{t("order.confirm.edit")}</a></div></form>
<p class="fine">{t("order.confirm.pin")}</p>
<p class="fine">{t("order.pay_note", terms=c.terms)}</p></div>"""


def terms_link(locale: str, href: str) -> str:
    return f'<a href="{href}">{WORDS(locale)("order.terms")}</a>'


def status(locale: str, o: dict, state: str, building: str, where: str, ready_note: str = "") -> tuple[str, str, int | None]:
    """Step 3, by the order's state (orders.state): (page title, the page's panel, refresh seconds).
    building: what the report is being built from (HTML); where: the address and date line above the panel."""
    t = WORDS(locale)
    email = escape(o["email"])

    def panel(kind, head, text):
        return f'<p class="lede" style="margin:-6px 0 22px">{where}</p><div class="panel">{status_block(kind, head, text)}</div>'
    if state == "wait_pay":
        return t("order.status.wait.title"), panel("wait", t("order.status.wait.head"), f'<p class="fine">{t("order.status.wait.text")}</p>'), 5
    if state == "building":
        return t("order.status.building.title"), panel("wait", t("order.status.building.head"), building), 5
    if state == "ready":
        sent = {"sent": t("order.status.ready.sent", email=email), None: t("order.status.ready.sending", email=email)}.get(
            o.get("email_status"), "")
        note = f" {escape(ready_note)}" if ready_note else ""
        return t("order.status.ready.title"), panel("ok", t("order.status.ready.title"), (
            f'<p>{t("order.status.ready.id")} <span class="rid">{o["report_id"]}</span></p><div class="actions">'
            f'<a class="btn btn-amber" href="/orders/{o["id"]}/{o["token"]}/report.pdf">{t("order.status.ready.download")}'
            f'</a></div><p class="fine">{t("order.status.ready.keep")}{note} {sent}</p>')), None
    if state == "refunded":
        return t("order.status.refunded"), panel("bad", t("order.status.refunded"), ""), None
    return t("order.status.failed.title"), panel("bad", t("order.status.failed.head"), f"<p>{t('order.status.failed.text', email=email)}</p>"), None


def unavailable(locale: str, retry: str) -> tuple[str, str]:
    """The payment page could not be opened: (title, panel)."""
    t = WORDS(locale)
    return t("order.status.unavailable.title"), (
        f'<div class="panel"><p class="err">{t("order.status.unavailable.text")}</p><div class="actions">'
        f'<a class="btn btn-navy" href="{retry}">{t("order.status.unavailable.retry")}</a></div></div>')
