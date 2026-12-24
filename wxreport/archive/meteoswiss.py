"""Switzerland, MeteoSwiss open data: hail radar, probability of hail (POH) and maximum expected hail size (MESHS).

The STAC collection holds one item per day with 5-minute and daily-maximum HDF5 files for both products, and keeps
only the last 14 days (the archive is "on request"). Hail is computed from 1 April to 30 September; files published
the rest of the year are empty, so those days are skipped. Each file's SHA-256 is checked against the checksum in the
catalogue before it is saved. A file MeteoSwiss re-issues with new content is saved again, next to the first one.

MeteoSwiss station data (10-minute and hourly, with gusts) stays online for years, so it is not saved here.

Licence: CC BY 4.0, commercial use allowed, credit "Source: MeteoSwiss" (collection metadata: license "CC-BY",
checked 2026-12-24; https://opendatadocs.meteoswiss.ch/general/terms-of-use).
"""
import hashlib
import json
from datetime import date, datetime, timedelta, timezone

from . import http
from .store import Archive, ArchiveError

SOURCE_NAME = "MeteoSwiss, hail radar (POH, MESHS)"
API_KEY_ENV = None
INTERVAL = 6 * 3600
COLLECTION = "https://data.geo.admin.ch/api/stac/v1/collections/ch.meteoschweiz.ogd-radar-hail/items"
SEASON = range(4, 10)    # April to September


def in_season(day: date) -> bool:
    return day.month in SEASON


def _item_day(item: dict) -> date | None:
    try:
        return datetime.strptime(item["id"][:8], "%Y%m%d").date()
    except (KeyError, ValueError):
        return None


def _items():
    url, params = COLLECTION, {"limit": 20}
    for _ in range(20):                       # 14 days fit in one page or two; the cap guards against a loop
        page = json.loads(http.get_ok(url, params=params).body)
        yield from page.get("features", [])
        nxt = next((l["href"] for l in page.get("links", []) if l.get("rel") == "next"), None)
        if not nxt:
            return
        url, params = nxt, None


def _sha256_of(checksum: str | None) -> str | None:
    """STAC `file:checksum` is a multihash: 1220 + hex SHA-256."""
    return checksum[4:].lower() if checksum and checksum.lower().startswith("1220") else None


def collect(arc: Archive, now: datetime) -> int:
    if not in_season(now.date()) and not in_season((now - timedelta(days=14)).date()):
        return 0                                # nothing in season is still online
    done = arc.state.get("ch_hail_files", {})   # asset name -> sha256 already saved, for files still online
    still_online = {}
    saved = 0
    for item in _items():
        day = _item_day(item)
        if day is None or not in_season(day):
            continue
        when = datetime(day.year, day.month, day.day, tzinfo=timezone.utc)
        for name, asset in sorted(item.get("assets", {}).items()):
            want = _sha256_of(asset.get("file:checksum"))
            if name in done and (not want or done[name] == want):
                still_online[name] = done[name]
                continue
            body = http.get_ok(asset["href"]).body
            got = hashlib.sha256(body).hexdigest()
            if want and got != want:
                raise ArchiveError(f"MeteoSwiss {name}: checksum mismatch")
            ext = name.rsplit(".", 1)[-1]
            arc.save("hail", name.rsplit(".", 1)[0], asset["href"], body, now, ext=ext, day=when, dedupe=False)
            done[name] = still_online[name] = got
            saved += 1
        arc.state["ch_hail_files"] = {**done, **still_online}   # progress survives a failure mid-run
        arc.save_state()
        if _item_changed(arc, item):
            arc.save("hail", "item", f"{COLLECTION}/{item['id']}", json.dumps(item, sort_keys=True).encode(), now,
                     day=when, dedupe=False)
    arc.state["ch_hail_files"] = still_online           # forget files MeteoSwiss no longer lists
    arc.save_state()
    return saved


def _item_changed(arc: Archive, item: dict) -> bool:
    """The catalogue entry (file list and checksums) is saved once per day, and again when it changes."""
    seen = arc.state.setdefault("ch_hail_items", {})
    digest = hashlib.sha256(json.dumps(item.get("assets", {}), sort_keys=True).encode()).hexdigest()
    if seen.get(item["id"]) == digest:
        return False
    seen[item["id"]] = digest
    for old in sorted(seen)[:-30]:                      # keep the last 30 days
        del seen[old]
    return True
