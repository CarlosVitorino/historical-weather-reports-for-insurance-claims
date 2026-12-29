"""Belgian addresses, from the three regions' official address services (no key, free reuse).

- Flanders (and Brussels streets): Digitaal Vlaanderen's Geolocation API, geo.api.vlaanderen.be/geolocation/v4
  (Location: search and reverse; Suggestion: as-you-type). Modellicentie Gratis Hergebruik.
- Brussels house numbers: Paradigm's UrbIS localisation service, geoservices.irisnet.be/localization. CC0.
- Wallonia: the SPW's ICAR geocoder, geoservices.wallonie.be/geocodeWS (searchAll, revgeocode). Free reuse.

The postcode says which region an address is in (1000-1299 Brussels; 1300-1499 and 4000-7999 Wallonia; the rest
Flanders); without one every service is asked and the most exact match wins. A map pin needs no address at all.
"""
import json
import re
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from functools import lru_cache
from math import log, pi, radians, tan

import requests

from ...assets import STATIC
from ...geo import point_in_polygon
from ...snapshot import USER_AGENT, Snapshot, SourceUnavailable
from . import TZ

VL = "https://geo.api.vlaanderen.be/geolocation/v4"
BXL = "https://geoservices.irisnet.be/localization/Rest/Localize/getaddresses"
WAL = "https://geoservices.wallonie.be/geocodeWS"
ATTRIBUTION = "Adresses : Digitaal Vlaanderen, Paradigm (UrbIS), SPW (ICAR)"


class AddressNotFound(Exception):
    pass


@dataclass(frozen=True)
class Location:
    input_address: str
    matched_address: str | None
    lat: float
    lon: float
    city: str | None
    postcode: str | None
    region: str | None          # "vl" | "bxl" | "wal"
    method: str                 # "vl" | "bxl" | "wal" | "pin"
    tz: str = TZ

    @property
    def commune(self) -> str:
        return f"{self.postcode} {self.city}" if self.city and self.postcode else (self.city or "")


# -- inside Belgium: the provinces of the warnings page's map (MeteoAlarm areas, static/warnings/eu/BE.json) -----
@lru_cache(maxsize=1)
def _provinces() -> list[list[tuple[float, float]]]:
    d = json.loads((STATIC / "warnings" / "eu" / "BE.json").read_text())
    k, tx, ty = d["tf"]["k"], d["tf"]["tx"], d["tf"]["ty"]
    polys = []
    for a in d["areas"]:
        for ring in re.findall(r"M([^MZ]+)Z?", a["d"]):
            pts = [tuple(map(float, p.split(","))) for p in re.findall(r"-?[\d.]+,-?[\d.]+", ring)]
            polys.append([(x, y) for x, y in pts])
    return [[(_lat(y, k, ty), (x - tx) / k) for x, y in poly] for poly in polys]


def _merc(lat: float) -> float:
    return log(tan(pi / 4 + radians(lat) / 2)) * 180 / pi


def _lat(y: float, k: float, ty: float) -> float:
    from math import atan, exp
    m = (ty - y) / k
    return (2 * atan(exp(radians(m))) - pi / 2) * 180 / pi


def in_belgium(lat: float, lon: float) -> bool:
    if not (49.45 <= lat <= 51.55 and 2.5 <= lon <= 6.45):
        return False
    # the outlines are simplified: a point within ~1 km of the border counts (the stations and map work the same)
    return any(point_in_polygon(lat + dy, lon + dx, poly) for poly in _provinces()
               for dy, dx in ((0, 0), (0.008, 0), (-0.008, 0), (0, 0.012), (0, -0.012)))


def region_of(postcode: str | None) -> str | None:
    if not postcode or not postcode.isdigit():
        return None
    n = int(postcode)
    if 1000 <= n <= 1299:
        return "bxl"
    if 1300 <= n <= 1499 or 4000 <= n <= 7999:
        return "wal"
    return "vl" if 1500 <= n <= 9999 else None


def _postcode(q: str) -> str | None:
    m = re.search(r"\b([1-9]\d{3})\b", q)
    return m.group(1) if m else None


