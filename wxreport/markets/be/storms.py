"""Belgian storm days: the days an RMI station measured a gust of 100 km/h or more, and the towns they hit.

The Belgian rule is station-pinned (Royal Decree of 24 December 1992): a storm is a gust of at least THRESHOLD_KMH at
the RMI station nearest the property. So the pages answer exactly that, from the RMI's open data (CC BY 4.0):
* A **storm day**: at least one RMI station (AWS or SYNOP) measured THRESHOLD_KMH or more that day (Brussels time).
* A **town's storm day**: the town's nearest station reached THRESHOLD_KMH, or any station within NEAR_KM did.
  The first is what a fire policy's storm cover turns on; both are shown.

Data, read once in full and then daily (sync()), kept in DATA_DIR/be_storms.json:
1. Candidate days: the RMI's server filters its own rows, so two small queries list every day with a gust of
   THRESHOLD_KMH or more since HISTORY_FROM: the AWS daily maximum (aws_1day) and the SYNOP hourly peak (synop_data).
2. Each candidate day: every station's 10-minute (AWS) and hourly (SYNOP) gusts over the Belgian day, parsed as the
   report parses them (rmi.parse_aws, rmi.parse_synop), reduced to each station's peak and its time.
SYNOP rows without a unit (some air bases before 2005) are left out rather than guessed, and gusts above MAX_MS
(above any gust ever measured in Belgium) are dropped as sensor faults, as is a storm gust more than LONE_RATIO times
the highest gust of every other station within LONE_KM that day (lone(): Zeebrugge's 150-160 km/h on calm days of
February 2010, summer hours at some air bases). A real local thunderstorm gust can be lost this way; a page never
shows a storm that rests on one sensor alone. There is no hail in the RMI's open data and
no archive of past warnings, so unlike the French pages these cannot tag hail days or orange and red warnings.
"""
import json
import logging
import threading
import time
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import requests

from ...geo import bearing_deg, distance_km
from . import NEAR_KM, THRESHOLD_KMH, TZ, rmi

log = logging.getLogger(__name__)
HISTORY_FROM = date(2004, 1, 1)         # the AWS 10-minute series are complete from here (MIN_DATE)
THRESHOLD_MS = THRESHOLD_KMH / 3.6
MAX_MS = 55.0                            # 198 km/h: above Belgium's records, so a fault
LONE_KM, LONE_RATIO = 70, 1.6            # a gust this many times above every other station this close is a fault
PAUSE_S = 0.5                            # between two requests to the RMI's server
FILE = "be_storms.json"
VERSION = 1                              # bump when the stored shape or the rules change: reloads everything

# Storms named by the western European group (UK, Ireland, the Netherlands, then Belgium from 2019) or, before it,
# by the Free University of Berlin, on the days they hit Belgium.
NAMED: list[tuple[str, str, str]] = [
    ("Kyrill", "2007-01-18", "2007-01-19"), ("Emma", "2008-03-01", "2008-03-02"),
    ("Xynthia", "2010-02-28", "2010-02-28"), ("Ciara", "2020-02-09", "2020-02-10"),
    ("Dennis", "2020-02-15", "2020-02-16"), ("Dudley", "2022-02-16", "2022-02-17"),
    ("Eunice", "2022-02-18", "2022-02-18"), ("Franklin", "2022-02-20", "2022-02-21"),
    ("Ciarán", "2023-11-02", "2023-11-02"), ("Henk", "2024-01-02", "2024-01-02"),
    ("Isha", "2024-01-21", "2024-01-22"),
]


def named_for(day: date) -> str | None:
    return next((n for n, a, b in NAMED if date.fromisoformat(a) <= day <= date.fromisoformat(b)), None)


@dataclass(frozen=True)
class Town:
    """A town with a page: its names in the three languages (the slug of each is its address) and its centre."""
    fr: str
    nl: str
    en: str
    lat: float
    lon: float

    def name(self, lang: str) -> str:
        return getattr(self, lang)


