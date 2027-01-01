"""/warnings: NWS and MeteoAlarm parsing, the active/ended bookkeeping, zone projection and the page itself."""
import gzip
import html
import json
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi.testclient import TestClient

from wxreport import config, usmap, web, wxwarnings
from wxreport.wxwarnings import Warnings, parse_atom, parse_json, parse_nws

FIX = Path(__file__).parent / "fixtures" / "warnings"
NOW = datetime(2026, 12, 17, 20, 20, tzinfo=timezone.utc)


def nws():
    return parse_nws(json.loads((FIX / "nws-alerts.json").read_text()))


def test_nws_keeps_land_warnings_one_row_per_state():
    rows = nws()
    titles = {r["title"] for r in rows}
    # marine products and statements are dropped
    assert not titles & {"Small Craft Advisory", "Gale Warning", "Special Weather Statement"}
    assert {"Blizzard Warning", "Flood Warning", "High Wind Watch", "Winter Weather Advisory"} <= titles
    flood = [r for r in rows if r["title"] == "Flood Warning"]
    assert sorted(r["region"] for r in flood) == ["CT", "RI"]
    assert {r["region"]: r["zones"] for r in flood} == {"CT": ["CTC011"], "RI": ["RIC009"]}
    by = {r["title"]: r for r in rows}
    assert by["Blizzard Warning"]["level"] == 4           # severity Extreme
    assert by["Flood Warning"]["level"] == 3              # a Warning
    assert by["High Wind Watch"]["level"] == 2            # a Watch
    assert by["Blizzard Warning"]["haz"] == "snow" and by["High Wind Watch"]["haz"] == "wind"
    assert by["High Wind Watch"]["text"] and "WHERE" not in by["High Wind Watch"]["text"]   # WHAT and IMPACTS only
    assert all(r["url"].startswith(("https://forecast.weather.gov/MapClick.php?zoneid=", "https://www.weather.gov/"))
               for r in rows)
    assert by["Blizzard Warning"]["onset"].endswith("Z") and by["Blizzard Warning"]["sender"].startswith("NWS")


def test_meteoalarm_json_levels_english_text_and_no_green():
    rows = parse_json(json.loads((FIX / "meteoalarm-portugal.json").read_text()), "portugal")
    assert sorted(r["level"] for r in rows) == [2, 3, 4]    # the green one is left out
    red = next(r for r in rows if r["level"] == 4)
    assert red["region"] == "PT" and red["area"] == "Viana do Castelo" and red["haz"] == "coastal"
    assert red["title"] == "Red coastal event warning"
    assert red["sender"] == "Instituto Português do Mar e da Atmosfera"   # the issuer, from the English info block
    assert red["url"].startswith("https://www.ipma.pt/")   # the issuing service's own warnings page
    assert red["text"] and len(red["text"]) <= 301
    assert red["onset"] == "2026-12-19T12:00:00Z"


def test_meteoalarm_atom_dedupes_the_same_spell():
    rows = parse_atom((FIX / "meteoalarm-netherlands.xml").read_bytes(), "netherlands")
    assert sorted(r["area"] for r in rows) == ["Rottum", "Texel"]
    assert all(r["level"] == 2 and r["haz"] == "wind" and r["sender"] == "KNMI" for r in rows)


def row(id, ends, level=3, region="ES", tab="eu"):
    return {"id": id, "tab": tab, "region": region, "region_name": "", "area": "A", "haz": "wind", "level": level,
            "title": "t", "onset": "2026-12-16T00:00:00Z", "ends": ends, "sent": None, "sender": "", "zones": [],
            "url": ""}


def test_ended_keeps_expired_warnings_and_drops_cancelled_ones(tmp_path):
    w = Warnings(tmp_path)
    w.merge("eu", [row("a", "2026-12-18T00:00:00Z"), row("b", "2026-12-18T00:00:00Z"),
                   row("y", "2026-12-17T10:00:00Z", level=2)], NOW)
    assert {r["id"] for r in w.state["eu"]["active"]} == {"a", "b"}
    assert w.state["eu"]["ended"] == []   # a yellow outside France isn't kept as ended
    later = datetime(2026, 12, 18, 1, 0, tzinfo=timezone.utc)
    # 'a' leaves the feed after its end time: ended. 'b' leaves before it: cancelled, so dropped.
    w.merge("eu", [], datetime(2026, 12, 17, 22, 0, tzinfo=timezone.utc))
    assert w.state["eu"]["ended"] == []   # both left early
    w.state["eu"]["active"] = [row("a", "2026-12-18T00:00:00Z")]
    w.merge("eu", [], later)
    assert [r["id"] for r in w.state["eu"]["ended"]] == ["a"]
    # three days later it is gone
    w.merge("eu", [], datetime(2026, 12, 21, 1, 0, tzinfo=timezone.utc))
    assert w.state["eu"]["ended"] == []


