"""Build the public Belgian samples: Storm Eunice in Ghent, 18 February 2022, from real RMI open data, in each of the
report's three languages.

    .venv/bin/python scripts/be_sample.py [--refresh]
      → wxreport/static/be/exemple-<lang>.pdf          linked from /be, /be/nl and /be/en ("Voir un exemple")
      → wxreport/static/be/exemple-<lang>-p<N>.webp    thumbnails of every page (needs pdftoppm)
      → wxreport/static/be/part-{map,chart}-<lang>.webp   page 1's parts, for the landing's "what you get"
      → wxreport/static/be/site-map.json               the live map and page-1 facts on the landing (static/hero.js)

Replays the snapshots kept in tests/fixtures/snapshots (the report tests use the same ones); --refresh retrieves the
sources again. The address is a public shopping street in the centre of Ghent.
"""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from wxreport.markets.be import LANGS, THRESHOLD_KMH, report_type  # noqa: E402
from wxreport.markets.be.fmt import Fmt  # noqa: E402
from wxreport.markets.be.pdfreport import tiles, verdict  # noqa: E402
from wxreport.markets.be.report import build_pdf, gather, kmh  # noqa: E402

ADDRESS, DAY = "Veldstraat 1, 9000 Gent", "2022-02-18"
OUT = ROOT / "wxreport/static/be"
SNAPSHOTS = ROOT / "tests/fixtures/snapshots"


def pages_of(pdf: Path) -> int:
    info = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True, check=True).stdout
    return int(re.search(r"Pages:\s+(\d+)", info)[1])


def thumb(pdf: Path, page: int, name: str) -> None:
    from PIL import Image
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["pdftoppm", "-f", str(page), "-l", str(page), "-r", "110", "-png", "-singlefile", str(pdf),
                        f"{tmp}/p"], check=True)
        Image.open(f"{tmp}/p.png").convert("RGB").save(OUT / name, quality=72, method=6)


# Page 1's parts as fractions of the page (left, top, right, bottom): the verdict, the station map, the day's curve.
# The landing's cards are about 1.7 wide for 1 high: the map around the address, the morning to the afternoon peak.
PARTS = {"map": (0.22, 0.305, 0.78, 0.566), "chart": (0.085, 0.655, 0.70, 0.887)}


def parts(pdf: Path, lang: str) -> None:
    from PIL import Image
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["pdftoppm", "-f", "1", "-l", "1", "-r", "170", "-png", "-singlefile", str(pdf), f"{tmp}/p"],
                       check=True)
        im = Image.open(f"{tmp}/p.png").convert("RGB")
        w, h = im.size
        for name, (a, b, c, d) in PARTS.items():
            im.crop((round(a * w), round(b * h), round(c * w), round(d * h))).save(
                OUT / f"part-{name}-{lang}.webp", quality=80, method=6)


def plain(text: str) -> str:
    return re.sub(r"<[^>]+>", "", text).replace("&amp;", "&")


def site_map(ctx, facts: dict, verdicts: dict) -> dict:
    """The landing card: the stations within the PDF map's 30 km, the same rings, and page 1's tiles per language."""
    stations = []
    for sd in ctx.stations:
        p = ctx.peak(sd)
        if p is None or sd.station.distance_km > 36:
            continue
        stations.append({"at": [round(sd.station.lat, 5), round(sd.station.lon, 5)],
                         "name": f"{sd.station.name} {kmh(p.gust_ms)}", "strong": kmh(p.gust_ms) >= THRESHOLD_KMH})
    return {"unit": "km", "site": [round(ctx.loc.lat, 5), round(ctx.loc.lon, 5)], "radius": 30.0, "ring_step": 10.0,
            "site_label": "Adres", "stations": stations, "address": ctx.loc.matched_address,
            "pages": pages_of(OUT / "exemple-fr.pdf"), "facts": facts, "verdict": verdicts}


def main(refresh: bool) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    facts, verdicts, ctx_fr = {}, {}, None
    for lang in LANGS:
        ctx = gather(ADDRESS, DAY, root=SNAPSHOTS, refresh=refresh, report_type_value=report_type(lang))
        pdf = OUT / f"exemple-{lang}.pdf"
        pdf.write_bytes(build_pdf(ctx))
        for p in range(1, pages_of(pdf) + 1):
            thumb(pdf, p, f"exemple-{lang}-p{p}.webp")
        parts(pdf, lang)
        facts[lang] = [list(x) for x in tiles(ctx, Fmt(lang))]
        head, sub, _ = verdict(ctx, Fmt(lang))
        verdicts[lang] = [plain(head), plain(sub)]
        ctx_fr = ctx_fr or ctx
        print(ctx.report_id, pdf)
    (OUT / "site-map.json").write_text(json.dumps(site_map(ctx_fr, facts, verdicts), ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    main("--refresh" in sys.argv)
