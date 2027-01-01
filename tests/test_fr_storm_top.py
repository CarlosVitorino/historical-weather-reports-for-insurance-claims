"""The top of the French storm pages: the warning in force, the ranking, every commune, one line a storm, the email."""
import json
from dataclasses import replace
from datetime import date, datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from wxreport import config, web
from wxreport.markets.fr import live, notify, places, wind

NOON = datetime(2027, 1, 1, 11, 0, tzinfo=timezone.utc)


def doc(issued="2027-01-01T10:30:00Z"):
    def item(c, a, b):
        return {"begin_time": a, "end_time": b, "color_id": c}
    per = [[item(1, "2027-01-01T05:00:00Z", "2027-01-01T08:00:00Z"), item(3, "2027-01-01T08:00:00Z", "2027-01-01T23:00:00Z")],
           [item(3, "2027-01-01T23:00:00Z", "2027-01-02T05:00:00Z")]]
    return {"meta": {"product_datetime": issued}, "product": {"periods": [
        {"timelaps": {"domain_ids": [{"domain_id": "76", "phenomenon_items": [
            {"phenomenon_id": "1", "timelaps_items": x}]}]}} for x in per]}}


@pytest.fixture
def db(tmp_path):
    db = wind.WindDB(tmp_path / "fr_wind.db")
    st = {"76481001": ("CAP-DE-LA-HEVE", 49.51, 0.07, 100.0), "76259001": ("FECAMP", 49.76, 0.37, 100.0)}
    days = {("76481001", "2023-11-02"): 172, ("76481001", "2026-11-17"): 127, ("76481001", "2026-11-18"): 101,
            ("76481001", "2026-10-25"): 104, ("76259001", "2026-10-25"): 140, ("76259001", "2026-12-10"): 110}
    db.load("76", st, {k: (v / 3.6, f"{k[1]}T10:00:00+00:00", "1", 24) for k, v in days.items()})
    db.set_meta("synced", "2027-01-01T07:00:00+00:00")
    return db


@pytest.fixture
def client(tmp_path, db, monkeypatch):
    monkeypatch.setattr(notify, "today", lambda: date(2027, 1, 1))
    cfg = replace(config.load(), data_dir=tmp_path, base_url="https://reports.test", creem_api_key="", resend_api_key="",
                  admin_password="pw", fake_payments=True)
    return TestClient(web.create_app(cfg, wind_db=db))


def test_a_warning_is_shown_with_its_hours_and_only_while_it_lasts(db):
    assert live.warnings_now(db, "76", NOON) is None                    # no bulletin: nothing is said
    db.set_meta("vig_now", json.dumps(live.read_bulletin(doc())))
    w = live.warnings_now(db, "76", NOON)
    assert [(i["colour"], i["on"], i["end"].day) for i in w["items"]] == [(3, True, 2)]     # joined over midnight
    card = live.now_card(w, None, NOON, "Seine-Maritime")
    assert "Vigilance orange vent violent" in card and "jusqu&#x27;à 6 h demain" in card and "bulletin de 11 h 30" in card
    assert "Aucune vigilance" in live.now_card(live.warnings_now(db, "75", NOON), None, NOON, "Paris")
    assert live.warnings_now(db, "76", NOON + timedelta(hours=18, minutes=30))["items"] == []
    early = live.now_card(live.warnings_now(db, "76", NOON - timedelta(hours=4)), None, NOON, "X")
    assert "À venir" in early and "En ce moment" not in early
    assert live.warnings_now(db, "76", NOON + timedelta(hours=40)) is None                  # too old to be "now"


def test_ranking_counts_a_storm_once(db):
    top = live.strongest(db, dep="76")
    assert [(s["name"], round(s["kmh"])) for s in top] == [("Ciarán", 172), ("", 140), ("", 127), ("", 110)]
    town = places.at_path("seine-maritime", "le-havre")
    assert [round(s["kmh"]) for s in live.strongest(db, town)] == [172, 127, 104]


