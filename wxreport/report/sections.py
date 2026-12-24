"""The standard report: the sections every market prints the same way, from the common model.

    pdf = render(report, lang="fr", units=METRIC)

The words come from the catalogs in i18n/, the units from the market (IMPERIAL for the US, METRIC elsewhere), so a
new country with a Report adapter gets a complete, sourced report before it has any section of its own.
"""
from dataclasses import dataclass
from datetime import datetime
from zoneinfo import ZoneInfo

from reportlab.lib.pagesizes import A4, LETTER

from .. import DOMAIN
from ..i18n import Messages
from ..pdf import P, Spacer, esc, inch, render as render_pdf, table
from .model import Report

WORDS = Messages.load("wxreport.report", default="en")


@dataclass(frozen=True)
class Units:
    """How one market's readers expect quantities: (factor from SI, digits, unit) per quantity."""
    distance: tuple[float, int, str]     # from km
    speed: tuple[float, int, str]        # from m/s
    precip: tuple[float, int, str]       # from mm
    fahrenheit: bool = False
    pagesize: tuple[float, float] = A4


IMPERIAL = Units((0.621371, 1, "mi"), (2.236936, 0, "mph"), (1 / 25.4, 2, "in"), fahrenheit=True, pagesize=LETTER)
METRIC = Units((1.0, 1, "km"), (3.6, 0, "km/h"), (1.0, 1, "mm"))


class Format:
    """Numbers, dates and directions in one language and unit system."""

    def __init__(self, lang: str, units: Units, tz: str):
        self.t, self.u, self.tz = WORDS(lang), units, ZoneInfo(tz)

    def _num(self, v: float | None, digits: int, unit: str) -> str:
        if v is None:
            return self.t("missing")
        return f"{v:.{digits}f}".replace(".", self.t("decimal")) + (f" {unit}" if unit else "")

    def _q(self, v: float | None, spec: tuple[float, int, str]) -> str:
        return self._num(None if v is None else v * spec[0], spec[1], spec[2])

    def distance(self, km):
        return self._q(km, self.u.distance)

    def speed(self, ms):
        return self._q(ms, self.u.speed)

    def precip(self, mm):
        return self._q(mm, self.u.precip)

    def precip_of(self, s) -> str:
        """A station's day total; marked as a minimum when it leaves out periods the station did not report."""
        v = self.precip(s.precip_mm)
        return self.t("partial", value=v) if s.precip_partial and s.precip_mm is not None else v

    def temp(self, c):
        if c is None:
            return self.t("missing")
        return self._num(c * 9 / 5 + 32, 0, "°F") if self.u.fahrenheit else self._num(c, 1, "°C")

    def direction(self, bearing: float) -> str:
        return self.t("compass").split(",")[int((bearing % 360) / 22.5 + 0.5) % 16]

    def date(self, d) -> str:
        return self.t("date", day=d.day, month=self.t("months").split(",")[d.month - 1], year=d.year)

    def time(self, t: datetime) -> str:
        return t.astimezone(self.tz).strftime("%H:%M")

    def when(self, t: datetime) -> str:
        local = t.astimezone(self.tz)
        return f"{self.date(local)} {local:%H:%M}"


def cover(r: Report, f: Format) -> list:
    t = f.t
    rows = [[t("cover.address"), r.place.address]]
    if r.place.matched and r.place.matched != r.place.address:
        rows.append([t("cover.matched"), r.place.matched])
    rows += [[t("cover.date"), f"{f.date(r.day)} ({t('cover.tz', tz=r.place.tz)})"], [t("cover.id"), r.report_id]]
    return [P(esc(t("title")), "title"), table(rows, [1.6 * inch, 5.4 * inch], header=False, zebra=False)]


