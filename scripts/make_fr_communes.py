"""Build wxreport/data/fr_communes.csv: every commune in metropolitan France of 20,000+ people, the towns the French
storm pages (/fr/tempetes) can have a page for. The French counterpart of make_cities.py.

Source: IGN ADMIN EXPRESS (Licence Ouverte / Etalab 2.0), through the Géoplateforme WFS (data.geopf.fr):
  * layer `commune`: name, INSEE code, département, population (INSEE, latest census);
  * layer `chef_lieu_de_commune`: the town hall's position, which is where people put a town's centre (like the
    Wikidata coordinate for US cities), not the polygon's centroid.

  .venv/bin/python scripts/make_fr_communes.py
"""
import csv
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from wxreport.markets.fr.departements import DEPARTEMENTS  # noqa: E402
from wxreport.markets.fr.wind import slug  # noqa: E402

MIN_POP = 20_000
WFS = "https://data.geopf.fr/wfs/ows"
OUT = Path(__file__).resolve().parent.parent / "wxreport" / "data" / "fr_communes.csv"


def radius_km(pop: int) -> int:
    """A town's storms are the measurements within this distance of its town hall. Météo-France's hourly stations are
    about 15-20 km apart, so the radius is wider than the US 8 miles, and wider again for big cities."""
    return 15 if pop < 100_000 else 18 if pop < 300_000 else 22


def features(typename: str, **params) -> list[dict]:
    out, start = [], 0
    while True:
        r = requests.get(WFS, timeout=120, params={
            "SERVICE": "WFS", "VERSION": "2.0.0", "REQUEST": "GetFeature", "TYPENAMES": typename,
            "OUTPUTFORMAT": "application/json", "COUNT": 1000, "STARTINDEX": start, **params})
        r.raise_for_status()
        page = r.json()["features"]
        out += page
        if len(page) < 1000:
            return out
        start += len(page)


def main() -> None:
    towns = {f["properties"]["code_insee"]: f["properties"] for f in features(
        "ADMINEXPRESS-COG.LATEST:commune", CQL_FILTER=f"population>={MIN_POP}",
        PROPERTYNAME="nom_officiel,code_insee,code_insee_du_departement,population")}
    towns = {k: v for k, v in towns.items() if v["code_insee_du_departement"] in DEPARTEMENTS}   # metropolitan
    codes = sorted(towns)
    centres = {}
    for i in range(0, len(codes), 150):
        chunk = ",".join(f"'{c}'" for c in codes[i:i + 150])
        for f in features("ADMINEXPRESS-COG.LATEST:chef_lieu_de_commune",
                          CQL_FILTER=f"code_insee_de_la_commune IN ({chunk})"):
            lon, lat = f["geometry"]["coordinates"][:2]
            centres[f["properties"]["code_insee_de_la_commune"]] = (round(lat, 5), round(lon, 5))
    rows, seen = [], set()
    for code in codes:
        t = towns[code]
        if code not in centres:
            print("no town hall for", code, t["nom_officiel"], file=sys.stderr)
            continue
        s = slug(t["nom_officiel"])
        assert (t["code_insee_du_departement"], s) not in seen, (code, s)
        seen.add((t["code_insee_du_departement"], s))
        rows.append([code, t["nom_officiel"], s, t["code_insee_du_departement"], t["population"], *centres[code],
                     radius_km(t["population"])])
    with OUT.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["insee", "name", "slug", "dep", "population", "lat", "lon", "radius_km"])
        w.writerows(rows)
    print(len(rows), "communes ->", OUT)


if __name__ == "__main__":
    main()
