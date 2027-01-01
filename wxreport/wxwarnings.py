"""Official weather warnings in force now, for the /warnings page: NWS for the US, MeteoAlarm for Europe.

Sources (both free, no key):
- US: api.weather.gov/alerts/active (NWS, public domain). Marine-only products and statements are left out.
- Europe: MeteoAlarm's per-country JSON feeds (feeds.meteoalarm.org/api/v1/warnings/feeds-<country>), which list
  every warning issued, today's and the coming days'. The Dutch and Israeli feeds carry a polygon for every area
  (30+ MB and 6 MB), so those two come from the light Atom feed instead, which lists only the current warnings. MeteoAlarm's terms (CC BY 4.0 equivalent plus their own conditions) ask redistributors to name
  "EUMETNET – MeteoAlarm" (or the national service for one country), show the issue time, link to meteoalarm.org,
  carry their disclaimer and not change the warnings. Commercial use is still to be confirmed with MeteoAlarm.

This is side information next to the historical reports, not a forecast product of our own: every warning is shown
as issued, with its issuer and times. Warnings whose end time has passed are kept for ENDED_KEEP so the page can
offer the record of what actually happened ("Ended" view): that is where the historical report fits.

A background thread refreshes everything every REFRESH seconds and writes data_dir/warnings.json, so a restart
shows the last state at once.
"""
import gzip
import json
import logging
import math
import re
import threading
import time
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path

import requests

from .usmap import UA, ZoneShapes, svg_path

log = logging.getLogger(__name__)

REFRESH = 15 * 60
US_REFRESH = 5 * 60      # many US warnings (tornado, thunderstorm) last less than an hour
ENDED_KEEP = timedelta(days=3)
NWS_URL = "https://api.weather.gov/alerts/active?status=actual&message_type=alert,update"
# The last days' alerts, for the Ended view: the active feed drops a warning once it ends, so warnings that ended
# while the server was not watching (a deploy, a fresh data folder) would otherwise never show as ended.
NWS_HISTORY_URL = "https://api.weather.gov/alerts?status=actual&message_type=alert,update&region_type=land&limit=500&start={}"
NWS_HISTORY_EVERY = timedelta(hours=1)
JSON_URL = "https://feeds.meteoalarm.org/api/v1/warnings/feeds-{}"
ATOM_URL = "https://feeds.meteoalarm.org/feeds/meteoalarm-legacy-atom-{}"
ATOM_ONLY = {"netherlands", "israel"}
ATOM = {"a": "http://www.w3.org/2005/Atom", "cap": "urn:oasis:names:tc:emergency:cap:1.2"}

