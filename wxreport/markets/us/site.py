"""The US pages: home, order form, report and guide indexes, and the header, menu and footer of the US site."""
import json
from datetime import date, timedelta
from html import escape

from ... import BRAND, DOMAIN, SUPPORT_EMAIL
from ...brand import mark_svg
from . import MULTIDAY_PATH
from .geocode import _pretty
from ...multiday import menu_words
from .report import MIN_DATE
from .report_pages import CARDS as REPORT_CARDS, MENU as REPORT_MENU, SPECS as REPORT_SPECS, credits
from .reporttypes import TYPES, get as report_type
from ...assets import STATIC, asset
from ... import site
from ...site import LOGO, NAV_SCRIPT, PIN_ICON, _dropdown, region_menu, region_switch

SAMPLE_PAGE1 = json.loads((STATIC / "site-map.json").read_text())   # built from the sample report's page 1

PRICE = "$9.99"

SAMPLE = {
    "place": "Omaha, NE",
    "date": "April 26, 2024",
    "pages": 53,
    "pdf": "/static/sample-report.pdf",
    "id": "WE-2024-04-26-C02A5DE5F85F",
}

WIND_CHART = (STATIC / "wind-chart.svg").read_text()

WARNING_VIS = """<svg viewBox="0 0 300 150" role="img" aria-label="A property inside a warning area">
<rect width="300" height="150" fill="#f3f6f9"/>
<path d="M28 118 52 26 196 14 238 92 150 136z" fill="rgba(242,169,59,.14)" stroke="#d68f1f" stroke-width="2"
 stroke-dasharray="7 5" stroke-linejoin="round"/>
<path d="M182 140 210 58 292 70 296 140z" fill="rgba(61,127,194,.07)" stroke="#9db4cc" stroke-width="1.5" stroke-dasharray="5 5"/>
<circle cx="132" cy="76" r="17" fill="rgba(242,169,59,.25)"/>
<circle cx="132" cy="76" r="8" fill="#f2a93b" stroke="#0b1a2e" stroke-width="3"/>
<text x="146" y="100" font-family="Geist,sans-serif" font-size="12" font-weight="600" fill="#14202e">The property</text>
<text x="66" y="44" font-family="Geist Mono,monospace" font-size="10" fill="#8a5a0b">TORNADO WARNING AREA</text>
</svg>"""


# The site's pages, in the header and the phone menu alike. Only pages: the landing page's own sections are reached
# by scrolling it, not from the navigation.
MULTIDAY = (*menu_words("en"),)
REPORT_LINKS = "".join(f'<a href="{t.path}">{t.name}</a>' for t in TYPES.values()) + \
    f'<a href="{MULTIDAY_PATH}">{MULTIDAY[0]}</a>'

RESOURCE_LINKS = ('<a href="/guides">Guides</a><a href="/methodology">How it\'s built</a>'
                  '<a href="/static/sample-report.pdf">Sample report</a>')

REPORT_PANEL = "".join(f'<a href="{path}"><b>{name}</b><small>{text}</small></a>' for name, path, text in
                       [(TYPES["property"].name, "/", "For a home or building, our standard report"), *REPORT_MENU,
                        (MULTIDAY[0], MULTIDAY_PATH, MULTIDAY[1])])

DESKTOP_NAV = (_dropdown("Reports", REPORT_PANEL + '<a class="ndrop-all" href="/reports">All reports</a>') +
               '<a class="hide-sm" href="/storm-reports">Storm Reports</a><a class="hide-sm" href="/warnings">Warnings</a>' +
               _dropdown("Resources", RESOURCE_LINKS))


# Phones: the header links don't fit, so they live in a menu. <details> opens and closes without JavaScript.
MOBILE_MENU = ("""<details class="mnav"><summary aria-label="Menu"><span></span><span></span><span></span></summary>
<div class="mnav-panel">""" + region_menu("us") + """<p class="mnav-h">Reports</p>""" + REPORT_LINKS + """<p class="mnav-h">More</p>
<a href="/storm-reports">Storm Reports</a><a href="/warnings">Weather warnings</a>""" + RESOURCE_LINKS + """</div></details>
""" + NAV_SCRIPT)

