"""Portugal, IPMA open data: hourly readings of every station for the last 24 hours.

The file covers a rolling 24 hours (about 230 stations) and is refreshed hourly, so a run every 6 hours overlaps
generously. No key is needed. The hourly file carries mean wind (km/h and m/s) and a wind direction class, but no gust.

Licence: IPMA's terms of use allow copying "para uso pessoal ou público desde que dessa utilização não decorram
finalidades lucrativas", always citing the source (https://api.ipma.pt/, checked 2026-12-24). IPMA also asks API
users to tell webmaster@ipma.pt what they use it for. Selling reports needs IPMA's written permission first.
"""
from datetime import datetime

from . import http
from .store import Archive, ArchiveError

SOURCE_NAME = "IPMA, hourly station observations"
API_KEY_ENV = None
INTERVAL = 6 * 3600
BASE = "https://api.ipma.pt/open-data/observation/meteorology/stations/"
FILES = {"observations": "observations.json", "stations": "stations.json"}


def collect(arc: Archive, now: datetime) -> int:
    saved = 0
    for name, file in FILES.items():
        r = http.get_ok(BASE + file)
        if not r.body.strip()[:1] in (b"{", b"["):
            raise ArchiveError(f"IPMA {file}: not JSON: {r.body[:120]!r}")
        if arc.save("hourly" if name == "observations" else "stations", name, BASE + file, r.body, now):
            saved += 1
    return saved
