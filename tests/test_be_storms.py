"""Belgian storm pages: storm days from the RMI's rows, the towns they hit, and the pages in three languages."""
from dataclasses import replace
from datetime import date

from fastapi.testclient import TestClient

from wxreport import config, web
from wxreport.markets.be import storms

# Uccle and Melle (AWS, inland), Middelkerke and Koksijde (SYNOP, on the coast): each has a neighbour within 70 km,
# so no gust is a lone one (storms.lone).
STATIONS = {
    "aws_station": [{"code": 6447, "name": "UCCLE", "lon": 4.357, "lat": 50.797, "altitude": 100},
                    {"code": 6434, "name": "MELLE", "lon": 3.82, "lat": 50.98, "altitude": 15}],
    "synop_station": [{"code": 6407, "name": "MIDDELKERKE", "lon": 2.84, "lat": 51.2, "altitude": 3},
                      {"code": 6400, "name": "KOKSIJDE", "lon": 2.65, "lat": 51.09, "altitude": 5}],
}


def feat(p: dict, lon: float = 4.0, lat: float = 50.8) -> dict:
    return {"type": "Feature", "geometry": {"type": "Point", "coordinates": [lon, lat]}, "properties": p}


def fake_get(url: str, params: dict) -> dict:
    layer, cql = params["typeName"].split(":")[1], params.get("CQL_FILTER", "")
    if layer in STATIONS:
        return {"features": [feat({"code": s["code"], "name": s["name"], "altitude": s["altitude"]}, s["lon"], s["lat"])
                             for s in STATIONS[layer]]}
    if layer == "aws_1day":      # candidates: one AWS storm day, and a sensor fault
        assert "sortBy" not in params
        return {"features": [feat({"code": 6447, "timestamp": "2022-02-18T00:00:00Z", "wind_gusts_speed": 30.0})]}
    if layer == "synop_data" and "wind_peak_speed >=" in cql:
        return {"features": [feat({"code": 6407, "timestamp": "2023-11-02T05:00:00Z", "wind_peak_speed": 29,
                                   "wind_speed_unit": 1})]}
    if "2022-02-17T23:00:00Z" in cql:   # the Belgian day of 18 February 2022
        if layer == "aws_10min":
            return {"features": [feat({"code": 6447, "timestamp": "2022-02-18T14:20:00Z", "wind_gusts_speed": 30.6}),
                                 feat({"code": 6434, "timestamp": "2022-02-18T14:00:00Z", "wind_gusts_speed": 28.0}),
                                 feat({"code": 6447, "timestamp": "2022-02-18T15:00:00Z", "wind_gusts_speed": 70.0})]}
        return {"features": [feat({"code": 6407, "timestamp": "2022-02-18T13:00:00Z", "wind_peak_speed": 33,
                                   "wind_speed_unit": 1}),
                             feat({"code": 6400, "timestamp": "2022-02-18T13:00:00Z", "wind_peak_speed": 30,
                                   "wind_speed_unit": 1}),
                             feat({"code": 6407, "timestamp": "2022-02-18T14:00:00Z", "wind_peak_speed": 40,
                                   "wind_speed_unit": None})]}
    if "2023-11-01T23:00:00Z" in cql:
        if layer == "aws_10min":
            return {"features": [feat({"code": 6447, "timestamp": "2023-11-02T06:00:00Z", "wind_gusts_speed": 20.0})]}
        return {"features": [feat({"code": 6407, "timestamp": "2023-11-02T05:00:00Z", "wind_peak_speed": 29,
                                   "wind_speed_unit": 1}),
                             feat({"code": 6400, "timestamp": "2023-11-02T05:00:00Z", "wind_peak_speed": 24,
                                   "wind_speed_unit": 1})]}
    return {"features": []}            # 19 February: nothing strong


def loaded(tmp_path) -> storms.StormStore:
    store = storms.StormStore(tmp_path)
    storms.sync(store, get=fake_get, today=date(2026, 12, 31))
    return store


