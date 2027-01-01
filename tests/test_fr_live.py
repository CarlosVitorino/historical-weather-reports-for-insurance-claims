"""The day after a French storm: names read from open sources, no verdict on a day half published, and the email a
visitor asked for, from sign-up to /admin."""
import gzip
from datetime import date, datetime, timedelta, timezone

import pytest
import requests

from test_check import BREST, STORM, fr_client, sds_for  # noqa: F401 (fixture)
from wxreport import mailer, store as store_mod
from wxreport.markets.fr import check as fr_check, checkdata, meteofrance as mf, names, notify, storm_pages, wind
from wxreport.timewin import local_day

AEMET = """<table><tr><th>Nombre</th><th>Tipo</th><th>Fecha</th><th>Servicio</th></tr>
<tr><td>Diane</td><td>Borrasca</td><td>17 de diciembre de 2026</td><td>Aemet</td><td></td></tr>
<tr><td>Eric&nbsp;</td><td>Borrasca</td><td>30 diciembre 2026</td><td>M&eacute;t&eacute;o-France</td><td></td></tr>
<tr><td>Oscar</td><td>Borrasca</td><td>2 de enero de 2030</td><td>Aemet</td><td></td></tr>
<tr><td>Flora</td><td>&nbsp;</td><td>&nbsp;</td><td>&nbsp;</td><td></td></tr>
<tr><td><script>x</script>1=1</td><td>x</td><td>1 de enero de 2027</td><td>x</td></tr></table>"""
WIKI = """  id:4 value:RGB(0.29, 0.64, 0.89)         legend:Western_group_naming_list
  id:5 value:RGB(0.23, 0.48, 0.34)                         legend:South-western_naming_list
  from:20/10/2026 till:24/10/2026 color:4 text:"Austen"
  from:22/10/2026 till:26/10/2026 color:4 text:"Boelo"
  from:30/12/2026 till:02/01/2027 color:5 text:"Eric"
=== Storm Austen (Luise) ===
For France it placed up to 23 departments under Orange advisories (''vigilance orange'').
=== Storm Boelo (Manja) ===
Northern United Kingdom and Ireland only.
== Season effects ==
Météo-France
"""
YEARS = (2026, 2027)


@pytest.fixture(autouse=True)
def names_restored():
    yield
    wind.use_names([])


def test_names_come_from_the_sources():
    assert names.season(date(2027, 1, 1)) == YEARS and names.season(date(2026, 9, 1)) == YEARS
    rows = names.parse_aemet(AEMET, YEARS)
    assert [(r["name"], r["start"]) for r in rows] == [("Diane", date(2026, 12, 17)), ("Eric", date(2026, 12, 30))]
    west = names.parse_wikipedia(WIKI, YEARS)      # Boelo's section never mentions France; Eric is AEMET's
    assert [(r["name"], r["start"], r["end"]) for r in west] == [("Austen", date(2026, 10, 20), date(2026, 10, 24))]
    assert names.parse_aemet("<html>new layout</html>", YEARS) == [] == names.parse_wikipedia("", YEARS)


def test_names_are_stored_and_used(tmp_path, monkeypatch):
    db = wind.WindDB(tmp_path / "w.db")
    rows = [r | {"end": None, "source": "aemet"} for r in names.parse_aemet(AEMET, YEARS)]
    monkeypatch.setattr(names, "fetch", lambda today: rows)
    names.refresh(db, date(2027, 1, 1))
    assert wind.named_for("2027-01-01") == ("eric", "Eric") and wind.named_for("2027-01-03") is None
    assert wind.named_for("2023-11-02") == ("ciaran", "Ciarán")          # the reviewed list stays
    monkeypatch.setattr(names, "fetch", lambda today: [])                # both sources down: nothing is forgotten
    names.refresh(db, date(2027, 1, 2))
    assert wind.named_for("2027-01-01")[1] == "Eric"
    # A name used before gets its year; the reviewed list's own storm is not doubled.
    wind.use_names([{"name": "Oscar", "start": date(2027, 4, 1), "end": None},
                    {"name": "Therese", "start": date(2026, 3, 16), "end": None}])
    assert wind.named_for("2027-04-02") == ("oscar-2027", "Oscar") and wind.NAMED["oscar"][1].year == 2023
    assert wind.named_for("2026-03-17") == ("therese", "Thérèse")