def test_failed_source_keeps_the_last_warnings(tmp_path):
    w = Warnings(tmp_path)
    w.merge("us", [row("x", "2026-12-18T00:00:00Z", tab="us", region="CA")], NOW)
    w.merge("us", None, NOW)
    assert w.state["us"]["ok"] is False and [r["id"] for r in w.state["us"]["active"]] == ["x"]


def test_projection_matches_d3_albers_usa():
    # reference values from d3.geoAlbersUsa().scale(1300).translate([487.5, 305]) (us-atlas states-albers-10m)
    for f, lonlat, xy in [(usmap.LOWER48, (-86.5, 39.2), (663.19996529687, 285.3169525390846)),
                          (usmap.LOWER48, (-122.4, 37.8), (35.33011176825295, 260.9769970090566)),
                          (usmap.ALASKA, (-149.9, 61.2), (112.28746916946169, 544.421841061888)),
                          (usmap.HAWAII, (-157.8, 21.3), (268.2004425733044, 549.3498667428752))]:
        x, y = f(*lonlat)
        assert abs(x - xy[0]) < 1e-6 and abs(y - xy[1]) < 1e-6


def test_zone_path_is_thinned_and_cached(tmp_path):
    ring = [[-100 + i * 0.0001, 40] for i in range(1000)] + [[-99, 41], [-100, 41], [-100, 40]]
    d = usmap.svg_path({"type": "Polygon", "coordinates": [ring]}, usmap.LOWER48)
    assert d.startswith("M") and d.endswith("Z") and d.count("L") < 20

    class S:
        calls = 0

        def get(self, url, **kw):
            S.calls += 1

            class R:
                status_code = 200

                def raise_for_status(self):
                    pass

                def json(self):
                    return {"geometry": {"type": "Polygon", "coordinates": [ring]}}
            return R()
    shapes = usmap.ZoneShapes(tmp_path, S())
    assert shapes.get("COZ001") == d and shapes.get("COZ001") == d and S.calls == 1
    assert usmap.ZoneShapes(tmp_path, S()).get("COZ001", fetch=False) == d   # read back from disk
    assert shapes.get("PRZ001") == ""                                          # not on the base map


def client(tmp_path):
    cfg = replace(config.load(), base_url="https://reports.test", data_dir=tmp_path, storm_sync=False,
                  warnings_sync=False)
    w = Warnings(tmp_path)
    w.merge("us", nws(), NOW)
    w.merge("eu", parse_json(json.loads((FIX / "meteoalarm-portugal.json").read_text()), "portugal"), NOW)
    w.state["updated"] = "2026-12-17T20:20:00Z"
    return TestClient(web.create_app(cfg, warnings=w))


