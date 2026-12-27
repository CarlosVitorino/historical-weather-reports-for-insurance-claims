"""Hour-by-hour figures for the French report: stacked panels sharing a Paris-time axis.

day_chart: the day (gusts, rain at the address, temperature) for the full report.
week_chart: the week before the date (temperature, hours at or below 0 °C shaded) for frozen pipes.
road_chart: the day (visibility, rain, air and road temperature) for road accidents.
Each panel names its source. Missing hours stay gaps: nothing is drawn where nothing was measured.
"""
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from math import ceil

from reportlab.lib import colors
from reportlab.platypus import Flowable

from ...pdf import ACCENT, INK, MUTED, RULE
from . import THRESHOLDS_KMH
from .fmt import PARIS, kmh, station_label

STRONG = colors.HexColor("#a33a2b")
RAIN = colors.HexColor("#3b7dd8")
WARM = colors.HexColor("#c2571a")
FROST = colors.HexColor("#d6e6f7")
LIGHT = colors.HexColor("#8fa7c2")
LEFT, RIGHT = 74, 10
GAP, AXIS_H = 14, 16


def _nice(v: float, steps=(1, 2, 2.5, 5, 10)) -> float:
    m = 1.0
    while v > 10 * m:
        m *= 10
    while v < m and m > 0.01:
        m /= 10
    for s in steps:
        if v <= s * m:
            return s * m
    return 10 * m


def _axis(top: float, ticks: int) -> tuple[float, float]:
    """(axis maximum, tick step): a round step, and the smallest multiple of it at or above top."""
    step = _nice(top / ticks)
    return step * ceil(top / step - 1e-9), step


STORM = colors.Color(0.55, 0.42, 0.75, alpha=0.18)     # thunderstorm hours


@dataclass
class Series:
    pts: list            # [(hour end, value or None)]
    colour: object = ACCENT
    bars: bool = False
    width: float = 1.3
    dots: bool = True


@dataclass
class Panel:
    title: str
    source: list[str]
    series: list[Series]
    floor_zero: bool = True       # axis starts at 0 (wind, rain); else fitted (temperature)
    rules: list = field(default_factory=list)   # [(value, label, colour)]
    shade_below: float | None = None            # shade where the first series is at or below this (frost)
    empty: str = "Pas de mesure disponible"
    height: float = 56
    cap: float | None = None      # axis maximum; higher values are drawn at the top
    marks: list = field(default_factory=list)   # hour ends to shade (thunderstorm hours)


