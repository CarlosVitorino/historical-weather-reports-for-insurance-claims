"""Belgium: the report from real RMI data (Storm Eunice in Ghent, kept in tests/fixtures/snapshots), the pages in
three languages, the free check and the order path with fake payments. No network: every source replays."""
import re
from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest
import requests
from fastapi.testclient import TestClient

from wxreport import config, web
from wxreport.markets.be import PATHS, check as be_check, emails, geocode, price_text, report as be_report
from wxreport.markets.be.fmt import Fmt
from wxreport.markets.be.pdfreport import verdict

SNAPSHOTS = Path(__file__).parent / "fixtures" / "snapshots"
ADDRESS, DAY = "Veldstraat 1, 9000 Gent", "2022-02-18"


def ctx_for(lang: str = "fr"):
    return be_report.gather(ADDRESS, DAY, root=SNAPSHOTS, offline=True, report_type_value=f"be-{lang}")


def test_report_answers_the_royal_decree_from_the_nearest_station():
    ctx = ctx_for("fr")
    p = ctx.primary
    assert p.station.name == "Melle" and round(p.station.distance_km, 1) == 10.5
    assert be_report.kmh(ctx.peak(p).gust_ms) == 112 and ctx.reached is True
    head, sub, _ = verdict(ctx, Fmt("fr"))
    assert "112 km/h à 15h50" in head and "Semmerzake" in sub
    assert "112 km/u om 15.50 u" in verdict(ctx_for("nl"), Fmt("nl"))[0]
    assert "112 km/h at 15:50" in verdict(ctx_for("en"), Fmt("en"))[0]


@pytest.mark.parametrize("lang", ["fr", "nl", "en"])
def test_report_is_deterministic_in_each_language(lang):
    a, b = ctx_for(lang), ctx_for(lang)
    assert a.report_id == b.report_id and a.report_id.startswith("WEBE-2022-02-18-")
    pdf = be_report.build_pdf(a)
    assert pdf[:4] == b"%PDF" and pdf == be_report.build_pdf(b)


def test_each_language_has_its_own_report_id():
    assert len({ctx_for(lang).report_id for lang in ("fr", "nl", "en")}) == 3


def test_free_check_reads_the_same_stations():
    ctx = ctx_for("fr")
    r = be_check.result(ctx.stations, ctx.loc.lat, ctx.loc.lon, date(2022, 2, 18), ADDRESS, "nl",
                        today=date(2026, 12, 24))
    assert r.level == "storm" and r.title == "Ja: het dichtstbijzijnde KMI-station mat meer dan 100 km/u."
    assert "112" not in r.title + r.text
    assert [d[0] for d in r.days] == ["do 17 feb.", "vr 18 feb.", "za 19 feb."] and r.days[1][3]
    assert be_check.result([], 51.0, 3.7, date(2022, 2, 18), ADDRESS, "fr").level == "none"


def test_delivery_email_confirms_the_waiver_in_the_order_language():
    order = {"lang": "nl", "loss_date": DAY, "report_id": "WEBE-X", "email": "a@b.be"}
    msg = emails.report_email(order, ADDRESS, b"%PDF", "https://x/r.pdf")
    assert msg["subject"].startswith("Uw weerrapport van 18/02/2022") and "VI.53, 13°" in msg["text"]
    assert "Wetboek van economisch recht" in msg["html"]


@pytest.fixture
def env(tmp_path, monkeypatch):
    cfg = replace(config.load(), base_url="https://reports.test", data_dir=tmp_path, creem_api_key="",
                  resend_api_key="", admin_password="pw", fake_payments=True)
    monkeypatch.setattr(requests, "post", lambda *a, **k: pytest.fail("no network in tests"))
    loc = ctx_for("fr").loc
    monkeypatch.setattr(geocode, "locate", lambda snap, address, lat=None, lon=None, **kw: loc)
    monkeypatch.setattr(geocode, "find", lambda q: {"label": ADDRESS, "lat": loc.lat, "lon": loc.lon})
    monkeypatch.setattr(be_check, "read", lambda root, lat, lon, day: ctx_for("fr").stations)
    real = be_report.gather
    monkeypatch.setattr(be_report, "gather", lambda address, day, root=None, report_type_value="be-fr", **k:
                        real(ADDRESS, DAY, root=SNAPSHOTS, offline=True, report_type_value=report_type_value))
    app = web.create_app(cfg)
    yield app, TestClient(app)
    app.state.fulfiller.pool.shutdown(wait=True)


