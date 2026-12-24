"""French storm pages: which towns get a page and their storm days, from the measurements in fr_wind.db.

The same logic as the US Storm Reports (wxreport/markets/us/storms.py, docs/storm-reports-plan.md), on French data:
* A **town page** (every commune of 20,000+ people in metropolitan France, wxreport/data/fr_communes.csv) exists once a
  storm day hits it on or after PAGES_SINCE; it then shows its whole history since HISTORY_FROM. New towns appear as
  new storms happen.
* A town's **storm day**: a Météo-France station below LOWLAND_MAX_ALT (and not an exposed sensor, wind.EXPOSED) within the town's radius measured a gust of
  STORM_KMH or more, or a station within the radius observed hail. Thunderstorms seen at a station are shown, but
  are too common (most summer days somewhere) to make a storm day on their own.
* A storm day with an orange or red vigilance for violent wind or thunderstorms in the town's département is
  tagged with that colour: the French "major storm". The public vigilance archive starts on 28 November 2022.

What search engines are told to index grows slowly, so a first full load does not put hundreds of new pages in the
sitemap in one day (see release()): every page is reachable at once, but a page is indexed and listed in the sitemap
only once released, at most DAILY_RELEASE a day, in this order (candidates()):
1. national storm days of the last FRESH_DAYS days (people search a storm by its date the same week);
2. named storms, most searched first (wind.NAMED_SEARCHES);
3. national days with a red, then orange vigilance in a town they hit, most stations first;
4. town pages with CITY_MIN_DAYS storm days in the last INDEX_YEARS years, largest town first;
5. other national days of the last RECENT_DAYS days, most stations first.
Older unnamed dates without an orange or red vigilance stay reachable but noindex: Google left many of them "crawled,
currently not indexed" (December 2026). The recent and strong ones did earn clicks ("tempête 22 novembre 2026"), which
is why they are indexed again.
Nor is a look-alike town (lookalikes()): the Paris suburbs, a few km apart, share the same few stations, so their
pages show the same storm days; only the largest town of such a group is indexed.
"""
import json
import csv
import logging
import math
import threading
import time
from contextlib import closing
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

from .departements import DEPARTEMENTS
from .vigilance import FIRST_DAY as VIGILANCE_FROM
from .wind import (EXPOSED_SQL, HISTORY_FROM, LOWLAND_MAX_ALT, NAMED_SEARCHES, STORM_KMH, WindDB, day_path, lowland,
                   named_for, slug)
from ...assets import DATA

PAGES_SINCE = date(2026, 10, 1)    # town pages are created for storms from this day on
CITY_MIN_DAYS = 3                  # a town page is indexed once the town has this many storm days ...
INDEX_YEARS = 3                    # ... in the last this many years
DAILY_RELEASE = 15                 # new storm pages released to search engines per day
FRESH_DAYS = 7                     # a national storm day this recent goes first
RECENT_DAYS = 365                  # unnamed national days without orange/red vigilance are indexed this long
RELEASE_RULES = "2"                # bump when the rules change; see release()
LOOKALIKE_KM = 25                  # a town page is not indexed when a larger town this close ...
LOOKALIKE_SHARE = 0.75             # ... has this share of the same storm days (both ways: Jaccard index)
STRONG_KMH = 130                   # "violent" gusts, for the record tiles
COMMUNES_CSV = DATA / "fr_communes.csv"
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
    nums = sorted({s["num"] for ss in near.values() for s in ss})
    with closing(db._conn()) as c:
        # Only the stations within a town's radius are read (a few hundred of the several thousand in France).
        c.execute("CREATE TEMP TABLE near_num (num TEXT PRIMARY KEY)")
        c.executemany("INSERT INTO near_num VALUES (?)", [(n,) for n in nums])
        # What makes a storm day: lowland gusts of STORM_KMH+ and hail, read first (few rows) ...
        trig: dict[str, set[str]] = {}
        for r in c.execute(f"""SELECT d.num, d.day FROM daymax d JOIN near_num USING (num) JOIN station s USING (num)
                              WHERE d.fxi >= ? AND d.day >= ? AND COALESCE(s.alt, 0) < ?
                                    AND d.num NOT IN ({EXPOSED_SQL})""",
                           (ms, since, LOWLAND_MAX_ALT)):
            trig.setdefault(r["num"], set()).add(r["day"])
        for r in c.execute("SELECT f.num, f.day FROM flag f JOIN near_num USING (num) WHERE f.grele = 1 AND f.day >= ?",
                           (since,)):
            trig.setdefault(r["num"], set()).add(r["day"])
        town_days = {insee: set().union(*(trig.get(s["num"], set()) for s in ss)) for insee, ss in near.items()}
        needed = sorted(set().union(*town_days.values()))
        # ... then every reading of those days only.
        gusts: dict[str, dict[str, tuple]] = {}
        flags: dict[str, dict[str, tuple]] = {}
        for i in range(0, len(needed), 500):
            chunk = needed[i:i + 500]
            q = ",".join("?" * len(chunk))
            for r in c.execute(f"""SELECT d.num, d.day, d.fxi, d.at, d.hrs FROM daymax d JOIN near_num USING (num)
                                   WHERE d.fxi IS NOT NULL AND d.day IN ({q})""", chunk):
                gusts.setdefault(r["day"], {})[r["num"]] = (r["fxi"] * 3.6, r["at"], r["hrs"])
            for r in c.execute(f"""SELECT f.num, f.day, f.grele, f.orag FROM flag f JOIN near_num USING (num)
                                   WHERE f.day IN ({q})""", chunk):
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
                               "low": lowland(s["num"], s["alt"])})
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


