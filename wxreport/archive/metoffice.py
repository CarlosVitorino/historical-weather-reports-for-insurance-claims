"""United Kingdom, Met Office Weather DataHub, Land Observations: hourly readings (gusts included) of ~150 sites.

Each site answers with its last 48 hours, so one call per site per day is enough. The free plan allows 360 calls a
day (reset at 00:00 UTC), and the API has no "list all sites" call: a site is found by asking for the one nearest to
a point. So each daily run first saves every known site, then spends what is left of the day's calls asking for the
nearest site to points on a grid over the UK, and remembers the sites it finds. The grid is covered in about a week,
and then once a month again, to pick up new or moved sites.

The key is free (https://datahub.metoffice.gov.uk/, subscribe to "Land Observations") and goes in the `apikey` header.

Licence: the DataHub terms (version of 15 August 2024, part IV clause 3.2) grant a perpetual licence to download,
copy, publish and exploit the products "for use in Your Application", but not to resell or distribute them "in
original form" (3.2.2). Saving them is allowed; whether a paid PDF showing the readings counts as original form needs
the Met Office's written answer (licensing@metoffice.gov.uk) before UK reports go on sale.
"""
import json
import os
from datetime import datetime

from . import http
from .store import Archive, ArchiveError

SOURCE_NAME = "Met Office DataHub, Land Observations"
API_KEY_ENV = "METOFFICE_API_KEY"
INTERVAL = 24 * 3600
API = "https://data.hub.api.metoffice.gov.uk/observation-land/1"
DAILY_CALLS = 330            # of 360: room for a manual run or a restart on the same day
REDISCOVER_DAYS = 30


def grid() -> list[tuple[float, float]]:
    """Points about 25 km apart over the UK and Northern Ireland (sea points just return the nearest coastal site)."""
    pts = []
    lat = 49.9
    while lat <= 60.9:
        lon = -8.2
        while lon <= 1.8:
            pts.append((round(lat, 2), round(lon, 2)))
            lon += 0.4
        lat += 0.25
    return pts


def _geohashes(payload) -> list[dict]:
    """Sites in a `nearest` answer. The answer is a list of objects with a `geohash`; tolerate a wrapper object."""
    if isinstance(payload, dict):
        payload = next((v for v in payload.values() if isinstance(v, list)), [payload])
    return [p for p in payload if isinstance(p, dict) and p.get("geohash")]


def collect(arc: Archive, now: datetime) -> int:
    key = os.environ[API_KEY_ENV].strip()
    headers = {"apikey": key, "Accept": "application/json"}
    st = arc.state.setdefault("uk", {})
    today = now.strftime("%Y-%m-%d")
    if st.get("calls_day") != today:
        st["calls_day"], st["calls"] = today, 0
    sites: dict = st.setdefault("sites", {})

    def call(url, params=None):
        if st["calls"] >= DAILY_CALLS:
            return None
        st["calls"] += 1
        r = http.get(url, headers=headers, params=params, timeout=60)
        if r.status == 429:                    # the day's quota is spent (another run, or a manual one)
            st["calls"] = DAILY_CALLS
            return None
        if r.status in (401, 403):
            raise ArchiveError(f"Met Office: HTTP {r.status}, check METOFFICE_API_KEY and the Land Observations "
                               "subscription")
        if r.status not in (200, 404):
            raise ArchiveError(f"Met Office {url}: HTTP {r.status}")
        return r

    saved = 0
    try:
        for gh in sorted(sites):
            r = call(f"{API}/{gh}")
            if r is None:
                break
            if r.status == 404:                # the site was closed or renamed; discovery finds its successor
                sites.pop(gh)
                continue
            if arc.save("hourly", f"site-{gh}", r.url, r.body, now):
                saved += 1
        # discovery with the calls left
        pts = grid()
        last = st.get("grid_done_on")
        if last and (now - datetime.fromisoformat(last).replace(tzinfo=now.tzinfo)).days >= REDISCOVER_DAYS:
            st["grid_next"], st["grid_done_on"] = 0, None
        i = st.get("grid_next", 0)
        while i < len(pts) and not st.get("grid_done_on"):
            lat, lon = pts[i]
            r = call(f"{API}/nearest", {"lat": lat, "lon": lon})
            if r is None:
                break
            if r.status == 404:
                raise ArchiveError(f"Met Office nearest {lat},{lon}: HTTP 404")
            try:
                found = _geohashes(json.loads(r.body))
            except ValueError as e:
                raise ArchiveError("Met Office nearest: not JSON") from e
            for s in found:
                if s["geohash"] not in sites:
                    sites[s["geohash"]] = {k: v for k, v in s.items() if k != "geohash"} | {"found": today}
            i += 1
            st["grid_next"] = i
            if i >= len(pts):
                st["grid_done_on"] = today
    finally:
        arc.save_state()
    return saved
