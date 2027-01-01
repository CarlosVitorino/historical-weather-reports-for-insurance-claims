"""The free check: one address and one date in, a short answer out, and the paid report offered after it.

The check reads the weather the nearest stations measured that day, on demand, from the same public files the report
reads (NOAA GHCNh in the US: checkdata.py; Météo-France's hourly files in France: fr/checkdata.py), plus the storm
reports the storm pages already keep (storms.db). The first check around a place and date downloads those files, so
the page shows a progress state meanwhile. It deliberately shows the headline (how much, how strong, how far) and
keeps for the report what makes it a document: times, every station or report with its distance and direction,
the hour-by-hour log, warnings, radar hail, lightning and the PDF itself.

This module holds the look shared by both markets (the form, the result page) and the US numbers.
wxreport/markets/fr/check.py holds the French numbers and words.
"""
import re
from dataclasses import dataclass, field
from datetime import date, datetime
from html import escape
from urllib.parse import urlencode
from zoneinfo import ZoneInfo

from . import BRAND as BRAND_NAME, brand
from .assets import asset


# -- the form ----------------------------------------------------------------------------------------------------------
@dataclass(frozen=True)
class Words:
    """Every fixed text of the form and the result page, in one language."""
    address: str
    address_ph: str
    date: str
    button: str
    free_note: str
    sample: str
    sample_href: str
    order_direct: str
    locale: str = "en-US"       # the order of a typed date and the calendar's names (static/check.js)


def form(action: str, w: Words, api: str, *, day: date | None = None, kind: str = "", address: str = "",
         variant: str = "hero", max_day: date | None = None, min_day: date | None = None,
         address_label: str = "", address_ph: str = "", order_href: str = "", today_ok: bool = False) -> str:
    """The check form. today_ok: the market answers a day still going on (max_day is then today) by email. variant: hero (dark background, sample link under it), box (inside a page), plain (no
    links under it). The address field gets suggestions from `api`/suggest (static/check.js)."""
    day_v = day.isoformat() if day else ""
    lim = (f' max="{max_day.isoformat()}"' if max_day else "") + (f' min="{min_day.isoformat()}"' if min_day else "")
    kind_f = f'<input type="hidden" name="type" value="{escape(kind, quote=True)}">' if kind else ""
    out = (f'<div class="qcw"><form class="qc qc-{variant}" method="get" action="{action}" data-api="{api}" data-locale="{w.locale}" '
           f'novalidate{" data-today-ok" if today_ok else ""}>'
           f'<label class="qc-addr">{escape(address_label or w.address)}<span class="ac">'
           f'<input name="address" autocomplete="off" required value="{escape(address, quote=True)}" '
           f'placeholder="{escape(address_ph or w.address_ph, quote=True)}" role="combobox" aria-autocomplete="list" '
           f'aria-expanded="false"><ul class="qc-list" role="listbox" hidden></ul></span></label>'
           f'<label class="qc-date">{escape(w.date)}<input type="date" name="date" required value="{day_v}"{lim}></label>'
           f'<input type="hidden" name="lat"><input type="hidden" name="lon">{kind_f}'
           f'<button class="btn btn-amber" type="submit">{escape(w.button)}</button></form></div>'
           f'<script defer src="{asset("check.js")}"></script>')
    if variant == "hero":
        direct = (f'<a class="qc-direct" href="{order_href}">{escape(w.order_direct)}</a>' if order_href else "")
        out += (f'<div class="qc-under"><span>{escape(w.free_note)}</span>'
                f'<a href="{w.sample_href}">{escape(w.sample)}</a>{direct}</div>')
    return out


def box(title: str, text: str, form_html: str, sticky: str = "", sticky_button: str = "") -> str:
    """The check inside a page (storm pages, guides, end of page): a title, one line, the form. sticky: the label of
    the bar that stays at the bottom of a phone screen once the box has scrolled away."""
    bar = (f'<div class="qc-sticky" hidden><span>{escape(sticky)}</span>'
           f'<a class="btn btn-amber" href="#qc-box">{escape(sticky_button)}</a></div>' if sticky else "")
    ident = ' id="qc-box"' if sticky else ""
    return f'<aside class="qcbox"{ident}><b>{escape(title)}</b><p>{escape(text)}</p>{form_html}</aside>{bar}'


# -- the result page -----------------------------------------------------------------------------------------------
@dataclass
class Result:
    """What the result page shows. The free answer is a verdict: the title says what happened (a threshold such as
    "above 100 km/h" is fine) and the text adds context, but neither carries a measured value, a station name or a
    distance: those are what goes into a claim, so they stay in the paid report. The tiles, the strongest item and
    the neighbouring days are passed whole, and result_page draws them locked (labels only, values blurred), so every
    market, present or future, gets the same rule without having to remember it."""
    level: str                      # storm | wind | calm | none (no data for that date)
    title: str                      # the verdict, one sentence, without measured values
    text: str                       # context without measured values ("" → Page.locked_note); level none: why
    tiles: list[tuple[str, str, str]] = field(default_factory=list)
    days: list[tuple[str, str, str, bool]] = field(default_factory=list)   # (label, value, href, current)
    first_row: tuple[str, str, str] | None = None   # (headline, where, meta) of the strongest item, time withheld
    more_rows: int = 0              # how many more items the report lists
    kind: str = ""                  # the claim type the answer points to (the order form's type), if any
    # What a yes means for a claim, one or two sentences (which cover usually pays, a deadline if one applies). Only
    # where the data says yes; it never promises a payout: we know the weather, not the damage or the policy.
    claim: str = ""
    pending: bool = False           # level none because the day is not wholly published yet


