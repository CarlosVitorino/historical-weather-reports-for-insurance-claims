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
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from html import escape
from math import cos, radians
from urllib.parse import urlencode
from zoneinfo import ZoneInfo

from . import BRAND as BRAND_NAME, brand
from .geo import bearing_deg, compass, distance_mi
from .snapshot import SourceUnavailable
from .timewin import local_day
from .assets import asset

US_PATH = "/check"
US_PART_PATH = "/check/result"     # the answer alone, loaded into the page while it shows progress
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
    locale: str = "en-US"       # the order of a typed date and the calendar's names (static/check.js)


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
    out = (f'<div class="qcw"><form class="qc qc-{variant}" method="get" action="{action}" data-api="{api}" data-locale="{w.locale}" '
           f'novalidate>'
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
    # The free answer drawn as the first page of the report (a preview: the free figures, the rest blurred).
    doc_title: str = "Weather report for the address"
    doc_tag: str = "Preview"
    doc_labels: tuple[str, str, str] = ("Address", "Date", "Sources")
    doc_more: str = "+ {n} more in the full report, with the time of each"
    doc_aria: str = "Preview of your report"
    bar_title: str = "Your PDF report"   # the bar at the bottom of a phone screen while the report button is out of view
    bar_button: str = "Get it"


PLACEHOLDER_ROWS = [("000 km/h", "Station name · 00 km", "00 m"), ("000 km/h", "Station name · 00 km", "00 m"),
                    ("000 km/h", "Station name · 00 km", "00 m"), ("000 km/h", "Station name · 00 km", "00 m")]


def _bits(v: str) -> str:
    """'34 km/h · 2 mm' with each figure kept whole: on a phone they stack instead of breaking mid-figure."""
    return '<i aria-hidden="true"> · </i>'.join(f"<span>{escape(x)}</span>" for x in v.split(" · "))


def result_page(address: str | None, r: Result, p: Page, order_href: str, again_form: str, label: str = "") -> str:
    """The result page; with address None, only its answer (what the progress state is replaced with). label: the
    address the answer is for, printed on the preview of the report (address may be None, label is still known)."""
    label = label or address or ""
    href = escape(order_href, quote=True)
    tiles = "".join(f"<div><dt>{escape(k)}</dt><dd><b>{escape(v)}</b><span>{escape(s)}</span></dd></div>"
                    for k, v, s in r.tiles)
    tiles = f'<dl class="sr-tiles">{tiles}</dl>' if tiles else ""
    cur_attr = ' aria-current="true"'
    days = "".join(f'<a href="{escape(h, quote=True)}"{cur_attr if cur else ""}><span>{escape(lbl)}'
                   f'</span><b>{_bits(v)}</b></a>' for lbl, v, h, cur in r.days)
    days = (f'<nav class="vr-days-w" aria-labelledby="vr-days-h"><h2 id="vr-days-h">{escape(p.days_label)}</h2>'
            f'<div class="vr-days">{days}</div></nav>' if days else "")
    rows = ""
    if r.first_row:
        head, where, meta = r.first_row
        rows = (f'<li class="k-wind"><span class="sr-t vr-blur" aria-hidden="true">00h00</span><div><b>{escape(head)}</b>'
                f'<span class="sr-pl">{escape(where)}</span><span class="sr-ml">{escape(meta)}</span></div></li>')
    for head, where, meta in PLACEHOLDER_ROWS[:min(r.more_rows, len(PLACEHOLDER_ROWS))]:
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
    body = f"""<div class="vr-verdict vr-{r.level}"><i class="dot"></i><div><b>{escape(r.title)}</b><span>{escape(r.text)}</span></div></div>
{grid}{days}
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


SEVERE_GUST_MPH = 58          # NWS severe thunderstorm wind
WIND_MPH = 40
HEAVY_PRECIP_IN = 1.5
FREEZE_F = 32.0


def _tokens(sd, *parts) -> bool:
    return any(any(p in tok for p in parts) for o in sd.obs for tok in o.wx_raw)


def us_weather(sds: list, d: date, tz: str) -> dict:
    """One local day at the stations nearest the address (checkdata.stations): temperatures and precipitation at
    the nearest station measuring them through the day, the strongest gust, and what the stations reported
    (thunderstorm, hail, snow, freezing rain). Metric in, US units out."""
    from .markets.us import checkdata, units
    ld = local_day(d, tz)
    out = {"tmin": None, "tmax": None, "t_st": None, "precip": None, "trace": False, "p_st": None, "gust": None,
           "gust_st": None, "thunder": None, "hail": None, "snow": None, "ice": None, "stations": []}
    for full in sds:                                  # nearest first
        sd = checkdata.day_of(full, ld)
        if not sd.obs:
            continue
        st = sd.station
        out["stations"].append(st)
        temps = [o for o in sd.obs if o.values.get("temperature") is not None]
        if out["t_st"] is None and len({o.t.replace(minute=0) for o in temps}) >= 18:
            vals = [o.values["temperature"] for o in temps]
            out["tmin"], out["tmax"], out["t_st"] = units.f(min(vals)), units.f(max(vals)), st
        p = sd.precipitation(ld)
        if out["p_st"] is None and p and p[1] >= 20:
            out["precip"], out["trace"], out["p_st"] = units.inch(p[0]), p[3], st
        g = sd.peak_gust()
        if g and (out["gust"] is None or units.mph(g[1]) > out["gust"]):
            out["gust"], out["gust_st"] = units.mph(g[1]), st
        for key, parts in (("thunder", ("TS",)), ("hail", ("GR",)), ("ice", ("FZRA", "FZDZ", "PL"))):
            if out[key] is None and _tokens(sd, *parts):
                out[key] = st
        if out["snow"] is None and any("SN" in t and not t.startswith(("BL", "DR")) for o in sd.obs for t in o.wx_raw):
            out["snow"] = st
    return out


def _st(st) -> str:
    return st.name.title()


def _mi(st) -> str:
    return f"{st.distance_mi:.1f} mi {compass(st.bearing)}"


def _inch(w: dict) -> str:
    v = w["precip"]
    if v < 0.005:
        return "trace" if w["trace"] else "0 in"
    return f"{v:.2f} in"


def _us_bit(s: dict, w: dict | None) -> str:
    """What one day looks like, for the day-before / day-after links."""
    if s["tornado"]:
        return "Tornado"
    if s["big_hail"] and s["big_hail"]["magnitude"]:
        return f'{s["big_hail"]["magnitude"]:.2f} in hail'
    bits = []
    if w and w["gust"] is not None:
        bits.append(f'{w["gust"]:.0f} mph')
    elif s["big_wind"]:
        bits.append(f'{s["big_wind"]["magnitude"]:.0f} mph')
    if w and w["p_st"]:
        bits.append(_inch(w))
    return " · ".join(bits) or ("Reports" if s["n"] else "—")


def us_result(db, lat: float, lon: float, tz: str, day: date, address: str, kind: str = "",
              today: date | None = None, sds: list | None = None) -> Result:
    """The answer for one address and day: the weather the nearest stations measured (GHCNh, read on demand when
    sds is not given) and the storm reports near it (storms.db)."""
    from .markets.us import checkdata
    from .markets.us.storm_pages import hail_name, what   # storm_pages imports site: keep start-up light
    today = today or date.today()
    full = ("The full report reads the NOAA and NWS records directly: it covers any date from 2000 to yesterday.")
    if day < checkdata.FREE_FROM:
        return Result("none", f"The free check starts in {checkdata.FREE_FROM.year}.", full)
    if sds is None:
        try:
            sds = checkdata.stations(lat, lon, tz, day)
        except SourceUnavailable:
            sds = None
    have_reports = db is not None and day >= US_HISTORY_FROM and bool(db.get_meta("synced"))
    span = [d for d in (day - timedelta(days=1), day, day + timedelta(days=1)) if d < today]
    reports = us_reports(db, lat, lon, tz, span[0], span[-1]) if have_reports else []
    by_day = {d: (us_summary([r for r in reports if r["day"] == d]), us_weather(sds or [], d, tz)) for d in span}
    s, w = by_day[day]
    if not w["stations"] and not have_reports:
        if sds is None:
            return Result("none", "NOAA's station data isn't answering right now.",
                          "Please try again in a few minutes. " + full)
        return Result("none", f"No weather station within {checkdata.RADIUS_MI:.0f} miles reported that day.", full)
    days = [(f"{d:%a} {d:%b} {d.day}", _us_bit(x, y), check_href(US_PATH, address, d, lat, lon, kind), d == day)
            for d, (x, y) in by_day.items()]
    bh, bw = s["big_hail"], s["big_wind"]
    gust, gst = w["gust"] or 0, w["gust_st"]
    seen = [(n, w[k]) for n, k in (("Hail", "hail"), ("Thunderstorm", "thunder"), ("Freezing rain", "ice"),
                                   ("Snow", "snow")) if w[k] is not None]
    frost = w["tmin"] is not None and w["tmin"] < FREEZE_F
    precip = w["precip"] or 0
    # The fourth tile: storm reports first (what adjusters ask about), else what the stations saw.
    if s["n"]:
        top_r = (min(s["tornado"], key=lambda r: r["mi"]) if s["tornado"] else bh if bh and bh["magnitude"] else
                 bw or bh or min(s["damage"], key=lambda r: r["mi"]))
        rep_tile = ("Storm reports", what(top_r) if s["n"] == 1 else f'{s["n"]} reports',
                    f'nearest {top_r["mi"]:.1f} mi {compass(top_r["bearing"])}' if s["n"] > 1 else
                    f'{top_r["mi"]:.1f} mi {compass(top_r["bearing"])}')
    elif seen:
        rep_tile = ("Observed", seen[0][0], f"at {_st(seen[0][1])}, {seen[0][1].distance_mi:.1f} mi")
    else:
        rep_tile = ("Storm reports", "None" if have_reports else "—",
                    f"within {US_RADIUS_MI} mi" if have_reports else "not checked for this date")
    tiles = [
        ("Temperatures", f'{w["tmin"]:.0f} / {w["tmax"]:.0f} °F' if w["t_st"] else "—",
         f'{_st(w["t_st"])} · {w["t_st"].distance_mi:.1f} mi' if w["t_st"] else "no reading"),
        ("Precipitation", _inch(w) if w["p_st"] else "—",
         f'{_st(w["p_st"])} · {w["p_st"].distance_mi:.1f} mi' if w["p_st"] else "no reading"),
        ("Strongest gust", f"{gust:.0f} mph" if gst else "—",
         f"{_st(gst)} · {gst.distance_mi:.1f} mi" if gst else "no gust reported"),
        rep_tile]
    bits = []
    if w["t_st"]:
        bits.append(f'{w["tmin"]:.0f} to {w["tmax"]:.0f} °F')
    if w["p_st"]:
        bits.append(f"{_inch(w)} of precipitation" if _inch(w) != "0 in" else "no precipitation")
    if gst:
        bits.append(f"strongest gust {gust:.0f} mph")
    day_line = ("That day near the address: " + ", ".join(bits) + ".") if bits else ""
    prelim = (" These are preliminary reports; the reviewed NOAA record follows a few months later."
              if s["n"] and not s["reviewed"] else "")
    severe_report = s["tornado"] or (bh and (bh["magnitude"] or 0) >= 1.0) or (bw and bw["magnitude"] >= 58)
    if severe_report:
        level, title = "storm", "A severe storm was reported near this address that day."
        rb = []
        if bh and bh["magnitude"]:
            n = hail_name(bh["magnitude"])
            rb.append(f'hail up to {bh["magnitude"]:.2f} in{" (" + n + ")" if n else ""} '
                      f'{bh["mi"]:.1f} mi from the address')
        if bw:
            rb.append(f'a {bw["magnitude"]:.0f} mph gust {bw["mi"]:.1f} mi away')
        if s["tornado"]:
            rb.append(f'{len(s["tornado"])} tornado report{"s" if len(s["tornado"]) > 1 else ""}')
        lead = f"Storm reports within {US_RADIUS_MI} miles include " + _and(rb) + "." + prelim
    elif gust >= SEVERE_GUST_MPH or w["hail"]:
        level = "storm"
        if gust >= SEVERE_GUST_MPH:
            title = "A damaging wind gust was measured near this address that day."
            lead = (f"{gust:.0f} mph at {_st(gst)}, {_mi(gst)} of the address. The National Weather Service "
                    f"counts {SEVERE_GUST_MPH} mph as severe.")
        else:
            title = "Hail was reported at a station near this address that day."
            lead = f"At {_st(w['hail'])}, {_mi(w['hail'])} of the address."
    elif s["n"]:
        level, title = "wind", "Storm reports near this address that day."
        lead = (f"{s['n']} report{'s' if s['n'] > 1 else ''} within {US_RADIUS_MI} miles, below the severe "
                f"thresholds (1 in hail, 58 mph wind).{prelim}")
    elif gust >= WIND_MPH:
        level, title = "wind", "Strong wind was measured near this address that day."
        lead = f"Up to {gust:.0f} mph at {_st(gst)}, {_mi(gst)} of the address."
    elif precip >= HEAVY_PRECIP_IN:
        level, title = "wind", "Heavy rain fell near this address that day."
        lead = f"{_inch(w)} at {_st(w['p_st'])}. The full report adds the hour-by-hour amounts."
    elif w["thunder"]:
        level, title = "wind", "A thunderstorm was reported near this address that day."
        lead = f"At {_st(w['thunder'])}, {_mi(w['thunder'])} of the address."
    elif w["ice"] or w["snow"] or frost:
        level = "wind"
        title = ("Freezing rain fell near this address that day." if w["ice"] else
                 "Snow fell near this address that day." if w["snow"] else
                 "It froze near this address that day.")
        lead = "The full report gives the temperature and precipitation hour by hour."
    else:
        level, title = "calm", "Nothing remarkable near this address that day."
        lead = ("" if not have_reports else f"No hail, wind or tornado reports within {US_RADIUS_MI} miles.")
    text = " ".join(x for x in (lead, day_line) if x)
    first = None
    if s["n"]:
        top = (min(s["tornado"], key=lambda r: r["mi"]) if s["tornado"] else
               bh if bh and (bh["magnitude"] or 0) >= 1.0 else
               bw or bh or (min(s["damage"], key=lambda r: r["mi"]) if s["damage"] else None))
        first = (what(top), f'{top["mi"]:.1f} mi {compass(top["bearing"])} of the address',
                 "Preliminary NWS report" if top["source"] != "ncei" else "NOAA Storm Events")
    elif gst:
        first = (f"{gust:.0f} mph gust", f"{_st(gst)} · {_mi(gst)} of the address",
                 f"Station {gst.icao or gst.id}")
    more = (s["n"] + len(w["stations"]) - 1) if first else 0
    return Result(level, title, text, tiles, days, first, more)


def _and(xs: list[str]) -> str:
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]


US_PAGE = Page(
    eyebrow="Free check", scope="", list_title="Station by station and report by report, in the full report",
    list_sub="Time of each gust and storm report, its distance and direction from the address.",
    buy_kicker="Full report · PDF", buy_title="The document for your claim",
    buy_points=["Wind measured at the nearest named stations, hour by hour",
                "Every storm report with time, distance and direction",
                "NWS warnings in force, radar hail signatures and lightning",
                "Dated, sourced from NOAA and NWS, ready to send"],
    buy_button="", buy_fine="Address and date already filled in: only your email is left. This free check is not a "
    "weather report.", sample="View a sample", sample_href="/#sample", again="Check another address or date",
    days_label="Neighbouring days")


# -- the US hooks: the homepage hero, the storm pages, the guides ---------------------------------------------------
def us_hero(kind: str = "", sample_href: str = "", order_href: str = "/order") -> str:
    w = US_WORDS
    if sample_href:
        w = Words(*[sample_href if f == "sample_href" else getattr(w, f) for f in Words.__dataclass_fields__])
    return form(US_PATH, w, "/api", kind=kind, variant="hero", max_day=date.today() - timedelta(days=1),
                order_href=order_href)


def us_box(price: str, day: date | None = None, where: str = "", kind: str = "", sticky: bool = False) -> str:
    f = form(US_PATH, US_WORDS, "/api", day=day, kind=kind, variant="box", max_day=date.today() - timedelta(days=1),
             address_label="Your address" if day else "", address_ph="Your address")
    if day:
        return box("Was your property in this storm?",
                   f"Enter your address: we check the wind measured near it on {day:%B} {day.day}, {day.year}, and the "
                   f"storm reports, for free. The full report is {price}.", f, f"Your address on {day:%b} {day.day}?" if sticky else "", "Check for free")
    return box(f"Check one address{' in ' + where if where else ''} on one date",
               f"Free: the temperatures, rain and wind the nearest stations measured that day, and the storm "
               f"reports near it. The full report, hour by hour with warnings, radar hail and lightning, is {price}.", f, "Was there a storm at your address?" if sticky
               else "", "Check for free")
