"""The period at a glance as a chart for page 1: one column per local day, three stacked panels.

    PeriodChart(r, f, th, width)

Gusts: each day's strongest gust, dots coloured by threshold, the two gust thresholds as dashed lines. Rain: each
day's total as a bar, darker from the heavy-rain threshold. Temperature: each day's low-to-high range, with frost
days shaded and the frost line dashed. Every panel names its station. A day a station did not report stays empty.
"""
from math import ceil

from reportlab.lib import colors
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.platypus import Flowable

from ..pdf import INK, MUTED, RULE

RAIN = colors.HexColor("#7d97b3")
RAIN_HEAVY = colors.HexColor("#123a63")
GUST = colors.HexColor("#e39a2d")
GUST_LINE = colors.HexColor("#f2c27a")
STORM = colors.HexColor("#a33a2b")
WARM = colors.HexColor("#c2571a")
RANGE = colors.HexColor("#efc3a4")
COLD = colors.HexColor("#3b7dd8")
FROST = colors.HexColor("#e3eefa")
LEFT, RIGHT, GAP, AXIS_H = 86, 30, 12, 18


def _nice(v: float) -> float:
    m = 1.0
    while v > 10 * m:
        m *= 10
    while v < m and m > 0.01:
        m /= 10
    for s in (1, 2, 2.5, 5, 10):
        if v <= s * m:
            return s * m
    return 10 * m