def test_a_passing_storm_waits_then_gets_its_rank(db, monkeypatch):
    monkeypatch.setattr(wind, "NAMED", wind.NAMED | {"eric": ("Eric", date(2026, 12, 30), date(2027, 1, 2))})
    assert live.passing(db, "76", date(2027, 1, 1), live.strongest(db, dep="76")) is None    # no warning, no gust
    db.load_vigilance("2027-01-01", {"76": (3, 1)})
    s = live.passing(db, "76", date(2027, 1, 1), live.strongest(db, dep="76"))
    assert s["waiting"] and "mesures demain matin" in live.ranking(live.strongest(db, dep="76"), s | {"day": notify.today()}, "X",
                                                                   "fr", lambda d: "")
    db.load("76", {}, {("76481001", "2027-01-01"): (150 / 3.6, "2027-01-01T12:00:00+00:00", "1", 24)})
    db.set_meta("synced", "2027-01-02T07:00:00+00:00")
    s = live.passing(db, "76", date(2027, 1, 2), live.strongest(db, dep="76"))
    assert not s["waiting"] and s["rank"] == 2
    assert "2e tempête la plus forte depuis 2020" in live.now_card(None, s, NOON, "Seine-Maritime")


def test_every_commune_can_be_found(client):
    def names(**q):
        return [x["label"] for x in client.get("/api/fr/communes", params=q).json()["results"]]
    assert names(q="evry", dep="91")[0] == "Évry-Courcouronnes (91)"
    assert names(q="st malo")[0] == names(q="Saint-Malo")[0] == "Saint-Malo (35)"
    assert names(q="76600") == ["Le Havre (76)"] and names(q="zzzz") == [] and names(q="") == []
    assert names(lat=49.49, lon=0.11) == ["Le Havre (76)"] and names(lat=0, lon=0) == []
    paths = [(c.dep_slug, c.slug) for _, _, c in places._all()["list"]]
    assert len(paths) == len(set(paths)) > 34_000


def test_pages_for_a_small_town_and_a_departement(client):
    r = client.get("/fr/tempetes/seine-maritime/etretat")       # no page of its own: built on request, not indexed
    assert r.status_code == 200 and 'content="noindex' in r.text and "les plus fortes tempêtes depuis 2020" in r.text
    assert "/etretat<" not in client.get("/sitemap.xml").text
    assert client.get("/fr/tempetes/seine-maritime/atlantis").status_code == 404
    r = client.get("/fr/tempetes/cantal/aurillac")              # no station loaded there: still a page
    assert r.status_code == 200 and "Aucune rafale de 100 km/h" in r.text
    assert client.get("/fr/tempetes/cantal").status_code == 200 and client.get("/fr/tempetes/nowhere").status_code == 404
    r = client.get("/fr/tempetes/seine-maritime")
    days = r.text[r.text.index('class="st-days"'):r.text.index('st-gap"')]
    assert days.count("<li>") == 4 and ">140<" in days           # one line a day, with the département's own highest gust
    assert "Station de Fecamp" in days                           # a storm that reached none of the larger towns
    assert "La mémoire des tempêtes" in r.text
    assert "All the storms" in client.get("/fr/en/storms/seine-maritime").text


def test_the_email_of_a_town_page_leads_back_to_it():
    town = places.at_path("seine-maritime", "le-havre")
    a = {"address": town.label, "lat": town.lat, "lon": town.lon, "day": "2027-01-01", "lang": "fr", "dep": "76",
         "kind": "tempete", "token": "t"}
    assert notify.target(a).startswith("/fr/tempetes/seine-maritime/le-havre?jour=2027-01-01")
    assert notify.target(a | {"address": "1 rue de Paris, Le Havre"}).startswith("/fr/verifier?")
    assert 'value="Le Havre (76)"' in notify.town_form("fr", town, date(2027, 1, 1))


def test_french_of():
    for name, out in (("Le Havre", "du Havre"), ("Les Mureaux", "des Mureaux"), ("La Rochelle", "de La Rochelle"),
                      ("Évry", "d'Évry"), ("Brest", "de Brest"), ("Yvetot", "d'Yvetot"), ("Hyères", "d'Hyères")):
        assert live.of_town(name) == out