FOOTER = f"""<footer><div class="wrap"><div><a class="brand" href="/" style="margin-bottom:14px">{LOGO}<span>{BRAND}</span></a>
<p>Not affiliated with NOAA, the National Weather Service or any government agency. Reports compile public records;
they are not certified records or expert opinions.</p></div>
<div><p class="links"><a href="/#sample">Sample report</a><a href="/methodology">How it's built</a>
<a href="/certified-weather-records">Certified records</a><a href="/storm-reports">Storm Reports</a>
<a href="/guides">Guides</a><a href="/#faq">FAQ</a>
<a href="/order">Order</a></p>
<p class="links"><a href="/terms">Terms</a><a href="/privacy">Privacy</a><a href="/refunds">Refunds</a><a href="/imprint">Imprint</a>
<a href="/fr" hreflang="fr" lang="fr">France (français)</a></p>
<p>Support: <a href="mailto:{SUPPORT_EMAIL}">{SUPPORT_EMAIL}</a></p>
<p>{DOMAIN} · Payments processed by Creem, our merchant of record</p></div></div></footer>"""


def order_form(v: dict, error: str = "", ask_coords: bool = False, title: str = "") -> str:
    g = lambda k: escape(str(v.get(k) or ""), quote=True)  # noqa: E731
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    show_coords = ask_coords or bool(v.get("lat"))
    err = f'<p class="err" role="alert">{escape(error)}</p>' if error else ""
    head = f"<h3>{escape(title)}</h3>" if title else ""
    kind = report_type(v.get("type"))
    time_field = (f'<label>{kind.time_label}<input type="time" name="event_time" required '
                  f'value="{g("event_time")}"></label></div><div class="fld-time">' if kind.time_label else "")
    return f"""<div class="form-card" id="order">{head}{err}
<form method="post" action="/order" id="order-form" novalidate>
<input type="hidden" name="type" value="{kind.slug}">
<label for="address" style="margin-top:0">{kind.place_label}</label>
<div class="ac"><input id="address" name="address" autocomplete="off" value="{g('address')}" role="combobox"
 aria-autocomplete="list" aria-expanded="false" aria-controls="ac-list" placeholder="Start typing an address">
<ul id="ac-list" role="listbox" hidden></ul></div>
<p class="fine" id="addr-hint" aria-live="polite"></p>
<div id="map-wrap" hidden><div class="locate"><span class="fine" style="margin:0">Or click the map. The address and
the pin stay in sync.</span><span class="pinned" id="pinned">{PIN_ICON}<span>Pinned</span></span></div>
<div id="map"></div><p class="fine" id="map-note" aria-live="polite">Type the address above or click the property on
the map.</p></div>
<div id="coords" class="row2" {"" if show_coords else "hidden"}><label>Latitude<input name="lat" id="lat" inputmode="decimal"
 value="{g('lat')}" placeholder="39.16955"></label><label>Longitude<input name="lon" id="lon" inputmode="decimal"
 value="{g('lon')}" placeholder="-86.53493"></label></div>
<div class="row2"><label>{kind.date_label}<input type="date" name="loss_date" required min="{MIN_DATE.isoformat()}"
max="{yesterday}" value="{g('loss_date')}"></label>{time_field}
<label>Email for delivery<input type="email" name="email" required autocomplete="email" value="{g('email')}"
placeholder="you@company.com"></label></div>
<button class="btn btn-amber btn-block" type="submit">Continue</button>
<p class="fine">Any US address, dates of loss from {MIN_DATE.year} to yesterday. Next you'll see the exact location
before paying {PRICE}.</p>
</form></div>"""


