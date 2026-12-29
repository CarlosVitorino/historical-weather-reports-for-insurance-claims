"""The multi-day report's HTML: the public page with its order form, the confirm and status steps, and the email.

Every string comes from i18n/<lang>.py; every number goes through pdf.Format, so the page shows the units and the
date style of the market's report. The page follows docs/design-guide.md: a dark band (.rx) with .wrap, then
.rs bands; the confirm and status steps sit in .page.page-form.
"""
from datetime import date, timedelta
from html import escape

from .. import SUPPORT_EMAIL, adclicks, site
from ..mailer import attachment, esc
from . import MAX_DAYS, days_between, report_lang
from .pdf import WORDS, Format, thresholds

LANG_LABEL = {"en": "English", "fr": "Français", "nl": "Nederlands"}

# Scoped to the page (.md-*); radii, widths and colours from the tokens in site.CSS.
STYLE = """<style>
.md-hero .wrap{display:grid;grid-template-columns:minmax(0,1fr) minmax(340px,460px);gap:clamp(28px,5vw,64px);align-items:start}
.md-hero h1{font-size:clamp(2rem,4.4vw,3.2rem);line-height:1.08;letter-spacing:-.035em}
.md-hero .lede{max-width:var(--measure)}
.md-points{display:flex;flex-wrap:wrap;gap:10px;margin:24px 0 0;padding:0;list-style:none}
.md-points li{padding:7px 14px;border:1px solid rgba(255,255,255,.18);border-radius:var(--r-pill);color:#e4ebf3;font-size:.88rem}
.md-hero .form-card h2{font-size:1.25rem;margin:0 0 14px;color:var(--ink)}
.md-span{display:flex;justify-content:space-between;align-items:center;gap:10px;margin-top:8px}
.md-count{flex:none;padding:3px 10px;border-radius:var(--r-pill);background:var(--navy-100);color:var(--navy-800);font:500 .78rem/1.4 var(--mono)}
.md-count.over{background:var(--amber-50);color:var(--amber-ink)}
.md-uses{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:16px}
.md-uses li{padding:20px;background:#fff;border:1px solid var(--rule);border-top:3px solid var(--amber);border-radius:var(--r-md)}
.md-uses b{color:var(--ink)}.md-uses p{margin:6px 0 0;color:var(--muted);font-size:.93rem;line-height:1.55}
.md-two{display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,.85fr);gap:clamp(28px,5vw,64px);align-items:start}
.md-tbl-wrap{overflow-x:auto;border:1px solid var(--rule);border-radius:var(--r-lg);background:#fff;box-shadow:var(--shadow)}
.md-tbl{width:100%;border-collapse:collapse;font-size:.9rem;font-variant-numeric:tabular-nums;min-width:520px}
.md-tbl th,.md-tbl td{padding:11px 14px;text-align:left;border-bottom:1px solid var(--rule);white-space:nowrap}
.md-tbl thead th{font:500 .68rem/1.3 var(--mono);letter-spacing:.06em;text-transform:uppercase;color:var(--muted);background:var(--paper)}
.md-tbl tbody tr:last-child td{border-bottom:0}
.md-tag{display:inline-block;margin:0 4px 0 0;padding:2px 8px;border-radius:var(--r-pill);font-size:.74rem;background:var(--navy-100);color:var(--navy-800)}
.md-tag.hot{background:var(--amber-50);color:var(--amber-ink)}
.md-inside{list-style:none;margin:0;padding:0;display:grid;gap:12px}
.md-inside li{position:relative;padding-left:28px;color:var(--ink)}
.md-inside li:before{content:"✓";position:absolute;left:0;color:var(--green);font-weight:700}
.md-compare{margin-top:28px;padding:20px 22px;background:var(--paper);border:1px solid var(--rule);border-radius:var(--r-md);color:var(--body)}
.md-compare b{color:var(--ink)}
@media (max-width:1040px){.md-uses{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media (max-width:900px){.md-hero .wrap,.md-two{grid-template-columns:minmax(0,1fr)}}
@media (max-width:560px){.md-uses{grid-template-columns:minmax(0,1fr)}.md-points li{font-size:.82rem}}
</style>"""

