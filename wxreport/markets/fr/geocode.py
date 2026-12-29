"""French addresses: the Base Adresse Nationale, served by the IGN Géoplateforme (free, no key, Licence Ouverte).

GET https://data.geopf.fr/geocodage/search?q=…&index=address  → GeoJSON features with properties
label, score, housenumber, postcode, citycode (INSEE), city, context ("33, Gironde, Nouvelle-Aquitaine"), type.
/geocodage/reverse?lat=…&lon=…&index=address does the opposite (used for the map pin).
"""
from dataclasses import dataclass

import requests

from ...snapshot import USER_AGENT, Snapshot, SourceUnavailable
from . import TZ
from .departements import DEPARTEMENTS, from_citycode, in_metropole

GEOPF = "https://data.geopf.fr/geocodage"
MIN_SCORE = 0.5        # below this the match is too uncertain to build a report on without a pin
ATTRIBUTION = "Base Adresse Nationale (IGN Géoplateforme) — Licence Ouverte / Etalab 2.0"


class AddressNotFound(Exception):
    pass


@dataclass(frozen=True)
class Location:
    input_address: str
    matched_address: str | None
    lat: float
    lon: float
    citycode: str | None       # INSEE code of the commune
    city: str | None
    postcode: str | None
    dep: str | None            # département code
    method: str                # "ban" | "pin"
    tz: str = TZ

    @property
    def dep_name(self) -> str:
        return DEPARTEMENTS[self.dep][0] if self.dep in DEPARTEMENTS else ""

    @property
    def commune(self) -> str:
        if self.city and self.dep:
            return f"{self.city} ({self.dep})"
        return self.city or ""


def _feature(f: dict) -> dict:
    p = f.get("properties") or {}
    lon, lat = f["geometry"]["coordinates"]
    return {"label": p.get("label"), "lat": float(lat), "lon": float(lon), "score": p.get("score") or 0,
            "citycode": p.get("citycode"), "city": p.get("city"), "postcode": p.get("postcode"),
            "type": p.get("type"), "exact": p.get("type") == "housenumber"}


def locate(snap: Snapshot, address: str, lat: float | None = None, lon: float | None = None,
           timeout: float | None = None) -> Location:
    """The report's location: the confirmed map pin if there is one, else the best address match.
    timeout: one attempt of at most that many seconds, for a buyer waiting on the order step (a pin's town is only a
    label there; the report retries what failed, in the same snapshot)."""
    quick = {"timeout": timeout, "retry": False} if timeout else {}
    if lat is not None and lon is not None:
        if not in_metropole(lat, lon):
            raise AddressNotFound("Ce point n'est pas en France métropolitaine.")
        try:
            data = snap.fetch_json("ban_reverse", f"{GEOPF}/reverse",
                                   {"lat": f"{lat:.6f}", "lon": f"{lon:.6f}", "index": "address", "limit": 1}, **quick)
            feats = data.get("features") or []
            near = _feature(feats[0]) if feats else {}
        except (SourceUnavailable, KeyError, ValueError):
            near = {}
        code = near.get("citycode")
        return Location(address, None, lat, lon, code, near.get("city"), near.get("postcode"),
                        from_citycode(code), "pin")
    data = snap.fetch_json("ban_search", f"{GEOPF}/search", {"q": address, "index": "address", "limit": 1}, **quick)
    feats = data.get("features") or []
    if not feats:
        raise AddressNotFound(f"Adresse introuvable : {address!r}.")
    m = _feature(feats[0])
    if m["score"] < MIN_SCORE or not in_metropole(m["lat"], m["lon"]):
        raise AddressNotFound(f"Adresse trop incertaine : {address!r}.")
    return Location(address, m["label"], m["lat"], m["lon"], m["citycode"], m["city"], m["postcode"],
                    from_citycode(m["citycode"]), "ban")


# -- live helpers for the order form (no snapshot) -----------------------------------------------------------------
def _get(path: str, params: dict) -> list[dict]:
    r = requests.get(f"{GEOPF}/{path}", params=params, timeout=6, headers={"User-Agent": USER_AGENT})
    r.raise_for_status()
    return [_feature(f) for f in r.json().get("features") or []]


def suggest(q: str) -> tuple[list[dict], bool]:
    q = " ".join(q.split())[:200]
    if len(q) < 3:
        return [], True
    try:
        hits = _get("search", {"q": q, "index": "address", "limit": 7, "autocomplete": 1})
    except (requests.RequestException, ValueError, KeyError):
        return [], False
    return [{"label": h["label"], "lat": h["lat"], "lon": h["lon"], "exact": h["exact"]} for h in hits
            if h["label"] and in_metropole(h["lat"], h["lon"])], True


def find(q: str) -> dict | None:
    q = " ".join(q.split())[:200]
    if len(q) < 6:
        return None
    try:
        hits = _get("search", {"q": q, "index": "address", "limit": 1})
    except (requests.RequestException, ValueError, KeyError):
        return None
    if not hits or hits[0]["score"] < MIN_SCORE or not in_metropole(hits[0]["lat"], hits[0]["lon"]):
        return None
    h = hits[0]
    return {"label": h["label"], "lat": round(h["lat"], 6), "lon": round(h["lon"], 6), "source": "ban",
            "dep": from_citycode(h["citycode"])}


def reverse(lat: float, lon: float) -> dict:
    if not in_metropole(lat, lon):
        return {"ok": True, "in_fr": False, "label": f"Point {lat:.5f}, {lon:.5f}"}
    try:
        hits = _get("reverse", {"lat": f"{lat:.6f}", "lon": f"{lon:.6f}", "index": "address", "limit": 1})
    except (requests.RequestException, ValueError, KeyError):
        return {"ok": False, "label": f"Point {lat:.5f}, {lon:.5f}"}
    if not hits:
        return {"ok": True, "in_fr": True, "label": f"Point {lat:.5f}, {lon:.5f}"}
    h = hits[0]
    return {"ok": True, "in_fr": True, "label": h["label"], "city": h["city"], "dep": from_citycode(h["citycode"])}