def test_half_a_day_is_not_an_answer():
    """1 January 2027: the file of that morning stopped at 02:00 UTC and the check said "nothing remarkable"."""
    day = date(2023, 11, 2)
    sds = sds_for(STORM)
    end = local_day(day, "Europe/Paris").end_utc
    assert checkdata.complete(sds, day)
    for s in sds:
        s.hours = [h for h in s.hours if h.t <= end - timedelta(hours=21)]
    r = fr_check.result(None, *BREST, day, "x", "29", today=day + timedelta(days=1), sds=sds)
    assert r.level == "none" and r.pending and not r.tiles
    # Long after, a station that stopped is a closed station: answered with what there is, as before.
    assert not fr_check.result(None, *BREST, day, "x", "29", today=date(2026, 12, 1), sds=sds).pending


def test_latest_file_is_reread_once_rewritten(tmp_path, monkeypatch):
    ref = mf.FileRef("H_29_latest-2026-2027.csv.gz", "https://x/H_29", "29", 2026, 2027, True)
    path = tmp_path / ref.name
    path.write_bytes(b"x")
    stamp = {"v": path.stat().st_mtime - 60}
    monkeypatch.setattr(mf, "last_modified", lambda r: stamp["v"])
    assert mf.is_fresh(ref, path)
    stamp["v"] += 3600
    assert not mf.is_fresh(ref, path)
    stamp["v"] = None                        # the store doesn't answer: the age decides
    assert mf.is_fresh(ref, path)


def test_sync_follows_the_publication(tmp_path, monkeypatch):
    db = wind.WindDB(tmp_path / "w.db")
    now = datetime(2027, 1, 2, 7, 0, tzinfo=timezone.utc)
    assert wind.due(db, now)                                             # never read
    db.set_meta("synced", "2027-01-01T15:30:00+00:00")
    monkeypatch.setattr(mf, "list_files", lambda: [mf.FileRef(f"H_{d}_latest-2026-2027.csv.gz", "u", d, 2026, 2027, True)
                                                   for d in wind.PROBE_DEPS])
    written = {"29": 1.0, "59": 1.0, "13": 1.0, "75": 1.0}
    monkeypatch.setattr(mf, "last_modified", lambda r: written[r.dep])
    db.load("29", {"1": ("A", 48.0, -4.0, 10.0)}, {("1", "2026-12-31"): (30.0, "x", "1", 24),
                                                   ("1", "2027-01-01"): (9.0, "x", "1", 3)})
    assert db.last_day() == "2026-12-31"                                 # three hours are not a day
    assert not wind.due(db, now)
    fresh = datetime(2027, 1, 2, 6, 46, tzinfo=timezone.utc).timestamp()
    written.update({"29": fresh, "59": fresh, "13": fresh})
    assert not wind.due(db, now)                                         # still being written
    written["75"] = fresh
    assert wind.due(db, now)
    db.load("29", {}, {("1", "2027-01-01"): (40.0, "x", "1", 24)})
    assert not wind.due(db, now)                                         # yesterday is in: nothing until tomorrow


def test_unfinished_day_is_not_loaded(tmp_path):
    today = datetime.now(wind.PARIS).date()
    hours = [datetime(today.year, today.month, today.day, tzinfo=timezone.utc) + timedelta(hours=h) for h in range(-30, 3)]
    rows = ["NUM_POSTE;NOM_USUEL;LAT;LON;ALTI;AAAAMMJJHH;FXI;QFXI;HXI"]
    rows += [f"29075001;BREST;48.4;-4.4;94;{t:%Y%m%d%H};40.0;1;{t:%H}00" for t in hours]
    path = tmp_path / "f.csv.gz"
    path.write_bytes(gzip.compress("\n".join(rows).encode()))
    _, days = wind.daily_max(path, wind.HISTORY_FROM)
    assert max(d for _, d in days) == (today - timedelta(days=1)).isoformat()


PLACE = {"address": "10 Rue de Siam 29200 Brest", "lat": "48.3904", "lon": "-4.4861", "dep": "29", "type": "tempete"}