def test_candidates_cover_the_belgian_day():
    days = storms.candidates(date(2004, 1, 1), get=fake_get)
    assert days == {date(2022, 2, 18), date(2022, 2, 19), date(2023, 11, 2)}


def test_sync_keeps_storm_days_drops_faults_and_unitless_rows(tmp_path):
    store = loaded(tmp_path)
    days = store.storm_days()
    assert [d.day for d in days] == [date(2023, 11, 2), date(2022, 2, 18)]   # 19 February read, not a storm day
    eunice = days[1]
    assert eunice.name == "Eunice"
    uccle = next(g for g in eunice.gusts if g["code"] == "6447")
    assert round(uccle["kmh"]) == 110 and uccle["t"] == "2022-02-18T14:20:00Z"   # 70 m/s fault dropped
    coast = next(g for g in eunice.gusts if g["code"] == "6407")
    assert round(coast["kmh"]) == 119                                            # 40 with no unit not guessed
    assert storms.sync(store, get=fake_get, today=date(2026, 12, 31)) == 0       # nothing read twice
    assert storms.StormStore(tmp_path).storm_days()[0].day == date(2023, 11, 2)  # read back from disk


def test_a_lone_gust_is_a_fault():
    def g(name, lat, lon, kmh):
        return {"name": name, "lat": lat, "lon": lon, "kmh": kmh}
    zeebrugge, middelkerke = g("Zeebrugge", 51.35, 3.2, 158), g("Middelkerke", 51.2, 2.84, 65)
    assert storms.lone(zeebrugge, [zeebrugge, middelkerke])                       # February 2010
    middelkerke["kmh"] = 120
    assert not storms.lone(zeebrugge, [zeebrugge, middelkerke])                   # a real storm: both high
    assert storms.lone(zeebrugge, [zeebrugge, g("Uccle", 50.8, 4.36, 150)])      # no neighbour within 70 km


def test_town_days_follow_the_nearest_station():
    brussels, ostend = storms.town_by_slug("bruxelles", "fr"), storms.town_by_slug("ostend", "en")
    d = storms.Day(date(2023, 11, 2), [
        {"code": "6407", "name": "Middelkerke", "lat": 51.2, "lon": 2.84, "kmh": 104.4, "t": "", "net": "synop"},
        {"code": "6447", "name": "Uccle", "lat": 50.797, "lon": 4.357, "kmh": 72.0, "t": "", "net": "aws"}])
    assert storms.town_days(brussels, [d]) == []            # its nearest station stayed below
    (td,) = storms.town_days(ostend, [d])
    assert td.rule_met and td.nearest["name"] == "Middelkerke" and td.nearest["km"] < 10
    assert [t.en for t, _ in storms.towns_hit(d)] == [t.en for t in storms.TOWNS
                                                       if storms.town_days(t, [d]) and storms.town_days(t, [d])[0].rule_met]


def client(tmp_path) -> TestClient:
    loaded(tmp_path)
    cfg = replace(config.load(), base_url="https://reports.test", data_dir=tmp_path, storm_sync=False,
                  warnings_sync=False)
    return TestClient(web.create_app(cfg))


