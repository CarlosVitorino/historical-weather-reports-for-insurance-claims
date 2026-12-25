"""Numbers, dates, times, units and directions in each of Belgium's three report languages."""
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from . import TZ, words

BRUSSELS = ZoneInfo(TZ)


class Fmt:
    def __init__(self, lang: str):
        self.lang, self.t = lang, words(lang)
        self.speed_unit = "km/u" if lang == "nl" else "km/h"

    def num(self, v: float | None, digits: int = 0) -> str:
        if v is None:
            return self.t("missing")
        return f"{v:.{digits}f}".replace(".", self.t("decimal"))

    def kmh(self, ms: float | None, at_least: bool = False) -> str:
        if ms is None:
            return self.t("missing")
        s = f"{int(round(ms * 3.6))} {self.speed_unit}"
        return self.t("at_least", value=s) if at_least else s

    def kmh_value(self, v: int) -> str:
        return f"{v} {self.speed_unit}"

    def mm(self, v: float | None) -> str:
        return self.t("missing") if v is None else f"{self.num(v, 1)} mm"

    def temp(self, v: float | None) -> str:
        return self.t("missing") if v is None else f"{self.num(v, 1)} °C"

    def km(self, v: float) -> str:
        return f"{self.num(v, 1)} km"

    def direction(self, bearing: float | None) -> str:
        if bearing is None:
            return self.t("missing")
        return self.t("compass").split(",")[int((bearing % 360) / 22.5 + 0.5) % 16]

    def where(self, st) -> str:
        return self.t("where", distance=self.km(st.distance_km), direction=self.direction(st.bearing))

    def date(self, d: date) -> str:
        return self.t("date", day=d.day, month=self.t("months").split(",")[d.month - 1], year=d.year)

    def date_long(self, d: date) -> str:
        return self.t("date_long", weekday=self.t("weekdays").split(",")[d.weekday()], day=d.day,
                      month=self.t("months").split(",")[d.month - 1], year=d.year)

    def day_month(self, d: date) -> str:
        return f"{d.day:02d}/{d.month:02d}"

    def time(self, t: datetime) -> str:
        lt = t.astimezone(BRUSSELS)
        return self.t("time", h=f"{lt.hour:02d}", m=f"{lt.minute:02d}")

    def hour_range(self, end: datetime) -> str:
        """The hour that ends at `end`, as '14h-15h' / '14-15 u' / '14:00-15:00'."""
        b = end.astimezone(BRUSSELS)
        a = (end - timedelta(hours=1)).astimezone(BRUSSELS)
        return self.t("hour_range", a=f"{a.hour:02d}", b=f"{24 if b.hour == 0 else b.hour:02d}")

    def obs_time(self, o) -> str:
        """When a gust was measured: to the 10 minutes (AWS) or the hour it falls in (SYNOP)."""
        return self.hour_range(o.t) if (o.minutes or 0) >= 60 else self.time(o.t)

    def offset(self, d: date) -> str:
        off = datetime(d.year, d.month, d.day, 12, tzinfo=BRUSSELS).utcoffset()
        return f"UTC+{int(off.total_seconds() // 3600)}"
