"""Build the public French sample report: Storm Ciarán in Brest, 2 November 2023, from real Météo-France data
(claim type "autre": every phenomenon, wind first).

    .venv/bin/python scripts/fr_sample.py [--refresh]
      → wxreport/static/fr/exemple-releve.pdf      linked from /fr ("Voir un exemple") and listed in the sitemap
      → wxreport/static/fr/site-map.json           the live map and page-1 facts on the /fr landing (static/hero.js)
      → wxreport/static/fr/exemple-<type>.pdf, exemple-<type>-p{1,2}.webp   one sample per claim-type page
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
from wxreport.markets.fr import THRESHOLDS_KMH, art, meteofrance as mf, perils  # noqa: E402
from wxreport.markets.fr.report import build_pdf, gather  # noqa: E402
from wxreport.markets.fr.fmt import day_fr, kmh, station_label  # noqa: E402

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
                         "name": f"{station_label(sd.station.name)} {kmh(g.fxi)}",
                         "strong": kmh(g.fxi) >= THRESHOLDS_KMH[0]})
    facts = [list(t) for t in perils.tiles(ctx)]      # exactly the PDF's page-1 tiles
    return {"unit": "km", "site": [round(ctx.loc.lat, 5), round(ctx.loc.lon, 5)], "radius": e.radius_mi,
            "ring_step": e.ring_step, "site_label": "Adresse", "stations": stations,
            "address": ctx.loc.matched_address, "date": day_fr(ctx.day.day), "pdf": "/static/fr/exemple-releve.pdf",
            "facts": facts}


# The sample's pages shown on the landing page: (page, title).
GALLERY = [(1, "Verdict, carte et journée", "Verdict, map and the day"), (2, "Constatations", "Findings"),
           (4, "Annexes : heure par heure", "Annexes: hour by hour"),
           (5, "Phénomènes, pluie, limites", "Observations, rain, limits"), (7, "Annexe : lignes publiées", "Annex: rows as published")]


def pages_of(pdf: Path) -> int:
    info = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True, check=True).stdout
    return int(re.search(r"Pages:\s+(\d+)", info)[1])


def landing_art(ctx) -> dict:
    """The pictures of the /fr landing page, drawn from the sample's snapshot."""
    for kind in ("tempete", "eau", "autre"):
        (OUT.parent / f"carte-{kind}.svg").write_text(art.header_svg(kind, ctx))
    for p, *_ in GALLERY:
        thumb(OUT, p, f"exemple-p{p}.webp")
    out = {"gallery": [list(x) for x in GALLERY], "pages": pages_of(OUT)}
    for lang in ("fr", "en"):            # the English pages (/fr/en) get the same pictures, captioned in English
        wind, wind_cap = art.wind_svg(ctx, lang)
        rain, rain_cap = art.rain_svg(ctx, lang)
        sfx = "" if lang == "fr" else "_en"
        out |= {f"wind{sfx}": wind, f"wind_cap{sfx}": wind_cap, f"rain{sfx}": rain, f"rain_cap{sfx}": rain_cap,
                f"rows{sfx}": art.rows(ctx, lang)}
    return out


def thumb(pdf: Path, page: int, name: str) -> None:
    from PIL import Image
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["pdftoppm", "-f", str(page), "-l", str(page), "-r", "110", "-png", "-singlefile", str(pdf),
                        f"{tmp}/p"], check=True)
        Image.open(f"{tmp}/p.png").convert("RGB").save(pdf.parent / name, quality=72, method=6)


# One sample per claim-type page (/fr/releves/<slug>, fr/releves.py): a real day that shows what that report is for
# without burying it in events. (claim type, address, date, event, mini-chart on the page's sample card)
KIND_SAMPLES = [
    ("tempete", ADDRESS, DAY, ("tempête Ciarán", "Storm Ciarán"), art.wind_svg),
    ("grele", "Place de la Mairie, 69330 Pusignan", "2024-08-13", ("orage de grêle", "hailstorm"), art.rain_svg),
    ("eau", "Rue de la Liberté, 42800 Rive-de-Gier", "2024-10-17", ("crue du Gier", "Gier flood"), art.rain_svg),
    ("gel", ADDRESS, "2021-02-11", ("vague de froid", "cold spell"), art.week_svg),      # February 2021 in Brittany
    ("route", ADDRESS, "2026-11-20", ("brouillard", "fog"), art.vis_svg),               # a foggy evening in Brest
]


def kind_sample(kind, address, day, event, chart, refresh) -> dict:
    ctx = gather(address, day, refresh=refresh, report_type=f"fr-{kind}")
    pdf = OUT.parent / f"exemple-{kind}.pdf"
    pdf.write_bytes(build_pdf(ctx))
    for p in (1, 2):
        thumb(pdf, p, f"exemple-{kind}-p{p}.webp")
    svg, cap = chart(ctx)
    svg_en, cap_en = chart(ctx, "en")
    d = ctx.day.day
    print(ctx.report_id, pdf)
    return {"pdf": f"fr/{pdf.name}", "place": ctx.loc.matched_address, "date": f"{day_fr(d)} ({event[0]})",
            "date_en": f"{d.day} {d:%B} {d.year} ({event[1]})", "pages": pages_of(pdf),
            "facts": [list(t) for t in perils.tiles(ctx)], "chart": svg, "caption": cap, "chart_en": svg_en,
            "caption_en": cap_en}


def main():
    refresh = "--refresh" in sys.argv
    ctx = gather(ADDRESS, DAY, refresh=refresh, report_type="fr-autre")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_bytes(build_pdf(ctx))
    MAP.write_text(json.dumps(site_map(ctx), ensure_ascii=False, separators=(",", ":")))
    out = landing_art(ctx)
    print(ctx.report_id, OUT, MAP)
    out["kinds"] = {k[0]: kind_sample(*k, refresh) for k in KIND_SAMPLES}
    (OUT.parent / "art.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")))


if __name__ == "__main__":
    main()
