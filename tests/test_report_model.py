"""The common report model: both markets fill it in SI units, and a source that fails is "unavailable", never zero."""
from datetime import date, datetime, timezone

from wxreport import units
from wxreport.markets.fr import standard as fr_standard
from wxreport.markets.us import standard as us_standard
from wxreport.report.model import Hour, Place, Station
from wxreport.report.sources import read_all
from wxreport.snapshot import SourceUnavailable

from test_fixture_report import ctx as us_ctx  # noqa: F401  (pytest fixture)
from test_fr_report import ctx as fr_ctx, no_map_tiles  # noqa: F401  (pytest fixtures)

UTC = timezone.utc
PLACE = Place("1 Main St", None, 39.0, -86.5, "America/Indiana/Indianapolis")


def test_station_peaks_and_missing_precipitation():
    t1, t2 = datetime(2026, 2, 1, 1, tzinfo=UTC), datetime(2026, 2, 1, 2, tzinfo=UTC)
    s = Station("X", "X", 0, 0, 3.0, 90, hours=[Hour(t1, temp_c=2, gust_ms=10), Hour(t2, temp_c=-1, gust_ms=None)])
    assert s.peak_gust == (t1, 10) and s.max_temp == (t1, 2) and s.min_temp == (t2, -1)
    assert s.precip_mm is None                         # nothing reported is not zero
    s.hours.append(Hour(t2, precip_mm=0.0))
    assert s.precip_mm == 0.0


class Ok:
    name, licence, url = "ok", "public", ""

    def read(self, place, day, snap):
        return [1]


class Down(Ok):
    name = "down"

    def read(self, place, day, snap):
        raise SourceUnavailable("HTTP 503")


def test_read_all_marks_failures_unavailable():
    r = read_all([Ok(), Down()], PLACE, date(2026, 2, 1), snap=None)
    assert r.results == {"ok": [1], "down": None}
    assert r.ok("ok") and not r.ok("down")
    assert [(n.name, n.status, n.note) for n in r.notes] == [("ok", "ok", ""), ("down", "unavailable", "HTTP 503")]


def test_us_report_in_the_common_model(us_ctx):  # noqa: F811
    rep = us_standard.build(us_ctx)
    assert rep.market == "us" and rep.report_id == us_ctx.report_id and rep.day == us_ctx.day.day
    kbmg = next(s for s in rep.stations if s.id == us_ctx.primary.station.id)
    assert round(kbmg.distance_km / 1.609344, 1) == 4.7          # 4.7 mi, now in km
    t, ms = kbmg.peak_gust                                        # the 70 mph PK WND remark is kept
    assert round(units.mph(ms)) == 70 and t.strftime("%H:%M") == "00:01"
    total = us_ctx.primary.precipitation(us_ctx.day)[0]
    assert kbmg.precip_mm == total                                # the station's own total, not a sum of running totals
    assert {w.name for w in rep.warnings} == {w.name for w in us_ctx.warnings}
    assert all(s.status == "ok" for s in rep.sources) and len(rep.sources) == 4


def test_fr_report_in_the_common_model(fr_ctx):  # noqa: F811
    rep = fr_standard.build(fr_ctx)
    assert rep.market == "fr" and rep.report_id.startswith("WEF-")
    assert [s.name for s in rep.stations][:2] == ["PLOUZANE", "BREST-GUIPAVAS"]
    plouzane = rep.stations[0]
    assert round(plouzane.peak_gust[1] * 3.6) == 130 and len(plouzane.hours) == 24
    s, t, ms = rep.peak_gust                                      # the highest of all stations, with its station
    assert ms == max(st.peak_gust[1] for st in rep.reporting if st.peak_gust) and s.peak_gust == (t, ms)
    assert all(n.licence.startswith("Licence Ouverte") for n in rep.sources)
