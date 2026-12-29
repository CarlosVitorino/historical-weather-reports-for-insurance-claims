"""The multi-day report: days from hours, the PDF from a synthetic period, the price in every market, the pages and
the menus, and the order path with fake payments. No network: locate and gather are replaced."""
import re
from dataclasses import replace
from datetime import date, datetime, timedelta, timezone

import pytest
import requests
from fastapi.testclient import TestClient

from wxreport import config, web
from wxreport.markets import MARKETS
from wxreport.markets.be import multiday as be_md
from wxreport.markets.fr import multiday as fr_md
from wxreport.markets.us import multiday as us_md
from wxreport.multiday import MAX_DAYS, days_between, is_multiday
from wxreport.multiday.days import daily
from wxreport.multiday.model import Period, StationDays
from wxreport.multiday.pdf import render
from wxreport.multiday.spec import Located
from wxreport.report.model import Hour, Place, Warning
from wxreport.report.sections import IMPERIAL, METRIC

UTC = timezone.utc
SPECS = {"us": us_md, "fr": fr_md, "be": be_md}
PAGES = {"us": ["/reports/multi-day"], "fr": ["/fr/releves/plusieurs-jours", "/fr/en/reports/several-days"],
         "be": ["/be/plusieurs-jours", "/be/nl/meerdere-dagen", "/be/en/several-days"]}


def hours_for(start: date, n_days: int, tz_offset: int = 1) -> list[Hour]:
    """Hourly observations, every hour of n_days local days (UTC+tz_offset), rain on even days, a gust on day 3."""
    out = []
    t0 = datetime(start.year, start.month, start.day, tzinfo=UTC) - timedelta(hours=tz_offset) + timedelta(hours=1)
    for i in range(n_days * 24):
        t = t0 + timedelta(hours=i)
        day = i // 24
        out.append(Hour(t, temp_c=-2 + (i % 24) / 2 + day, wind_ms=5.0,
                        gust_ms=31.0 if (day == 2 and i % 24 == 14) else 10.0,
                        precip_mm=0.5 if day % 2 == 0 else 0.0))
    return out


def test_daily_groups_by_local_day_and_counts_the_end_stamp_in_the_day_before():
    start = date(2022, 2, 14)
    dates = [start + timedelta(days=i) for i in range(4)]
    days = daily(hours_for(start, 4), dates, "Europe/Brussels")
    assert [d.day for d in days] == dates and all(d.reports == 24 for d in days)
    assert days[0].precip == pytest.approx(12.0) and days[1].precip == 0 and not days[0].precip_partial
    assert days[0].tmin == -2.0 and days[0].tmax == 9.5
    assert days[2].gust == 31.0 and days[2].gust_at.hour == 14


def test_daily_marks_rain_from_missing_hours_as_a_minimum_and_missing_days_as_none():
    start = date(2022, 2, 14)
    hours = [h for h in hours_for(start, 2) if not (h.t.day == 14 and h.t.hour in (5, 6, 7))]
    days = daily(hours, [start, start + timedelta(days=1), start + timedelta(days=2)], "Europe/Brussels")
    assert days[0].precip_partial and days[0].precip == pytest.approx(10.5)
    assert days[2].reports == 0 and days[2].precip is None and days[2].tmin is None


def test_daily_uses_the_networks_own_day_totals_when_given():
    start = date(2022, 2, 14)
    days = daily(hours_for(start, 1), [start], "Europe/Brussels", precip=lambda d: (7.3, False))
    assert days[0].precip == 7.3


def period(n_days: int = 8, market: str = "be", tz: str = "Europe/Brussels") -> Period:
    start = date(2022, 2, 14)
    dates = [start + timedelta(days=i) for i in range(n_days)]
    near = StationDays("6434", "Melle", 50.98, 3.82, 10.5, 135.0, days=daily(hours_for(start, n_days), dates, tz))
    far = StationDays("6407", "Middelkerke", 51.19, 2.87, 60.2, 280.0, days=daily(hours_for(start, 3), dates, tz))
    gone = StationDays("6999", "Nowhere", 51.0, 3.0, 70.0, 270.0, status="no_data", days=daily([], dates, tz))
    w = Warning("Waarschuwing oranje wind", "RMI", datetime(2022, 2, 17, 6, tzinfo=UTC),
                datetime(2022, 2, 18, 18, tzinfo=UTC), "orange")
    return Period(market, "WEBEM-2022-02-14-TEST", start, dates[-1],
                  Place("Veldstraat 1, 9000 Gent", "Veldstraat 1, 9000 Gent", 51.05, 3.72, tz),
                  stations=[near, far, gone], warnings=[w])


@pytest.mark.parametrize("lang,units", [("en", IMPERIAL), ("en", METRIC), ("fr", METRIC), ("nl", METRIC)])
def test_pdf_renders_the_same_bytes_twice(lang, units):
    p = period()
    a, b = render(p, lang, units), render(p, lang, units)
    assert a.startswith(b"%PDF") and a == b