def test_pages_and_api(tmp_path):
    c = client(tmp_path)
    r = c.get("/warnings")
    assert r.status_code == 200
    assert "EUMETNET – MeteoAlarm" in r.text and "National Weather Service" in r.text   # attribution
    assert 'data-tab="us"' in r.text and "warnings.js" in r.text and "Blizzard Warning" in r.text   # plain list
    body = r.text.split('class="wn-body"')[1].split("</section>")[0]
    assert "Blizzard Warning" in body.split("</noscript>")[1] and "wn-skel" in body       # in the page, not noscript
    assert 'href="/storm-reports"' in r.text and 'content="index,follow"' in r.text
    assert 'href="/warnings"' in r.text                                                       # in the nav
    fr = c.get("/fr/alertes-meteo")
    assert fr.status_code == 200 and 'data-tab="eu" data-region="FR"' in fr.text and "Alertes météo" in fr.text
    assert 'href="/fr/alertes-meteo"' in fr.text
    api = c.get("/api/warnings.json")
    data = api.json()
    assert {r["title"] for r in data["us"]["active"]} >= {"Blizzard Warning", "Flood Warning"}
    assert [r["level"] for r in data["eu"]["active"]] == [4]
    assert [r["level"] for r in data["eu"]["ended"]] == [3]   # orange kept as ended, yellow not
    raw = c.get("/api/warnings.json", headers={"Accept-Encoding": "gzip"}).content
    assert raw  # TestClient decodes gzip for us; check the stored bytes directly
    assert json.loads(gzip.decompress(c.app.state.warnings.payload_gz())) == data
    sm = c.get("/sitemap.xml").text
    assert "https://reports.test/warnings" in sm and "https://reports.test/fr/alertes-meteo" in sm
    assert "<loc>https://reports.test/warnings</loc><lastmod>2026-12-17</lastmod>" in sm   # last change, not today
    robots = c.get("/robots.txt").text
    assert "Allow: /api/warnings.json" in robots and "Disallow: /api/" in robots


def test_nws_history_keeps_the_last_message_of_each_ended_warning():
    def feat(id_, ends, refs=(), mtype="Alert"):
        return {"properties": {"id": id_, "status": "Actual", "messageType": mtype, "event": "Flood Warning",
                               "severity": "Moderate", "areaDesc": "Baker, FL", "geocode": {"UGC": ["FLC003"]},
                               "onset": "2026-12-15T10:00:00Z", "ends": ends, "sent": "2026-12-15T10:00:00Z",
                               "references": [{"identifier": r} for r in refs]}}
    pages = [{"features": [
        feat("a1", "2026-12-16T10:00:00Z"),
        feat("a2", "2026-12-17T10:00:00Z", refs=["a1"], mtype="Update"),   # extended: replaces a1
        feat("b1", "2026-12-18T10:00:00Z"),                                  # still running
        feat("c1", "2026-12-17T10:00:00Z"),
        feat("c2", "2026-12-16T12:00:00Z", refs=["c1"], mtype="Cancel"),   # cancelled early: not an ended warning
    ]}]
    rows = wxwarnings.nws_ended(pages, NOW)
    assert [r["id"] for r in rows] == ["a2#FL"]
    assert rows[0]["ends"] == "2026-12-17T10:00:00Z"


def test_state_and_country_pages(tmp_path):
    c = client(tmp_path)
    ak = c.get("/warnings/us/alaska")
    assert ak.status_code == 200 and "Weather warnings in Alaska" in ak.text and 'data-region="AK"' in ak.text
    assert "Blizzard Warning" in ak.text and "Flood Warning" not in ak.text   # its own warnings only (noscript)
    assert 'hreflang="fr"' in ak.text and "/fr/alertes-meteo/etats-unis/alaska" in ak.text
    pt = c.get("/fr/alertes-meteo/europe/portugal")
    assert pt.status_code == 200 and 'data-region="PT"' in pt.text
    assert c.get("/warnings/europe/spain").status_code == 200
    assert c.get("/warnings/us/atlantis").status_code == 404 and c.get("/warnings/mars/spain").status_code == 404
    # Not indexed and not in the sitemap: only the two hubs are (docs/warnings.md, Search engines).
    assert 'content="noindex"' in ak.text and 'content="noindex"' in pt.text
    sm = c.get("/sitemap.xml").text
    assert "/warnings/us/" not in sm and "/alertes-meteo/europe/" not in sm and "/warnings/europe/" not in sm
    es = c.get("/fr/alertes-meteo/europe/espagne").text   # no warning there: says so, links to the storm records
    assert "Aucune alerte officielle en cours" in es and 'href="/fr/tempetes"' in es and 'href="/storm-reports"' in es
    fr = c.get("/warnings/europe/france").text
    assert 'href="/fr/en/storms"' in fr and 'href="/storm-reports"' not in fr.split('class="wn-rec"')[1].split("</p>")[0]


