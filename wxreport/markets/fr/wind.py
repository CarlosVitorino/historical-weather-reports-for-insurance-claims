"""Data for the French storm pages (/fr/tempetes, wxreport/markets/fr/storms.py and storm_pages.py), from measurements only:
* the highest gust of each Météo-France station for each day (heure de Paris), from the hourly files the reports use;
* the stations that observed hail or a thunderstorm each day, from the daily "autres paramètres" files;
* the highest vigilance colour (vent violent, orages) issued for each département on the days the pages show.

A national day page (/fr/tempetes/<date>) needs STORM_MIN_STATIONS lowland stations at 100 km/h or more, so nothing
is written about a storm we have not measured. Named storms only get their name when they are in NAMED (the reviewed
list below for past seasons, names.py for the current one), and only on a storm day measured within a few days of the
naming.

`wxreport fr-wind sync` fills data/fr_wind.db (a long first run: every département file since HISTORY_FROM);
the server refreshes the "latest" files as soon as Météo-France rewrites them, once a day (FR_WIND_SYNC=1, start()).
"""
import gzip
import logging
import sqlite3
import threading
import time
import unicodedata
from contextlib import closing
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from ...timewin import local_day
from . import PREFIX, TZ, meteofrance as mf
from .departements import DEPARTEMENTS

log = logging.getLogger("wxreport.markets.fr.wind")
HISTORY_FROM = date(2020, 1, 1)
STORM_KMH = 100
STORM_MIN_STATIONS = 5          # a "storm day" page needs at least this many stations at STORM_KMH or more
# Only stations below this altitude count towards a storm day or a département's storm list: summit stations
# (Pic du Midi, Mont Aigoual, the Alps) pass 100 km/h on ordinary days. Day pages still list every station.
LOWLAND_MAX_ALT = 800
# Stations whose wind sensor is not at the usual 10 m: they never count towards a storm day, like summit stations.
# TOUR EIFFEL measures at the top of the tower, ~300 m above the street: it passed 100 km/h on 33 days in 2023-26
# while the Paris ground stations read 70-80 km/h, and each time it marked ~90 Paris-area towns as storm-hit.
EXPOSED = {"75107005": "anémomètre au sommet de la tour Eiffel"}
EXPOSED_SQL = ",".join(f"'{n}'" for n in EXPOSED)   # station numbers are digits, safe to inline


def lowland(num: str | None, alt: float | None) -> bool:
    """True if the station's gusts count towards a storm day: below LOWLAND_MAX_ALT and not an exposed sensor."""
    return (alt or 0) < LOWLAND_MAX_ALT and num not in EXPOSED
PARIS = ZoneInfo(TZ)


SCHEMA = """
CREATE TABLE IF NOT EXISTS station (num TEXT PRIMARY KEY, name TEXT, lat REAL, lon REAL, alt REAL, dep TEXT);
CREATE TABLE IF NOT EXISTS daymax (num TEXT, day TEXT, fxi REAL, at TEXT, q TEXT, hrs INTEGER,
                                  PRIMARY KEY (num, day));
CREATE INDEX IF NOT EXISTS daymax_day ON daymax(day);
CREATE TABLE IF NOT EXISTS meta (k TEXT PRIMARY KEY, v TEXT);
-- Daily observations (quotidien autres-paramètres): stations that saw hail (GRELE) or a thunderstorm (ORAG) that day.
-- Only positive days are kept. Their stations are added to `station` when the hourly files don't have them.
CREATE TABLE IF NOT EXISTS flag (num TEXT, day TEXT, grele INTEGER, orag INTEGER, PRIMARY KEY (num, day));
CREATE INDEX IF NOT EXISTS flag_day ON flag(day);
-- Highest vigilance colour issued for that day (bulletins of the day, period J), per département: vent violent
-- (wind) and orages. Only orange (3) and red (4) are stored; `vigday` lists the days already read.
CREATE TABLE IF NOT EXISTS vig (day TEXT, dep TEXT, wind INTEGER, orage INTEGER, PRIMARY KEY (day, dep));
CREATE TABLE IF NOT EXISTS vigday (day TEXT PRIMARY KEY);
-- Storm names of the current season, from open sources (names.py). last is NULL when only the naming day is known.
CREATE TABLE IF NOT EXISTS storm_name (name TEXT, first TEXT, last TEXT, by TEXT, source TEXT,
                                       PRIMARY KEY (name, source));
"""