# MeteoAlarm feed slug → (ISO code, English name, French name, the national service that issues the warnings)
COUNTRIES = {
    "austria": ("AT", "Austria", "Autriche", "GeoSphere Austria"),
    "belgium": ("BE", "Belgium", "Belgique", "Royal Meteorological Institute of Belgium"),
    "bosnia-herzegovina": ("BA", "Bosnia and Herzegovina", "Bosnie-Herzégovine", "FHMZ BiH"),
    "bulgaria": ("BG", "Bulgaria", "Bulgarie", "NIMH Bulgaria"),
    "croatia": ("HR", "Croatia", "Croatie", "DHMZ Croatia"),
    "cyprus": ("CY", "Cyprus", "Chypre", "Cyprus Department of Meteorology"),
    "czechia": ("CZ", "Czechia", "Tchéquie", "CHMI"),
    "denmark": ("DK", "Denmark", "Danemark", "DMI"),
    "estonia": ("EE", "Estonia", "Estonie", "Estonian Environment Agency"),
    "finland": ("FI", "Finland", "Finlande", "Finnish Meteorological Institute"),
    "france": ("FR", "France", "France", "Météo-France"),
    "germany": ("DE", "Germany", "Allemagne", "Deutscher Wetterdienst"),
    "greece": ("GR", "Greece", "Grèce", "Hellenic National Meteorological Service"),
    "hungary": ("HU", "Hungary", "Hongrie", "HungaroMet"),
    "iceland": ("IS", "Iceland", "Islande", "Icelandic Meteorological Office"),
    "ireland": ("IE", "Ireland", "Irlande", "Met Éireann"),
    "israel": ("IL", "Israel", "Israël", "Israel Meteorological Service"),
    "italy": ("IT", "Italy", "Italie", "Aeronautica Militare"),
    "latvia": ("LV", "Latvia", "Lettonie", "LVĢMC"),
    "lithuania": ("LT", "Lithuania", "Lituanie", "Lithuanian Hydrometeorological Service"),
    "luxembourg": ("LU", "Luxembourg", "Luxembourg", "MeteoLux"),
    "malta": ("MT", "Malta", "Malte", "Malta Meteorological Office"),
    "moldova": ("MD", "Moldova", "Moldavie", "State Hydrometeorological Service of Moldova"),
    "montenegro": ("ME", "Montenegro", "Monténégro", "IHMS Montenegro"),
    "netherlands": ("NL", "Netherlands", "Pays-Bas", "KNMI"),
    "norway": ("NO", "Norway", "Norvège", "MET Norway"),
    "poland": ("PL", "Poland", "Pologne", "IMGW-PIB"),
    "portugal": ("PT", "Portugal", "Portugal", "IPMA"),
    "republic-of-north-macedonia": ("MK", "North Macedonia", "Macédoine du Nord", "UHMR North Macedonia"),
    "romania": ("RO", "Romania", "Roumanie", "Meteo Romania (ANM)"),
    "serbia": ("RS", "Serbia", "Serbie", "RHMSS Serbia"),
    "slovakia": ("SK", "Slovakia", "Slovaquie", "SHMÚ"),
    "slovenia": ("SI", "Slovenia", "Slovénie", "ARSO"),
    "spain": ("ES", "Spain", "Espagne", "AEMET"),
    "sweden": ("SE", "Sweden", "Suède", "SMHI"),
    "switzerland": ("CH", "Switzerland", "Suisse", "MeteoSwiss"),
    "united-kingdom": ("GB", "United Kingdom", "Royaume-Uni", "Met Office"),
}

STATES = {"AL": "Alabama", "AK": "Alaska", "AZ": "Arizona", "AR": "Arkansas", "CA": "California", "CO": "Colorado",
          "CT": "Connecticut", "DE": "Delaware", "DC": "District of Columbia", "FL": "Florida", "GA": "Georgia",
          "HI": "Hawaii", "ID": "Idaho", "IL": "Illinois", "IN": "Indiana", "IA": "Iowa", "KS": "Kansas",
          "KY": "Kentucky", "LA": "Louisiana", "ME": "Maine", "MD": "Maryland", "MA": "Massachusetts", "MI": "Michigan",
          "MN": "Minnesota", "MS": "Mississippi", "MO": "Missouri", "MT": "Montana", "NE": "Nebraska", "NV": "Nevada",
          "NH": "New Hampshire", "NJ": "New Jersey", "NM": "New Mexico", "NY": "New York", "NC": "North Carolina",
          "ND": "North Dakota", "OH": "Ohio", "OK": "Oklahoma", "OR": "Oregon", "PA": "Pennsylvania",
          "RI": "Rhode Island", "SC": "South Carolina", "SD": "South Dakota", "TN": "Tennessee", "TX": "Texas",
          "UT": "Utah", "VT": "Vermont", "VA": "Virginia", "WA": "Washington", "WV": "West Virginia",
          "WI": "Wisconsin", "WY": "Wyoming", "PR": "Puerto Rico", "VI": "U.S. Virgin Islands", "GU": "Guam",
          "AS": "American Samoa", "MP": "Northern Mariana Islands"}

LEVELS = {"yellow": 2, "orange": 3, "red": 4}
HAZARDS = ("wind", "rain", "storm", "snow", "cold", "heat", "flood", "coastal", "fog", "fire", "other")

