"""The French report from a synthetic snapshot: Météo-France extracts, a BAN match and Géorisques.

The station rows follow the published layout of the hourly files (H_<dep>_<period>.csv.gz); the values are made up
for the test, so nothing here is a claim about real weather.
"""
import gzip
import json
from datetime import date, datetime, timedelta, timezone

import pytest

from wxreport.markets.fr import comephore, meteofrance as mf, quotidien, vigilance
from wxreport.markets.fr.report import InvalidRequest, build_pdf, gather
from wxreport.snapshot import Snapshot

HEADER = ("NUM_POSTE;NOM_USUEL;LAT;LON;ALTI;AAAAMMJJHH;RR1;QRR1;DRR1;QDRR1;FF;QFF;DD;QDD;FXY;QFXY;DXY;QDXY;HXY;QHXY;"
          "FXI;QFXI;DXI;QDXI;HXI;QHXI;T;QT")
SITE = (48.3904, -4.4861)      # a point in Brest
STATIONS = [("29075001", "BREST-GUIPAVAS", 48.4440, -4.4120, 94, 1.0),
            ("29019001", "PLOUZANE", 48.3600, -4.5700, 60, 0.9),
            ("29190001", "QUIMPER", 47.9750, -4.1600, 92, 0.6)]
ADDRESS = "10 Rue de Siam, 29200 Brest"
DAY = "2023-11-02"


def hourly_csv() -> str:
    lines = [HEADER]
    t = datetime(2023, 10, 31, 23, tzinfo=timezone.utc)
    while t <= datetime(2023, 11, 3, 23, tzinfo=timezone.utc):
        for num, name, la, lo, alt, k in STATIONS:
            peak = 1 if t.date() == date(2023, 11, 2) and 0 <= t.hour <= 4 else 0
            ff = (8 + 16 * peak) * k
            fxi = (14 + 26 * peak) * k                  # Brest-Guipavas: 40 m/s = 144 km/h at the peak
            rr = 1.2 * peak
            q = "9" if t.date() == date(2023, 11, 2) else "1"
            lines.append(f"{num};{name};{la};{lo};{alt};{t:%Y%m%d%H};{rr:.1f};1;;;{ff:.1f};1;240;1;{ff + 2:.1f};1;"
                         f"240;1;{(t - timedelta(minutes=20)):%H%M};1;{fxi:.1f};{q};250;1;"
                         f"{(t - timedelta(minutes=17)):%H%M};1;12.5;1")
        t += timedelta(hours=1)
    return "\n".join(lines) + "\n"


def make_snapshot(root, request):
    snap = Snapshot.open(request, root=root)
    csv_text = hourly_csv()
    lat, lon = SITE
    body = mf.extract(gzip.compress(csv_text.encode()), lat, lon,
                      datetime(2023, 10, 31, 23, tzinfo=timezone.utc), datetime(2023, 11, 3, 23, tzinfo=timezone.utc))
    snap.put(mf.PREFIX + "H_29_previous-2020-2023", body,
             url=mf.FILE_BASE + "H_29_previous-2020-2023.csv.gz", retrieved_at="2026-12-08T10:00:00+00:00",
             params={"file_sha256": "ab" * 32, "file_bytes": 123})
    ban = {"features": [{"geometry": {"coordinates": [SITE[1], SITE[0]]},
                         "properties": {"label": "10 Rue de Siam 29200 Brest", "score": 0.97, "citycode": "29019",
                                        "city": "Brest", "postcode": "29200", "type": "housenumber"}}]}
    snap.put("ban_search", json.dumps(ban).encode(), url="https://data.geopf.fr/geocodage/search",
             retrieved_at="2026-12-08T10:00:00+00:00")
    cat = {"results": 2, "data": [
        {"code_national_catnat": "INTE2330000A", "libelle_risque_jo": "Inondations et/ou Coulées de Boue",
         "date_debut_evt": "01/11/2023", "date_fin_evt": "03/11/2023", "date_publication_arrete": "20/11/2023",
         "date_publication_jo": "25/11/2023"},
        {"code_national_catnat": "OLD", "libelle_risque_jo": "Inondations", "date_debut_evt": "01/01/1999",
         "date_fin_evt": "02/01/1999"}]}
    snap.put("georisques_catnat", json.dumps(cat).encode(), url="https://georisques.gouv.fr/api/v1/gaspar/catnat",
             retrieved_at="2026-12-08T10:00:00+00:00")
    # Daily values and observed phenomena (published layout, made-up values): a thunderstorm and hail at Brest.
    daily = ("NUM_POSTE;NOM_USUEL;LAT;LON;ALTI;AAAAMMJJ;RR;QRR;TN;QTN;TX;QTX;FXI;QFXI;ORAG;QORAG;GRELE;QGRELE;"
             "BROU;QBROU\n"
             "29075001;BREST-GUIPAVAS;48.444;-4.412;94;20231102;31.5;1;-1.5;1;10.0;1;40.0;1;1;1;1;1;0;1\n"
             "29019001;PLOUZANE;48.36;-4.57;60;20231102;27.0;1;0.4;1;11.0;1;;;;;;;;\n")
    snap.put(quotidien.PREFIX + "Q_29_previous-1950-2024_RR-T-Vent", daily.encode(),
             url=mf.BUCKET + "/" + quotidien.QUOT_PREFIX + "Q_29_previous-1950-2024_RR-T-Vent.csv.gz",
             retrieved_at="2026-12-08T10:00:00+00:00", params={"file_sha256": "cd" * 32, "file_bytes": 456})
    # Vigilance: orange "vent violent" from 02h to 08h Paris time (01h to 07h UTC).
    tl = [{"begin_time": "2023-11-01T23:00:00Z", "end_time": "2023-11-02T01:00:00Z", "color_id": 2},
          {"begin_time": "2023-11-02T01:00:00Z", "end_time": "2023-11-02T07:00:00Z", "color_id": 3},
          {"begin_time": "2023-11-02T07:00:00Z", "end_time": "2023-11-03T00:00:00Z", "color_id": 1}]
    bulletin = {"issued": "2023-11-01T15:00:00Z", "periods": [{"echeance": "J", "begin": "2023-11-01T15:00:00Z",
                "end": "2023-11-03T00:00:00Z", "domains": [{"domain_id": "29", "phenomenon_items": [
                    {"phenomenon_id": "1", "phenomenon_max_color_id": 3, "timelaps_items": tl}]}]}]}
    snap.put(vigilance.NAME, json.dumps({"dep": "29", "bulletins": [bulletin]}).encode(),
             url=mf.BUCKET + "/" + vigilance.ROOT + "2023/11/02/", retrieved_at="2026-12-08T10:00:00+00:00",
             params={"departement": "29", "bulletins": [{"url": "x", "sha256": "ef" * 32}]})
    # Rain at the address: 2 mm an hour from 01h to 06h UTC, tenths of a mm as published.
    values = {(datetime(2023, 11, 1, 23, tzinfo=timezone.utc) + timedelta(hours=h)).isoformat():
              [20 if 2 <= h <= 7 else 0, 35 if 2 <= h <= 7 else 0] for h in range(1, 25)}
    snap.put(comephore.NAME, json.dumps({"lat": SITE[0], "lon": SITE[1], "values": values,
                                         "unpublished_months": []}).encode(),
             url=comephore.BASE, retrieved_at="2026-12-08T10:00:00+00:00", params={"files": []})
    return snap


