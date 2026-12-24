"""Measurements for the free check, read on demand from Météo-France's hourly files (the ones the report reads).

A check needs three local days (the day before, the day, the day after) around one address. The département files
are large, so:
* the file itself sits in meteofrance's shared cache (a "latest" file is refreshed after 12 h, older ones never);
* the three days of the whole département are extracted once and kept next to it (a few hundred kB), so every other
  check on those days in that département reads only that extract.

The first check on a département and date can take some seconds (download, then one pass over the file); the page
shows a progress state meanwhile (static/check.js). The free check covers dates from FREE_FROM only: older dates
live in large archive files the report reads, but a free page should not make the server fetch them.
"""
import hashlib
import logging
import threading
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import requests

from ...snapshot import SourceUnavailable
from ...timewin import local_day
from . import TZ
from . import meteofrance as mf
from .departements import near

log = logging.getLogger("wxreport.markets.fr.checkdata")
FREE_FROM = date(2020, 1, 1)
RADIUS_KM = 25
DEPS_KM = 70         # neighbouring départements whose préfecture is this close can hold a station within RADIUS_KM
_locks: dict[str, threading.Lock] = defaultdict(threading.Lock)


def window(day: date) -> tuple[datetime, datetime]:
    """UTC bounds of the local days day-1 .. day+1 (hours ending after start, up to end)."""
    return local_day(day - timedelta(days=1), TZ).start_utc, local_day(day + timedelta(days=1), TZ).end_utc


def _extract_path(ref: "mf.FileRef", path: Path, day: date) -> Path:
    stamp = hashlib.sha1(f"{ref.name}:{path.stat().st_mtime_ns}".encode()).hexdigest()[:10]
    return mf.cache_dir() / "check" / f"{ref.name.removesuffix('.csv.gz')}_{day.isoformat()}_{stamp}.csv"


def _files(lat: float, lon: float, dep: str | None, day: date) -> list["mf.FileRef"]:
    refs = mf.list_files()
    years = {(day - timedelta(days=1)).year, (day + timedelta(days=1)).year}
    out = []
    for d in near(lat, lon, dep, DEPS_KM) or near(lat, lon, None, DEPS_KM):
        out += mf.files_for(refs, d, years)
    return out


def ready(lat: float, lon: float, dep: str | None, day: date) -> bool:
    """True when every extract this check needs is already on disk (the page can answer at once)."""
    try:
        refs = _files(lat, lon, dep, day)
    except (requests.RequestException, ValueError):
        return False
    for ref in refs:
        path = mf.cache_dir() / ref.name
        if not path.exists():
            return False
        if ref.latest and (datetime.now().timestamp() - path.stat().st_mtime) > mf.LATEST_MAX_AGE_H * 3600:
            return False
        if not _extract_path(ref, path, day).exists():
            return False
    return bool(refs)


def stations(lat: float, lon: float, dep: str | None, day: date) -> list["mf.StationDay"]:
    """Stations within RADIUS_KM with their hours over day-1 .. day+1, nearest first. Raises SourceUnavailable when
    Météo-France can't be read at all."""
    start, end = window(day)
    try:
        refs = _files(lat, lon, dep, day)
    except (requests.RequestException, ValueError) as e:
        raise SourceUnavailable(f"Météo-France catalogue unavailable: {e}") from e
    merged: dict[str, mf.StationDay] = {}
    failed = 0
    for ref in refs:
        try:
            body = _extract(ref, day, start, end)
        except (requests.RequestException, OSError, EOFError, SourceUnavailable) as e:
            log.warning("free check: %s unavailable: %s", ref.name, e)
            failed += 1
            continue
        for num, sd in mf.parse(body, lat, lon).items():
            if sd.station.distance_km > RADIUS_KM:
                continue
            if num in merged:
                hours = {h.t: h for h in merged[num].hours + sd.hours}
                merged[num].hours = [hours[t] for t in sorted(hours)]
            else:
                merged[num] = sd
    if refs and failed == len(refs):
        raise SourceUnavailable("no Météo-France file could be read")
    return sorted(merged.values(), key=lambda s: s.station.distance_km)


def _extract(ref: "mf.FileRef", day: date, start: datetime, end: datetime) -> bytes:
    with _locks[ref.name]:            # one download and one pass per file, however many checks arrive together
        path, _ = mf.download(ref)
        out = _extract_path(ref, path, day)
        if out.exists():
            return out.read_bytes()
        # The whole département: any address in it can reuse this extract. The hour strings are hour ENDS, UTC.
        body = mf.extract(path, 46.5, 2.5, start + timedelta(hours=1), end, radius_km=2000)
        out.parent.mkdir(parents=True, exist_ok=True)
        tmp = out.with_suffix(".part")
        tmp.write_bytes(body)
        tmp.replace(out)
        return body


def utc(day: date) -> tuple[datetime, datetime]:
    d = local_day(day, TZ)
    return d.start_utc.astimezone(timezone.utc), d.end_utc.astimezone(timezone.utc)
