"""Storm history pages for France, built from measurements only: the highest gust of each Météo-France station for
each day (heure de Paris), from the same hourly files the reports use.

* /fr/tempetes — the windiest days since HISTORY_FROM (most stations at 100 km/h or more).
* /fr/tempetes/<date or storm slug> — one day: the strongest gusts by station and by département.
* /fr/rafales/<département> — the windiest days in one département.

Pages exist only for what the data shows (a day with at least STORM_MIN_STATIONS stations at 100 km/h or more; a
département with such days), so nothing is written about a storm we have not measured. Named storms only get their
name when they are in NAMED, with dates checked against Météo-France's storm pages.

`wxreport fr-wind sync` fills data/fr_wind.db (a long first run: every département file since HISTORY_FROM);
the server can refresh the "latest" files daily (FR_WIND_SYNC=1).
"""
import gzip
import logging
import sqlite3
import threading
import time
import unicodedata
from contextlib import closing
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from html import escape
from pathlib import Path
from zoneinfo import ZoneInfo

from . import PREFIX, TZ, meteofrance as mf
from ..timewin import local_day
from .departements import DEPARTEMENTS

log = logging.getLogger("wxreport.fr.wind")
HISTORY_FROM = date(2020, 1, 1)
STORM_KMH = 100
STORM_MIN_STATIONS = 5          # a "storm day" page needs at least this many stations at STORM_KMH or more
# Only stations below this altitude count towards a storm day or a département's storm list: summit stations
# (Pic du Midi, Mont Aigoual, the Alps) pass 100 km/h on ordinary days. Day pages still list every station.
LOWLAND_MAX_ALT = 800
PARIS = ZoneInfo(TZ)