def indexable(days: list[dict], today: date) -> bool:
    """A town page worth indexing: CITY_MIN_DAYS storm days in the last INDEX_YEARS years."""
    since = today - timedelta(days=365 * INDEX_YEARS + 1)
    return sum(1 for d in days if d["day"] >= since) >= CITY_MIN_DAYS


def lookalikes(towns: list[tuple["Commune", list[dict]]]) -> dict[str, "Commune"]:
    """Towns whose page would repeat a larger town's: INSEE → that larger town, within LOOKALIKE_KM, with
    LOOKALIKE_SHARE of the same storm days (shared / either). Their pages stay reachable, but not indexed."""
    days = {c.insee: {d["day"] for d in ds} for c, ds in towns}
    by_size = sorted((c for c, _ in towns), key=lambda c: (-c.population, c.insee))
    out: dict[str, Commune] = {}
    for i, town in enumerate(by_size):
        mine = days[town.insee]
        for big in by_size[:i]:
            if abs(big.lat - town.lat) > 0.3 or km(big.lat, big.lon, town.lat, town.lon) > LOOKALIKE_KM:
                continue
            theirs = days[big.insee]
            if len(mine & theirs) >= LOOKALIKE_SHARE * len(mine | theirs):
                out[town.insee] = big
                break
    return out


_last: tuple = (None, None, [])


def candidates(data: dict, today: date) -> list[str]:
    """Every storm page that may be indexed, most important first (see the module docstring).
    Remembered for the same data and day (pages ask on every request)."""
    global _last
    d, t, out = _last
    if d is data and t == today:
        return out
    out = _candidates(data, today)
    _last = (data, today, out)
    return out


def _vigilance_by_day(towns: list[tuple[Commune, list[dict]]]) -> dict[str, int]:
    """Day (ISO) → the highest vigilance colour in a town page's storm day (4 red, 3 orange)."""
    out: dict[str, int] = {}
    for _, days in towns:
        for x in days:
            if x.get("vigilance"):
                k = x["day"].isoformat()
                out[k] = max(out.get(k, 0), x["vigilance"])
    return out


def _candidates(data: dict, today: date) -> list[str]:
    national = data["national"]
    fresh = today - timedelta(days=FRESH_DAYS)
    recent = today - timedelta(days=RECENT_DAYS)
    vig = _vigilance_by_day(data["towns"])
    by_size = sorted(national, key=lambda d: (-d["n"], d["day"]))
    first = [d for d in by_size if date.fromisoformat(d["day"]) >= fresh]
    named = sorted((d for d in national if named_for(d["day"])),
                   key=lambda d: (-NAMED_SEARCHES[named_for(d["day"])[0]], -d["n"], d["day"]))
    warned = sorted((d for d in national if vig.get(d["day"], 0) >= 3),
                    key=lambda d: (-vig[d["day"]], -d["n"], d["day"]))
    same = lookalikes(data["towns"])
    towns = [c.path for c, days in sorted(data["towns"], key=lambda x: -x[0].population)
             if indexable(days, today) and c.insee not in same]
    rest = [d for d in by_size if date.fromisoformat(d["day"]) >= recent]
    out = [day_path(d["day"]) for d in first + named + warned] + towns + [day_path(d["day"]) for d in rest]
    return list(dict.fromkeys(out))


