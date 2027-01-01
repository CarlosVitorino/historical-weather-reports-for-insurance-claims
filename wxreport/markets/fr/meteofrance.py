"""Météo-France hourly station observations ("Données climatologiques de base – horaires").

Published on meteo.data.gouv.fr under the Licence Ouverte / Etalab 2.0 (free reuse, including commercial, with
attribution). One gzipped CSV per département and period, e.g. H_33_latest-2024-2025.csv.gz, ';'-separated, one
row per station and hour:

    NUM_POSTE;NOM_USUEL;LAT;LON;ALTI;AAAAMMJJHH;RR1;QRR1;...;FF;QFF;DD;QDD;FXY;QFXY;...;FXI;QFXI;DXI;QDXI;HXI;QHXI;...;T;QT;...

* AAAAMMJJHH: the hour in UTC; a value covers the hour that ENDS at that time.
* FF: mean wind at 10 m over 10 minutes (m/s); FXY: highest FF in the hour; DD: its direction (degrees).
* FXI: highest instantaneous gust in the hour (m/s), DXI its direction, HXI its time (hhmm, UTC).
* RR1: rain in the hour (mm). T: air temperature (°C).
* Q<x>: quality code of <x>. 0 protected, 1 validated, 2 doubtful (being checked), 9 filtered (not yet validated).

Files are large (tens of MB), so they are kept in a shared cache and only the rows the report needs (stations
within RADIUS_KM, hours in the window) go into the report's snapshot, with the full file's URL and SHA-256. The
report is then a pure function of its snapshot, as for the US sources.
"""
import csv
import gzip
import hashlib
import io
import json
import logging
import os
import re
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

from ...geo import bearing_deg, compass
from ...snapshot import USER_AGENT, Snapshot, SourceUnavailable
from ...geo import distance_km as km

log = logging.getLogger("wxreport.markets.fr.meteofrance")

DATASET = "https://www.data.gouv.fr/api/1/datasets/donnees-climatologiques-de-base-horaires/"
FILE_BASE = "https://meteofrance.s3.sbg.io.cloud.ovh.net/data/synchro_ftp/BASE/HOR/"
LICENCE = "Météo-France, données publiques — Licence Ouverte / Etalab 2.0"
RADIUS_KM = 50          # stations considered around the address
FILE_RE = re.compile(r"^H_(?P<dep>\d[\dAB])_(?:(?P<kind>previous|latest)-)?(?P<y0>\d{4})-(?P<y1>\d{4})"
                     r"(?:_(?P<suffix>[^.]+))?\.csv\.gz$")
LATEST_MAX_AGE_H = 12   # re-download a "latest" file older than this; older periods never change
QUALITY = {"0": "protégée", "1": "validée", "2": "douteuse (en vérification)", "9": "brute, non encore validée"}


def cache_dir() -> Path:
    return Path(os.environ.get("DATA_DIR", "data")) / "cache" / "meteofrance"


# -- which files ---------------------------------------------------------------------------------------------------
@dataclass(frozen=True)
class FileRef:
    name: str          # H_33_latest-2024-2025.csv.gz
    url: str
    dep: str
    y0: int
    y1: int
    latest: bool

    def covers(self, year: int) -> bool:
        return self.y0 <= year <= self.y1


def parse_name(name: str, url: str = "") -> FileRef | None:
    m = FILE_RE.match(name)
    if not m:
        return None
    suffix = (m["suffix"] or "").lower()
    if suffix and "vent" not in suffix and "rr-t" not in suffix:
        return None          # an "autres paramètres" split: no wind or rain in it
    return FileRef(name, url or FILE_BASE + name, m["dep"], int(m["y0"]), int(m["y1"]), m["kind"] == "latest")


BUCKET = FILE_BASE.split("/data/", 1)[0]


