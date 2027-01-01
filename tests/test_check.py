"""The free check (wxreport/check.py, wxreport/markets/fr/check.py): the answer, what it keeps for the report, the hooks."""
from dataclasses import replace
from datetime import date, datetime, timedelta, timezone

import pytest
import requests
from fastapi.testclient import TestClient

from test_storms import PLANO, make_client
from wxreport.markets.us import web as us_web
from wxreport import check, config, geo, web
from wxreport.markets.us import check as us_check
from wxreport.markets.us import checkdata as checkdata_us
from wxreport.markets.us.sources import ghcnh
from wxreport.snapshot import SourceUnavailable
from wxreport.markets.fr import check as fr_check, checkdata, geocode, meteofrance as mf, wind

BREST = (48.3904, -4.4861)
STATIONS = {"29075001": ("BREST-GUIPAVAS", 48.4442, -4.4119, 94.0), "29190001": ("LANVEOC", 48.2817, -4.4450, 85.0),
            "29214001": ("LANDIVISIAU", 48.5292, -4.1517, 95.0), "29058001": ("SUMMIT", 48.40, -4.50, 1500.0)}


def fr_db(tmp_path) -> wind.WindDB:
    db = wind.WindDB(tmp_path / "fr_wind.db")
    ms = lambda kmh: (kmh / 3.6, "2023-11-02T02:26:00+00:00", "1", 24)  # noqa: E731
    db.load("29", STATIONS, {("29075001", "2023-11-02"): ms(156), ("29190001", "2023-11-02"): ms(171),
                             ("29214001", "2023-11-02"): ms(95), ("29058001", "2023-11-02"): ms(210),
                             ("29075001", "2023-11-01"): ms(74), ("29075001", "2023-11-03"): ms(68),
                             ("29075001", "2023-06-10"): ms(52)})
    db.load_flags("29", STATIONS, {("29190001", "2023-11-02"): (0, 1)})
    db.load_vigilance("2023-11-02", {"29": (4, 3)})
    return db


def sds_for(gusts: dict, rain: float = 0.6, temp: float = 9.0, ww: dict | None = None) -> list:
    """Fake hours for the stations above, 31 Oct .. 4 Nov 2023 (UTC). gusts: {(num, "2023-11-02"): km/h}."""
    out = []
    for num, (name, la, lo, alt) in STATIONS.items():
        dist, bearing = geo.distance_mi(*BREST, la, lo) * 1.609344, geo.bearing_deg(*BREST, la, lo)
        hours = []
        t0 = datetime(2023, 10, 31, 0, tzinfo=timezone.utc)
        for i in range(24 * 5):
            t = t0 + timedelta(hours=i + 1)
            g = gusts.get((num, (t - timedelta(hours=1)).date().isoformat()))
            hours.append(mf.Hour(t=t, fxi=None if g is None else (g if i % 24 == 3 else min(g, 20)) / 3.6, rr1=rain,
                                 temp=temp + (i % 24) / 6, tn=temp - 1, ww=(ww or {}).get((num, i))))
        out.append(mf.StationDay(mf.Station(num, name, la, lo, alt, dist, bearing), hours))
    return sorted(out, key=lambda sd: sd.station.distance_km)


STORM = {("29075001", "2023-11-02"): 156, ("29190001", "2023-11-02"): 171, ("29214001", "2023-11-02"): 95,
         ("29058001", "2023-11-02"): 210, ("29075001", "2023-11-01"): 74, ("29075001", "2023-11-03"): 68}


def test_fr_storm_day(tmp_path):
    r = fr_check.result(fr_db(tmp_path), *BREST, date(2023, 11, 2), "10 rue de Siam, Brest", "29",
                        today=date(2026, 12, 1), sds=sds_for(STORM))
    # The words are a verdict: the threshold, the storm's name and the warning, no figure, station or distance.
    assert r.level == "storm" and r.title == "Oui : plus de 100 km/h ont été mesurés près de chez vous ce jour-là."
    assert r.text == "Tempête Ciarán. Vigilance rouge en vigueur dans le département."
    tiles = dict((k, (v, s)) for k, v, s in r.tiles)
    assert tiles["Plus forte rafale"][0] == "170–180 km/h" and tiles["Températures"][0] == "8 / 13 °C"
    assert tiles["Observé"][0] == "Orage"                       # the daily flag from fr_wind.db
    assert [(lbl, v) for lbl, v, _, _ in r.days] == [("mer. 1 nov.", "70–80 km/h · 10–20 mm"),
                                                       ("jeu. 2 nov.", "170–180 km/h · 10–20 mm"),
                                                       ("ven. 3 nov.", "60–70 km/h · 10–20 mm")]
    # Named stations with their distance, never what each one measured; the summit doesn't count.
    assert [n for n, _, _ in r.rows] == ["Brest-Guipavas", "Lanveoc", "Landivisiau"] and r.more_rows == 0 and r.kind == "tempete"
    assert r.rows[0][1].endswith("km de l'adresse") and all("00 km/h" in x for _, _, x in r.rows)
    assert [m for m, _ in r.scale.marks] == [80, 100]


