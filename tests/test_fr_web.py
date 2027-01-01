"""The French site: /fr pages, hreflang, sitemap, storm pages and the order path with fake payments."""
import gzip
import json
from datetime import date
import re
from dataclasses import replace

import pytest
import requests
from fastapi.testclient import TestClient

from test_fr_report import ADDRESS, DAY, hourly_csv, make_snapshot, no_map_tiles  # noqa: F401 (autouse)
from wxreport import config, web
from wxreport.markets.fr import geocode, report as fr_report, storms, wind

LOC = geocode.Location(ADDRESS, "10 Rue de Siam 29200 Brest", 48.3904, -4.4861, "29019", "Brest", "29200", "29",
                       "ban", "Europe/Paris")


@pytest.fixture
def env(tmp_path, monkeypatch):
    cfg = replace(config.load(), base_url="https://reports.test", data_dir=tmp_path, creem_api_key="",
                  resend_api_key="", admin_password="pw", fake_payments=True)
    monkeypatch.setattr(requests, "post", lambda *a, **k: pytest.fail("no network in tests"))
    monkeypatch.setattr(geocode, "locate", lambda snap, address, lat=None, lon=None, **kw: LOC)
    req = {"address": ADDRESS, "date": DAY, "lat": None, "lon": None, "report_type": "fr-tempete", "event_time": None}
    make_snapshot(tmp_path / "fixture", req)
    real = fr_report.gather
    monkeypatch.setattr(fr_report, "gather", lambda *a, **k: real(ADDRESS, DAY, root=tmp_path / "fixture",
                                                                   offline=True))
    db = wind.WindDB(tmp_path / "fr_wind.db")
    app = web.create_app(cfg, wind_db=db)
    yield app, TestClient(app), db
    app.state.fulfiller.pool.shutdown(wait=True)


def test_home_is_french_with_hreflang(env):
    _, client, _ = env
    r = client.get("/fr")
    assert r.status_code == 200 and '<html lang="fr"' in r.text
    assert 'hreflang="fr-FR" href="https://reports.test/fr"' in r.text
    for claim in ("Grêle, orage", "Gel, canalisations", "Accident de la route", "Dégât des eaux"):
        assert claim in r.text, claim
    for slug in ("tempete", "grele-orage", "pluie-inondation", "gel-canalisations", "accident-route"):
        assert f'href="/fr/releves/{slug}"' in r.text, slug        # one card per claim type, to its page
        page = client.get(f"/fr/releves/{slug}")
        assert page.status_code == 200 and "/fr/commande?type=" in page.text and 'href="/fr"' in page.text
    assert 'href="/fr/commande?type=autre"' in r.text
    assert 'class="ndrop nregion"' in r.text and 'href="/" hreflang="en"' in r.text      # the region picker
    assert "Quelle était la force du vent" in r.text and "<svg" in r.text      # the sample's own mini-charts
    assert '/static/fr/exemple-p1.webp?v=' in r.text and "Win Henderson" in r.text   # gallery; photos credited
    assert 'hreflang="en-US" href="https://reports.test/"' in r.text
    assert '"priceCurrency": "EUR"' in r.text or '"priceCurrency":"EUR"' in r.text
    assert 'id="hero-map" data-src="/static/fr/site-map.json?v=' in r.text and "Brest-Guipavas" in r.text
    assert '/static/hero.js?v=' in r.text          # fingerprinted: a deploy never leaves a stale script cached
    assert client.get("/static/fr/site-map.json").json()["unit"] == "km"
    us = client.get("/")
    assert 'hreflang="fr-FR"' in us.text and 'href="/fr"' in us.text


def test_content_and_legal_pages(env):
    _, client, _ = env
    for path in ("/fr/guides", "/fr/methodologie", "/fr/guides/tempete-100-km-h-assurance", "/fr/cgv",
                 "/fr/guides/grele-assurance-preuve", "/fr/guides/gel-canalisations-assurance",
                 "/fr/guides/pluie-degat-des-eaux-inondation", "/fr/guides/vigilance-orange-rouge-assurance",
                 "/fr/guides/fuite-toiture-forte-pluie-assurance",
                 "/fr/guides/accident-verglas-brouillard-meteo",
                 "/fr/confidentialite", "/fr/mentions-legales", "/fr/commande"):
        r = client.get(path)
        assert r.status_code == 200, path
        assert '<html lang="fr"' in r.text
    assert "L221-28" in client.get("/fr/cgv").text