# Products that only concern boats, beaches or the sea: not useful next to a property report.
MARINE = re.compile(r"small craft|gale|^storm warning$|^storm watch$|hurricane force wind|heavy freezing spray|"
                    r"hazardous seas|brisk wind|rip current|marine|low water|lake wind|beach hazards|tsunami", re.I)
NWS_HAZARD = [("tornado", "storm"), ("thunderstorm", "storm"), ("hail", "storm"), ("extreme wind", "wind"),
              ("wind", "wind"), ("blizzard", "snow"), ("ice storm", "snow"), ("winter", "snow"), ("snow", "snow"),
              ("freezing rain", "snow"), ("freezing fog", "fog"), ("freeze", "cold"), ("frost", "cold"),
              ("cold", "cold"), ("chill", "cold"), ("heat", "heat"), ("flood", "flood"), ("hydrologic", "flood"),
              ("surf", "coastal"), ("coastal", "coastal"), ("storm surge", "coastal"), ("dense fog", "fog"),
              ("fog", "fog"), ("smoke", "fire"), ("fire", "fire"), ("red flag", "fire"), ("dust", "wind"),
              ("rain", "rain"), ("hurricane", "wind"), ("tropical storm", "wind")]
MA_HAZARD = {"wind": "wind", "snow-ice": "snow", "thunderstorm": "storm", "fog": "fog", "high-temperature": "heat",
             "low-temperature": "cold", "coastalevent": "coastal", "forest-fire": "fire", "forestfire": "fire",
             "avalanches": "snow", "rain": "rain", "flooding": "flood", "rain-flood": "flood"}


def iso(s: str | None) -> str | None:
    """Any ISO 8601 time → UTC 'YYYY-MM-DDTHH:MM:SSZ' (None stays None)."""
    if not s:
        return None
    d = datetime.fromisoformat(s.replace("Z", "+00:00"))
    return d.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def nws_hazard(event: str) -> str:
    e = event.lower()
    return next((h for k, h in NWS_HAZARD if k in e), "other")


def nws_level(event: str, severity: str) -> int:
    """NWS has no colours: Advisory and Watch → 2, Warning → 3, an Extreme-severity product (or an Emergency) → 4."""
    if severity == "Extreme" or "Emergency" in event:
        return 4
    return 3 if "Warning" in event else 2

NWS_PART = re.compile(r"\*\s*(WHAT|IMPACTS)\.\.\.(.*?)(?=\n\s*\*|\Z)", re.S)


def summary(text: str | None, nws: bool = False, limit: int = 300) -> str:
    """The issuer's own words, shortened for the list: for NWS the WHAT and IMPACTS paragraphs, else the description."""
    text = text or ""
    if nws and (parts := NWS_PART.findall(text)):
        text = " ".join(body for _k, body in parts)
    text = " ".join(text.split())
    return text if len(text) <= limit else text[:limit].rsplit(" ", 1)[0] + "…"


def _first(p: dict, name: str) -> str:
    return ((p.get("parameters") or {}).get(name) or [""])[0]


def nws_extra(f: dict) -> dict:
    """What a storm page adds to an alert: the outline the NWS drew (tornado, thunderstorm, flash flood warnings), as
    [lat, lon] points, and the gust (mph) and hail (inches) it warns of."""
    out, g = {}, f.get("geometry") or {}
    if g.get("type") == "Polygon" and g.get("coordinates"):
        out["shape"] = [[round(lat, 3), round(lon, 3)] for lon, lat in g["coordinates"][0]]
    if m := re.search(r"\d+", _first(f["properties"], "maxWindGust")):
        out["gust"] = int(m.group())
    if (m := re.search(r"\d*\.?\d+", _first(f["properties"], "maxHailSize"))) and float(m.group()) > 0:
        out["hail"] = m.group()
    return out