def test_fr_any_day_gets_the_weather():
    # A quiet day still answers: temperatures, rain, gust, in English too.
    calm = fr_check.result(None, *BREST, date(2023, 11, 2), "x", "29", lang="en", today=date(2026, 12, 1),
                           sds=sds_for({("29075001", "2023-11-02"): 40}, rain=0.1, temp=12))
    assert calm.level == "calm" and calm.text == "" and dict((k, v) for k, v, _ in calm.tiles)[
        "Strongest gust"] == "40–50 km/h"
    assert dict((k, s) for k, _, s in calm.tiles)["Temperatures"] == "at the nearest station"
    # No database at all (a fresh install): the day is still read.
    nodb = fr_check.result(None, *BREST, date(2023, 11, 2), "x", "29", today=date(2026, 12, 1),
                           sds=sds_for({}, rain=0.0, temp=-3))
    assert nodb.level == "wind" and nodb.title == "Il a gelé près de chez vous ce jour-là." and nodb.kind == "gel"
    assert dict((k, v) for k, v, _ in nodb.tiles)["Plus forte rafale"] == "—"
    rain = fr_check.result(None, *BREST, date(2023, 11, 2), "x", "29", today=date(2026, 12, 1),
                           sds=sds_for({}, rain=2.0))
    assert rain.title.startswith("De fortes pluies") and "48 mm" not in rain.text and "radar" in rain.text and rain.kind == "eau"
    hail = fr_check.result(None, *BREST, date(2023, 11, 2), "x", "29", today=date(2026, 12, 1),
                           sds=sds_for({}, ww={("29075001", 24 * 2 + 15): 90}))
    assert hail.title.startswith("Oui : de la grêle") and "Brest-Guipavas" not in hail.text and hail.kind == "grele"
    # The day after today has no strip entry; yesterday's check works.
    recent = fr_check.result(None, *BREST, date(2023, 11, 2), "x", "29", today=date(2023, 11, 3), sds=sds_for({}))
    assert len(recent.days) == 2


def test_fr_no_answer(tmp_path, monkeypatch):
    old = fr_check.result(None, *BREST, date(2019, 5, 1), "x", today=date(2026, 12, 1))
    assert old.level == "none" and "commence en 2020" in old.title
    empty = fr_check.result(None, *BREST, date(2023, 5, 1), "x", today=date(2026, 12, 1), sds=[])
    assert empty.level == "none" and "Aucune station" in empty.title

    def down(*a):
        raise SourceUnavailable("x")
    monkeypatch.setattr(checkdata, "stations", down)
    assert "ne répond pas" in fr_check.result(None, *BREST, date(2023, 5, 1), "x", today=date(2026, 12, 1)).title


@pytest.fixture
def fr_client(tmp_path, monkeypatch):
    cfg = replace(config.load(), base_url="https://reports.test", data_dir=tmp_path, fake_payments=True)
    monkeypatch.setattr(requests, "get", lambda *a, **k: pytest.fail("no network in tests"))
    monkeypatch.setattr(checkdata, "ready", lambda *a: True)
    monkeypatch.setattr(checkdata, "stations", lambda *a: sds_for(STORM))
    monkeypatch.setattr(geocode, "find", lambda q: {"label": "10 Rue de Siam 29200 Brest", "lat": BREST[0],
                                                    "lon": BREST[1], "source": "ban", "dep": "29"})
    app = web.create_app(cfg, wind_db=fr_db(tmp_path))
    yield TestClient(app)
    app.state.fulfiller.pool.shutdown(wait=True)