def test_email_me_from_signup_to_admin(fr_client, monkeypatch):  # noqa: F811
    store, cfg = fr_client.app.state.store, fr_client.app.state.cfg
    day = date(2023, 11, 2)
    monkeypatch.setattr(notify, "today", lambda: day)
    r = fr_client.get("/fr/verifier", params={"address": "x", "date": day.isoformat()})
    assert "ne sont pas encore publiées" in r.text and 'action="/fr/verifier/prevenir"' in r.text
    assert "data-check-order" not in r.text                              # nothing to sell on a day without data
    form = PLACE | {"date": day.isoformat(), "email": "a@example.com"}
    assert "valide" in fr_client.post("/fr/verifier/prevenir", data=form | {"email": "nope"}).text
    fr_client.post("/fr/verifier/prevenir", data=form | {"website": "http://spam"})
    assert store.alerts() == []
    old = fr_client.post("/fr/verifier/prevenir", data=form | {"date": "2023-10-01"}, follow_redirects=False)
    assert old.status_code == 303 and store.alerts() == []
    ok = fr_client.post("/fr/verifier/prevenir", data=form)
    assert "a@example.com" in ok.text and "demain matin" in ok.text
    fr_client.post("/fr/verifier/prevenir", data=form)                   # sent twice: one request
    [a] = store.alerts()
    sent = []
    monkeypatch.setattr(mailer, "send_notice", lambda cfg, body, key: (sent.append((body, key)) or True, "id"))
    db = None
    assert notify.send_due(cfg, store, db) == 0                          # the day isn't over
    monkeypatch.setattr(notify, "today", lambda: day + timedelta(days=1))
    full = sds_for(STORM)
    monkeypatch.setattr(checkdata, "complete", lambda sds, d: False)
    assert notify.send_due(cfg, store, db) == 0 and store.alerts()[0]["status"] == "waiting"   # not published yet
    monkeypatch.setattr(checkdata, "complete", lambda sds, d: True)
    monkeypatch.setattr(checkdata, "stations", lambda *x: full)
    assert notify.send_due(cfg, store, db) == 1 and notify.send_due(cfg, store, db) == 0       # once
    body, key = sent[0]
    assert body["to"] == ["a@example.com"] and "2 novembre 2023" in body["subject"] and key == f"alert-{a['id']}"
    assert "Oui : plus de 100 km/h" in body["text"] and f"/fr/alerte/{a['token']}" in body["text"]
    assert "171" not in body["text"] and "Lanveoc" not in body["text"]   # the measured values stay in the report
    # A mail filter that opens the delete link deletes nothing.
    assert fr_client.get(f"/fr/alerte/{a['token']}/stop").status_code == 200 and store.alerts()[0]["email"]
    to = fr_client.get(f"/fr/alerte/{a['token']}", follow_redirects=False).headers["location"]
    assert to.startswith("/fr/verifier?address=10+Rue") and "utm_source=alerte" in to
    store.create_order("fr", email="A@example.com", address="x", loss_date=day.isoformat())
    row = store.alerts()[0]
    assert row["status"] == "sent" and row["level"] == "storm" and row["opened_at"] and row["order"]
    from wxreport.admin import render_admin
    page = render_admin(cfg, store, 30)
    assert 'id="alerts"' in page and "a@example.com" in page and "48.3904" in page and "1 (100%)" in page
    fr_client.post(f"/fr/alerte/{a['token']}/stop")
    gone = store.alerts()[0]
    assert gone["status"] == "cancelled" and gone["email"] == gone["address"] == "" and gone["lat"] is None
    assert fr_client.get("/fr/alerte/nope").status_code == 404