# Belgium's largest towns and each province's main one, so every part of the country has a page.
TOWNS = [Town(*t) for t in (
    ("Bruxelles", "Brussel", "Brussels", 50.8467, 4.3525), ("Anvers", "Antwerpen", "Antwerp", 51.2194, 4.4025),
    ("Gand", "Gent", "Ghent", 51.0543, 3.7174), ("Charleroi", "Charleroi", "Charleroi", 50.4108, 4.4446),
    ("Liège", "Luik", "Liège", 50.6326, 5.5797), ("Bruges", "Brugge", "Bruges", 51.2093, 3.2247),
    ("Namur", "Namen", "Namur", 50.4674, 4.8720), ("Louvain", "Leuven", "Leuven", 50.8798, 4.7005),
    ("Mons", "Bergen", "Mons", 50.4542, 3.9523), ("Malines", "Mechelen", "Mechelen", 51.0259, 4.4776),
    ("Alost", "Aalst", "Aalst", 50.9378, 4.0410), ("La Louvière", "La Louvière", "La Louvière", 50.4797, 4.1873),
    ("Courtrai", "Kortrijk", "Kortrijk", 50.8279, 3.2649), ("Hasselt", "Hasselt", "Hasselt", 50.9307, 5.3325),
    ("Ostende", "Oostende", "Ostend", 51.2154, 2.9286), ("Saint-Nicolas", "Sint-Niklaas", "Sint-Niklaas", 51.1651, 4.1434),
    ("Tournai", "Doornik", "Tournai", 50.6056, 3.3880), ("Genk", "Genk", "Genk", 50.9650, 5.5008),
    ("Seraing", "Seraing", "Seraing", 50.5833, 5.5000), ("Roulers", "Roeselare", "Roeselare", 50.9469, 3.1227),
    ("Verviers", "Verviers", "Verviers", 50.5911, 5.8625), ("Mouscron", "Moeskroen", "Mouscron", 50.7440, 3.2141),
    ("Termonde", "Dendermonde", "Dendermonde", 51.0286, 4.1011), ("Turnhout", "Turnhout", "Turnhout", 51.3227, 4.9447),
    ("Vilvorde", "Vilvoorde", "Vilvoorde", 50.9281, 4.4250), ("Ypres", "Ieper", "Ypres", 50.8514, 2.8858),
    ("Saint-Trond", "Sint-Truiden", "Sint-Truiden", 50.8167, 5.1833), ("Wavre", "Waver", "Wavre", 50.7167, 4.6000),
    ("Arlon", "Aarlen", "Arlon", 49.6833, 5.8167), ("Bastogne", "Bastenaken", "Bastogne", 50.0000, 5.7167),
    ("Dinant", "Dinant", "Dinant", 50.2600, 4.9120), ("Eupen", "Eupen", "Eupen", 50.6300, 6.0300),
    ("Knokke-Heist", "Knokke-Heist", "Knokke-Heist", 51.3500, 3.2667),
)]


def slug(name: str) -> str:
    import re
    import unicodedata
    a = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", a.lower()).strip("-")


def town_by_slug(value: str, lang: str) -> Town | None:
    return next((t for t in TOWNS if slug(t.name(lang)) == value), None)


# -- reading the RMI -------------------------------------------------------------------------------------------------
def _get(url: str, params: dict, timeout: int = 120) -> dict:
    r = requests.get(url, params=params, timeout=timeout, headers={"User-Agent": "weather-evidence storm pages"})
    r.raise_for_status()
    time.sleep(PAUSE_S)
    return r.json()


def local_day(t: datetime) -> date:
    return t.astimezone(ZoneInfo(TZ)).date()


def day_window(d: date) -> tuple[datetime, datetime]:
    z = ZoneInfo(TZ)
    start = datetime(d.year, d.month, d.day, tzinfo=z)
    return start.astimezone(timezone.utc), (start + timedelta(days=1)).astimezone(timezone.utc)


def _unsorted(url_params: tuple[str, dict]) -> tuple[str, dict]:
    """A filtered query over the whole archive: sorting it makes the RMI's server time out (502), and it needs none."""
    url, params = url_params
    return url, {k: v for k, v in params.items() if k != "sortBy"}


def candidates(since: date, get=_get) -> set[date]:
    """Days with a gust of THRESHOLD_MS or more at any station, from the RMI's own filtered rows."""
    out: set[date] = set()
    aws = get(*_unsorted(rmi._wfs("aws_1day", "aws", f"wind_gusts_speed >= {THRESHOLD_MS:.2f} AND wind_gusts_speed <= {MAX_MS} "
                                           f"AND timestamp >= '{since.isoformat()}'", "code,timestamp,wind_gusts_speed")))
    for f in aws.get("features") or []:
        d = date.fromisoformat(f["properties"]["timestamp"][:10])
        out.update({d, d + timedelta(days=1)})   # the RMI's day runs in UTC; the Belgian day may be the next one
    syn = get(*_unsorted(rmi._wfs("synop_data", "synop", f"wind_peak_speed >= {THRESHOLD_MS:.2f} AND wind_peak_speed <= {MAX_MS} "
                                               f"AND wind_speed_unit = 1 AND timestamp >= '{since.isoformat()}'",
                        "code,timestamp,wind_peak_speed,wind_speed_unit")))
    for f in syn.get("features") or []:
        out.add(local_day(rmi._ts(f["properties"]["timestamp"])))
    return {d for d in out if since <= d < date.today()}