def bucket_keys(key_prefix: str, s=None) -> list[dict]:
    """Files under key_prefix in Météo-France's object store (S3 ListObjectsV2, paged): [{title, url}]."""
    import xml.etree.ElementTree as ET
    s = s or requests
    ns = {"s3": "http://s3.amazonaws.com/doc/2006-03-01/"}
    bucket = BUCKET
    out, token = [], None
    while True:
        params = {"list-type": "2", "prefix": key_prefix}
        if token:
            params["continuation-token"] = token

        def fetch():
            r = s.get(bucket + "/", params=params, timeout=60, headers={"User-Agent": USER_AGENT})
            r.raise_for_status()
            return r.content
        root = ET.fromstring(_retry(fetch))
        for c in root.findall("s3:Contents", ns):
            key = c.findtext("s3:Key", "", ns)
            out.append({"title": key.rsplit("/", 1)[-1], "url": f"{bucket}/{key}"})
        token = root.findtext("s3:NextContinuationToken", None, ns)
        if root.findtext("s3:IsTruncated", "false", ns) != "true" or not token:
            return out


def _bucket_listing(s) -> list[dict]:
    """The hourly files straight from the object store data.gouv.fr links to."""
    return bucket_keys("data/" + FILE_BASE.split("/data/", 1)[1] + "H_", s)


def _datagouv_listing(s) -> list[dict]:
    def fetch():
        r = s.get(DATASET, timeout=60, headers={"User-Agent": USER_AGENT})
        r.raise_for_status()
        return r.json()
    return [{"title": x.get("title") or "", "url": x.get("url") or ""} for x in _retry(fetch).get("resources", [])]


def list_files(session: requests.Session | None = None) -> list[FileRef]:
    """Every hourly file in the dataset (cached for a few hours).

    Read from the object store that data.gouv.fr's catalogue points to; the data.gouv.fr API is the fallback (it
    refuses some cloud addresses). A stale cached list beats none when both fail.
    """
    path = cache_dir() / "catalogue.json"
    if path.exists() and time.time() - path.stat().st_mtime < 6 * 3600:
        data = json.loads(path.read_text())
    else:
        s = session or requests
        data = None
        for source in (_bucket_listing, _datagouv_listing):
            try:
                data = source(s)
                if data:
                    break
            except (requests.RequestException, ValueError, SyntaxError) as e:  # SyntaxError: bad XML
                log.warning("Météo-France file list from %s failed: %s", source.__name__, e)
        if not data:
            if path.exists():
                data = json.loads(path.read_text())
            else:
                raise requests.ConnectionError("Météo-France file list unavailable")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(data))
    out = []
    for x in data:
        name = x["url"].rsplit("/", 1)[-1] or x["title"]
        ref = parse_name(name, x["url"])
        if ref:
            out.append(ref)
    return out


def files_for(refs: list[FileRef], dep: str, years: set[int]) -> list[FileRef]:
    """The files of one département holding the given years (a year at a period boundary may need two)."""
    mine = [r for r in refs if r.dep == dep and any(r.covers(y) for y in years)]
    # If a year is in both a "previous" and a "latest" file (overlap during the yearly roll-over), prefer latest.
    out = []
    for y in sorted(years):
        hit = sorted((r for r in mine if r.covers(y)), key=lambda r: (not r.latest, r.y0))
        if hit and hit[0] not in out:
            out.append(hit[0])
    return out


def _retry(fn, tries: int = 4, wait: float = 2.0):
    """data.gouv.fr and its file store sometimes reset connections: retry those, with backoff, not HTTP errors."""
    for i in range(tries):
        try:
            return fn()
        except (requests.ConnectionError, requests.Timeout):
            if i == tries - 1:
                raise
            time.sleep(wait * 2 ** i)


# Météo-France rewrites the "latest" files once a day (about 06:45 UTC, with the hours up to about 02:00 UTC), so a
# copy taken at 05:00 misses most of yesterday although it is only hours old. A copy is checked against the store's
# Last-Modified at most every RECHECK_S; when the store doesn't answer, LATEST_MAX_AGE_H decides as before.
RECHECK_S = 20 * 60
_checked: dict[str, tuple[float, float]] = {}      # file name → (when we asked, its Last-Modified as a timestamp)