def test_sitemap_lists_french_pages_with_alternates(env):
    _, client, _ = env
    xml = client.get("/sitemap.xml").text
    assert "xmlns:xhtml" in xml
    assert "<loc>https://reports.test/fr</loc>" in xml
    assert "https://reports.test/fr/guides/tempete-100-km-h-assurance" in xml
    assert 'hreflang="fr-FR" href="https://reports.test/fr"' in xml
    assert "/fr/commande/" not in xml


def test_storm_pages_need_data(env, tmp_path, monkeypatch):
    _, client, db = env
    r = client.get("/fr/tempetes")     # linked from the menu, so a short "loading" page, not indexed, instead of a 404
    assert r.status_code == 200 and "pas encore été chargées" in r.text and 'content="noindex' in r.text
    monkeypatch.setenv("FR_WIND_SYNC", "1")         # the server syncs: the first load is under way
    assert "en cours de chargement" in client.get("/fr/tempetes").text
    monkeypatch.delenv("FR_WIND_SYNC")
    assert client.get("/fr/rafales/finistere", follow_redirects=False).headers["location"] == "/fr/tempetes"
    assert client.get("/fr/tempetes/finistere/brest").status_code == 404
    path = tmp_path / "H_29.csv.gz"
    path.write_bytes(gzip.compress(hourly_csv().encode()))
    stations, days = wind.daily_max(path, wind.HISTORY_FROM)
    assert set(stations) == {"29075001", "29019001", "29190001"}
    top = days[("29075001", "2023-11-02")]
    assert round(top[0] * 3.6) == 144
    # A national storm day needs five lowland stations at 100 km/h; the fixture has two, so add three copies.
    for i in range(3):
        stations[f"2900000{i}"] = ("TEST", 48.4, -4.4, 10.0)
        days[(f"2900000{i}", "2023-11-02")] = top
    db.load("29", stations, days)
    db.set_meta("synced", "2023-11-03T06:00:00+00:00")
    assert [d["day"] for d in db.storm_days()] == ["2023-11-02"]
    r = client.get("/fr/tempetes/2023-11-02")
    assert r.status_code == 200 and "Brest-Guipavas" in r.text and "144 km/h" in r.text
    assert client.get("/fr/tempetes/ciaran", follow_redirects=False).headers["location"] == "/fr/tempetes/2023-11-02"
    # Town pages exist only for storms from PAGES_SINCE on: none yet, but the index lists the great storms.
    r = client.get("/fr/tempetes")
    assert r.status_code == 200 and "/fr/tempetes/2023-11-02" in r.text and "/fr/tempetes/finistere/brest" not in r.text
    # A storm after the pages started creates Brest's page, with its whole history.
    monkeypatch.setattr(storms, "PAGES_SINCE", date(2023, 11, 1))
    db.set_meta("synced", "2023-11-03T07:00:00+00:00")
    r = client.get("/fr/tempetes")
    assert 'href="/fr/tempetes/finistere/brest"' in r.text and "Brest</a>" in r.text
    r = client.get("/fr/tempetes/finistere/brest")
    assert r.status_code == 200 and "Brest\u00a0: historique des tempêtes" in r.text and "144 km/h" in r.text
    assert 'id="storm-map"' in r.text and 'action="/fr/verifier"' in r.text and 'value="2023-11-02"' in r.text
    assert 'content="noindex' in r.text            # one storm day: not indexed until CITY_MIN_DAYS
    assert client.get("/fr/tempetes/finistere").status_code == 200
    assert client.get("/fr/rafales/finistere", follow_redirects=False).headers["location"] == "/fr/tempetes/finistere"
    assert client.get("/fr/tempetes/finistere/brest?jour=2020-01-01", follow_redirects=False).status_code == 303
    sm = client.get("/sitemap.xml").text
    # Ciarán is released to search engines; Brest (one storm day) and its département page are not.
    assert "/fr/tempetes/2023-11-02" in sm and "/fr/tempetes/finistere/brest" not in sm and "/fr/tempetes/finistere<" not in sm
    assert 'content="noindex' not in client.get("/fr/tempetes/2023-11-02").text
    # The same tree in English, paired with the French pages
    r = client.get("/fr/en/storms")
    assert r.status_code == 200 and '<html lang="en"' in r.text and "Storms and hail in France by town" in r.text
    assert 'href="/fr/en/storms/finistere/brest"' in r.text and 'action="/fr/en/storms"' in r.text
    assert "Storm Ciarán, 2 November 2023" in r.text and 'href="/fr/en/storms/2023-11-02"' in r.text
    r = client.get("/fr/en/storms/finistere/brest")
    assert r.status_code == 200 and "Brest: storm and hail history" in r.text and "144 km/h" in r.text
    assert 'action="/fr/en/check"' in r.text and "Highest gust" in r.text and "historique" not in r.text
    assert '<a href="/fr/tempetes/finistere/brest" hreflang="fr" lang="fr">Français</a>' in r.text
    assert 'hreflang="en-FR" href="https://reports.test/fr/en/storms/finistere/brest"' in \
        client.get("/fr/tempetes/finistere/brest").text
    r = client.get("/fr/en/storms/2023-11-02")
    assert r.status_code == 200 and "Storm Ciarán, 2 November 2023: the gusts measured" in r.text
    assert client.get("/fr/en/storms/finistere").status_code == 200
    assert client.get("/fr/en/storms/ciaran", follow_redirects=False).headers["location"] == "/fr/en/storms/2023-11-02"
    assert client.get("/fr/en/storms?state=finistere", follow_redirects=False).headers["location"] == \
        "/fr/en/storms/finistere"
    assert "/fr/en/storms/2023-11-02<" in client.get("/sitemap.xml").text


