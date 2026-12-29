"""The multi-day report for US addresses (wxreport/multiday): NOAA GHCNh station hours and NWS warnings, day by day."""
from datetime import date, timedelta
from pathlib import Path

from fastapi.responses import HTMLResponse

from ...geo import KM_PER_MI
from ...multiday import TYPE
from ...multiday.days import daily
from ...multiday.model import Period, StationDays
from ...multiday.spec import AddressNotFound as MDNotFound, AddressServiceDown, Located, OutsideMarket, Spec
from ...report.model import Hour, Place, SourceNote, Warning
from ...report.sections import IMPERIAL
from ...report.sources import status_in
from ...snapshot import Snapshot, SourceUnavailable, report_id
from ...timewin import LocalDay, local_day
from . import ID_PREFIX, MULTIDAY_PATH
from . import site as us_site
from .geocode import ORDER_TIMEOUT, AddressNotFound, in_us_zone, locate as us_locate
from .report import MIN_DATE
from .sources import ghcnh, nws
from .standard import PUBLIC_DOMAIN

RENDER_VERSION = "us-md-1"      # bump whenever the multi-day report's content or layout changes (part of the ID)
PATH = MULTIDAY_PATH
SOURCES = [
    ("NOAA NCEI Global Historical Climatology Network hourly (GHCNh)", "ghcnh",
     "https://www.ncei.noaa.gov/products/global-historical-climatology-network-hourly"),
    ("National Weather Service warnings (VTEC), via the Iowa Environmental Mesonet archive", "iem_vtec",
     "https://mesonet.agron.iastate.edu/vtec/"),
]


def request_of(address: str, start: str, end: str, lat, lon) -> dict:
    """The snapshot request: the period's last day rides in event_time, so each period has its own snapshot and ID."""
    return {"address": address, "date": start, "lat": lat, "lon": lon, "report_type": TYPE, "event_time": end}


def locate(root: Path, address: str, lat: float | None, lon: float | None) -> Located:
    snap = Snapshot.open(request_of(address, "locate", "", lat, lon), root=root)
    try:
        if lat is not None and lon is not None and not in_us_zone(lat, lon):
            raise OutsideMarket(f"{lat}, {lon}")
        # No waiting on the Census county lookup for a point: the report does it (see the one-day order step).
        loc = us_locate(snap, address, lat, lon, with_county=False, timeout=ORDER_TIMEOUT)
    except AddressNotFound as e:
        raise MDNotFound(address) from e
    except SourceUnavailable as e:
        raise AddressServiceDown(str(e)) from e
    if loc.method == "census" and loc.county is None:
        raise OutsideMarket(f"{loc.lat}, {loc.lon}")
    return Located(loc.lat, loc.lon, loc.matched_address or address,
                   f"{loc.county}, {loc.state}" if loc.county else "", loc.tz, loc.method)


def warnings(snap: Snapshot, lat: float, lon: float, window: LocalDay) -> tuple[list[Warning], str | None]:
    """NWS warnings that covered the point during the period: the event list only (the one-day report also reads each
    bulletin's text, which a month of events would turn into dozens of requests)."""
    sd = (window.start_utc - nws.LOOKBACK).date().isoformat()
    ed = (window.end_utc + timedelta(days=1)).date().isoformat()
    try:
        data = snap.fetch_json("iem_vtec_bypoint", f"{nws.IEM}/json/vtec_events_bypoint.py",
                               {"lat": f"{lat:.4f}", "lon": f"{lon:.4f}", "sdate": sd, "edate": ed})
    except (SourceUnavailable, ValueError) as e:
        return [], f"NWS warning archive: {e}"
    out = []
    for ev in data.get("events", []):
        issue, expire = nws._utc(ev["issue"]), nws._utc(ev["expire"])
        if expire > window.start_utc and issue < window.end_utc:
            out.append(Warning(ev["name"], f"NWS {ev['wfo']}", issue, expire))
    return out, None