def last_modified(ref: FileRef) -> float | None:
    """When Météo-France last rewrote this file (Unix time), asked at most every RECHECK_S. None: no answer."""
    from email.utils import parsedate_to_datetime
    asked, stamp = _checked.get(ref.name, (0.0, 0.0))
    if time.time() - asked < RECHECK_S:
        return stamp or None
    try:
        r = requests.head(ref.url, timeout=8, allow_redirects=True, headers={"User-Agent": USER_AGENT})
        r.raise_for_status()
        stamp = parsedate_to_datetime(r.headers["Last-Modified"]).timestamp()
    except (requests.RequestException, KeyError, TypeError, ValueError):
        stamp = 0.0
    _checked[ref.name] = (time.time(), stamp)
    return stamp or None


def is_fresh(ref: FileRef, path: Path) -> bool:
    """True when the cached copy can be used: an older period's file always, a "latest" one until it is rewritten."""
    if not path.exists():
        return False
    if not ref.latest:
        return True
    got = path.stat().st_mtime
    if time.time() - got >= LATEST_MAX_AGE_H * 3600:
        return False
    stamp = last_modified(ref)
    return stamp is None or stamp <= got


def download(ref: FileRef) -> tuple[Path, str]:
    """The file in the shared cache (downloading it if missing or stale), and when it was retrieved."""
    d = cache_dir()
    d.mkdir(parents=True, exist_ok=True)
    path = d / ref.name
    if not is_fresh(ref, path):
        tmp = path.with_suffix(".part")

        def fetch():
            with requests.get(ref.url, stream=True, timeout=300, headers={"User-Agent": USER_AGENT}) as r:
                r.raise_for_status()
                with tmp.open("wb") as f:
                    for chunk in r.iter_content(1 << 20):
                        f.write(chunk)
        _retry(fetch)
        tmp.replace(path)
    retrieved = datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).replace(microsecond=0).isoformat()
    return path, retrieved


# -- extraction ----------------------------------------------------------------------------------------------------
def _f(s: str | None) -> float | None:
    if s is None:
        return None
    s = s.strip().replace(",", ".")
    if not s:
        return None
    try:
        return float(s)
    except ValueError:
        return None


def extract(raw_gz: bytes | Path, lat: float, lon: float, start: datetime, end: datetime,
            radius_km: float = RADIUS_KM) -> bytes:
    """Rows of stations within radius_km of the point whose hour lies in [start, end] (UTC), as CSV bytes with
    the file's own header. Streams the file: a département file can hold millions of rows."""
    lo, hi = start.strftime("%Y%m%d%H"), end.strftime("%Y%m%d%H")
    fh = gzip.open(raw_gz) if isinstance(raw_gz, Path) else gzip.GzipFile(fileobj=io.BytesIO(raw_gz))
    near: dict[str, bool] = {}
    out = io.StringIO()
    with io.TextIOWrapper(fh, encoding="utf-8", errors="replace", newline="") as text:
        header = text.readline()
        cols = header.rstrip("\r\n").split(";")
        try:
            i_num, i_lat, i_lon, i_t = (cols.index(c) for c in ("NUM_POSTE", "LAT", "LON", "AAAAMMJJHH"))
        except ValueError as e:
            raise SourceUnavailable(f"unexpected Météo-France file layout: {header[:200]!r}") from e
        out.write(header if header.endswith("\n") else header + "\n")
        for line in text:
            parts = line.split(";", i_t + 1)
            if len(parts) <= i_t:
                continue
            t = parts[i_t].strip()
            if not (lo <= t <= hi):
                continue
            num = parts[i_num]
            ok = near.get(num)
            if ok is None:
                la, lo_ = _f(parts[i_lat]), _f(parts[i_lon])
                ok = near[num] = la is not None and lo_ is not None and km(lat, lon, la, lo_) <= radius_km
            if ok:
                out.write(line if line.endswith("\n") else line + "\n")
    return out.getvalue().encode()


# -- model ---------------------------------------------------------------------------------------------------------
@dataclass(frozen=True)
class Station:
    num: str
    name: str
    lat: float
    lon: float
    alt: float | None
    distance_km: float
    bearing: float

    @property
    def where(self) -> str:
        if self.distance_km < 0.05:
            return "à l'adresse"
        return f"{self.distance_km:.1f} km {compass_fr(self.bearing)}".replace(".", ",")