def slug(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return "-".join("".join(c if c.isalnum() else " " for c in s).split())


DEP_BY_SLUG = {slug(name): code for code, (name, _, _) in DEPARTEMENTS.items()}

# Named storms that may have hit France, with monthly Google searches in France (DataForSEO, December 2026), which
# set the order they are released to search engines in (storms.candidates).
# NAMED_BY_DATE: (name, day it was named, searches), from the tables of the south-west European group
# (Météo-France, AEMET, IPMA, RMI): https://www.aemet.es/fr/conocermas/borrascas/2019-2020 and the later seasons,
# read 2026-12-17. Kept: every storm Météo-France named, and the others searched at least 20 times a month in France.
# A storm is matched to the French storm days (STORM_MIN_STATIONS lowland stations at STORM_KMH) from the day it
# was named to NAMED_SPAN days later, so a storm that missed France gets no page.
NAMED_SPAN = 3
NAMED_BY_DATE: list[tuple[str, str, int]] = [
    ("Gloria", "2020-01-17", 70), ("Hervé", "2020-02-03", 0), ("Inès", "2020-02-12", 30),
    ("Léon", "2020-03-01", 20), ("Myriam", "2020-03-03", 0), ("Norberto", "2020-03-05", 0),
    ("Alex", "2020-10-01", 1600), ("Justine", "2021-01-26", 50), ("Aurore", "2021-10-20", 50),
    ("Diego", "2022-04-06", 0), ("Claudio", "2022-10-31", 10), ("Gérard", "2023-01-15", 30),
    ("Hannelore", "2023-01-19", 0), ("Larisa", "2023-03-09", 10), ("Mathis", "2023-03-30", 20),
    ("Noa", "2023-04-12", 10), ("Oscar", "2023-06-04", 20), ("Patricia", "2023-08-02", 20),
    ("Aline", "2023-10-17", 50), ("Céline", "2023-10-27", 40), ("Domingos", "2023-11-02", 40),
    ("Elisa", "2023-11-09", 0), ("Frederico", "2023-11-15", 0), ("Géraldine", "2023-12-30", 10),
    ("Irène", "2024-01-14", 20), ("Louis", "2024-02-21", 90), ("Monica", "2024-03-09", 0),
    ("Pierrick", "2024-04-07", 0), ("Renata", "2024-04-14", 0), ("Enol", "2024-12-21", 0),
    ("Floriane", "2025-01-05", 40), ("Olivier", "2025-04-07", 30), ("Alice", "2025-10-07", 30),
    ("Benjamin", "2025-10-22", 880), ("Claudia", "2025-11-10", 70), ("Davide", "2025-12-05", 2900),
    ("Emilia", "2025-12-11", 720), ("Francis", "2025-12-29", 1300), ("Goretti", "2026-01-06", 60500),
    ("Harry", "2026-01-16", 3600), ("Ingrid", "2026-01-20", 4400), ("Joseph", "2026-01-25", 140),
    ("Kristin", "2026-01-27", 480), ("Leonardo", "2026-02-02", 720), ("Marta", "2026-02-05", 590),
    ("Nils", "2026-02-10", 40500), ("Oriana", "2026-02-11", 1300), ("Pedro", "2026-02-17", 18100),
    ("Thérèse", "2026-03-16", 5400),
]
# Storms named by other groups (UK, Ireland, the US hurricane centre) that hit France: (name, first day, last day
# over France, searches).
NAMED_BY_IMPACT: list[tuple[str, str, str, int]] = [
    ("Ciara", "2020-02-09", "2020-02-10", 140), ("Bella", "2020-12-26", "2020-12-28", 20),
    ("Eunice", "2022-02-18", "2022-02-19", 70), ("Ciarán", "2023-11-01", "2023-11-02", 2400),
    ("Kirk", "2024-10-09", "2024-10-10", 210), ("Darragh", "2024-12-06", "2024-12-08", 20),
]


NEW_NAME_SEARCHES = 1000       # a storm named since the searches were read: ahead of the seldom searched ones


def _named(extra: list[dict] = ()) -> tuple[dict[str, tuple[str, date, date]], dict[str, int]]:
    """slug → (name, first day, last day), slug → searches. A storm named while an earlier one is still in its
    window starts the day after it, so no day has two names (Ciarán, then Domingos). extra: names.py's rows
    ({name, start, end or None}), left out when the reviewed list already has the storm. A name used again in a later
    season takes its year in its slug (oscar, then oscar-2027)."""
    rows = [(date.fromisoformat(a), date.fromisoformat(a) + timedelta(days=NAMED_SPAN), n, v)
            for n, a, v in NAMED_BY_DATE]
    rows += [(date.fromisoformat(a), date.fromisoformat(b), n, v) for n, a, b, v in NAMED_BY_IMPACT]
    for x in extra:
        if not any(slug(n) == slug(x["name"]) and abs((a - x["start"]).days) <= 30 for a, _, n, _ in rows):
            rows.append((x["start"], x["end"] or x["start"] + timedelta(days=NAMED_SPAN), x["name"],
                         NEW_NAME_SEARCHES))
    named, searches, last = {}, {}, None
    for a, b, name, volume in sorted(rows):
        if last and a <= last:
            a = last + timedelta(days=1)
        if a > b:
            continue
        key = slug(name)
        if key in named or key in DEP_BY_SLUG:
            key = f"{key}-{a.year}"
        named[key], searches[key], last = (name, a, b), volume, b
    return named, searches


NAMED, NAMED_SEARCHES = _named()


def use_names(rows: list[dict]) -> None:
    """Add the stored names of the current season. The two tables are replaced, never changed in place, so a page
    being built meanwhile reads one version or the other."""
    global NAMED, NAMED_SEARCHES
    named, searches = _named(rows)
    if named != NAMED:
        NAMED_SEARCHES, NAMED = searches, named


class WindDB:
    def __init__(self, path: Path):
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        with closing(self._conn()) as c:
            c.executescript(SCHEMA)

    def _conn(self):
        c = sqlite3.connect(self.path, timeout=30)
        c.row_factory = sqlite3.Row
        return c

    def get_meta(self, k: str) -> str | None:
        with closing(self._conn()) as c:
            r = c.execute("SELECT v FROM meta WHERE k=?", (k,)).fetchone()
            return r["v"] if r else None

    def set_meta(self, k: str, v: str) -> None:
        with closing(self._conn()) as c, c:
            c.execute("INSERT OR REPLACE INTO meta VALUES (?, ?)", (k, v))

    def load(self, dep: str, stations: dict, days: dict) -> None:
        with closing(self._conn()) as c, c:
            c.executemany("INSERT OR REPLACE INTO station VALUES (?, ?, ?, ?, ?, ?)",
                          [(n, *v, dep) for n, v in stations.items()])
            c.executemany("INSERT OR REPLACE INTO daymax VALUES (?, ?, ?, ?, ?, ?)",
                          [(n, d, *v) for (n, d), v in days.items()])

    def load_flags(self, dep: str, stations: dict, flags: dict) -> None:
        with closing(self._conn()) as c, c:
            c.executemany("INSERT OR IGNORE INTO station VALUES (?, ?, ?, ?, ?, ?)",
                          [(n, *v, dep) for n, v in stations.items()])
            c.executemany("INSERT OR REPLACE INTO flag VALUES (?, ?, ?, ?)",
                          [(n, d, *v) for (n, d), v in flags.items()])

    def load_vigilance(self, day: str, colours: dict[str, tuple[int, int]]) -> None:
        with closing(self._conn()) as c, c:
            c.execute("DELETE FROM vig WHERE day = ?", (day,))
            c.executemany("INSERT INTO vig VALUES (?, ?, ?, ?)",
                          [(day, dep, w, o) for dep, (w, o) in colours.items() if max(w, o) >= 3])
            c.execute("INSERT OR REPLACE INTO vigday VALUES (?)", (day,))

    def save_names(self, rows: list[dict]) -> None:
        with closing(self._conn()) as c, c:
            c.executemany("INSERT OR REPLACE INTO storm_name VALUES (?, ?, ?, ?, ?)",
                          [(r["name"], r["start"].isoformat(), r["end"].isoformat() if r["end"] else None, r["by"],
                            r["source"]) for r in rows])

    def names(self) -> list[dict]:
        with closing(self._conn()) as c:
            return [{"name": r["name"], "start": date.fromisoformat(r["first"]),
                     "end": date.fromisoformat(r["last"]) if r["last"] else None, "by": r["by"],
                     "source": r["source"]} for r in c.execute("SELECT * FROM storm_name ORDER BY first")]

    def last_day(self) -> str | None:
        """The last whole day the stations' gusts are loaded for (daily_max leaves out a day still incomplete)."""
        with closing(self._conn()) as c:
            r = c.execute("SELECT day FROM daymax WHERE hrs >= 20 ORDER BY day DESC LIMIT 1").fetchone()
            return r["day"] if r else None

    def warned(self, first: str, last: str) -> dict[str, dict[str, int]]:
        """Day → {département: colour} where a vent violent vigilance was orange (3) or red (4)."""
        out: dict[str, dict[str, int]] = {}
        with closing(self._conn()) as c:
            for r in c.execute("SELECT day, dep, wind FROM vig WHERE day BETWEEN ? AND ? AND wind >= 3", (first, last)):
                out.setdefault(r["day"], {})[r["dep"]] = r["wind"]
        return out

    def vigilance_days(self) -> set[str]:
        with closing(self._conn()) as c:
            return {r["day"] for r in c.execute("SELECT day FROM vigday")}

    # -- queries for the pages -----------------------------------------------------------------------------------
    def storm_days(self, limit: int = 60) -> list[dict]:
        ms = STORM_KMH / 3.6
        with closing(self._conn()) as c:
            rows = c.execute(f"""SELECT d.day, COUNT(*) n, MAX(d.fxi) top FROM daymax d JOIN station s USING (num)
                                WHERE d.fxi >= ? AND d.day >= ? AND COALESCE(s.alt, 0) < ?
                                      AND d.num NOT IN ({EXPOSED_SQL})
                                GROUP BY d.day HAVING n >= ? ORDER BY n DESC, d.day DESC LIMIT ?""",
                             (ms - 1e-9, HISTORY_FROM.isoformat(), LOWLAND_MAX_ALT, STORM_MIN_STATIONS,
                              limit)).fetchall()
        return [dict(r) for r in rows]

    def day(self, day: str) -> list[dict]:
        with closing(self._conn()) as c:
            rows = c.execute("""SELECT d.num, s.name, s.dep, s.lat, s.lon, s.alt, d.fxi, d.at, d.q, d.hrs FROM daymax d
                                JOIN station s USING (num) WHERE d.day = ? AND d.fxi IS NOT NULL
                                ORDER BY d.fxi DESC""", (day,)).fetchall()
        return [dict(r) for r in rows]


# -- sync ----------------------------------------------------------------------------------------------------------
def daily_max(path: Path, since: date) -> tuple[dict, dict]:
    """One département file → ({num: (name, lat, lon, alt)}, {(num, local day): (fxi, gust time UTC, quality, hours with a gust)})."""
    stations: dict = {}
    days: dict = {}
    lo = since.strftime("%Y%m%d")
    with gzip.open(path, "rt", encoding="utf-8", errors="replace", newline="") as fh:
        cols = fh.readline().rstrip("\r\n").split(";")
        ix = {c: i for i, c in enumerate(cols)}
        need = [ix.get(k) for k in ("NUM_POSTE", "NOM_USUEL", "LAT", "LON", "ALTI", "AAAAMMJJHH", "FXI", "QFXI", "HXI")]
        if None in need[:7]:
            return stations, days
        i_num, i_name, i_lat, i_lon, i_alt, i_t, i_fxi, i_q, i_h = need
        newest = ""
        for line in fh:
            p = line.rstrip("\r\n").split(";")
            if len(p) <= i_fxi or p[i_t][:8] < lo:
                continue
            newest = max(newest, p[i_t])
            fxi = mf._f(p[i_fxi])
            if fxi is None:
                continue
            num = p[i_num]
            if num not in stations:
                stations[num] = (p[i_name].strip(), mf._f(p[i_lat]), mf._f(p[i_lon]), mf._f(p[i_alt]))
            t = datetime.strptime(p[i_t], "%Y%m%d%H").replace(tzinfo=timezone.utc)
            at = mf._gust_time(t, p[i_h] if i_h is not None and i_h < len(p) else None) or t
            # The hour ending at t covers (t-1h, t]: its local day is that of the instant just before t.
            day = (t - timedelta(minutes=1)).astimezone(PARIS).date().isoformat()
            cur = days.get((num, day))
            hrs = (cur[3] if cur else 0) + 1
            if cur is None or fxi > cur[0]:
                days[(num, day)] = (fxi, at.isoformat(), p[i_q].strip() if i_q is not None and i_q < len(p) else "",
                                    hrs)
            else:
                days[(num, day)] = (*cur[:3], hrs)
    # The file stops at about 02:00 UTC of the day it was written: that day's first hours are not its storm. A day is
    # kept once its last hour is in the file.
    recent = datetime.now(PARIS).date() - timedelta(days=3)
    if newest:
        end = datetime.strptime(newest, "%Y%m%d%H").replace(tzinfo=timezone.utc)
        days = {(n, d): v for (n, d), v in days.items()
                if date.fromisoformat(d) < recent or local_day(date.fromisoformat(d), TZ).end_utc <= end}
    return stations, days


def daily_flags(path: Path, since: date) -> tuple[dict, dict]:
    """One département's daily "autres paramètres" file → ({num: (name, lat, lon, alt)},
    {(num, day): (grele, orag)}) for the days with hail or a thunderstorm on or after `since`."""
    stations: dict = {}
    flags: dict = {}
    lo = since.strftime("%Y%m%d")
    with gzip.open(path, "rt", encoding="utf-8", errors="replace", newline="") as fh:
        cols = fh.readline().rstrip("\r\n").split(";")
        ix = {c: i for i, c in enumerate(cols)}
        need = [ix.get(k) for k in ("NUM_POSTE", "NOM_USUEL", "LAT", "LON", "ALTI", "AAAAMMJJ", "GRELE", "ORAG")]
        if None in need:
            return stations, flags
        i_num, i_name, i_lat, i_lon, i_alt, i_d, i_g, i_o = need
        for line in fh:
            p = line.rstrip("\r\n").split(";")
            if len(p) <= max(i_g, i_o) or p[i_d][:8] < lo:
                continue
            g, o = p[i_g].strip() == "1", p[i_o].strip() == "1"
            if not (g or o):
                continue
            num = p[i_num]
            if num not in stations:
                stations[num] = (p[i_name].strip(), mf._f(p[i_lat]), mf._f(p[i_lon]), mf._f(p[i_alt]))
            d8 = p[i_d]
            flags[(num, f"{d8[:4]}-{d8[4:6]}-{d8[6:8]}")] = (int(g), int(o))
    return stations, flags


def _sync_flags(db: WindDB, dep: str, years: set[int], since: date, latest_only: bool) -> int:
    from . import quotidien
    total = 0
    for ref, family in quotidien.files_for(dep, years):
        if family != "autres-parametres" or (latest_only and not ref.latest):
            continue
        cached = (mf.cache_dir() / ref.name).exists()
        try:
            path, _ = mf.download(ref)
            stations, flags = daily_flags(path, since)
        except Exception as e:  # noqa: BLE001
            log.warning("flag sync: %s failed: %s", ref.name, e)
            continue
        finally:
            if not cached and not ref.latest:
                (mf.cache_dir() / ref.name).unlink(missing_ok=True)
        db.load_flags(dep, stations, flags)
        total += len(flags)
        log.info("flag sync: %s → %d station-days with hail or thunder", ref.name, len(flags))
    return total


def vigilance_colours(day: date) -> dict[str, tuple[int, int]]:
    """Département → (vent violent, orages): the highest colour the bulletins issued that day give for the day."""
    import json

    import requests

    from . import vigilance
    out: dict[str, tuple[int, int]] = {}
    for base in vigilance._bulletin_dirs(day):
        url = f"{base}/CDP_CARTE_EXTERNE.json"

        def fetch():
            r = requests.get(url, timeout=60, headers={"User-Agent": mf.USER_AGENT})
            r.raise_for_status()
            return r.content
        doc = json.loads(mf._retry(fetch))
        for per in doc["product"].get("periods", []):
            if per.get("echeance") != "J":
                continue
            for dom in per.get("timelaps", {}).get("domain_ids", []):
                cols = {ph.get("phenomenon_id"): int(ph.get("phenomenon_max_color_id") or 1)
                        for ph in dom.get("phenomenon_items", [])}
                w, o = out.get(dom.get("domain_id"), (1, 1))
                out[dom.get("domain_id")] = (max(w, cols.get("1", 1)), max(o, cols.get("3", 1)))
    return out


def sync_vigilance(db: WindDB, days: list[date]) -> int:
    """Read the vigilance colours of the given days (those not read yet; today's is read again)."""
    from .vigilance import FIRST_DAY
    done, today, n = db.vigilance_days(), datetime.now(PARIS).date(), 0
    for d in sorted(set(days)):
        if d < FIRST_DAY or d > today or (d.isoformat() in done and d < today - timedelta(days=1)):
            continue
        try:
            db.load_vigilance(d.isoformat(), vigilance_colours(d))
            n += 1
        except Exception as e:  # noqa: BLE001 — one missing day must not stop the others
            log.warning("vigilance sync: %s failed: %s", d, e)
    return n


def sync(db: WindDB, deps: list[str] | None = None, since: date = HISTORY_FROM, latest_only: bool = False) -> int:
    """Read the département files and store each station's daily maximum gust. Returns rows stored."""
    refs = mf.list_files()
    total = 0
    years = set(range(since.year, date.today().year + 1))
    for dep in deps or list(DEPARTEMENTS):
        for ref in mf.files_for(refs, dep, years):
            if latest_only and not ref.latest:
                continue
            cached = (mf.cache_dir() / ref.name).exists()
            try:
                path, _ = mf.download(ref)
                stations, days = daily_max(path, since)
            except Exception as e:  # noqa: BLE001 — one bad file must not stop the others
                log.warning("wind sync: %s failed: %s", ref.name, e)
                continue
            finally:
                # A full sync reads every département (several GB): keep only what was cached before, and the
                # small "latest" files, so the disk holds what orders actually use.
                if not cached and not ref.latest:
                    (mf.cache_dir() / ref.name).unlink(missing_ok=True)
            db.load(dep, stations, days)
            total += len(days)
            log.info("wind sync: %s → %d station-days", ref.name, len(days))
        total += _sync_flags(db, dep, years, since, latest_only)
    db.set_meta("synced", datetime.now(timezone.utc).replace(microsecond=0).isoformat())
    return total


CHECK_EVERY = 20 * 60        # how often the server asks whether yesterday's data is out
PROBE_DEPS = ("29", "59", "13", "75")   # Météo-France rewrites all its files within minutes; these four stand for them


def due(db: WindDB, now: datetime) -> bool:
    """Whether to read the files now: yesterday is missing and Météo-France has rewritten them since our last read,
    or nothing was read for a day (late corrections, new stations)."""
    synced = db.get_meta("synced")
    if not synced:
        return True
    last = datetime.fromisoformat(synced)
    if now - last >= timedelta(hours=24):
        return True
    yesterday = now.astimezone(PARIS).date() - timedelta(days=1)
    if (db.last_day() or "") >= yesterday.isoformat():
        return False
    refs = mf.list_files()
    stamps = [mf.last_modified(r) for dep in PROBE_DEPS for r in mf.files_for(refs, dep, {yesterday.year}) if r.latest]
    # all four: a sync started while the files are being written would read some old ones
    return bool(stamps) and all(s and s > last.timestamp() for s in stamps)


def refresh(db: WindDB) -> None:
    """One whole update: the measurements, the warnings, then the pages and the ones search engines may see."""
    started = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    from . import storms
    sync(db, latest_only=bool(db.get_meta("synced")))
    sync_vigilance(db, storms.vigilance_days_needed(db))
    db.set_meta("synced", started)        # the start: files rewritten while we were reading are read again
    data = storms.CACHE.get(db, wait=3600)     # rebuild the pages now, not on a visitor's request
    if data:    # release today's storm pages even on a day nobody asks for the sitemap
        storms.release(db, data, date.today())


def start(db: WindDB, after: list = ()) -> None:
    """Keep the storm pages current in a background thread. Every CHECK_EVERY: this season's names and today's
    warnings, and, as soon as Météo-France publishes a day (once a day, about 06:45 UTC), its measurements and pages.
    after: called after every round with whether new measurements came in (the emails to people waiting for a day,
    IndexNow)."""
    def loop():
        from . import live, names
        named_at = 0.0
        while True:
            new = False
            try:
                live.sync_now(db)             # the official warning on top of the storm pages
            except Exception:  # noqa: BLE001
                log.exception("latest warning bulletin failed")
            try:
                if time.monotonic() - named_at > 3 * 3600 or not named_at:
                    names.refresh(db, datetime.now(PARIS).date())
                    named_at = time.monotonic()
                today = datetime.now(PARIS).date()
                if storm_window(today):        # a named storm is passing: its warnings, for the banner
                    sync_vigilance(db, [today - timedelta(days=1), today])
                if due(db, datetime.now(timezone.utc)):
                    refresh(db)
                    new = True
            except Exception:  # noqa: BLE001
                log.exception("wind sync failed")
            for fn in after:
                try:
                    fn(new)
                except Exception:  # noqa: BLE001
                    log.exception("after the wind sync: %s failed", getattr(fn, "__name__", fn))
            time.sleep(CHECK_EVERY)
    threading.Thread(target=loop, name="fr-wind-sync", daemon=True).start()


# -- pages ---------------------------------------------------------------------------------------------------------
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre",
        "décembre"]


def day_fr(d: date) -> str:
    return f"{'1er' if d.day == 1 else d.day} {MOIS[d.month - 1]} {d.year}"


def kmh(ms: float) -> int:
    return int(round(ms * 3.6))


def named_for(day: str) -> tuple[str, str] | None:
    d = date.fromisoformat(day)
    for s, (name, a, b) in NAMED.items():
        if a <= d <= b:
            return s, name
    return None


BANNER_DAYS = 7              # a storm stays in the banner this long after its last day: the time to report damage


def storm_window(today: date) -> tuple[str, str, date, date] | None:
    """(slug, name, first day, last day) of the storm that is passing or has just passed, the newest one."""
    now = [(a, s, n, b) for s, (n, a, b) in NAMED.items() if a <= today <= b + timedelta(days=BANNER_DAYS)]
    if not now:
        return None
    a, s, n, b = max(now)
    return s, n, a, b


def day_path(day: str) -> str:
    return f"{PREFIX}/tempetes/{day}"


def hm(at: str) -> str:
    t = datetime.fromisoformat(at).astimezone(PARIS)
    return f"{t.hour:02d}h{t.minute:02d}"