def test_fr_check_page(fr_client):
    r = fr_client.get("/fr/verifier", params={"address": "10 rue de siam brest", "date": "2023-11-02"})
    assert r.status_code == 200 and r.headers["x-robots-tag"] == "noindex, nofollow"
    assert "Oui : plus de 100 km/h ont été mesurés près de chez vous ce jour-là." in r.text
    for figure in ("171", "156 km/h", "14,4", "74 km/h"):                       # exact values: in the report only
        assert figure not in r.text, figure
    assert "170–180 km/h" in r.text and "Lanveoc" in r.text and "70–80 km/h" in r.text
    # The report button opens the order form already filled in.
    assert ('href="/fr/commande?address=10+Rue+de+Siam+29200+Brest&amp;loss_date=2023-11-02&amp;lat=48.390400&amp;'
            'lon=-4.486100&amp;type=tempete&amp;from=check"') in r.text
    assert "03h26" not in r.text                                               # nor a gust's time
    en = fr_client.get("/fr/en/check", params={"address": "x", "date": "2023-11-02"})
    assert "Yes: gusts above 100 km/h were measured near your address that day." in en.text and 'href="/fr/en/order?' in en.text
    empty = fr_client.get("/fr/verifier")
    assert empty.status_code == 200 and 'action="/fr/verifier"' in empty.text
    future = fr_client.get("/fr/verifier", params={"address": "x", "date": "2999-01-01"})
    assert 'class="err"' in future.text


def test_fr_check_loads_on_demand(fr_client, monkeypatch):
    """Data not fetched yet: the page answers at once with a progress state, then the result part fills it."""
    monkeypatch.setattr(checkdata, "ready", lambda *a: False)
    r = fr_client.get("/fr/verifier", params={"address": "x", "date": "2023-11-02"})
    assert r.status_code == 200 and "data-load=" in r.text and "Une tempête" not in r.text
    assert "/fr/verifier/resultat?" in r.text and "dep=29" in r.text
    part = fr_client.get("/fr/verifier/resultat", params={"address": "x", "date": "2023-11-02", "lat": BREST[0],
                                                         "lon": BREST[1], "dep": "29"})
    assert part.status_code == 200 and "Oui : plus de 100 km/h" in part.text and "<html" not in part.text
    assert part.headers["x-robots-tag"] == "noindex, nofollow"


def test_fr_hooks(fr_client):
    home = fr_client.get("/fr").text
    assert 'class="qc qc-hero" method="get" action="/fr/verifier"' in home
    assert "Obtenir mon relevé</a>" not in home.split("</section>")[0]       # the hero has one main action
    assert 'class="qc-direct" href="/fr/commande"' in home
    assert 'action="/fr/verifier"' in fr_client.get("/fr/releves/tempete").text
    frost = fr_client.get("/fr/releves/gel-canalisations").text        # every claim type leads with the check
    assert 'action="/fr/verifier"' in frost and '<input type="hidden" name="type" value="gel">' in frost
    assert 'action="/fr/en/check"' in fr_client.get("/fr/en").text


def us_sds(start: date, days: int = 3, gust_ms: float | None = 9.0, rain_mm: float = 0.0, temp: float = 10.0,
           wx: dict | None = None) -> list:
    """Fake GHCNh hours at two stations near Plano: routine METARs at :53 UTC from `start`, 00Z."""
    out = []
    for sid, icao, name, la, lo in (("USW00053914", "KADS", "DALLAS ADDISON AP", 32.968, -96.836),
                                    ("USW00003970", "KTKI", "MCKINNEY MUNI AP", 33.177, -96.590)):
        st = ghcnh.Station(sid, name, la, lo, 196.0, "TX", icao, geo.distance_mi(*PLANO, la, lo),
                           geo.bearing_deg(*PLANO, la, lo))
        obs = []
        for i in range(24 * (days + 1)):
            t = datetime.combine(start, datetime.min.time(), timezone.utc) + timedelta(hours=i, minutes=53)
            tok = (wx or {}).get((icao, i), [])
            vals = {"temperature": temp + (i % 24) / 3, "precipitation": rain_mm,
                    "wind_gust": gust_ms if (gust_ms and icao == "KTKI" and i % 24 == 20) else None}
            obs.append(ghcnh.Obs(t, "FM15", vals, {}, {}, [], tok, "METAR K 000000Z", None))
        out.append(ghcnh.StationDay(st, obs, edge=obs))
    return out