# Keeps the "n days" pill and the last day's limits in step with the first day (31 days at most). The server checks
# the same rules: the form still works without it.
SPAN_SCRIPT = """<script>(function(){var f=document.getElementById("order-form");if(!f)return;
var a=f.elements.loss_date,b=f.elements.end_date,c=document.getElementById("md-count");if(!a||!b||!c)return;
var tpl=c.getAttribute("data-tpl"),max=%d;
function d(s){var p=s.split("-");return Date.UTC(+p[0],+p[1]-1,+p[2]);}
function iso(t){return new Date(t).toISOString().slice(0,10);}
function upd(){if(a.value){var lim=iso(d(a.value)+(max-1)*864e5);b.min=a.value;b.max=lim<b.dataset.last?lim:b.dataset.last;
if(!b.value)b.value=a.value;}
if(a.value&&b.value){var n=Math.round((d(b.value)-d(a.value))/864e5)+1;c.textContent=tpl.replace("{n}",n);
c.hidden=n<1;c.classList.toggle("over",n>max);}else{c.hidden=true;}}
a.addEventListener("change",upd);b.addEventListener("change",upd);upd();})();</script>""" % MAX_DAYS


def _t(lang: str):
    return WORDS(lang)


def _pairs(text: str) -> list[tuple[str, str]]:
    return [tuple(x.split("|", 1)) for x in text.split("##")]


def form(spec, v: dict, lang: str, price: str, error: str = "", ask_coords: bool = False) -> str:
    t = _t(lang)
    g = lambda k: escape(str(v.get(k) or ""), quote=True)  # noqa: E731
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    show_coords = ask_coords or bool(v.get("lat"))
    err = f'<p class="err" role="alert">{escape(error)}</p>' if error else ""
    cfg = f' data-cfg="{spec.map_cfg(lang)}"' if spec.map_cfg else ""
    f = Format(lang, spec.units, "UTC")
    langs = ""
    if len(spec.report_langs) > 1:
        sel = v.get("report_lang") if v.get("report_lang") in spec.report_langs else (
            lang if lang in spec.report_langs else spec.report_langs[0])
        opts = "".join(f'<option value="{x}"{" selected" if x == sel else ""}>{LANG_LABEL[x]}</option>'
                       for x in spec.report_langs)
        langs = f'<label>{t("form.report_lang")}<select name="report_lang">{opts}</select></label>'
    email = (f'<label>{t("form.email")}<input type="email" name="email" required autocomplete="email" '
             f'value="{g("email")}" placeholder="{t("form.email_ph")}"></label>')
    last_row = f'<div class="row2">{langs}{email}</div>' if langs else email
    return f"""<div class="form-card" id="order"{cfg}>{err}<h2>{t("page.form_title")}</h2>
<form method="post" action="{spec.paths[lang]}" id="order-form" novalidate>
<label for="address" style="margin-top:0">{t("form.address")}</label>
<div class="ac"><input id="address" name="address" autocomplete="off" value="{g('address')}" role="combobox"
 aria-autocomplete="list" aria-expanded="false" aria-controls="ac-list" placeholder="{t("form.address_ph")}">
<ul id="ac-list" role="listbox" hidden></ul></div>
<p class="fine" id="addr-hint" aria-live="polite"></p>
<div id="map-wrap" hidden><div class="locate"><span class="fine" style="margin:0">{t("form.map_hint")}</span>
<span class="pinned" id="pinned">{site.PIN_ICON}<span>{t("form.pinned")}</span></span></div>
<div id="map"></div><p class="fine" id="map-note" aria-live="polite">{t("form.map_note")}</p></div>
<div id="coords" class="row2" {"" if show_coords else "hidden"}><label>{t("form.lat")}<input name="lat" id="lat"
 inputmode="decimal" value="{g('lat')}" placeholder="{spec.lat_ph}"></label><label>{t("form.lon")}<input name="lon"
 id="lon" inputmode="decimal" value="{g('lon')}" placeholder="{spec.lon_ph}"></label></div>
<div class="row2"><label>{t("form.start")}<input type="date" name="loss_date" required min="{spec.min_date.isoformat()}"
 max="{yesterday}" value="{g('loss_date')}"></label>
<label>{t("form.end")}<input type="date" name="end_date" required min="{spec.min_date.isoformat()}" max="{yesterday}"
 data-last="{yesterday}" value="{g('end_date')}"></label></div>
<div class="md-span"><p class="fine" style="margin:0">{t("form.span", min=f.date(spec.min_date))}</p>
<span class="md-count" id="md-count" data-tpl="{escape(t('form.count'), quote=True)}" hidden></span></div>
{last_row}
<button class="btn btn-amber btn-block" type="submit">{t("form.continue")}</button>
<p class="fine">{t("form.fine", price=price)}</p>
</form></div>{SPAN_SCRIPT}"""


