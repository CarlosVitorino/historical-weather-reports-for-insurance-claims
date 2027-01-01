"""The French daily files, vigilance bulletins and COMEPHORE rain grid, from synthetic data in the published layouts."""
import gzip
import io
from datetime import date, datetime, timezone

from wxreport.markets.fr import comephore, quotidien, vigilance
from wxreport.timewin import local_day

SITE = (48.3852, -4.49345)


# -- daily files -----------------------------------------------------------------------------------------------------
def test_daily_file_names():
    ref, fam = quotidien.parse_name("Q_29_previous-1950-2024_autres-parametres.csv.gz")
    assert (ref.dep, ref.y0, ref.y1, ref.latest, fam) == ("29", 1950, 2024, False, "autres-parametres")
    ref, fam = quotidien.parse_name("Q_2A_latest-2025-2026_RR-T-Vent.csv.gz")
    assert (ref.dep, ref.latest, fam) == ("2A", True, "RR-T-Vent")
    assert quotidien.parse_name("Q_29_avant-1949_RR-T-Vent.csv.gz")[0].y1 == 1949


def test_daily_extract_and_parse():
    head = "NUM_POSTE;NOM_USUEL;LAT;LON;ALTI;AAAAMMJJ;RR;QRR;TN;QTN;TX;QTX;FXI;QFXI;GRELE;QGRELE;ORAG;QORAG;NEIG;QNEIG"
    rows = [
        "29075001;BREST-GUIPAVAS;48.444;-4.412;94;20231102;12.9;1;7.7;1;10.0;1;43.2;1;0;1;1;1;0;1",
        "29075001;BREST-GUIPAVAS;48.444;-4.412;94;20231020;1.0;1;7.0;1;10.0;1;10.0;1;0;1;0;1;0;1",
        "29190001;FAR-AWAY;47.0;-2.0;10;20231102;5.0;1;7.0;1;10.0;1;;;;;;;;",
        "29019001;PLOUZANE;48.36;-4.57;60;20231102;11.0;1;;;;;;;;;;;;",
    ]
    raw = gzip.compress(("\n".join([head] + rows) + "\n").encode())
    body = quotidien.extract(raw, *SITE, {"20231101", "20231102"}, 50)
    assert body.decode().count("\n") == 3                 # header + Brest (Nov 2) + Plouzané
    out = {}
    quotidien.parse(body, *SITE, out)
    brest = out["29075001"].days[date(2023, 11, 2)]
    assert (brest.rr, brest.tn, brest.flags) == (12.9, 7.7, {"GRELE": 0, "ORAG": 1, "NEIG": 0})
    assert out["29075001"].observes("ORAG") and not out["29019001"].observes("ORAG")


# -- vigilance ---------------------------------------------------------------------------------------------------------
def _bulletin(issued, begin, end, items):
    return {"issued": issued, "periods": [{"echeance": "J", "begin": begin, "end": end, "domains": [
        {"domain_id": "29", "phenomenon_items": [
            {"phenomenon_id": pid, "phenomenon_max_color_id": max(c for _, _, c in tl),
             "timelaps_items": [{"begin_time": b, "end_time": e, "color_id": c} for b, e, c in tl]}
            for pid, tl in items.items()]}]}]}


def test_vigilance_latest_bulletin_wins_and_spells_merge():
    day = local_day(date(2023, 11, 2), "Europe/Paris")      # 2023-11-01T23:00Z to 2023-11-02T23:00Z
    early = _bulletin("2023-11-01T15:00:00Z", "2023-11-01T15:00:00Z", "2023-11-03T00:00:00Z",
                      {"1": [("2023-11-01T15:00:00Z", "2023-11-03T00:00:00Z", 3)]})
    later = _bulletin("2023-11-02T05:00:00Z", "2023-11-02T05:00:00Z", "2023-11-03T00:00:00Z",
                      {"1": [("2023-11-02T05:00:00Z", "2023-11-02T09:00:00Z", 4),
                             ("2023-11-02T09:00:00Z", "2023-11-03T00:00:00Z", 2)]})
    v = vigilance.in_force([later, early], "29", day)
    wind = v.phenomena[0]
    assert v.available and wind.name == "vent violent" and wind.max_colour == 4
    assert [(s.colour, s.start.hour, s.end.hour) for s in wind.spells] == [(3, 23, 5), (4, 5, 9), (2, 9, 23)]


def test_vigilance_before_archive():
    v = vigilance.collect(None, "29", local_day(date(2021, 1, 5), "Europe/Paris"))
    assert not v.available and "28 novembre 2022" in v.note


# -- COMEPHORE ---------------------------------------------------------------------------------------------------------
def test_comephore_projection_places_cities_on_the_grid():
    x0, y0 = -619652.0740559181, -3526818.337931887        # the published grid's top-left corner
    brest, paris, lille = (comephore.cell(*p, x0, y0) for p in (SITE, (48.857, 2.352), (50.63, 3.06)))
    assert brest == (294, 606) and 0 < paris[0] - brest[0] < 600 and lille[1] < paris[1]


def test_comephore_reads_the_address_cell():
    from PIL import Image, TiffImagePlugin
    x0, y0 = -619652.0740559181, -3526818.337931887
    col, row = comephore.cell(*SITE, x0, y0)
    im = Image.new("I;16", (1536, 1536), comephore.NODATA)
    im.putpixel((col, row), 36)
    im.putpixel((col + 2, row - 1), 80)
    tags = TiffImagePlugin.ImageFileDirectory_v2()
    tags[33922] = (0.0, 0.0, 0.0, x0, y0, 0.0)
    tags[33550] = (1000.0, 1000.0, 0.0)
    buf = io.BytesIO()
    im.save(buf, format="TIFF", tiffinfo=tags)
    v, around, rc = comephore.read_cells(buf.getvalue(), *SITE)
    assert (v, max(around), rc) == (36, 80, (col, row))
    rain = comephore.Rain(True, [comephore.RainHour(datetime(2023, 11, 2, h, tzinfo=timezone.utc), mm, mm)
                                 for h, mm in ((1, 0.4), (2, 3.6), (3, None))])
    assert (rain.total, rain.wettest.t.hour, rain.missing) == (4.0, 2, 1)


def test_a_source_in_maintenance_does_not_break_the_report(tmp_path, monkeypatch):
    """1 January 2027: Géorisques redirected to an HTML maintenance page and every paid French report failed."""
    from types import SimpleNamespace
    from wxreport import snapshot
    from wxreport.markets.fr import catnat
    page = SimpleNamespace(status_code=200, url="https://maintenance.example", content=b"<!doctype html>Maintenance",
                           raise_for_status=lambda: None)
    monkeypatch.setattr(snapshot, "_get", lambda *a, **k: page)
    snap = snapshot.Snapshot.open({"address": "x", "date": "2026-12-27"}, root=tmp_path)
    found, note = catnat.collect(snap, "29019", date(2026, 12, 27))
    assert found == [] and "indisponible" in note
    assert snap.sources["georisques_catnat"]["status"] == "error"        # asked again on a retry
