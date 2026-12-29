"""The multi-day report as a PDF, from a Period, in one language and one unit system.

    pdf = render(period, lang="fr", units=METRIC, warnings_read=True)

Pages: the cover with the period at a glance (days over each threshold, totals and extremes), the reference
stations, the day-by-day table, every station's own days, the warnings, the limits and the sources. Deterministic:
the same Period gives the same bytes (wxreport/pdf.py).
"""
from dataclasses import dataclass
from datetime import date, datetime
from zoneinfo import ZoneInfo

from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import KeepTogether, PageBreak, Paragraph, Table, TableStyle

from .. import DOMAIN
from ..i18n import Messages
from ..pdf import RULE, SHADE, STYLES, Lockup, P, Spacer, esc, inch, render as render_pdf, table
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


def mark_keys(day_t: Day | None, day_p: Day | None, day_g: Day | None, th: Thresholds) -> list[str]:
    """The thresholds a day reached: heavy or rain, frost, storm or wind (keys of TAGS and of mark.<key>)."""
    out = []
    if day_p and day_p.precip is not None:
        if day_p.precip >= th.rain_high:
            out.append("heavy")
        elif day_p.precip >= th.rain_low:
            out.append("rain")
    if day_t and day_t.tmin is not None and day_t.tmin < th.frost:
        out.append("frost")
    if day_g and day_g.gust is not None:
        if day_g.gust >= th.gust_high:
            out.append("storm")
        elif day_g.gust >= th.gust_low:
            out.append("wind")
    return out


def marks(day_t: Day | None, day_p: Day | None, day_g: Day | None, th: Thresholds, t) -> str:
    return " · ".join(t(f"mark.{k}") for k in mark_keys(day_t, day_p, day_g, th))


def tags(keys: list[str], t) -> Paragraph:
    """The thresholds as coloured labels, the colours of the table cells."""
    out = "&nbsp; ".join(f'<font backColor="{TAGS[k][0]}" color="{TAGS[k][1]}">&nbsp;{esc(t(f"mark.{k}"))}&nbsp;</font>'
                         for k in keys)
    return Paragraph(out, STYLES["cell"])


# -- sections ---------------------------------------------------------------------------------------------------------
# colours of the day-by-day table and the headline box, the same as the page chart (multiday/chart.py)
C_RAIN, C_RAIN_HEAVY = colors.HexColor("#e7eef6"), colors.HexColor("#c9d8e8")
C_FROST, C_WIND, C_STORM = colors.HexColor("#e3eefa"), colors.HexColor("#fdf0db"), colors.HexColor("#f6d9d4")
INK_RAIN, INK_FROST, INK_WIND, INK_STORM = "#123a63", "#2d5f9a", "#8a5a10", "#8a2a1d"
BAR_STORM, BAR_WIND, BAR_CALM = colors.HexColor("#a33a2b"), colors.HexColor("#e39a2d"), colors.HexColor("#1f4e79")
TAGS = {"rain": ("#e7eef6", INK_RAIN), "heavy": ("#c9d8e8", INK_RAIN), "frost": ("#e3eefa", INK_FROST),
        "wind": ("#fdf0db", INK_WIND), "storm": ("#f6d9d4", INK_STORM)}

_HEAD = ParagraphStyle("md_head", parent=STYLES["body"], fontName="Helvetica-Bold", fontSize=12.5, leading=16)
_SUB = ParagraphStyle("md_sub", parent=STYLES["body"], fontSize=8.6, leading=12)
_LBL = ParagraphStyle("md_lbl", parent=STYLES["small"], fontSize=6.4, leading=8)
_VAL = ParagraphStyle("md_val", parent=STYLES["body"], fontName="Helvetica-Bold", fontSize=15, leading=18)
_DET = ParagraphStyle("md_det", parent=STYLES["small"], fontSize=6.8, leading=8.4)


def cover(r: Period, f: Format) -> list:
    t = f.t
    out = [Lockup(t("title")), Spacer(1, 6), P(esc(t("cover.ref", id=r.report_id)), "small"), Spacer(1, 10),
           P(esc(r.place.address), "big"),
           P(t("cover.dateline", period=f"<b>{esc(f.period(r.start, r.end))}</b>", tz=esc(r.place.tz)), "body")]
    if r.place.matched and r.place.matched != r.place.address:
        out.append(P(esc(t("cover.located", address=r.place.matched)), "small"))
    return out + [Spacer(1, 6)]