class HourChart(Flowable):
    """Shared by the Belgian report (markets/be), which sets its own time zone, caption and words."""
    tz = PARIS
    caption = "Heure de Paris. Chaque point ou barre couvre l'heure qui se termine."
    decimal = ","

    def __init__(self, panels: list[Panel], start: datetime, hours: int, width: float, day_ticks: bool = False):
        super().__init__()
        self.panels, self.x0, self.n, self.w, self.day_ticks = panels, start, hours, width, day_ticks
        self.h = sum(p.height for p in panels) + GAP * (len(panels) - 1) + AXIS_H + 4

    def wrap(self, aw, ah):
        return self.w, self.h

    @staticmethod
    def hour_label(h: int) -> str:
        return f"{h}h"

    def _x(self, t) -> float:
        return LEFT + (t - self.x0).total_seconds() / 3600 / self.n * (self.w - LEFT - RIGHT)

    def _range(self, p: Panel) -> tuple[float, float, float]:
        vals = [v for s in p.series for _, v in s.pts if v is not None] + [r[0] for r in p.rules]
        if p.cap is not None:
            return 0.0, p.cap, p.cap / 4
        if p.floor_zero:
            hi, step = _axis(max(vals + [1.0]) * 1.08, 4 if p.height > 50 else 3)
            return 0.0, hi, step
        if not vals:
            return 0.0, 10.0, 5.0
        lo, hi = min(vals), max(vals)
        if p.shade_below is not None:
            lo, hi = min(lo, p.shade_below), max(hi, p.shade_below)
        step = _nice(max(hi - lo, 4) / 4)
        return step * ((lo // step) - (1 if lo % step == 0 else 0)), step * (hi // step + 1), step

    def draw(self):
        c = self.canv
        pw = self.w - LEFT - RIGHT
        bar = pw / self.n
        y = self.h - 4
        tick = 24 if self.day_ticks else 3
        for p in self.panels:
            y -= p.height
            lo, hi, step = self._range(p)
            Y = lambda v: y + (v - lo) / (hi - lo) * p.height  # noqa: E731
            c.setFont("Helvetica-Bold", 7.2)
            c.setFillColor(INK)
            c.drawString(0, y + p.height - 8, p.title)
            c.setFont("Helvetica", 6)
            c.setFillColor(MUTED)
            for i, line in enumerate(p.source[:3]):
                c.drawString(0, y + p.height - 17 - 7 * i, line[:26])
            c.setStrokeColor(RULE)
            c.setLineWidth(0.4)
            v = lo
            while v <= hi + 1e-9:
                c.line(LEFT, Y(v), LEFT + pw, Y(v))
                c.drawRightString(LEFT - 3, Y(v) - 2, f"{v:g}".replace(".", self.decimal))
                v += step
            for hh in range(0, self.n + 1, tick):
                c.line(LEFT + hh / self.n * pw, y, LEFT + hh / self.n * pw, y + p.height)
            first = p.series[0] if p.series else None
            if p.shade_below is not None and first:
                c.setFillColor(FROST)
                for t, v in first.pts:
                    if v is not None and v <= p.shade_below:
                        c.rect(self._x(t) - bar, y, bar, p.height, stroke=0, fill=1)
            if p.marks:
                c.setFillColor(STORM)
                for t in p.marks:
                    c.rect(self._x(t) - bar, y, bar, p.height, stroke=0, fill=1)
            for value, label, colour in p.rules:
                if lo < value < hi:
                    c.setDash(3, 2)
                    c.setStrokeColor(colour)
                    c.setLineWidth(0.6)
                    c.line(LEFT, Y(value), LEFT + pw, Y(value))
                    c.setDash()
                    if label:
                        c.setFont("Helvetica", 5.8)
                        c.setFillColor(colour)
                        c.drawRightString(LEFT + pw - 2, Y(value) + 2, label)
            drawn = False
            for s in p.series:
                c.setStrokeColor(s.colour)
                c.setFillColor(s.colour)
                c.setLineWidth(s.width)
                prev = None
                for t, v in s.pts:
                    if v is None:
                        prev = None
                        continue
                    if p.cap is not None:
                        v = min(v, p.cap)
                    drawn = True
                    if s.bars:
                        if v:
                            c.rect(self._x(t) - bar + 0.6, Y(0), max(bar - 1.2, 0.4), Y(v) - Y(0), stroke=0, fill=1)
                        continue
                    pt = (self._x(t), Y(v))
                    if prev and (t - prev[2]).total_seconds() <= 3600:
                        c.line(prev[0], prev[1], *pt)
                    if s.dots and self.n <= 26:
                        c.circle(*pt, 1.3, stroke=0, fill=1)
                    prev = (*pt, t)
            if not drawn:
                c.setFont("Helvetica", 7)
                c.setFillColor(MUTED)
                c.drawCentredString(LEFT + pw / 2, y + p.height / 2, p.empty)
            y -= GAP
        c.setFont("Helvetica", 6.2)
        c.setFillColor(MUTED)
        y0 = AXIS_H
        for hh in range(0, self.n + 1, tick):
            t = (self.x0 + timedelta(hours=hh)).astimezone(self.tz)
            if self.day_ticks:
                label = "" if hh == self.n else f"{t:%d/%m}"
                c.drawString(LEFT + hh / self.n * pw + 3, y0 - 9, label)
            else:
                c.drawCentredString(LEFT + hh / self.n * pw, y0 - 9, self.hour_label(24 if hh == self.n else t.hour))
        c.drawRightString(LEFT + pw, 0, self.caption)


def _src(sd) -> list[str]:
    return [station_label(sd.station.name), sd.station.where] if sd else ["non mesuré"]


def _rain_panel(ctx, height=56) -> Panel:
    r = ctx.rain
    if r is not None and r.available and r.hours:
        return Panel("Pluie, mm par heure", ["à l'adresse", "COMEPHORE 1 km"],
                     [Series([(h.t, h.mm) for h in r.hours], RAIN, bars=True)], height=height)
    sd = ctx.nearest_with("rr1", 30)
    return Panel("Pluie, mm par heure", _src(sd),
                 [Series([(h.t, h.rr1) for h in ctx.day_hours(sd)] if sd else [], RAIN, bars=True)], height=height)


def _temp_panel(ctx, offsets=(0,), road: bool = False, height=56, shade: bool = False) -> Panel:
    sd = ctx.nearest_with("temp", 30)
    hours = [h for o in offsets for h in ctx.day_hours(sd, o)] if sd else []
    series = [Series([(h.t, h.temp) for h in hours], WARM, dots=len(offsets) == 1)]
    src = _src(sd)
    if road:
        rd = next((s for s in ctx.stations if any(h.road is not None for h in ctx.day_hours(s))), None)
        if rd:
            series.append(Series([(h.t, h.road) for h in ctx.day_hours(rd)], colors.HexColor("#6b4fa0"), width=1,
                                 dots=False))
            src = src + ["violet : chaussée"]
    return Panel("Température, °C", src, series, floor_zero=False, rules=[(0, "0 °C", RAIN)],
                 shade_below=0 if shade else None, height=height)


def day_chart(ctx, width: float) -> HourChart:
    g = ctx.primary
    gusts = [(h.t, kmh(h.fxi)) for h in ctx.day_hours(g)] if g else []
    mean = [(h.t, kmh(h.ff)) for h in ctx.day_hours(g)] if g else []
    top = max([v for _, v in gusts if v is not None] + [0])
    wind = Panel("Rafales, km/h", _src(g), [Series(mean, LIGHT, width=0.8, dots=False), Series(gusts, ACCENT)],
                 rules=[(THRESHOLDS_KMH[0], f"{THRESHOLDS_KMH[0]} km/h", STRONG)] if top > 70 else [])
    return HourChart([wind, _rain_panel(ctx), _temp_panel(ctx)], ctx.day.start_utc, ctx.day.hours, width)


def week_chart(ctx, width: float) -> HourChart:
    from .perils import OFFSETS_WEEK
    from ...timewin import local_day
    from . import TZ
    start = local_day(ctx.day.day + timedelta(days=OFFSETS_WEEK[0]), TZ).start_utc
    n = int((ctx.day.end_utc - start).total_seconds() // 3600)
    return HourChart([_temp_panel(ctx, OFFSETS_WEEK, height=150, shade=True)], start, n, width, day_ticks=True)


def road_chart(ctx, width: float) -> HourChart:
    sd = ctx.nearest_with("vv", 50)
    vis = Panel("Visibilité, km", _src(sd) + ["10 = 10 km ou plus"], [Series([(h.t, None if h.vv is None else h.vv / 1000)
                                                     for h in ctx.day_hours(sd)] if sd else [], ACCENT)],
                rules=[(1, "1 km", STRONG)], empty="Visibilité non mesurée à moins de 50 km", cap=10)
    return HourChart([vis, _rain_panel(ctx), _temp_panel(ctx, road=True)], ctx.day.start_utc, ctx.day.hours, width)
