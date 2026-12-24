"""Météo-France daily station data ("Données climatologiques de base – quotidiennes").

Same licence and store as the hourly files (meteofrance.py). Two files per département and period:

* Q_<dep>_<period>_RR-T-Vent.csv.gz: RR (rain, mm), TN/TX (min/max temperature, °C), FXI (max gust, m/s), with
  quality codes. Many more stations than the hourly files measure rain and temperature once a day.
* Q_<dep>_<period>_autres-parametres.csv.gz: what observers and automatic sensors saw during the day, as 0/1
  flags: NEIG (snow fell), GRELE (hail), GRESIL (small hail), ORAG (thunderstorm), VERGLAS (glaze ice), BROU (fog),
  GELEE (frost), ECLAIR (lightning seen); and snow depth (NEIGETOTX, cm; HNEIGEF, fresh snow, cm).
  Only the main stations (a handful per département) report these.

Météo-France's climatological day: RR is the rain from 06h UTC on day D to 06h UTC on D+1, filed under D; TN is the
lowest temperature from 18h UTC on D-1 to 06h UTC on D... (see LIMITS in sections.py, which states it in French).
As for the hourly files, only the rows the report needs go into the snapshot, with the full file's hash.
"""
import gzip
import hashlib
import io
import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import requests

from ...snapshot import Snapshot, SourceUnavailable
from . import meteofrance as mf
from ...geo import distance_km as km

QUOT_PREFIX = "data/synchro_ftp/BASE/QUOT/"
FILE_RE = re.compile(r"^Q_(?P<dep>\d[\dAB])_(?:(?P<kind>previous|latest)-(?P<y0>\d{4})-(?P<y1>\d{4})|avant-1949)"
                     r"_(?P<family>RR-T-Vent|autres-parametres)\.csv\.gz$")
PREFIX = "meteofrance_quot_"
FLAGS = {  # column: French label used in the report
    "GRELE": "grêle", "GRESIL": "grésil", "ORAG": "orage", "ECLAIR": "éclairs", "NEIG": "neige",
    "VERGLAS": "verglas", "BROU": "brouillard", "GELEE": "gelée",
}


def parse_name(name: str, url: str = "") -> tuple[mf.FileRef, str] | None:
    m = FILE_RE.match(name)
    if not m:
        return None
    y0, y1 = (int(m["y0"]), int(m["y1"])) if m["y0"] else (1800, 1949)
    return mf.FileRef(name, url or f"{mf.BUCKET}/{QUOT_PREFIX}{name}", m["dep"], y0, y1, m["kind"] == "latest"), \
        m["family"]


def files_for(dep: str, years: set[int], s=None) -> list[tuple[mf.FileRef, str]]:
    """The files of one département holding the given years, both families; latest preferred on overlap."""
    refs = [r for r in (parse_name(x["title"], x["url"]) for x in mf.bucket_keys(f"{QUOT_PREFIX}Q_{dep}_", s)) if r]
    out = []
    for family in ("RR-T-Vent", "autres-parametres"):
        mine = [r for r, f in refs if f == family]
        for ref in mf.files_for(mine, dep, years):
            if (ref, family) not in out:
                out.append((ref, family))
    return out


def extract(raw: Path | bytes, lat: float, lon: float, days: set[str], radius_km: float) -> bytes:
    """Rows for stations within radius_km on the given days (AAAAMMJJ), with the file's header."""
    fh = gzip.open(raw) if isinstance(raw, Path) else gzip.GzipFile(fileobj=io.BytesIO(raw))
    near: dict[str, bool] = {}
    out = io.StringIO()
    with io.TextIOWrapper(fh, encoding="utf-8", errors="replace", newline="") as text:
        header = text.readline()
        cols = header.rstrip("\r\n").split(";")
        try:
            i_num, i_lat, i_lon, i_d = (cols.index(c) for c in ("NUM_POSTE", "LAT", "LON", "AAAAMMJJ"))
        except ValueError as e:
            raise SourceUnavailable(f"unexpected Météo-France daily file layout: {header[:200]!r}") from e
        out.write(header if header.endswith("\n") else header + "\n")
        for line in text:
            parts = line.split(";", i_d + 1)
            if len(parts) <= i_d or parts[i_d].strip() not in days:
                continue
            num = parts[i_num]
            ok = near.get(num)
            if ok is None:
                la, lo = mf._f(parts[i_lat]), mf._f(parts[i_lon])
                ok = near[num] = la is not None and lo is not None and km(lat, lon, la, lo) <= radius_km
            if ok:
                out.write(line if line.endswith("\n") else line + "\n")
    return out.getvalue().encode()