_release_lock = threading.Lock()


def release(db: WindDB, data: dict, today: date) -> set[str]:
    """The storm pages search engines may index today: released before, plus up to DAILY_RELEASE new ones a day,
    in candidates() order, so a backlog is worked through day by day, most important first.
    Released pages are kept in meta "released" ({path: day}). A page that stops being a candidate is not indexed and
    is forgotten, so if it comes back it waits for a place like a new page."""
    wanted = candidates(data, today)
    if not wanted:
        return set()
    with _release_lock:
        state: dict[str, str] = json.loads(db.get_meta("released") or "{}")
        if db.get_meta("release_rules") != RELEASE_RULES:
            state = _first_rules(state)
            db.set_meta("release_rules", RELEASE_RULES)
        keep = set(wanted)
        state = {p: v for p, v in state.items() if p in keep}
        room = DAILY_RELEASE - sum(1 for v in state.values() if v == today.isoformat())
        new = [p for p in wanted if p not in state][:max(room, 0)]
        state.update((p, today.isoformat()) for p in new)
        db.set_meta("released", json.dumps(state, sort_keys=True))
    return set(wanted) & set(state)


def _first_rules(state: dict[str, str]) -> dict[str, str]:
    """Moving from the first rules (named storms, i.e. Ciarán, and towns): date pages that were released before
    them, and not indexed since, are forgotten, so they come back DAILY_RELEASE a day like new pages."""
    def kept(path: str) -> bool:
        key = path.rsplit("/", 1)[-1]
        try:
            date.fromisoformat(key)
        except ValueError:
            return True
        return (named_for(key) or ("",))[0] == "ciaran"
    return {p: v for p, v in state.items() if kept(p)}


log = logging.getLogger("wxreport.markets.fr.storms")


class Cache:
    """The towns with a page, their storm days and the national storm days, worked out in a background thread.

    With all of France loaded this takes a while (and the daily sync competes for the one CPU), so a page never
    waits for it longer than `wait` seconds: it gets the last result (or None, and shows a short "loading" page)
    while a new one is built. A new build starts when the data has changed (the sync's "synced" stamp)."""

    def __init__(self):
        self._lock = threading.Lock()
        self._data: dict | None = None
        self._key = None
        self._building: threading.Event | None = None

    def get(self, db: WindDB, wait: float = 1.5) -> dict | None:
        key = (str(db.path), db.get_meta("synced"))
        with self._lock:
            if self._data is not None and self._key == key:
                return self._data
            if self._building is None:
                self._building = threading.Event()
                threading.Thread(target=self._build, args=(db, key, self._building), name="fr-storm-pages",
                                 daemon=True).start()
            done = self._building
            stale = self._data if self._key and self._key[0] == key[0] else None
        done.wait(wait)
        with self._lock:
            return self._data if self._key == key else stale

    def _build(self, db: WindDB, key, done: threading.Event) -> None:
        t = time.monotonic()
        try:
            by_town = all_storm_days(db)
            live_towns = live(by_town)
            towns = sorted(((COMMUNES[i], by_town[i]) for i in live_towns),
                           key=lambda x: (x[1][0]["day"], x[0].population), reverse=True)
            data = {"towns": towns, "national": db.storm_days(500)}
            with self._lock:
                self._data, self._key = data, key
            log.info("storm pages: %d towns, %d national days, built in %.1f s", len(towns), len(data["national"]),
                     time.monotonic() - t)
        except Exception:  # noqa: BLE001 — keep serving the last result
            log.exception("storm pages: build failed")
        finally:
            with self._lock:
                self._building = None
            done.set()


CACHE = Cache()
