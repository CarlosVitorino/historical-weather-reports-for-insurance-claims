"""Page-1 map of the Belgian report, drawn as vectors: the provinces, a few towns for orientation, distance rings
around the address and the RMI stations coloured by the day's highest gust.

No basemap tiles: the national institute's CartoWeb.be is free for non-commercial use only, so the map is drawn
from the province outlines the warnings page already ships (EUMETNET MeteoAlarm areas, static/warnings/eu/BE.json).
Everything is computed from the report's data, so the map is reproducible byte for byte.
"""
from math import ceil, cos, radians, sin

from reportlab.lib import colors
from reportlab.platypus import Flowable

from ...pdf import ACCENT, INK, MUTED
from . import THRESHOLD_KMH
from .geocode import _provinces
from .report import kmh

MAP_W, MAP_H = 487.0, 208.0
STRONG = colors.HexColor("#a33a2b")
AMBER = colors.HexColor("#f2a93b")
GREYDOT = colors.HexColor("#9aa6b4")
LAND = colors.HexColor("#ffffff")
OUTSIDE = colors.HexColor("#eceff3")
BORDER = colors.HexColor("#b4bfcc")

# Towns for orientation (approximate centres; names as written locally, Brussels in the page's language).
TOWNS = [
    ("Antwerpen", 51.2194, 4.4025), ("Gent", 51.0543, 3.7174), ("Charleroi", 50.4108, 4.4446),
    ("Liège", 50.6326, 5.5797), ("Brugge", 51.2093, 3.2247), ("Namur", 50.4674, 4.8718),
    ("Leuven", 50.8798, 4.7005), ("Mons", 50.4542, 3.9523), ("Mechelen", 51.0259, 4.4776),
    ("Aalst", 50.9378, 4.0403), ("Hasselt", 50.9307, 5.3325), ("Kortrijk", 50.8282, 3.2649),
    ("Oostende", 51.2154, 2.9286), ("Tournai", 50.6056, 3.3889), ("Genk", 50.9650, 5.5008),
    ("Roeselare", 50.9445, 3.1257), ("Verviers", 50.5891, 5.8667), ("Arlon", 49.6833, 5.8167),
    ("Bastogne", 50.0034, 5.7186), ("Dinant", 50.2606, 4.9122), ("Wavre", 50.7172, 4.6014),
    ("Sint-Niklaas", 51.1650, 4.1437), ("Turnhout", 51.3227, 4.9447), ("Ieper", 50.8503, 2.8853),
    ("Eupen", 50.6304, 6.0331), ("Marche-en-Famenne", 50.2266, 5.3443), ("Nivelles", 50.5975, 4.3289),
    ("Lokeren", 51.1036, 3.9933), ("Geel", 51.1617, 4.9900), ("Tongeren", 50.7806, 5.4647),
    ("Huy", 50.5194, 5.2394), ("Chimay", 50.0483, 4.3172), ("Libramont", 49.9203, 5.3792),
    ("Bouillon", 49.7944, 5.0678), ("Knokke", 51.3500, 3.2833), ("Dendermonde", 51.0283, 4.1011),
    ("Vilvoorde", 50.9281, 4.4244), ("Lier", 51.1314, 4.5703), ("Waregem", 50.8892, 3.4278),
    ("Halle", 50.7339, 4.2347), ("Mouscron", 50.7444, 3.2139), ("La Louvière", 50.4797, 4.1872),
    ("Ottignies-LLN", 50.6681, 4.6118), ("Spa", 50.4917, 5.8644),
]
BRUSSELS = {"fr": "Bruxelles", "nl": "Brussel", "en": "Brussels"}


class Extent:
    """A local flat projection around the address: km east and north → points on the map."""

    def __init__(self, lat: float, lon: float, nearest_km: float | None):
        self.lat, self.lon = lat, lon
        self.radius = 30.0 if (nearest_km or 0) <= 24 else float(min(60, ceil(nearest_km * 1.25 / 10) * 10))
        self.step = 10.0 if self.radius <= 40 else 20.0
        self.kx, self.ky = 111.32 * cos(radians(lat)), 110.57
        self.ppk = MAP_H / (2 * self.radius)          # points per km: the radius fills the height

    def pt(self, lat: float, lon: float) -> tuple[float, float]:
        return (MAP_W / 2 + (lon - self.lon) * self.kx * self.ppk, MAP_H / 2 + (lat - self.lat) * self.ky * self.ppk)


