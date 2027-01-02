"""The free check answers fast, and tells us why visitors stop: the US answer never waits on NOAA's station files
for long, the one-tap question under every answer, the server's own log of answers, and the new Umami events."""
import time
from datetime import date

from test_analytics import _run_tracker
from test_check import us_client, us_sds  # noqa: F401  (fixture and helper)
from test_storms import PLANO
from wxreport import check
from wxreport.markets.be import check as be_check
from wxreport.markets.fr import check as fr_check
from wxreport.markets.us import check as us_check
from wxreport.markets.us import checkdata as checkdata_us


def test_us_answer_does_not_wait_for_slow_station_files(monkeypatch):
    def slow(lat, lon, tz, day):
        time.sleep(3)
        return us_sds(date(2026, 11, 30))
    monkeypatch.setattr(checkdata_us, "stations", slow)
    monkeypatch.setattr(checkdata_us, "WAIT_S", 0.5)
    t0 = time.monotonic()
    r = us_check.us_result(None, *PLANO, "America/Chicago", date(2026, 12, 1), "x")
    assert time.monotonic() - t0 < 2
    assert r.slow and r.level == "none" and "still loading" in r.title


def test_us_answer_from_storm_reports_while_stations_load(us_client, monkeypatch):  # noqa: F811
    monkeypatch.setattr(checkdata_us, "ready", lambda *a: False)
    monkeypatch.setattr(checkdata_us, "stations_within", lambda *a, **k: ([], True))
    q = {"address": "x", "date": "2025-01-05", "lat": PLANO[0], "lon": PLANO[1]}
    part = us_client.get("/check/result", params=q).text
    assert "No storm reports near this address that day." in part and "in the full report" in part
    sev = us_client.get("/check/result", params={**q, "date": "2026-10-21"}).text
    assert "a severe storm was reported" in sev


def test_the_why_question_is_under_every_answer_but_no_data():
    for p in (us_check.US_PAGE, fr_check.page("fr", "14,99 €", date(2026, 12, 1)),
              be_check.page("nl", "€ 14,99", date(2026, 12, 1))):
        html = check.result_page(None, check.Result("calm", "t", "x"), p, "/order", "")
        assert 'class="vr-why"' in html and html.count("data-why=") == 6 and 'data-level="calm"' in html
        assert "vr-why" not in check.result_page(None, check.Result("none", "t", "x"), p, "/order", "")
    fr = check.result_page(None, check.Result("storm", "t", "x"), fr_check.page("fr", "14,99 €", date(2026, 12, 1)),
                           "/order", "")
    assert "Pour quelle raison" in fr and "Il me faut une attestation officielle" in fr
    nl = check.result_page(None, check.Result("storm", "t", "x"), be_check.page("nl", "€ 14,99", date(2026, 12, 1)),
                           "/order", "")
    assert "Gewoon nieuwsgierig" in nl


def test_admin_counts_free_checks_by_answer(us_client):  # noqa: F811
    q = {"address": "x", "date": "2025-01-05", "lat": PLANO[0], "lon": PLANO[1]}
    us_client.get("/check", params=q)
    us_client.get("/order", params={"address": "x", "loss_date": "2025-01-05", "from": "check"})
    rows = us_client.app.state.store.stats(None)["checks"]
    assert [(r["market"], r["level"], r["visitors"], r["opened"], r["ordered"]) for r in rows] == [("us", "calm", 1, 1, 0)]


def test_events_carry_buckets_never_exact_values():
    js = "console.log([weBucket(1), weBucket(5), weBucket(20), weBucket(45), weBucket(95)].join(','))"
    assert _run_tracker("/", js) == "<3s,3-10s,10-30s,30-60s,>60s"
    day = date.today().replace(day=1).isoformat()
    got = _run_tracker(f"/check?date={day}&address=secret", "weTrack('check_why', {why: 'price'});"
                       "console.log(JSON.stringify(sent[0][1]))")
    assert '"why":"price"' in got and '"age":"' in got and "secret" not in got and day not in got
    assert "age" not in _run_tracker("/", "weTrack('order_submit'); console.log(JSON.stringify(sent[0][1]))")


def test_admin_shows_the_colour_each_visitor_saw(tmp_path):
    from wxreport import admin, config
    from wxreport.store import Store
    store = Store(tmp_path / "s.db")
    for vid, market, level in (("a", "fr", "calm"), ("b", "fr", "calm"), ("c", "us", "storm"), ("d", "be", "wind"),
                               ("e", "us", "none")):
        store.log("check", vid, market=market, level=level)
    store.log("order_view", "c", path="/order", **{"from": "check"})
    html = admin.render_admin(config.load(), store, 0)
    table = html[html.index("Free checks by answer"):html.index("Why order forms")]
    order = [table.index(x) for x in ("c-red", "c-yellow", "c-green", "c-grey")]
    assert order == sorted(order)
    assert "Green · nothing happened" in table and "Red · yes, a storm" in table
    red = table[table.index("c-red"):table.index("c-yellow")]
    assert "<td>1 <span" in red          # the storm visitor opened the order form