def _day(d, n=5):
    return {"day": d, "n": n, "top": 30.0}


def test_storm_pages_are_released_a_few_a_day(tmp_path, monkeypatch):
    """A first full load does not put hundreds of new pages in the sitemap at once, and the most important go first."""
    monkeypatch.setattr(storms, "DAILY_RELEASE", 3)
    db = wind.WindDB(tmp_path / "fr_wind.db")
    today = date(2026, 12, 9)
    recent = [{"day": date(2026, 11, 1)}, {"day": date(2025, 2, 1)}, {"day": date(2024, 3, 1)}]
    old = [{"day": date(2026, 11, 1)}, {"day": date(2021, 2, 1)}, {"day": date(2020, 3, 20)}]
    warned = recent + [{"day": date(2023, 5, 3), "vigilance": 3}, {"day": date(2023, 6, 3), "vigilance": 4}]
    towns = sorted(storms.COMMUNES.values(), key=lambda c: -c.population)[:4]
    national = [_day("2023-11-02", 40), _day("2026-01-08", 12),          # Ciarán, Goretti (most searched)
                _day("2026-12-05", 6),                                    # last week
                _day("2023-05-03", 30), _day("2023-06-03", 8),            # orange, red vigilance
                _day("2026-06-01", 9), _day("2026-03-01", 20),            # this year, unnamed
                _day("2022-06-01", 50)]                                   # old, unnamed, no vigilance
    data = {"towns": [(towns[0], warned), (towns[1], recent), (towns[2], old), (towns[3], recent)],
            "national": national}
    wanted = storms.candidates(data, today)
    assert wanted == ["/fr/tempetes/2026-12-05", "/fr/tempetes/2026-01-08", "/fr/tempetes/2023-11-02",
                      "/fr/tempetes/2023-06-03", "/fr/tempetes/2023-05-03", towns[0].path, towns[1].path,
                      towns[3].path, "/fr/tempetes/2026-03-01", "/fr/tempetes/2026-06-01"]
    assert towns[2].path not in wanted and "/fr/tempetes/2022-06-01" not in wanted
    first = storms.release(db, data, today)
    assert first == set(wanted[:3]) and storms.release(db, data, today) == first      # same day: no more
    assert storms.release(db, data, date(2026, 12, 10)) == set(wanted[:6])          # next day: 3 more, in order
    # Last week's storm, a week later, is still a date of this year: lower in the order, but still indexed.
    assert "/fr/tempetes/2026-12-05" in storms.release(db, data, date(2026, 12, 13))
    # A page that stops being a candidate is not indexed and is forgotten.
    gone = {**data, "national": [d for d in national if d["day"] != "2026-01-08"]}
    assert "/fr/tempetes/2026-01-08" not in storms.release(db, gone, date(2026, 12, 14))
    assert "/fr/tempetes/2026-01-08" not in json.loads(db.get_meta("released"))


