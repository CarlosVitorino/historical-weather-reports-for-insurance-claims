"""The multi-day report's HTML: the public page with its order form, the confirm and status steps, and the email.

Every string comes from i18n/<lang>.py; every number goes through pdf.Format, so the page shows the units and the
date style of the market's report. The page follows docs/design-guide.md: a dark band (.rx) with .wrap, then
.rs bands; the confirm and status steps sit in .page.page-form.
"""
import json
from datetime import date, timedelta
from functools import lru_cache
from html import escape

from .. import SUPPORT_EMAIL, adclicks, site
from ..assets import STATIC, asset
from ..brand import mark_svg
from ..mailer import attachment, esc
from . import MAX_DAYS, days_between, report_lang
from .pdf import WORDS, Format, thresholds

LANG_LABEL = {"en": "English", "fr": "Français", "nl": "Nederlands"}

# Scoped to the page (.md-*); the hero is the shared .hero (one window high on desktop), with the shared report card
# (.rp) showing the public sample. Radii, widths and colours from the tokens in site.CSS.
STYLE = """<style>
.md-hero .lede{max-width:34rem}
.md-hero .assure{color:#a9b8c9}
.md-story{margin:0;padding:12px 16px 0;color:var(--ink);font-weight:600;font-size:.86rem;letter-spacing:-.01em}
.md-chart{display:flex;flex-direction:column;padding:6px 12px 4px}
.md-chart svg{width:100%;height:auto;max-height:clamp(150px,30vh,250px)}
.md-chart .ax{font:500 10.5px var(--mono);fill:var(--faint)}
.md-legend{flex:none;display:flex;flex-wrap:wrap;gap:4px 14px;margin:0;padding:6px 0 4px;list-style:none;font-size:.72rem;color:var(--muted)}
.md-legend li{display:flex;align-items:center;gap:6px}
.md-legend i{display:inline-block;width:10px;height:10px;border-radius:var(--r-xs);background:var(--navy-700)}
.md-legend i.g{border-radius:50%;background:var(--amber)}
.md-order{display:grid;grid-template-columns:minmax(0,1fr) minmax(340px,480px);grid-template-areas:"intro form" "extra form";
  column-gap:clamp(32px,5vw,72px);align-items:start}
.md-order>.intro{grid-area:intro}.md-order>.extra{grid-area:extra}.md-order>.form-card{grid-area:form}
.md-order .form-card{box-shadow:var(--shadow)}
.md-order .form-card h2{font-size:1.25rem;margin:0 0 14px;color:var(--ink)}
.md-order .form-card .err{margin:0 0 16px}
.md-steps{list-style:none;counter-reset:s;margin:28px 0 0;padding:0;display:grid;gap:16px}
.md-steps li{counter-increment:s;position:relative;padding-left:46px;color:var(--ink);line-height:1.5}
.md-steps li:before{content:counter(s);position:absolute;left:0;top:-2px;width:30px;height:30px;border-radius:50%;
  display:grid;place-items:center;background:var(--navy-900);color:#fff;font:600 .85rem/1 var(--sans)}
.md-inside{list-style:none;margin:32px 0 0;padding:24px 0 0;border-top:1px solid var(--rule);display:grid;gap:10px}
.md-inside li{position:relative;padding-left:28px;color:var(--body)}
.md-inside li:before{content:"✓";position:absolute;left:0;color:var(--green);font-weight:700}
.md-span{display:flex;justify-content:space-between;align-items:center;gap:10px;margin-top:8px}
.md-count{flex:none;padding:3px 10px;border-radius:var(--r-pill);background:var(--navy-100);color:var(--navy-800);font:500 .78rem/1.4 var(--mono)}
.md-count.over{background:var(--amber-50);color:var(--amber-ink)}
.md-uses{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px}
.md-uses li{padding:24px;background:#fff;border:1px solid var(--rule);border-radius:var(--r-md)}
.md-uses .who{display:block;margin:0 0 8px;font:500 .7rem/1.4 var(--mono);letter-spacing:.06em;text-transform:uppercase;color:var(--amber-ink)}
.md-uses b{display:block;color:var(--ink);font-size:1.08rem;letter-spacing:-.015em}
.md-uses p{margin:8px 0 0;color:var(--muted);line-height:1.6}
.md-tbl-wrap{overflow-x:auto;border:1px solid var(--rule);border-radius:var(--r-lg);background:#fff;box-shadow:var(--shadow);margin-bottom:40px}
.md-tbl{width:100%;border-collapse:collapse;font-size:.9rem;font-variant-numeric:tabular-nums;min-width:560px}
.md-tbl th,.md-tbl td{padding:10px 14px;text-align:left;border-bottom:1px solid var(--rule);white-space:nowrap}
.md-tbl thead th{font:500 .68rem/1.3 var(--mono);letter-spacing:.06em;text-transform:uppercase;color:var(--muted);background:var(--paper)}
.md-tbl tbody tr:last-child td{border-bottom:0}
.md-tbl td.heavy{color:#123a63;font-weight:650}.md-tbl td.frost{color:#2d5f9a;font-weight:650}
.md-tbl td.storm{color:#8a2a1d;font-weight:650}
.md-tag.rain,.md-tag.wind{background:#eef1f4;color:#5b6675}.md-tag.heavy{background:#e3eaf3;color:#123a63}
.md-tag.frost{background:#e6eff9;color:#2d5f9a}.md-tag.storm{background:#f6e3df;color:#8a2a1d}
.md-tag{display:inline-block;margin:0 4px 0 0;padding:2px 8px;border-radius:var(--r-pill);font-size:.74rem}
.md-pages{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:18px}
.md-pages a{display:block;text-decoration:none;color:var(--muted);font-size:.8rem;text-align:center}
.md-pages img{display:block;width:100%;height:auto;aspect-ratio:1/1.414;object-fit:cover;object-position:top;
  border:1px solid var(--rule);border-radius:var(--r-sm);background:#fff;box-shadow:var(--shadow);margin-bottom:8px;transition:transform .15s}
.md-pages a:hover img{transform:translateY(-3px)}
.md-others{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:16px}
.md-others div{padding:22px;background:#fff;border:1px solid var(--rule);border-radius:var(--r-md)}
.md-others div.ours{background:var(--navy-900);border-color:var(--navy-900);color:#c9d5e3}
.md-others b{display:block;color:var(--ink);letter-spacing:-.01em}.md-others .ours b{color:#fff}
.md-others .cost{display:block;margin:6px 0 10px;font:500 .78rem/1.4 var(--mono);color:var(--amber-ink)}
.md-others .ours .cost{color:var(--amber)}
.md-others p{margin:0;font-size:.92rem;line-height:1.55;color:var(--muted)}.md-others .ours p{color:#c9d5e3}
@media (max-width:960px){.md-others{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media (max-width:960px){.md-order{grid-template-columns:minmax(0,1fr);grid-template-areas:"intro" "form" "extra";row-gap:28px}
  .md-order .md-inside{margin-top:0}}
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
    # Phones: the address first, then Continue opens the map, the days and the email (docs/mobile-guide.md, step
    # form). A form sent back with an error or a value shows every field at once.
    step = "" if error or v.get("address") or v.get("lat") else " data-step-form"
    return f"""<div class="form-card" id="order"{cfg}{step}><h2>{t("page.form_title")}</h2>{err}