def test_changed_moves_only_when_the_warnings_do(tmp_path):
    w = Warnings(tmp_path)
    w.fetch_us = lambda: [row("x", "2026-12-19T00:00:00Z", tab="us", region="CA")]
    w.fetch_eu = lambda: ([], {})
    w.fetch_us_ended = lambda now: []
    w.refresh(NOW)
    first = w.state["changed"]
    w.refresh(NOW + timedelta(minutes=15))                 # same warnings: a new fetch, no change
    assert w.state["changed"] == first and w.state["updated"] != first
    w.fetch_us = lambda: [row("x", "2026-12-19T00:00:00Z", level=4, tab="us", region="CA")]
    w.refresh(NOW + timedelta(minutes=30))                 # raised to red: changed
    assert w.state["changed"] == w.state["updated"] != first


def test_european_rows_carry_their_map_areas(tmp_path):
    nl = parse_atom((FIX / "meteoalarm-netherlands.xml").read_bytes(), "netherlands")
    assert all(r["zones"] and r["zones"][0].startswith("NL") for r in nl)        # EMMA_ID from <cap:geocode>
    pt = parse_json(json.loads((FIX / "meteoalarm-portugal.json").read_text()), "portugal")
    assert all(r["zones"] == [z for z in r["zones"] if z.startswith("PT")] and r["zones"] for r in pt)
    assert wxwarnings.eu_codes([{"valueName": "NUTS3", "value": "BG311"}])            # an alias resolves to EMMA areas
    assert wxwarnings.eu_codes([{"valueName": "NUTS3", "value": "XX999"}]) == []
    path = wxwarnings.eu_area_path("CH", ["46.8,6.6 46.9,7.6 47.4,7.4 46.8,6.6"])   # a service that sends polygons
    assert path.startswith("M") and path.endswith("Z")
    page = client(tmp_path).get("/warnings/europe/portugal").text
    assert 'data-map-area="/static/warnings/eu/PT.json' in page


def test_belgian_rows_carry_the_rmis_french_and_dutch_texts():
    rows = parse_json(json.loads((FIX / "meteoalarm-belgium.json").read_text()), "belgium")
    coast = next(r for r in rows if r["area"] == "Coastal zone")
    assert coast["loc"]["nl"]["area"] == "Kust" and coast["loc"]["fr"]["area"] == "La Côte"
    assert coast["loc"]["fr"]["text"] and coast["loc"]["fr"]["text"] != coast["text"]
    assert "meteo.be/fr/" in coast["loc"]["fr"]["url"] and "meteo.be/nl/" in coast["loc"]["nl"]["url"]
    pt = parse_json(json.loads((FIX / "meteoalarm-portugal.json").read_text()), "portugal")
    assert all("loc" not in r for r in pt)   # only where the issuer sends French or Dutch


def test_belgian_warnings_page_in_three_languages(tmp_path):
    cfg = replace(config.load(), base_url="https://reports.test", data_dir=tmp_path, storm_sync=False,
                  warnings_sync=False)
    w = Warnings(tmp_path)
    w.merge("eu", parse_json(json.loads((FIX / "meteoalarm-belgium.json").read_text()), "belgium"), NOW)
    w.state["updated"] = "2026-12-17T20:20:00Z"
    c = TestClient(web.create_app(cfg, warnings=w))
    fr, nl, en = (c.get(p) for p in ("/be/alertes-meteo", "/be/nl/weerwaarschuwingen", "/be/en/weather-warnings"))
    assert all(r.status_code == 200 for r in (fr, nl, en))
    assert "Alertes météo en Belgique" in fr.text and "La Côte" in fr.text and 'data-region="BE"' in fr.text
    assert "Weerwaarschuwingen in België" in nl.text and "Kust" in nl.text and "Wind" in nl.text
    assert "Weather warnings in Belgium" in en.text and "Coastal zone" in en.text
    assert all('data-market="be"' in r.text and "EUMETNET – MeteoAlarm" in r.text for r in (fr, nl, en))
    assert 'href="/be/verifier"' in fr.text.split('class="wn-rec"')[1]               # what was measured: the check
    assert 'href="/be/alertes-meteo"' in fr.text and 'href="/be/nl/weerwaarschuwingen"' in nl.text   # menus
    assert 'hreflang="nl-BE" href="https://reports.test/be/nl/weerwaarschuwingen"' in fr.text
    sm = c.get("/sitemap.xml").text
    assert all(f"https://reports.test{p}" in sm
               for p in ("/be/alertes-meteo", "/be/nl/weerwaarschuwingen", "/be/en/weather-warnings"))
    i18n = json.loads(html.unescape(nl.text.split('data-i18n="')[1].split('"')[0]))
    assert i18n["locale"] == "nl-BE" and i18n["order"]["be"] == "/be/nl/bestellen"
    assert i18n["hazards"]["wind"] == "Wind" and i18n["views"]["active"] == "Nu en binnenkort"