def test_dates_released_under_the_first_rules_queue_again(tmp_path, monkeypatch):
    """Date pages released before the first rules (and noindex since) come back a few a day, not all at once."""
    monkeypatch.setattr(storms, "DAILY_RELEASE", 2)
    db = wind.WindDB(tmp_path / "fr_wind.db")
    today = date(2026, 12, 18)
    national = [_day("2023-11-02", 40), _day("2026-11-22", 12), _day("2026-11-19", 9), _day("2026-10-23", 7)]
    data = {"towns": [], "national": national}
    db.set_meta("released", json.dumps({"/fr/tempetes/2023-11-02": "2026-12-01", "/fr/tempetes/2026-11-22": "2026-12-01",
                                        "/fr/tempetes/2026-11-19": "2026-12-01", "/fr/tempetes/2026-10-23": "2026-12-01"}))
    assert storms.release(db, data, today) == {"/fr/tempetes/2023-11-02", "/fr/tempetes/2026-11-22",
                                               "/fr/tempetes/2026-11-19"}              # Ciarán stays; 2 new a day
    assert storms.release(db, data, date(2026, 12, 19)) == {d for d in (f"/fr/tempetes/{x['day']}" for x in national)}


def test_named_storms_do_not_overlap():
    days = sorted((a, b, k) for k, (_, a, b) in wind.NAMED.items())
    assert all(b1 < a2 for (_, b1, _), (a2, _, _) in zip(days, days[1:]))
    assert wind.named_for("2023-11-02") == ("ciaran", "Ciarán")
    assert wind.named_for("2023-11-04") == ("domingos", "Domingos")       # named on Ciarán's last day: starts after
    assert wind.named_for("2026-01-08") == ("goretti", "Goretti") and wind.named_for("2026-07-01") is None


def test_daily_flags_hail_and_thunder(tmp_path):
    path = tmp_path / "Q_29_autres.csv.gz"
    path.write_bytes(gzip.compress(("NUM_POSTE;NOM_USUEL;LAT;LON;ALTI;AAAAMMJJ;ORAG;QORAG;GRELE;QGRELE\n"
                                    "29075001;BREST-GUIPAVAS;48.444;-4.412;94;20230613;1;9;1;9\n"
                                    "29075001;BREST-GUIPAVAS;48.444;-4.412;94;20230614;0;9;0;9\n"
                                    "29075001;BREST-GUIPAVAS;48.444;-4.412;94;20190613;1;9;1;9\n").encode()))
    stations, flags = wind.daily_flags(path, wind.HISTORY_FROM)
    assert flags == {("29075001", "2023-06-13"): (1, 1)} and "29075001" in stations


def test_order_needs_consent_then_delivers(env):
    app, client, _ = env
    assert '<option value="grele" selected>' in client.get("/fr/commande?type=grele").text
    r = client.post("/fr/commande", data={"address": ADDRESS, "loss_date": DAY, "email": "client@example.com",
                                          "type": "grele"}, follow_redirects=False)
    assert r.status_code == 303
    oid, token = re.match(r"/fr/commande/(ord_\w+)/([\w-]+)", r.headers["location"]).groups()
    assert app.state.store.get(oid)["report_type"] == "fr-grele"
    r = client.get(f"/fr/commande/{oid}/{token}")
    assert "10 Rue de Siam 29200 Brest" in r.text and "Commander et payer 9,99" in r.text and 'name="consent"' in r.text
    assert "en premier : Grêle, orage" in r.text and "type=grele" in r.text
    r = client.post(f"/fr/commande/{oid}/{token}/paiement", follow_redirects=False)
    assert r.status_code == 200 and "cochez la case" in r.text
    assert app.state.store.get(oid)["status"] == "draft"
    r = client.post(f"/fr/commande/{oid}/{token}/paiement", data={"consent": "1"}, follow_redirects=False)
    assert r.headers["location"] == f"/fr/commandes/{oid}/{token}"
    app.state.fulfiller.pool.shutdown(wait=True)
    o = app.state.store.get(oid)
    assert o["status"] == "ready" and o["currency"] == "EUR" and o["report_id"].startswith("WEF-2023-11-02-")
    assert "Votre relevé est prêt" in client.get(f"/fr/commandes/{oid}/{token}").text
    pdf = client.get(f"/orders/{oid}/{token}/report.pdf")
    assert pdf.status_code == 200 and pdf.content[:4] == b"%PDF"
    # The US pages send French orders back to their French pages, and the reverse.
    assert client.get(f"/order/{oid}/{token}", follow_redirects=False).headers["location"].startswith("/fr/")
    assert client.get(f"/orders/{oid}/{token}", follow_redirects=False).headers["location"] == \
        f"/fr/commandes/{oid}/{token}"
    us = app.state.store.create_order(market="us", email="a@b.co", address="1 Main St", loss_date=DAY)
    assert client.get(f"/fr/commandes/{us['id']}/{us['token']}", follow_redirects=False).headers["location"] == \
        f"/orders/{us['id']}/{us['token']}"