def gather(order: dict, root: Path) -> Period:
    start, end = date.fromisoformat(order["loss_date"]), date.fromisoformat(order["end_date"])
    snap = Snapshot.open(request_of(order["address"], start.isoformat(), end.isoformat(), order["lat"], order["lon"]),
                         root=root)
    loc = us_locate(snap, order["address"], order["lat"], order["lon"])
    first, last = local_day(start, loc.tz), local_day(end, loc.tz)
    window = LocalDay(start, loc.tz, first.start_utc, last.end_utc)
    dates = [start + timedelta(days=i) for i in range((end - start).days + 1)]
    found, note = ghcnh.collect(snap, loc.lat, loc.lon, window)
    notes = [note] if note else []
    stations = []
    for sd in found:
        st = sd.station
        hours = [Hour(o.t, temp_c=o.values.get("temperature"), wind_ms=o.values.get("wind_speed"),
                      gust_ms=o.values.get("wind_gust")) for o in sd.log_obs]
        hours += [Hour(o.peak_wind[2], gust_ms=o.peak_wind[1] * 0.514444) for o in sd.obs if o.peak_wind]

        def precip(d, sd=sd):
            pr = sd.precipitation(local_day(d, loc.tz)) if sd.obs else None
            if not pr or not pr[1]:
                return None, False
            return round(pr[0], 2), pr[2] > 0
        stations.append(StationDays(st.id, st.name, st.lat, st.lon, st.distance_mi * KM_PER_MI, st.bearing,
                                    network=sd.network, status=sd.status,
                                    days=daily(sorted(hours, key=lambda h: h.t), dates, loc.tz, precip)))
    warns, wnote = warnings(snap, loc.lat, loc.lon, window)
    if wnote:
        notes.append(wnote)
    snap.freeze()
    rid = report_id(start.isoformat(), snap, RENDER_VERSION, prefix=f"{ID_PREFIX}M")
    sources = [SourceNote(name, PUBLIC_DOMAIN, url, status_in(snap, prefix)) for name, prefix, url in SOURCES]
    return Period("us", rid, start, end, Place(loc.input_address, loc.matched_address, loc.lat, loc.lon, loc.tz),
                  stations, warns, sources, notes)


def shell(cfg, lang: str, title: str, body: str, *, url: str = "", index: bool = False, description: str = "",
          map_assets: bool = False, refresh: int | None = None, alt: dict | None = None, jsonld: list | None = None):
    return HTMLResponse(us_site.layout(title, body, refresh, description=description, map_assets=map_assets, url=url,
                                       index=index, jsonld=jsonld))


def price_text(cents: int, lang: str) -> str:
    return f"${cents // 100}.{cents % 100:02d}"


USES = {"en": (
    ("Weather delays on a job site", "Contractors, owners, construction attorneys",
     "AIA A201 asks a contractor to show the weather was abnormal, and public specs often count days with 0.10 in of "
     "rain or more. Get each day at the nearest NOAA stations, with those days counted for you."),
    ("Which storm damaged the roof?", "Homeowners, roofers, public adjusters",
     "When nobody knows the date, read the weeks before the damage was found: the gusts and the storm warnings of "
     "every day, so the claim can name the right one."),
    ("Water damage that built up", "Property managers, landlords, tenants",
     "A leak or water coming in after a wet spell: the rain of every day of the spell, not only the day the damage "
     "was found."),
    ("Freezing nights during the work", "Concrete and roofing contractors, owners",
     "Nights below 32 °F during a pour or a roofing job, for a warranty question or a dispute over who pays for the "
     "repair."),
)}

OTHERS = {"en": (
    ("NOAA's free records", "Free, your time",
     "Raw tables station by station: you find the right stations, read the codes and count the days yourself."),
    ("Storm-history services", "Per report or by subscription",
     "Mostly hail and storm events for roofers; rarely every day of a period at the nearest stations."),
    ("A forensic meteorologist", "Much more, days or weeks",
     "An expert's opinion and testimony, for a case that goes to court."),
)}

STORY = {"en": "Spring storms in Omaha, with the April 26, 2024 tornadoes"}

SPEC = Spec(market="us", langs=("en",), paths={"en": PATH}, min_date=MIN_DATE, units=IMPERIAL, locate=locate,
            gather=gather, shell=shell, price_text=price_text, report_langs=("en",), warnings=True,
            terms={"en": "/terms"}, single={"en": "/"},
            single_price=lambda cfg, lang: price_text(cfg.price_cents("us"), lang),
            sources="NOAA GHCNh station records and National Weather Service warnings, public domain",
            lat_ph="39.16955", lon_ph="-86.53493", uses=USES, others=OTHERS, story=STORY,
            source_names="NOAA · National Weather Service")