<form method="post" action="{spec.paths[lang]}#order" id="order-form" novalidate>
<label for="address" style="margin-top:0">{t("form.address")}</label>
<div class="ac"><input id="address" name="address" autocomplete="off" value="{g('address')}" role="combobox"
 aria-autocomplete="list" aria-expanded="false" aria-controls="ac-list" placeholder="{t("form.address_ph")}">
<ul id="ac-list" role="listbox" hidden></ul></div>
<p class="fine" id="addr-hint" aria-live="polite"></p>
<button class="btn btn-amber btn-block step-next" type="button">{t("form.continue")}</button>
<div class="step-rest">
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
</div></form></div>{SPAN_SCRIPT}"""


@lru_cache(maxsize=1)
def _samples() -> dict:
    """The public samples' places, periods and figures (scripts/multiday_sample.py)."""
    path = STATIC / "multiday" / "samples.json"
    return json.loads(path.read_text()) if path.exists() else {}


def sample_of(spec, lang: str) -> dict | None:
    """The market's sample in the page's language, or the first language it was printed in."""
    s = _samples().get(spec.market)
    if not s or not s.get("pages"):
        return None
    rl = lang if lang in s["pages"] else next(iter(s["pages"]))
    return s | {"lang": rl, "pdf": asset(f"multiday/{spec.market}-{rl}.pdf"), "n_pages": s["pages"][rl]}


