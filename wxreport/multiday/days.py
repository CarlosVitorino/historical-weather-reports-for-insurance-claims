"""From a station's observations to one row per local day.

    days = daily(hours, dates, tz)                 # hours: wxreport.report.model.Hour, oldest first
    days = daily(hours, dates, tz, precip=fn)      # fn(date) → (mm or None, partial): the network's own day totals

An observation belongs to the local day its period ends in, the way hourly amounts are published (an amount stamped
00:00 is the last hour of the day before). Rain from hourly amounts is a minimum when hours are missing.
"""
from collections import defaultdict
from collections.abc import Callable
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from ..report.model import Hour
from ..timewin import local_day
from .model import Day


def local_date(t: datetime, tz: ZoneInfo) -> date:
    return (t - timedelta(seconds=1)).astimezone(tz).date()


def daily(hours: list[Hour], dates: list[date], tz_name: str,
          precip: Callable[[date], tuple[float | None, bool]] | None = None) -> list[Day]:
    tz = ZoneInfo(tz_name)
    by_day: dict[date, list[Hour]] = defaultdict(list)
    for h in hours:
        by_day[local_date(h.t, tz)].append(h)
    out = []
    for d in dates:
        rows = by_day.get(d, [])

        def pick(attr, fn):
            v = [getattr(h, attr) for h in rows if getattr(h, attr) is not None]
            return fn(v) if v else None
        gusts = [h for h in rows if h.gust_ms is not None]
        top = max(gusts, key=lambda h: (h.gust_ms, -h.t.timestamp())) if gusts else None
        if precip is not None:
            amount, partial = precip(d)
        else:
            amounts = [h.precip_mm for h in rows if h.precip_mm is not None]
            amount = round(sum(amounts), 2) if amounts else None
            expected = local_day(d, tz_name).hours
            partial = amount is not None and len(amounts) < expected
        out.append(Day(d, len(rows), pick("temp_c", min), pick("temp_c", max), top.gust_ms if top else None,
                       top.t if top else None, pick("wind_ms", max), amount, partial))
    return out
