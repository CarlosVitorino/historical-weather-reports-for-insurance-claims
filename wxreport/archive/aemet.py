"""Spain, AEMET OpenData: the latest hourly readings of every conventional station.

AEMET keeps only a rolling 12-24 hours of hourly observations online (the daily climatological values, with the day's
maximum gust and its time, stay available for years and need no saving). Each run saves the whole set; runs overlap,
so no hour is missed if one fails.

The API answers in two steps: the first call returns a short JSON with a `datos` URL, which holds the data. The key is
free (https://opendata.aemet.es/centrodedescargas/altaUsuario) and goes in the `api_key` header.

Licence: AEMET's legal note allows reuse "para fines comerciales y no comerciales", citing the source as
"© AEMET" or "Información elaborada por la Agencia Estatal de Meteorología" (https://www.aemet.es/es/nota_legal,
checked 2026-12-24).
"""
import json
import os
from datetime import datetime

from . import http
from .store import Archive, ArchiveError

SOURCE_NAME = "AEMET OpenData, hourly station observations"
API_KEY_ENV = "AEMET_API_KEY"
INTERVAL = 6 * 3600
API = "https://opendata.aemet.es/opendata/api"
ENDPOINTS = {
    "observations": "/observacion/convencional/todas",
    # the station list, so a saved reading can be placed on the map later; saved only when it changes
    "stations": "/valores/climatologicos/inventarioestaciones/todasestaciones",
}


def _two_step(path: str, key: str) -> tuple[str, bytes, bytes]:
    first = http.get_ok(API + path, headers={"api_key": key, "Accept": "application/json"})
    try:
        meta = json.loads(first.body.decode("latin-1"))
    except ValueError as e:
        raise ArchiveError(f"AEMET {path}: not JSON") from e
    if meta.get("estado") != 200 or not meta.get("datos"):
        raise ArchiveError(f"AEMET {path}: {meta.get('estado')} {meta.get('descripcion')}")
    data = http.get_ok(meta["datos"])
    return meta["datos"], data.body, first.body


def collect(arc: Archive, now: datetime) -> int:
    key = os.environ[API_KEY_ENV].strip()
    saved = 0
    for name, path in ENDPOINTS.items():
        url, body, _ = _two_step(path, key)
        if not body.strip().startswith(b"["):
            raise ArchiveError(f"AEMET {name}: expected a JSON list, got {body[:120]!r}")
        if arc.save("hourly" if name == "observations" else "stations", name, url, body, now):
            saved += 1
    return saved
