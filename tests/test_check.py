"""The free check (wxreport/check.py, wxreport/fr/check.py): the answer, what it keeps for the report, the hooks."""
from dataclasses import replace
from datetime import date

import pytest
import requests
from fastapi.testclient import TestClient

from test_storms import PLANO, make_client
from wxreport import check, config, web
from wxreport.fr import check as fr_check, geocode, wind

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


def test_fr_storm_day(tmp_path):
    r = fr_check.result(fr_db(tmp_path), *BREST, date(2023, 11, 2), "10 rue de Siam, Brest", "29",
                        today=date(2026, 12, 1))
    assert r.level == "storm" and "171 km/h" in r.text and "Lanveoc" in r.text and "Ciarán" in r.text
    assert "2 sur 3" in r.text or "2 station" in r.text
    tiles = dict((k, (v, s)) for k, v, s in r.tiles)
    assert tiles["Plus forte rafale"][0] == "171 km/h"          # the summit station (210) does not count
    assert tiles["Vigilance"][0] == "Rouge" and tiles["Orage, grêle"][0] == "Orage"
    assert [(lbl, v) for lbl, v, _, _ in r.days] == [("mer. 1 nov.", "74 km/h"), ("jeu. 2 nov.", "171 km/h"),
                                                       ("ven. 3 nov.", "68 km/h")]
    assert r.first_row[0] == "171 km/h" and r.more_rows == 1          # Landivisiau is 29 km away


def test_fr_calm_and_uncovered(tmp_path):
    db = fr_db(tmp_path)
    calm = fr_check.result(db, *BREST, date(2023, 6, 10), "x", "29", lang="en", today=date(2026, 12, 1))
    assert calm.level == "calm" and "52 km/h" in calm.text and "water damage" in calm.text
    assert dict((k, s) for k, _, s in calm.tiles)["Warning"] == "in the report"   # that day's bulletins never read
    old = fr_check.result(db, *BREST, date(2019, 5, 1), "x", today=date(2026, 12, 1))
    assert old.level == "none" and "commence en 2020" in old.title
    empty = fr_check.result(db, *BREST, date(2023, 5, 1), "x", today=date(2026, 12, 1))   # no reading that day
    assert empty.level == "none" and "Aucune station" in empty.title
    # After the last day loaded (the database is refreshed daily): say so, and up to when it goes.
    later = fr_check.result(db, *BREST, date(2026, 12, 1), "x", lang="en", today=date(2026, 12, 11))
    assert later.title == "This date isn't in the free check yet." and "3 November 2023" in later.text


@pytest.fixture
def fr_client(tmp_path, monkeypatch):
    cfg = replace(config.load(), base_url="https://reports.test", data_dir=tmp_path, fake_payments=True)
    monkeypatch.setattr(requests, "get", lambda *a, **k: pytest.fail("no network in tests"))
    monkeypatch.setattr(geocode, "find", lambda q: {"label": "10 Rue de Siam 29200 Brest", "lat": BREST[0],
                                                    "lon": BREST[1], "source": "ban", "dep": "29"})
    app = web.create_app(cfg, wind_db=fr_db(tmp_path))
    yield TestClient(app)
    app.state.fulfiller.pool.shutdown(wait=True)


def test_fr_check_page(fr_client):
    r = fr_client.get("/fr/verifier", params={"address": "10 rue de siam brest", "date": "2023-11-02"})
    assert r.status_code == 200 and r.headers["x-robots-tag"] == "noindex, nofollow"
    assert "Une tempête a été mesurée près de chez vous ce jour-là." in r.text
    # The report button opens the order form already filled in.
    assert ('href="/fr/commande?address=10+Rue+de+Siam+29200+Brest&amp;loss_date=2023-11-02&amp;lat=48.390400&amp;'
            'lon=-4.486100&amp;type=tempete&amp;from=check"') in r.text
    # Nothing the report sells is in the page: no gust times, no other station's figures.
    assert "03h26" not in r.text and "156 km/h" not in r.text and "Brest-Guipavas" not in r.text
    en = fr_client.get("/fr/en/check", params={"address": "x", "date": "2023-11-02"})
    assert "A storm was measured near your address that day." in en.text and 'href="/fr/en/order?' in en.text
    empty = fr_client.get("/fr/verifier")
    assert empty.status_code == 200 and 'action="/fr/verifier"' in empty.text
    future = fr_client.get("/fr/verifier", params={"address": "x", "date": "2999-01-01"})
    assert 'class="err"' in future.text


def test_fr_hooks(fr_client):
    home = fr_client.get("/fr").text
    assert 'class="qc qc-hero" method="get" action="/fr/verifier"' in home
    assert "Obtenir mon relevé</a>" not in home.split("</section>")[0]       # the hero has one main action
    assert 'class="qc-direct" href="/fr/commande"' in home
    assert 'action="/fr/verifier"' in fr_client.get("/fr/releves/tempete").text
    assert 'action="/fr/verifier"' not in fr_client.get("/fr/releves/gel-canalisations").text   # the check can't answer
    assert 'action="/fr/en/check"' in fr_client.get("/fr/en").text


def test_us_check(tmp_path, monkeypatch):
    client = make_client(tmp_path)
    monkeypatch.setattr(web, "find", lambda q: pytest.fail("the point was given"))
    r = client.get("/check", params={"address": "1 Main St, Plano, TX", "date": "2026-10-21", "lat": PLANO[0],
                                     "lon": PLANO[1]})
    assert r.status_code == 200 and r.headers["x-robots-tag"] == "noindex, nofollow"
    assert "A severe storm was reported near this address that day." in r.text and "2.00 in" in r.text
    assert "preliminary" in r.text
    assert 'href="/order?address=1+Main+St%2C+Plano%2C+TX&amp;loss_date=2026-10-21&amp;lat=33.070000' in r.text
    calm = client.get("/check", params={"address": "x", "date": "2025-01-05", "lat": PLANO[0], "lon": PLANO[1]})
    assert "No hail, wind or tornado reports within 10 miles that day." in calm.text
    old = client.get("/check", params={"address": "x", "date": "2018-01-05", "lat": PLANO[0], "lon": PLANO[1]})
    assert "doesn&#x27;t cover this date" in old.text


def test_us_hooks(tmp_path):
    client = make_client(tmp_path)
    home = client.get("/").text
    assert 'class="qc qc-hero" method="get" action="/check"' in home
    assert "Get a report — " not in home and 'class="qc-direct" href="/order"' in home
    guide = client.get("/guides/date-of-loss-weather").text
    assert 'action="/check"' in guide
    assert 'href="/check">enter your address and date</a>' in client.get("/guides/noaa-weather-data-for-insurance-claim").text
    assert 'action="/check"' in client.get("/storm-reports").text


def test_form_never_holds_paid_rows():
    r = check.Result("storm", "t", "x", first_row=("2.00 in hail", "1.0 mi N of the address", "NWS"), more_rows=3)
    html = check.result_page("1 Main St", r, check.US_PAGE, "/order", "")
    assert html.count('class="k-grey vr-blur"') == 3 and "Station name" in html     # placeholders, not data