@dataclass(frozen=True)
class Page:
    """Texts around a result, in one language."""
    eyebrow: str
    scope: str                      # "Thursday, November 2, 2023 · stations within 25 km"
    list_title: str
    list_sub: str
    buy_kicker: str
    buy_title: str
    buy_points: list[str]
    buy_button: str
    buy_fine: str
    sample: str
    sample_href: str
    again: str                      # "Check another address or date"
    days_label: str
    # The free answer drawn as the first page of the report (a preview: the free figures, the rest blurred).
    doc_title: str = "Weather report for the address"
    doc_tag: str = "Preview"
    doc_labels: tuple[str, str, str] = ("Address", "Date", "Sources")
    doc_more: str = "+ {n} more in the full report, with the time of each"
    doc_aria: str = "Preview of your report"
    bar_title: str = "Your PDF report"   # the bar at the bottom of a phone screen while the report button is out of view
    bar_button: str = "Get it"
    locked: str = "In the report"   # under each tile, in place of the station and distance
    locked_note: str = "The measured values, the stations and their distance from the address are in the report."
    day_check: str = "Check this day"   # a neighbouring day's link, in place of its figures
    # The claim card under a yes verdict (Result.claim): a question, the claim line, three steps, the report button.
    claim_title: str = "Damage at your home that day?"
    claim_steps: tuple[str, str, str] = ("Take photos of the damage", "Report it to your insurer",
                                         "Attach the weather report for your address")
    claim_note: str = "The report shows the weather at your address. Your insurer decides on the damage and the cover."


PLACEHOLDER_ROWS = [("000 km/h", "Station name · 00 km", "00 m"), ("000 km/h", "Station name · 00 km", "00 m"),
                    ("000 km/h", "Station name · 00 km", "00 m"), ("000 km/h", "Station name · 00 km", "00 m")]


def _zeros(v: str) -> str:
    """'193 km/h' → '000 km/h': the shape of a figure, for a blurred stand-in, without the figure."""
    return re.sub(r"\d", "0", v)


