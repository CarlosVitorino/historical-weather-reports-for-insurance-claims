"""Paid-ads trial: campaign attribution in /admin, the Umami purchase event, and the French storm targets."""
import gzip
import json
import subprocess
from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from test_fr_report import hourly_csv
from test_web import env, place_order  # noqa: F401  (fixture and helper)
from wxreport import config, site, web
from wxreport.markets.fr import adtargets, storms, wind
from wxreport.store import Store, now

SITE_ID = "949170a6-74b3-48ae-bcf5-22c087abe3f5"


# -- attribution ----------------------------------------------------------------------------------------------------
def test_campaigns_count_first_tagged_visit_and_paid_orders(tmp_path):
    s = Store(tmp_path / "app.db")
    s.log("page_view", "v1", utm_source="google", utm_campaign="123", utm_term="attestation météo")
    s.log("page_view", "v1", utm_source="google", utm_campaign="999", utm_term="later click")   # not first touch
    s.log("page_view", "v2", utm_source="google", utm_campaign="123", utm_term="attestation météo")
    s.log("page_view", "v3")                                                                     # untagged
    paid = s.create_order(market="us", visitor="v1", email="a@b.c", address="x", loss_date="2026-12-01")
    s.transition(paid["id"], ("draft",), "paid", paid_at=now(), amount_cents=1499, currency="EUR")
    s.create_order(market="us", visitor="v2", email="a@b.c", address="y", loss_date="2026-12-01")              # unpaid draft
    camps = s.stats(None)["campaigns"]
    assert camps == [{"src": "google", "campaign": "123", "term": "attestation météo", "visitors": 2, "orders": 2,
                      "paid": 1, "revenue": {"EUR": 1499}}]


def test_admin_shows_campaigns_and_log_keeps_term(env):  # noqa: F811
    app, client, _ = env
    client.get("/?utm_source=google&utm_medium=cpc&utm_campaign=42&utm_term=hail+report&gclid=XYZ")
    ev = app.state.store.stats(None)["campaigns"][0]
    assert (ev["src"], ev["campaign"], ev["term"]) == ("google", "42", "hail report")
    html = client.get("/admin", auth=("admin", "pw")).text
    assert "Campaigns (first tagged visit" in html and "hail report" in html and "XYZ" not in html


# -- Umami purchase event -------------------------------------------------------------------------------------------
def test_purchase_event_only_once_paid_and_without_page_view(env):  # noqa: F811
    app, client, _ = env
    site.configure_analytics(SITE_ID, "https://reports.test")
    try:
        oid, token = place_order(client)
        assert "/u/script.js" not in client.get(f"/orders/{oid}/{token}").text     # not paid: nothing at all
        app.state.store.transition(oid, ("draft", "checkout"), "ready", paid_at=now(), amount_cents=999,
                                   currency="USD", report_id="WE-x")
        html = client.get(f"/orders/{oid}/{token}").text
        assert 'data-auto-track="false"' in html and 'data-before-send="weScrub"' in html
        assert 'umami.track("purchase",{"revenue": 9.99, "currency": "USD", "market": "us"})' in html
        assert f'"we_paid_{oid}"' in html and token not in html.split("/u/script.js")[1].split("</script>")[0]
    finally:
        site.configure_analytics("", "")


def test_scrub_hides_order_addresses():
    js = Path(__file__).resolve().parent.parent / "wxreport" / "static" / "analytics.js"
    out = subprocess.run(["node", "-e", f"""
        global.window = {{}}; global.location = {{origin: "https://weatherevidence.com"}};
        global.document = {{addEventListener() {{}}}};
        require({json.dumps(str(js))});
        const s = window.weScrub;
        console.log(JSON.stringify([
          s("event", {{url: "https://weatherevidence.com/fr/commandes/ord_1/SECRET?lang=en", referrer: "https://checkout.creem.io/x?y=1"}}),
          s("event", {{url: "https://weatherevidence.com/orders/ord_1/SECRET", referrer: ""}}),
          s("event", {{url: "https://weatherevidence.com/fr?utm_source=google&utm_term=relev%C3%A9&gclid=G", referrer: ""}}),
          s("event", {{url: "https://weatherevidence.com/order/ord_1/SECRET", referrer: ""}}),
          s("event", {{url: "https://weatherevidence.com/fr/commande/ord_1/SECRET?lang=en", referrer: ""}}),
        ]));"""], capture_output=True, text=True, check=False)
    if out.returncode != 0 and "not found" in out.stderr:
        pytest.skip("node not installed")
    fr, us, landing, confirm, fr_confirm = json.loads(out.stdout)
    assert confirm["url"] == fr_confirm["url"] == "https://weatherevidence.com/order/confirm"
    assert fr["url"] == us["url"] == "https://weatherevidence.com/orders/paid"
    assert fr["referrer"] == "https://checkout.creem.io"
    assert "utm_term=relev" in landing["url"] and "gclid" not in landing["url"]