def _preview(spec, lang: str) -> str:
    """A few illustrative rows in the market's units: what the day-by-day table looks like."""
    t, f = _t(lang), Format(lang, spec.units, "UTC")
    th = thresholds(spec.units)
    rows = [(date(2025, 3, 3), 4.1, 9.8, 12.4, 72 / 3.6), (date(2025, 3, 4), 1.2, 7.5, 3.0, 48 / 3.6),
            (date(2025, 3, 5), -2.3, 5.1, 0.0, 31 / 3.6), (date(2025, 3, 6), -0.6, 6.8, 0.2, 39 / 3.6),
            (date(2025, 3, 7), 5.4, 11.2, 21.6, 104 / 3.6)]
    body = ""
    for d, lo, hi, rain, gust in rows:
        tags = []
        if rain >= th.rain_high:
            tags.append(("hot", t("mark.heavy")))
        elif rain >= th.rain_low:
            tags.append(("", t("mark.rain")))
        if lo < th.frost:
            tags.append(("", t("mark.frost")))
        if gust >= th.gust_high:
            tags.append(("hot", t("mark.storm")))
        elif gust >= th.gust_low:
            tags.append(("", t("mark.wind")))
        marks = "".join(f'<span class="md-tag {c}">{escape(x)}</span>' for c, x in tags)
        body += (f"<tr><td>{f.weekday(d)} {f.short(d)}</td><td>{f.temp(lo)}</td><td>{f.temp(hi)}</td>"
                 f"<td>{f.precip(rain)}</td><td>{f.speed(gust)}</td><td>{marks}</td></tr>")
    head = "".join(f'<th scope="col">{t(k)}</th>' for k in ("daily.col.date", "daily.col.low", "daily.col.high",
                                                             "daily.col.precip", "daily.col.gust", "daily.col.marks"))
    return (f'<div class="md-tbl-wrap"><table class="md-tbl"><thead><tr>{head}</tr></thead><tbody>{body}</tbody>'
            f'</table></div><p class="fine">{t("page.preview_note")}</p>')


def landing(spec, lang: str, price: str, single_price: str, form_html: str) -> str:
    t = _t(lang)
    points = "".join(f"<li>{escape(p)}</li>" for p in t("page.points", price=price).split("|"))
    uses = "".join(f"<li><b>{escape(a)}</b><p>{escape(b)}</p></li>" for a, b in _pairs(t("page.uses")))
    inside_items = t("page.inside").split("|")
    if spec.warnings:
        inside_items.insert(-1, t("page.inside_warnings"))
    inside = "".join(f"<li>{escape(x)}</li>" for x in inside_items)
    faq = "".join(f"<details><summary>{escape(q)}</summary><p>{escape(a)}</p></details>"
                  for q, a in _pairs(t("page.faq", price=price, min_year=spec.min_date.year)))
    single = spec.single.get(lang, "")
    compare = escape(t("page.compare", single=single_price)).replace(
        escape(single_price), f'<a href="{single}"><b>{escape(single_price)}</b></a>' if single else escape(single_price))
    return f"""{STYLE}<section class="rx md-hero"><div class="wrap"><div>
<p class="eyebrow">{t("page.eyebrow")}</p><h1>{t("page.h1")}</h1>
<p class="lede">{escape(t("page.lede", price=price))}</p><ul class="md-points">{points}</ul></div>
{form_html}</div></section>
<section class="rs"><div class="wrap"><div class="section-head"><h2>{t("page.uses_title")}</h2></div>
<ul class="md-uses">{uses}</ul></div></section>
<section class="rs alt"><div class="wrap md-two"><div><div class="section-head" style="margin-bottom:24px">
<h2>{t("page.preview_title")}</h2></div>{_preview(spec, lang)}</div>
<div><h2 style="margin:0 0 20px">{t("page.inside_title")}</h2><ul class="md-inside">{inside}</ul>
<div class="md-compare"><b>{t("page.compare_title")}</b><p style="margin:6px 0 0">{compare}</p></div></div></div></section>
<section class="rs"><div class="wrap"><div class="section-head center"><h2>{t("page.faq_title")}</h2></div>
<div class="faq">{faq}</div></div></section>"""