def _axis(lo: float, hi: float, ticks: int = 3) -> tuple[float, float, float]:
    step = _nice(max(hi - lo, 1e-6) / ticks)
    return step * (lo // step), step * ceil(hi / step - 1e-9), step


class PeriodChart(Flowable):
    def __init__(self, r, f, th, width: float):
        super().__init__()
        self.r, self.f, self.th, self.w = r, f, th, width
        self.heights = (98, 72, 82)
        self.h = sum(self.heights) + GAP * 2 + AXIS_H + 4
        self.st = {k: r.nearest_with(a) for k, a in (("g", "gust"), ("p", "precip"), ("t", "tmin"))}
        self.by = {k: ({d.day: d for d in s.days} if s else {}) for k, s in self.st.items()}

    def wrap(self, aw, ah):
        return self.w, self.h

    # unit conversions: the market's units, as the tables print them
    def _speed(self, ms):
        return None if ms is None else ms * self.f.u.speed[0]

    def _rain(self, mm):
        return None if mm is None else mm * self.f.u.precip[0]

    def _temp(self, c):
        return None if c is None else (c * 9 / 5 + 32 if self.f.u.fahrenheit else c)

    @staticmethod
    def _fit(text: str, width: float = LEFT - 22) -> str:
        """A station name cut to the room left of the axis labels."""
        if stringWidth(text, "Helvetica", 6.1) <= width:
            return text
        while text and stringWidth(text + "…", "Helvetica", 6.1) > width:
            text = text[:-1]
        return text.rstrip() + "…"

    def _num(self, v: float) -> str:
        return f"{v:g}".replace(".", self.f.t("decimal"))

    def panel(self, y, height, lo, hi, step, title, unit, st):
        c, pw = self.canv, self.w - LEFT - RIGHT
        c.setFont("Helvetica-Bold", 7.4)
        c.setFillColor(INK)
        c.drawString(0, y + height - 8, title)
        c.setFont("Helvetica", 6.1)
        c.setFillColor(MUTED)
        lines = [unit] + ([self._fit(st.name), self.f.where(st)] if st else [self.f.t("chart.empty")])
        for i, line in enumerate(lines):
            c.drawString(0, y + height - 18 - 7.5 * i, line)
        c.setStrokeColor(RULE)
        c.setLineWidth(0.4)
        Y = lambda v: y + (v - lo) / (hi - lo) * height  # noqa: E731
        v = lo
        while v <= hi + 1e-9:
            c.line(LEFT, Y(v), LEFT + pw, Y(v))
            c.drawRightString(LEFT - 3, Y(v) - 2, self._num(round(v, 2)))
            v += step
        return Y

    def hline(self, Y, value, label, colour, lo, hi):
        if not lo < value < hi:
            return
        c, pw = self.canv, self.w - LEFT - RIGHT
        c.setDash(3, 2)
        c.setStrokeColor(colour)
        c.setLineWidth(0.7)
        c.line(LEFT, Y(value), LEFT + pw, Y(value))
        c.setDash()
        c.setFont("Helvetica", 5.8)
        c.setFillColor(colour)
        c.drawString(LEFT + pw + 3, Y(value) - 2, label)

    def no_data(self, y, height):
        c = self.canv
        c.setFont("Helvetica", 7)
        c.setFillColor(MUTED)
        c.drawCentredString(LEFT + (self.w - LEFT - RIGHT) / 2, y + height / 2, self.f.t("chart.empty"))

    def draw(self):
        c, f, th, r = self.canv, self.f, self.th, self.r
        dates = r.dates
        n = len(dates)
        pw = self.w - LEFT - RIGHT
        col = pw / n
        X = lambda i: LEFT + (i + 0.5) * col  # noqa: E731
        y = self.h - 4

        # gusts
        h = self.heights[0]
        y -= h
        g = [self._speed(self.by["g"].get(d).gust) if self.by["g"].get(d) else None for d in dates]
        lo_t, hi_t = self._speed(th.gust_low), self._speed(th.gust_high)
        lo, hi, step = _axis(0, max([v for v in g if v is not None] + [hi_t * 1.05]))
        Y = self.panel(y, h, lo, hi, step, f.t("chart.gust"), f.u.speed[2], self.st["g"])
        self.hline(Y, lo_t, f.speed(th.gust_low), GUST, lo, hi)
        self.hline(Y, hi_t, f.speed(th.gust_high), STORM, lo, hi)
        if any(v is not None for v in g):
            c.setStrokeColor(GUST_LINE)
            c.setLineWidth(1.1)
            prev = None
            for i, v in enumerate(g):
                if v is None:
                    prev = None
                    continue
                if prev:
                    c.line(prev[0], prev[1], X(i), Y(v))
                prev = (X(i), Y(v))
            for i, v in enumerate(g):
                if v is None:
                    continue
                hot = v >= hi_t
                c.setFillColor(STORM if hot else GUST if v >= lo_t else GUST_LINE)
                c.circle(X(i), Y(v), 2.4 if hot else 1.8, stroke=0, fill=1)
        else:
            self.no_data(y, h)

        # rain
        y -= GAP
        h = self.heights[1]
        y -= h
        p = [self.by["p"].get(d) for d in dates]
        vals = [self._rain(d.precip) if d and d.precip is not None else None for d in p]
        lo, hi, step = _axis(0, max([v for v in vals if v is not None] + [self._rain(th.rain_high) * 1.05]), 2)
        Y = self.panel(y, h, lo, hi, step, f.t("chart.rain"), f.u.precip[2], self.st["p"])
        self.hline(Y, self._rain(th.rain_high), f.precip(th.rain_high), RAIN_HEAVY, lo, hi)
        if any(v is not None for v in vals):
            for i, (v, d) in enumerate(zip(vals, p)):
                if v:
                    c.setFillColor(RAIN_HEAVY if d.precip >= th.rain_high else RAIN)
                    c.rect(LEFT + i * col + col * 0.18, Y(0), col * 0.64, Y(v) - Y(0), stroke=0, fill=1)
        else:
            self.no_data(y, h)

        # temperature: low-to-high range per day, frost days shaded
        y -= GAP
        h = self.heights[2]
        y -= h
        t = [self.by["t"].get(d) for d in dates]
        lows = [self._temp(d.tmin) if d else None for d in t]
        highs = [self._temp(d.tmax) if d else None for d in t]
        both = [v for v in lows + highs if v is not None]
        frost = self._temp(th.frost)
        lo, hi, step = _axis(min(both + [frost]) - 1, max(both + [frost]) + 1) if both else (0, 10, 5)
        for i, v in enumerate(lows):
            if v is not None and v < frost:
                c.setFillColor(FROST)
                c.rect(LEFT + i * col, y, col, h, stroke=0, fill=1)
        unit = "°F" if f.u.fahrenheit else "°C"
        Y = self.panel(y, h, lo, hi, step, f.t("chart.temp"), unit, self.st["t"])
        self.hline(Y, frost, f.temp(th.frost), COLD, lo, hi)
        if both:
            for i, (a, b) in enumerate(zip(lows, highs)):
                if a is None and b is None:
                    continue
                a, b = a if a is not None else b, b if b is not None else a
                c.setStrokeColor(RANGE)
                c.setLineWidth(max(min(col * 0.3, 3.2), 1.2))
                c.line(X(i), Y(a), X(i), Y(b))
                c.setFillColor(COLD)
                c.circle(X(i), Y(a), 1.7, stroke=0, fill=1)
                c.setFillColor(WARM)
                c.circle(X(i), Y(b), 1.7, stroke=0, fill=1)
        else:
            self.no_data(y, h)

        # day axis: every day ticked, labelled every few days and at the ends
        c.setFont("Helvetica", 6)
        c.setFillColor(MUTED)
        every = 1 if n <= 10 else 2 if n <= 16 else 3 if n <= 24 else 4
        for i, d in enumerate(dates):
            c.setStrokeColor(RULE)
            c.setLineWidth(0.4)
            c.line(X(i), AXIS_H, X(i), AXIS_H + 2.5)
            if i == n - 1 or (i % every == 0 and n - 1 - i >= every):
                c.drawCentredString(X(i), AXIS_H - 8, f.short(d))
        c.drawRightString(LEFT + pw, 0, f.t("chart.caption", tz=r.place.tz))
