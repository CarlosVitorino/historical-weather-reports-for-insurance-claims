"""Closed stations (no GHCNh file for the year) don't use up the nearest stations tried. In big cities the station
list's nearest entries are often long-closed city offices: Washington DC's eight nearest have no 2026 file, and the
airport is ninth."""
from datetime import date
from types import SimpleNamespace

from wxreport.markets.us import checkdata
from wxreport.markets.us.sources import ghcnh
from wxreport.timewin import local_day

DAY = date(2026, 6, 15)
CLOSED = [f"USP0000000{i}" for i in range(9)]      # nearest first, no file for 2026
OPEN = ["USW00013743", "USW00000358", "USW00013705", "USW00093721"]


def stations(ids):
    return [ghcnh.Station(sid, sid, 38.9, -77.0, None, "DC", "", 0.5 + i, 0) for i, sid in enumerate(ids)]


def test_report_skips_closed_stations(monkeypatch):
    w = local_day(DAY, "America/New_York")
    monkeypatch.setattr(ghcnh, "nearest_stations", lambda snap, lat, lon: stations(CLOSED + OPEN))
    monkeypatch.setattr(ghcnh, "parse_psv", lambda body, window, **kw: [SimpleNamespace(t=w.start_utc)])
    fetched = []

    class Snap:
        def fetch(self, name, url, missing_ok=False):
            fetched.append(name)
            return b"data" if any(s in name for s in OPEN) else None

    days, note = ghcnh.collect(Snap(), 38.9, -77.0, w)
    assert note is None
    assert [d.station.id for d in days] == OPEN[:ghcnh.MAX_STATIONS]
    assert len(fetched) == len(CLOSED) + ghcnh.MAX_STATIONS


def test_free_check_skips_closed_stations(monkeypatch, tmp_path):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    (tmp_path / "cache" / "ghcnh").mkdir(parents=True)
    (tmp_path / "cache" / "ghcnh" / "ghcnh-station-list.csv").write_text("list")
    monkeypatch.setattr(ghcnh, "stations_near", lambda text, lat, lon: stations(CLOSED + OPEN))
    monkeypatch.setattr(checkdata, "_extract", lambda st, day, w: "HEADER\nrow\n" if st.id in OPEN else "")
    monkeypatch.setattr(ghcnh, "parse_psv", lambda body, w, **kw: [SimpleNamespace(t=w.start_utc)])
    sds = checkdata.stations(38.9, -77.0, "America/New_York", DAY)
    assert [s.station.id for s in sds] == OPEN[:checkdata.MAX_STATIONS]


def test_free_check_still_reports_noaa_down(monkeypatch):
    import pytest
    import requests
    from wxreport.snapshot import SourceUnavailable

    def down(st, day, w):
        raise requests.ConnectionError("down")
    monkeypatch.setattr(checkdata, "candidates", lambda lat, lon: stations(OPEN))
    monkeypatch.setattr(checkdata, "_extract", down)
    with pytest.raises(SourceUnavailable):
        checkdata.stations(38.9, -77.0, "America/New_York", DAY)
