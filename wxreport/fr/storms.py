"""French storm pages: which towns get a page and their storm days, from the measurements in fr_wind.db.

The same logic as the US Storm Reports (wxreport/storms.py, docs/storm-reports-plan.md), on French data:
* A **town page** (every commune of 20,000+ people in metropolitan France, wxreport/data/fr_communes.csv) exists once a
  storm day hits it on or after PAGES_SINCE; it then shows its whole history since HISTORY_FROM. New towns appear as
  new storms happen.
* A town's **storm day**: a Météo-France station below LOWLAND_MAX_ALT within the town's radius measured a gust of
  STORM_KMH or more, or a station within the radius observed hail. Thunderstorms seen at a station are shown, but
  are too common (most summer days somewhere) to make a storm day on their own.
* A storm day with an orange or red vigilance for violent wind or thunderstorms in the town's département is
  tagged with that colour: the French "major storm". The public vigilance archive starts on 28 November 2022.
"""
import csv
import math
from contextlib import closing
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from .departements import DEPARTEMENTS
from .vigilance import FIRST_DAY as VIGILANCE_FROM
from .wind import HISTORY_FROM, LOWLAND_MAX_ALT, STORM_KMH, WindDB, slug

PAGES_SINCE = date(2026, 10, 1)    # town pages are created for storms from this day on
CITY_MIN_DAYS = 3                  # a town page is indexed once the town has this many storm days
STRONG_KMH = 130                   # "violent" gusts, for the record tiles
COMMUNES_CSV = Path(__file__).resolve().parent.parent / "data" / "fr_communes.csv"
SECTION = "/fr/tempetes"


@dataclass(frozen=True)
class Commune:
    insee: str
    name: str
    slug: str
    dep: str
    population: int
    lat: float
    lon: float
    radius_km: float

    @property
    def dep_name(self) -> str:
        return DEPARTEMENTS[self.dep][0]

    @property
    def dep_slug(self) -> str:
        return slug(self.dep_name)

    @property
    def path(self) -> str:
        return f"{SECTION}/{self.dep_slug}/{self.slug}"

    @property
    def label(self) -> str:
        return f"{self.name} ({self.dep})"


def load_communes(path: Path = COMMUNES_CSV) -> dict[str, Commune]:
    with path.open() as f:
        return {r["insee"]: Commune(r["insee"], r["name"], r["slug"], r["dep"], int(r["population"]), float(r["lat"]),
                                    float(r["lon"]), float(r["radius_km"])) for r in csv.DictReader(f)}


COMMUNES = load_communes()


def km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2, dl = math.radians(lat1), math.radians(lat2), math.radians(lon2 - lon1)
    a = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * 6371.0 * math.asin(min(1.0, math.sqrt(a)))


def bearing(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2, dl = math.radians(lat1), math.radians(lat2), math.radians(lon2 - lon1)
    y = math.sin(dl) * math.cos(p2)
    x = math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl)
    return (math.degrees(math.atan2(y, x)) + 360) % 360


POINTS = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSO", "SO", "OSO", "O", "ONO", "NO", "NNO"]


def compass(deg: float) -> str:
    return POINTS[round(deg / 22.5) % 16]


def stations_near(db: WindDB) -> dict[str, list[dict]]:
    """Commune → the stations within its radius: num, name, lat, lon, alt, distance (km), bearing from the town."""
    with closing(db._conn()) as c:
        stations = [dict(r) for r in c.execute("SELECT num, name, lat, lon, alt, dep FROM station "
                                               "WHERE lat IS NOT NULL AND lon IS NOT NULL")]
    out: dict[str, list[dict]] = {}
    for t in COMMUNES.values():
        near = []
        for s in stations:
            if abs(s["lat"] - t.lat) > 0.3 or abs(s["lon"] - t.lon) > 0.45:
                continue
            d = km(t.lat, t.lon, s["lat"], s["lon"])
            if d <= t.radius_km:
                near.append(s | {"km": d, "bearing": bearing(t.lat, t.lon, s["lat"], s["lon"])})
        if near:
            out[t.insee] = sorted(near, key=lambda s: s["km"])
    return out


