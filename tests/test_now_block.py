"""The "right now" block on the US and Belgian storm pages (wxreport/nowblock.py, markets/{us,be}/live.py)."""
import re
from datetime import date, datetime, timedelta, timezone

from wxreport.markets.be import live as be, storms as be_storms
from wxreport.markets.us import live as us
from wxreport.markets.us.storms import CITIES
from wxreport.wxwarnings import Warnings, parse_nws

NOW = datetime(2027, 1, 1, 18, 0, tzinfo=timezone.utc)      # noon in Plano, 19:00 in Brussels
PLANO = next(c for c in CITIES.values() if c.label == "Plano, TX")
ARLON = next(t for t in be_storms.TOWNS if t.en == "Arlon")
OSTEND = next(t for t in be_storms.TOWNS if t.en == "Ostend")


def z(hours: float) -> str:
    return (NOW + timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%SZ")


def text(html: str) -> str:
    return " ".join(re.sub(r"<[^>]+>", " ", html).split())


def alert(title="Severe Thunderstorm Warning", a=-0.2, b=0.5, level=3, haz="storm", zones=("TXC085",), **kw):
    return {"id": title + str(a), "region": "TX", "zones": list(zones), "haz": haz, "level": level, "title": title, "area": "Collin, TX",
            "onset": z(a), "ends": z(b), "text": "Hail and wind.", "url": "https://www.weather.gov/", **kw}


def us_state(*active, ended=(), checked=0.0):
    return {"us": {"ok": True, "checked": z(checked), "active": list(active), "ended": list(ended)}}


def rmi(zone="BE001", haz="wind", level=3, a=-1.0, b=3.0, words="Gusts of 90 to 110 km/h."):
    return {"id": zone + haz + str(a), "region": "BE", "zones": [zone], "haz": haz, "level": level, "title": "x", "area": zone,
            "onset": z(a), "ends": z(b), "text": words, "url": "https://www.meteo.be/",
            "loc": {"fr": {"text": "Rafales.", "url": "", "area": ""}, "nl": {"text": "Rukwinden.", "url": "", "area": ""}}}


def be_state(*active, ended=(), ok="ok", checked=0.0):
    return {"eu": {"checked": z(checked), "countries": {"BE": ok}, "active": list(active), "ended": list(ended)}}


def storm(day, **kw):
    return {"day": day, "max_hail": 1.75, "max_wind": None, "n_tornado": 0, "n_damage": 0, "n": 4} | kw


def test_every_place_has_its_zones():
    assert all(us.city_zones().get(g) for g in CITIES)
    assert "TXC085" in us.city_zones()[PLANO.geoid]
    assert all(be.zones_of(t) for t in be_storms.TOWNS)
    assert be.COAST in be.zones_of(OSTEND) and be.COAST not in be.zones_of(ARLON)


def test_us_warning_in_force():
    html = us.now_card(us_state(alert(gust=60, hail="1.25"), alert("Flood Watch", 20, 30, 2, "flood")), "$9.99", NOW, PLANO, [])
    said = text(html)
    assert said.startswith("Right now") and "Severe Thunderstorm Warning Plano, TX, until 12:30 PM CST" in said
    assert "up to 60 mph" in said and "up to 1.25 in" in said and "What to do now" in said
    assert said.index("Coming up") > said.index("Flood Watch") - 15 and "tomorrow" in said
    assert "ready tomorrow" in said and "$9.99" in said and 'href="/check"' in html


def test_us_outline_keeps_far_warnings_out():
    lat, lon = PLANO.lat, PLANO.lon
    def box(dlat):
        return [[lat + dlat + y, lon + x] for y, x in ((-.05, -.05), (-.05, .05), (.05, .05), (.05, -.05), (-.05, -.05))]
    big = [[lat + y, lon + x] for y, x in ((-1, -1), (-1, 1), (1, 1), (1, -1), (-1, -1))]
    assert us.covers(alert(shape=box(0)), PLANO) and us.covers(alert(shape=big), PLANO)
    assert not us.covers(alert(shape=box(0.5)), PLANO)
    assert not us.covers(alert(zones=("TXC001",)), PLANO)
    # an outline whose edge, not a corner, passes through the city's radius
    edge = [[lat + 0.05, lon - 1], [lat + 0.05, lon + 1], [lat + 1, lon + 1], [lat + 1, lon - 1], [lat + 0.05, lon - 1]]
    assert us.covers(alert(shape=edge), PLANO)


def test_us_ended_and_old_readings_say_nothing_about_now():
    assert "Severe" not in text(us.now_card(us_state(alert(b=-0.01)), "$9.99", NOW, PLANO, []))
    old = text(us.now_card(us_state(alert(), checked=-2), "$9.99", NOW, PLANO, []))
    assert "Severe" not in old and "No weather warning" not in old and "Right now" not in old and "Check for free" in old


def test_us_past_storm_is_dated_and_orderable():
    html = us.now_card(us_state(), "$9.99", NOW, PLANO, [storm(date(2026, 12, 31))])
    said = text(html)
    assert said.startswith("Yesterday, December 31") and "Hail storm near Plano" in said and "1.75 in" in said
    assert 'value="2026-12-31"' in html and 'action="/check"' in html and "is ready" in said
    assert "Hail storm" not in text(us.now_card(us_state(), "$9.99", NOW, PLANO, [storm(date(2026, 12, 20))]))
    over = text(us.now_card(us_state(ended=[alert(a=-2, b=-1, gust=70)]), "$9.99", NOW, PLANO, []))
    assert over.startswith("Today, January 1") and "Ended at 11:00 AM CST" in over and "ready tomorrow" in over


def test_us_state_page_lists_each_warning_once():
    said = text(us.now_card(us_state(alert(), alert(a=-0.1, b=1, zones=("TXC001",))), "$9.99", NOW, PLANO, [], state_page=True))
    assert said.count("Severe Thunderstorm Warning") == 1 and "until 1:00 PM" in said and "Every warning in Texas" in said


def test_belgian_warning_in_three_languages():
    s = be_state(rmi(), rmi(haz="rain", level=2, a=14, b=20, words="20 to 40 mm."))
    en, nl, fr = (text(be.now_card(s, [], lg, "14,99 €", NOW, ARLON, [])) for lg in ("en", "nl", "fr"))
    assert en.startswith("Right now") and "Orange warning: wind Luxembourg, until 22:00" in en and "up to 110 km/h" in en
    assert "Coming up Yellow: rain tomorrow, from 09:00 to 15:00" in en and "ready tomorrow" in en
    assert nl.startswith("Nu") and "Oranje waarschuwing: wind" in nl and "Rukwinden." in nl
    assert fr.startswith("En ce moment") and "Avertissement orange" in fr and "Rafales." in fr
    assert "Orange" not in text(be.now_card(s, [], "en", "14,99 €", NOW, OSTEND, []))


def test_belgian_feed_down_and_floor_gusts():
    down = text(be.now_card(be_state(rmi(), ok="stale"), [], "en", "14,99 €", NOW, ARLON, []))
    assert "warning" not in down.lower()
    assert "up to" not in text(be.now_card(be_state(rmi(words="Gusts of more than 100 km/h.")), [], "en", "14,99 €", NOW, ARLON, []))


def test_belgian_index_merges_the_provinces():
    said = text(be.now_card(be_state(rmi(), rmi("BE008", b=5)), [], "en", "14,99 €", NOW))
    assert said.count("Orange warning: wind") == 1 and "Parts of Belgium, until" in said and "01:00 tomorrow" not in said.split("until")[0]


def test_us_only_round_leaves_europe_alone(tmp_path):
    w = Warnings(tmp_path)
    w.fetch_us = lambda: [alert(tab="us", region_name="Texas", sent=z(-1), shape=[[1, 2], [3, 4], [5, 6]])]
    w.fetch_us_ended = lambda now: []
    w.fetch_eu = lambda: ([], {"BE": "ok"})
    w.zones.get = lambda *a, **k: ""
    w.refresh(NOW)
    w.fetch_eu = None                                   # would fail if read
    w.refresh(NOW + timedelta(minutes=5), europe=False)
    assert w.state["eu"]["checked"] == z(0) == w.state["updated"] and w.state["us"]["checked"] == z(5 / 60)
    assert '"shape"' not in w.payload("us")


def test_nws_outline_and_sizes_are_read():
    f = {"properties": {"id": "1", "event": "Severe Thunderstorm Warning", "status": "Actual", "severity": "Severe", "ends": z(1),
                        "geocode": {"UGC": ["TXC085"]}, "parameters": {"maxWindGust": ["60 MPH"], "maxHailSize": ["Up to .75"]}},
         "geometry": {"type": "Polygon", "coordinates": [[[-96.7, 33.0], [-96.6, 33.1], [-96.7, 33.0]]]}}
    r = parse_nws({"features": [f]})[0]
    assert r["gust"] == 60 and r["hail"] == ".75" and r["shape"][0] == [33.0, -96.7]


def test_land_storm_warnings_are_kept_and_marine_ones_dropped():
    def kept(event):
        return bool(parse_nws({"features": [{"properties": {"id": "1", "event": event, "status": "Actual", "ends": z(1), "geocode": {"UGC": ["TXC085"]}}}]}))
    assert all(map(kept, ("Severe Thunderstorm Warning", "Winter Storm Warning", "Winter Storm Watch", "Ice Storm Warning", "Tropical Storm Warning")))
    assert not any(map(kept, ("Storm Warning", "Storm Watch", "Gale Warning")))


def test_a_watch_never_says_take_shelter_now():
    watch = alert("Tornado Watch", level=4)
    said = text(us.now_card(us_state(watch), "$9.99", NOW, PLANO, []))
    assert "Tornado Watch" in said and "What to do" not in said
    both = text(us.now_card(us_state(watch, alert("Flash Flood Warning", haz="flood")), "$9.99", NOW, PLANO, []))
    assert both.index("Flash Flood Warning") < both.index("Tornado Watch") and "higher ground" in both
    assert "Ended" not in text(us.now_card(us_state(ended=[alert("Tornado Watch", -3, -1, 4)]), "$9.99", NOW, PLANO, []))