def _chart(spec, lang: str, s: dict) -> str:
    """The sample's period as an inline SVG: rain per day as bars, each day's strongest gust as a dot."""
    f, th = Format(lang, spec.units, "UTC"), thresholds(spec.units)
    days = s["facts"].get("daily") or []
    if not days:
        return ""
    w, h, left, right, top, bottom = 560, 240, 50, 58, 14, 26
    n = len(days)
    step = (w - left - right) / n
    rain_max = max([d[1] or 0 for d in days] + [th.rain_high * 1.2])
    gust_max = max([d[2] or 0 for d in days] + [th.gust_high * 1.1])
    y_r = lambda v: top + (h - top - bottom) * (1 - v / rain_max)  # noqa: E731
    y_g = lambda v: top + (h - top - bottom) * (1 - v / gust_max)  # noqa: E731
    out = [f'<line x1="{left}" y1="{h - bottom}" x2="{w - right}" y2="{h - bottom}" stroke="#d8dee6"/>']
    gy = y_g(th.gust_high)
    out.append(f'<line x1="{left}" y1="{gy:.1f}" x2="{w - right}" y2="{gy:.1f}" stroke="#f2a93b" stroke-dasharray="4 4"/>'
               f'<text class="ax" x="{w - right + 4}" y="{gy + 3:.1f}">{escape(f.speed(th.gust_high))}</text>')
    out.append(f'<text class="ax" x="{left - 4}" y="{top + 8}" text-anchor="end">{escape(f.precip(rain_max))}</text>')
    for i, (day, rain, gust, _lo, _hi) in enumerate(days):
        x = left + i * step
        if rain:
            y = y_r(rain)
            out.append(f'<rect x="{x + step * .18:.1f}" y="{y:.1f}" width="{step * .64:.1f}" '
                       f'height="{h - bottom - y:.1f}" rx="2" fill="{"#123a63" if rain >= th.rain_high else "#7d97b3"}"/>')
        d = date.fromisoformat(day)
        if i == 0 or i == n - 1 or i % 7 == 0:
            out.append(f'<text class="ax" x="{x + step / 2:.1f}" y="{h - 8}" text-anchor="middle">'
                       f'{escape(f.short(d))}</text>')
    pts = [(left + i * step + step / 2, y_g(d[2])) for i, d in enumerate(days) if d[2] is not None]
    if pts:
        out.append('<polyline fill="none" stroke="#f2a93b" stroke-width="1.5" stroke-opacity=".55" points="'
                   + " ".join(f"{x:.1f},{y:.1f}" for x, y in pts) + '"/>')
    for (x, y), d in zip(pts, [d for d in days if d[2] is not None]):
        hot = d[2] >= th.gust_high
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{4.2 if hot else 3}" fill="{"#e0861a" if hot else "#f2a93b"}"'
                   f' stroke="#fff" stroke-width="1.2"><title>{escape(f.short(date.fromisoformat(d[0])))}: '
                   f'{escape(f.speed(d[2]))}</title></circle>')
    t = _t(lang)
    return (f'<div class="md-chart"><svg viewBox="0 0 {w} {h}" preserveAspectRatio="xMidYMid meet" role="img" '
            f'aria-label="{escape(t("sample.legend_rain"), quote=True)}">{"".join(out)}</svg>'
            f'<ul class="md-legend"><li><i></i>{t("sample.legend_rain")}</li>'
            f'<li><i class="g"></i>{t("sample.legend_gust")}</li></ul></div>')


