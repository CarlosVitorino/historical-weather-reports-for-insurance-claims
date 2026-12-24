"""The common report model: both markets fill it in SI units, and a source that fails is "unavailable", never zero."""
from datetime import date, datetime, timezone

import pytest

from wxreport import units
from wxreport.markets import MARKETS
from wxreport.markets.fr import standard as fr_standard
from wxreport.markets.us import standard as us_standard
from wxreport.report import sections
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


# -- the standard sections ---------------------------------------------------------------------------------------

def _text(pdf: bytes) -> str:
    from io import BytesIO
    pypdf = pytest.importorskip("pypdf")
    return "\n".join(p.extract_text() for p in pypdf.PdfReader(BytesIO(pdf)).pages)


def test_standard_report_us_in_english_and_imperial(us_ctx):  # noqa: F811
    m = MARKETS["us"]
    rep = m.standard(us_ctx)
    pdf = sections.render(rep, "en", m.units)
    assert pdf == sections.render(m.standard(us_ctx), "en", m.units)          # deterministic
    text = _text(pdf)
    assert "Historical weather report" in text and rep.report_id in text
    assert "Highest gust measured: 70 mph" in text and "4.7 mi WSW" in text
    assert "Tornado Warning" in text and "public domain" in text


def test_standard_report_fr_in_both_languages(fr_ctx):  # noqa: F811
    m = MARKETS["fr"]
    rep = m.standard(fr_ctx)
    fr, en = _text(sections.render(rep, "fr", m.units)), _text(sections.render(rep, "en", m.units))
    assert "Relevé météo historique" in fr and "2 novembre 2023" in fr and "km/h" in fr and "Réf. :" in fr
    assert "PLOUZANE" in fr and "Licence Ouverte" in fr
    assert "Historical weather report" in en and "November 2, 2023" in en and "km/h" in en


def test_format_marks_missing_values():
    f = sections.Format("fr", sections.METRIC, "Europe/Paris")
    assert f.speed(None) == "—" and f.speed(10) == "36 km/h" and f.precip(1.25) == "1,2 mm"
    assert f.direction(225) == "SO" and sections.Format("en", sections.IMPERIAL, "UTC").temp(0) == "32 °F"


def test_precipitation_with_gaps_is_a_minimum(us_ctx):  # noqa: F811
    kbmg = next(s for s in us_standard.build(us_ctx).stations if s.id == us_ctx.primary.station.id)
    assert kbmg.precip_partial                                    # 2 of 24 periods missing
    f = sections.Format("en", sections.IMPERIAL, "UTC")
    assert f.precip_of(kbmg).startswith("at least ")