def headline(r: Period, f: Format, th: Thresholds) -> Table:
    """The period in two lines, like the single-day report's verdict: the strongest gust against the storm line,
    then rain and frost days. The bar colour follows the strongest gust."""
    t = f.t
    st_t, st_p, st_g = r.nearest_with("tmin"), r.nearest_with("precip"), r.nearest_with("gust")
    n = len(r.dates)
    bar, head = BAR_CALM, t("head.no_gust")
    if st_g:
        days = [d for d in st_g.days if d.gust is not None]
        g = max(days, key=lambda d: d.gust)
        storm = sum(1 for d in days if d.gust >= th.gust_high)
        windy = sum(1 for d in days if d.gust >= th.gust_low)
        when = t("sum.at_time", value=f.speed(g.gust), day=f.date(g.day), time=f.time(g.gust_at)) if g.gust_at \
            else t("sum.at", value=f.speed(g.gust), day=f.date(g.day))
        if storm:
            bar, head = BAR_STORM, t("head.storm", n=storm, speed=f.speed(th.gust_high), value=when)
        elif windy:
            bar, head = BAR_WIND, t("head.wind", n=windy, speed=f.speed(th.gust_low), value=when)
        else:
            head = t("head.calm", speed=f.speed(th.gust_low), value=when)
    sub = []
    if st_g:
        sub.append(t("head.station", station=esc(st_g.name), where=f.where(st_g)))
    if st_p:
        vals = [d for d in st_p.days if d.precip is not None]
        wet = sum(1 for d in vals if d.precip >= th.rain_low)
        total = round(sum(d.precip for d in vals), 2)
        partial = any(d.precip_partial for d in vals) or len(vals) < n
        sub.append(t("head.rain", n=wet, total_days=n, amount=f.precip(th.rain_low), sum=f.precip(total, partial)))
    if st_t:
        frost = sum(1 for d in st_t.days if d.tmin is not None and d.tmin < th.frost)
        sub.append(t("head.frost", n=frost, temp=f.temp(th.frost)) if frost else t("head.no_frost", temp=f.temp(th.frost)))
    sub.append(f'<font color="#5b6675">{esc(t("head.note"))}</font>')
    w = 7.0 * inch
    box = Table([[Paragraph(esc(head), _HEAD)], [Paragraph(" ".join(sub), _SUB)]], colWidths=[w])
    box.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), SHADE), ("LINEBEFORE", (0, 0), (0, -1), 4, bar),
                             ("LEFTPADDING", (0, 0), (-1, -1), 11), ("RIGHTPADDING", (0, 0), (-1, -1), 9),
                             ("TOPPADDING", (0, 0), (-1, 0), 7), ("BOTTOMPADDING", (0, -1), (-1, -1), 7)]))
    return box


def tiles(r: Period, f: Format, th: Thresholds) -> Table:
    t = f.t
    st_t, st_p, st_g = r.nearest_with("tmin"), r.nearest_with("precip"), r.nearest_with("gust")
    n = len(r.dates)
    none = (t("missing"), t("sum.no_data"))
    cells = []
    if st_p:
        vals = [d for d in st_p.days if d.precip is not None]
        total = round(sum(d.precip for d in vals), 2)
        partial = any(d.precip_partial for d in vals) or len(vals) < n
        cells.append((t("tile.rain"), f.precip(total, partial), st_p.name))
        cells.append((t("tile.rain_days", amount=f.precip(th.rain_low)),
                      t("tile.of", n=sum(1 for d in vals if d.precip >= th.rain_low), total=n), st_p.name))
    else:
        cells += [(t("tile.rain"), *none), (t("tile.rain_days", amount=f.precip(th.rain_low)), *none)]
    if st_g:
        g = max((d for d in st_g.days if d.gust is not None), key=lambda d: d.gust)
        cells.append((t("tile.gust"), f.speed(g.gust), f"{f.short(g.day)} · {st_g.name}"))
    else:
        cells.append((t("tile.gust"), *none))
    if st_t:
        lo = min(d.tmin for d in st_t.days if d.tmin is not None)
        hi = max(d.tmax for d in st_t.days if d.tmax is not None)
        cells.append((t("tile.temp"), f"{f.temp(lo)} / {f.temp(hi)}", st_t.name))
    else:
        cells.append((t("tile.temp"), *none))
    row = [[Paragraph(esc(a.upper()), _LBL), Paragraph(esc(b), _VAL), Paragraph(esc(c), _DET)] for a, b, c in cells]
    tb = Table([row], colWidths=[7.0 * inch / 4] * 4, hAlign="LEFT")
    tb.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("BOX", (0, 0), (-1, -1), 0.6, RULE),
                            ("LINEBEFORE", (1, 0), (-1, -1), 0.6, RULE),
                            ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                            ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, -1), (-1, -1), 8)]))
    return tb