@dataclass
class Day:
    day: date
    rr: float | None = None
    tn: float | None = None
    tx: float | None = None
    fxi: float | None = None              # m/s
    flags: dict[str, int] = field(default_factory=dict)   # FLAGS column -> 0/1, only where reported
    snow_cm: float | None = None          # NEIGETOTX: snow depth
    fresh_cm: float | None = None         # HNEIGEF: fresh snow


@dataclass
class StationDays:
    station: mf.Station
    days: dict[date, Day] = field(default_factory=dict)

    def observes(self, flag: str) -> bool:
        return any(flag in d.flags for d in self.days.values())


def parse(body: bytes, lat: float, lon: float, into: dict[str, StationDays]) -> None:
    text = body.decode("utf-8", errors="replace").splitlines()
    if not text:
        return
    cols = text[0].split(";")
    ix = {c: i for i, c in enumerate(cols)}

    def val(p, c):
        i = ix.get(c)
        return mf._f(p[i]) if i is not None and i < len(p) else None
    for line in text[1:]:
        p = line.split(";")
        if len(p) < len(cols) - 2:
            continue
        num = p[ix["NUM_POSTE"]]
        sd = into.get(num)
        if sd is None:
            la, lo = mf._f(p[ix["LAT"]]), mf._f(p[ix["LON"]])
            sd = into[num] = StationDays(mf.station_at(num, p[ix["NOM_USUEL"]].strip(), la, lo,
                                                       mf._f(p[ix["ALTI"]]), lat, lon))
        d8 = p[ix["AAAAMMJJ"]].strip()
        day = date(int(d8[:4]), int(d8[4:6]), int(d8[6:8]))
        d = sd.days.setdefault(day, Day(day))
        for c, attr in (("RR", "rr"), ("TN", "tn"), ("TX", "tx"), ("FXI", "fxi"), ("NEIGETOTX", "snow_cm"),
                        ("HNEIGEF", "fresh_cm")):
            v = val(p, c)
            if v is not None:
                setattr(d, attr, v)
        for c in FLAGS:
            v = val(p, c)
            if v is not None:
                d.flags[c] = int(v)


def collect(snap: Snapshot, lat: float, lon: float, deps: list[str], days: list[date],
            radius_km: float = mf.RADIUS_KM) -> tuple[list[StationDays], list[str]]:
    """Daily values of stations within radius_km for the given days, nearest first, plus notes."""
    notes: list[str] = []
    stored = sorted(n for n in snap.sources if n.startswith(PREFIX))
    complete = stored and all(snap.sources[n]["status"] == "ok" for n in stored)
    if snap.frozen_at or snap.offline or complete:
        names = stored
    else:
        for n in stored:
            del snap.sources[n]
        names = []
        want = {d.strftime("%Y%m%d") for d in days}
        for dep in deps:
            try:
                files = files_for(dep, {d.year for d in days})
            except (requests.RequestException, ValueError, SyntaxError) as e:
                notes.append(f"Liste des fichiers quotidiens indisponible pour le département {dep} : {e}")
                continue
            for ref, _ in files:
                name = f"{PREFIX}{ref.name.removesuffix('.csv.gz')}"
                names.append(name)
                try:
                    path, retrieved = mf.download(ref)
                    body = extract(path, lat, lon, want, radius_km)
                except (requests.RequestException, OSError, EOFError, SourceUnavailable) as e:
                    snap.record_error(name, ref.url, f"{type(e).__name__}: {e}")
                    continue
                snap.put(name, body, url=ref.url, retrieved_at=retrieved,
                         params={"extract": {"lat": round(lat, 6), "lon": round(lon, 6), "radius_km": radius_km,
                                             "days": sorted(want)},
                                 "file_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                                 "file_bytes": path.stat().st_size})
    out: dict[str, StationDays] = {}
    failed = []
    for name in names:
        body = snap.read(name)
        if body is None:
            failed.append(name.removeprefix(PREFIX))
            continue
        parse(body, lat, lon, out)
    if failed:
        notes.append("Fichiers quotidiens Météo-France indisponibles : " + ", ".join(failed) + ".")
    return sorted(out.values(), key=lambda s: s.station.distance_km), notes
