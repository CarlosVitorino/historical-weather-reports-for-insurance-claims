"""The French storm pages: what is happening now (storm, warning, bulletin, advice, our check), every commune, one line a storm."""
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
    card = live.now_card(w, None, NOON, "Seine-Maritime", "14,99 €")
    assert "Vigilance orange vent violent" in card and "jusqu&#x27;à 6 h demain" in card and "bulletin du 1er janvier à 11 h 30" in card
    calm = live.now_card(live.warnings_now(db, "75", NOON), None, NOON, "Paris", "14,99 €")
    assert "Aucune vigilance au bulletin de 11 h 30" in calm and 'href="https://vigilance.meteofrance.fr/fr"' in calm
    assert live.warnings_now(db, "76", NOON + timedelta(hours=18, minutes=30))["items"] == []
    early = live.now_card(live.warnings_now(db, "76", NOON - timedelta(hours=4)), None, NOON - timedelta(hours=4), "X", "14,99 €")
    assert "Aujourd’hui" in early and "En ce moment" not in early        # later today: each line says its own day
    assert live.warnings_now(db, "76", NOON + timedelta(hours=40)) is None                  # too old to be "now"


def texts():
    def sub(title, *text):
        return {"bold_text": title, "text": list(text)}
    return {"product": {"text_bloc_items": [{"bloc_id": "BULLETIN_DEPARTEMENTAL", "domain_id": "76", "bloc_items": [
        {"id": "DEP_SUIVI", "text_items": [{"hazard_code": "1", "term_items": [{"subdivision_text": [
            sub("Observations notables :", "L'événement n'a pas encore débuté."),
            sub("Évolution prévue :", "Le vent moyen atteint 130 km/h en mer.",
                "Les rafales atteignent 90 à 110 km/h dans les terres, jusqu'à 120 km/h sur le littoral.")]}]}]}]}]}}


def test_the_bulletin_says_what_is_expected(db):
    t = live.read_texts(texts())
    assert set(t["76"]["1"]) == {"next"}                                # "not started yet" is not an observation
    assert live.expected(t["76"]["1"]["next"], "1") == "120 km/h"       # gusts only, not the mean wind
    assert live.expected("Des cumuls de 70 à 100 mm.", "2") == "100 mm" and live.expected("Rafales fortes.", "1") == ""
    db.set_meta("vig_now", json.dumps(live.read_bulletin(doc()) | {"texts": t}))
    card = live.now_card(live.warnings_now(db, "76", NOON), None, NOON, "Seine-Maritime", "14,99 €")
    assert "Rafales attendues" in card and "jusqu&#x27;à 120 km/h" in card and "90 à 110 km/h" in card
    assert "Que faire maintenant" in card and "/fr/verifier?date=2027-01-01" in card and "14,99 €" in card


def test_a_passing_storm_waits_then_gives_its_gust(db, monkeypatch):
    monkeypatch.setattr(wind, "NAMED", wind.NAMED | {"eric": ("Eric", date(2026, 12, 30), date(2027, 1, 2))})
    assert live.passing(db, "76", date(2027, 1, 1), live.dep_days(db, "76")) is None    # no warning, no gust
    db.load_vigilance("2027-01-01", {"76": (3, 1)})
    s = live.passing(db, "76", date(2027, 1, 1), live.dep_days(db, "76"))
    assert s["waiting"] and "demain matin" in live.now_card(None, s, NOON, "Seine-Maritime", "14,99 €")
    db.load("76", {}, {("76481001", "2027-01-01"): (150 / 3.6, "2027-01-01T12:00:00+00:00", "1", 24)})
    db.set_meta("synced", "2027-01-02T07:00:00+00:00")
    s = live.passing(db, "76", date(2027, 1, 2), live.dep_days(db, "76"))
    card = live.now_card(None, s, NOON + timedelta(days=1), "Seine-Maritime", "14,99 €")
    assert not s["waiting"] and "150 km/h" in card and "est disponible" in card and 'value="2027-01-01"' in card


def test_each_line_says_its_own_day(db):
    """Founder, 2027-01-01: "right now" stood above a warning for tomorrow and gusts measured today."""
    def item(pid, colour, begin, hours):
        return {"pid": pid, "colour": colour, "begin": begin, "end": begin + timedelta(hours=hours), "on": begin <= NOON}
    def card(items, storm):
        return live.now_card({"issued": NOON, "texts": {}, "items": items}, storm, NOON, "X", "€14.99", "en")
    eric = {"name": "Eric", "day": date(2027, 1, 1), "waiting": True, "colour": 3}
    tomorrow = item("3", 2, NOON + timedelta(hours=18), 12)
    c = card([tomorrow], eric)                                                         # passed, something else coming
    assert "Right now" not in c and "Today, 1 January<" in c and "The orange wind warning is over" in c
    assert "Gusts measured today" in c and "out tomorrow morning" in c and "today&#x27;s measurements" in c
    assert c.index("Storm Eric") < c.index("Coming up") < c.index("Yellow: thunderstorms")
    c = card([item("1", 3, NOON - timedelta(hours=1), 5), tomorrow], eric)             # still blowing
    assert c.index("Right now") < c.index("Storm Eric") < c.index("Orange: violent wind") < c.index("Coming up")
    c = card([item("2", 4, NOON - timedelta(hours=1), 5)], eric)                       # a red warning comes first
    assert "Red warning: rain and flooding" in c and "Storm Eric" not in c
    c = card([item("3", 2, NOON - timedelta(hours=1), 5)], {"name": "Eric", "day": date(2026, 12, 31), "waiting": False, "kmh": 118.0})
    assert c.index("Yesterday, 31 December 2026") < c.index("118 km/h") < c.index("Right now") < c.index("Yellow: thunderstorms")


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
    assert r.status_code == 200 and 'content="noindex' in r.text and "Les tempêtes depuis 2020" in r.text
    assert "/etretat<" not in client.get("/sitemap.xml").text
    assert client.get("/fr/tempetes/seine-maritime/atlantis").status_code == 404
    r = client.get("/fr/tempetes/cantal/aurillac")              # no station loaded there: still a page
    assert r.status_code == 200 and "Aucune rafale de 100 km/h" in r.text
    assert client.get("/fr/tempetes/cantal").status_code == 200 and client.get("/fr/tempetes/nowhere").status_code == 404
    r = client.get("/fr/tempetes/seine-maritime")
    days = r.text[r.text.index('class="st-days"'):r.text.index('st-gap"')]
    assert days.count("<li>") == 4 and ">140<" in days           # one line a day, with the département's own highest gust
    assert "Station de Fecamp" in days                           # a storm that reached none of the larger towns
    assert r.text.index("st-now") < r.text.index("st-days") < r.text.index("data-town-search")     # now, storms, another place
    assert "All the storms" in client.get("/fr/en/storms/seine-maritime").text


def test_french_of():
    for name, out in (("Le Havre", "du Havre"), ("Les Mureaux", "des Mureaux"), ("La Rochelle", "de La Rochelle"),
                      ("Évry", "d'Évry"), ("Brest", "de Brest"), ("Yvetot", "d'Yvetot"), ("Hyères", "d'Hyères")):
        assert live.of_town(name) == out
