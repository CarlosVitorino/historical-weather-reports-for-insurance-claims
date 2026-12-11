"""The free check: one address and one date in, a short answer out, and the paid report offered after it.

The check reads only the local databases the storm pages already keep (storms.db in the US, fr_wind.db in France),
so it costs no request to a weather source; only the address lookup goes out. It deliberately shows the headline
(how strong, how far) and keeps for the report what makes it a document: times, every station or report with its
distance and direction, station measurements, warnings, radar hail, lightning, rain and the PDF itself.

This module holds the look shared by both markets (the form, the result page) and the US numbers.
wxreport/fr/check.py holds the French numbers and words.
"""
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from html import escape
from math import cos, radians
from urllib.parse import urlencode
from zoneinfo import ZoneInfo

from .geo import bearing_deg, compass, distance_mi
from .assets import asset

US_PATH = "/check"
US_RADIUS_MI = 10          # storm reports this close to the address count
US_HISTORY_FROM = date(2021, 1, 1)   # storms.HISTORY_FROM: the storm reports database starts here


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


US_WORDS = Words("Address of the loss", "123 Main St, Dallas, TX", "Date of loss", "Check for free",
                 "Free, no sign-up.", "View a sample report", "/#sample", "or order the report directly")


def form(action: str, w: Words, api: str, *, day: date | None = None, kind: str = "", address: str = "",
         variant: str = "hero", max_day: date | None = None, min_day: date | None = None,
         address_label: str = "", address_ph: str = "", order_href: str = "") -> str:
    """The check form. variant: hero (dark background, sample link under it), box (inside a page), plain (no
    links under it). The address field gets suggestions from `api`/suggest (static/check.js)."""
    day_v = day.isoformat() if day else ""
    lim = (f' max="{max_day.isoformat()}"' if max_day else "") + (f' min="{min_day.isoformat()}"' if min_day else "")
    kind_f = f'<input type="hidden" name="type" value="{escape(kind, quote=True)}">' if kind else ""
    out = (f'<form class="qc qc-{variant}" method="get" action="{action}" data-api="{api}" novalidate>'
           f'<label class="qc-addr">{escape(address_label or w.address)}<span class="ac">'
           f'<input name="address" autocomplete="off" required value="{escape(address, quote=True)}" '
           f'placeholder="{escape(address_ph or w.address_ph, quote=True)}" role="combobox" aria-autocomplete="list" '
           f'aria-expanded="false"><ul class="qc-list" role="listbox" hidden></ul></span></label>'
           f'<label class="qc-date">{escape(w.date)}<input type="date" name="date" required value="{day_v}"{lim}></label>'
           f'<input type="hidden" name="lat"><input type="hidden" name="lon">{kind_f}'
           f'<button class="btn btn-amber" type="submit">{escape(w.button)}</button></form>'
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
    """What the result page shows. Numbers only for what is free; `rows` are the first line of what the report
    lists (the rest of the list is drawn blurred from placeholder text, so nothing paid is in the page)."""
    level: str                      # storm | wind | calm | none (no data for that date)
    title: str                      # the verdict, one sentence
    text: str                       # one or two sentences under it
    tiles: list[tuple[str, str, str]] = field(default_factory=list)
    days: list[tuple[str, str, str, bool]] = field(default_factory=list)   # (label, value, href, current)
    first_row: tuple[str, str, str] | None = None   # (headline, where, meta) of the strongest item, time withheld
    more_rows: int = 0              # how many more items the report lists
    kind: str = ""                  # the claim type the answer points to (the order form's type), if any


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


PLACEHOLDER_ROWS = [("000 km/h", "Station name · 00 km", "00 m"), ("000 km/h", "Station name · 00 km", "00 m"),
                    ("000 km/h", "Station name · 00 km", "00 m"), ("000 km/h", "Station name · 00 km", "00 m")]


def _bits(v: str) -> str:
    """'34 km/h · 2 mm' with each figure kept whole: on a phone they stack instead of breaking mid-figure."""
    return '<i aria-hidden="true"> · </i>'.join(f"<span>{escape(x)}</span>" for x in v.split(" · "))


def result_page(address: str | None, r: Result, p: Page, order_href: str, again_form: str) -> str:
    """The result page; with address None, only its answer (what the progress state is replaced with)."""
    tiles = "".join(f"<div><dt>{escape(k)}</dt><dd><b>{escape(v)}</b><span>{escape(s)}</span></dd></div>"
                    for k, v, s in r.tiles)
    tiles = f'<dl class="sr-tiles">{tiles}</dl>' if tiles else ""
    cur_attr = ' aria-current="true"'
    days = "".join(f'<a href="{escape(h, quote=True)}"{cur_attr if cur else ""}><span>{escape(lbl)}'
                   f'</span><b>{_bits(v)}</b></a>' for lbl, v, h, cur in r.days)
    days = f'<nav class="vr-days" aria-label="{escape(p.days_label, quote=True)}">{days}</nav>' if days else ""
    rows = ""
    if r.first_row:
        head, where, meta = r.first_row
        rows = (f'<li class="k-wind"><span class="sr-t vr-blur" aria-hidden="true">00h00</span><div><b>{escape(head)}</b>'
                f'<span class="sr-pl">{escape(where)}</span><span class="sr-ml">{escape(meta)}</span></div></li>')
    for head, where, meta in PLACEHOLDER_ROWS[:min(r.more_rows, len(PLACEHOLDER_ROWS))]:
        rows += (f'<li class="k-grey vr-blur" aria-hidden="true"><span class="sr-t">00h00</span><div><b>{head}</b>'
                 f'<span class="sr-pl">{where}</span><span class="sr-ml">{meta}</span></div></li>')
    locked = (f'<div class="vr-locked"><h2>{escape(p.list_title)}</h2><p>{escape(p.list_sub)}</p>'
              f'<ul class="sr-list">{rows}</ul>{"<div class=vr-fade></div>" if r.more_rows else ""}</div>'
              if rows else "")
    points = "".join(f"<li>{escape(x)}</li>" for x in p.buy_points)
    card = f'<div class="vr-card">{tiles}{locked}</div>' if (tiles or locked) else ""
    cls = "vr-buy" + (" vr-buy-soft" if r.level == "calm" else "") + ("" if card else " vr-buy-wide")
    buy = (f'<aside class="{cls}"><div class="vr-bt"><p class="k">{escape(p.buy_kicker)}</p><h2>{escape(p.buy_title)}'
           f'</h2><ul>{points}</ul></div><div class="vr-ba"><a class="btn btn-amber" href="{escape(order_href, quote=True)}" '
           f'data-check-order data-level="{r.level}">{escape(p.buy_button)}</a>'
           f'<p class="fine">{escape(p.buy_fine)} <a href="{p.sample_href}">{escape(p.sample)}</a></p></div></aside>')
    grid = f'<div class="vr-grid">{card}{buy}</div>' if card else buy
    body = f"""<div class="vr-verdict vr-{r.level}"><i class="dot"></i><div><b>{escape(r.title)}</b><span>{escape(r.text)}</span></div></div>
{days}{grid}
<details class="vr-again"{" open" if r.level == "none" else ""}><summary>{escape(p.again)}</summary>{again_form}</details>"""
    return body if address is None else _head(address, p) + f'<div class="vr-body">{body}</div></div>'


def _head(address: str, p: "Page") -> str:
    return (f'<div class="sr-wrap vr-wrap"><header class="vr-head"><p class="eyebrow">{escape(p.eyebrow)}</p>'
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
    return (f'<div class="sr-wrap vr-wrap"><header class="vr-head"><p class="eyebrow">{escape(eyebrow)}</p>'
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


def us_reports(db, lat: float, lon: float, tz: str, first: date, last: date) -> list[dict]:
    """Hail, wind and tornado reports within US_RADIUS_MI of the point, local days first..last, with distance,
    bearing and local day."""
    zone = ZoneInfo(tz)
    start = datetime.combine(first, datetime.min.time(), zone)
    end = datetime.combine(last + timedelta(days=1), datetime.min.time(), zone)
    dlat = US_RADIUS_MI / 69.0 + 0.01
    dlon = US_RADIUS_MI / (69.0 * max(cos(radians(lat)), 0.2)) + 0.01
    with db._conn() as c:
        rows = c.execute("SELECT * FROM reports WHERE time_utc >= ? AND time_utc < ? AND lat BETWEEN ? AND ? "
                         "AND lon BETWEEN ? AND ?", (_iso(start), _iso(end), lat - dlat, lat + dlat,
                                                     lon - dlon, lon + dlon)).fetchall()
    out = []
    for r in map(dict, rows):
        d = distance_mi(lat, lon, r["lat"], r["lon"])
        if d > US_RADIUS_MI:
            continue
        t = datetime.strptime(r["time_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=ZoneInfo("UTC"))
        out.append(r | {"mi": d, "bearing": bearing_deg(lat, lon, r["lat"], r["lon"]),
                        "day": t.astimezone(zone).date()})
    return out


def us_summary(reports: list[dict]) -> dict:
    hail = [r for r in reports if r["kind"] == "hail"]
    wind = [r for r in reports if r["kind"] == "wind"]
    torn = [r for r in reports if r["kind"] == "tornado"]
    big_hail = max(hail, key=lambda r: (r["magnitude"] or 0, -r["mi"]), default=None)
    big_wind = max((r for r in wind if r["magnitude"]), key=lambda r: (r["magnitude"], -r["mi"]), default=None)
    return {"n": len(reports), "hail": hail, "wind": wind, "tornado": torn, "big_hail": big_hail,
            "big_wind": big_wind, "damage": [r for r in wind if r["magnitude"] is None],
            "reviewed": bool(reports) and all(r["source"] == "ncei" for r in reports)}


def _us_bit(s: dict) -> str:
    """What one day looks like in a word, for the day-before / day-after links."""
    if s["tornado"]:
        return "Tornado"
    if s["big_hail"] and s["big_hail"]["magnitude"]:
        return f'{s["big_hail"]["magnitude"]:.2f} in hail'
    if s["big_wind"]:
        return f'{s["big_wind"]["magnitude"]:.0f} mph'
    if s["n"]:
        return "Reports"
    return "No reports"


def us_result(db, lat: float, lon: float, tz: str, day: date, address: str, kind: str = "",
              today: date | None = None) -> Result:
    from .storm_pages import hail_name   # storm_pages imports site, which is fine here but keeps start-up light
    today = today or date.today()
    if day < US_HISTORY_FROM or db is None or not db.get_meta("synced"):
        return Result("none", "The free check doesn't cover this date.",
                      f"Our storm report database starts in {US_HISTORY_FROM.year}. The full report reads the NOAA "
                      "and NWS records directly: it covers any date from 2000 to yesterday.")
    reports = us_reports(db, lat, lon, tz, day - timedelta(days=1), min(day + timedelta(days=1), today))
    by_day = {d: us_summary([r for r in reports if r["day"] == d]) for d in
              (day - timedelta(days=1), day, day + timedelta(days=1)) if d <= today}
    s = by_day[day]
    days = [(f"{d:%a} {d:%b} {d.day}", _us_bit(x), check_href(US_PATH, address, d, lat, lon, kind), d == day)
            for d, x in by_day.items()]
    bh, bw = s["big_hail"], s["big_wind"]
    tiles = [
        ("Largest hail", f'{bh["magnitude"]:.2f} in' if bh and bh["magnitude"] else ("Reported" if bh else "—"),
         f'{bh["mi"]:.1f} mi {compass(bh["bearing"])}' if bh else "none reported"),
        ("Strongest wind", f'{bw["magnitude"]:.0f} mph' if bw else ("Damage" if s["damage"] else "—"),
         f'{bw["mi"]:.1f} mi {compass(bw["bearing"])}' if bw else
         (f'{len(s["damage"])} damage report{"s" if len(s["damage"]) > 1 else ""}' if s["damage"] else "none reported")),
        ("Tornadoes", str(len(s["tornado"])), "reported" if s["tornado"] else "none reported"),
        ("Storm reports", str(s["n"]), f"within {US_RADIUS_MI} mi")]
    if s["tornado"] or (bh and (bh["magnitude"] or 0) >= 1.0) or (bw and bw["magnitude"] >= 58):
        level = "storm"
        bits = []
        if bh and bh["magnitude"]:
            n = hail_name(bh["magnitude"])
            bits.append(f'hail up to {bh["magnitude"]:.2f} in{" (" + n + ")" if n else ""} '
                        f'{bh["mi"]:.1f} mi from the address')
        if bw:
            bits.append(f'a {bw["magnitude"]:.0f} mph gust {bw["mi"]:.1f} mi away')
        if s["tornado"]:
            bits.append(f'{len(s["tornado"])} tornado report{"s" if len(s["tornado"]) > 1 else ""}')
        title = "A severe storm was reported near this address that day."
        text = (f"Storm reports within {US_RADIUS_MI} miles include " + _and(bits) + "." +
                (" These are preliminary reports; the reviewed NOAA record follows a few months later."
                 if not s["reviewed"] else ""))
    elif s["n"]:
        level = "wind"
        title = "Storm reports near this address that day."
        text = (f"{s['n']} report{'s' if s['n'] > 1 else ''} within {US_RADIUS_MI} miles, below the severe "
                f"thresholds (1 in hail, 58 mph wind). The full report adds what stations measured.")
    else:
        level = "calm"
        title = f"No hail, wind or tornado reports within {US_RADIUS_MI} miles that day."
        text = ("Storm reports depend on someone seeing and reporting the storm. The full report also checks the "
                "wind measured at the nearest stations, NWS warnings, radar hail signatures and lightning.")
    first = None
    if s["tornado"]:
        top = min(s["tornado"], key=lambda r: r["mi"])
    elif bh and (bh["magnitude"] or 0) >= 1.0:
        top = bh
    else:
        top = bw or bh or (min(s["damage"], key=lambda r: r["mi"]) if s["damage"] else None)
    if top:
        from .storm_pages import what
        first = (what(top), f'{top["mi"]:.1f} mi {compass(top["bearing"])} of the address',
                 "Preliminary NWS report" if top["source"] != "ncei" else "NOAA Storm Events")
    return Result(level, title, text, tiles, days, first, max(s["n"] - 1, 0) if first else 0)


def _and(xs: list[str]) -> str:
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]


US_PAGE = Page(
    eyebrow="Free check", scope="", list_title="Every report, in the full report",
    list_sub="Time of each report, its distance and direction from the address, who reported it.",
    buy_kicker="Full report · PDF", buy_title="The document for your claim",
    buy_points=["Wind measured at the nearest named stations, hour by hour",
                "Every storm report with time, distance and direction",
                "NWS warnings in force, radar hail signatures and lightning",
                "Dated, sourced from NOAA and NWS, ready to send"],
    buy_button="", buy_fine="Address and date already filled in: only your email is left. This free check is not a "
    "weather report.", sample="View a sample", sample_href="/#sample", again="Check another address or date",
    days_label="Neighbouring days")


# -- the US hooks: the homepage hero, the storm pages, the guides ---------------------------------------------------
def us_hero() -> str:
    return form(US_PATH, US_WORDS, "/api", variant="hero", max_day=date.today() - timedelta(days=1),
                order_href="/order")


def us_box(price: str, day: date | None = None, where: str = "", kind: str = "", sticky: bool = False) -> str:
    f = form(US_PATH, US_WORDS, "/api", day=day, kind=kind, variant="box", max_day=date.today() - timedelta(days=1),
             address_label="Your address" if day else "", address_ph="Your address")
    if day:
        return box("Was your property in this storm?",
                   f"Enter your address: we check the storm reports near it on {day:%B} {day.day}, {day.year}, for free. The full "
                   f"report is {price}.", f, f"Your address on {day:%b} {day.day}?" if sticky else "", "Check for free")
    return box(f"Check one address{' in ' + where if where else ''} on one date",
               f"Free: the hail, wind and tornado reports near it that day. The full report, with measured wind, "
               f"warnings, radar hail and lightning, is {price}.", f, "Was there a storm at your address?" if sticky
               else "", "Check for free")
