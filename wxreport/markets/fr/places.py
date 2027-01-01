"""Every commune of metropolitan France (data/fr_places.csv.gz), so a visitor to the storm pages finds their own town.

Towns of 20,000+ people (storms.COMMUNES) keep their slug and radius, and get an indexed page once a storm hits them.
Any other commune gets the same page on request, never indexed: its stations are those within RADIUS_KM of the town
hall or, when none of them measures the wind, as far as the nearest one that does, up to FAR_KM.
"""
import csv
import gzip
import threading
from collections import OrderedDict
from contextlib import closing
from functools import lru_cache

from ...assets import DATA
from ...geo import distance_km
from . import storms
from .storms import COMMUNES, Commune
from .wind import WindDB, lowland, slug

PLACES = DATA / "fr_places.csv.gz"
RADIUS_KM = 15.0
FAR_KM = 30.0


@lru_cache(maxsize=1)
def _all() -> dict:
    """{"by_path": {(dep slug, slug): Commune}, "list": [(folded name, postcodes, Commune)], largest first}."""
    by_path: dict[tuple[str, str], Commune] = {(c.dep_slug, c.slug): c for c in COMMUNES.values()}
    rows = []
    with gzip.open(PLACES, "rt", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            c = COMMUNES.get(r["insee"])
            if c is None:
                s = slug(r["name"])
                c = Commune(r["insee"], r["name"], s, r["dep"], int(r["population"]), float(r["lat"]), float(r["lon"]),
                            RADIUS_KM)
                if (c.dep_slug, s) in by_path:        # two communes of one name in a département
                    c = Commune(c.insee, c.name, f"{s}-{c.insee.lower()}", c.dep, c.population, c.lat, c.lon, RADIUS_KM)
                by_path[(c.dep_slug, c.slug)] = c
            rows.append((fold(c.name), r["postcodes"].split(), c))
    rows.sort(key=lambda x: -x[2].population)
    return {"by_path": by_path, "list": rows}


def fold(s: str) -> str:
    return f" {slug(s).replace('-', ' ')} ".replace(" saint ", " st ")


def at_path(dep_slug: str, town_slug: str) -> Commune | None:
    return _all()["by_path"].get((dep_slug, town_slug))


def labelled(label: str, lat: float, lon: float) -> Commune | None:
    """The commune an email request was made for from its page: same label ("Le Havre (76)"), same point."""
    return next((c for _, _, c in _all()["list"]
                 if c.label == label and abs(c.lat - lat) < 1e-3 and abs(c.lon - lon) < 1e-3), None)


def search(q: str, limit: int = 7, dep: str = "") -> list[Commune]:
    """Communes whose name starts with q, then those with a word that does; by postcode when q is digits. Largest
    first, after the exact name (a small namesake elsewhere must not hide the town next door: "Évry") and the
    département being read (dep)."""
    q = fold(q[:60]).strip()
    if len(q) < 2:
        return []
    rows = _all()["list"]
    if q.isdigit():
        return [c for _, cps, c in rows if any(p.startswith(q) for p in cps)][:limit]
    def order(name: str, c: Commune) -> int:
        exact, starts, here = name.strip() == q, name.startswith(f" {q}"), c.dep == dep
        if exact and (here or c.population >= 5000):
            return 0
        return 1 if starts and here else 2 if exact else 3 if starts else 4
    hits = [(order(name, c), i, c) for i, (name, _, c) in enumerate(rows) if f" {q}" in name]
    return [c for *_, c in sorted(hits, key=lambda h: h[:2])[:limit]]


def nearest(lat: float, lon: float) -> Commune | None:
    near = [c for _, _, c in _all()["list"] if abs(c.lat - lat) < 0.25 and abs(c.lon - lon) < 0.35]
    return min(near, key=lambda c: distance_km(lat, lon, c.lat, c.lon), default=None)


_cache: OrderedDict = OrderedDict()
_lock = threading.Lock()


def remembered(key: tuple, build):
    """build(), kept for the last few hundred keys. Keys carry the data's "synced" stamp, so new data is read."""
    with _lock:
        if key in _cache:
            _cache.move_to_end(key)
            return _cache[key]
    value = build()
    with _lock:
        _cache[key] = value
        while len(_cache) > 400:
            _cache.popitem(last=False)
    return value


def widened(db: WindDB, town: Commune) -> Commune:
    """The town with a radius that reaches at least one lowland station that measures the wind, up to FAR_KM."""
    with closing(db._conn()) as c:
        near = [distance_km(town.lat, town.lon, r["lat"], r["lon"]) for r in c.execute(
            """SELECT num, lat, lon, alt FROM station s WHERE lat BETWEEN ? AND ? AND lon BETWEEN ? AND ?
               AND EXISTS (SELECT 1 FROM daymax d WHERE d.num = s.num)""",
            (town.lat - 0.3, town.lat + 0.3, town.lon - 0.45, town.lon + 0.45)) if lowland(r["num"], r["alt"])]
    if not near or min(near) <= town.radius_km or min(near) > FAR_KM:
        return town
    return Commune(town.insee, town.name, town.slug, town.dep, town.population, town.lat, town.lon,
                   float(int(min(near)) + 1))


def town_data(db: WindDB, town: Commune) -> tuple[Commune, list[dict]]:
    """A commune without a page of its own in storms.CACHE: the town (with its radius) and its storm days."""
    def build():
        t = widened(db, town)
        return t, storms.all_storm_days(db, {t.insee: t}).get(t.insee, [])
    return remembered(("town", str(db.path), db.get_meta("synced"), town.insee), build)
