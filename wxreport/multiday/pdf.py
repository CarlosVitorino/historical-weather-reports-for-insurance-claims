"""The multi-day report as a PDF, from a Period, in one language and one unit system.

    pdf = render(period, lang="fr", units=METRIC, warnings_read=True)

Pages: the cover with the period at a glance (days over each threshold, totals and extremes), the reference
stations, the day-by-day table, every station's own days, the warnings, the limits and the sources. Deterministic:
the same Period gives the same bytes (wxreport/pdf.py).
"""
from dataclasses import dataclass
from datetime import date, datetime
from zoneinfo import ZoneInfo

from reportlab.platypus import KeepTogether, PageBreak

from .. import DOMAIN
from ..i18n import Messages
from ..pdf import Lockup, P, Spacer, esc, inch, render as render_pdf, table
from ..report.sections import IMPERIAL, Units
from .model import Day, Period, StationDays

WORDS = Messages.load("wxreport.multiday", default="en")
MAX_STATION_PAGES = 4          # stations printed day by day (the nearest that reported)


@dataclass(frozen=True)
class Thresholds:
    """The reference values days are counted against, in SI (mm, °C, m/s). Common values, not contract terms."""
    rain_low: float
    rain_high: float
    frost: float
    gust_low: float
    gust_high: float


# Metric: 1 mm is the usual "rain day", 10 mm a wet day; 60 km/h strong wind, 100 km/h the storm line of French and
# Belgian home policies. Imperial: 0.10 in is the rain-day threshold of US construction contracts, 0.50 in a wet day;
# 40 mph strong wind, 58 mph the NWS severe-thunderstorm wind criterion.
METRIC_THRESHOLDS = Thresholds(1.0, 10.0, 0.0, 60 / 3.6, 100 / 3.6)
IMPERIAL_THRESHOLDS = Thresholds(2.54, 12.7, 0.0, 40 / 2.236936, 58 / 2.236936)


def thresholds(units: Units) -> Thresholds:
    return IMPERIAL_THRESHOLDS if units is IMPERIAL else METRIC_THRESHOLDS


class Format:
    def __init__(self, lang: str, units: Units, tz: str):
        self.t, self.u, self.tz = WORDS(lang), units, ZoneInfo(tz)

    def _num(self, v, digits, unit):
        if v is None:
            return self.t("missing")
        return f"{v:.{digits}f}".replace(".", self.t("decimal")) + (f" {unit}" if unit else "")

    def _q(self, v, spec):
        return self._num(None if v is None else v * spec[0], spec[1], spec[2])

    def distance(self, km):
        return self._q(km, self.u.distance)

    def speed(self, ms):
        return self._q(ms, self.u.speed)

    def precip(self, mm, partial: bool = False):
        v = self._q(mm, self.u.precip)
        return self.t("partial", value=v) if partial and mm is not None else v

    def temp(self, c):
        if c is None:
            return self.t("missing")
        return self._num(c * 9 / 5 + 32, 0, "°F") if self.u.fahrenheit else self._num(c, 1, "°C")

    def direction(self, bearing):
        return self.t("compass").split(",")[int((bearing % 360) / 22.5 + 0.5) % 16]

    def date(self, d: date) -> str:
        return self.t("date", day=d.day, month=self.t("months").split(",")[d.month - 1], year=d.year)

    def short(self, d: date) -> str:
        return self.t("date_short", day=d.day, month=self.t("months_short").split(",")[d.month - 1])

    def weekday(self, d: date) -> str:
        return self.t("weekdays").split(",")[d.weekday()]

    def time(self, t: datetime) -> str:
        return t.astimezone(self.tz).strftime("%H:%M")

    def when(self, t: datetime) -> str:
        local = t.astimezone(self.tz)
        return f"{self.date(local.date())} {local:%H:%M}"

    def period(self, start: date, end: date) -> str:
        n = (end - start).days + 1
        span = self.t("one_day") if n == 1 else self.t("days", n=n)
        return f"{self.t('period', start=self.date(start), end=self.date(end))} ({span})"

    def where(self, s: StationDays) -> str:
        return f"{self.distance(s.distance_km)} {self.direction(s.bearing_deg)}"