def _sample_rows(spec, lang: str, s: dict, n: int = 7) -> str:
    """A week of the sample's day-by-day table, around its strongest gust, coloured like page 2 of the PDF."""
    t, f, th = _t(lang), Format(lang, spec.units, "UTC"), thresholds(spec.units)
    days = s["facts"].get("daily") or []
    if not days:
        return ""
    peak = max(range(len(days)), key=lambda i: days[i][2] or 0)
    first = max(0, min(peak - n // 2, len(days) - n))
    body = ""
    for day, rain, gust, lo, hi in days[first:first + n]:
        d = date.fromisoformat(day)
        keys = []
        rc = gc = lc = ""
        if rain is not None and rain >= th.rain_high:
            keys.append("heavy")
            rc = "heavy"
        elif rain is not None and rain >= th.rain_low:
            keys.append("rain")
            rc = "rain"
        if lo is not None and lo < th.frost:
            keys.append("frost")
            lc = "frost"
        if gust is not None and gust >= th.gust_high:
            keys.append("storm")
            gc = "storm"
        elif gust is not None and gust >= th.gust_low:
            keys.append("wind")
            gc = "wind"
        tags = "".join(f'<span class="md-tag {k}">{escape(t(f"mark.{k}"))}</span>' for k in keys)
        body += (f'<tr><td>{f.weekday(d)} {f.short(d)}</td><td class="{lc}">{f.temp(lo)}</td><td>{f.temp(hi)}</td>'
                 f'<td class="{rc}">{f.precip(rain)}</td><td class="{gc}">{f.speed(gust)}</td><td>{tags}</td></tr>')
    head = "".join(f'<th scope="col">{t(k)}</th>' for k in ("daily.col.date", "daily.col.low", "daily.col.high",
                                                             "daily.col.precip", "daily.col.gust", "daily.col.marks"))
    return (f'<div class="md-tbl-wrap"><table class="md-tbl"><thead><tr>{head}</tr></thead><tbody>{body}</tbody>'
            f'</table></div>')


def _sample_card(spec, lang: str, s: dict) -> str:
    t, f, th = _t(lang), Format(lang, spec.units, "UTC"), thresholds(spec.units)
    fx = s["facts"]
    start, end = date.fromisoformat(s["start"]), date.fromisoformat(s["end"])
    facts = []
    if "rain_days" in fx:
        facts.append((t("fact.rain_days", x=f.precip(th.rain_low)), str(fx["rain_days"]),
                      "/ " + t("days", n=fx["days"])))
        facts.append((t("fact.rain_total"), f.precip(fx["rain_total_mm"]), fx.get("rain_station", "")))
    if "gust_ms" in fx:
        facts.append((t("fact.gust"), f.speed(fx["gust_ms"]),
                      t("fact.gust_sub", day=f.short(date.fromisoformat(fx["gust_day"])), station=fx["gust_station"])))
        facts.append((t("fact.wind_days", x=f.speed(th.gust_low)), str(fx["wind_days"]),
                      "/ " + t("days", n=fx["days"])))
    dl = "".join(f"<div><dt>{escape(k)}</dt><dd><b>{escape(v)}</b>{escape(sub)}</dd></div>" for k, v, sub in facts)
    story = spec.story.get(lang, "")
    return f"""<div class="rp rp-auto" aria-label="{escape(t("sample.k", n=fx["days"]), quote=True)}">
<div class="rp-head">{mark_svg(26)}<div><span class="k">{escape(t("sample.k", n=fx["days"]))}</span>
<b>{escape(s["address"])}</b><span>{escape(f.period(start, end))}</span></div></div>
{f'<p class="md-story">{escape(story)}</p>' if story else ""}
{_chart(spec, lang, s)}<dl class="facts">{dl}</dl>
<div class="rp-foot"><span>{escape(spec.source_names)}</span><a href="{s["pdf"]}" target="_blank" rel="noopener">
{escape(t("sample.open", n=s["n_pages"]))} →</a></div></div>"""


def landing(spec, lang: str, price: str, single_price: str, form_html: str) -> str:
    t = _t(lang)
    price, single_price = price.replace(" ", "\u00a0"), single_price.replace(" ", "\u00a0")   # never "€" alone on a line
    s = sample_of(spec, lang)
    sample_link = (f'<a class="btn btn-ghost-dark" href="{s["pdf"]}" target="_blank" rel="noopener">'
                   f'{t("hero.sample")}</a>') if s else ""
    points = "".join(f"<li>{escape(p)}</li>" for p in t("page.points", price=price).split("|"))
    visual = _sample_card(spec, lang, s) if s else ""
    hero = f"""<section class="hero md-hero"><div class="wrap hero-main"><div>
<p class="eyebrow">{t("page.eyebrow")}</p><h1>{t("page.h1")}</h1>
<p class="lede">{escape(t("page.lede", price=price))}</p>
<div class="cta-row"><a class="btn btn-amber" href="#order">{t("hero.cta")}</a>{sample_link}</div>
<ul class="assure">{points}</ul></div>
<div>{visual}</div></div>
<div class="hero-strip"><div class="wrap"><span>{t("hero.strip")}</span><b>{escape(spec.source_names)}</b></div></div>
</section>"""

    steps = "".join(f"<li>{escape(x)}</li>" for x in t("order.steps", price=price).split("|"))
    inside_items = t("page.inside").split("|")
    if spec.warnings:
        inside_items.insert(-1, t("page.inside_warnings"))
    inside = "".join(f"<li>{escape(x)}</li>" for x in inside_items)
    single = spec.single.get(lang, "")
    compare = escape(t("page.compare", single=single_price)).replace(
        escape(single_price), f'<a href="{single}"><b>{escape(single_price)}</b></a>' if single else escape(single_price))
    order = f"""<section class="rs" id="order-section"><div class="wrap md-order"><div class="intro">
<div class="section-head" style="margin-bottom:0"><h2>{t("order.title")}</h2>
<p>{escape(t("order.lede", price=price))}</p></div>
<ol class="md-steps">{steps}</ol></div>
{form_html}
<div class="extra"><ul class="md-inside">{inside}</ul>
<p class="fine" style="margin-top:22px">{compare}</p></div></div></section>"""

    uses = "".join(f'<li><span class="who">{escape(who)}</span><b>{escape(a)}</b><p>{escape(b)}</p></li>'
                   for a, who, b in spec.uses.get(lang, ()))
    uses_html = (f"""<section class="rs alt"><div class="wrap"><div class="section-head"><h2>{t("uses.title")}</h2>
<p>{t("uses.lede")}</p></div><ul class="md-uses">{uses}</ul></div></section>""" if uses else "")

    pages_html = ""
    if s:
        f = Format(lang, spec.units, "UTC")
        start, end = date.fromisoformat(s["start"]), date.fromisoformat(s["end"])
        thumbs = "".join(
            f'<a href="{s["pdf"]}#page={i}" target="_blank" rel="noopener"><img loading="lazy" width="220" height="311" '
            f'src="{asset(f"multiday/{spec.market}-{s["lang"]}-p{i}.webp")}" alt="{t("pages.page", n=i)}">'
            f'{t("pages.page", n=i)}</a>' for i in range(1, s["n_pages"] + 1))
        lede = t("pages.lede", story=spec.story.get(lang, s["address"]), period=f.period(start, end))
        pages_html = f"""<section class="rs"><div class="wrap"><div class="section-head"><h2>{t("pages.title")}</h2>
<p>{escape(lede)}</p></div>{_sample_rows(spec, lang, s)}<div class="md-pages">{thumbs}</div></div></section>"""

    others = "".join(f'<div><b>{escape(a)}</b><span class="cost">{escape(c)}</span><p>{escape(b)}</p></div>'
                     for a, c, b in spec.others.get(lang, ()))
    others_html = ""
    if others:
        others += (f'<div class="ours"><b>{t("others.ours")}</b><span class="cost">'
                   f'{escape(t("others.ours_cost", price=price))}</span><p>{escape(t("others.ours_text"))}</p></div>')
        others_html = f"""<section class="rs alt"><div class="wrap"><div class="section-head"><h2>{t("others.title")}</h2>
</div><div class="md-others">{others}</div></div></section>"""

    faq = "".join(f"<details><summary>{escape(q)}</summary><p>{escape(a)}</p></details>"
                  for q, a in _pairs(t("page.faq", price=price, min_year=spec.min_date.year)))
    faq_html = f"""<section class="rs"><div class="wrap"><div class="section-head center"><h2>{t("page.faq_title")}</h2></div>
<div class="faq">{faq}</div></div></section>"""
    return STYLE + hero + order + uses_html + pages_html + others_html + faq_html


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