class StationMap(Flowable):
    def __init__(self, ctx, fmt):
        super().__init__()
        self.ctx, self.f = ctx, fmt
        p = ctx.primary
        self.e = Extent(ctx.loc.lat, ctx.loc.lon, p.station.distance_km if p else None)

    def wrap(self, aw, ah):
        return MAP_W, MAP_H

    def mark(self, sd) -> tuple:
        g = self.ctx.peak(sd)
        if g is None:
            return GREYDOT, 2.6, None
        v = kmh(g.gust_ms)
        return (STRONG if v >= THRESHOLD_KMH else ACCENT), 3.6, f"{v}" + (" *" if self.ctx.gaps(sd) else "")

    def draw(self):
        c, e, t = self.canv, self.e, self.f.t
        w, h = MAP_W, MAP_H
        c.saveState()
        clip = c.beginPath()
        clip.rect(0, 0, w, h)
        c.clipPath(clip, stroke=0, fill=0)
        c.setFillColor(OUTSIDE)
        c.rect(0, 0, w, h, stroke=0, fill=1)
        # provinces: white land, thin borders (outside Belgium stays grey)
        c.setStrokeColor(BORDER)
        c.setLineWidth(0.6)
        for poly in _provinces():
            path = c.beginPath()
            for i, (la, lo) in enumerate(poly):
                x, y = e.pt(la, lo)
                (path.moveTo if i == 0 else path.lineTo)(x, y)
            path.close()
            c.setFillColor(LAND)
            c.drawPath(path, stroke=1, fill=1)

        sx, sy = e.pt(e.lat, e.lon)
        credit_w = c.stringWidth(t("r.map.basemap"), "Helvetica", 5.8) + 10
        # the address and its label, the north arrow, the scale bar and the credit
        taken = [(sx - 10, sy - 10, sx + 62, sy + 16), (w - 26, h - 34, w, h), (0, 0, 10 * self.e.ppk + 42, 24),
                 (w - credit_w, 0, w, 11)]

        def free(b):
            return (b[0] > 2 and b[2] < w - 2 and b[1] > 2 and b[3] < h - 2 and not any(
                b[0] < q[2] and q[0] < b[2] and b[1] < q[3] and q[1] < b[3] for q in taken))

        # distance rings
        c.setStrokeColor(colors.HexColor("#4b5868"), alpha=0.5)
        c.setLineWidth(0.6)
        c.setFont("Helvetica", 6.5)
        r = e.step
        while r <= e.radius + 1e-6:
            c.circle(sx, sy, r * e.ppk, stroke=1, fill=0)
            lx, ly = sx + r * e.ppk * cos(radians(60)), sy + r * e.ppk * sin(radians(60))
            label = f"{r:g} km"
            if 4 < lx < w - 24 and 4 < ly < h - 10:
                tw = c.stringWidth(label, "Helvetica", 6.5)
                c.setFillColor(colors.white, alpha=0.85)
                c.rect(lx - 1, ly - 2, tw + 2, 8.5, stroke=0, fill=1)
                c.setFillColor(MUTED, alpha=1)
                c.drawString(lx, ly, label)
                taken.append((lx - 1, ly - 2, lx + tw + 1, ly + 6.5))
            r += e.step
        c.setStrokeAlpha(1)

        # stations, nearest first; labels never overlap
        label_jobs = []
        c.setLineWidth(0.8)
        for sd in self.ctx.stations:
            s = sd.station
            x, y = e.pt(s.lat, s.lon)
            if not (2 <= x <= w - 2 and 2 <= y <= h - 2):
                continue
            colour, radius, value = self.mark(sd)
            c.setFillColor(colour)
            c.setStrokeColor(colors.white)
            c.circle(x, y, radius, stroke=1, fill=1)
            taken.append((x - radius, y - radius, x + radius, y + radius))
            label_jobs.append((x, y, f"{s.name[:22]}" + (f" {value}" if value else ""), value is not None))
        for x, y, label, bold in label_jobs:
            font = "Helvetica-Bold" if bold else "Helvetica"
            tw = c.stringWidth(label, font, 6.6)
            box = next((b for b in ((x + 5, y - 4.5, x + 10 + tw, y + 5), (x - 10 - tw, y - 4.5, x - 5, y + 5),
                                    (x - tw / 2 - 2.5, y - 15, x + tw / 2 + 2.5, y - 5.5),
                                    (x - tw / 2 - 2.5, y + 5.5, x + tw / 2 + 2.5, y + 15)) if free(b)), None)
            if box is None:
                continue
            taken.append(box)
            c.setFillColor(colors.white, alpha=0.92)
            c.roundRect(box[0], box[1], box[2] - box[0], box[3] - box[1], 2, stroke=0, fill=1)
            c.setFillColor(INK if bold else MUTED, alpha=1)
            c.setFont(font, 6.6)
            c.drawString(box[0] + 2.5, box[1] + 2.6, label)

        # towns, where there is room
        c.setFont("Helvetica", 6.2)
        for name, la, lo in [(BRUSSELS.get(self.f.lang, "Bruxelles"), 50.8467, 4.3525)] + TOWNS:
            x, y = e.pt(la, lo)
            tw = c.stringWidth(name, "Helvetica", 6.2)
            box = (x - 2, y - 2, x + 5 + tw, y + 6)
            if not free(box):
                continue
            taken.append(box)
            c.setFillColor(colors.HexColor("#7c8794"))
            c.rect(x - 1.1, y - 1.1, 2.2, 2.2, stroke=0, fill=1)
            c.drawString(x + 3.5, y - 1.6, name)

        # the address
        c.setFillColor(AMBER, alpha=0.3)
        c.circle(sx, sy, 9, stroke=0, fill=1)
        c.setFillColor(AMBER, alpha=1)
        c.setStrokeColor(colors.HexColor("#0b1a2e"))
        c.setLineWidth(1.8)
        c.circle(sx, sy, 4.6, stroke=1, fill=1)
        c.setFont("Helvetica-Bold", 7.5)
        word = t("r.map.address")
        tw = c.stringWidth(word, "Helvetica-Bold", 7.5)
        c.setFillColor(colors.white, alpha=0.95)
        c.roundRect(sx + 9, sy + 3, tw + 7, 11, 2.5, stroke=0, fill=1)
        c.setFillColor(INK, alpha=1)
        c.drawString(sx + 12.5, sy + 6, word)

        # north arrow, scale bar, credit
        c.setFillColor(colors.white, alpha=0.9)
        c.roundRect(w - 24, h - 32, 18, 26, 3, stroke=0, fill=1)
        c.setFillColor(INK, alpha=1)
        arrow = c.beginPath()
        arrow.moveTo(w - 15, h - 10)
        arrow.lineTo(w - 11, h - 20)
        arrow.lineTo(w - 15, h - 17)
        arrow.lineTo(w - 19, h - 20)
        arrow.close()
        c.drawPath(arrow, stroke=0, fill=1)
        c.setFont("Helvetica-Bold", 6.5)
        c.drawCentredString(w - 15, h - 29, "N")
        bar = 10 * e.ppk
        c.setFillColor(colors.white, alpha=0.9)
        c.roundRect(6, 6, bar + 34, 16, 3, stroke=0, fill=1)
        c.setFillColor(INK, alpha=1)
        c.rect(11, 11, bar, 2.4, stroke=0, fill=1)
        c.setFont("Helvetica", 6.5)
        c.drawString(14 + bar, 10, "10 km")
        note = t("r.map.basemap")
        c.setFont("Helvetica", 5.8)
        tw = c.stringWidth(note, "Helvetica", 5.8)
        c.setFillColor(colors.white, alpha=0.85)
        c.rect(w - tw - 8, 0, tw + 8, 9, stroke=0, fill=1)
        c.setFillColor(MUTED, alpha=1)
        c.drawString(w - tw - 4, 2.6, note)
        c.setStrokeColor(BORDER)
        c.setLineWidth(0.6)
        c.rect(0, 0, w, h, stroke=1, fill=0)
        c.restoreState()


