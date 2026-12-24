"""Rain at the address, hour by hour: Météo-France's COMEPHORE reanalysis (radar + rain gauges, 1 km, since 1997).

Published in Météo-France's open-data store (data/synchro_ftp/REANALYSES/COMEPHORE/H_COMEPHORE_YYYYMM.tar,
Licence Ouverte), one uncompressed tar per month, about one to two months after the month ends. Each hour has a
GeoTIFF <YYYY>/<YYYYMMDDHH>_RR.gtif: 1536 x 1536 cells of 1 km, rain in tenths of a mm for the hour ENDING at HH
UTC, 65535 where there is no data. Grid: polar stereographic, true scale at 45° N, central meridian 0°, WGS84
(GeoKeys in the file); top-left corner from the file's ModelTiepoint tag.

A month's tar is about 250 MB, so it is read once to note where each hour's file sits (an index kept in the cache),
and a report then fetches only the 24 or so hourly files it needs with HTTP range requests. The snapshot keeps the
values read (the address's cell and the 5 x 5 km around it) with each file's URL, byte range and SHA-256.
"""
import hashlib
import io
import json
import tarfile
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from math import cos, pi, radians, sin, sqrt, tan

import requests

from ...snapshot import Snapshot
from ...timewin import LocalDay
from . import meteofrance as mf

BASE = f"{mf.BUCKET}/data/synchro_ftp/REANALYSES/COMEPHORE/"
NAME = "meteofrance_comephore"
NODATA = 65535
FIRST_YEAR = 1997
LICENCE = "Météo-France, réanalyse COMEPHORE (radar et pluviomètres, maille 1 km) — Licence Ouverte"

# WGS84 polar stereographic, latitude of true scale 45° N, central meridian 0° (EPSG-style variant B).
_A = 6378137.0
_F = 1 / 298.257223563
_E = sqrt(2 * _F - _F * _F)


def _t(phi: float) -> float:
    return tan(pi / 4 - phi / 2) / ((1 - _E * sin(phi)) / (1 + _E * sin(phi))) ** (_E / 2)


_PC = radians(45.0)
_MC = cos(_PC) / sqrt(1 - _E * _E * sin(_PC) ** 2)
_TC = _t(_PC)


def project(lat: float, lon: float) -> tuple[float, float]:
    rho = _A * _MC * _t(radians(lat)) / _TC
    return rho * sin(radians(lon)), -rho * cos(radians(lon))


def cell(lat: float, lon: float, x0: float, y0: float, size: float = 1000.0) -> tuple[int, int]:
    """(column, row) of the grid cell holding the point, given the grid's top-left corner."""
    x, y = project(lat, lon)
    return int((x - x0) // size), int((y0 - y) // size)


def tar_url(month: str) -> str:
    return f"{BASE}H_COMEPHORE_{month}.tar"


def index(month: str) -> dict[str, list[int]] | None:
    """{member name: [data offset, size]} for a month's tar, from the cache or by reading the tar once.
    None if the month is not published yet."""
    path = mf.cache_dir().parent / "comephore" / f"H_COMEPHORE_{month}.idx.json"
    if path.exists():
        return json.loads(path.read_text())
    url = tar_url(month)
    head = requests.head(url, timeout=60, headers={"User-Agent": mf.USER_AGENT})
    if head.status_code == 404:
        return None
    head.raise_for_status()

    def read():
        out = {}
        with requests.get(url, stream=True, timeout=300, headers={"User-Agent": mf.USER_AGENT}) as r:
            r.raise_for_status()
            r.raw.decode_content = True
            with tarfile.open(fileobj=r.raw, mode="r|") as tar:
                for m in tar:
                    if m.name.endswith("_RR.gtif"):
                        out[m.name] = [m.offset_data, m.size]
        return out
    idx = mf._retry(read)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(idx, separators=(",", ":")))
    return idx


def read_cells(raw: bytes, lat: float, lon: float, half: int = 2) -> tuple[int | None, list[int], tuple[int, int]]:
    """(value at the address's cell, values of the (2*half+1)^2 cells around it, (col, row)). Tenths of a mm."""
    from PIL import Image
    im = Image.open(io.BytesIO(raw))
    tie = im.tag_v2.get(33922)
    scale = im.tag_v2.get(33550)
    x0, y0 = float(tie[3]), float(tie[4])
    c, r = cell(lat, lon, x0, y0, float(scale[0]) if scale else 1000.0)
    w, h = im.size

    def px(cc, rr):
        if not (0 <= cc < w and 0 <= rr < h):
            return None
        v = im.getpixel((cc, rr))
        return None if v == NODATA else int(v)
    around = [v for dr in range(-half, half + 1) for dc in range(-half, half + 1)
              if (v := px(c + dc, r + dr)) is not None]
    return px(c, r), around, (c, r)