# -- the three services, each → [{label, lat, lon, city, postcode, exact, region}] -------------------------------
def _vl(rows: dict) -> list[dict]:
    out = []
    for r in rows.get("LocationResult") or []:
        loc = r.get("Location") or {}
        if "Lat_WGS84" not in loc:
            continue
        pc = r.get("Zipcode")
        out.append({"label": r.get("FormattedAddress"), "lat": loc["Lat_WGS84"], "lon": loc["Lon_WGS84"],
                    "city": r.get("Municipality"), "postcode": pc, "exact": bool(r.get("Housenumber")),
                    "region": region_of(pc) or "vl"})
    return out


def _bxl(rows: dict) -> list[dict]:
    out = []
    for r in rows.get("result") or []:
        a, p = r.get("address") or {}, r.get("point") or {}
        st = a.get("street") or {}
        if "x" not in p or (r.get("score") or 0) < 90:
            continue
        num = a.get("number") or ""
        label = f"{st.get('name')} {num}".strip() + f", {st.get('postCode')} {st.get('municipality')}"
        out.append({"label": label, "lat": p["y"], "lon": p["x"], "city": st.get("municipality"),
                    "postcode": st.get("postCode"), "exact": bool(num), "region": "bxl"})
    return out


def _wal(rows: dict) -> list[dict]:
    out = []
    for c in rows.get("candidates") or []:
        g = c.get("geotag") or {}
        geom = g.get("geometry") or {}
        if not geom.get("coordinates") or g.get("level", 0) < 3:     # 3: street, 4: house number
            continue
        name = g.get("name") or ""
        m = re.match(r"^(.*?)\s+(\d{4})\s+(.+)$", name)
        label = f"{m.group(1)}, {m.group(2)} {m.group(3)}" if m else name
        lon, lat = geom["coordinates"][:2]
        out.append({"label": label, "lat": lat, "lon": lon, "city": m.group(3) if m else None,
                    "postcode": m.group(2) if m else None, "exact": g.get("level") == 4, "region": "wal"})
    return out


def _vl_params(q: str, n: int) -> dict:
    return {"q": q, "c": n}


def _bxl_params(q: str) -> dict:
    return {"address": q, "language": "fr", "spatialReference": "4326"}


def _wal_params(q: str) -> dict:
    return {"address": q, "geom": "true", "crs": "EPSG:4326"}


def _order(region: str | None) -> list[str]:
    return {"bxl": ["bxl", "vl"], "wal": ["wal"], "vl": ["vl"]}.get(region, ["vl", "bxl", "wal"])


def _best(hits: list[dict]) -> dict | None:
    hits = [h for h in hits if in_belgium(h["lat"], h["lon"])]
    return next((h for h in hits if h["exact"]), hits[0] if hits else None)


def locate(snap: Snapshot, address: str, lat: float | None = None, lon: float | None = None,
           timeout: float | None = None) -> Location:
    """The report's location: the confirmed map pin if there is one, else the best address match.
    timeout: one attempt per service of at most that many seconds, for a buyer waiting on the order step (a pin's
    town is only a label there; the report retries what failed, in the same snapshot)."""
    quick = {"timeout": timeout, "retry": False} if timeout else {}
    if lat is not None and lon is not None:
        if not in_belgium(lat, lon):
            raise AddressNotFound("not in Belgium")
        near: dict = {}
        try:
            near = (_vl(snap.fetch_json("vl_reverse", f"{VL}/Location", {"latlon": f"{lat:.6f},{lon:.6f}", "c": 1},
                                   **quick))
                    or [{}])[0]
        except (SourceUnavailable, ValueError, KeyError):
            pass
        if not near:
            try:
                rows = snap.fetch_json("wal_reverse", f"{WAL}/revgeocode", {"x": f"{lon:.6f}", "y": f"{lat:.6f}",
                                                                            "crs": "EPSG:4326"}, **quick)
                c = (rows.get("candidates") or [{}])[0]
                near = {"city": (c.get("city") or {}).get("name"), "postcode": (c.get("zone") or {}).get("ident")}
            except (SourceUnavailable, ValueError, KeyError, AttributeError):
                pass
        pc = near.get("postcode")
        return Location(address, None, lat, lon, near.get("city"), pc, region_of(pc), "pin")
    q = " ".join(address.split())
    errors = 0
    for reg in _order(region_of(_postcode(q))):
        try:
            if reg == "vl":
                hits = _vl(snap.fetch_json("vl_search", f"{VL}/Location", _vl_params(q, 1), **quick))
            elif reg == "bxl":
                hits = _bxl(snap.fetch_json("bxl_search", BXL, _bxl_params(q), **quick))
            else:
                hits = _wal(snap.fetch_json("wal_search", f"{WAL}/searchAll", _wal_params(q), **quick))
        except (SourceUnavailable, ValueError, KeyError):
            errors += 1
            continue
        h = _best(hits)
        if h:
            return Location(address, h["label"], h["lat"], h["lon"], h["city"], h["postcode"], h["region"], reg)
    if errors and errors == len(_order(region_of(_postcode(q)))):
        raise SourceUnavailable("address services unavailable")
    raise AddressNotFound(address)