def landing() -> str:
    from ... import check   # check imports this module (asset)
    from . import check as us_check
    s = SAMPLE
    facts = "".join(f'<div><dt>{escape(f["label"])}</dt><dd><b>{escape(f["value"])}</b>{escape(f["detail"])}</dd></div>'
                    for f in SAMPLE_PAGE1["facts"])
    hero = f"""<section class="hero"><div class="wrap hero-main">
<div><p class="eyebrow">Weather reports · any US address</p>
<h1>What the weather did at the loss site.</h1>
<p class="lede">Check for free whether hail, damaging wind or a tornado was reported or measured near your address
on the date of loss. For your claim, the full report with the measured gusts, storm reports, warnings, radar hail and
lightning, each with its distance from the property, is {PRICE}.</p>
<div class="hero-check">{us_check.us_hero()}</div>
<ul class="assure"><li>Any US address</li><li>Free check in seconds</li><li>Report delivered in about a minute</li></ul></div>
<div class="rp">
<div class="rp-head">{mark_svg(24)}<div><div class="k">Sample report · page 1</div>
<b>{escape(_pretty(SAMPLE_PAGE1["address"]))}</b><span>Date of loss: {SAMPLE_PAGE1["date"]}</span></div></div>
<div id="hero-map" data-src="{asset("site-map.json")}" role="img" aria-label="Map of weather records around the property"></div>
<ul class="mc-legend"><li><i class="lg lg-site"></i>Property</li><li><i class="lg lg-station"></i>Station</li>
<li><i class="lg lg-warn"></i>Warning area</li><li><i class="lg lg-path"></i>Tornado path</li>
<li><i class="lg lg-hail"></i>Radar hail</li><li><i class="lg lg-report"></i>Hail report</li></ul>
<dl class="facts">{facts}</dl>
<div class="rp-foot"><span>Real records, real report</span><a href="{s['pdf']}" target="_blank" rel="noopener">Open the
full sample →</a></div>
</div></div>
<div class="hero-strip"><div class="wrap"><span>Built on public records from</span><b>NOAA</b><b>National Weather
Service</b><b>NEXRAD radar</b><b>US Census Bureau</b></div></div>
</section>
"""

    questions = f"""<section id="report"><div class="wrap">
<div class="section-head"><p class="eyebrow">What you get</p><h2>Answers to the three questions every weather claim asks.</h2></div>
<div class="grid3" data-tabs>
<article class="q" data-tab="Wind"><div class="vis">{WIND_CHART}<div class="vis-cap">AIRPORT STATION KOMA · 4.2 MI FROM THE PROPERTY</div></div>
<h3>How strong was the wind?</h3><p>Gusts, sustained wind, rain and temperature measured at the nearest weather
stations through the day. Each reading names its station and how far away it is.</p></article>
<article class="q" data-tab="Warnings"><div class="vis">{WARNING_VIS}<span class="inside">✓ Inside the warning area</span></div>
<h3>Was the property under a warning?</h3><p>Every National Weather Service watch and warning for that day,
with the property's location checked against each warning's official area.</p></article>
<article class="q" data-tab="Nearby"><div class="vis"><div class="rows">
<div class="rowi"><span><b>1.75 in hail</b> · ground report</span><span class="chip">2.7 mi NE</span></div>
<div class="rowi"><span><b>EF1 tornado</b> · path</span><span class="chip">2.1 mi E</span></div>
<div class="rowi"><span><b>61 mph gust</b> · airport</span><span class="chip">4.2 mi NNE</span></div>
<div class="rowi"><span><b>2.5 in hail</b> · radar</span><span class="chip">2.6 mi NW</span></div></div></div>
<h3>What was reported nearby?</h3><p>Storm reports, NOAA's reviewed Storm Events records and radar hail detections,
sorted by distance and direction from the property.</p></article>
</div>
<div class="also"><span>Also in every report:</span><span class="t">Lightning counts</span><span class="t">Full warning
text</span><span class="t">Raw station reports</span><span class="t">Local times with time zone</span><span class="t">Source
hashes for verification</span></div>
</div></section>"""

    rows = [
        ("Price", "Free", f"<b>{PRICE}</b> per report", "Hourly or project fees"),
        ("Turnaround", "Instant", "About a minute", "Days to weeks"),
        ("Readings tied to a named station", "Rarely", "yes", "yes"),
        ("Distance and direction to every record", "no", "yes", "yes"),
        ("Property checked against warning areas", "no", "yes", "yes"),
        ("Storm reports, Storm Events and radar hail", "Partly", "yes", "yes"),
        ("Expert analysis or testimony", "no", "no", "yes"),
    ]

    def cell(v):
        return {"yes": '<span class="yes">Yes</span>', "no": '<span class="no">No</span>'}.get(v, f"<span>{v}</span>")

    body = "".join(f"<tr><td>{a}</td><td data-label='Free sites'>{cell(b)}</td>"
                   f"<td class='us' data-label='{BRAND}'>{cell(c)}</td><td data-label='Expert'>{cell(d)}</td></tr>"
                   for a, b, c, d in rows)
    # Mobile: one card per solution, features listed inside it (the table is hidden at <=700px).
    def card(idx, title, us=False):
        items = "".join(f"<li><span class='k'>{r[0]}</span><span class='v'>{cell(r[idx])}</span></li>" for r in rows)
        return f"<article class='cmp-card{' us' if us else ''}'><h3>{title}</h3><ul>{items}</ul></article>"

    cards = (card(1, "Free weather sites") + card(2, BRAND, us=True) + card(3, "Forensic meteorologist"))
    compare = f"""<section id="compare"><div class="wrap">
<div class="section-head"><p class="eyebrow">Compare</p><h2>Between a free weather site and an expert.</h2>
<p class="lede">Detailed enough for a claim file, priced for every claim. If you later need an expert, the report
gives them every source to start from.</p></div>
<div><table class="compare"><thead><tr><th></th><th>Free weather sites</th><th class="us">{BRAND}</th>
<th>Forensic meteorologist</th></tr></thead><tbody>{body}</tbody></table>
<div class="cmp-cards">{cards}</div></div>
</div></section>"""

    pages = [("1", "Map & key facts"), ("3", "Station measurements"), ("6", "Warnings & storm reports"),
             ("12", "Storm Events"), ("16", "Hail & lightning")]
    thumbs = "".join(f'<a href="{s["pdf"]}#page={p}" target="_blank" rel="noopener"><div class="thumb">'
                     f'<img loading="lazy" src="/static/sample-p{p}.webp" alt="Sample report page {p}: {t}" '
                     f'width="935" height="1210"></div><span>{t}</span>Page {p}</a>' for p, t in pages)
    sample = f"""<section class="alt" id="sample"><div class="wrap">
<div class="section-head"><p class="eyebrow">Sample report</p><h2>Read a real report before you buy.</h2>
<p class="lede">The full {s['pages']}-page report for {s['place']} on {s['date']}, unedited.</p></div>
<div class="gallery">{thumbs}</div>
<div class="actions-row"><a class="btn btn-navy" href="{s['pdf']}" target="_blank" rel="noopener">Open the sample PDF</a></div>
</div></section>"""

    how = """<section id="how"><div class="wrap">
<div class="section-head"><p class="eyebrow">How it works</p><h2>Ordered in a minute, delivered in another.</h2></div>
<ol class="steps">
<li><div><b>Enter the address and date</b><span>Pick the address from the suggestions, or place a pin on the map
for rural or new properties.</span></div></li>
<li><div><b>Confirm the location and pay</b><span>You see the exact spot on a map before paying. Secure checkout
by Creem.</span></div></li>
<li><div><b>Download the PDF</b><span>Built from the government archives while you wait, with a copy sent to your
email.</span></div></li></ol></div></section>"""

    faq_items = [
        ("Is this a certified weather report?",
         "No. It compiles public records from NOAA, the National Weather Service and the US Census Bureau and shows "
         "where each one came from. It is not a certified government record or an expert opinion. "
         '<a href="/certified-weather-records">When you need a certified record</a>.'),
        ("How close is the weather data to the property?",
         "That depends on where the nearest stations are. The report names every station and gives its distance and "
         "direction, so you can judge how representative it is."),
        ("Which dates can I order?",
         f"Any completed day from {MIN_DATE.year} to yesterday. NOAA publishes its Storm Events database a few months "
         "after each month ends; for recent dates the report says so, and includes everything else."),
        ("What if I'm not sure of the date?",
         'Look up your city in <a href="/storm-reports?period=all">Storm Reports</a> to see its storm days, or read '
         '<a href="/guides/date-of-loss-weather">how to check your date of loss</a>.'),
        ("What if the address isn't found?",
         "Place a pin on the map instead. The report notes that the location was set by pin."),
        ("What if the report can't be built?",
         'We\'re notified automatically and will deliver the report or refund you. See the <a href="/refunds">refund '
         "policy</a>."),
        ("Who processes the payment?",
         "Creem (creem.io), our reseller and merchant of record. It takes the payment, calculates any sales tax and "
         f'emails your receipt. Questions about an order: <a href="mailto:{SUPPORT_EMAIL}">{SUPPORT_EMAIL}</a>.'),
    ]
    faq = "".join(f"<details><summary>{escape(q)}</summary><p>{a}</p></details>" for q, a in faq_items)  # trusted HTML
    faq_html = f"""<section class="alt" id="faq"><div class="wrap">
<div class="section-head center"><p class="eyebrow">FAQ</p><h2>Common questions.</h2></div>
<div class="faq">{faq}</div></div></section>"""

    cta = f"""<section class="cta cta-check"><div class="wrap"><h2>Was there a storm at your address?</h2>
<p>Check for free. The full report is {PRICE}, for any US address.</p>
{check.form(us_check.US_PATH, us_check.US_WORDS, "/api", variant="plain")}</div></section>"""
    reports = f"""<section class="alt" id="reports"><div class="wrap">
<div class="section-head"><p class="eyebrow">Not a property?</p><h2>A report for your situation.</h2>
<p class="lede">Short reports that answer one question, from the same public records.</p></div>
<div class="rt-grid">{REPORT_CARDS}</div>{credits()}
<p class="rt-more"><a href="/reports">Compare all reports →</a></p></div></section>"""
    return hero + questions + reports + compare + sample + how + faq_html + cta