def test_order_form_errors_are_french(env):
    _, client, _ = env
    r = client.post("/fr/commande", data={"address": ADDRESS, "loss_date": DAY, "email": "nope"})
    assert "adresse e-mail valide" in r.text
    r = client.post("/fr/commande", data={"address": ADDRESS, "loss_date": "1990-01-01", "email": "a@b.fr"})
    assert "à partir de 2000" in r.text


def test_legal_pages_best_effort_checks(env):
    app, client, _ = env
    cgv = client.get("/fr/cgv").text
    assert "L224-25-12" in cgv and "L221-28" in cgv
    assert "plateforme européenne" not in cgv          # the EU ODR platform closed in July 2025
    assert "Nous ne participons pas" in cgv            # no mediator configured: say so plainly
    mentions = client.get("/fr/mentions-legales").text
    # nothing configured: the fields are left out, never shown as [placeholders]
    assert "Directeur de la publication" not in mentions and "Hébergement" not in mentions and "[" not in \
        mentions.split("<main")[1].split("</main>")[0].replace("[aria", "")
    assert "Nous exploitons" in client.get("/fr/confidentialite").text


def test_legal_settings_fill_host_and_mediator(tmp_path):
    from wxreport.markets.fr import legal
    cfg = replace(config.load(), legal_owner="Example GmbH", legal_address="Str. 1 | 10115 Berlin",
                  legal_host="Host SAS | 1 rue X, 75001 Paris | 01 00 00 00 00",
                  legal_mediator="Médiateur Exemple | https://mediateur.example")
    m = legal.mentions(cfg).body
    assert "Host SAS<br>1 rue X, 75001 Paris" in m and "Projet" not in m
    assert "Directeur de la publication : Example GmbH" in m and "Str. 1<br>10115 Berlin" in m
    c = legal.cgv(cfg).body
    assert "Médiateur Exemple" in c and "https://mediateur.example" in c


def test_french_email_confirms_the_waiver():
    from wxreport.markets.fr.emails import report_email
    msg = report_email({"loss_date": "2023-11-02", "report_id": "WEF-X", "email": "a@b.fr"}, "Brest", b"%PDF",
                       "https://x")
    assert "L221-28" in msg["html"] and "L221-28" in msg["text"]


def test_english_pages_of_the_france_edition(env):
    _, client, _ = env
    r = client.get("/fr/en")
    assert r.status_code == 200 and '<html lang="en"' in r.text
    assert "What was the weather at your home" in r.text and "€9.99" in r.text
    assert 'hreflang="en-FR" href="https://reports.test/fr/en"' in r.text
    assert 'href="/fr/en/reports/hail"' in r.text and 'href="/fr/en/order"' in r.text
    # the region picker: France current, English on, and both languages of this page
    assert '<a href="/fr" hreflang="fr" lang="fr">Français</a>' in r.text
    assert '<a href="/fr/en" hreflang="en" lang="en" class="on">English</a>' in r.text
    page = client.get("/fr/en/reports/frost-frozen-pipes")
    assert page.status_code == 200 and "Frost and frozen pipes report" in page.text
    assert '<a href="/fr/releves/gel-canalisations" hreflang="fr"' in page.text       # switches to the same page
    assert 'href="/fr/en/order?type=gel"' in page.text
    assert '<option value="gel" selected>Frost, snow, frozen pipes</option>' in client.get("/fr/en/order?type=gel").text
    assert "/fr/en/reports/storm" in client.get("/sitemap.xml").text