def period_text(spec, lang: str, start: date, end: date) -> str:
    return Format(lang, spec.units, "UTC").period(start, end)


def confirm(spec, o: dict, lang: str, price: str, back: str, action: str, ready: bool, error: str = "") -> str:
    t = _t(lang)
    start, end = date.fromisoformat(o["loss_date"]), date.fromisoformat(o["end_date"])
    how = (t("confirm.how_pin", lat=f"{o['lat']:.5f}", lon=f"{o['lon']:.5f}") if o["lat"] is not None
           else t("confirm.how_address"))
    lat, lon = o.get("site_lat"), o.get("site_lon")
    cfg = f' data-cfg="{spec.map_cfg(lang)}"' if spec.map_cfg else ""
    cmap = (f'<div id="confirm-map" data-lat="{lat}" data-lon="{lon}"{cfg} role="img" '
            f'aria-label="{escape(t("confirm.map"), quote=True)}"></div>') if lat is not None else ""
    area = f'<br><span class="fine">{escape(o["county"] + " · ") if o["county"] else ""}{how}</span>'
    rl = report_lang(o, spec.report_langs[0])
    lang_row = (f'<dt>{t("confirm.lang")}</dt><dd>{LANG_LABEL.get(rl, rl)}</dd>' if len(spec.report_langs) > 1 else "")
    vat = f' {t("confirm.vat")}' if spec.eu else ""
    consent = (f'<label class="consent"><input type="checkbox" name="consent" value="1" required> '
               f'{escape(spec.consent.get(lang, ""))}</label>') if spec.eu else ""
    ads = adclicks.consent_box(lang) if lang in ("fr", "en") and any(o.get(k) for k in adclicks.KEYS) else ""
    unavailable = "" if ready else f'<p class="err">{t("confirm.not_ready")}</p>'
    err = f'<p class="err" role="alert">{escape(error)}</p>' if error else ""
    terms = spec.terms.get(lang, "")
    return f"""<div class="panel">{cmap}<dl>
<dt>{t("confirm.location")}</dt><dd><b>{escape(o['matched_address'] or o['address'])}</b>{area}</dd>
<dt>{t("confirm.report")}</dt><dd>{t("confirm.report_value")}</dd>
<dt>{t("confirm.period")}</dt><dd><b>{escape(period_text(spec, lang, start, end))}</b></dd>{lang_row}
<dt>{t("confirm.to")}</dt><dd>{escape(o['email'])}</dd>
<dt>{t("confirm.price")}</dt><dd><b>{price}</b>{vat} · {t("confirm.price_note")}</dd></dl>{unavailable}{err}
<form method="post" action="{action}">{consent}{ads}<div class="actions">
<button class="btn btn-amber" type="submit">{t("confirm.pay", price=price)}</button>
<a class="btn btn-ghost" href="{escape(back, quote=True)}">{t("confirm.edit")}</a></div></form>
<p class="fine">{t("confirm.pin")}</p>
{_pay_note(lang, terms)}</div>"""