# -- French storm targets -------------------------------------------------------------------------------------------
@pytest.fixture
def brest_db(tmp_path):
    db = wind.WindDB(tmp_path / "fr_wind.db")
    path = tmp_path / "H_29.csv.gz"
    path.write_bytes(gzip.compress(hourly_csv().encode()))
    stations, days = wind.daily_max(path, wind.HISTORY_FROM)
    db.load("29", stations, days)                                   # Brest-Guipavas: 144 km/h on 2 Nov 2023
    db.load_vigilance("2023-11-02", {"29": (4, 1), "22": (3, 1), "56": (2, 3), "35": (2, 2)})
    return db


def towns(db):
    return [(storms.COMMUNES[i], d) for i, d in storms.all_storm_days(db).items()]


def test_targets_within_the_window(brest_db):
    data = adtargets.build(brest_db, towns(brest_db), today=date(2023, 11, 20))
    assert data["active"] and data["storms"] == ["Ciarán"]
    assert sorted((d["dep"], d["vigilance"]) for d in data["departements"]) == \
        [("22", "orange vent violent"), ("29", "rouge vent violent"), ("56", "orange orages")]
    brest = next(t for t in data["towns"] if t["name"] == "Brest")
    assert brest["gust_kmh"] == 144 and brest["day"] == "2023-11-02" and brest["page"].endswith("/finistere/brest")
    csv_text = adtargets.to_csv(data)
    assert csv_text.startswith("kind,name,dep,latitude") and "rafale 144 km/h" in csv_text


def test_targets_expire_after_the_window(brest_db):
    data = adtargets.build(brest_db, towns(brest_db), today=date(2023, 12, 14))   # 2 Nov + 42 days
    assert not data["active"] and data["towns"] == [] and data["departements"] == []


def test_endpoint_needs_its_key(tmp_path, brest_db, monkeypatch):
    monkeypatch.setattr(adtargets, "refresh_in_background", lambda db: None)       # no network in tests
    base = replace(config.load(), base_url="https://reports.test", data_dir=tmp_path, storm_sync=False)
    off = TestClient(web.create_app(base, wind_db=brest_db))
    assert off.get("/api/fr/ads-targets.json").status_code == 404                  # no key configured
    on = TestClient(web.create_app(replace(base, ads_targets_key="s3cret"), wind_db=brest_db))
    assert on.get("/api/fr/ads-targets.json?key=wrong").status_code == 404
    r = on.get("/api/fr/ads-targets.json?key=s3cret")
    assert r.status_code == 200 and r.headers["cache-control"] == "no-store"
    assert set(r.json()) >= {"active", "departements", "towns", "since", "towns_ready"}
    assert on.get("/api/fr/ads-targets.csv?key=s3cret").text.startswith("kind,name")


def test_eiffel_tower_sensor_is_not_a_storm(brest_db):
    """TOUR EIFFEL measures ~300 m above the street: its gusts must not mark Paris-area towns as storm-hit."""
    from contextlib import closing
    with closing(brest_db._conn()) as c, c:
        row = c.execute("SELECT * FROM daymax WHERE num='29075001' AND day='2023-11-02'").fetchone()
        cols = row.keys()
        vals = dict(row) | {"num": "75107005", "day": "2026-11-20"}
        c.execute(f"INSERT INTO daymax ({','.join(cols)}) VALUES ({','.join('?' * len(cols))})", [vals[k] for k in cols])
        st = c.execute("SELECT * FROM station WHERE num='29075001'").fetchone()
        svals = dict(st) | {"num": "75107005", "name": "TOUR EIFFEL", "lat": 48.8583, "lon": 2.2945, "alt": 330.0,
                            "dep": "75"}
        c.execute(f"INSERT INTO station ({','.join(st.keys())}) VALUES ({','.join('?' * len(st.keys()))})",
                  [svals[k] for k in st.keys()])
    assert not wind.lowland("75107005", 330.0) and wind.lowland("29075001", 94.0)
    data = adtargets.build(brest_db, towns(brest_db), today=date(2026, 12, 9))
    assert data["towns"] == []                      # 144 km/h at the top of the tower, no Paris town targeted


# -- Google Ads offline click conversions (wxreport/adclicks.py) ------------------------------------------------------
GCLID = "Cj0KCQiA_test-gclid_1234567890"


def _paid(app, oid, cents=1499, currency="EUR"):
    app.state.store.transition(oid, ("draft", "checkout"), "paid", paid_at=now(), amount_cents=cents,
                               currency=currency)


