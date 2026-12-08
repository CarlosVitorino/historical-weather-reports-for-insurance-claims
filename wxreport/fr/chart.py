"""The day hour by hour, in one figure: gusts, rain at the address, temperature (Paris time on the x axis).

Three panels share the time axis. Gusts and temperature come from the nearest stations that measure them; rain is
COMEPHORE's 1 km cell at the address, or the nearest rain gauge when COMEPHORE is not published yet. Each panel
names its source. Missing hours stay gaps: nothing is drawn where nothing was measured.
"""
from math import ceil

from reportlab.lib import colors
from reportlab.platypus import Flowable

from ..pdf import ACCENT, INK, MUTED, RULE
from . import THRESHOLDS_KMH
from .fmt import PARIS, kmh

STRONG = colors.HexColor("#a33a2b")
RAIN = colors.HexColor("#3b7dd8")
WARM = colors.HexColor("#c2571a")
LEFT, RIGHT = 74, 10
PANEL_H, GAP, AXIS_H = 56, 14, 16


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


class DayChart(Flowable):
    def __init__(self, ctx, width: float):
        super().__init__()
        self.ctx, self.w = ctx, width
        day = ctx.day
        self.x0, self.n = day.start_utc, day.hours
        g = ctx.primary
        self.gust = [(h.t, kmh(h.fxi), kmh(h.ff)) for h in ctx.day_hours(g)] if g else []
        self.gust_src = g.station if g else None
        r = ctx.rain
        if r is not None and r.available and r.hours:
            self.rain = [(h.t, h.mm) for h in r.hours]
            self.rain_src = "à l'adresse|COMEPHORE 1 km"
        else:
            sd = ctx.nearest_with("rr1", 30)
            self.rain = [(h.t, h.rr1) for h in ctx.day_hours(sd)] if sd else []
            self.rain_src = f"{sd.station.name.title()[:22]}|{sd.station.where}" if sd else ""
        t = ctx.nearest_with("temp", 30)
        self.temp = [(h.t, h.temp) for h in ctx.day_hours(t)] if t else []
        self.temp_src = t.station if t else None
        self.h = 3 * PANEL_H + 2 * GAP + AXIS_H + 4

    def wrap(self, aw, ah):
        return self.w, self.h

    def _x(self, t) -> float:
        return LEFT + (t - self.x0).total_seconds() / 3600 / self.n * (self.w - LEFT - RIGHT)

    def _panel(self, y, title, sub, lo, hi, unit, step):
        c = self.canv
        pw = self.w - LEFT - RIGHT
        c.setFont("Helvetica-Bold", 7.2)
        c.setFillColor(INK)
        c.drawString(0, y + PANEL_H - 8, title)
        c.setFont("Helvetica", 6)
        c.setFillColor(MUTED)
        for i, line in enumerate(sub[:3]):
            c.drawString(0, y + PANEL_H - 17 - 7 * i, line)
        c.setStrokeColor(RULE)
        c.setLineWidth(0.4)
        v = lo
        while v <= hi + 1e-9:
            yy = y + (v - lo) / (hi - lo) * PANEL_H
            c.line(LEFT, yy, LEFT + pw, yy)
            c.drawRightString(LEFT - 3, yy - 2, f"{v:g} {unit}".replace(".", ","))
            v += step
        for hh in range(0, self.n + 1, 3):
            xx = LEFT + hh / self.n * pw
            c.line(xx, y, xx, y + PANEL_H)

    def _y(self, y, v, lo, hi):
        return y + (v - lo) / (hi - lo) * PANEL_H

    def _line(self, y, pts, lo, hi, colour, width=1.3, dots=True):
        c = self.canv
        c.setStrokeColor(colour)
        c.setFillColor(colour)
        c.setLineWidth(width)
        prev = None
        for t, v in pts:
            if v is None:
                prev = None
                continue
            p = (self._x(t), self._y(y, v, lo, hi))
            if prev and (t - prev[2]).total_seconds() <= 3600:
                c.line(prev[0], prev[1], *p)
            if dots:
                c.circle(*p, 1.3, stroke=0, fill=1)
            prev = (*p, t)

    def draw(self):
        c = self.canv
        pw = self.w - LEFT - RIGHT
        bar = pw / self.n

        # wind (top)
        y = AXIS_H + 2 * (PANEL_H + GAP)
        vals = [v for _, g, f in self.gust for v in (g, f) if v is not None]
        hi, step = _axis(max(vals + [THRESHOLDS_KMH[0] if max(vals, default=0) > 70 else 20]) * 1.05, 4)
        src = [f"{self.gust_src.name.title()[:22]}", f"{self.gust_src.where}"] if self.gust_src else ["non mesurées"]
        self._panel(y, "Rafales, km/h", src, 0, hi, "", step)
        if hi >= THRESHOLDS_KMH[0]:
            c.setDash(3, 2)
            c.setStrokeColor(STRONG)
            c.setLineWidth(0.6)
            yy = self._y(y, THRESHOLDS_KMH[0], 0, hi)
            c.line(LEFT, yy, LEFT + pw, yy)
            c.setDash()
            c.setFont("Helvetica", 5.8)
            c.setFillColor(STRONG)
            c.drawRightString(LEFT + pw - 2, yy + 2, f"{THRESHOLDS_KMH[0]} km/h")
        self._line(y, [(t, f) for t, _, f in self.gust], 0, hi, colors.HexColor("#8fa7c2"), 0.8, dots=False)
        self._line(y, [(t, g) for t, g, _ in self.gust], 0, hi, ACCENT)

        # rain (middle)
        y = AXIS_H + PANEL_H + GAP
        top = max((v for _, v in self.rain if v is not None), default=0)
        hi, step = _axis(max(2.0, top * 1.1), 3)
        self._panel(y, "Pluie, mm par heure", self.rain_src.split("|") if self.rain_src
                    else ["non mesurée"], 0, hi, "", step)
        c.setFillColor(RAIN)
        for t, v in self.rain:
            if v:
                x = self._x(t) - bar
                c.rect(x + 0.6, y, bar - 1.2, v / hi * PANEL_H, stroke=0, fill=1)
        if not any(v is not None for _, v in self.rain):
            c.setFont("Helvetica", 7)
            c.setFillColor(MUTED)
            c.drawCentredString(LEFT + pw / 2, y + PANEL_H / 2, "Pas de mesure de pluie disponible")

        # temperature (bottom)
        y = AXIS_H
        tv = [v for _, v in self.temp if v is not None]
        if tv:
            lo, hi = min(tv + [0 if min(tv) < 4 else min(tv)]), max(tv)
            step = _nice(max(hi - lo, 4) / 4)
            lo, hi = step * ((lo // step) - (1 if lo % step == 0 else 0)), step * (hi // step + 1)
        else:
            lo, hi, step = 0, 10, 5
        src = [f"{self.temp_src.name.title()[:22]}", f"{self.temp_src.where}"] if self.temp_src else ["non mesurée"]
        self._panel(y, "Température, °C", src, lo, hi, "", step)
        if lo < 0 < hi:
            c.setDash(3, 2)
            c.setStrokeColor(RAIN)
            c.setLineWidth(0.6)
            yy = self._y(y, 0, lo, hi)
            c.line(LEFT, yy, LEFT + pw, yy)
            c.setDash()
        self._line(y, self.temp, lo, hi, WARM)

        # time axis
        c.setFont("Helvetica", 6.2)
        c.setFillColor(MUTED)
        from datetime import timedelta
        for hh in range(0, self.n + 1, 3):
            t = self.x0 + timedelta(hours=hh)
            c.drawCentredString(LEFT + hh / self.n * pw, AXIS_H - 9, f"{24 if hh == self.n else t.astimezone(PARIS).hour}h")
        c.drawRightString(LEFT + pw, 0, "Heure de Paris. Chaque point ou barre couvre l'heure qui se termine.")