# slug: (name, first day, last day). Only storms whose dates have been checked; add others the same way.
NAMED: dict[str, tuple[str, date, date]] = {
    "ciaran": ("Ciarán", date(2023, 11, 1), date(2023, 11, 2)),
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS station (num TEXT PRIMARY KEY, name TEXT, lat REAL, lon REAL, alt REAL, dep TEXT);
CREATE TABLE IF NOT EXISTS daymax (num TEXT, day TEXT, fxi REAL, at TEXT, q TEXT, hrs INTEGER,
                                  PRIMARY KEY (num, day));
CREATE INDEX IF NOT EXISTS daymax_day ON daymax(day);
CREATE TABLE IF NOT EXISTS meta (k TEXT PRIMARY KEY, v TEXT);
"""


def slug(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return "-".join("".join(c if c.isalnum() else " " for c in s).split())


DEP_BY_SLUG = {slug(name): code for code, (name, _, _) in DEPARTEMENTS.items()}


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

    # -- queries for the pages -----------------------------------------------------------------------------------
    def storm_days(self, limit: int = 60) -> list[dict]:
        ms = STORM_KMH / 3.6
        with closing(self._conn()) as c:
            rows = c.execute("""SELECT d.day, COUNT(*) n, MAX(d.fxi) top FROM daymax d JOIN station s USING (num)
                                WHERE d.fxi >= ? AND d.day >= ? AND COALESCE(s.alt, 0) < ?
                                GROUP BY d.day HAVING n >= ? ORDER BY n DESC, d.day DESC LIMIT ?""",
                             (ms - 1e-9, HISTORY_FROM.isoformat(), LOWLAND_MAX_ALT, STORM_MIN_STATIONS,
                              limit)).fetchall()
        return [dict(r) for r in rows]

    def day(self, day: str) -> list[dict]:
        with closing(self._conn()) as c:
            rows = c.execute("""SELECT d.num, s.name, s.dep, s.lat, s.lon, d.fxi, d.at, d.q, d.hrs FROM daymax d
                                JOIN station s USING (num) WHERE d.day = ? AND d.fxi IS NOT NULL
                                ORDER BY d.fxi DESC""", (day,)).fetchall()
        return [dict(r) for r in rows]

    def dep_days(self, dep: str, limit: int = 40) -> list[dict]:
        ms = STORM_KMH / 3.6
        with closing(self._conn()) as c:
            rows = c.execute("""SELECT d.day, MAX(d.fxi) top, COUNT(*) n,
                                (SELECT s2.name FROM daymax d2 JOIN station s2 USING (num) WHERE d2.day = d.day
                                 AND s2.dep = ? AND COALESCE(s2.alt, 0) < ? ORDER BY d2.fxi DESC LIMIT 1) station
                                FROM daymax d JOIN station s USING (num) WHERE s.dep = ? AND d.fxi >= ?
                                AND d.day >= ? AND COALESCE(s.alt, 0) < ? GROUP BY d.day ORDER BY top DESC LIMIT ?""",
                             (dep, LOWLAND_MAX_ALT, dep, ms - 1e-9, HISTORY_FROM.isoformat(), LOWLAND_MAX_ALT,
                              limit)).fetchall()
        return [dict(r) for r in rows]

    def deps_with_storms(self) -> list[str]:
        ms = STORM_KMH / 3.6
        with closing(self._conn()) as c:
            rows = c.execute("""SELECT DISTINCT s.dep FROM daymax d JOIN station s USING (num)
                                WHERE d.fxi >= ? AND d.day >= ? AND COALESCE(s.alt, 0) < ?""",
                               (ms - 1e-9, HISTORY_FROM.isoformat(), LOWLAND_MAX_ALT)).fetchall()
        return sorted(r["dep"] for r in rows if r["dep"] in DEPARTEMENTS)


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
        for line in fh:
            p = line.rstrip("\r\n").split(";")
            if len(p) <= i_fxi or p[i_t][:8] < lo:
                continue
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
    return stations, days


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
    db.set_meta("synced", datetime.now(timezone.utc).replace(microsecond=0).isoformat())
    return total


def start(db: WindDB) -> None:
    """Refresh the 'latest' files once a day in a background thread."""
    def loop():
        while True:
            try:
                sync(db, latest_only=bool(db.get_meta("synced")))
            except Exception:  # noqa: BLE001
                log.exception("wind sync failed")
            time.sleep(24 * 3600)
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


def day_path(day: str) -> str:
    return f"{PREFIX}/tempetes/{day}"


def dep_path(dep: str) -> str:
    return f"{PREFIX}/rafales/{slug(DEPARTEMENTS[dep][0])}"


def hm(at: str) -> str:
    t = datetime.fromisoformat(at).astimezone(PARIS)
    return f"{t.hour:02d}h{t.minute:02d}"


@dataclass
class PageOut:
    title: str
    h1: str
    description: str
    body: str
    crumbs: list[tuple[str, str]]


def index_page(days: list[dict], synced: str | None, cta: str) -> PageOut:
    rows = []
    for d in days:
        n = named_for(d["day"])
        label = day_fr(date.fromisoformat(d["day"])) + (f" — tempête {escape(n[1])}" if n else "")
        rows.append(f'<tr><th scope="row"><a href="{day_path(d["day"])}">{label}</a></th><td>{d["n"]}</td>'
                    f'<td>{kmh(d["top"])} km/h</td></tr>')
    table = ('<table class="rs-tbl"><thead><tr><th scope="col">Jour</th><th scope="col">Stations à 100 km/h ou plus'
             '</th><th scope="col">Plus forte rafale</th></tr></thead><tbody>' + "".join(rows) + "</tbody></table>")
    deps = "".join(f'<a href="{dep_path(c)}">{escape(n)}</a> ' for c, (n, _, _) in sorted(DEPARTEMENTS.items(),
                                                                                         key=lambda x: x[1][0]))
    body = (f"<p class=\"lede\">Les jours de vent les plus forts en France depuis {HISTORY_FROM.year}, classés par "
            f"nombre de stations Météo-France ayant mesuré une rafale d'au moins {STORM_KMH} km/h. Choisissez un jour "
            f"pour voir les rafales station par station.</p>{table}<h2>Par département</h2><p class=\"dep-links\">"
            f"{deps}</p>{cta}<p class=\"fine\">Source : Météo-France, données horaires publiques (Licence Ouverte)."
            f"{' Mise à jour : ' + synced[:10] + '.' if synced else ''}</p>")
    return PageOut(f"Tempêtes en France depuis {HISTORY_FROM.year} : les jours de rafales à 100 km/h — Weather Evidence",
                   "Tempêtes et coups de vent en France",
                   f"Les jours de tempête en France depuis {HISTORY_FROM.year} : combien de stations Météo-France ont "
                   f"mesuré {STORM_KMH} km/h, et les plus fortes rafales.", body,
                   [("Accueil", PREFIX), ("Tempêtes", f"{PREFIX}/tempetes")])


def day_page(day: str, rows: list[dict], cta: str) -> PageOut:
    d = date.fromisoformat(day)
    n = named_for(day)
    strong = [r for r in rows if kmh(r["fxi"]) >= STORM_KMH]
    by_dep: dict[str, int] = {}
    for r in strong:
        by_dep[r["dep"]] = by_dep.get(r["dep"], 0) + 1
    expected = local_day(d, TZ).hours

    def gust(r) -> str:
        v = f"<b>{kmh(r['fxi'])} km/h</b>"
        gap = expected - (r.get("hrs") or expected)
        return f"au moins {v} <small>({gap} h sans mesure)</small>" if gap > 0 else v
    top = "".join(f'<tr><th scope="row">{escape(r["name"].title())}</th><td><a href="{dep_path(r["dep"])}">'
                  f'{escape(DEPARTEMENTS.get(r["dep"], ("?",))[0])}</a></td><td>{gust(r)}</td>'
                  f'<td>{hm(r["at"])}</td></tr>' for r in rows[:40] if r["dep"] in DEPARTEMENTS)
    deps = "".join(f'<li><a href="{dep_path(k)}">{escape(DEPARTEMENTS[k][0])}</a> : {v} station(s)</li>'
                   for k, v in sorted(by_dep.items(), key=lambda x: -x[1]) if k in DEPARTEMENTS)
    name = f"Tempête {n[1]}" if n else "Coup de vent"
    h1 = f"{name} du {day_fr(d)} : les rafales mesurées"
    lede = (f"Le {day_fr(d)}, {len(strong)} station(s) Météo-France ont mesuré une rafale d'au moins {STORM_KMH} km/h"
            f"{', la plus forte : ' + str(kmh(rows[0]['fxi'])) + ' km/h à ' + escape(rows[0]['name'].title()) if rows else ''}"
            f". Heures en heure de Paris ; journée de 0 h à 24 h.")
    body = (f'<p class="lede">{lede}</p><h2>Les plus fortes rafales</h2><table class="rs-tbl"><thead><tr>'
            f'<th scope="col">Station</th><th scope="col">Département</th><th scope="col">Rafale max</th>'
            f'<th scope="col">Heure</th></tr></thead><tbody>{top}</tbody></table>'
            f'<h2>Départements touchés</h2><ul>{deps or "<li>Aucun département à 100 km/h.</li>"}</ul>{cta}'
            f'<p class="fine">Source : Météo-France, données horaires publiques (Licence Ouverte). Valeurs récentes '
            f'éventuellement non encore validées par Météo-France. « Au moins » : la station n\'a pas transmis toutes '
            f'les heures du jour, la rafale réelle a pu être plus forte.</p>')
    title = (f"{name} ({day_fr(d)}) : rafales mesurées par station" if n else
             f"Tempête du {day_fr(d)} : rafales mesurées par station")
    return PageOut(f"{title} — Weather Evidence", h1,
                   f"{name} du {day_fr(d)} : {len(strong)} stations à {STORM_KMH} km/h ou plus, rafales station par "
                   f"station et par département, d'après Météo-France.", body,
                   [("Accueil", PREFIX), ("Tempêtes", f"{PREFIX}/tempetes"), (day_fr(d), day_path(day))])


def dep_page(dep: str, rows: list[dict], cta: str) -> PageOut:
    name = DEPARTEMENTS[dep][0]
    items = "".join(f'<tr><th scope="row"><a href="{day_path(r["day"])}">{day_fr(date.fromisoformat(r["day"]))}</a>'
                    f'{" — tempête " + escape(named_for(r["day"])[1]) if named_for(r["day"]) else ""}</th>'
                    f'<td><b>{kmh(r["top"])} km/h</b></td><td>{escape((r["station"] or "").title())}</td>'
                    f'<td>{r["n"]}</td></tr>' for r in rows)
    body = (f'<p class="lede">Les jours où au moins une station Météo-France du département {escape(name)} ({dep}) a '
            f'mesuré une rafale de {STORM_KMH} km/h ou plus depuis {HISTORY_FROM.year}, du plus fort au moins fort.</p>'
            f'<table class="rs-tbl"><thead><tr><th scope="col">Jour</th><th scope="col">Plus forte rafale</th>'
            f'<th scope="col">Station</th><th scope="col">Stations à 100 km/h ou plus</th></tr></thead>'
            f'<tbody>{items}</tbody></table>{cta}<p class="fine">Source : Météo-France, données horaires publiques '
            f'(Licence Ouverte).</p>')
    return PageOut(f"Tempêtes en {name} ({dep}) : rafales de {STORM_KMH} km/h depuis {HISTORY_FROM.year} — Weather Evidence",
                   f"Tempêtes et rafales en {name}",
                   f"Les jours de tempête en {name} depuis {HISTORY_FROM.year} : rafales de {STORM_KMH} km/h ou plus "
                   f"mesurées par les stations Météo-France du département.", body,
                   [("Accueil", PREFIX), ("Tempêtes", f"{PREFIX}/tempetes"), (name, dep_path(dep))])