@dataclass
class RainHour:
    t: datetime                  # end of the hour, UTC
    mm: float | None             # at the address's 1 km cell
    max_around_mm: float | None  # highest of the 5 x 5 km around


@dataclass
class Rain:
    available: bool
    hours: list[RainHour] = field(default_factory=list)
    note: str | None = None

    @property
    def total(self) -> float | None:
        vals = [h.mm for h in self.hours if h.mm is not None]
        return round(sum(vals), 1) if vals else None

    @property
    def wettest(self) -> RainHour | None:
        vals = [h for h in self.hours if h.mm is not None]
        return max(vals, key=lambda h: (h.mm, -h.t.timestamp())) if vals else None

    @property
    def missing(self) -> int:
        return sum(1 for h in self.hours if h.mm is None)


def collect(snap: Snapshot, lat: float, lon: float, day: LocalDay) -> Rain:
    """Hourly rain at the address over the local day. Never raises: says why when it has nothing."""
    if day.day.year < FIRST_YEAR:
        return Rain(False, note="La réanalyse COMEPHORE commence en 1997.")
    entry = snap.sources.get(NAME)
    if entry is None and not (snap.frozen_at or snap.offline):
        hours = []
        t = day.start_utc + timedelta(hours=1)
        while t <= day.end_utc:
            hours.append(t)
            t += timedelta(hours=1)
        values, files, months = {}, [], {}
        try:
            for t in hours:
                month = (t - timedelta(hours=1)).strftime("%Y%m")
                if month not in months:
                    months[month] = index(month)
                idx = months[month]
                if idx is None:
                    continue
                member = f"{(t - timedelta(hours=1)).year}/{t:%Y%m%d%H}_RR.gtif"
                if member not in idx:
                    values[t.isoformat()] = None
                    continue
                off, size = idx[member]
                url = tar_url(month)

                def fetch():
                    r = requests.get(url, timeout=60, headers={"User-Agent": mf.USER_AGENT,
                                                               "Range": f"bytes={off}-{off + size - 1}"})
                    r.raise_for_status()
                    if len(r.content) != size:
                        raise requests.ConnectionError(f"short read for {member}")
                    return r.content
                raw = mf._retry(fetch)
                v, around, rc = read_cells(raw, lat, lon)
                values[t.isoformat()] = [v, max(around) if around else None]
                files.append({"member": member, "url": url, "bytes": [off, off + size - 1],
                              "sha256": hashlib.sha256(raw).hexdigest()})
        except (requests.RequestException, OSError, ValueError, tarfile.TarError) as e:
            snap.record_error(NAME, BASE, f"{type(e).__name__}: {e}")
        else:
            missing_months = sorted(m for m, i in months.items() if i is None)
            body = json.dumps({"lat": round(lat, 6), "lon": round(lon, 6), "values": values,
                               "unpublished_months": missing_months}, sort_keys=True).encode()
            snap.put(NAME, body, url=BASE, retrieved_at=datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
                     params={"files": files})
    body = snap.read(NAME)
    if body is None:
        return Rain(False, note="Réanalyse COMEPHORE indisponible lors de la constitution du relevé.")
    doc = json.loads(body)
    if doc.get("unpublished_months") and not doc["values"]:
        return Rain(False, note="La pluie à l'adresse (réanalyse COMEPHORE) n'est pas encore publiée pour ce mois : "
                                "Météo-France la publie environ un à deux mois après. Les pluviomètres des stations "
                                "sont indiqués à la place.")
    out = []
    for k in sorted(doc["values"]):
        v = doc["values"][k]
        t = datetime.fromisoformat(k)
        out.append(RainHour(t, None if v is None or v[0] is None else v[0] / 10,
                            None if v is None or v[1] is None else v[1] / 10))
    rain = Rain(True, out)
    if doc.get("unpublished_months"):
        rain.note = "Une partie de la journée n'est pas encore publiée dans la réanalyse COMEPHORE."
    return rain
