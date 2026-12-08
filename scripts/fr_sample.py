"""Build the public French sample report: Storm Ciarán in Brest, 2 November 2023, from real Météo-France data
(claim type "autre": every phenomenon, wind first).

    .venv/bin/python scripts/fr_sample.py [--refresh]
      → wxreport/static/fr/exemple-releve.pdf      linked from /fr ("Voir un exemple") and listed in the sitemap
      → wxreport/static/fr/site-map.json           the live map and page-1 facts on the /fr landing (static/hero.js)
      → wxreport/static/fr/exemple-gel.pdf, exemple-route.pdf   the short reports (frozen pipes, road accident)
      → wxreport/static/fr/art.json                the landing page's mini-charts, observed rows and gallery (fr/art.py)
      → wxreport/static/fr/carte-{tempete,eau,autre}.svg   claim-card headers drawn from the sample's data
      → wxreport/static/fr/exemple-p<N>.webp       thumbnails of the sample's pages (needs pdftoppm)

Replays the snapshot under data/snapshots once retrieved; --refresh retrieves the sources again. The address is a
public shopping street in the centre of Brest.
"""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from wxreport.fr import THRESHOLDS_KMH, art, meteofrance as mf, perils  # noqa: E402
from wxreport.fr.report import build_pdf, gather  # noqa: E402
from wxreport.fr.fmt import day_fr, kmh  # noqa: E402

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
    facts = [list(t) for t in perils.tiles(ctx)]      # exactly the PDF's page-1 tiles
    return {"unit": "km", "site": [round(ctx.loc.lat, 5), round(ctx.loc.lon, 5)], "radius": e.radius_mi,
            "ring_step": e.ring_step, "site_label": "Adresse", "stations": stations,
            "address": ctx.loc.matched_address, "date": day_fr(ctx.day.day), "pdf": "/static/fr/exemple-releve.pdf",
            "facts": facts}


# The sample's pages shown on the landing page: (page, title).
GALLERY = [(1, "Carte et chiffres clés"), (2, "Constatations"), (3, "La journée heure par heure"),
           (4, "Vigilance et phénomènes"), (11, "Annexe : lignes publiées")]


def landing_art(ctx) -> dict:
    """The pictures of the /fr landing page, drawn from the sample's snapshot."""
    for kind in ("tempete", "eau", "autre"):
        (OUT.parent / f"carte-{kind}.svg").write_text(art.header_svg(kind, ctx))
    wind, wind_cap = art.wind_svg(ctx)
    rain, rain_cap = art.rain_svg(ctx)
    info = subprocess.run(["pdfinfo", str(OUT)], capture_output=True, text=True, check=True).stdout
    return {"wind": wind, "wind_cap": wind_cap, "rain": rain, "rain_cap": rain_cap, "rows": art.rows(ctx),
            "gallery": thumbs(OUT, GALLERY), "pages": int(re.search(r"Pages:\s+(\d+)", info)[1])}


def thumbs(pdf: Path, pages: list) -> list:
    from PIL import Image
    with tempfile.TemporaryDirectory() as tmp:
        for p, _ in pages:
            subprocess.run(["pdftoppm", "-f", str(p), "-l", str(p), "-r", "110", "-png", "-singlefile", str(pdf),
                            f"{tmp}/p{p}"], check=True)
            Image.open(f"{tmp}/p{p}.png").convert("RGB").save(pdf.parent / f"exemple-p{p}.webp", quality=72, method=6)
    return [list(x) for x in pages]


# The short reports' samples, linked from their cards on /fr: real days at the same public address.
EXTRA = [("gel", "2021-02-11", "exemple-gel.pdf"),          # the February 2021 cold spell in Brittany
         ("route", "2026-11-20", "exemple-route.pdf")]      # a foggy evening in Brest


def main():
    refresh = "--refresh" in sys.argv
    ctx = gather(ADDRESS, DAY, refresh=refresh, report_type="fr-autre")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_bytes(build_pdf(ctx))
    MAP.write_text(json.dumps(site_map(ctx), ensure_ascii=False, separators=(",", ":")))
    (OUT.parent / "art.json").write_text(json.dumps(landing_art(ctx), ensure_ascii=False, separators=(",", ":")))
    print(ctx.report_id, OUT, MAP)
    for kind, day, name in EXTRA:
        c = gather(ADDRESS, day, refresh=refresh, report_type=f"fr-{kind}")
        (OUT.parent / name).write_bytes(build_pdf(c))
        print(c.report_id, OUT.parent / name)


if __name__ == "__main__":
    main()
