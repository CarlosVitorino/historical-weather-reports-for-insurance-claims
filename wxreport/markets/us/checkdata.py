"""Measurements for the US free check, read on demand from NOAA GHCNh (the hourly station files the report reads).

A check needs three local days (the day before, the day, the day after) at the stations nearest the address. GHCNh
publishes one file per station and year (tens of MB for a busy airport), so:
* the year file sits in a shared cache (DATA_DIR/cache/ghcnh); the current year's file is refreshed after 12 h;
* the three days of one station are extracted once and kept (a few kB), so every other check near that station on
  those days reads only the extract. An extract of a day older than SETTLED_DAYS is never refreshed.

The first check around a place and date has to download those year files, which can take minutes for a busy area
in the current year. A visitor waits at most WAIT_S (stations_within): past that the answer is given from the storm
reports alone while the download goes on in the background, so the next check there is instant. The page shows a
progress state meanwhile (static/check.js). The free check covers dates from FREE_FROM; the report itself goes back further.
"""
import logging
import os
import threading
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeout
from datetime import date, timedelta
from pathlib import Path

import requests

from ...snapshot import USER_AGENT, SourceUnavailable
from .sources import ghcnh
from ...timewin import LocalDay, local_day

log = logging.getLogger("wxreport.markets.us.checkdata")
FREE_FROM = date(2020, 1, 1)
MAX_STATIONS = 3          # stations that reported, nearest first
MAX_CANDIDATES = 6        # nearest stations with a file for the year tried
MAX_LOOKUPS = 40          # nearest stations looked up at all: closed stations have no file and don't count
RADIUS_MI = 30.0
FRESH_H = 12              # a year file still being written is downloaded again after this
LIST_FRESH_DAYS = 30
SETTLED_DAYS = 10         # GHCNh adds late reports for a few days; after this an extract is final
WAIT_S = 8                # the longest a visitor waits for the station measurements (stations_within)
_locks: dict[str, threading.Lock] = defaultdict(threading.Lock)
_pool = ThreadPoolExecutor(max_workers=4, thread_name_prefix="free-check")


def cache_dir() -> Path:
    return Path(os.environ.get("DATA_DIR", "data")) / "cache" / "ghcnh"


def window(day: date, tz: str) -> LocalDay:
    """Local day-1 .. day+1, plus the hour after (hour-ending precipitation totals)."""
    start = local_day(day - timedelta(days=1), tz).start_utc
    end = local_day(day + timedelta(days=1), tz).end_utc + timedelta(hours=1)
    return LocalDay(day, tz, start, end)


def _age_h(path: Path) -> float:
    return (time.time() - path.stat().st_mtime) / 3600