def parse_nws(data: dict) -> list[dict]:
    """api.weather.gov alerts GeoJSON → one row per warning and state (a multi-state warning lists in each)."""
    out = []
    for f in data.get("features", []):
        p = f.get("properties") or {}
        event = p.get("event") or ""
        if (p.get("status") != "Actual" or p.get("messageType") == "Cancel" or MARINE.search(event)
                or event.endswith("Statement") or event.startswith("Test")):
            continue
        ugc = (p.get("geocode") or {}).get("UGC") or []
        # UGC codes: SSCnnn (county) or SSZnnn (zone). Marine zones use their own two-letter prefixes (PZ, AM...),
        # which are not states, so they fall out here.
        zones = sorted({z for z in ugc if len(z) == 6 and z[2] in "CZ" and z[:2] in STATES})
        states = sorted({z[:2] for z in zones})
        if not states:
            continue
        ends = iso(p.get("ends") or p.get("expires"))
        awips = ((p.get("parameters") or {}).get("AWIPSidentifier") or [""])[0]   # e.g. FLWBOX: product + office
        office = f"https://www.weather.gov/{awips[3:].lower()}" if len(awips) == 6 else "https://www.weather.gov/"
        for st in states:
            out.append({
                "id": f"{p.get('id', '')}#{st}", "tab": "us", "region": st, "region_name": STATES[st],
                "area": "; ".join(a for a in (p.get("areaDesc") or "").split("; ") if a)[:400],
                "haz": nws_hazard(event), "level": nws_level(event, p.get("severity") or ""), "title": event,
                "onset": iso(p.get("onset") or p.get("effective")), "ends": ends, "sent": iso(p.get("sent")),
                "sender": p.get("senderName") or "National Weather Service",
                "zones": [z for z in zones if z.startswith(st)],
                "text": summary(p.get("description"), nws=True),
                # The zone's forecast page shows each hazard in force there, with a link to its full text.
                "url": f"https://forecast.weather.gov/MapClick.php?zoneid={zz[0]}"
                       if (zz := [z for z in zones if z.startswith(st) and z[2] == "Z"]) else office,
            } | nws_extra(f))
    return out


def nws_ended(pages: list[dict], now: datetime) -> list[dict]:
    """NWS alert history → the warnings that have ended. Each update names the messages it replaces ("references"),
    so only the last message of each warning is kept; a warning whose last message is a cancellation is dropped."""
    feats = [f for d in pages for f in d.get("features", [])]
    replaced = {ref.get("identifier") for f in feats for ref in (f.get("properties") or {}).get("references") or []}
    last = [f for f in feats if (f.get("properties") or {}).get("id") not in replaced]
    nowz = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    return [r for r in parse_nws({"features": last}) if r["ends"] and r["ends"] < nowz]


# -- European country maps (static/warnings/eu/<ISO>.json, built by scripts/warning-maps/build-eu-areas.mjs) -------
EU_MAPS = Path(__file__).parent / "static" / "warnings"


@lru_cache(maxsize=1)
def eu_aliases() -> dict:
    """"NUTS3:BG311" → the MeteoAlarm (EMMA_ID) areas it stands for."""
    f = EU_MAPS / "eu-aliases.json"
    return json.loads(f.read_text()) if f.exists() else {}


@lru_cache(maxsize=64)
def eu_transform(iso: str) -> dict | None:
    f = EU_MAPS / "eu" / f"{iso}.json"
    return json.loads(f.read_text()).get("tf") if f.exists() else None


def eu_codes(geocodes: list[dict]) -> list[str]:
    """CAP geocodes → the MeteoAlarm areas drawn on the country map."""
    out = []
    for g in geocodes or []:
        name, value = (g.get("valueName") or "").strip(), (g.get("value") or "").strip()
        for code in ([value] if name == "EMMA_ID" else eu_aliases().get(f"{name}:{value}", [])):
            if code and code not in out:
                out.append(code)
    return out