def order_page(form: str, kind: str | None = None) -> str:
    rt = report_type(kind)
    plain = rt.slug == "property"
    lede = ("Enter the property address or place a pin on the map, then the date of loss." if plain else
            f"{rt.name} report. Enter the address or place a pin on the map, then the date.")
    items = (["Station measurements", "Warning-area check", "Storm reports and hail", "PDF in about a minute"] if plain
             else ["Chart and key facts", "Warnings for the location", "Sources and limits", "PDF in about a minute"])
    includes = "".join(f"<li>{x}</li>" for x in items)
    return f"""<div class="page page-form order-wrap"><ol class="stepper"><li class="on">1 · Location and date</li>
<li>2 · Confirm and pay</li><li>3 · Download</li></ol>
<h1>{"Where and when was the loss?" if plain else "Where and when did it happen?"}</h1>
<p class="lede">{lede}</p>
{form}
<ul class="includes">{includes}</ul></div>"""


def article(page, related: list, extra: str = "") -> str:
    """A content page: breadcrumbs, heading, body, `extra` (HTML), then links to the other guides."""
    crumbs = '<a href="/">Home</a> / '
    if page.guide:
        crumbs += '<a href="/guides">Guides</a> / '
    if page.parent:
        crumbs += f'<a href="{page.parent[1]}">{escape(page.parent[0])}</a> / '
    more = ""
    if related:
        items = "".join(f'<li><a href="{r.path}"><b>{escape(r.h1)}</b><span>{escape(r.description)}</span></a></li>'
                        for r in related)
        more = f'<div class="more"><h2>Related</h2><ul class="glist">{items}</ul></div>'
    return f"""<article class="page page-text article"><nav class="crumbs" aria-label="Breadcrumb">{crumbs}{escape(page.h1)}</nav>
<p class="eyebrow">{escape(page.eyebrow)}</p><h1>{escape(page.h1)}</h1>
<p class="updated">Updated {page.updated:%B} {page.updated.day}, {page.updated.year}</p>{page.body}{extra}{more}</article>"""