def _pay_note(lang: str, terms: str) -> str:
    text = {
        "en": f'Payment is processed by Creem (creem.io), our reseller and merchant of record, which also issues your '
              f'receipt. By paying you agree to our <a href="{terms}">terms</a>. The report is built and delivered '
              f'straight away.',
        "fr": f'Le paiement est traité par Creem (creem.io), notre revendeur et vendeur officiel (merchant of record), '
              f'qui émet votre reçu. En payant, vous acceptez nos <a href="{terms}">conditions de vente</a>. Le relevé '
              f'est produit et livré immédiatement.',
        "nl": f'De betaling wordt verwerkt door Creem (creem.io), onze wederverkoper en officiële verkoper (merchant '
              f'of record), die uw ontvangstbewijs opstelt. Door te betalen aanvaardt u onze <a href="{terms}">'
              f'verkoopvoorwaarden</a>. Het rapport wordt meteen gemaakt en geleverd.',
    }
    return f'<p class="fine">{text.get(lang, text["en"])}</p>'


def status(spec, o: dict, lang: str, state: str) -> tuple[str, str, str, int | None]:
    """(page title, status kind, inner HTML, refresh seconds) for the order's state."""
    t = _t(lang)
    email = escape(o["email"])
    n = days_between(date.fromisoformat(o["loss_date"]), date.fromisoformat(o["end_date"]))
    if state == "wait_pay":
        return t("status.wait.title"), "wait", site.status_block(
            "wait", t("status.wait.head"), f'<p class="fine">{t("status.wait.text")}</p>'), 5
    if state == "building":
        return t("status.building.title"), "wait", site.status_block(
            "wait", t("status.building.head"), f"<p>{t('status.building.text', n=n, email=email)}</p>"), 5
    if state == "ready":
        sent = {"sent": t("status.ready.sent", email=email), None: t("status.ready.sending", email=email)}.get(
            o["email_status"], "")
        return t("status.ready.title"), "ok", site.status_block("ok", t("status.ready.title"), (
            f'<p>{t("status.ready.id")} <span class="rid">{o["report_id"]}</span></p><div class="actions">'
            f'<a class="btn btn-amber" href="/orders/{o["id"]}/{o["token"]}/report.pdf">{t("status.ready.download")}'
            f'</a></div><p class="fine">{t("status.ready.keep")} {sent}</p>')), None
    if state == "refunded":
        return t("status.refunded"), "bad", site.status_block("bad", t("status.refunded"), ""), None
    return t("status.failed.title"), "bad", site.status_block(
        "bad", t("status.failed.head"), f"<p>{t('status.failed.text', email=email)}</p>"), None


def report_email(order: dict, where: str, pdf: bytes, link: str) -> dict:
    from .web import spec_for
    spec = spec_for(order["market"])
    lang = spec.lang_of(order.get("lang"))
    t = _t(lang)
    start, end = date.fromisoformat(order["loss_date"]), date.fromisoformat(order["end_date"])
    period = period_text(spec, lang, start, end)
    rid = order["report_id"]
    grey = 'style="color:#5b6675;font-size:13px"'
    about = t("mail.about", sources=spec.sources)
    waiver = t("mail.waiver") if spec.eu else ""
    html = f"""<p>{t('mail.ready')}</p>
<p><b>{esc(where)}</b> · {esc(period)}<br>{t('mail.id')}: {rid}</p>
<p><a href="{link}">{t('mail.download')}</a> — {t('mail.attached')}</p>
<p {grey}>{esc(about)}</p>{f'<p {grey}>{esc(waiver)}</p>' if waiver else ''}
<p {grey}>{t('mail.help')} <a href="mailto:{SUPPORT_EMAIL}">{SUPPORT_EMAIL}</a>.</p>"""
    text = (f"{t('mail.ready')}\n\n{where} · {period}\n{t('mail.id')}: {rid}\n\n{t('mail.download')}: {link}\n"
            f"{t('mail.attached')}\n\n{about}\n" + (f"\n{waiver}\n" if waiver else "") +
            f"\n{t('mail.help')} {SUPPORT_EMAIL}.\n")
    return {"to": [order["email"]], "subject": t("mail.subject", period=period, report_id=rid), "html": html,
            "text": text, "attachments": [attachment(f"{rid}.pdf", pdf)]}