def test_pdf_handles_the_longest_period_and_a_single_day():
    assert render(period(MAX_DAYS), "en", IMPERIAL).startswith(b"%PDF")
    assert render(period(1), "fr", METRIC, warnings_read=False).startswith(b"%PDF")


def test_days_between_counts_both_ends():
    assert days_between(date(2024, 1, 1), date(2024, 1, 31)) == 31
    assert days_between(date(2024, 1, 1), date(2024, 1, 1)) == 1


@pytest.mark.parametrize("code", MARKETS)
def test_price_is_2999_in_every_market_whatever_the_length(code):
    cfg = config.load()
    assert cfg.price_cents(code, config.MULTIDAY) == 2999
    assert cfg.price_cents(code) != 2999          # the one-day report keeps its own price


@pytest.fixture
def env(tmp_path, monkeypatch):
    cfg = replace(config.load(), base_url="https://reports.test", data_dir=tmp_path, creem_api_key="",
                  resend_api_key="", admin_password="pw", fake_payments=True)
    monkeypatch.setattr(requests, "post", lambda *a, **k: pytest.fail("no network in tests"))
    for code, mod in SPECS.items():
        tz = {"us": "America/Chicago", "fr": "Europe/Paris", "be": "Europe/Brussels"}[code]
        located = Located(51.05, 3.72, "Veldstraat 1, 9000 Gent", "Gent", tz, "test")

        def gather(order, root, code=code, tz=tz):
            p = period(market=code, tz=tz)
            start, end = date.fromisoformat(order["loss_date"]), date.fromisoformat(order["end_date"])
            return replace(p, start=start, end=end)

        monkeypatch.setattr(mod, "SPEC", replace(mod.SPEC, locate=lambda root, a, lat, lon, located=located: located,
                                                 gather=gather))
    app = web.create_app(cfg)
    yield app, TestClient(app)
    app.state.fulfiller.pool.shutdown(wait=True)


@pytest.mark.parametrize("code", PAGES)
def test_every_page_shows_the_price_and_the_form(env, code):
    _, client = env
    for path in PAGES[code]:
        r = client.get(path)
        assert r.status_code == 200, path
        assert "29.99" in r.text or "29,99" in r.text, path
        assert 'name="end_date"' in r.text and 'name="loss_date"' in r.text, path
        assert '<section class="hero md-hero">' in r.text and 'href="#order"' in r.text, path   # one window high
        pdf = re.search(rf'href="(/static/multiday/{code}-\w\w\.pdf[^"]*)"', r.text)
        assert pdf and client.get(pdf.group(1)).content.startswith(b"%PDF"), path   # the sample opens
        assert 'class="md-uses"' in r.text and 'class="md-others"' in r.text, path


@pytest.mark.parametrize("home,page", [("/", "/reports/multi-day"), ("/fr", "/fr/releves/plusieurs-jours"),
                                       ("/be", "/be/plusieurs-jours"), ("/be/nl", "/be/nl/meerdere-dagen")])
def test_menu_links_to_the_multi_day_page(env, home, page):
    _, client = env
    assert f'href="{page}"' in client.get(home).text


def post(client, path, **kw):
    data = {"address": "Veldstraat 1, 9000 Gent", "loss_date": "2022-02-14", "end_date": "2022-02-21",
            "email": "buyer@example.com"} | kw
    return client.post(path, data=data, follow_redirects=False)


def test_form_refuses_more_than_31_days_and_reversed_dates(env):
    _, client = env
    r = post(client, "/be/en/several-days", end_date="2022-03-17")
    assert r.status_code == 200 and "32 days" in r.text
    r = post(client, "/be/en/several-days", loss_date="2022-02-21", end_date="2022-02-14")
    assert r.status_code == 200 and "before the first" in r.text
    assert post(client, "/be/en/several-days", end_date="2022-03-16").status_code == 303     # 31 days is fine


@pytest.mark.parametrize("code,path", [("be", "/be/nl/meerdere-dagen"), ("fr", "/fr/releves/plusieurs-jours"),
                                       ("us", "/reports/multi-day")])
def test_order_path_pays_2999_and_delivers_the_pdf(env, code, path):
    app, client = env
    extra = {"report_lang": "nl"} if code == "be" else {}
    r = post(client, path, **extra)
    assert r.status_code == 303, r.text[:500]
    page = client.get(r.headers["location"])
    assert page.status_code == 200 and ("29,99" in page.text or "29.99" in page.text)
    action = re.search(r'action="([^"]+)"', page.text.split("<main", 1)[1]).group(1)
    r = client.post(action, data={"consent": "1"}, follow_redirects=False)
    assert r.status_code == 303
    app.state.fulfiller.pool.shutdown(wait=True)
    oid = action.split("/")[-3]
    o = app.state.store.get(oid)
    assert is_multiday(o) and o["status"] == "ready", o["status"]
    assert o["amount_cents"] == 2999 and o["currency"] == MARKETS[code].currency
    status = client.get(r.headers["location"])
    pdf = re.search(r'href="(/orders/[^"]+/report\.pdf)"', status.text).group(1)
    got = client.get(pdf)
    assert got.status_code == 200 and got.content.startswith(b"%PDF")