def eu_area_path(iso: str, polygons: list[str] | None) -> str:
    """CAP polygons ("lat,lon lat,lon ...") → an SVG path on the country map, for services that send shapes, not codes."""
    tf = eu_transform(iso)
    if not tf or not polygons:
        return ""
    def project(lon, lat):
        y = math.degrees(math.log(math.tan(math.pi / 4 + math.radians(max(-85, min(85, lat))) / 2)))
        return tf["k"] * lon + tf["tx"], -tf["k"] * y + tf["ty"]
    rings = []
    for poly in polygons if isinstance(polygons, list) else [polygons]:
        try:
            ring = [(float(lon), float(lat)) for lat, lon in (p.split(",") for p in str(poly).split())]
        except ValueError:
            continue
        if len(ring) >= 3:
            rings.append([list(c) for c in ring])
    return svg_path({"type": "MultiPolygon", "coordinates": [[r] for r in rings]}, project) if rings else ""


TITLE = re.compile(r"^(Green|Yellow|Orange|Red)\s+(.+?)\s+Warning\b", re.I)


def parse_atom(xml: bytes | str, slug: str) -> list[dict]:
    """One MeteoAlarm country Atom feed → rows. Green ("no warning") entries are left out."""
    code, name_en, _name_fr, service = COUNTRIES[slug]
    root = ET.fromstring(xml)
    out = {}
    for e in root.findall("a:entry", ATOM):
        title = e.findtext("a:title", "", ATOM)
        m = TITLE.match(title)
        if not m or (lvl := LEVELS.get(m.group(1).lower())) is None:
            continue
        kind = m.group(2).strip().lower()
        if e.findtext("cap:status", "Actual", ATOM) != "Actual":
            continue
        area = e.findtext("cap:areaDesc", "", ATOM).strip()
        onset = iso(e.findtext("cap:onset", None, ATOM) or e.findtext("cap:effective", None, ATOM))
        ends = iso(e.findtext("cap:expires", None, ATOM))
        haz = MA_HAZARD.get(kind, "other")
        link = f"https://meteoalarm.org/en/live/region/{code}"   # the feed's own geocode links don't open a page
        key = (area, haz, onset, ends)
        row = {"id": e.findtext("cap:identifier", "", ATOM) or e.findtext("a:id", "", ATOM), "tab": "eu",
               "region": code, "region_name": name_en, "area": area, "haz": haz, "level": lvl,
               "title": f"{m.group(1).title()} {kind.replace('-', ' ').replace('coastalevent', 'coastal event')} warning",
               "onset": onset, "ends": ends, "sent": iso(e.findtext("cap:sent", None, ATOM)), "sender": service,
               # <cap:geocode> holds <valueName> and <value> in the feed's default (Atom) namespace
               "zones": eu_codes([{"valueName": g.findtext("a:valueName", "", ATOM) or g.findtext("cap:valueName", "", ATOM),
                                   "value": g.findtext("a:value", "", ATOM) or g.findtext("cap:value", "", ATOM)}
                                  for g in e.findall("cap:geocode", ATOM)]), "poly": "",
               "text": "", "url": link}
        if key not in out or out[key]["level"] < lvl:   # the same spell listed twice: keep the higher level
            out[key] = row
    return list(out.values())


