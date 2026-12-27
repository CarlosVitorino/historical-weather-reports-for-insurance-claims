"""Where a French storm hit recently: the places a paid "storm surge" campaign should show its ads.

Read by a Google Ads Script (deploy/google-ads/fr-storm-surge.js) every hour from /api/fr/ads-targets.json, and by
`wxreport fr-ads-targets` for a manual import. Two kinds of place, both from the public data the reports already use:

* **towns**: a town of 20,000+ people (the storm pages' list) had a storm day within the window: a lowland
  Météo-France station within its radius measured a gust of 100 km/h or more, or a station observed hail
  (wxreport/markets/fr/storms.py). Target: a circle of the town's radius around it.
* **départements**: Météo-France put the département under orange or red vigilance for violent wind or thunderstorms
  on a day within the window. Target: the département (the script looks up Google's location id by name, and falls
  back to a circle around the préfecture when the name doesn't match). Vigilance bulletins are published through the
  day, so this is the part that reacts within the hour; the station measurements arrive the next day.

The window is how long people keep searching after a storm: claims are declared within days, but disputes come
weeks later (docs/reports/Paid ads - … .md). Nothing here is a forecast: a vigilance only counts on the day it was
in force (the bulletins' "J" period), never for tomorrow.
"""
import csv
import io
import logging
import threading
import time
from datetime import date, datetime, timedelta, timezone

from .departements import DEPARTEMENTS
from .storms import COMMUNES, Commune
from .wind import PARIS, WindDB, named_for, sync_vigilance

log = logging.getLogger("wxreport.markets.fr.adtargets")

WINDOW_DAYS = 42            # a storm keeps its places targeted this long
VIGILANCE_REFRESH_DAYS = 3  # today and the two days before are read again from Météo-France
REFRESH_EVERY_S = 30 * 60   # at most one vigilance refresh per half hour
DEP_FALLBACK_KM = 45        # circle around the préfecture when Google has no location by the département's name
MAX_TARGETS = 400           # Google Ads caps proximity targets per campaign; stay well under
COLOURS = {3: "orange", 4: "rouge"}


def _town_targets(towns: list[tuple[Commune, list[dict]]], since: date) -> list[dict]:
    out = []
    for t, days in towns:
        recent = [d for d in days if d["day"] >= since]
        if not recent:
            continue
        last = max(recent, key=lambda d: d["day"])
        gust = max((d["gust"] or 0 for d in recent), default=0)
        hail = any(d["hail"] for d in recent)
        storm = next((named_for(d["day"].isoformat()) for d in recent if named_for(d["day"].isoformat())), None)
        out.append({"kind": "town", "name": t.name, "insee": t.insee, "dep": t.dep, "lat": t.lat, "lon": t.lon,
                    "radius_km": round(t.radius_km, 1), "day": last["day"].isoformat(),
                    "gust_kmh": int(round(gust)) if gust else None, "hail": hail,
                    "storm": storm[1] if storm else None, "population": t.population,
                    "page": t.path})
    return sorted(out, key=lambda x: (x["day"], x["population"]), reverse=True)


def _dep_targets(db: WindDB, since: date) -> list[dict]:
    from contextlib import closing
    with closing(db._conn()) as c:
        rows = c.execute("SELECT day, dep, wind, orage FROM vig WHERE day >= ? ORDER BY day DESC",
                         (since.isoformat(),)).fetchall()
    out: dict[str, dict] = {}
    for r in rows:
        if r["dep"] not in DEPARTEMENTS or r["dep"] in out:
            continue   # newest day first: keep it
        name, lat, lon = DEPARTEMENTS[r["dep"]]
        what = [p for p, col in (("vent violent", r["wind"]), ("orages", r["orage"])) if col >= 3]
        top = max(r["wind"], r["orage"])
        storm = named_for(r["day"])
        out[r["dep"]] = {"kind": "departement", "name": name, "dep": r["dep"], "lat": lat, "lon": lon,
                         "radius_km": DEP_FALLBACK_KM, "day": r["day"],
                         "vigilance": f"{COLOURS.get(top, top)} {' + '.join(what)}",
                         "storm": storm[1] if storm else None}
    return sorted(out.values(), key=lambda x: x["day"], reverse=True)


def build(db: WindDB, towns: list[tuple[Commune, list[dict]]] | None, today: date | None = None,
          window_days: int = WINDOW_DAYS) -> dict:
    """The targets as JSON-ready data. `towns` is the storm pages' (Commune, storm days) list, None while it is
    still being worked out (then only the départements are given, and `towns_ready` says so)."""
    today = today or datetime.now(PARIS).date()
    since = today - timedelta(days=window_days - 1)
    town_t = _town_targets(towns or [], since)
    deps = _dep_targets(db, since)
    covered = {d["dep"] for d in deps}
    # A town inside a targeted département is already covered; keep it anyway (it carries the measured gust and the
    # page to land on) but list the rest first so the cap never drops a département's only town.
    town_t.sort(key=lambda x: x["dep"] in covered)
    town_t = town_t[:max(0, MAX_TARGETS - len(deps))]
    storms = sorted({x["storm"] for x in town_t + deps if x.get("storm")})
    return {"generated": datetime.now(timezone.utc).replace(microsecond=0).isoformat(), "today": today.isoformat(),
            "since": since.isoformat(), "window_days": window_days, "active": bool(town_t or deps),
            "towns_ready": towns is not None, "vigilance_read": db.get_meta("ads_vigilance_read"),
            "storms": storms, "departements": deps, "towns": town_t}


def to_csv(data: dict) -> str:
    """One row per target, for Google Ads Editor (Location / Radius columns) or a spreadsheet."""
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["kind", "name", "dep", "latitude", "longitude", "radius_km", "day", "reason", "storm", "landing_page"])
    for d in data["departements"]:
        w.writerow(["departement", d["name"], d["dep"], d["lat"], d["lon"], d["radius_km"], d["day"], d["vigilance"],
                    d["storm"] or "", ""])
    for t in data["towns"]:
        why = " + ".join(x for x in (f"rafale {t['gust_kmh']} km/h" if t["gust_kmh"] else "",
                                     "grêle" if t["hail"] else "") if x)
        w.writerow(["town", t["name"], t["dep"], t["lat"], t["lon"], t["radius_km"], t["day"], why, t["storm"] or "",
                    t["page"]])
    return buf.getvalue()


# -- keeping the vigilance fresh ---------------------------------------------------------------------------------
_lock = threading.Lock()
_running = False


def refresh_vigilance(db: WindDB, today: date | None = None) -> int:
    """Read today's and the last days' vigilance bulletins again (they are reissued through the day)."""
    today = today or datetime.now(PARIS).date()
    n = sync_vigilance(db, [today - timedelta(days=i) for i in range(VIGILANCE_REFRESH_DAYS)])
    db.set_meta("ads_vigilance_read", datetime.now(timezone.utc).replace(microsecond=0).isoformat())
    return n


def refresh_in_background(db: WindDB) -> None:
    """Start a vigilance refresh unless one ran in the last REFRESH_EVERY_S or is running. Never blocks."""
    global _running
    last = db.get_meta("ads_vigilance_read")
    if last and time.time() - datetime.fromisoformat(last).timestamp() < REFRESH_EVERY_S:
        return
    with _lock:
        if _running:
            return
        _running = True

    def run():
        global _running
        try:
            refresh_vigilance(db)
        except Exception:  # noqa: BLE001 — the last stored colours keep serving
            log.exception("ads targets: vigilance refresh failed")
        finally:
            with _lock:
                _running = False
    threading.Thread(target=run, name="fr-ads-vigilance", daemon=True).start()