def _days_list(f: Format, days: list[date]) -> str:
    if not days:
        return f.t("sum.none")
    shown = ", ".join(f.short(d) for d in days[:12])
    return shown + (" …" if len(days) > 12 else "")


def marks(day_t: Day | None, day_p: Day | None, day_g: Day | None, th: Thresholds, t) -> str:
    out = []
    if day_p and day_p.precip is not None:
        if day_p.precip >= th.rain_high:
            out.append(t("mark.heavy"))
        elif day_p.precip >= th.rain_low:
            out.append(t("mark.rain"))
    if day_t and day_t.tmin is not None and day_t.tmin < th.frost:
        out.append(t("mark.frost"))
    if day_g and day_g.gust is not None:
        if day_g.gust >= th.gust_high:
            out.append(t("mark.storm"))
        elif day_g.gust >= th.gust_low:
            out.append(t("mark.wind"))
    return " · ".join(out)


# -- sections ---------------------------------------------------------------------------------------------------------
def cover(r: Period, f: Format) -> list:
    t = f.t
    rows = [[t("cover.address"), r.place.address]]
    if r.place.matched and r.place.matched != r.place.address:
        rows.append([t("cover.matched"), r.place.matched])
    rows += [[t("cover.period"), f.period(r.start, r.end)],
             [t("cover.days"), t("cover.days_value", n=len(r.dates), tz=r.place.tz)],
             [t("cover.id"), r.report_id]]
    return [Lockup(t("title")), Spacer(1, 10), table(rows, [1.4 * inch, 5.6 * inch], header=False, zebra=False),
            Spacer(1, 6), P(esc(t("cover.intro")), "small")]


def _count(r: Period, st: StationDays, attr: str, test) -> tuple[str, list[date]]:
    by = {d.day: d for d in st.days}
    hits = [d for d in r.dates if by.get(d) and getattr(by[d], attr) is not None and test(getattr(by[d], attr))]
    return str(len(hits)), hits


def summary(r: Period, f: Format, th: Thresholds) -> list:
    t = f.t
    st_t, st_p, st_g = r.nearest_with("tmin"), r.nearest_with("precip"), r.nearest_with("gust")
    rows = [[t("sum.col.what"), t("sum.col.n"), t("sum.col.which")]]
    for label, st, attr, test in (
            (t("sum.rain_low", amount=f.precip(th.rain_low)), st_p, "precip", lambda v: v >= th.rain_low),
            (t("sum.rain_high", amount=f.precip(th.rain_high)), st_p, "precip", lambda v: v >= th.rain_high),
            (t("sum.frost", temp=f.temp(th.frost)), st_t, "tmin", lambda v: v < th.frost),
            (t("sum.gust_low", speed=f.speed(th.gust_low)), st_g, "gust", lambda v: v >= th.gust_low),
            (t("sum.gust_high", speed=f.speed(th.gust_high)), st_g, "gust", lambda v: v >= th.gust_high)):
        if st is None:
            rows.append([label, t("missing"), t("sum.no_data")])
            continue
        n, hits = _count(r, st, attr, test)
        rows.append([label, n, _days_list(f, hits)])
    out = [P(esc(t("sum.heading")), "h1"), table(rows, [2.6 * inch, 0.6 * inch, 3.8 * inch])]
    gaps = []
    for st, attr in ((st_p, "precip"), (st_t, "tmin"), (st_g, "gust")):
        if st is not None:
            missing = sum(1 for d in st.days if getattr(d, attr) is None)
            if missing:
                gaps.append(f"{st.name}: " + t("sum.missing_days", n=missing, total=len(r.dates)))
    out += [P(esc(g), "small") for g in dict.fromkeys(gaps)]

    facts = []
    if st_p:
        vals = [d for d in st_p.days if d.precip is not None]
        total = round(sum(d.precip for d in vals), 2)
        partial = any(d.precip_partial for d in vals) or len(vals) < len(r.dates)
        facts.append([t("sum.total_rain"), f"{f.precip(total, partial)} · {st_p.name}"])
        wet = max(vals, key=lambda d: d.precip)
        facts.append([t("sum.wettest"), t("sum.at", value=f.precip(wet.precip, wet.precip_partial), day=f.date(wet.day))])
    if st_g:
        g = max((d for d in st_g.days if d.gust is not None), key=lambda d: d.gust)
        value = t("sum.at_time", value=f.speed(g.gust), day=f.date(g.day), time=f.time(g.gust_at)) if g.gust_at \
            else t("sum.at", value=f.speed(g.gust), day=f.date(g.day))
        facts.append([t("sum.strongest"), f"{value} · {st_g.name}"])
    if st_t:
        cold = min((d for d in st_t.days if d.tmin is not None), key=lambda d: d.tmin)
        warm = max((d for d in st_t.days if d.tmax is not None), key=lambda d: d.tmax)
        facts.append([t("sum.coldest"), f"{t('sum.at', value=f.temp(cold.tmin), day=f.date(cold.day))} · {st_t.name}"])
        facts.append([t("sum.warmest"), f"{t('sum.at', value=f.temp(warm.tmax), day=f.date(warm.day))} · {st_t.name}"])
    if facts:
        out += [P(esc(t("sum.facts")), "h2"), table(facts, [2.0 * inch, 5.0 * inch], header=False)]
    return out