def parse_json(data: dict, slug: str) -> list[dict]:
    """One MeteoAlarm country JSON feed (CAP alerts) → rows, one per warning and area, in English where the issuer
    provides it. Green (level 1, "no warning") and non-actual messages are left out."""
    code, name_en, _name_fr, service = COUNTRIES[slug]
    out = {}
    for w in data.get("warnings", []):
        alert = w.get("alert") or {}
        if alert.get("status", "Actual") != "Actual" or alert.get("msgType") == "Cancel":
            continue
        infos = alert.get("info") or []
        info = next((i for i in infos if (i.get("language") or "").lower().startswith("en")), infos[0] if infos else None)
        if not info:
            continue
        params = {p.get("valueName"): p.get("value", "") for p in info.get("parameter") or []}
        try:
            lvl = int(params.get("awareness_level", "").split(";")[0])
        except ValueError:
            continue
        if lvl < 2:
            continue
        kind = (params.get("awareness_type", "").split(";")[1:] or ["other"])[0].strip().lower()
        haz = MA_HAZARD.get(kind, "other")
        onset, ends = iso(info.get("onset") or info.get("effective")), iso(info.get("expires"))
        # The issuer's French and Dutch texts where it sends them (Belgium does), for the Belgian site's pages.
        loc, names = {}, {}
        en_areas = [(a.get("areaDesc") or "").strip() for a in info.get("area") or []]
        for i in infos:
            lg = (i.get("language") or "")[:2].lower()
            if lg in ("fr", "nl") and lg not in loc and i.get("description"):
                web_l = (i.get("web") or "").strip()
                loc[lg] = {"text": summary(i.get("description")), "url": web_l if web_l.startswith("http") else ""}
                local = [(a.get("areaDesc") or "").strip() for a in i.get("area") or []]
                if len(local) == len(en_areas):   # the same areas in the same order, named in that language
                    names[lg] = dict(zip(en_areas, local))
        colour = {2: "Yellow", 3: "Orange", 4: "Red"}.get(lvl, "Yellow")
        title = f"{colour} {kind.replace('-', ' ').replace('coastalevent', 'coastal event')} warning"
        for area in info.get("area") or []:
            name = (area.get("areaDesc") or "").strip()
            key = (name, haz, onset, ends)
            row = {"id": f"{alert.get('identifier', '')}#{name}", "tab": "eu", "region": code, "region_name": name_en,
                   "area": name, "haz": haz, "level": lvl, "title": title, "onset": onset, "ends": ends,
                   "sent": iso(alert.get("sent")), "sender": info.get("senderName") or service,
                   "zones": eu_codes(area.get("geocode")), "poly": "" if eu_codes(area.get("geocode")) else eu_area_path(code, area.get("polygon")),
                   "text": summary(info.get("description")),
                   # The issuing service's own warnings page (CAP "web"), else MeteoAlarm's country page.
                   "url": web if (web := (info.get("web") or "").strip()).startswith("http") and web.rstrip("/") != "https://meteoalarm.org"
                   else f"https://meteoalarm.org/en/live/region/{code}"}
            if loc:
                row["loc"] = {lg: {**v, "area": names.get(lg, {}).get(name, name)} for lg, v in loc.items()}
            if key not in out or out[key]["level"] < lvl:
                out[key] = row
    return list(out.values())


def keep_ended(r: dict) -> bool:
    """Ended warnings are kept where a report can follow: every US one, and in Europe France's and Belgium's (the
    French and Belgian reports) plus the orange and red ones elsewhere. MeteoAlarm feeds keep days of expired yellow warnings, which would only
    bury the useful ones."""
    return r["tab"] == "us" or r["region"] in ("FR", "BE") or r["level"] >= 3


def by_end(rows: list[dict], now: datetime) -> tuple[list[dict], list[dict]]:
    stamp = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    return [r for r in rows if not r["ends"] or r["ends"] > stamp], [r for r in rows if r["ends"] and r["ends"] <= stamp]


