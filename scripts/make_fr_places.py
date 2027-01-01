"""Build wxreport/data/fr_places.csv.gz: every commune of metropolitan France, for the town search on the French storm
pages (/fr/tempetes). Towns of 20,000+ people also have a row, and a slug, in fr_communes.csv (make_fr_communes.py).

Source: geo.api.gouv.fr, the State's commune API (INSEE and IGN data, Licence Ouverte): name, INSEE code, population,
town hall position, postcodes.

  .venv/bin/python scripts/make_fr_places.py
"""
import csv
import gzip
import io
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from wxreport.markets.fr.departements import DEPARTEMENTS  # noqa: E402

API = "https://geo.api.gouv.fr/communes?fields=nom,code,codeDepartement,population,mairie,codesPostaux&format=json"
OUT = Path(__file__).resolve().parent.parent / "wxreport" / "data" / "fr_places.csv.gz"


def main() -> None:
    r = requests.get(API, timeout=120)
    r.raise_for_status()
    rows = sorted((c["code"], c["nom"], c["codeDepartement"], c.get("population") or 0,
                   *(round(x, 4) for x in reversed(c["mairie"]["coordinates"])), " ".join(c["codesPostaux"]))
                  for c in r.json() if c["codeDepartement"] in DEPARTEMENTS and c.get("mairie"))
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["insee", "name", "dep", "population", "lat", "lon", "postcodes"])
    w.writerows(rows)
    OUT.write_bytes(gzip.compress(buf.getvalue().encode(), 9, mtime=0))
    print(len(rows), "communes,", OUT.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