def test_english_order_keeps_its_language(env):
    app, client, _ = env
    r = client.post("/fr/en/order", data={"address": ADDRESS, "loss_date": DAY, "email": "nope"})
    assert "Enter a valid email address" in r.text and '<html lang="en"' in r.text
    r = client.post("/fr/en/order", data={"address": ADDRESS, "loss_date": DAY, "email": "client@example.com",
                                          "type": "tempete"}, follow_redirects=False)
    oid, token = re.match(r"/fr/commande/(ord_\w+)/([\w-]+)", r.headers["location"]).groups()
    assert app.state.store.get(oid)["lang"] == "en"
    r = client.get(f"/fr/commande/{oid}/{token}")
    assert "Order and pay €9.99" in r.text and "French Consumer Code" in r.text and "/fr/en/order?" in r.text
    # ?lang= switches the order's pages (and its email) to the other language
    assert "Commander et payer 9,99" in client.get(f"/fr/commande/{oid}/{token}?lang=fr").text
    assert app.state.store.get(oid)["lang"] == "fr"


def test_english_email_for_english_orders():
    from wxreport.markets.fr.emails import report_email
    msg = report_email({"loss_date": "2023-11-02", "report_id": "WEF-X", "email": "a@b.fr", "lang": "en"},
                       "Brest", b"%PDF", "https://x")
    assert msg["subject"].startswith("Your weather report") and "L221-28" in msg["text"] and "in French" in msg["text"]


def test_sitemap_pairs_every_france_page_with_its_english_version(env):
    _, client, _ = env
    sm = client.get("/sitemap.xml").text
    block = re.search(r"<url><loc>https://reports.test/fr/en/reports/hail</loc>.*?</url>", sm, re.S).group(0)
    assert 'hreflang="fr-FR" href="https://reports.test/fr/releves/grele-orage"' in block
    assert 'hreflang="en-FR" href="https://reports.test/fr/en/reports/hail"' in block
    block = re.search(r"<url><loc>https://reports.test/fr/en</loc>.*?</url>", sm, re.S).group(0)
    assert 'hreflang="x-default"' in block


def test_lookalike_towns_are_not_indexed():
    """Paris suburbs share Paris's stations and storm days: only the larger town is indexed."""
    c = storms.COMMUNES
    paris, = [t for t in c.values() if t.name == "Paris"]
    antony, = [t for t in c.values() if t.name == "Antony"]
    marseille, = [t for t in c.values() if t.name == "Marseille"]
    days = [{"day": date(2026, 11, d)} for d in (1, 5, 9, 20)]
    data = {"towns": [(paris, days), (antony, days[:3]), (marseille, days)], "national": []}
    same = storms.lookalikes(data["towns"])
    assert same == {antony.insee: paris}                  # 3 of 4 days in common, 12 km apart; Marseille is far
    wanted = storms.candidates(data, date(2026, 12, 9))
    assert paris.path in wanted and marseille.path in wanted and antony.path not in wanted
    other = [(paris, days), (antony, [{"day": date(2026, 10, d)} for d in (2, 3, 4)])]
    assert storms.lookalikes(other) == {}                  # different storms: both pages stand


def test_every_french_page_has_an_english_twin(env):
    """Method, guides and legal pages: an English page each, paired both ways (hreflang and the language switch)."""
    from wxreport.markets.fr import EN_PATHS
    _, client, _ = env
    sitemap = client.get("/sitemap.xml").text
    for fr, en in EN_PATHS.items():
        f, e = client.get(fr), client.get(en)
        assert f.status_code == 200 and e.status_code == 200, (fr, en)
        assert '<html lang="en"' in e.text and "Accueil" not in e.text.split("<main")[1].split("</main>")[0], en
        assert f'hreflang="en-FR" href="https://reports.test{en}"' in f.text, fr
        assert f'<a href="{fr}" hreflang="fr" lang="fr">Français</a>' in e.text, en
        assert f'<a href="{en}" hreflang="en" lang="en">English</a>' in f.text, fr
        assert f"https://reports.test{en}<" in sitemap, en
    en_home = client.get("/fr/en").text   # English pages link the English guides, method and legal pages
    assert 'href="/fr/en/method"' in en_home and 'href="/fr/en/terms"' in en_home and 'href="/fr/en/guides"' in en_home
    terms = client.get("/fr/en/terms").text
    assert "French version" in terms and 'href="/fr/cgv"' in terms and "L221-28" in terms