def chart(r: Period, f: Format, th: Thresholds) -> list:
    from .chart import PeriodChart
    return [KeepTogether([P(esc(f.t("chart.heading")), "h2"), PeriodChart(r, f, th, 7.0 * inch), Spacer(1, 4),
                          P(f"<i>{esc(f.t('cover.p1_note'))}</i>", "small")])]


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
    return [KeepTogether([P(esc(t("ref.heading")), "h1"), P(esc(t("ref.intro")), "small"),
                          table(rows, [1.2 * inch, 3.2 * inch, 1.5 * inch, 1.1 * inch])])]


def daily_table(r: Period, f: Format, th: Thresholds) -> list:
    t = f.t
    st_t, st_p, st_g = r.nearest_with("tmin"), r.nearest_with("precip"), r.nearest_with("gust")
    names = {k: (s.name if s else t("daily.none")) for k, s in (("temp", st_t), ("precip", st_p), ("gust", st_g))}
    rows = [[t("daily.col.date"), t("daily.col.low"), t("daily.col.high"), t("daily.col.precip"),
             t("daily.col.gust"), t("daily.col.marks")]]
    by = {k: ({d.day: d for d in s.days} if s else {}) for k, s in (("t", st_t), ("p", st_p), ("g", st_g))}
    style = []

    def ink(text: str, colour: str, bold: bool = False) -> Paragraph:
        body = f"<b>{esc(text)}</b>" if bold else esc(text)
        return Paragraph(f'<font color="{colour}">{body}</font>', STYLES["cell"])

    for i, d in enumerate(r.dates, start=1):
        dt, dp, dg = by["t"].get(d), by["p"].get(d), by["g"].get(d)
        keys = mark_keys(dt, dp, dg, th)
        low = f.temp(dt.tmin if dt else None)
        if "frost" in keys:
            low = ink(low, INK_FROST, True)
            style.append(("BACKGROUND", (1, i), (1, i), C_FROST))
        rain = f.precip(dp.precip if dp else None, bool(dp and dp.precip_partial))
        if "heavy" in keys or "rain" in keys:
            rain = ink(rain, INK_RAIN, "heavy" in keys)
            style.append(("BACKGROUND", (3, i), (3, i), C_RAIN_HEAVY if "heavy" in keys else C_RAIN))
        gust = t("missing")
        if dg and dg.gust is not None:
            gust = f.speed(dg.gust) + (f" ({f.time(dg.gust_at)})" if dg.gust_at else "")
            if "storm" in keys or "wind" in keys:
                gust = ink(gust, INK_STORM if "storm" in keys else INK_WIND, "storm" in keys)
                style.append(("BACKGROUND", (4, i), (4, i), C_STORM if "storm" in keys else C_WIND))
        weekend = d.weekday() >= 5
        rows.append([ink(f"{f.weekday(d)} {f.short(d)}", "#5b6675" if weekend else "#1b2430"), low,
                     f.temp(dt.tmax if dt else None), rain, gust, tags(keys, t)])
    tb = table(rows, [1.0 * inch, 0.85 * inch, 0.85 * inch, 1.0 * inch, 1.35 * inch, 1.95 * inch], zebra=False)
    tb.setStyle(TableStyle(style + [("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
    legend = "&nbsp;&nbsp; ".join(
        f'<font backColor="{TAGS[k][0]}" color="{TAGS[k][1]}">&nbsp;{esc(t(f"mark.{k}"))}&nbsp;</font> {esc(rule)}'
        for k, rule in (("rain", f"≥ {f.precip(th.rain_low)}"), ("heavy", f"≥ {f.precip(th.rain_high)}"),
                        ("frost", f"< {f.temp(th.frost)}"), ("wind", f"≥ {f.speed(th.gust_low)}"),
                        ("storm", f"≥ {f.speed(th.gust_high)}")))
    return [P(esc(t("daily.heading")), "h1"), P(esc(t("daily.intro", **names)), "small"), Spacer(1, 3),
            Paragraph(legend, STYLES["small"]), Spacer(1, 5), tb]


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
    return [*cover(r, f), headline(r, f, th), Spacer(1, 8), tiles(r, f, th), Spacer(1, 6), *chart(r, f, th),
            PageBreak(), *daily_table(r, f, th), Spacer(1, 8), *summary(r, f, th), Spacer(1, 8), *references(r, f),
            Spacer(1, 8), *station_pages(r, f), Spacer(1, 8), *warnings(r, f, warnings_read), Spacer(1, 8),
            *limits_and_sources(r, f)]


def render(r: Period, lang: str, units: Units, warnings_read: bool = True) -> bytes:
    t = WORDS(lang)

    def footer(page: int, total: int, report_id: str) -> str:
        return t("footer", product=t("product"), domain=DOMAIN, page=page, total=total, report_id=report_id)
    return render_pdf(flowables(r, lang, units, warnings_read), r.report_id, t("title"), pagesize=units.pagesize,
                      footer=footer, author=t("product"))
