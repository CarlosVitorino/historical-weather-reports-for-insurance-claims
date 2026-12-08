"""Build the public French sample report: Storm Ciarán in Brest, 2 November 2023, from real Météo-France data
(claim type "autre": every phenomenon, wind first).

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
from wxreport.fr import THRESHOLDS_KMH, meteofrance as mf, perils, vigilance as vg  # noqa: E402
from wxreport.fr.report import build_pdf, gather  # noqa: E402
from wxreport.fr.fmt import day_fr, hm, kmh, num  # noqa: E402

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
    facts = [["Vent", f"{kmh(g.fxi)} km/h", f"rafale max à {p.station.name.title()}, {p.station.where}, à "
                                            f"{hm(g.gust_at or g.t)}"]]
    r = ctx.rain
    if r and r.available and r.total is not None:
        w = r.wettest
        facts.append(["Pluie à l'adresse", f"{num(r.total)} mm", f"dans la journée, dont {num(w.mm)} mm en une heure"])
    orag, _ = perils._observed(ctx, ("ORAG", "ECLAIR"))
    hail, watch = perils._observed(ctx, ("GRELE", "GRESIL"))
    if orag or hail:
        s0 = (hail or orag)[0].station
        facts.append(["Orage, grêle", "Grêle observée" if hail else "Orage observé", f"{s0.name.title()}, {s0.where}"])
    v = ctx.vigilance
    if v and v.available and v.max_colour >= 2:
        top = v.phenomena[0]
        others = [ph.name for ph in v.phenomena[1:] if ph.max_colour >= 3]
        facts.append(["Vigilance Météo-France", f"{vg.COLOURS[top.max_colour].capitalize()} « {top.name} »",
                      ("aussi orange : " + ", ".join(others)) if others else "dans le département ce jour-là"])
    return {"unit": "km", "site": [round(ctx.loc.lat, 5), round(ctx.loc.lon, 5)], "radius": e.radius_mi,
            "ring_step": e.ring_step, "site_label": "Adresse", "stations": stations,
            "address": ctx.loc.matched_address, "date": day_fr(ctx.day.day), "pdf": "/static/fr/exemple-releve.pdf",
            "facts": facts[:4]}


def main():
    ctx = gather(ADDRESS, DAY, refresh="--refresh" in sys.argv, report_type="fr-autre")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_bytes(build_pdf(ctx))
    MAP.write_text(json.dumps(site_map(ctx), ensure_ascii=False, separators=(",", ":")))
    print(ctx.report_id, OUT, MAP)


if __name__ == "__main__":
    main()