def test_every_public_page_in_three_languages(env):
    _, client = env
    for role, by_lang in PATHS.items():
        for lang, path in by_lang.items():
            r = client.get(path)
            assert r.status_code == 200, path
            assert f'<html lang="{lang}"' in r.text, path
            if role not in ("check",):
                assert 'hreflang="nl-BE"' in r.text and 'hreflang="fr-BE"' in r.text, path
    home = client.get("/be/nl").text
    assert "Waaide het 100 km/u bij u?" in home and 'content="nl_BE"' in home and "€ 14,99" in home
    assert "Sinds 1 oktober 2026" in home and "€ 62</b><small>excl. btw" in home


def test_sitemap_lists_the_belgian_pages(env):
    _, client = env
    xml = client.get("/sitemap.xml").text
    for path in ("/be", "/be/nl/bestellen", "/be/en/method", "/be/conditions"):
        assert f"https://reports.test{path}</loc>" in xml, path
    assert "/be/verifier" not in xml


def test_free_check_answers_in_the_page_language(env):
    _, client = env
    q = {"address": ADDRESS, "date": DAY, "lat": "51.0536", "lon": "3.7224"}
    r = client.get("/be/en/check/result", params=q)
    assert r.status_code == 200 and "Yes: the nearest RMI station measured more than 100 km/h" in r.text
    assert 'class="vr-claim"' in r.text and "Every Belgian home fire policy covers storm damage" in r.text
    assert "112 km/h" not in r.text and "110–120 km/h" in r.text and "Semmerzake" in r.text   # the exact gust is paid
    assert "report_lang=en" in r.text
    assert client.get("/be/verifier", params=q).status_code == 200


def test_order_needs_consent_then_delivers_in_the_chosen_language(env):
    app, client = env
    r = client.post("/be/nl/bestellen", data={"address": ADDRESS, "loss_date": DAY, "email": "klant@example.be",
                                             "report_lang": "en"}, follow_redirects=False)
    assert r.status_code == 303
    oid, token = re.match(r"/be/commande/(ord_\w+)/([\w-]+)", r.headers["location"]).groups()
    o = app.state.store.get(oid)
    assert o["market"] == "be" and o["report_type"] == "be-en" and o["lang"] == "nl"
    page = client.get(f"/be/commande/{oid}/{token}").text
    assert "Bestellen en betalen" in page and "VI.53, 13°" in page and price_text(1499, "nl") in page
    r = client.post(f"/be/commande/{oid}/{token}/paiement", follow_redirects=False)
    assert r.status_code == 200 and "Vink het vakje aan" in r.text
    r = client.post(f"/be/commande/{oid}/{token}/paiement", data={"consent": "1"}, follow_redirects=False)
    assert r.headers["location"] == f"/be/commandes/{oid}/{token}"
    app.state.fulfiller.pool.shutdown(wait=True)
    o = app.state.store.get(oid)
    assert o["status"] == "ready" and o["currency"] == "EUR" and o["report_id"] == ctx_for("en").report_id
    assert "Uw rapport is klaar" in client.get(f"/be/commandes/{oid}/{token}").text
    pdf = client.get(f"/orders/{oid}/{token}/report.pdf")
    assert pdf.status_code == 200 and pdf.content[:4] == b"%PDF"


def test_order_form_errors_are_in_the_page_language(env):
    _, client = env
    r = client.post("/be/nl/bestellen", data={"address": ADDRESS, "loss_date": DAY, "email": "nope"})
    assert "Geef een geldig e-mailadres" in r.text
    r = client.post("/be/commande", data={"address": ADDRESS, "loss_date": "2001-01-01", "email": "a@b.be"})
    assert "à partir de 2004" in r.text
