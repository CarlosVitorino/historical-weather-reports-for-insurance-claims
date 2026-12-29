"""Build the public samples of the multi-day report, from real public data, one per market and report language.

    .venv/bin/python scripts/multiday_sample.py [us|fr|be ...]
      → wxreport/static/multiday/<market>-<lang>.pdf        the sample, linked from the multi-day page
      → wxreport/static/multiday/<market>-<lang>-p<N>.webp  a thumbnail of every page (needs pdftoppm)
      → wxreport/static/multiday/samples.json               each sample's place, period and headline figures

The sources' answers are kept in /tmp/multiday-samples/<market>/ (snapshots, too large for the repository), so a
second run on the same machine replays them and gives the same bytes. Every address is a public place: a city hall or a shopping street.
"""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from wxreport.multiday import report_type  # noqa: E402
from wxreport.multiday.pdf import render, thresholds  # noqa: E402
from wxreport.multiday.web import spec_for  # noqa: E402

OUT = ROOT / "wxreport/static/multiday"
SNAPSHOTS = Path("/tmp/multiday-samples")

# market → (address, first day, last day, the report's languages); why each period: something happened in it
SAMPLES = {
    # Spring storms around Omaha: the 26 April 2024 tornadoes and days of rain on either side
    "us": ("1819 Farnam St, Omaha, NE 68183", "2024-04-20", "2024-05-10", ("en",)),
    # Storm Ciarán (2 November 2023) and the wet weeks around it, in the centre of Brest
    "fr": ("10 Rue de Siam 29200 Brest", "2023-10-25", "2023-11-14", ("fr", "en")),
    # Storms Dudley, Eunice and Franklin (16 to 21 February 2022) in the centre of Ghent
    "be": ("Veldstraat 1, 9000 Gent", "2022-02-07", "2022-02-27", ("fr", "nl", "en")),
}


def pages_of(pdf: Path) -> int:
    info = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True, check=True).stdout
    return int(re.search(r"Pages:\s+(\d+)", info)[1])


def thumb(pdf: Path, page: int, name: str) -> None:
    from PIL import Image
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["pdftoppm", "-f", str(page), "-l", str(page), "-r", "110", "-png", "-singlefile", str(pdf),
                        f"{tmp}/p"], check=True)
        Image.open(f"{tmp}/p.png").convert("RGB").save(OUT / name, quality=74, method=6)


def facts(period, units) -> dict:
    """The headline figures the page shows next to the sample: counted at the reference stations, like the PDF."""
    th = thresholds(units)
    st_p, st_t, st_g = period.nearest_with("precip"), period.nearest_with("tmin"), period.nearest_with("gust")
    out = {"days": len(period.dates)}
    if st_p:
        mm = [d.precip for d in st_p.days if d.precip is not None]
        out |= {"rain_days": sum(1 for x in mm if x >= th.rain_low), "rain_total_mm": round(sum(mm), 1),
                "rain_station": st_p.name}
    if st_t:
        out |= {"frost_days": sum(1 for d in st_t.days if d.tmin is not None and d.tmin < 0),
                "tmin_c": min((d.tmin for d in st_t.days if d.tmin is not None), default=None)}
    if st_g:
        best = max((d for d in st_g.days if d.gust is not None), key=lambda d: d.gust, default=None)
        if best:
            out |= {"gust_ms": round(best.gust, 2), "gust_day": best.day.isoformat(), "gust_station": st_g.name,
                    "gust_km": round(st_g.distance_km, 1),
                    "wind_days": sum(1 for d in st_g.days if d.gust is not None and d.gust >= th.gust_low)}
    # one row per day at the reference stations: the page draws the period from it (rain bars, gust dots)
    by = lambda st, attr: {d.day: getattr(d, attr) for d in st.days} if st else {}  # noqa: E731
    rain, gust, lo, hi = by(st_p, "precip"), by(st_g, "gust"), by(st_t, "tmin"), by(st_t, "tmax")
    r = lambda x, n=1: None if x is None else round(x, n)  # noqa: E731
    out["daily"] = [[d.isoformat(), r(rain.get(d)), r(gust.get(d), 2), r(lo.get(d)), r(hi.get(d))]
                    for d in period.dates]
    out["stations"] = len(period.reporting)
    out["warnings"] = len(period.warnings)
    return out


def build(market: str) -> dict:
    spec = spec_for(market)
    address, start, end, langs = SAMPLES[market]
    root = SNAPSHOTS / market
    root.mkdir(parents=True, exist_ok=True)
    loc = spec.locate(root, address, None, None)
    order = {"market": market, "address": address, "loss_date": start, "end_date": end, "lat": None, "lon": None,
             "report_type": report_type(langs[0]), "lang": langs[0], "matched_address": loc.matched,
             "site_lat": loc.lat, "site_lon": loc.lon, "county": loc.area}
    period = spec.gather(order, root)
    out = {"address": address, "matched": loc.matched, "start": start, "end": end, "pages": {}}
    for lang in langs:
        pdf = OUT / f"{market}-{lang}.pdf"
        pdf.write_bytes(render(period, lang, spec.units, spec.warnings))
        n = pages_of(pdf)
        for old in OUT.glob(f"{market}-{lang}-p*.webp"):        # thumbnails of a longer earlier build
            if int(old.stem.rsplit("-p", 1)[1]) > n:
                old.unlink()
        for p in range(1, n + 1):
            thumb(pdf, p, f"{market}-{lang}-p{p}.webp")
        out["pages"][lang] = n
        print(f"{pdf.relative_to(ROOT)}: {n} pages")
    out["facts"] = facts(period, spec.units)
    return out


def main(argv: list[str]) -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    index = OUT / "samples.json"
    data = json.loads(index.read_text()) if index.exists() else {}
    for market in argv or list(SAMPLES):
        data[market] = build(market)
    index.write_text(json.dumps(data, indent=1, sort_keys=True, ensure_ascii=False) + "\n")
    print(json.dumps(data, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