# -- live helpers for the order form (no snapshot) -----------------------------------------------------------------
def _get(url: str, params: dict) -> dict:
    r = requests.get(url, params=params, timeout=6, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    r.raise_for_status()
    return r.json()


def _search(reg: str, q: str, n: int) -> list[dict]:
    if reg == "vl":
        return _vl(_get(f"{VL}/Location", _vl_params(q, n)))
    if reg == "bxl":
        return _bxl(_get(BXL, _bxl_params(q)))
    return _wal(_get(f"{WAL}/searchAll", _wal_params(q)))


def suggest(q: str) -> tuple[list[dict], bool]:
    """As-you-type: the regions the text could be in, asked at once; exact addresses first."""
    q = " ".join(q.split())[:200]
    if len(q) < 3:
        return [], True
    regs = _order(region_of(_postcode(q)))
    ok, hits = False, []
    with ThreadPoolExecutor(max_workers=3) as pool:
        for reg, fut in [(r, pool.submit(_search, r, q, 6)) for r in regs]:
            try:
                hits += fut.result()
                ok = True
            except (requests.RequestException, ValueError, KeyError):
                pass
    seen, out = set(), []
    for h in sorted(hits, key=lambda h: not h["exact"]):
        if not h["label"] or h["label"] in seen or not in_belgium(h["lat"], h["lon"]):
            continue
        seen.add(h["label"])
        out.append({"label": h["label"], "lat": h["lat"], "lon": h["lon"], "exact": h["exact"]})
    return out[:7], ok


def find(q: str) -> dict | None:
    q = " ".join(q.split())[:200]
    if len(q) < 6:
        return None
    for reg in _order(region_of(_postcode(q))):
        try:
            h = _best(_search(reg, q, 1))
        except (requests.RequestException, ValueError, KeyError):
            continue
        if h:
            return {"label": h["label"], "lat": round(h["lat"], 6), "lon": round(h["lon"], 6), "source": reg}
    return None


def reverse(lat: float, lon: float) -> dict:
    point = f"{lat:.5f}, {lon:.5f}"
    if not in_belgium(lat, lon):
        return {"ok": True, "inside": False, "label": point}
    try:
        hit = (_vl(_get(f"{VL}/Location", {"latlon": f"{lat:.6f},{lon:.6f}", "c": 1})) or [None])[0]
    except (requests.RequestException, ValueError, KeyError):
        hit = None
    if hit is None:
        try:
            c = (_get(f"{WAL}/revgeocode", {"x": f"{lon:.6f}", "y": f"{lat:.6f}", "crs": "EPSG:4326"})
                 .get("candidates") or [None])[0]
        except (requests.RequestException, ValueError, KeyError):
            return {"ok": False, "inside": True, "label": point}
        if c:
            city, pc = (c.get("city") or {}).get("name"), (c.get("zone") or {}).get("ident")
            house = (c.get("house") or {}).get("name") or ""
            hit = {"label": f"{(c.get('street') or {}).get('name')} {house}".strip() + f", {pc} {city}",
                   "city": city, "postcode": pc}
    if not hit:
        return {"ok": True, "inside": True, "label": point}
    return {"ok": True, "inside": True, "label": hit["label"], "city": hit.get("city"), "area": hit.get("city")}