class Warnings:
    """The current state, its JSON for the page, and the refresh loop."""

    def __init__(self, data_dir: Path, session: requests.Session | None = None):
        self.file = data_dir / "warnings.json"
        self.session = session or requests.Session()
        self.zones = ZoneShapes(data_dir / "warning_zones", self.session)
        self.lock = threading.Lock()
        self.state = {"updated": None, "changed": None, "us": {"ok": None, "active": [], "ended": []},
                      "eu": {"ok": None, "active": [], "ended": [], "countries": {}}}
        self._payloads: dict[tuple[str, str], tuple[str, bytes]] = {}    # (tab, region) → JSON, gzipped JSON
        self._history_at: datetime | None = None
        if self.file.exists():
            try:
                self.state = json.loads(self.file.read_text())
            except ValueError:
                log.warning("warnings: %s unreadable, starting empty", self.file)
        for tab in ("us", "eu"):   # rows saved before the links changed: point them at a page that opens
            for r in self.state[tab]["active"] + self.state[tab]["ended"]:
                r.setdefault("text", "")
                if r.get("url", "").startswith("https://alerts.weather.gov/search"):
                    r["url"] = "https://www.weather.gov/"
                elif r.get("url", "").startswith("https://meteoalarm.org?geocode=") or r.get("url") == "https://meteoalarm.org":
                    r["url"] = f"https://meteoalarm.org/en/live/region/{r['region']}"

    # -- fetching ---------------------------------------------------------------------------------------------
    def _get(self, url: str, accept: str) -> requests.Response:
        r = self.session.get(url, timeout=45, headers={"User-Agent": UA, "Accept": accept})
        r.raise_for_status()
        return r

    def fetch_us(self) -> list[dict]:
        return parse_nws(self._get(NWS_URL, "application/geo+json").json())

    def fetch_us_ended(self, now: datetime, max_pages: int = 12) -> list[dict]:
        url = NWS_HISTORY_URL.format((now - ENDED_KEEP).strftime("%Y-%m-%dT%H:%M:%SZ"))
        pages = []
        while url and len(pages) < max_pages:
            d = self._get(url, "application/geo+json").json()
            pages.append(d)
            url = (d.get("pagination") or {}).get("next") if d.get("features") else None
        return nws_ended(pages, now)

    def fetch_eu(self) -> tuple[list[dict], dict]:
        """All countries in parallel. A country whose feed fails keeps its previous warnings, marked stale."""
        def one(slug):
            try:
                if slug in ATOM_ONLY:
                    return slug, parse_atom(self._get(ATOM_URL.format(slug), "*/*").content, slug)
                return slug, parse_json(self._get(JSON_URL.format(slug), "application/json").json(), slug)
            except (requests.RequestException, ET.ParseError, ValueError, KeyError, IndexError):
                log.warning("warnings: MeteoAlarm %s unavailable", slug)
                return slug, None
        rows, status = [], {}
        with ThreadPoolExecutor(6) as pool:
            for slug, got in pool.map(one, COUNTRIES):
                code = COUNTRIES[slug][0]
                if got is None:
                    status[code] = "stale"
                    rows += [r for r in self.state["eu"]["active"] if r["region"] == code]
                else:
                    status[code] = "ok"
                    rows += got
        return rows, status

    # -- state ----------------------------------------------------------------------------------------------------
    def merge(self, tab: str, fresh: list[dict] | None, now: datetime, history: list[dict] | None = None) -> None:
        """New warnings replace the active list. Warnings past their end time (whether still in the feed or gone
        from it) move to 'ended' for ENDED_KEEP. A warning that left the feed before its end time was cancelled or
        replaced, so it is dropped, not shown as ended."""
        old = self.state[tab]
        if fresh is None:
            old["ok"] = False
            fresh = old["active"]
        else:
            old["ok"] = True
            old["checked"] = now.strftime("%Y-%m-%dT%H:%M:%SZ")
        active, ended_now = by_end(fresh, now)
        _, ended_prev = by_end(old["active"], now)   # left the feed after their end time
        keep_from = (now - ENDED_KEEP).strftime("%Y-%m-%dT%H:%M:%SZ")
        live = {r["id"] for r in active}
        ended = {r["id"]: r for r in (history or []) + old.get("ended", []) + ended_prev + ended_now
                 if r["ends"] >= keep_from and keep_ended(r) and r["id"] not in live}
        old["active"] = sorted(active, key=lambda r: (-r["level"], r["onset"] or "", r["region"]))
        old["ended"] = sorted(ended.values(), key=lambda r: r["ends"], reverse=True)

    def signature(self) -> tuple:
        """What a reader sees: the warnings in force and their level and end. 'changed' (the sitemap's lastmod) moves
        only when this does, not on every 15-minute fetch."""
        return tuple(sorted((r["id"], r["level"], r["ends"] or "") for tab in ("us", "eu")
                            for r in self.state[tab]["active"]))

    def refresh(self, now: datetime | None = None, europe: bool = True) -> dict:
        """Read the feeds again. europe=False: the US only, between two full rounds."""
        now = now or datetime.now(timezone.utc)
        try:
            us = self.fetch_us()
        except (requests.RequestException, ValueError):
            log.warning("warnings: NWS unavailable")
            us = None
        eu, status = self.fetch_eu() if europe else (None, None)
        history = None
        if self._history_at is None or now - self._history_at >= NWS_HISTORY_EVERY:
            try:
                history = self.fetch_us_ended(now)
                self._history_at = now
            except (requests.RequestException, ValueError):
                log.warning("warnings: NWS alert history unavailable")
        with self.lock:
            before = self.signature()
            self.merge("us", us, now, history)
            if europe:
                self.merge("eu", eu, now)
                self.state["eu"]["countries"] = status
            stamp = now.strftime("%Y-%m-%dT%H:%M:%SZ")
            if europe:                                 # the time the warnings pages give for both maps
                self.state["updated"] = stamp
            if self.signature() != before or not self.state.get("changed"):
                self.state["changed"] = stamp
            self._payloads = {}
        for r in self.state["us"]["active"] + self.state["us"]["ended"]:   # shapes for new zones, cached on disk
            for z in r["zones"]:
                self.zones.get(z)
        self.file.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.file.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.state, ensure_ascii=False))
        tmp.replace(self.file)
        with self.lock:
            self._payloads = {}
        return {"us": len(self.state["us"]["active"]), "eu": len(self.state["eu"]["active"])}

    def payload_gz(self, tab: str = "", region: str = "") -> bytes:
        """The payload, gzipped once per refresh (about a tenth of the size)."""
        return self._built(tab, region)[1]

    def payload(self, tab: str = "", region: str = "") -> str:
        """What a page draws: one tab's warnings (both when empty), or one country's or state's, and the SVG path of
        every US zone they name. A country alone is a few kB; everything is over half a megabyte, even gzipped."""
        return self._built(tab, region)[0]

    def _built(self, tab: str, region: str) -> tuple[str, bytes]:
        with self.lock:
            if (tab, region) not in self._payloads:
                out, zones = {"updated": self.state["updated"]}, {}
                for t in ("us", "eu"):
                    rows = {k: [r for r in self.state[t][k] if not region or r["region"] == region]
                            if not tab or t == tab else [] for k in ("active", "ended")}
                    if t == "us":                      # outlines are for the storm pages (markets/us/live.py)
                        rows = {k: [{f: x for f, x in r.items() if f != "shape"} for r in v] for k, v in rows.items()}
                    if tab == "eu" and not region:     # warning shapes are drawn on a country's own map only
                        rows = {k: [{f: x for f, x in r.items() if f != "poly"} for r in v] for k, v in rows.items()}
                    out[t] = self.state[t] | rows
                if not region:                         # the US map's zones; a state's page has no map
                    for r in out["us"]["active"] + out["us"]["ended"]:
                        for z in r["zones"]:
                            if z not in zones and (d := self.zones.get(z, fetch=False)):
                                zones[z] = d
                body = json.dumps(out | {"zones": zones}, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
                self._payloads[tab, region] = body, gzip.compress(body.encode(), 6)
            return self._payloads[tab, region]

    def start(self) -> threading.Thread:
        def loop():
            europe_at = None
            while True:
                due = europe_at is None or time.monotonic() - europe_at >= REFRESH - US_REFRESH / 2
                if due:
                    europe_at = time.monotonic()
                try:
                    log.info("warnings: %s", self.refresh(europe=due))
                except Exception:  # noqa: BLE001 — a source down or a bad feed: the next tick retries
                    log.exception("warnings refresh failed")
                time.sleep(US_REFRESH)
        t = threading.Thread(target=loop, name="warnings", daemon=True)
        t.start()
        return t