def test_us_weather_any_day():
    tz = "America/Chicago"
    calm = us_check.us_result(None, *PLANO, tz, date(2026, 12, 1), "x", today=date(2026, 12, 11),
                           sds=us_sds(date(2026, 11, 30)))
    assert calm.level == "calm" and calm.title == "Nothing remarkable near this address that day."
    assert calm.text == ""
    tiles = dict((k, (v, s)) for k, v, s in calm.tiles)
    assert tiles["Temperatures"] == ("50 / 64 °F", "at the nearest station")
    assert tiles["Strongest gust"] == ("20–30 mph", "exact value and time in the report")
    assert tiles["Storm reports"] == ("—", "not checked for this date")          # no storms.db: say so, not "none"
    assert [v for _, v, _, _ in calm.days] == ["20–30 mph · 0 in"] * 3
    assert [n for n, _, _ in calm.rows] == ["Dallas Addison Ap", "Mckinney Muni Ap"] and calm.more_rows == 0
    assert [x for _, _, x in calm.rows] == ["00 °F · 0.00 in", "00 mph · 0:00 PM"]   # no gust hinted where none was
    wind = us_check.us_result(None, *PLANO, tz, date(2026, 12, 1), "x", sds=us_sds(date(2026, 11, 30), gust_ms=27))
    assert wind.level == "storm" and wind.title == "Yes: a gust above 58 mph was measured near this address that day." and "Mckinney" not in wind.text
    rain = us_check.us_result(None, *PLANO, tz, date(2026, 12, 1), "x", sds=us_sds(date(2026, 11, 30), rain_mm=2.0))
    assert rain.title == "Heavy rain fell near this address that day." and "1.89 in" not in rain.text
    ts = us_check.us_result(None, *PLANO, tz, date(2026, 12, 1), "x",
                         sds=us_sds(date(2026, 11, 30), wx={("KADS", 24 + 20): ["+TSRA"]}))
    assert ts.title.startswith("A thunderstorm") and dict((k, v) for k, v, _ in ts.tiles)["Observed"] == "Thunderstorm"
    cold = us_check.us_result(None, *PLANO, tz, date(2026, 12, 1), "x", sds=us_sds(date(2026, 11, 30), temp=-6))
    assert cold.title == "It froze near this address that day."
    assert us_check.us_result(None, *PLANO, tz, date(2019, 5, 1), "x").title == "The free check starts in 2020."
    assert "No weather station" in us_check.us_result(None, *PLANO, tz, date(2026, 12, 1), "x", sds=[]).title


@pytest.fixture
def us_client(tmp_path, monkeypatch):
    monkeypatch.setattr(checkdata_us, "ready", lambda *a: True)
    monkeypatch.setattr(checkdata_us, "stations", lambda lat, lon, tz, day: us_sds(day - timedelta(days=2), days=4))
    return make_client(tmp_path)


def test_us_check(us_client, monkeypatch):
    client = us_client
    monkeypatch.setattr(us_web, "find", lambda q: pytest.fail("the point was given"))
    r = client.get("/check", params={"address": "1 Main St, Plano, TX", "date": "2026-10-21", "lat": PLANO[0],
                                     "lon": PLANO[1]})
    assert r.status_code == 200 and r.headers["x-robots-tag"] == "noindex, nofollow"
    assert "Yes: a severe storm was reported near this address that day." in r.text and "preliminary" in r.text
    for figure in ("2.00 in", "That day near the address:"):        # in the report only
        assert figure not in r.text, figure
    assert "report</b>" in r.text and "mi from the address" in r.text       # the nearest reports: kind and distance only
    assert 'href="/order?address=1+Main+St%2C+Plano%2C+TX&amp;loss_date=2026-10-21&amp;lat=33.070000' in r.text
    calm = client.get("/check", params={"address": "x", "date": "2025-01-05", "lat": PLANO[0], "lon": PLANO[1]})
    assert "Nothing remarkable near this address that day." in calm.text
    assert "No hail, wind or tornado reports within 10 miles." in calm.text
    old = client.get("/check", params={"address": "x", "date": "2018-01-05", "lat": PLANO[0], "lon": PLANO[1]})
    assert "The free check starts in 2020." in old.text


def test_us_check_loads_on_demand(us_client, monkeypatch):
    monkeypatch.setattr(checkdata_us, "ready", lambda *a: False)
    q = {"address": "x", "date": "2026-10-21", "lat": PLANO[0], "lon": PLANO[1]}
    r = us_client.get("/check", params=q)
    assert "data-load=" in r.text and "/check/result?" in r.text and "severe storm" not in r.text
    part = us_client.get("/check/result", params=q)
    assert "a severe storm was reported" in part.text and "<html" not in part.text
    assert part.headers["x-robots-tag"] == "noindex, nofollow"


def test_us_hooks(tmp_path):
    client = make_client(tmp_path)
    home = client.get("/").text
    assert 'class="qc qc-hero" method="get" action="/check"' in home
    assert "Get a report — " not in home and 'class="qc-direct" href="/order"' in home
    guide = client.get("/guides/date-of-loss-weather").text
    assert 'action="/check"' in guide
    assert 'href="/check">enter your address and date</a>' in client.get("/guides/noaa-weather-data-for-insurance-claim").text
    assert 'action="/check"' in client.get("/storm-reports").text
    pipes = client.get("/reports/frozen-pipes").text
    assert pipes.count('action="/check"') == 2 and '<input type="hidden" name="type" value="frozen-pipes">' in pipes
    assert 'class="qc-direct" href="/order?type=frozen-pipes"' in pipes