def reports_index() -> str:
    from ... import check
    from . import check as us_check
    rows = [("Property damage", "/", "Address and date", "The day, in local time", "Every record: stations, warnings, storm reports, hail, lightning, map, raw text")]
    rows += [(TYPES[s.slug].name, TYPES[s.slug].path, "Location, date and time" if TYPES[s.slug].time_label else
              "Location and date", s.covers, s.leads) for s in REPORT_SPECS]
    table = "".join(f'<tr><th scope="row"><a href="{p}">{n}</a></th><td>{a}</td><td>{c}</td><td>{x}</td></tr>'
                    for n, p, a, c, x in rows)
    return f"""<div class="rx"><div class="wrap"><nav class="crumbs" aria-label="Breadcrumb"><a href="/">Home</a> / Reports</nav>
<p class="eyebrow">Reports</p><h1>A report for your situation</h1>
<p class="lede">Every report is built from public NOAA and NWS records. The standard report holds everything for an
address and date. The others are short and answer one question. {PRICE} for one PDF.</p></div></div>
<section class="rs"><div class="wrap"><div class="rx-main"><div><p class="eyebrow">Our standard report</p><h2>Property damage</h2>
<p class="lede">Hail, wind, warnings and lightning for one address and date of loss, each with its distance from the
property. {SAMPLE["pages"]} pages in the sample.</p>
<div class="cta-row"><a class="btn btn-amber" href="{us_check.US_PATH}">Check an address for free</a>
<a class="btn btn-ghost" href="/order">Order the report — {PRICE}</a></div></div>
<a href="{SAMPLE["pdf"]}" target="_blank" rel="noopener"><img src="/static/sample-p1.webp" width="935" height="1210"
alt="Page 1 of the sample property report"></a></div>
<div class="section-head" style="margin:64px 0 28px"><p class="eyebrow">For specific cases</p>
<h2>Four reports built around a question.</h2></div>
<div class="rt-grid">{REPORT_CARDS}</div>{credits()}</div></section>
<section class="rs alt"><div class="wrap"><div class="section-head"><p class="eyebrow">Compare</p><h2>What each report asks for and covers.</h2></div>
<table class="rs-tbl"><thead><tr><th scope="col">Report</th><th scope="col">You enter</th><th scope="col">Period covered</th>
<th scope="col">What's in it</th></tr></thead><tbody>{table}</tbody></table></div></section>
<section class="cta cta-check"><div class="wrap"><h2>Not sure which one you need?</h2><p>Check your address for free first.
The standard report covers the whole day at any US address.</p>
{check.form(us_check.US_PATH, us_check.US_WORDS, "/api", variant="plain")}</div></section>"""


