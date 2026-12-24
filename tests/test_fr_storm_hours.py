"""Hail report: storm hours from the hourly present-weather code (WW) and the hour-to-hour temperature drop."""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from wxreport.markets.fr import meteofrance as mf, perils


def _ctx(hours):
    sd = mf.StationDay(mf.Station("1", "LYON-ST EXUPERY", 45.7, 5.1, 235, 3.3, 160))
    sd.hours = hours
    return SimpleNamespace(stations=[sd], day_hours=lambda s, o=0: s.hours), sd


def test_spans_and_drop():
    t0 = datetime(2024, 8, 13, 18, tzinfo=timezone.utc)     # 20h00 in Paris (UTC+2)
    ww = [3, 17, 17, 95, 17, 29, 1]
    temps = [34.3, 29.1, 27.6, 27.5, 20.3, 20.1, 20.0]
    hours = [mf.Hour(t=t0 + timedelta(hours=i), temp=temps[i], ww=ww[i]) for i in range(7)]
    ctx, sd = _ctx(hours)
    storm = perils.ww_hours(ctx, sd, perils.THUNDER_WW | perils.HAIL_WW)
    assert perils.spans(storm) == "20h-01h"
    assert perils.ww_hours(ctx, sd, perils.HAIL_WW) == []
    drop, at = perils.temp_drop(ctx, sd)
    assert round(drop, 1) == 7.2 and at.t == t0 + timedelta(hours=4)
    assert perils.storm_summary(ctx)[0] is sd
    hours[4] = mf.Hour(t=hours[4].t, temp=20.3, ww=90)       # hail shower
    assert perils.spans(perils.ww_hours(ctx, sd, perils.HAIL_WW)) == "23h-24h"
