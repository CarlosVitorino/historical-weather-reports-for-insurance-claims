"""Page-1 map of the French report: the address and nearby Météo-France stations on IGN's Plan IGN v2.

Same approach as the US report (wxreport/areamap.py): the basemap tiles are fetched while the data is gathered and
stored in the snapshot like every other source, so the map is reproducible byte for byte; stations are drawn as
vectors on top. The tiles are IGN's open data (Licence Ouverte / Etalab 2.0) from the Géoplateforme WMTS.
"""
from math import ceil, cos, log2, radians

from ... import areamap
from ...snapshot import Snapshot

TILE_URL = ("https://data.geopf.fr/wmts?SERVICE=WMTS&REQUEST=GetTile&VERSION=1.0.0"
            "&LAYER=GEOGRAPHICALGRIDSYSTEMS.PLANIGNV2&STYLE=normal&FORMAT=image/png&TILEMATRIXSET=PM"
            "&TILEMATRIX={z}&TILEROW={y}&TILECOL={x}")
ATTRIBUTION = "Fond de carte : IGN, Plan IGN v2 (Licence Ouverte)"
PREFIX = "ign_plan"
MAP_W_PT, MAP_H_PT = 487.0, 270.0     # the A4 page's usable width (sections.W)
MAX_ZOOM = 15
KM = 1000.0


def plan(lat: float, lon: float, nearest_km: float | None) -> areamap.Extent:
    """Show 30 km around the address (where the report counts nearby stations), more if the nearest is further.

    The Extent's radius_mi and ring_step fields hold kilometres here.
    """
    r = 30.0 if (nearest_km or 0) <= 24 else float(min(50, ceil(nearest_km * 1.25 / 10) * 10))
    step = 10.0
    aspect = MAP_W_PT / MAP_H_PT
    half_w_m, half_h_m = r * aspect * KM, r * KM
    mpp_target = 2 * half_w_m / areamap.TARGET_PX
    z = int(min(MAX_ZOOM, max(6, round(log2(156543.03392 * cos(radians(lat)) / mpp_target)))))
    mpp = 156543.03392 * cos(radians(lat)) / 2 ** z
    cx, cy = areamap._world(lat, lon, z)
    return areamap.Extent(lat, lon, r, step, z, cx - half_w_m / mpp, cy - half_h_m / mpp, cx + half_w_m / mpp,
                          cy + half_h_m / mpp)


def pt_per_km(ext: areamap.Extent) -> float:
    mpp = 156543.03392 * cos(radians(ext.lat)) / 2 ** ext.zoom
    return MAP_W_PT / ((ext.x1 - ext.x0) * mpp / KM)


def collect(snap: Snapshot, ext: areamap.Extent) -> areamap.Extent:
    """Fetch the IGN tiles into the snapshot. Never raises; the note says in French what is missing."""
    ext = areamap.collect(snap, ext, tile_url=TILE_URL, prefix=PREFIX, w_pt=MAP_W_PT, h_pt=MAP_H_PT)
    if ext.basemap is None:
        ext.note = "Fond de carte indisponible lors de la création du relevé : les stations sont montrées sans."
    elif ext.missing:
        ext.note = f"{ext.missing} tuile(s) du fond de carte indisponible(s), laissée(s) en blanc."
    else:
        ext.note = None
    return ext