def station_at(num: str, name: str, la: float, lo: float, alt: float | None, lat: float, lon: float) -> Station:
    """A station with its distance and direction from the address (lat, lon)."""
    return Station(num, name or num, la, lo, alt, km(lat, lon, la, lo), bearing_deg(lat, lon, la, lo))


@dataclass(frozen=True)
class Hour:
    t: datetime                 # end of the hour, UTC
    ff: float | None = None     # m/s
    dd: float | None = None
    fxy: float | None = None
    fxi: float | None = None
    dxi: float | None = None
    gust_at: datetime | None = None
    rr1: float | None = None    # mm
    temp: float | None = None   # °C
    q_fxi: str = ""
    q_rr1: str = ""
    tn: float | None = None     # lowest temperature during the hour, °C
    vv: float | None = None     # visibility, m (main stations)
    road: float | None = None   # road surface temperature (TCHAUSSEE), °C, where measured
    snow_cm: float | None = None    # snow depth (NEIGETOT), cm
    ww: int | None = None       # present weather at the hour (WMO code 4677, main stations): thunder, hail...


@dataclass
class StationDay:
    station: Station
    hours: list[Hour] = field(default_factory=list)   # the whole window, sorted

    def within(self, start: datetime, end: datetime) -> list[Hour]:
        """Hours ending in (start, end]: the hours of a local day."""
        return [h for h in self.hours if start < h.t <= end]

    @property
    def has_gusts(self) -> bool:
        return any(h.fxi is not None for h in self.hours)

    @property
    def has_wind(self) -> bool:
        return any(h.ff is not None or h.fxi is not None for h in self.hours)


def max_gust(hours: list[Hour]) -> Hour | None:
    with_gust = [h for h in hours if h.fxi is not None]
    return max(with_gust, key=lambda h: (h.fxi, -h.t.timestamp())) if with_gust else None


def rain_total(hours: list[Hour], expected: int) -> tuple[float | None, int]:
    """Sum of RR1 and the number of hours without a value (the total is then a minimum)."""
    vals = [h.rr1 for h in hours if h.rr1 is not None]
    return (round(sum(vals), 1) if vals else None), expected - len(vals)


COMPASS_FR = {"N": "N", "NNE": "NNE", "NE": "NE", "ENE": "ENE", "E": "E", "ESE": "ESE", "SE": "SE", "SSE": "SSE",
              "S": "S", "SSW": "SSO", "SW": "SO", "WSW": "OSO", "W": "O", "WNW": "ONO", "NW": "NO", "NNW": "NNO"}


def compass_fr(bearing: float) -> str:
    return COMPASS_FR[compass(bearing)]


def parse(extract_bytes: bytes, lat: float, lon: float) -> dict[str, StationDay]:
    """Station → its hours, from one or more extracts."""
    out: dict[str, StationDay] = {}
    reader = csv.DictReader(io.StringIO(extract_bytes.decode("utf-8", "replace")), delimiter=";")
    for row in reader:
        num = (row.get("NUM_POSTE") or "").strip()
        la, lo = _f(row.get("LAT")), _f(row.get("LON"))
        ts = (row.get("AAAAMMJJHH") or "").strip()
        if not num or la is None or lo is None or len(ts) != 10:
            continue
        sd = out.get(num)
        if sd is None:
            st = Station(num, (row.get("NOM_USUEL") or num).strip(), la, lo, _f(row.get("ALTI")),
                         km(lat, lon, la, lo), bearing_deg(lat, lon, la, lo))
            sd = out[num] = StationDay(st)
        t = datetime.strptime(ts, "%Y%m%d%H").replace(tzinfo=timezone.utc)
        sd.hours.append(Hour(t=t, ff=_f(row.get("FF")), dd=_f(row.get("DD")), fxy=_f(row.get("FXY")),
                             fxi=_f(row.get("FXI")), dxi=_f(row.get("DXI")), gust_at=_gust_time(t, row.get("HXI")),
                             rr1=_f(row.get("RR1")), temp=_f(row.get("T")),
                             q_fxi=(row.get("QFXI") or "").strip(), q_rr1=(row.get("QRR1") or "").strip(),
                             tn=_f(row.get("TN")), vv=_f(row.get("VV")), road=_f(row.get("TCHAUSSEE")),
                             snow_cm=_f(row.get("NEIGETOT")), ww=_ww(row.get("WW"))))
    for sd in out.values():
        seen = {}
        for h in sd.hours:               # one row per hour (two extracts can overlap at a period boundary)
            seen[h.t] = h
        sd.hours = [seen[t] for t in sorted(seen)]
    return out