class Legend(Flowable):
    def __init__(self, fmt):
        super().__init__()
        t = fmt.t
        self.items = [("site", t("r.map.address")), ("strong", t("r.map.strong", threshold=THRESHOLD_KMH)),
                      ("weak", t("r.map.weak")), ("none", t("r.map.none"))]
        self.note = t("r.map.note")
        if fmt.lang == "nl":
            self.items = [(k, v.replace("km/h", "km/u")) for k, v in self.items]

    def _width(self) -> float:
        from reportlab.pdfbase.pdfmetrics import stringWidth
        return sum(18 + stringWidth(label, "Helvetica", 7) for _, label in self.items) + 4 + \
            stringWidth(self.note, "Helvetica", 7)

    def wrap(self, aw, ah):
        self.two_lines = self._width() > MAP_W
        return MAP_W, 24 if self.two_lines else 14

    def draw(self):
        c = self.canv
        x = 0
        c.setFont("Helvetica", 7)
        if self.two_lines:
            c.translate(0, 10)
        for kind, label in self.items:
            if kind == "site":
                c.setFillColor(AMBER)
                c.setStrokeColor(colors.HexColor("#0b1a2e"))
                c.setLineWidth(1.2)
                c.circle(x + 4, 7, 3.2, stroke=1, fill=1)
            else:
                c.setFillColor({"strong": STRONG, "weak": ACCENT, "none": GREYDOT}[kind])
                c.circle(x + 4, 7, 3, stroke=0, fill=1)
            c.setFillColor(INK)
            c.drawString(x + 11, 4.5, label)
            x += 18 + c.stringWidth(label, "Helvetica", 7)
        c.setFillColor(MUTED)
        if self.two_lines:
            c.drawString(0, -6, self.note)
        else:
            c.drawString(x + 4, 4.5, self.note)