def test_belgian_ended_warnings_are_kept_whatever_their_level():
    assert wxwarnings.keep_ended({"tab": "eu", "region": "BE", "level": 2})
    assert not wxwarnings.keep_ended({"tab": "eu", "region": "NL", "level": 2})


def test_every_site_opens_on_its_own_country_with_europe_and_the_us_one_click_away(tmp_path):
    c = client(tmp_path)
    for home, region, hubs in (
            ("/warnings", "", ("/warnings", "/warnings/europe")),
            ("/fr/alertes-meteo", "FR", ("/fr/alertes-meteo/europe", "/fr/alertes-meteo/etats-unis")),
            ("/be/alertes-meteo", "BE", ("/be/alertes-meteo/europe", "/be/alertes-meteo/etats-unis")),
            ("/be/nl/weerwaarschuwingen", "BE", ("/be/nl/weerwaarschuwingen/europa", "/be/nl/weerwaarschuwingen/verenigde-staten")),
            ("/be/en/weather-warnings", "BE", ("/be/en/weather-warnings/europe", "/be/en/weather-warnings/us"))):
        r = c.get(home)
        assert f'data-region="{region}"' in r.text and 'content="index,follow"' in r.text, home
        nav = r.text.split('class="wn-tabs"')[1].split("</nav>")[0]
        assert nav.count("class=on") == 1 and f'href="{home}" class=on' in nav, home
        for hub in hubs:
            assert f'href="{hub}"' in nav, hub
            if hub != home:
                h = c.get(hub)
                assert h.status_code == 200 and 'data-region=""' in h.text and 'content="noindex"' in h.text, hub
                assert f'href="{home}"' in h.text.split('class="wn-tabs"')[1].split("</nav>")[0]
    # A country reached from the Belgian site stays on it, in its language; a site's own country is its home page.
    es = c.get("/be/nl/weerwaarschuwingen/europa/spanje")
    assert es.status_code == 200 and "Weerwaarschuwingen in Spanje" in es.text and 'href="/be/nl/bestellen"' in es.text
    for old, new in (("/fr/alertes-meteo/europe/france", "/fr/alertes-meteo"), ("/be/alertes-meteo/europe/belgique", "/be/alertes-meteo"),
                     ("/warnings?tab=eu&h=wind", "/warnings/europe?h=wind"), ("/fr/alertes-meteo?tab=us", "/fr/alertes-meteo/etats-unis")):
        r = c.get(old, follow_redirects=False)
        assert r.status_code == 301 and r.headers["location"] == new, old
    for bad in ("/fr/alertes-meteo/mars", "/be/alertes-meteo/europe/atlantide", "/be/alertes-meteo/mars"):
        assert c.get(bad).status_code == 404, bad


def test_each_page_loads_only_its_own_warnings(tmp_path):
    c = client(tmp_path)
    assert 'data-src="/api/warnings.json?tab=eu&amp;region=FR"' in c.get("/fr/alertes-meteo").text
    pt = c.get("/api/warnings.json?tab=eu&region=PT").json()
    assert pt["eu"]["active"] and pt["us"]["active"] == [] and pt["zones"] == {}
    assert c.get("/api/warnings.json?tab=eu&region=ES").json()["eu"]["active"] == []
    us = c.get("/api/warnings.json?tab=us").json()
    assert us["us"]["active"] and us["eu"]["active"] == []
    assert c.get("/api/warnings.json?tab=eu&region=XX").status_code == 404 == c.get("/api/warnings.json?tab=mars").status_code


def test_french_pages_name_the_hazard_in_french(tmp_path):
    pt = client(tmp_path).get("/fr/alertes-meteo/europe/portugal").text
    block = pt.split('class="wn-static"')[1].split("</div>")[0]
    assert "<li><b>Rouge</b>" in block and "warning" not in block.lower()