def test_click_id_follows_visitor_to_order_and_only_consented_sales_are_exported(env):  # noqa: F811
    from wxreport import adclicks
    app, client, _ = env
    client.get(f"/guides?utm_source=google&gclid={GCLID}")          # ad landing
    client.get("/")                                                  # later pages carry no click id
    oid, token = place_order(client)
    o = app.state.store.get(oid)
    assert o["gclid"] == GCLID and o["click_at"]
    page_ = client.get(f"/order/{oid}/{token}").text
    assert 'name="ads_ok"' in page_ and "checked" not in page_.split('name="ads_ok"')[1][:20]
    client.post(f"/order/{oid}/{token}/checkout", data={"ads_ok": "1"}, follow_redirects=False)
    assert app.state.store.get(oid)["ads_consent"] == 1
    _paid(app, oid)

    oid2, token2 = place_order(client)                               # same visitor, said no
    client.post(f"/order/{oid2}/{token2}/checkout", follow_redirects=False)
    assert app.state.store.get(oid2)["ads_consent"] == 0
    _paid(app, oid2)

    assert client.get("/api/ads-conversions.json?key=").status_code == 404
    rows = adclicks.conversions(app.state.store)
    assert [(r["order"], r["gclid"], r["value"], r["currency"], r["ad_user_data"]) for r in rows] == \
        [(oid, GCLID, 14.99, "EUR", "Granted")]
    csv_ = adclicks.to_csv(rows).splitlines()
    assert csv_[0] == "Parameters:TimeZone=+0000" and csv_[1].startswith("Google Click ID,Conversion Name")
    assert csv_[2].startswith(f"{GCLID},Purchase,") and csv_[2].endswith(",14.99,EUR,Granted,Denied")
    assert GCLID not in client.get("/admin", auth=("admin", "pw")).text


def test_no_click_no_question_and_bad_click_ids_ignored(env):  # noqa: F811
    app, client, _ = env
    client.get("/?gclid=<script>")
    oid, token = place_order(client)
    assert app.state.store.get(oid)["gclid"] is None
    assert 'name="ads_ok"' not in client.get(f"/order/{oid}/{token}").text
    client.post(f"/order/{oid}/{token}/checkout", data={"ads_ok": "1"}, follow_redirects=False)
    assert app.state.store.get(oid)["ads_consent"] is None


def test_conversions_endpoint_with_key_and_refunds_left_out(env, monkeypatch):  # noqa: F811
    app, client, _ = env
    client.get(f"/?gbraid=0AAAAAtest_gbraid_99&gclid={GCLID}")
    oid, token = place_order(client)
    client.post(f"/order/{oid}/{token}/checkout", data={"ads_ok": "1"}, follow_redirects=False)
    _paid(app, oid)
    cfg = replace(app.state.cfg, ads_targets_key="k" * 20)
    client2 = TestClient(web.create_app(cfg, store=app.state.store))
    assert client2.get("/api/ads-conversions.json?key=wrong").status_code == 404
    data = client2.get("/api/ads-conversions.json?key=" + "k" * 20).json()["conversions"]
    assert data[0]["gclid"] == GCLID and data[0]["gbraid"] == "0AAAAAtest_gbraid_99"
    assert GCLID in client2.get("/api/ads-conversions.csv?key=" + "k" * 20).text
    app.state.store.update(oid, status="refunded")
    assert client2.get("/api/ads-conversions.json?key=" + "k" * 20).json()["conversions"] == []


def test_old_click_ids_are_forgotten(tmp_path):
    s = Store(tmp_path / "app.db")
    s.log("ad_click", "v1", gclid=GCLID)
    o = s.create_order(market="us", visitor="v1", email="a@b.c", address="x", loss_date="2026-12-01", **s.latest_click("v1", 90))
    assert s.get(o["id"])["gclid"] == GCLID
    with s._conn() as c:
        c.execute("UPDATE events SET ts='2020-01-01T00:00:00+00:00' WHERE kind='ad_click'")
        c.execute("UPDATE orders SET click_at='2020-01-01T00:00:00+00:00'")
    assert s.latest_click("v1", 90) == {}
    assert s.forget_clicks(90) == 2 and s.get(o["id"])["gclid"] is None


def test_fr_confirm_asks_only_when_there_is_a_click():
    from wxreport.markets.fr import site as fr_site
    o = {"id": "ord_1", "loss_date": "2026-12-01", "lat": None, "lon": None, "site_lat": None, "site_lon": None,
         "matched_address": "1 rue X, Brest", "address": "1 rue X", "county": "Brest", "email": "a@b.c",
         "report_type": "fr-vent", "gclid": None, "gbraid": None, "wbraid": None}
    assert 'name="ads_ok"' not in fr_site.confirm(o, "14,99 €", "ord_1", "t", "/fr", True, "", "fr")
    html = fr_site.confirm(o | {"gclid": GCLID}, "14,99 €", "ord_1", "t", "/fr", True, "", "fr")
    assert 'name="ads_ok"' in html and "jamais votre e-mail" in html
