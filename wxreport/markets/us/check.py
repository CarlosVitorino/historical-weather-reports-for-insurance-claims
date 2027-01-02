"""The free check for US addresses: storm reports and GHCNh stations near the address, in US words and units.

The look both markets share (the form, the result page) is in wxreport/check.py.
"""
from datetime import date, datetime, timedelta
from math import cos, radians
from zoneinfo import ZoneInfo

from ...geo import bearing_deg, distance_mi
from ...timewin import local_day
from ...check import (INCH_EDGES, ROWS, Page, Result, Scale, Words, _iso, amount, band, box, check_href,
                      form)


US_PATH = "/check"

US_PART_PATH = "/check/result"     # the answer alone, loaded into the page while it shows progress

US_RADIUS_MI = 10          # storm reports this close to the address count

KINDS = {"hail": "Hail", "wind": "Wind", "tornado": "Tornado"}

US_HISTORY_FROM = date(2021, 1, 1)   # storms.HISTORY_FROM: the storm reports database starts here

US_WORDS = Words("Address of the loss", "123 Main St, Dallas, TX", "Date of loss", "Check for free",
                 "Free, no sign-up.", "View a sample report", "/#sample", "or order the report directly")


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
    from . import checkdata
    from ... import units
    ld = local_day(d, tz)
    out = {"tmin": None, "tmax": None, "t_st": None, "precip": None, "trace": False, "p_st": None, "gust": None,
           "gust_st": None, "thunder": None, "hail": None, "snow": None, "ice": None, "stations": [],
           "gust_ids": set()}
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
        if g:
            out["gust_ids"].add(st.id)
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


def _inch(w: dict) -> str:
    v = w["precip"]
    if v < 0.005:
        return "Trace" if w["trace"] else "0 in"
    return f"{amount(v, INCH_EDGES)} in"


def _us_bit(s: dict, w: dict | None) -> str:
    """What one day looks like, for the day-before / day-after links."""
    if s["tornado"]:
        return "Tornado"
    if s["big_hail"] and s["big_hail"]["magnitude"]:
        return "Hail"
    bits = []
    if w and w["gust"] is not None:
        bits.append(f'{band(w["gust"])} mph')
    elif s["big_wind"]:
        bits.append(f'{band(s["big_wind"]["magnitude"])} mph')
    if w and w["p_st"]:
        bits.append(_inch(w))
    return " · ".join(bits) or ("Reports" if s["n"] else "—")