def _get(url: str, dest: Path) -> bool:
    """Download url to dest; False on 404 (no file for that station and year)."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    with requests.get(url, stream=True, timeout=120, headers={"User-Agent": USER_AGENT}) as r:
        if r.status_code == 404:
            return False
        r.raise_for_status()
        with tmp.open("wb") as f:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)
    tmp.replace(dest)
    return True


def candidates(lat: float, lon: float) -> list[ghcnh.Station]:
    path = cache_dir() / "ghcnh-station-list.csv"
    with _locks[path.name]:
        if not path.exists() or _age_h(path) > LIST_FRESH_DAYS * 24:
            try:
                _get(ghcnh.STATION_LIST, path)
            except requests.RequestException as e:
                if not path.exists():
                    raise SourceUnavailable(f"GHCNh station list unavailable: {e}") from e
    found = ghcnh.stations_near(path.read_text("utf-8", "replace"), lat, lon)
    return [s for s in found if s.distance_mi <= RADIUS_MI][:MAX_LOOKUPS]


def _extract_path(st: ghcnh.Station, day: date) -> Path:
    return cache_dir() / "check" / f"{st.id}_{day.isoformat()}.psv"


def _settled(path: Path, day: date) -> bool:
    return path.exists() and (day <= date.today() - timedelta(days=SETTLED_DAYS) or _age_h(path) < FRESH_H)


def _extract(st: ghcnh.Station, day: date, w: LocalDay) -> str:
    out = _extract_path(st, day)
    with _locks[out.name]:
        if _settled(out, day):
            return out.read_text("utf-8")
        lo, hi = w.start_utc.strftime("%Y-%m-%dT%H:%M"), w.end_utc.strftime("%Y-%m-%dT%H:%M")
        header, rows = "", []
        for y in sorted({w.start_utc.year, w.end_utc.year}):
            src = cache_dir() / f"GHCNh_{st.id}_{y}.psv"
            with _locks[src.name]:
                live = y >= (date.today() - timedelta(days=SETTLED_DAYS)).year
                if not src.exists() or (live and _age_h(src) > FRESH_H):
                    if not _get(ghcnh.year_url(st.id, y), src):
                        continue
            with src.open(encoding="utf-8", errors="replace") as f:
                head = f.readline()
                header = header or head
                col = head.rstrip("\n").split("|").index("DATE")
                for line in f:
                    t = line.split("|", col + 1)[col][:16]
                    if lo <= t <= hi:
                        rows.append(line)
        body = header + "".join(rows)
        out.parent.mkdir(parents=True, exist_ok=True)
        tmp = out.with_suffix(".part")
        tmp.write_text(body, "utf-8")
        tmp.replace(out)
        return body


def ready(lat: float, lon: float, tz: str, day: date) -> bool:
    """True when the answer can be given without downloading anything."""
    if not (cache_dir() / "ghcnh-station-list.csv").exists():
        return False
    try:
        cands = candidates(lat, lon)
    except SourceUnavailable:
        return False
    ok = tried = 0
    for st in cands:
        path = _extract_path(st, day)
        if not _settled(path, day):
            return False
        size = path.stat().st_size
        if not size:                           # no file for the year: a closed station
            continue
        ok += size > 400                       # more than the header: the station reported
        tried += 1
        if ok >= MAX_STATIONS or tried >= MAX_CANDIDATES:
            return True
    return True


def stations(lat: float, lon: float, tz: str, day: date) -> list[ghcnh.StationDay]:
    """Up to MAX_STATIONS stations within RADIUS_MI that reported over day-1 .. day+1 (obs over the whole window),
    nearest first. Raises SourceUnavailable when GHCNh can't be read at all."""
    w = window(day, tz)
    cands = candidates(lat, lon)
    out, failed, tried = [], 0, 0
    for st in cands:
        if tried >= MAX_CANDIDATES:
            break
        try:
            body = _extract(st, day, w)
        except (requests.RequestException, OSError, ValueError) as e:
            log.warning("free check: %s unavailable: %s", st.id, e)
            failed += 1
            tried += 1
            continue
        if not body:
            continue                    # no file for the year: a closed station, not one of the candidates
        tried += 1
        obs = ghcnh.parse_psv(body, w, after=timedelta(0))
        if obs:
            out.append(ghcnh.StationDay(st, obs, edge=obs))
        if len(out) >= MAX_STATIONS:
            break
    if tried and failed == tried:
        raise SourceUnavailable("no GHCNh station file could be read")
    return out


def day_of(sd: ghcnh.StationDay, d: LocalDay) -> ghcnh.StationDay:
    """One local day of a station's window: obs inside it, edge with the hour after (precipitation)."""
    edge = [o for o in sd.edge if d.start_utc <= o.t <= d.end_utc + timedelta(hours=1)]
    return ghcnh.StationDay(sd.station, [o for o in edge if o.t < d.end_utc], edge=edge)




def stations_within(lat: float, lon: float, tz: str, day: date, wait: float | None = None
                    ) -> tuple[list[ghcnh.StationDay] | None, bool]:
    """stations(), waiting at most `wait` seconds (WAIT_S): (stations, False) when read in time, ([], True) when still
    downloading (the download goes on and fills the cache), (None, False) when GHCNh can't be read at all."""
    job = _pool.submit(stations, lat, lon, tz, day)
    try:
        return job.result(timeout=WAIT_S if wait is None else wait), False
    except FutureTimeout:
        log.info("free check: stations near %.2f,%.2f still downloading after %ss", lat, lon, wait or WAIT_S)
        return [], True
    except SourceUnavailable:
        return None, False