def result_page(address: str | None, r: Result, p: Page, order_href: str, again_form: str, label: str = "") -> str:
    """The result page; with address None, only its answer (what the progress state is replaced with). label: the
    address the answer is for, printed on the preview of the report (address may be None, label is still known)."""
    label = label or address or ""
    href = escape(order_href, quote=True)
    def tile(k: str, v: str, s: str) -> str:
        if v.strip() in ("", "—"):   # nothing measured: nothing to hold back
            return f"<div><dt>{escape(k)}</dt><dd><b>{escape(v)}</b><span>{escape(s)}</span></dd></div>"
        return (f'<div><dt>{escape(k)}</dt><dd><b class="vr-blur" aria-hidden="true">{escape(_zeros(v))}</b>'
                f'<span>{escape(p.locked)}</span></dd></div>')
    tiles = "".join(tile(k, v, s) for k, v, s in r.tiles)
    tiles = f'<dl class="sr-tiles">{tiles}</dl>' if tiles else ""
    days = "".join(f'<a href="{escape(h, quote=True)}"><span>{escape(lbl)}'
                   f'</span><b>{escape(p.day_check)}</b></a>' for lbl, v, h, cur in r.days if not cur)
    days = (f'<nav class="vr-days-w" aria-labelledby="vr-days-h"><h2 id="vr-days-h">{escape(p.days_label)}</h2>'
            f'<div class="vr-days">{days}</div></nav>' if days else "")
    rows = ""
    n_rows = (r.more_rows + 1) if r.first_row else 0   # the strongest item is locked like the rest
    for head, where, meta in PLACEHOLDER_ROWS[:min(n_rows, len(PLACEHOLDER_ROWS))]:
        rows += (f'<li class="k-grey vr-blur" aria-hidden="true"><span class="sr-t">00h00</span><div><b>{head}</b>'
                 f'<span class="sr-pl">{where}</span><span class="sr-ml">{meta}</span></div></li>')
    more = (f'<p class="vr-more">{escape(p.doc_more.format(n=r.more_rows, s="s" if r.more_rows > 1 else ""))}</p>' if r.more_rows else "")
    locked = (f'<div class="vr-locked"><h3>{escape(p.list_title)}</h3><p>{escape(p.list_sub)}</p>'
              f'<div class="vr-rows"><ul class="sr-list">{rows}</ul>{"<div class=vr-fade></div>" if r.more_rows else ""}'
              f'</div>{more}</div>' if rows else "")
    when, _, src = p.scope.partition(" · ")
    meta = [(p.doc_labels[0], label), (p.doc_labels[1], when), (p.doc_labels[2], src[:1].upper() + src[1:])]
    meta = "".join(f"<div><dt>{escape(k)}</dt><dd>{escape(v)}</dd></div>" for k, v in meta if v)
    card = (f'<article class="vr-doc" aria-label="{escape(p.doc_aria, quote=True)}"><header class="vr-doc-top">'
            f'<span class="vr-doc-brand">{brand.mark_svg(18)}{escape(BRAND_NAME)}</span>'
            f'<span class="vr-doc-tag">{escape(p.doc_tag)}</span></header><div class="vr-doc-in">'
            f'<h2>{escape(p.doc_title)}</h2><dl class="vr-doc-meta">{meta}</dl>{tiles}</div>{locked}</article>'
            if (tiles or locked) else "")
    points = "".join(f"<li>{escape(x)}</li>" for x in p.buy_points)
    cls = "vr-buy" + (" vr-buy-soft" if r.level == "calm" else "") + ("" if card else " vr-buy-wide")
    buy = (f'<aside class="{cls}"><div class="vr-bt"><p class="k">{escape(p.buy_kicker)}</p><h2>{escape(p.buy_title)}'
           f'</h2><ul>{points}</ul></div><div class="vr-ba"><a class="btn btn-amber" href="{href}" '
           f'data-check-order data-level="{r.level}">{escape(p.buy_button)}</a>'
           f'<p class="fine">{escape(p.buy_fine)} <a href="{p.sample_href}">{escape(p.sample)}</a></p></div></aside>')
    bar = (f'<div class="vr-sticky" hidden><div><b>{escape(p.bar_title)}</b><span>{escape(label)}</span></div>'
           f'<a class="btn btn-amber" href="{href}" data-check-order data-level="{r.level}" data-where="bar">'
           f'{escape(p.bar_button)}</a></div>')
    grid = f'<div class="vr-grid">{card}{buy}</div>' if card else buy
    steps = "".join(f"<li>{escape(x)}</li>" for x in p.claim_steps)
    claim = (f'<section class="vr-claim" aria-labelledby="vr-claim-h"><h2 id="vr-claim-h">{escape(p.claim_title)}</h2>'
             f'<p>{escape(r.claim)}</p><ol>{steps}</ol><a class="btn btn-amber" href="{href}" data-check-order '
             f'data-level="{r.level}" data-where="claim">{escape(p.buy_button)}</a>'
             f'<p class="fine">{escape(p.claim_note)}</p></section>' if r.claim else "")
    text = r.text or ("" if r.level == "none" else p.locked_note)
    body = f"""<div class="vr-verdict vr-{r.level}"><i class="dot"></i><div><b>{escape(r.title)}</b><span>{escape(text)}</span></div></div>
{claim}{grid}{days}
<details class="vr-again"{" open" if r.level == "none" else ""}><summary>{escape(p.again)}</summary>{again_form}</details>{bar}"""
    return body if address is None else _head(address, p) + f'<div class="vr-body">{body}</div></div>'


def _head(address: str, p: "Page") -> str:
    return (f'<div class="page sr-wrap vr-wrap"><header class="vr-head"><p class="eyebrow">{escape(p.eyebrow)}</p>'
            f'<h1>{escape(address)}</h1><p>{escape(p.scope)}</p></header>')


def loading_page(address: str, p: "Page", url: str, working: str, steps: list[str], failed: str) -> str:
    """The result page before its answer: the address and date at once, then a progress state while the server
    reads the measurements; static/check.js loads `url` (the answer alone) into the page."""
    li = "".join(f"<li>{escape(x)}</li>" for x in steps)
    return (_head(address, p) + f'<div class="vr-body" data-load="{escape(url, quote=True)}" '
            f'data-failed="{escape(failed, quote=True)}" aria-live="polite" aria-busy="true">'
            f'<div class="vr-loading"><b>{escape(working)}</b><div class="vr-bar"><i></i></div><ol>{li}</ol></div>'
            f'</div></div><script defer src="{asset("check.js")}"></script>')


def ask_page(heading: str, lede: str, form_html: str, error: str = "", eyebrow: str = "") -> str:
    """The check with nothing filled in yet (or an address we could not find)."""
    err = f'<p class="err" role="alert">{escape(error)}</p>' if error else ""
    return (f'<div class="page sr-wrap vr-wrap"><header class="vr-head"><p class="eyebrow">{escape(eyebrow)}</p>'
            f'<h1>{escape(heading)}</h1><p>{escape(lede)}</p></header>{err}<div class="qcbox qc-page">{form_html}</div></div>')


def check_href(path: str, address: str, day: date, lat: float | None, lon: float | None, kind: str = "") -> str:
    q = {"address": address, "date": day.isoformat()}
    if lat is not None and lon is not None:
        q |= {"lat": f"{lat:.6f}", "lon": f"{lon:.6f}"}
    if kind:
        q["type"] = kind
    return f"{path}?{urlencode(q)}"


# -- US numbers ----------------------------------------------------------------------------------------------------
def _iso(t: datetime) -> str:
    return t.astimezone(ZoneInfo("UTC")).strftime("%Y-%m-%dT%H:%M:%SZ")