def read_day(d: date, stations: list[rmi.Station], get=_get) -> dict:
    """Every station's peak gust over the Belgian day d: {code: {"ms": peak, "t": ISO time (UTC), "net": ...}}."""
    start, end = day_window(d)
    window = f"timestamp DURING {rmi._iso(start)}/{rmi._iso(end)}"
    by_code = {s.code: s for s in stations}
    out: dict[str, dict] = {}
    for net, parse, fields, layer in (("aws", rmi.parse_aws, "code,timestamp,wind_gusts_speed,qc_flags", "aws_10min"),
                                      ("synop", rmi.parse_synop, "code,timestamp,wind_peak_speed,wind_speed_unit",
                                       "synop_data")):
        data = get(*rmi._wfs(layer, net, window, fields))
        if net == "synop":   # no unit: not guessed (see the module's notes)
            data = {"features": [f for f in data.get("features") or []
                                 if f["properties"].get("wind_speed_unit") is not None]}
        for code, rows in parse(data).items():
            if code not in by_code or by_code[code].network != net:
                continue   # a code in both networks counts once, as AWS
            peaks = [o for o in rows if o.gust_ms is not None and o.gust_ms <= MAX_MS and start < o.t <= end]
            if peaks:
                top = max(peaks, key=lambda o: o.gust_ms)
                out[code] = {"ms": round(top.gust_ms, 1), "t": rmi._iso(top.t), "net": net}
    return out


def read_stations(when: date, get=_get) -> list[rmi.Station]:
    t = datetime(when.year, when.month, when.day, 12, tzinfo=timezone.utc)
    return rmi.parse_stations(get(*rmi._wfs("aws_station", "aws")), get(*rmi._wfs("synop_station", "synop")), t)


# -- the store -------------------------------------------------------------------------------------------------------
class StormStore:
    """be_storms.json: {"version", "synced", "stations": {code: [name, lat, lon, alt, net]}, "days": {iso: {code:
    {"ms", "t", "net"}}}, "checked": [iso...]} — every candidate day read, storm or not, so it is not read again."""

    def __init__(self, data_dir: Path):
        self.path = Path(data_dir) / FILE
        self.lock = threading.Lock()
        self.mtime = self._mtime()
        self.data = self._load()
        self._days: tuple[float, list[Day]] | None = None

    def _mtime(self) -> float:
        try:
            return self.path.stat().st_mtime
        except OSError:
            return 0.0

    def refresh(self) -> None:
        """Read the file again if another process (`wxreport be-storms sync`) has written it."""
        m = self._mtime()
        if m != self.mtime:
            with self.lock:
                self.mtime, self.data = m, self._load()

    def _load(self) -> dict:
        try:
            d = json.loads(self.path.read_text())
            if d.get("version") == VERSION:
                return d
        except (OSError, ValueError):
            pass
        return {"version": VERSION, "synced": None, "stations": {}, "days": {}, "checked": []}

    def save(self) -> None:
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data, separators=(",", ":"), ensure_ascii=False))
        tmp.replace(self.path)
        self.mtime = self._mtime()

    @property
    def synced(self) -> str | None:
        return self.data.get("synced")

    @property
    def ready(self) -> bool:
        """The whole history has been read once. Before that the days are partial, so no page shows totals."""
        self.refresh()
        return self.synced is not None

    def stations(self) -> dict[str, dict]:
        return {c: {"code": c, "name": v[0], "lat": v[1], "lon": v[2], "alt": v[3], "net": v[4]}
                for c, v in self.data["stations"].items()}

    def storm_days(self) -> list["Day"]:
        """Storm days, newest first (built once per version of the file)."""
        self.refresh()
        if self._days and self._days[0] == (self.mtime, len(self.data["days"])):
            return self._days[1]
        days = self._build()
        self._days = ((self.mtime, len(self.data["days"])), days)
        return days

    def _build(self) -> list["Day"]:
        st = self.stations()
        out = []
        for iso, rows in self.data["days"].items():
            gusts = [dict(st[c], ms=r["ms"], kmh=r["ms"] * 3.6, t=r["t"]) for c, r in rows.items() if c in st]
            gusts = [g for g in gusts if not lone(g, gusts)]
            gusts.sort(key=lambda g: -g["ms"])
            if gusts and gusts[0]["kmh"] >= THRESHOLD_KMH:
                out.append(Day(date.fromisoformat(iso), gusts))
        return sorted(out, key=lambda d: d.day, reverse=True)