def guides_index(pages: list) -> str:
    items = "".join(f'<li><a href="{p.path}"><b>{escape(p.h1)}</b><span>{escape(p.description)}</span></a></li>'
                    for p in pages)
    return f"""<div class="page page-text article"><nav class="crumbs" aria-label="Breadcrumb"><a href="/">Home</a> / Guides</nav>
<p class="eyebrow">Guides</p><h1>Weather records for insurance claims</h1>
<p class="lede">Plain-language guides to finding and reading public weather records for a property and a date of
loss. Looking for a specific storm? <a href="/storm-reports">Storm Reports</a> list storm days by city.</p>
<ul class="glist">{items}</ul></div>"""


DESCRIPTION = ("Historical weather report for one US address and date of loss: measured wind and rain from named "
               "stations, NWS warnings, storm reports, hail and lightning, each with its distance from the property. "
               f"{PRICE} PDF.")
NAV = f'{DESKTOP_NAV}<a class="btn btn-amber" href="/order">Order · {PRICE}</a>{region_switch("us")}\n{MOBILE_MENU}'


def layout(title: str, body: str, refresh: int | None = None, description: str = "", **kw) -> str:
    """A US page in the shared shell: the US header, footer and default description."""
    return site.layout(title, body, refresh, description=description or DESCRIPTION, nav=kw.pop("nav", NAV),
                       footer=kw.pop("footer", FOOTER), **kw)
