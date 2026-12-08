"""Build the public French sample report: Storm Ciarán in Brest, 2 November 2023, from real Météo-France data.

    .venv/bin/python scripts/fr_sample.py [--refresh]
      → wxreport/static/fr/exemple-releve.pdf      linked from /fr ("Voir un exemple") and listed in the sitemap
      → wxreport/static/fr/site-map.json           the live map and page-1 facts on the /fr landing (static/hero.js)

Replays the snapshot under data/snapshots once retrieved; --refresh retrieves the sources again. The address is a
public shopping street in the centre of Brest.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from wxreport.fr import THRESHOLDS_KMH, meteofrance as mf  # noqa: E402
from wxreport.fr.report import build_pdf, gather  # noqa: E402
from wxreport.fr.sections import day_fr, hm, kmh  # noqa: E402

ADDRESS, DAY = "10 Rue de Siam, 29200 Brest", "2023-11-02"
OUT = ROOT / "wxreport/static/fr/exemple-releve.pdf"
MAP = ROOT / "wxreport/static/fr/site-map.json"


def site_map(ctx) -> dict:
    """What the landing page's map and card show: the same stations, rings and facts as the PDF's page 1."""
    e = ctx.area
    stations = []
    for sd in ctx.stations:
        g = mf.max_gust(ctx.day_hours(sd))
        if g is None or sd.station.distance_km > e.radius_mi * 1.2:     # the card is small: nearby stations only
            continue
        stations.append({"at": [round(sd.station.lat, 5), round(sd.station.lon, 5)],
                         "name": f"{sd.station.name.title()} {kmh(g.fxi)}",
                         "strong": kmh(g.fxi) >= THRESHOLDS_KMH[0]})
    p = ctx.primary
    g = mf.max_gust(ctx.day_hours(p))
    near = [s for s in ctx.gust_stations if s.station.distance_km <= 30]
    over = sum(1 for s in near if kmh(mf.max_gust(ctx.day_hours(s)).fxi) >= THRESHOLDS_KMH[0])
    return {"unit": "km", "site": [round(ctx.loc.lat, 5), round(ctx.loc.lon, 5)], "radius": e.radius_mi,
            "ring_step": e.ring_step, "site_label": "Adresse", "stations": stations,
            "address": ctx.loc.matched_address, "date": day_fr(ctx.day.day), "pdf": "/static/fr/exemple-releve.pdf",
            "facts": [["Station la plus proche", p.station.name.title(), f"{p.station.where} de l'adresse"],
                      ["Rafale maximale", f"{kmh(g.fxi)} km/h", f"à {hm(g.gust_at or g.t)}, heure de Paris"],
                      [f"Seuil de {THRESHOLDS_KMH[0]} km/h", "Atteint" if kmh(g.fxi) >= THRESHOLDS_KMH[0]
                       else "Non atteint", f"{over} station(s) sur {len(near)} à moins de 30 km"],
                      ["Catastrophe naturelle", f"{len(ctx.catnat)} arrêté(s)" if ctx.catnat else "Aucun arrêté",
                       "le vent relève de la garantie tempête"]]}


def main():
    ctx = gather(ADDRESS, DAY, refresh="--refresh" in sys.argv)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_bytes(build_pdf(ctx))
    MAP.write_text(json.dumps(site_map(ctx), ensure_ascii=False, separators=(",", ":")))
    print(ctx.report_id, OUT, MAP)


if __name__ == "__main__":
    main()