def lone(g: dict, gusts: list[dict]) -> bool:
    """A storm gust far above every other station within LONE_KM that day (or with none to compare): a fault."""
    if g["kmh"] < THRESHOLD_KMH:
        return False
    near = [o["kmh"] for o in gusts if o is not g and distance_km(g["lat"], g["lon"], o["lat"], o["lon"]) <= LONE_KM]
    return not near or g["kmh"] > LONE_RATIO * max(near)


def sync(store: StormStore, get=_get, today: date | None = None) -> int:
    """Read the candidate days not read yet (the last three days again: the RMI adds and corrects recent rows)."""
    today = today or date.today()
    synced = store.synced
    since = HISTORY_FROM if not synced else max(HISTORY_FROM, date.fromisoformat(synced[:10]) - timedelta(days=3))
    days = sorted(candidates(since, get))
    checked = set(store.data["checked"])
    todo = [d for d in days if d.isoformat() not in checked or d >= today - timedelta(days=3)]
    stations = read_stations(today, get) if todo else []
    known = store.data["stations"]
    for s in stations:
        known[s.code] = [s.name, s.lat, s.lon, s.altitude, s.network]
    # Today's stations, plus every station seen before (one closed since still counts on its old days).
    everyone = [rmi.Station(c, v[0], v[1], v[2], v[3], v[4]) for c, v in known.items()]
    for i, d in enumerate(todo):
        rows = read_day(d, everyone, get)
        with store.lock:
            if rows and max(r["ms"] for r in rows.values()) >= THRESHOLD_MS:
                store.data["days"][d.isoformat()] = rows
            else:
                store.data["days"].pop(d.isoformat(), None)
            checked.add(d.isoformat())
            store.data["checked"] = sorted(checked)
        if i % 20 == 19:
            store.save()
    with store.lock:
        store.data["synced"] = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
        store.save()
    log.info("be storms: %d candidate days read, %d storm days", len(todo), len(store.data["days"]))
    return len(todo)


RETRY_S = 15 * 60                        # after a failed read (the RMI's server times out now and then)


def start(store: StormStore) -> None:
    """Read the history once, then the new days every day, in a background thread. A failed read is tried again
    after RETRY_S rather than the next day: one RMI timeout must not leave the history half read for a day."""
    def loop():
        while True:
            try:
                sync(store)
                wait = 24 * 3600
            except Exception:  # noqa: BLE001
                log.exception("be storm sync failed; trying again in %d minutes", RETRY_S // 60)
                wait = RETRY_S
            time.sleep(wait)
    threading.Thread(target=loop, name="be-storm-sync", daemon=True).start()


# -- the model the pages use -----------------------------------------------------------------------------------------
@dataclass
class Day:
    day: date
    gusts: list[dict]      # every station with a gust that day, strongest first: code, name, lat, lon, kmh, t, ...

    @property
    def top(self) -> dict:
        return self.gusts[0]

    @property
    def strong(self) -> list[dict]:
        return [g for g in self.gusts if g["kmh"] >= THRESHOLD_KMH]

    @property
    def name(self) -> str | None:
        return named_for(self.day)


@dataclass
class TownDay:
    day: Day
    nearest: dict          # the nearest station with a gust that day, with km and bearing from the town
    near: list[dict]       # every station within NEAR_KM with a gust, nearest first, with km and bearing

    @property
    def rule_met(self) -> bool:
        """The Royal Decree's test: the nearest station reached THRESHOLD_KMH."""
        return self.nearest["kmh"] >= THRESHOLD_KMH

    @property
    def top(self) -> dict | None:
        return max(self.near, key=lambda g: g["kmh"], default=None)


def placed(g: dict, town: Town) -> dict:
    return dict(g, km=distance_km(town.lat, town.lon, g["lat"], g["lon"]),
                bearing=bearing_deg(town.lat, town.lon, g["lat"], g["lon"]))


def town_days(town: Town, days: list[Day]) -> list[TownDay]:
    """The town's storm days, newest first: its nearest station reached THRESHOLD_KMH, or one within NEAR_KM did."""
    out = []
    for d in days:
        around = sorted((placed(g, town) for g in d.gusts), key=lambda g: g["km"])
        if not around:
            continue
        near = [g for g in around if g["km"] <= NEAR_KM]
        td = TownDay(d, around[0], near)
        if td.rule_met or any(g["kmh"] >= THRESHOLD_KMH for g in near):
            out.append(td)
    return out


def towns_hit(day: Day) -> list[tuple[Town, dict]]:
    """Towns whose nearest station reached THRESHOLD_KMH that day, with that station."""
    out = []
    for town in TOWNS:
        around = sorted((placed(g, town) for g in day.gusts), key=lambda g: g["km"])
        if around and around[0]["kmh"] >= THRESHOLD_KMH:
            out.append((town, around[0]))
    return out