def references(r: Period, f: Format) -> list:
    t = f.t
    rows = [[t("ref.col.what"), t("ref.col.station"), t("ref.col.where"), t("ref.col.days")]]
    for label, attr in ((t("ref.temp"), "tmin"), (t("ref.precip"), "precip"), (t("ref.gust"), "gust")):
        st = r.nearest_with(attr)
        if st is None:
            rows.append([label, t("sum.no_station"), "", ""])
            continue
        n = sum(1 for d in st.days if getattr(d, attr) is not None)
        rows.append([label, f"{st.name} ({st.network})" if st.network else st.name, f.where(st), f"{n} / {len(r.dates)}"])
    return [P(esc(t("ref.heading")), "h1"), P(esc(t("ref.intro")), "small"),
            table(rows, [1.2 * inch, 3.2 * inch, 1.5 * inch, 1.1 * inch])]


def daily_table(r: Period, f: Format, th: Thresholds) -> list:
    t = f.t
    st_t, st_p, st_g = r.nearest_with("tmin"), r.nearest_with("precip"), r.nearest_with("gust")
    names = {k: (s.name if s else t("daily.none")) for k, s in (("temp", st_t), ("precip", st_p), ("gust", st_g))}
    rows = [[t("daily.col.date"), t("daily.col.low"), t("daily.col.high"), t("daily.col.precip"),
             t("daily.col.gust"), t("daily.col.marks")]]
    by = {k: ({d.day: d for d in s.days} if s else {}) for k, s in (("t", st_t), ("p", st_p), ("g", st_g))}
    for d in r.dates:
        dt, dp, dg = by["t"].get(d), by["p"].get(d), by["g"].get(d)
        gust = t("missing")
        if dg and dg.gust is not None:
            gust = f.speed(dg.gust) + (f" ({f.time(dg.gust_at)})" if dg.gust_at else "")
        rows.append([f"{f.weekday(d)} {f.short(d)}", f.temp(dt.tmin if dt else None), f.temp(dt.tmax if dt else None),
                     f.precip(dp.precip if dp else None, bool(dp and dp.precip_partial)), gust,
                     marks(dt, dp, dg, th, t)])
    return [P(esc(t("daily.heading")), "h1"), P(esc(t("daily.intro", **names)), "small"),
            table(rows, [1.15 * inch, 0.85 * inch, 0.85 * inch, 1.0 * inch, 1.35 * inch, 1.8 * inch])]