@pytest.fixture(autouse=True)
def no_map_tiles(monkeypatch):
    """No network in tests: the IGN basemap is a plain synthetic image, so the map is still drawn."""
    from PIL import Image
    from wxreport.markets.fr import areamap as fr_areamap

    def collect(snap, ext):
        ext.basemap = Image.new("RGB", (220, 122), (236, 240, 232))
        return ext
    monkeypatch.setattr(fr_areamap, "collect", collect)


@pytest.fixture
def ctx(tmp_path):
    request = {"address": ADDRESS, "date": DAY, "lat": None, "lon": None, "report_type": "fr-tempete",
               "event_time": None}
    make_snapshot(tmp_path, request)
    return gather(ADDRESS, DAY, root=tmp_path, report_type="fr-tempete")


def test_extract_keeps_near_stations_and_window():
    body = mf.extract(gzip.compress(hourly_csv().encode()), *SITE, datetime(2023, 11, 2, 0, tzinfo=timezone.utc),
                      datetime(2023, 11, 2, 5, tzinfo=timezone.utc), radius_km=20)
    rows = body.decode().strip().splitlines()
    assert rows[0] == HEADER
    names = {r.split(";")[1] for r in rows[1:]}
    assert names == {"BREST-GUIPAVAS", "PLOUZANE"}          # Quimper is ~50 km away
    assert len(rows) == 1 + 2 * 6


def test_gust_time_crosses_midnight():
    t = mf._gust_time(datetime(2023, 11, 2, 0, tzinfo=timezone.utc), "2343")
    assert t == datetime(2023, 11, 1, 23, 43, tzinfo=timezone.utc)
    assert mf._gust_time(datetime(2023, 11, 2, 3, tzinfo=timezone.utc), "243") == \
        datetime(2023, 11, 2, 2, 43, tzinfo=timezone.utc)


def test_file_names():
    r = mf.parse_name("H_29_latest-2024-2025.csv.gz")
    assert (r.dep, r.y0, r.y1, r.latest) == ("29", 2024, 2025, True)
    assert mf.parse_name("H_2A_1990-1999.csv.gz").dep == "2A"
    assert mf.parse_name("H_29_previous-2020-2023_autres-parametres.csv.gz") is None
    refs = [mf.parse_name(n) for n in ("H_29_previous-2020-2023.csv.gz", "H_29_latest-2024-2025.csv.gz",
                                       "H_33_latest-2024-2025.csv.gz")]
    assert [r.name for r in mf.files_for(refs, "29", {2023, 2024})] == \
        ["H_29_previous-2020-2023.csv.gz", "H_29_latest-2024-2025.csv.gz"]