def test_failed_email_is_tried_again_then_reported(tmp_path, monkeypatch):
    st = store_mod.Store(tmp_path / "a.db")
    f = dict(visitor="v", market="fr", lang="en", email="b@example.com", address="x", lat=BREST[0], lon=BREST[1],
             dep="29", day="2023-11-02", kind=None)
    st.add_alert(2, **f)
    st.add_alert(2, **f | {"address": "y"})
    assert st.add_alert(2, **f | {"address": "z"}) is None               # too many open requests
    monkeypatch.setattr(notify, "today", lambda: date(2023, 11, 3))
    monkeypatch.setattr(checkdata, "stations", lambda *a: sds_for(STORM))
    monkeypatch.setattr(mailer, "send_notice", lambda *a, **k: (False, "Resend 500"))
    from types import SimpleNamespace
    cfg = SimpleNamespace(base_url="https://x.test")
    for _ in range(notify.MAX_TRIES):
        assert {a["status"] for a in st.alerts()} == {"waiting"}
        notify.send_due(cfg, st, None)
    assert {(a["status"], a["error"]) for a in st.alerts()} == {("failed", "Resend 500")}
    st.retry_alert(1)
    assert [a["status"] for a in st.alerts()] == ["failed", "waiting"]


def test_banner_says_what_was_issued_or_measured(tmp_path):
    db = wind.WindDB(tmp_path / "w.db")
    today = date(2027, 1, 1)
    assert storm_pages.banner(db, [], today, "", "") == ""
    wind.use_names([{"name": "Eric", "start": date(2026, 12, 30), "end": None}])
    assert storm_pages.banner(db, [], today, "", "") == ""               # a name alone says nothing about a place
    db.load_vigilance("2027-01-01", {"29": (3, 1), "13": (1, 1)})
    b = storm_pages.banner(db, [], today, "29", "Finistère")
    assert "Tempête Eric" in b and "Finistère en vigilance orange vent violent le 1er janvier 2027" in b
    assert "/fr/verifier?date=2027-01-01" in b
    assert "was under an orange wind warning" in storm_pages.banner(db, [], today, "29", "Finistère", "en")
    assert storm_pages.banner(db, [], today, "13", "Bouches-du-Rhône") == ""
    eve = [{"day": "2026-12-31", "n": 8, "top": 30}]                     # measured the day before: the warned day leads
    b = storm_pages.banner(db, eve, today, "29", "Finistère")
    assert "1er janvier 2027" in b and "8 stations" not in b
    db.load("29", {"1": ("A", 48.0, -4.0, 10.0)}, {("1", "2027-01-01"): (35.0, "x", "1", 24)})
    b = storm_pages.banner(db, [{"day": "2027-01-01", "n": 212, "top": 39}], date(2027, 1, 2), "29", "Finistère")
    assert "212 stations" in b and 'href="/fr/tempetes/2027-01-01"' in b
    assert storm_pages.banner(db, [], date(2027, 1, 20), "29", "Finistère") == ""


def test_order_waits_for_the_whole_day(monkeypatch):
    now = datetime.now(timezone.utc)
    day = (now.astimezone(wind.PARIS) - timedelta(days=1)).date()
    ref = mf.FileRef("H_29_latest-2026-2027.csv.gz", "u", "29", 2026, 2027, True)
    monkeypatch.setattr(checkdata, "_files", lambda *a: [ref])
    end = local_day(day, "Europe/Paris").end_utc
    for hours, ok in ((-17, False), (7.7, True)):                        # yesterday morning's file, this morning's
        monkeypatch.setattr(mf, "last_modified", lambda r, h=hours: (end + timedelta(hours=h)).timestamp())
        assert checkdata.published(*BREST, "29", day) is ok
    assert checkdata.published(*BREST, "29", date(2023, 11, 2))

    def down(*a):
        raise requests.ConnectionError("x")
    monkeypatch.setattr(checkdata, "_files", down)
    assert checkdata.published(*BREST, "29", day)


def test_robots_are_not_visitors(fr_client):  # noqa: F811
    seen = lambda: fr_client.app.state.store.stats(1)["counts"].get("page_view", (0, 0))[0]  # noqa: E731
    fr_client.cookies.clear()
    fr_client.get("/fr", headers={"user-agent": "Mozilla/5.0 (compatible; Googlebot/2.1)"})
    fr_client.cookies.clear()
    chrome = {"user-agent": "Mozilla/5.0 Chrome/140", "accept-language": "zh-CN,zh;q=0.9"}
    fr_client.get("/fr", headers=chrome)
    assert seen() == 0
    fr_client.get("/fr", headers=chrome)           # came back with the cookie: a person
    fr_client.cookies.clear()
    fr_client.get("/fr", headers=chrome | {"accept-language": "fr-FR"})
    assert seen() == 2
