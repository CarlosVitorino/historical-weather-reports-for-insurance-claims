"""Météo-France weather warnings ("vigilance") in force in the address's département, hour by hour.

Météo-France publishes every vigilance bulletin since 28 November 2022 in its open-data store
(data/vigilance/metropole/YYYY/MM/DD/hhmmss/CDP_CARTE_EXTERNE.json, Licence Ouverte). A bulletin gives, for each
département and phenomenon, the colour for today (J) and tomorrow (J1), with the hours each colour applies.
Bulletins replace each other through the day, so the colour in force at an instant is the one in the latest
bulletin issued before it that covers it. The report shows the highest colour of the day for each phenomenon and
the hours it applied (Paris time).

Only the département's entries go into the snapshot, with each bulletin's URL and SHA-256.
"""
import hashlib
import json
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone

import requests

from ...snapshot import Snapshot, SourceUnavailable
from ...timewin import LocalDay
from . import meteofrance as mf

ROOT = "data/vigilance/metropole/"
NAME = "meteofrance_vigilance"
FIRST_DAY = date(2022, 11, 28)
PHENOMENA = {"1": "vent violent", "2": "pluie-inondation", "3": "orages", "4": "crues", "5": "neige-verglas",
             "6": "canicule", "7": "grand froid", "8": "avalanches", "9": "vagues-submersion"}
COLOURS = {1: "vert", 2: "jaune", 3: "orange", 4: "rouge"}


@dataclass
class Spell:
    colour: int
    start: datetime         # UTC
    end: datetime


@dataclass
class Phenomenon:
    pid: str
    max_colour: int = 1
    spells: list[Spell] = field(default_factory=list)   # yellow or above, in force during the day

    @property
    def name(self) -> str:
        return PHENOMENA.get(self.pid, f"phénomène {self.pid}")


@dataclass
class Vigilance:
    dep: str
    available: bool
    phenomena: list[Phenomenon] = field(default_factory=list)   # highest colour first
    note: str | None = None

    @property
    def max_colour(self) -> int:
        return max((p.max_colour for p in self.phenomena), default=1)


def _iso(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def _bulletin_dirs(day: date) -> list[str]:
    keys = [x["url"] for x in mf.bucket_keys(f"{ROOT}{day:%Y/%m/%d}/")]
    return sorted({u.rsplit("/", 1)[0] for u in keys if u.endswith("/CDP_CARTE_EXTERNE.json")})


def _extract(doc: dict, dep: str) -> dict:
    p = doc["product"]
    periods = []
    for per in p.get("periods", []):
        doms = [d for d in per.get("timelaps", {}).get("domain_ids", []) if d.get("domain_id") == dep]
        periods.append({"echeance": per.get("echeance"), "begin": per.get("begin_validity_time"),
                        "end": per.get("end_validity_time"), "domains": doms})
    return {"issued": (doc.get("meta") or {}).get("product_datetime") or p.get("update_time"), "periods": periods}


def collect(snap: Snapshot, dep: str, day: LocalDay) -> Vigilance:
    """The warnings in force in the département during the local day. Never raises."""
    if day.day < FIRST_DAY:
        return Vigilance(dep, False, note="L'archive publique des vigilances Météo-France commence le 28 novembre "
                                          "2022 : elle ne couvre pas cette date.")
    entry = snap.sources.get(NAME)
    if entry is None and not (snap.frozen_at or snap.offline):
        bulletins, urls = [], []
        try:
            for d in (day.day - timedelta(days=1), day.day):
                for base in _bulletin_dirs(d):
                    url = f"{base}/CDP_CARTE_EXTERNE.json"

                    def fetch():
                        r = requests.get(url, timeout=60, headers={"User-Agent": mf.USER_AGENT})
                        r.raise_for_status()
                        return r.content
                    raw = mf._retry(fetch)
                    bulletins.append(_extract(json.loads(raw), dep))
                    urls.append({"url": url, "sha256": hashlib.sha256(raw).hexdigest()})
        except (requests.RequestException, ValueError, KeyError, SyntaxError) as e:
            snap.record_error(NAME, f"{mf.BUCKET}/{ROOT}", f"{type(e).__name__}: {e}")
        else:
            body = json.dumps({"dep": dep, "bulletins": bulletins}, ensure_ascii=False, sort_keys=True).encode()
            snap.put(NAME, body, url=f"{mf.BUCKET}/{ROOT}{day.day:%Y/%m/%d}/",
                     retrieved_at=datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
                     params={"departement": dep, "bulletins": urls})
    body = snap.read(NAME)
    if body is None:
        return Vigilance(dep, False, note="Archive des vigilances indisponible lors de la constitution du relevé.")
    return in_force(json.loads(body)["bulletins"], dep, day)


def _colour_at(bulletins: list[dict], pid: str, t: datetime) -> int | None:
    """Colour of phenomenon pid at instant t in the latest bulletin issued before t that covers t."""
    for b in sorted(bulletins, key=lambda b: b["issued"], reverse=True):
        if _iso(b["issued"]) > t:
            continue
        for per in b["periods"]:
            if not (_iso(per["begin"]) <= t < _iso(per["end"])):
                continue
            for dom in per["domains"]:
                for ph in dom.get("phenomenon_items", []):
                    if ph.get("phenomenon_id") != pid:
                        continue
                    for item in ph.get("timelaps_items") or []:
                        if _iso(item["begin_time"]) <= t < _iso(item["end_time"]):
                            return int(item["color_id"])
                    return int(ph.get("phenomenon_max_color_id", 1))
            return 1          # the bulletin covers t but not this phenomenon for the département: green
    return None


def in_force(bulletins: list[dict], dep: str, day: LocalDay) -> Vigilance:
    pids = sorted({ph["phenomenon_id"] for b in bulletins for per in b["periods"] for d in per["domains"]
                   for ph in d.get("phenomenon_items", [])})
    out = []
    for pid in pids:
        ph = Phenomenon(pid)
        t = day.start_utc
        while t < day.end_utc:
            c = _colour_at(bulletins, pid, t + timedelta(minutes=30))
            if c and c >= 2:
                ph.max_colour = max(ph.max_colour, c)
                if ph.spells and ph.spells[-1].colour == c and ph.spells[-1].end == t:
                    ph.spells[-1].end = t + timedelta(hours=1)
                else:
                    ph.spells.append(Spell(c, t, t + timedelta(hours=1)))
            t += timedelta(hours=1)
        out.append(ph)
    out.sort(key=lambda p: (-p.max_colour, p.pid))
    covered = any(_colour_at(bulletins, "1", day.start_utc + timedelta(hours=h, minutes=30)) is not None
                  for h in range(day.hours))
    if not covered:
        return Vigilance(dep, False, note="Aucun bulletin de vigilance archivé ne couvre cette journée.")
    return Vigilance(dep, True, out)
