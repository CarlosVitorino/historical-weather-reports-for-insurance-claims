import gzip
import hashlib
import json
from datetime import datetime, timezone

import pytest

from wxreport import archive
from wxreport.archive import aemet, http, ipma, meteoswiss, metoffice
from wxreport.archive.store import Archive, ArchiveError

NOW = datetime(2027, 6, 10, 12, 0, tzinfo=timezone.utc)


class FakeWeb:
    """Routes URLs to canned answers and records the calls."""

    def __init__(self, routes):
        self.routes, self.calls = routes, []

    def get(self, url, headers=None, params=None, timeout=120):
        self.calls.append((url, params, headers or {}))
        for prefix, answer in self.routes.items():
            if url.startswith(prefix):
                status, body = answer(url, params) if callable(answer) else answer
                return http.Response(status, body, url)
        return http.Response(404, b"not found", url)


@pytest.fixture
def web(monkeypatch):
    def install(routes):
        fake = FakeWeb(routes)
        monkeypatch.setattr(http, "get", fake.get)
        return fake
    return install


def manifest_lines(root):
    return [json.loads(line) for m in root.rglob("manifest.jsonl") for line in m.read_text().splitlines()]


def test_save_keeps_raw_bytes_hash_and_skips_repeats(tmp_path):
    arc = Archive(tmp_path, "pt")
    body = b'{"a": 1}'
    p = arc.save("hourly", "observations", "https://x/obs.json", body, NOW)
    assert p.name == "120000Z-observations.json.gz" and "pt/hourly/2027/06/10" in str(p)
    assert gzip.decompress(p.read_bytes()) == body
    assert arc.save("hourly", "observations", "https://x/obs.json", body, NOW) is None   # unchanged
    (line,) = manifest_lines(tmp_path)
    assert line["sha256"] == hashlib.sha256(body).hexdigest() and line["bytes"] == len(body)
    assert line["url"] == "https://x/obs.json" and line["retrieved_at"] == NOW.isoformat()
    # the dedupe survives a restart
    assert Archive(tmp_path, "pt").save("hourly", "observations", "u", body, NOW) is None


def test_enabled_countries():
    assert archive.enabled_countries("ES, ch,,es") == ["es", "ch"]
    assert archive.enabled_countries("") == []
    with pytest.raises(ValueError):
        archive.enabled_countries("de")


def test_ipma_saves_both_files_once(tmp_path, web):
    fake = web({ipma.BASE: (200, b'{"2027-06-10T11:00": {}}')})
    assert archive.run_once(tmp_path, "pt", NOW) == 2
    assert archive.run_once(tmp_path, "pt", NOW) == 0
    assert len(fake.calls) == 4
    st = archive.status(tmp_path)
    pt = next(r for r in st if r["country"] == "pt")
    assert pt["files"] == 2 and pt["last_ok"] and not pt["last_error"]


def test_ipma_error_is_recorded(tmp_path, web):
    web({ipma.BASE: (503, b"down")})
    with pytest.raises(ArchiveError):
        archive.run_once(tmp_path, "pt", NOW)
    pt = next(r for r in archive.status(tmp_path) if r["country"] == "pt")
    assert "HTTP 503" in pt["last_error"]


def test_aemet_needs_key_then_follows_datos(tmp_path, web, monkeypatch):
    monkeypatch.delenv("AEMET_API_KEY", raising=False)
    with pytest.raises(ArchiveError, match="AEMET_API_KEY"):
        archive.run_once(tmp_path, "es", NOW)
    monkeypatch.setenv("AEMET_API_KEY", "k")
    meta = json.dumps({"estado": 200, "datos": "https://opendata.aemet.es/opendata/sh/abc"}).encode()
    fake = web({aemet.API: (200, meta), "https://opendata.aemet.es/opendata/sh/": (200, b'[{"idema": "3195"}]')})
    assert archive.run_once(tmp_path, "es", NOW) == 2
    assert fake.calls[0][2]["api_key"] == "k"


def test_aemet_refusal(tmp_path, web, monkeypatch):
    monkeypatch.setenv("AEMET_API_KEY", "k")
    web({aemet.API: (200, json.dumps({"estado": 401, "descripcion": "API key invalido"}).encode())})
    with pytest.raises(ArchiveError, match="invalido"):
        archive.run_once(tmp_path, "es", NOW)