def us_result(db, lat: float, lon: float, tz: str, day: date, address: str, kind: str = "",
              today: date | None = None, sds: list | None = None) -> Result:
    """The answer for one address and day: the weather the nearest stations measured (GHCNh, read on demand when
    sds is not given) and the storm reports near it (storms.db)."""
    from . import checkdata
    today = today or date.today()
    full = ("The full report reads the NOAA and NWS records directly: it covers any date from 2000 to yesterday.")
    if day < checkdata.FREE_FROM:
        return Result("none", f"The free check starts in {checkdata.FREE_FROM.year}.", full)
    pending = False                     # the station files are still downloading: answer from the storm reports
    if sds is None:
        sds, pending = checkdata.stations_within(lat, lon, tz, day)
    have_reports = db is not None and day >= US_HISTORY_FROM and bool(db.get_meta("synced"))
    span = [d for d in (day - timedelta(days=1), day, day + timedelta(days=1)) if d < today]
    reports = us_reports(db, lat, lon, tz, span[0], span[-1]) if have_reports else []
    by_day = {d: (us_summary([r for r in reports if r["day"] == d]), us_weather(sds or [], d, tz)) for d in span}
    s, w = by_day[day]
    near = [r for r in reports if r["day"] == day]
    if not w["stations"] and not have_reports:
        if pending:
            return Result("none", "The station measurements for this area are still loading.",
                          "Check again in a minute: they will be ready. " + full, slow=True)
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
        kinds = [n for n, k in (("tornado", "tornado"), ("hail", "big_hail"), ("wind", "big_wind")) if s[k]]
        rep_tile = ("Storm reports", f'{s["n"]} report{"s" if s["n"] > 1 else ""}',
                    f'{", ".join(kinds) or "damage"} within {US_RADIUS_MI} mi')
    elif seen:
        rep_tile = ("Observed", seen[0][0], "at a nearby station")
    else:
        rep_tile = ("Storm reports", "None" if have_reports else "—",
                    f"within {US_RADIUS_MI} mi" if have_reports else "not checked for this date")
    nothing = "in the full report" if pending else None
    tiles = [
        ("Temperatures", f'{w["tmin"]:.0f} / {w["tmax"]:.0f} °F' if w["t_st"] else "—",
         "at the nearest station" if w["t_st"] else nothing or "no reading"),
        ("Precipitation", _inch(w) if w["p_st"] else "—",
         "at the nearest station" if w["p_st"] else nothing or "no reading"),
        ("Strongest gust", f"{band(gust)} mph" if gst else "—",
         "exact value and time in the report" if gst else nothing or "no gust reported"),
        rep_tile]
    # The words are a verdict; the figures are rounded (see check.Result).
    prelim = (" These are preliminary reports; the reviewed NOAA record follows a few months later."
              if s["n"] and not s["reviewed"] else "")
    severe_report = s["tornado"] or (bh and (bh["magnitude"] or 0) >= 1.0) or (bw and bw["magnitude"] >= 58)
    if severe_report:
        level, title = "storm", "Yes: a severe storm was reported near this address that day."
        lead = ("The report lists every storm report with its size, time, distance and direction from the address."
                + prelim)
    elif gust >= SEVERE_GUST_MPH or w["hail"]:
        level = "storm"
        if gust >= SEVERE_GUST_MPH:
            title = f"Yes: a gust above {SEVERE_GUST_MPH} mph was measured near this address that day."
            lead = f"The National Weather Service counts {SEVERE_GUST_MPH} mph as severe."
        else:
            title = "Yes: hail was reported at a station near this address that day."
            lead = ""
    elif s["n"]:
        level, title = "wind", "Storm reports near this address that day."
        lead = f"Below the severe thresholds (1 in hail, {SEVERE_GUST_MPH} mph wind).{prelim}"
    elif gust >= WIND_MPH:
        level, title = "wind", "Strong wind was measured near this address that day."
        lead = ""
    elif precip >= HEAVY_PRECIP_IN:
        level, title = "wind", "Heavy rain fell near this address that day."
        lead = "The full report gives the amounts hour by hour."
    elif w["thunder"]:
        level, title = "wind", "A thunderstorm was reported near this address that day."
        lead = ""
    elif w["ice"] or w["snow"] or frost:
        level = "wind"
        title = ("Freezing rain fell near this address that day." if w["ice"] else
                 "Snow fell near this address that day." if w["snow"] else
                 "It froze near this address that day.")
        lead = "The full report gives the temperature and precipitation hour by hour."
    elif pending:
        level, title = "calm", "No storm reports near this address that day."
        lead = (f"No hail, wind or tornado reports within {US_RADIUS_MI} miles. The station measurements (gusts, rain, "
                "temperatures) take longer to read for this area: they are in the full report.")
    else:
        level, title = "calm", "Nothing remarkable near this address that day."
        lead = ("" if not have_reports else f"No hail, wind or tornado reports within {US_RADIUS_MI} miles.")
    text = lead
    # The preview's rows: the nearest storm reports (kind and distance, not size or time), then the stations.
    rows = [(f"{KINDS.get(x['kind'], 'Storm')} report", f'{x["mi"]:.1f} mi from the address', "0.00 · 0:00 PM")
            for x in sorted(near, key=lambda x: x["mi"])[:2]]
    rows += [(_st(st), f"{st.distance_mi:.1f} mi from the address", "00 mph · 0:00 PM" if st.id in w["gust_ids"]
              else "00 °F · 0.00 in") for st in w["stations"]]
    r = Result(level, title, text, tiles, days, rows[:ROWS], max(s["n"] + len(w["stations"]) - len(rows[:ROWS]), 0),
               slow=pending)
    if gst:
        r.scale = Scale("The gust against the severe threshold", gust, "mph",
                        [(SEVERE_GUST_MPH, "severe, per the National Weather Service")])
    if level == "storm":    # what a yes means for a claim (check.Result.claim): no promise, no state deadline
        r.claim = ("Roof, siding, windows, car: homeowners and comprehensive auto policies usually cover wind and hail, "
                   "often with a separate deductible. Report it promptly: deadlines vary by state and policy.")
    return r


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
    days_label="Neighbouring days",
    claim_note="The report shows the weather at your address. Your insurer decides on the damage and the coverage.")


# -- the US hooks: the homepage hero, the storm pages, the guides ---------------------------------------------------
def us_hero(kind: str = "", sample_href: str = "", order_href: str = "/order") -> str:
    w = US_WORDS
    if sample_href:
        w = Words(*[sample_href if f == "sample_href" else getattr(w, f) for f in Words.__dataclass_fields__])
    return form(US_PATH, w, "/api", kind=kind, variant="hero", max_day=date.today() - timedelta(days=1),
                order_href=order_href)


def us_form(day: date | None = None, kind: str = "") -> str:
    return form(US_PATH, US_WORDS, "/api", day=day, kind=kind, variant="box", max_day=date.today() - timedelta(days=1),
                address_label="Your address" if day else "", address_ph="Your address")


def us_box(price: str, day: date | None = None, where: str = "", kind: str = "") -> str:
    f = us_form(day, kind)
    if day:
        # A storm day: the question is whether the visitor had damage, and which cover usually pays for it.
        return box(f"Damage at your home on {day:%B} {day.day}?",
                   "Homeowners policies usually cover wind and hail. Check for free whether this storm reached your "
                   "address.", f)
    return box(f"Check one address{' in ' + where if where else ''} on one date",
               f"Free: whether hail, damaging wind or a storm was reported or measured near it that day. The "
               f"full report, hour by hour with warnings, radar hail and lightning, is {price}.", f)
