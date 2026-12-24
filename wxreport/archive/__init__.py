"""Save official observations that other countries' weather services delete after hours or days.

The US and France keep their station history online for years, so their reports fetch it when an order comes in.
These four services only publish a short rolling window, so a report for last month's storm is impossible unless we
saved the readings at the time. This module saves them, as they come, from the day it is switched on:

    es  AEMET (Spain): hourly readings of every station, kept online 12-24 h. Every 6 h. Needs AEMET_API_KEY.
    ch  MeteoSwiss: hail radar (probability of hail, maximum hail size), kept online 14 days. Every 6 h,
        1 April to 30 September only (MeteoSwiss publishes empty files the rest of the year).
    uk  Met Office DataHub Land Observations: hourly readings of ~150 sites, kept online 48 h. Daily.
        Needs METOFFICE_API_KEY.
    pt  IPMA (Portugal): hourly readings of every station, kept online 24 h. Every 6 h.

Saving is not selling. Before a country's reports go on sale, its licence must allow the reuse (see
docs/archive.md): Spain and Switzerland do; the UK and Portugal need written permission first.

ARCHIVE_COUNTRIES=es,ch,uk,pt switches countries on inside the server (one background thread each). Empty: off.
`wxreport archive run [--country xx]` saves once now; `wxreport archive status` shows the last runs and disk use.
"""
import logging
import os
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

from . import aemet, ipma, metoffice, meteoswiss
from .store import Archive, ArchiveError

log = logging.getLogger("wxreport.archive")

COLLECTORS = {"es": aemet, "ch": meteoswiss, "uk": metoffice, "pt": ipma}


def enabled_countries(value: str | None = None) -> list[str]:
    raw = os.environ.get("ARCHIVE_COUNTRIES", "") if value is None else value
    out = []
    for c in (x.strip().lower() for x in raw.replace(";", ",").split(",")):
        if not c:
            continue
        if c not in COLLECTORS:
            raise ValueError(f"ARCHIVE_COUNTRIES: unknown country {c!r} (known: {', '.join(COLLECTORS)})")
        if c not in out:
            out.append(c)
    return out


def missing_key(country: str) -> str | None:
    """The environment variable this country still needs, or None when it can run."""
    need = getattr(COLLECTORS[country], "API_KEY_ENV", None)
    return need if need and not os.environ.get(need, "").strip() else None


def run_once(data_dir: Path, country: str, now: datetime | None = None) -> int:
    """Save what this country's service publishes right now. Returns the number of new files."""
    arc = Archive(data_dir, country)
    need = missing_key(country)
    if need:
        arc.note_run(False, 0, f"{need} is not set")
        raise ArchiveError(f"{country}: {need} is not set")
    try:
        saved = COLLECTORS[country].collect(arc, now or datetime.now(timezone.utc))
    except Exception as e:  # noqa: BLE001 — recorded for `archive status`, then re-raised for the caller
        arc.note_run(False, 0, f"{type(e).__name__}: {e}")
        raise
    arc.note_run(True, saved)
    return saved


def start(data_dir: Path, countries: list[str] | None = None) -> list[threading.Thread]:
    """One daemon thread per country, each saving at its own interval. A failure waits for the next interval."""
    threads = []
    for country in (enabled_countries() if countries is None else countries):
        mod = COLLECTORS[country]

        def loop(country=country, mod=mod):
            while True:
                try:
                    log.info("archive %s: %d new files", country, run_once(data_dir, country))
                except Exception:  # noqa: BLE001 — a failed run must not kill the thread
                    log.exception("archive %s failed", country)
                time.sleep(mod.INTERVAL)

        t = threading.Thread(target=loop, name=f"archive-{country}", daemon=True)
        t.start()
        threads.append(t)
    return threads


def status(data_dir: Path) -> list[dict]:
    rows = []
    for country, mod in COLLECTORS.items():
        arc = Archive(data_dir, country)
        size, files = arc.disk_usage()
        runs = arc.state.get("runs", {})
        rows.append({"country": country, "source": mod.SOURCE_NAME, "bytes": size, "files": files,
                     "last_ok": runs.get("last_ok", ""), "last_error": runs.get("last_error", ""),
                     "missing_key": missing_key(country) or ""})
    return rows


__all__ = ["COLLECTORS", "Archive", "ArchiveError", "enabled_countries", "run_once", "start", "status"]
