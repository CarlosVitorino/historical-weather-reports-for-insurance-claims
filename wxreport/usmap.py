"""US warning-zone shapes for the warnings map, drawn in the same projection as the base map.

The base map (static/warnings/us-states.json) comes from us-atlas' states-albers-10m: US Census state outlines,
already projected with d3's geoAlbersUsa at scale 1300, translate [487.5, 305] into a 975 x 610 box. NWS zones
arrive as lon/lat GeoJSON from api.weather.gov/zones/..., so they are projected here with the same composite Albers
(lower 48, Alaska and Hawaii insets) and reduced to an SVG path. Points closer than TOLERANCE px to the last kept
point are dropped, which cuts a 200 KB zone to a few KB with no visible change at map size.

Zones are fetched once and kept in data_dir/warning_zones/<id>.svgpath: zone outlines change a few times a year.
"""
import logging
import math
import re
from pathlib import Path

import requests

log = logging.getLogger(__name__)

WIDTH, HEIGHT = 975, 610
SCALE, TX, TY = 1300.0, 487.5, 305.0
TOLERANCE = 1.2
UA = "weatherevidence.com warnings map"
ZONE_ID = re.compile(r"^[A-Z]{2}[CZ]\d{3}$")


class _Albers:
    """d3.geoConicEqualArea with rotate([-lon0, 0]), center([cx, cy]), parallels, scale and translate."""

    def __init__(self, lon0: float, center: tuple[float, float], parallels: tuple[float, float], k: float,
                 translate: tuple[float, float]):
        p0, p1 = (math.radians(p) for p in parallels)
        sy0 = math.sin(p0)
        self.n = (sy0 + math.sin(p1)) / 2
        self.c = 1 + sy0 * (2 * self.n - sy0)
        self.r0 = math.sqrt(self.c) / self.n
        self.rot, self.k = lon0, k
        cx, cy = self._raw(math.radians(center[0]), math.radians(center[1]))
        self.dx, self.dy = translate[0] - k * cx, translate[1] + k * cy

    def _raw(self, lam: float, phi: float) -> tuple[float, float]:
        r = math.sqrt(max(self.c - 2 * self.n * math.sin(phi), 0)) / self.n
        return r * math.sin(lam * self.n), self.r0 - r * math.cos(lam * self.n)

    def __call__(self, lon: float, lat: float) -> tuple[float, float]:
        lam = (lon + self.rot + 180) % 360 - 180
        x, y = self._raw(math.radians(lam), math.radians(lat))
        return self.dx + self.k * x, self.dy - self.k * y


LOWER48 = _Albers(96, (-0.6, 38.7), (29.5, 45.5), SCALE, (TX, TY))
ALASKA = _Albers(154, (-2, 58.5), (55, 65), SCALE * 0.35, (TX - 0.307 * SCALE, TY + 0.201 * SCALE))
HAWAII = _Albers(157, (-3, 19.9), (8, 18), SCALE, (TX - 0.205 * SCALE, TY + 0.212 * SCALE))


def projection_for(zone: str):
    """Which inset a zone is drawn in; None for places the base map doesn't show (Puerto Rico, Guam...)."""
    st = zone[:2]
    if st == "AK":
        return ALASKA
    if st == "HI":
        return HAWAII
    return None if st in ("PR", "VI", "GU", "AS", "MP", "FM", "MH", "PW", "UM") else LOWER48


def svg_path(geometry: dict, project) -> str:
    """GeoJSON (Multi)Polygon → SVG path in map pixels, thinned; rings that thin to nothing are dropped."""
    if not geometry:
        return ""
    if geometry["type"] == "Polygon":
        polys = [geometry["coordinates"]]
    elif geometry["type"] == "MultiPolygon":
        polys = geometry["coordinates"]
    elif geometry["type"] == "GeometryCollection":
        return "".join(svg_path(g, project) for g in geometry["geometries"])
    else:
        return ""
    out = []
    for poly in polys:
        for ring in poly:
            pts, last = [], None
            for lon, lat, *_ in ring:
                x, y = project(lon, lat)
                if last is None or math.hypot(x - last[0], y - last[1]) >= TOLERANCE:
                    pts.append((x, y))
                    last = (x, y)
            if len(pts) >= 3:
                out.append("M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + "Z")
    return "".join(out)


class ZoneShapes:
    """Zone id → SVG path, cached on disk. Unknown zones are fetched from api.weather.gov on first sight."""

    def __init__(self, folder: Path, session: requests.Session | None = None):
        self.folder = folder
        self.session = session or requests.Session()
        self.memo: dict[str, str] = {}

    def get(self, zone: str, fetch: bool = True) -> str:
        if zone in self.memo:
            return self.memo[zone]
        project = projection_for(zone)
        if project is None or not ZONE_ID.match(zone):
            self.memo[zone] = ""
            return ""
        f = self.folder / f"{zone}.svgpath"
        if f.exists():
            self.memo[zone] = f.read_text()
            return self.memo[zone]
        if not fetch:
            return ""
        kind = "county" if zone[2] == "C" else "forecast"
        try:
            r = self.session.get(f"https://api.weather.gov/zones/{kind}/{zone}", timeout=30,
                                 headers={"User-Agent": UA, "Accept": "application/geo+json"})
            if r.status_code == 404:
                d = ""
            else:
                r.raise_for_status()
                d = svg_path(r.json().get("geometry"), project)
        except (requests.RequestException, ValueError):
            log.warning("warnings: zone %s shape unavailable", zone)
            return ""   # not memoised: the next refresh tries again
        self.folder.mkdir(parents=True, exist_ok=True)
        f.write_text(d)
        self.memo[zone] = d
        return d