def test_report_reads_stations_and_thresholds(ctx):
    assert ctx.loc.city == "Brest" and ctx.loc.dep == "29"
    assert [s.station.name for s in ctx.stations][:2] == ["PLOUZANE", "BREST-GUIPAVAS"]
    p = ctx.primary
    g = mf.max_gust(ctx.day_hours(p))
    assert round(g.fxi * 3.6) == 130                       # Plouzané: 40 * 0.9 m/s
    assert len(ctx.day_hours(p)) == 24
    assert [a.code for a in ctx.catnat] == ["INTE2330000A"]
    assert ctx.report_id.startswith("WEF-2023-11-02-")


def test_pdf_is_deterministic(ctx, tmp_path):
    a = build_pdf(ctx)
    b = build_pdf(gather(ADDRESS, DAY, root=tmp_path, offline=True))
    assert a[:4] == b"%PDF" and a == b


def test_pdf_text_is_french(ctx):
    from io import BytesIO
    pypdf = pytest.importorskip("pypdf")
    text = " ".join(p.extract_text() for p in pypdf.PdfReader(BytesIO(build_pdf(ctx))).pages).replace("\n", " ")
    assert "Relevé météo à l'adresse" in text
    assert "130 km/h" in text and "atteint" in text
    assert "n'est pas un certificat délivré par Météo-France" in text


def test_rejects_unfinished_day(tmp_path):
    with pytest.raises(InvalidRequest):
        gather(ADDRESS, "2026-12-08", root=tmp_path, now=datetime(2026, 12, 8, 12, tzinfo=timezone.utc))


def test_missing_gust_hours_make_the_maximum_a_minimum(ctx):
    from dataclasses import replace as dc_replace
    from io import BytesIO
    p = ctx.primary
    assert ctx.gust_gap(p) == 0
    # The station stops transmitting after its first hours of the day, as Pointe du Raz did during Ciarán.
    day = ctx.day_hours(p)
    cut = {h.t for h in day[3:]}
    p.hours[:] = [dc_replace(h, fxi=None) if h.t in cut else h for h in p.hours]
    assert ctx.gust_gap(p) == len(day) - 3
    pypdf = pytest.importorskip("pypdf")
    text = "".join(pg.extract_text() for pg in pypdf.PdfReader(BytesIO(build_pdf(ctx))).pages)
    assert "h sans mesure" in text.replace("\n", " ")
    assert "au moins" in text


def test_every_phenomenon_in_the_findings_in_claim_type_order(ctx):
    from io import BytesIO
    from wxreport.markets.fr import perils
    rows = perils.rows(ctx)
    text = " | ".join(f"{k}: {v}" for k, v in rows)
    assert rows[0][0] == "Rafale maximale, station la plus proche"
    assert "<b>12,0 mm</b> dans la journée" in text                      # 6 h x 2 mm at the address
    assert "<b>31,5 mm</b> — Brest-Guipavas" in text                     # wettest daily gauge
    assert "Grêle observée: <b>Oui</b> — Brest-Guipavas" in text
    assert "<b>orange</b> « vent violent » (02h00-08h00)" in text
    assert [t[0] for t in perils.tiles(ctx)] == ["Rafale maximale", "Stations à 100 km/h",
                                                 "Vigilance vent violent", "Pluie à l'adresse"]
    # The claim type changes the tiles and the order; the data is the same.
    ctx.kind = "eau"
    assert perils.rows(ctx)[0][0].startswith("Pluie à l'adresse")
    assert [t[1] for t in perils.tiles(ctx)][:2] == ["12,0 mm", "2,0 mm"]
    pypdf = pytest.importorskip("pypdf")
    text = "".join(p.extract_text() for p in pypdf.PdfReader(BytesIO(build_pdf(ctx))).pages)
    for s in ("Pluie, dégât des eaux", "Constatations", "Lieu :", "Phénomènes observés",
              "Pluie à l'adresse, heure par heure", "Annexes techniques", "AAAAMMJJHH"):
        assert s in text, s


def test_short_reports_lead_with_their_chart(ctx):
    from io import BytesIO
    from wxreport.markets.fr import perils
    pypdf = pytest.importorskip("pypdf")
    ctx.kind = "route"
    assert [t[0] for t in perils.tiles(ctx)][0] == "Visibilité la plus faible"
    text = "".join(p.extract_text() for p in pypdf.PdfReader(BytesIO(build_pdf(ctx))).pages)
    assert "Visibilité, km" in text and "Heure par heure" in text and "qui est responsable" in text
    ctx.kind = "gel"
    assert [t[0] for t in perils.tiles(ctx)][0] == "Température la plus basse"
    text = "".join(p.extract_text() for p in pypdf.PdfReader(BytesIO(build_pdf(ctx))).pages)
    assert "Le froid avant la date" in text and "chauffage" in text


def test_claim_types():
    from wxreport.markets.fr import KINDS, kind_of
    assert kind_of("fr-grele") == "grele" and kind_of("fr-tempete") == "tempete"
    assert kind_of("fr-nope") == kind_of(None) == "autre"
    assert all(set(order) == set(KINDS["autre"][1]) for _, order in KINDS.values())