def test_figures_are_ranges_that_agree_with_the_thresholds():
    assert check.band(87.3) == "80–90" and check.band(99.9999999) == "100–110" and check.band(9) == "0–10"
    assert check.amount(24.6, check.MM_EDGES) == "20–30" and check.amount(30, check.MM_EDGES) == "30–50"
    assert check.amount(1.5, check.INCH_EDGES) == "1.5–2" and check.amount(400, check.MM_EDGES) == "300+"


def test_result_previews_the_report_and_keeps_a_bar_for_phones():
    r = check.Result("storm", "t", "x", tiles=[("Gust", "60–70 mph", "in the report")],
                     rows=[("Washington National", "3.1 mi", "00 mph · 0:00 PM")], more_rows=2,
                     scale=check.Scale("Against the threshold", 61.4, "mph", [(58, "severe")]))
    p = replace(us_check.US_PAGE, scope="Thursday, December 10, 2026 · the nearest weather stations")
    html = check.result_page(None, r, p, "/order?x=1", "", label="1 Main St, Springfield")
    doc = html[html.index('class="vr-doc"'):html.index("</article>")]
    assert "1 Main St, Springfield" in doc and "Thursday, December 10, 2026" in doc and "The nearest weather stations" in doc
    assert "+ 2 more in the full report" in doc and doc.count("vr-blur") == 1        # the row's reading and time
    assert "60–70 mph" in doc and "Washington National" in doc and "61" not in html     # the exact gust is nowhere
    assert html.count("data-check-order") == 2 and 'data-where="bar"' in html and '<div class="vr-sticky" hidden>' in html
    assert html.index('class="vr-buy') < html.index('class="vr-sticky"')        # check_result reads the first button


def test_claim_card_only_under_a_yes(fr_client, us_client):
    """A yes verdict gets a card on what it means for a claim: which cover usually pays, three steps, the report
    button. It never promises a payout, and the French deadline shows only for recent dates."""
    r = fr_client.get("/fr/verifier", params={"address": "x", "date": "2023-11-02"}).text
    card = r[r.index('class="vr-claim"'):r.index("</section>", r.index('class="vr-claim"'))]
    assert "Des dégâts chez vous ce jour-là" in card and "garantie tempête" in card and card.count("<li>") == 3
    assert 'data-where="claim"' in card and "votre assureur qui en juge" in card
    assert "5 jours ouvrés" not in card                      # 2023: the declaration deadline is long past
    assert r.index('class="vr-verdict') < r.index('class="vr-claim"') < r.index('class="vr-buy')
    for promise in ("droit à", "indemnisation", "entitled"):
        assert promise not in card
    calm = fr_client.get("/fr/verifier", params={"address": "x", "date": "2023-06-10"}).text
    assert 'class="vr-claim"' not in calm
    us = us_client.get("/check", params={"address": "x", "date": "2026-10-21", "lat": PLANO[0], "lon": PLANO[1]}).text
    assert 'class="vr-claim"' in us and "deadlines vary by state and policy" in us and "the coverage." in us
    us_calm = us_client.get("/check", params={"address": "x", "date": "2025-01-05", "lat": PLANO[0], "lon": PLANO[1]})
    assert 'class="vr-claim"' not in us_calm.text


def test_fr_claim_deadline_for_recent_dates(tmp_path):
    day = date(2023, 11, 2)
    r = fr_check.result(fr_db(tmp_path), *BREST, day, "x", "29", sds=sds_for(STORM), today=day + timedelta(days=3))
    assert r.level == "storm" and "au moins 5 jours ouvrés" in r.claim
    r = fr_check.result(fr_db(tmp_path), *BREST, day, "x", "29", sds=sds_for(STORM), today=day + timedelta(days=60))
    assert r.claim and "jours ouvrés" not in r.claim


def test_storm_day_box_asks_about_damage():
    fr = fr_check.box("fr", "9,99 €", date(2023, 11, 2), kind="tempete", sticky=True)
    assert "Des dégâts chez vous le 2 novembre 2023" in fr and "garantie tempête" in fr and "Des dégâts le 2 nov." in fr
    assert "garantie grêle" in fr_check.box("fr", "9,99 €", date(2023, 11, 2), kind="grele")
    us = us_check.us_box("$9.99", date(2026, 10, 21), sticky=True)
    assert "Damage at your home on October 21?" in us and "Damage on Oct 21?" in us