def stac_page(day="20270609", body=b"HDF"):
    sha = hashlib.sha256(body).hexdigest()
    asset = {"href": f"https://data.geo.admin.ch/ch.meteoschweiz.ogd-radar-hail/{day}-ch/bzc271600000vl.845.h5",
             "file:checksum": "1220" + sha}
    return json.dumps({"features": [{"id": f"{day}-ch", "assets": {"bzc271600000vl.845.h5": asset}}],
                       "links": []}).encode()


def test_meteoswiss_saves_hail_files_once_and_checks_checksums(tmp_path, web):
    web({meteoswiss.COLLECTION: (200, stac_page()),
         "https://data.geo.admin.ch/ch.meteoschweiz.ogd-radar-hail/": (200, b"HDF")})
    assert archive.run_once(tmp_path, "ch", NOW) == 1
    saved = list((tmp_path / "archive/ch/hail/2027/06/09").glob("*.h5"))
    assert [p.read_bytes() for p in saved] == [b"HDF"]
    assert archive.run_once(tmp_path, "ch", NOW) == 0

    web({meteoswiss.COLLECTION: (200, stac_page(body=b"NEW")),
         "https://data.geo.admin.ch/ch.meteoschweiz.ogd-radar-hail/": (200, b"TAMPERED")})
    with pytest.raises(ArchiveError, match="checksum"):
        archive.run_once(tmp_path, "ch", NOW)


def test_meteoswiss_skips_winter(tmp_path, web):
    fake = web({})
    assert archive.run_once(tmp_path, "ch", datetime(2027, 1, 5, tzinfo=timezone.utc)) == 0
    assert fake.calls == []
    web({meteoswiss.COLLECTION: (200, stac_page(day="20261010"))})
    assert archive.run_once(tmp_path, "ch", datetime(2026, 10, 12, tzinfo=timezone.utc)) == 0


def test_metoffice_discovers_sites_then_saves_them_within_quota(tmp_path, web, monkeypatch):
    monkeypatch.setenv("METOFFICE_API_KEY", "k")
    monkeypatch.setattr(metoffice, "DAILY_CALLS", 5)

    def nearest(url, params):
        return 200, json.dumps([{"geohash": f"gh{int(params['lon'] * 100)}", "area": "Somewhere"}]).encode()

    fake = web({f"{metoffice.API}/nearest": nearest, f"{metoffice.API}/gh": (200, b'[{"wind_gust": 40}]')})
    assert archive.run_once(tmp_path, "uk", NOW) == 0          # day 1: five discovery calls, nothing known yet
    assert len(fake.calls) == 5 and fake.calls[0][2]["apikey"] == "k"
    assert archive.run_once(tmp_path, "uk", NOW) == 0          # same day: quota spent, no call
    assert len(fake.calls) == 5
    sites = Archive(tmp_path, "uk").state["uk"]["sites"]
    assert len(sites) == 5

    tomorrow = NOW.replace(day=11)
    assert archive.run_once(tmp_path, "uk", tomorrow) == 5     # day 2: every known site saved first
    assert all("/nearest" not in c[0] for c in fake.calls[5:])


def test_metoffice_drops_a_closed_site(tmp_path, web, monkeypatch):
    monkeypatch.setenv("METOFFICE_API_KEY", "k")
    arc = Archive(tmp_path, "uk")
    arc.state["uk"] = {"sites": {"gone1": {}}, "grid_done_on": NOW.strftime("%Y-%m-%d")}
    arc.save_state()
    web({})
    archive.run_once(tmp_path, "uk", NOW)
    assert Archive(tmp_path, "uk").state["uk"]["sites"] == {}


def test_metoffice_grid_covers_the_uk():
    pts = metoffice.grid()
    assert 1000 < len(pts) < 1300
    assert any(abs(lat - 51.5) < 0.2 and abs(lon + 0.1) < 0.25 for lat, lon in pts)      # London
    assert any(abs(lat - 54.6) < 0.2 and abs(lon + 5.9) < 0.25 for lat, lon in pts)      # Belfast
