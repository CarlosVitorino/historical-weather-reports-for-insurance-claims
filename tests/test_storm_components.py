"""The storm pages' shared components (components/storm.py, components/now.py): one offer a page, in the three countries."""
import re
from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace

from wxreport.markets.be import live as be_live, storm_pages as be_pages, storms as be_storms
from wxreport.markets.fr import live as fr_live, storm_pages as fr_pages
from wxreport.markets.us import live as us_live, storm_pages as us_pages
from wxreport.markets.us.storms import CITIES

NOW = datetime(2027, 1, 1, 18, 0, tzinfo=timezone.utc)
OFFER = re.compile(r"<(?:h3|b)>(?:Damage at your home|Check (?:one|an) address)")


def us(picked=0):
    city = next(c for c in CITIES.values() if c.label == "Plano, TX")
    days = [{"day": d, "max_hail": 1.75, "max_wind": None, "n_tornado": 0, "n_damage": 0, "n": 0, "major": False, "reports": [], "reviewed": True}
            for d in (date(2026, 12, 31), date(2025, 5, 2))]
    now = us_live.now_card({}, "$9.99", NOW, city, days, picked=days[picked]["day"], asked=picked > 0)
    return us_pages.city_page(city, days, days[picked], {}, [], None, now)


def be(picked=0):
    town = next(t for t in be_storms.TOWNS if t.en == "Ostend")
    gust = {"code": "1", "name": "Middelkerke", "lat": 51.2, "lon": 2.87, "kmh": 112.0, "ms": 31.1, "t": "2026-12-31T10:00:00Z", "net": "aws"}
    days = [be_storms.Day(d, [gust]) for d in (date(2026, 12, 31), date(2025, 5, 2))]
    asked = days[1].day.isoformat() if picked else None
    now = be_live.now_card({}, days, "en", "€14.99", NOW, town, be_storms.town_days(town, days), asked)
    return be_pages.town_page(town, days, "€14.99", "en", asked, now=now)[2]


def fr(picked=0):
    town = SimpleNamespace(name="Brest", dep="29", dep_name="Finistère", dep_slug="finistere", slug="brest", path="/fr/tempetes/finistere/brest",
                           radius_km=20, lat=48.4, lon=-4.5, label="Brest (29)", insee="29019")
    days = [{"day": d, "gust": 120.0, "n_storm": 1, "hail": [], "orage": False, "major": False, "vigilance": None, "stations": []}
            for d in (date(2026, 12, 31), date(2025, 5, 2))]
    storm = {"name": "Eric", "day": date(2026, 12, 31), "waiting": False, "kmh": 120.0}
    now = fr_live.now_card(None, storm, NOW, "Finistère", "€14.99", "en", town, days[picked]["day"], picked > 0)
    return fr_pages.town_page(town, days, days[picked], [], set(), "€14.99", "en", now)


def test_one_offer_a_page_with_the_right_date():
    for page in (us, be, fr):
        for picked, day in ((0, "2026-12-31"), (1, "2025-05-02")):
            html = page(picked)
            assert len(OFFER.findall(html)) == 1 and html.count('<form class="qc ') == 1, (page.__name__, picked)
            assert f'name="date" required value="{day}"' in html, (page.__name__, picked)
            links = re.findall(r'href="([^"]*)" data-check-day', html)
            assert len(links) == 2 and all(f"date={day}" in x for x in links)       # the card's link and the phone bar


def test_the_three_countries_draw_the_same_card():
    def skeleton(html):
        work = html[html.index('<div class="sr-work"'):html.index("check.js", html.index('<div class="sr-work"'))]
        return [c for c in re.findall(r'class="((?:sr-(?:work|panel|ph|pk|pills|strip|chips-x|all|pb|check|pf|pager|dlist|dscroll|ld|ls))|qc-sticky)', work)]
    assert skeleton(us()) == skeleton(be()) == skeleton(fr())


def test_no_offer_twice_while_a_warning_is_on():
    """Advice stands beside the offer: a button, and the day card still has no box of its own."""
    city = next(c for c in CITIES.values() if c.label == "Plano, TX")
    z = lambda h: (NOW + timedelta(hours=h)).strftime("%Y-%m-%dT%H:%M:%SZ")  # noqa: E731
    w = {"region": "TX", "zones": ["TXC085"], "haz": "storm", "level": 3, "title": "Tornado Warning", "area": "", "onset": z(-1), "ends": z(1), "text": "", "url": ""}
    html = us_live.now_card({"us": {"checked": z(0), "active": [w], "ended": []}}, "$9.99", NOW, city, [])
    assert "Check my address" in html and "<form" not in html and len(OFFER.findall(html)) == 1