def all_storm_days(db: WindDB) -> dict[str, list[dict]]:
    """Every town's storm days since HISTORY_FROM, newest first. A day:
    {day, gust (km/h, highest lowland gust within the radius), n_storm (lowland stations at STORM_KMH+), hail, orage
    (stations that saw them), stations (every station within the radius with a reading that day), vigilance (max
    colour, wind or thunderstorms; None before the archive starts), vig_wind, vig_orage, major}."""
    near = stations_near(db)
    if not near:
        return {}
    since, ms = HISTORY_FROM.isoformat(), STORM_KMH / 3.6 - 1e-9
    with closing(db._conn()) as c:
        # What makes a storm day: lowland gusts of STORM_KMH+ and hail, read first (few rows) ...
        trig: dict[str, set[str]] = {}
        for r in c.execute("""SELECT d.num, d.day FROM daymax d JOIN station s USING (num) WHERE d.fxi >= ?
                              AND d.day >= ? AND COALESCE(s.alt, 0) < ?""", (ms, since, LOWLAND_MAX_ALT)):
            trig.setdefault(r["num"], set()).add(r["day"])
        for r in c.execute("SELECT num, day FROM flag WHERE grele = 1 AND day >= ?", (since,)):
            trig.setdefault(r["num"], set()).add(r["day"])
        town_days = {insee: set().union(*(trig.get(s["num"], set()) for s in ss)) for insee, ss in near.items()}
        needed = sorted(set().union(*town_days.values()))
        # ... then every reading of those days only.
        gusts: dict[str, dict[str, tuple]] = {}
        flags: dict[str, dict[str, tuple]] = {}
        for i in range(0, len(needed), 500):
            chunk = needed[i:i + 500]
            q = ",".join("?" * len(chunk))
            for r in c.execute(f"SELECT num, day, fxi, at, hrs FROM daymax WHERE fxi IS NOT NULL AND day IN ({q})",
                               chunk):
                gusts.setdefault(r["day"], {})[r["num"]] = (r["fxi"] * 3.6, r["at"], r["hrs"])
            for r in c.execute(f"SELECT num, day, grele, orag FROM flag WHERE day IN ({q})", chunk):
                flags.setdefault(r["day"], {})[r["num"]] = (r["grele"], r["orag"])
        vig = {(r["day"], r["dep"]): (r["wind"], r["orage"]) for r in c.execute("SELECT * FROM vig")}
    vig_read = db.vigilance_days()
    out: dict[str, list[dict]] = {}
    for insee, ss in near.items():
        town = COMMUNES[insee]
        days = town_days[insee]
        rows = []
        for day in days:
            g, f = gusts.get(day, {}), flags.get(day, {})
            st = []
            for s in ss:
                gust = g.get(s["num"])
                fl = f.get(s["num"], (0, 0))
                if gust is None and not any(fl):
                    continue
                st.append(s | {"gust": gust[0] if gust else None, "at": gust[1] if gust else None,
                               "hrs": gust[2] if gust else None, "grele": fl[0], "orag": fl[1],
                               "low": (s["alt"] or 0) < LOWLAND_MAX_ALT})
            low_gusts = [x["gust"] for x in st if x["low"] and x["gust"] is not None]
            vw, vo = vig.get((day, town.dep), (1, 1))
            known = day in vig_read
            colour = max(vw, vo) if known else None
            rows.append({"day": date.fromisoformat(day), "gust": max(low_gusts, default=None),
                         "n_storm": sum(1 for x in low_gusts if x >= STORM_KMH - 1e-6),
                         "hail": [x for x in st if x["grele"]], "orage": [x for x in st if x["orag"]],
                         "stations": sorted(st, key=lambda x: -(x["gust"] or 0)),
                         "vigilance": colour, "vig_wind": vw if known else None, "vig_orage": vo if known else None,
                         "major": bool(colour and colour >= 3)})
        if rows:
            out[insee] = sorted(rows, key=lambda d: d["day"], reverse=True)
    return out


def live(days_by_town: dict[str, list[dict]], since: date | None = None) -> dict[str, date]:
    """Towns with a page: INSEE code → their first storm day on or after `since` (PAGES_SINCE)."""
    since = since or PAGES_SINCE
    return {insee: min(d["day"] for d in days if d["day"] >= since)
            for insee, days in days_by_town.items() if any(d["day"] >= since for d in days)}


def vigilance_days_needed(db: WindDB) -> list[date]:
    """The days the pages tag: storm days of towns with a page, from the start of the archive."""
    by_town = all_storm_days(db)
    return sorted({d["day"] for insee in live(by_town) for d in by_town[insee] if d["day"] >= VIGILANCE_FROM})


def indexable(n_days: int) -> bool:
    return n_days >= CITY_MIN_DAYS