def test_storm_pages_in_three_languages(tmp_path):
    c = client(tmp_path)
    fr, nl, en = (c.get(p) for p in ("/be/tempetes", "/be/nl/stormen", "/be/en/storms"))
    assert all(r.status_code == 200 for r in (fr, nl, en))
    assert "Les tempêtes en Belgique depuis 2022" in fr.text and "Stormen in België" in nl.text
    assert 'href="/be/tempetes/2022-02-18"' in fr.text and 'href="/be/en/storms/ghent"' in en.text
    day = c.get("/be/tempetes/2022-02-18")
    assert day.status_code == 200 and "Tempête Eunice du 18 février 2022" in day.text
    assert "Uccle" in day.text and "119 km/h" in day.text and "data-storm=" in day.text
    assert 'href="/be/verifier"' in day.text or 'action="/be/verifier"' in day.text           # the free check
    assert "119 km/u" in c.get("/be/nl/stormen/2022-02-18").text
    town = c.get("/be/tempetes/ostende")
    assert town.status_code == 200 and "Ostende : historique des tempêtes" in town.text and 'id="storm"' in town.text
    assert "storm-city.js" in town.text and 'hreflang="nl-BE" href="https://reports.test/be/nl/stormen/oostende"' in town.text
    old = c.get("/be/tempetes/ostende?jour=2022-02-18")
    assert "18 février 2022" in old.text.split('id="storm-title"')[1][:80] and 'content="noindex' in old.text
    assert c.get("/be/tempetes/atlantis").status_code == 404 and c.get("/be/tempetes/2022-02-19").status_code == 404
    assert 'href="/be/tempetes"' in fr.text                                                      # in the nav
    sm = c.get("/sitemap.xml").text
    for p in ("/be/tempetes", "/be/nl/stormen/2022-02-18", "/be/en/storms/ostend"):
        assert f"<loc>https://reports.test{p}</loc>" in sm


def test_storm_index_before_the_first_load(tmp_path):
    cfg = replace(config.load(), base_url="https://reports.test", data_dir=tmp_path, storm_sync=False,
                  warnings_sync=False)
    r = TestClient(web.create_app(cfg)).get("/be/tempetes")
    assert r.status_code == 200 and "se chargent" in r.text and 'content="noindex' in r.text


def test_no_partial_totals_while_the_history_loads(tmp_path):
    """Days already read but the history not finished: no totals, no town counts, nothing in the sitemap."""
    store = loaded(tmp_path)
    store.data["synced"] = None
    store.save()
    cfg = replace(config.load(), base_url="https://reports.test", data_dir=tmp_path, storm_sync=False,
                  warnings_sync=False)
    c = TestClient(web.create_app(cfg))
    index = c.get("/be/tempetes")
    assert "se chargent" in index.text and 'content="noindex' in index.text and "Jours de tempête" not in index.text
    town = c.get("/be/tempetes/ostende")
    assert "se chargent" in town.text and "Aucune station" not in town.text and 'content="noindex' in town.text
    assert c.get("/be/tempetes/2022-02-18").status_code == 404
    assert "/be/tempetes" not in c.get("/sitemap.xml").text


def test_belgian_pages_carry_full_structured_data(tmp_path):
    c = client(tmp_path)
    home = c.get("/be/nl").text
    assert '"image":"https://reports.test/static/be/exemple-nl-p1.webp"' in home
    assert '"hasMerchantReturnPolicy"' in home and '"shippingDetails"' in home and '"description"' in home
    guide = c.get("/be/guides/refus-assurance-tempete").text
    assert '"@type":"Article"' in guide and '"@type":"BreadcrumbList"' in guide
    assert '"@type":"Article"' in c.get("/be/attestation-irm-tempete").text


def test_belgian_guides_in_three_languages(tmp_path):
    c = client(tmp_path)
    hub = c.get("/be/guides")
    assert hub.status_code == 200 and 'href="/be/attestation-irm-tempete"' in hub.text
    for p in ("/be/guides/tempete-100-kmh-assurance", "/be/nl/gidsen/stormschade-geweigerd",
              "/be/en/guides/nearest-rmi-station"):
        r = c.get(p)
        assert r.status_code == 200 and 'class="page page-text article"' in r.text and 'action="/be' in r.text, p
    station = c.get("/be/en/guides/nearest-rmi-station").text
    assert "Middelkerke" in station and "synoptic, hourly" in station                  # the stations table
    assert 'hreflang="nl-BE" href="https://reports.test/be/nl/gidsen/dichtstbijzijnde-kmi-station"' in station
    sm = c.get("/sitemap.xml").text
    assert "<loc>https://reports.test/be/nl/gidsen</loc>" in sm and "/be/guides/refus-assurance-tempete</loc>" in sm