def short_answer(r: Report, f: Format) -> list:
    t, lines = f.t, []
    g = r.peak_gust
    if g:
        s, at, ms = g
        lines.append(t("short.gust", speed=f.speed(ms), station=s.name, distance=f.distance(s.distance_km),
                       direction=f.direction(s.bearing_deg), time=f.time(at)))
    else:
        lines.append(t("short.no_gust"))
    rain = next((s for s in r.reporting if s.precip_mm is not None), None)
    if rain:
        lines.append(t("short.precip", station=rain.name, distance=f.distance(rain.distance_km),
                       direction=f.direction(rain.bearing_deg), amount=f.precip_of(rain)))
    else:
        lines.append(t("short.no_precip"))
    warm = next((s for s in r.reporting if s.max_temp), None)
    if warm:
        lines.append(t("short.temp", station=warm.name, low=f.temp(warm.min_temp[1]), high=f.temp(warm.max_temp[1])))
    lines.append(t("short.warnings", n=len(r.warnings)) if r.warnings else t("short.no_warnings"))
    return [P(esc(t("short.heading")), "h1"), *(P(esc(x)) for x in lines)]


def stations(r: Report, f: Format) -> list:
    t = f.t
    out = [P(esc(t("stations.heading")), "h1"), P(esc(t("stations.intro")), "small")]
    if any(s.precip_partial for s in r.stations):
        out.append(P(esc(t("stations.partial")), "small"))
    if not r.stations:
        return out + [P(esc(t("stations.none")))]
    rows = [[t("stations.col.station"), t("stations.col.where"), t("stations.col.gust"), t("stations.col.wind"),
             t("stations.col.temp"), t("stations.col.precip")]]
    for s in r.stations:
        where = f"{f.distance(s.distance_km)} {f.direction(s.bearing_deg)}"
        if s.status != "ok" or not s.hours:
            rows.append([s.name, where, t("unavailable"), "", "", ""])
            continue
        gust = f"{f.speed(s.peak_gust[1])} ({f.time(s.peak_gust[0])})" if s.peak_gust else t("missing")
        wind = max((h.wind_ms for h in s.hours if h.wind_ms is not None), default=None)
        temps = f"{f.temp(s.min_temp[1])} / {f.temp(s.max_temp[1])}" if s.max_temp else t("missing")
        rows.append([s.name, where, gust, f.speed(wind), temps, f.precip_of(s)])
    return out + [table(rows, [2.0 * inch, 1.0 * inch, 1.15 * inch, 0.9 * inch, 1.05 * inch, 0.9 * inch])]


def warnings(r: Report, f: Format) -> list:
    t = f.t
    out = [P(esc(t("warnings.heading")), "h1")]
    if not r.warnings:
        return out + [P(esc(t("warnings.none")))]
    rows = [[t("warnings.col.name"), t("warnings.col.issuer"), t("warnings.col.from"), t("warnings.col.to")]]
    rows += [[w.name, w.issuer, f.when(w.start), f.when(w.end)] for w in r.warnings]
    return out + [table(rows, [2.6 * inch, 1.2 * inch, 1.6 * inch, 1.6 * inch])]


def limits(r: Report, f: Format) -> list:
    return [P(esc(f.t("limits.heading")), "h1"), P(esc(f.t("limits.text")))]


def sources(r: Report, f: Format) -> list:
    t = f.t
    rows = [[t("sources.col.name"), t("sources.col.licence"), t("sources.col.status")]]
    for s in r.sources:
        status = t("sources.ok") if s.status == "ok" else f"{t('unavailable')}{': ' + s.note if s.note else ''}"
        rows.append([s.name, s.licence, status])
    return [P(esc(t("sources.heading")), "h1"), table(rows, [3.3 * inch, 2.3 * inch, 1.4 * inch], small=True)]


SECTIONS = (cover, short_answer, stations, warnings, limits, sources)


def flowables(r: Report, lang: str, units: Units) -> list:
    f = Format(lang, units, r.place.tz)
    out = []
    for section in SECTIONS:
        out += [*section(r, f), Spacer(1, 6)]
    return out


def render(r: Report, lang: str, units: Units) -> bytes:
    t = WORDS(lang)

    def footer(page: int, total: int, report_id: str) -> str:
        return t("footer", product=t("product"), domain=DOMAIN, page=page, total=total, report_id=report_id)
    return render_pdf(flowables(r, lang, units), r.report_id, t("title"), pagesize=units.pagesize,
                      footer=footer, author=t("product"))