def _ww(v: str | None) -> int | None:
    x = _f(v)
    return None if x is None else int(x)


def _gust_time(hour_end: datetime, hxi: str | None) -> datetime | None:
    """HXI is hhmm (UTC) within the hour ending at hour_end; a gust at 23:40 belongs to the hour ending 00 UTC."""
    v = _f(hxi)
    if v is None:
        return None
    hh, mm = divmod(int(v), 100)
    if hh > 23 or mm > 59:
        return None
    t = hour_end.replace(hour=hh, minute=mm)
    if t > hour_end:
        t -= timedelta(days=1)
    return t


# -- collection into a snapshot ------------------------------------------------------------------------------------
PREFIX = "meteofrance_hor_"


def collect(snap: Snapshot, lat: float, lon: float, deps: list[str], start: datetime, end: datetime,
            radius_km: float = RADIUS_KM) -> tuple[list[StationDay], list[str]]:
    """Stations within radius_km with their hours in [start, end], nearest first, and notes on anything missing.

    Replays the snapshot's extracts when it has them; otherwise reads the département files (shared cache) and
    stores the extracts."""
    notes: list[str] = []
    stored = sorted(n for n in snap.sources if n.startswith(PREFIX))
    complete = stored and all(snap.sources[n]["status"] == "ok" for n in stored)
    if snap.frozen_at or snap.offline or complete:
        names = [n for n in stored if n != PREFIX + "catalogue"]
    else:
        for n in stored:                 # an open snapshot retries what failed before
            del snap.sources[n]
        names = []
        try:
            refs = list_files()
        except (requests.RequestException, ValueError) as e:
            snap.record_error(PREFIX + "catalogue", DATASET, f"{type(e).__name__}: {e}")
            raise SourceUnavailable(f"Météo-France catalogue unavailable: {e}") from e
        years = {start.year, end.year}
        for dep in deps:
            files = files_for(refs, dep, years)
            if not files:
                notes.append(f"Aucun fichier Météo-France pour le département {dep} et cette période.")
            for ref in files:
                name = f"{PREFIX}{ref.name.removesuffix('.csv.gz')}"
                names.append(name)
                try:
                    path, retrieved = download(ref)
                    body = extract(path, lat, lon, start, end, radius_km)
                except (requests.RequestException, OSError, EOFError, SourceUnavailable) as e:
                    snap.record_error(name, ref.url, f"{type(e).__name__}: {e}")
                    continue
                full = hashlib.sha256(path.read_bytes()).hexdigest()
                snap.put(name, body, url=ref.url, retrieved_at=retrieved,
                         params={"extract": {"lat": round(lat, 6), "lon": round(lon, 6), "radius_km": radius_km,
                                             "from_utc": start.isoformat(), "to_utc": end.isoformat()},
                                 "file_sha256": full, "file_bytes": path.stat().st_size})
    stations: dict[str, StationDay] = {}
    failed = []
    for name in names:
        body = snap.read(name)
        if body is None:
            failed.append(name.removeprefix(PREFIX))
            continue
        for num, sd in parse(body, lat, lon).items():
            if num in stations:
                merged = {h.t: h for h in stations[num].hours + sd.hours}
                stations[num].hours = [merged[t] for t in sorted(merged)]
            else:
                stations[num] = sd
    if failed:
        notes.append("Fichiers Météo-France indisponibles lors de la constitution du relevé : " + ", ".join(failed)
                     + ". Les stations de ces fichiers n'apparaissent pas.")
    return sorted(stations.values(), key=lambda s: s.station.distance_km), notes