def station_pages(r: Period, f: Format) -> list:
    t = f.t
    out = [P(esc(t("stations.heading")), "h1"), P(esc(t("stations.intro")), "small")]
    shown = [s for s in r.stations if s.reported][:MAX_STATION_PAGES]
    if not shown:
        return out + [P(esc(t("stations.none")))]
    for s in shown:
        rows = [[t("daily.col.date"), t("daily.col.low"), t("daily.col.high"), t("daily.col.precip"),
                 t("daily.col.gust"), t("stations.col.wind")]]
        for d in s.days:
            gust = f.speed(d.gust) + (f" ({f.time(d.gust_at)})" if d.gust is not None and d.gust_at else "") \
                if d.gust is not None else t("missing")
            rows.append([f"{f.weekday(d.day)} {f.short(d.day)}", f.temp(d.tmin), f.temp(d.tmax),
                         f.precip(d.precip, d.precip_partial), gust, f.speed(d.wind)])
        title = t("stations.title", name=s.name, distance=f.distance(s.distance_km), direction=f.direction(s.bearing_deg),
                  network=s.network or s.id)
        widths = [1.15 * inch, 0.85 * inch, 0.85 * inch, 1.0 * inch, 1.6 * inch, 1.55 * inch]
        out += [KeepTogether([P(esc(title), "h2"), table(rows, widths, small=True)]), Spacer(1, 4)]
    return out


def warnings(r: Period, f: Format, read: bool) -> list:
    t = f.t
    out = [P(esc(t("warnings.heading")), "h1")]
    if not read:
        return out + [P(esc(t("warnings.not_read")))]
    if not r.warnings:
        return out + [P(esc(t("warnings.none")))]
    rows = [[t("warnings.col.name"), t("warnings.col.issuer"), t("warnings.col.from"), t("warnings.col.to")]]
    rows += [[w.name, w.issuer, f.when(w.start), f.when(w.end)] for w in sorted(r.warnings, key=lambda w: w.start)]
    return [KeepTogether([*out, table(rows, [2.6 * inch, 1.2 * inch, 1.6 * inch, 1.6 * inch], small=True)])]


def limits_and_sources(r: Period, f: Format) -> list:
    t = f.t
    rows = [[t("sources.col.name"), t("sources.col.licence"), t("sources.col.status")]]
    for s in r.sources:
        status = t("sources.ok") if s.status == "ok" else f"{t('unavailable')}{': ' + s.note if s.note else ''}"
        rows.append([s.name, s.licence, status])
    out = [KeepTogether([P(esc(t("limits.heading")), "h1"), P(esc(t("limits.text")))]), Spacer(1, 6),
           KeepTogether([P(esc(t("sources.heading")), "h1"),
                         table(rows, [3.3 * inch, 2.3 * inch, 1.4 * inch], small=True)])]
    if r.notes:
        out.append(P(esc(t("sources.notes", notes=" · ".join(r.notes))), "small"))
    return out


def flowables(r: Period, lang: str, units: Units, warnings_read: bool = True) -> list:
    f, th = Format(lang, units, r.place.tz), thresholds(units)
    return [*cover(r, f), Spacer(1, 8), *summary(r, f, th), Spacer(1, 8), *references(r, f), PageBreak(),
            *daily_table(r, f, th), PageBreak(), *station_pages(r, f), Spacer(1, 8), *warnings(r, f, warnings_read),
            Spacer(1, 8), *limits_and_sources(r, f)]


def render(r: Period, lang: str, units: Units, warnings_read: bool = True) -> bytes:
    t = WORDS(lang)

    def footer(page: int, total: int, report_id: str) -> str:
        return t("footer", product=t("product"), domain=DOMAIN, page=page, total=total, report_id=report_id)
    return render_pdf(flowables(r, lang, units, warnings_read), r.report_id, t("title"), pagesize=units.pagesize,
                      footer=footer, author=t("product"))
