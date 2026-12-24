"""The French report, page by page (A4, in French), laid out like the US report (sections.cover, summary.py).

Page 1: the address, the date, the IGN map of stations and four key facts chosen by claim type (perils.tiles).
Page 2: location, then "Constatations", one line per measured fact (perils.rows), and the day hour by hour.
Frozen pipes and road accidents are short reports, like the US ones: page 1 leads with their chart (the week of cold
before the date; visibility and temperature through the day), then one focused section.
Full reports then give: vigilance; phenomena observed at the main stations; rain at the address hour by hour (COMEPHORE); daily rain
and temperatures by station; gusts by station; the days around; hour by hour at the nearest stations; catastrophe
naturelle; what the report does and does not show; sources, with each file's address and SHA-256. Every report
ends with annexes reproducing the Météo-France rows of the nearest stations as published.

Built-in PDF fonts only cover WinAnsi: no "≥", "→" or other symbols outside it in this file's printed text.
"""
from datetime import datetime, timedelta, timezone
from math import cos, radians, sin

from reportlab.lib import colors
from reportlab.lib.utils import ImageReader
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import CondPageBreak, Flowable, KeepTogether, PageBreak, Paragraph, Spacer, Table, TableStyle

from ... import DOMAIN
from ...pdf import ACCENT, INK, MUTED, RULE, SHADE, Lockup, P, esc, render, table
from ...timewin import local_day
from . import areamap as fr_areamap
from . import NEAR_KM_DEFAULT, PRODUCT_FR, THRESHOLDS_KMH, catnat as catnat_src, comephore, meteofrance as mf
from . import perils, quotidien, vigilance as vg
from .chart import day_chart, road_chart, week_chart
from .fmt import PARIS, day_fr, direction, hm, kmh, kmh_s, num, offset, station_label  # noqa: F401 (re-exported)
from .geocode import ATTRIBUTION as BAN_ATTRIBUTION

W = A4[0] - 1.5 * 72          # usable width (points)


def footer_fr(page: int, total: int, report_id: str) -> str:
    return f"{PRODUCT_FR} · {DOMAIN} — Page {page} sur {total} — Réf. : {report_id}"


# -- pieces --------------------------------------------------------------------------------------------------------
def _kv(rows: list[tuple[str, str]]) -> Table:
    t = Table([[P(f"<b>{esc(k)}</b>", "cell"), P(v, "cell")] for k, v in rows], colWidths=[1.55 * 72, W - 1.55 * 72])
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 0), (-1, -1), 0.25, RULE),
                           ("LEFTPADDING", (0, 0), (-1, -1), 4), ("TOPPADDING", (0, 0), (-1, -1), 2.5),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5)]))
    return t


def _box(paragraphs: list) -> Table:
    t = Table([[p] for p in paragraphs], colWidths=[W])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), SHADE), ("BOX", (0, 0), (-1, -1), 0.75, ACCENT),
                           ("LEFTPADDING", (0, 0), (-1, -1), 9), ("RIGHTPADDING", (0, 0), (-1, -1), 9),
                           ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    return t


STRONG = colors.HexColor("#a33a2b")
AMBER = colors.HexColor("#f2a93b")
GREYDOT = colors.HexColor("#9aa6b4")


class StationMap(Flowable):
    """Page 1: the address and the stations around it on IGN's Plan IGN v2, with 10 km rings (cf. summary.AreaMap)."""

    def __init__(self, ctx):
        super().__init__()
        self.ctx, self.ext = ctx, ctx.area

    def wrap(self, aw, ah):
        return fr_areamap.MAP_W_PT, fr_areamap.MAP_H_PT

    def mark(self, sd) -> tuple:
        """(dot colour, dot radius, label value or None) of one station: its day's top gust."""
        g = mf.max_gust(self.ctx.day_hours(sd))
        if g is None:
            return GREYDOT, 2.6, None
        strong = kmh(g.fxi) >= THRESHOLDS_KMH[0]
        return (STRONG if strong else ACCENT), 3.6, f"{kmh(g.fxi)}" + (" *" if self.ctx.gust_gap(sd) else "")

    def draw(self):
        c, e, ctx = self.canv, self.ext, self.ctx
        w, h = fr_areamap.MAP_W_PT, fr_areamap.MAP_H_PT
        pt = lambda la, lo: e.to_pt(la, lo, w, h)        # noqa: E731
        c.saveState()
        clip = c.beginPath()
        clip.rect(0, 0, w, h)
        c.clipPath(clip, stroke=0, fill=0)
        if e.basemap is not None:
            c.drawImage(ImageReader(e.basemap), 0, 0, w, h)
        else:
            c.setFillColor(colors.HexColor("#f3f5f7"))
            c.rect(0, 0, w, h, stroke=0, fill=1)

        # distance rings, every 10 km
        sx, sy = pt(e.lat, e.lon)
        ppk = fr_areamap.pt_per_km(e)
        r = e.ring_step
        c.setStrokeColor(colors.HexColor("#4b5868"), alpha=0.55)
        c.setLineWidth(0.6)
        c.setFont("Helvetica", 6.5)
        while r <= e.radius_mi + 1e-6:
            c.circle(sx, sy, r * ppk, stroke=1, fill=0)
            lx, ly = sx + r * ppk * cos(radians(60)), sy + r * ppk * sin(radians(60))
            if 4 < lx < w - 24 and 4 < ly < h - 10:
                c.setFillColor(colors.white, alpha=0.85)
                c.rect(lx - 1, ly - 2, c.stringWidth(f"{r:g} km", "Helvetica", 6.5) + 2, 8.5, stroke=0, fill=1)
                c.setFillColor(MUTED, alpha=1)
                c.drawString(lx, ly, f"{r:g} km")
            r += e.ring_step
        c.setStrokeAlpha(1)

        # stations: red at 100 km/h or more, blue below, grey without a gust; labels nearest first, never overlapping
        taken = [(sx - 10, sy - 10, sx + 70, sy + 16)]           # the address and its label
        c.setLineWidth(0.8)
        for sd in ctx.stations:
            s = sd.station
            x, y = pt(s.lat, s.lon)
            if not (2 <= x <= w - 2 and 2 <= y <= h - 2):
                continue
            colour, radius, value = self.mark(sd)
            c.setFillColor(colour)
            c.setStrokeColor(colors.white)
            c.circle(x, y, radius, stroke=1, fill=1)
            if value is None:
                continue
            label = f"{station_label(s.name)[:20]} {value}"
            tw = c.stringWidth(label, "Helvetica-Bold", 6.6)
            free = lambda b: (b[0] > 2 and b[2] < w - 2 and b[1] > 2 and b[3] < h - 2 and not any(  # noqa: E731
                b[0] < t[2] and t[0] < b[2] and b[1] < t[3] and t[1] < b[3] for t in taken))
            box = next((b for b in ((x + 5, y - 4.5, x + 10 + tw, y + 5), (x - 10 - tw, y - 4.5, x - 5, y + 5),
                                    (x - tw / 2 - 2.5, y - 15, x + tw / 2 + 2.5, y - 5.5),
                                    (x - tw / 2 - 2.5, y + 5.5, x + tw / 2 + 2.5, y + 15)) if free(b)), None)
            if box is None:
                continue
            taken.append(box)
            c.setFillColor(colors.white, alpha=0.9)
            c.roundRect(box[0], box[1], box[2] - box[0], box[3] - box[1], 2, stroke=0, fill=1)
            c.setFillColor(INK, alpha=1)
            c.setFont("Helvetica-Bold", 6.6)
            c.drawString(box[0] + 2.5, box[1] + 2.6, label)

        # the address
        c.setFillColor(AMBER, alpha=0.3)
        c.circle(sx, sy, 9, stroke=0, fill=1)
        c.setFillColor(AMBER, alpha=1)
        c.setStrokeColor(colors.HexColor("#0b1a2e"))
        c.setLineWidth(1.8)
        c.circle(sx, sy, 4.6, stroke=1, fill=1)
        c.setFont("Helvetica-Bold", 7.5)
        tw = c.stringWidth("Adresse", "Helvetica-Bold", 7.5)
        c.setFillColor(colors.white, alpha=0.95)
        c.roundRect(sx + 9, sy + 3, tw + 7, 11, 2.5, stroke=0, fill=1)
        c.setFillColor(INK, alpha=1)
        c.drawString(sx + 12.5, sy + 6, "Adresse")

        # north arrow, scale bar, attribution
        c.setFillColor(colors.white, alpha=0.9)
        c.roundRect(w - 24, h - 32, 18, 26, 3, stroke=0, fill=1)
        c.setFillColor(INK, alpha=1)
        arrow = c.beginPath()
        arrow.moveTo(w - 15, h - 10); arrow.lineTo(w - 11, h - 20); arrow.lineTo(w - 15, h - 17)  # noqa: E702
        arrow.lineTo(w - 19, h - 20)
        arrow.close()
        c.drawPath(arrow, stroke=0, fill=1)
        c.setFont("Helvetica-Bold", 6.5)
        c.drawCentredString(w - 15, h - 29, "N")
        bar = e.ring_step * ppk
        c.setFillColor(colors.white, alpha=0.9)
        c.roundRect(6, 6, bar + 34, 16, 3, stroke=0, fill=1)
        c.setFillColor(INK, alpha=1)
        c.rect(11, 11, bar, 2.4, stroke=0, fill=1)
        c.setFont("Helvetica", 6.5)
        c.drawString(14 + bar, 10, f"{e.ring_step:g} km")
        note = fr_areamap.ATTRIBUTION if e.basemap is not None else "Fond de carte indisponible"
        c.setFont("Helvetica", 5.8)
        tw = c.stringWidth(note, "Helvetica", 5.8)
        c.setFillColor(colors.white, alpha=0.85)
        c.rect(w - tw - 8, 0, tw + 8, 9, stroke=0, fill=1)
        c.setFillColor(MUTED, alpha=1)
        c.drawString(w - tw - 4, 2.6, note)
        c.restoreState()
        c.setStrokeColor(RULE)
        c.setLineWidth(0.6)
        c.rect(0, 0, w, h, stroke=1, fill=0)


def _gust_rows(ctx) -> list[list]:
    rows = [["Station", "Distance", "Alt.", "Rafale max", "Heure", "Direction", "Vent moyen max", "Pluie du jour"]]
    for sd in ctx.stations:
        hours = ctx.day_hours(sd)
        if not hours:
            continue
        g = mf.max_gust(hours)
        fxy = max((h.fxy for h in hours if h.fxy is not None), default=None)
        rain, missing = mf.rain_total(hours, ctx.day.hours)
        gust = "non mesurée" if g is None else f"<b>{kmh(g.fxi)} km/h</b> ({num(g.fxi)} m/s)"
        gap = ctx.gust_gap(sd)
        if g and gap:
            gust = f"au moins {gust}<br/><font size=6 color='#7a4f09'>{gap} h sans mesure</font>"
        if g and g.q_fxi and g.q_fxi != "1":
            gust += f"<br/><font size=6 color='#7a4f09'>qualité : {esc(mf.QUALITY.get(g.q_fxi, g.q_fxi))}</font>"
        rain_s = "—" if rain is None else (num(rain) + " mm" + (f" (au moins ; {missing} h manquantes)" if missing else ""))
        rows.append([P(f"{esc(station_label(sd.station.name))}<br/><font size=6 color='#5b6675'>n° {sd.station.num}</font>",
                       "cell"), sd.station.where, num(sd.station.alt, 0) + " m" if sd.station.alt is not None else "—",
                     P(gust, "cell"), hm(g.gust_at or g.t) if g else "—", direction(g.dxi) if g else "—",
                     kmh_s(fxy), rain_s])
    return rows


def _hourly(ctx, sd: mf.StationDay) -> list:
    hours = ctx.day_hours(sd)
    vis = any(h.vv is not None for h in hours)
    rows = [["Heure (fin)", "Vent moyen", "Direction", "Vent moyen max", "Rafale max", "Heure rafale",
             "Pluie", "Temp."] + (["Visibilité"] if vis else []) + ["Qualité rafale"]]
    for h in hours:
        rows.append([hm(h.t, True), kmh_s(h.ff), direction(h.dd), kmh_s(h.fxy),
                     P(f"<b>{kmh(h.fxi)} km/h</b>", "cell") if h.fxi is not None else "—", hm(h.gust_at),
                     "—" if h.rr1 is None else num(h.rr1) + " mm", "—" if h.temp is None else num(h.temp) + " °C"]
                    + ([_vis(h.vv)] if vis else []) + [mf.QUALITY.get(h.q_fxi, h.q_fxi or "—")])
    cw = [0.62, 0.68, 0.78, 0.8, 0.72, 0.68, 0.55, 0.55] + ([0.6] if vis else []) + [1.0]
    scale = W / (sum(cw) * 72)
    return [table(rows, [c * 72 * scale for c in cw], small=True)]


def _vis(v: float | None) -> str:
    if v is None:
        return "—"
    return f"{int(v)} m" if v < 1000 else f"{num(v / 1000)} km"


def _vigilance(ctx) -> list:
    v = ctx.vigilance
    if v is None or not v.available:
        return [P(esc(v.note if v else "Non disponible."), "body")]
    rows = [["Phénomène", "Couleur la plus haute", "Heures de chaque couleur (heure de Paris)"]]
    for p in v.phenomena:
        spells = "<br/>".join(f"{vg.COLOURS[s.colour]} : {hm(s.start)} à {hm(s.end, True)}" for s in p.spells) or "—"
        rows.append([p.name.capitalize(), P(f"<b>{vg.COLOURS[p.max_colour]}</b>", "cell"), P(spells, "cell")])
    if len(rows) == 1:
        return [P(f"Aucun phénomène en vigilance pour le département ({v.dep}) ce jour-là.", "body")]
    return [table(rows, [W * 0.3, W * 0.22, W * 0.48], small=True)]


def _observed(ctx) -> list:
    d0 = ctx.day.day
    days = [d0 - timedelta(days=1), d0, d0 + timedelta(days=1)]
    watch = [s for s in ctx.daily if any(s.observes(f) for f in quotidien.FLAGS)]
    if not watch:
        return [P(f"Aucune station à moins de {mf.RADIUS_KM} km ne publie d'observations de phénomènes (orage, grêle, "
                  "neige, verglas, brouillard) pour ces jours.", "body")]
    head = ["Station", "Distance"] + [f"{'Veille' if d < d0 else ('Jour' if d == d0 else 'Lendemain')} "
                                      f"{d:%d/%m}" for d in days]
    rows = [head]
    for s in watch[:10]:
        cells = []
        for d in days:
            day = s.days.get(d)
            if day is None or not day.flags:
                cells.append("—")
                continue
            seen = [quotidien.FLAGS[f] for f in quotidien.FLAGS if day.flags.get(f) == 1]
            snow = f"<br/>neige au sol {num(day.snow_cm, 0)} cm" if day.snow_cm else ""
            cells.append(P(("<b>" + ", ".join(seen) + "</b>" if seen else "rien de signalé") + snow, "cell"))
        rows.append([esc(station_label(s.station.name)), s.station.where, *cells])
    return [table(rows, [W * x for x in (0.25, 0.15, 0.2, 0.2, 0.2)], small=True)]


def _daily_table(ctx) -> list:
    d0 = ctx.day.day
    rows = [["Station", "Distance", "Pluie sur 24 h", "Température min.", "Température max.", "Rafale max."]]
    for s in ctx.daily:
        if s.station.distance_km > NEAR_KM_DEFAULT:
            break
        d = s.days.get(d0)
        if d is None or (d.rr is None and d.tn is None and d.tx is None):
            continue
        rows.append([esc(station_label(s.station.name)), s.station.where, "—" if d.rr is None else num(d.rr) + " mm",
                     "—" if d.tn is None else num(d.tn) + " °C", "—" if d.tx is None else num(d.tx) + " °C",
                     kmh_s(d.fxi)])
    if len(rows) == 1:
        return [P(f"Aucun relevé quotidien publié à moins de {NEAR_KM_DEFAULT} km pour ce jour.", "body")]
    return [table(rows[:26], [W * x for x in (0.3, 0.15, 0.14, 0.14, 0.14, 0.13)], small=True)]


def _rain_hours(ctx) -> list:
    r = ctx.rain
    if r is None or not r.available:
        return [P(esc(r.note if r else "Non disponible."), "body")]
    cells = [(f"{hm(h.t - timedelta(hours=1))[:2].lstrip('0') or '0'}h–{hm(h.t, True)[:2].lstrip('0')}h", "—" if h.mm is None else num(h.mm)) for h in r.hours]
    out = []
    for i in range(0, len(cells), 12):
        part = cells[i:i + 12]
        rows = [[P(f"<b>{a}</b>", "tiny") for a, _ in part], [b for _, b in part]]
        out.append(table(rows, [W / 12] * len(part), small=True))
        out.append(Spacer(1, 3))
    out.append(P(f"Total : <b>{num(r.total)} mm</b>. Millimètres par heure, maille de 1 km contenant l'adresse."
                 + (f" {esc(r.note)}" if r.note else ""), "small"))
    return out


# -- the report ----------------------------------------------------------------------------------------------------
def _details(ctx) -> list:
    day = ctx.day.day
    f: list = []
    sec = iter(range(1, 40))
    f.append(PageBreak())
    f.append(P(f"{next(sec)}. Vigilance Météo-France pour le département", "h1"))
    f.append(P("La carte de vigilance signale chaque jour les phénomènes dangereux par département : jaune (soyez "
               "attentif), orange (soyez très vigilant), rouge (vigilance absolue). Couleurs en vigueur pendant la "
               "journée, d'après les bulletins successifs publiés par Météo-France.", "body"))
    f.append(Spacer(1, 4))
    f.extend(_vigilance(ctx))

    f.append(Spacer(1, 10))
    f.append(P(f"{next(sec)}. Phénomènes observés : orage, grêle, neige, verglas, brouillard", "h1"))
    f.append(P("Les stations principales de Météo-France notent chaque jour les phénomènes observés. Elles sont peu "
               "nombreuses (quelques-unes par département) : ce tableau montre ce qui a été vu à ces stations, pas ce "
               "qui s'est passé à l'adresse.", "body"))
    f.append(Spacer(1, 4))
    f.extend(_observed(ctx))

    f.append(CondPageBreak(2.5 * 72))
    f.append(P(f"{next(sec)}. Pluie à l'adresse, heure par heure", "h1"))
    f.append(P("Réanalyse COMEPHORE de Météo-France : la pluie de chaque heure sur une grille de 1 km, calculée à "
               "partir des radars météorologiques et recalée sur les pluviomètres. C'est la meilleure estimation "
               "publique de la pluie tombée à l'adresse même.", "body"))
    f.append(Spacer(1, 4))
    f.extend(_rain_hours(ctx))

    f.append(CondPageBreak(2.5 * 72))
    f.append(P(f"{next(sec)}. Pluie et températures du jour, station par station", "h1"))
    f.append(P(f"Relevés quotidiens des stations à moins de {NEAR_KM_DEFAULT} km, y compris les postes qui ne "
               "mesurent que la pluie et la température. La pluie couvre 24 h, de 7h ce jour-là à 7h le lendemain "
               "(8h en été) ; la température minimale est celle de la nuit précédente et du matin.", "body"))
    f.append(Spacer(1, 4))
    f.extend(_daily_table(ctx))

    f.append(PageBreak())
    f.append(P(f"{next(sec)}. Rafales maximales du {day_fr(day)}, station par station", "h1"))
    f.append(P("Chaque ligne est une station de mesure de Météo-France, de la plus proche à la plus éloignée. "
               "La rafale maximale est la plus forte rafale instantanée mesurée à 10 m pendant la journée (heure de "
               "Paris) ; le vent moyen est la vitesse moyenne sur 10 minutes. Une station qui ne mesure que la pluie "
               "ou la température apparaît sans rafale.", "body"))
    f.append(Spacer(1, 4))
    rows = _gust_rows(ctx)
    if len(rows) > 1:
        cw = [1.55, 0.75, 0.45, 1.05, 0.48, 0.8, 0.8, 1.05]
        scale = W / (sum(cw) * 72)
        f.append(table(rows, [c * 72 * scale for c in cw], small=True))
    else:
        f.append(P("Aucune station Météo-France n'a transmis de données pour cette date dans un rayon de "
                   f"{mf.RADIUS_KM} km.", "body"))

    f.append(CondPageBreak(2.6 * 72))
    f.append(P(f"{next(sec)}. Les jours autour de la date", "h1"))
    f.append(P("Un épisode se prolonge souvent sur deux jours et la date d'un sinistre n'est pas toujours certaine. "
               "Rafale maximale à chaque station proche la veille, le jour même et le lendemain.", "body"))
    f.append(Spacer(1, 4))
    days = [(-1, "Veille"), (0, "Jour"), (1, "Lendemain")]
    head = ["Station", "Distance"] + [f"{lbl}<br/>{(day.fromordinal(day.toordinal() + o)).strftime('%d/%m')}"
                                      for o, lbl in days]
    rows = [[P(f"<b>{h}</b>", "tiny") for h in head]]
    for sd in [s for s in ctx.stations if s.has_gusts][:8]:
        cells = []
        for o, _ in days:
            g = mf.max_gust(ctx.day_hours(sd, o))
            gap = "" if g is None or not ctx.gust_gap(sd, o) else f" ({ctx.gust_gap(sd, o)} h manquantes)"
            cells.append("—" if g is None else f"{kmh(g.fxi)} km/h à {hm(g.gust_at or g.t)}{gap}")
        rows.append([esc(station_label(sd.station.name)), sd.station.where, *cells])
    if len(rows) > 1:
        f.append(table(rows, [W * x for x in (0.28, 0.15, 0.19, 0.19, 0.19)], small=True))
    else:
        f.append(P("Aucune station proche ne mesure les rafales.", "body"))

    shown = []
    for sd in ctx.gust_stations[:2] + [s for s in (ctx.nearest_with("temp", NEAR_KM_DEFAULT),) if s]:
        if sd not in shown:
            shown.append(sd)
    for sd in shown:
        f.append(PageBreak())
        f.append(P(f"{next(sec)}. Heure par heure — {esc(station_label(sd.station.name))} ({sd.station.where})", "h1"))
        f.append(P(f"Station Météo-France n° {sd.station.num}, altitude {num(sd.station.alt, 0)} m. Chaque ligne "
                   "couvre l'heure qui se termine à l'heure indiquée (heure de Paris). Les vitesses sont mesurées en "
                   "m/s par Météo-France et converties en km/h (× 3,6).", "body"))
        f.append(Spacer(1, 4))
        f.extend(_hourly(ctx, sd))

    return f + _tail(ctx, sec)

 
def _tail(ctx, sec, catnat: bool = True) -> list:
    f: list = []
    if catnat:
        f.append(PageBreak())
        f.append(P(f"{next(sec)}. Catastrophes naturelles reconnues pour la commune", "h1"))
        f.append(P("Les inondations, coulées de boue, mouvements de terrain, sécheresses et phénomènes similaires sont "
                   "indemnisés au titre des catastrophes naturelles lorsqu'un arrêté reconnaît l'état de catastrophe "
                   "naturelle pour la commune. Les dommages dus au vent, à la grêle et au poids de la neige relèvent de "
                   "la garantie « tempête, grêle, neige » du contrat, sans arrêté. Arrêtés dont la période inclut la "
                   "date, à trois jours près :", "body"))
        f.append(Spacer(1, 4))
        if ctx.catnat:
            rows = [["Phénomène", "Début", "Fin", "Arrêté du", "Journal officiel du", "Code"]]
            for a in ctx.catnat:
                fmt = lambda d: d.strftime("%d/%m/%Y") if d else "—"  # noqa: E731
                rows.append([a.risk, fmt(a.start), fmt(a.end), fmt(a.arrete), fmt(a.jo), a.code])
            f.append(table(rows, [W * x for x in (0.3, 0.12, 0.12, 0.13, 0.17, 0.16)], small=True))
        else:
            f.append(P(esc(ctx.catnat_note or "Aucun."), "body"))

    f.append(Spacer(1, 10))
    f.append(P(f"{next(sec)}. Ce que ce relevé établit, et ce qu'il n'établit pas", "h1"))
    f.extend(P(x, "body") for x in LIMITS)

    f.append(CondPageBreak(3 * 72))
    f.append(P(f"{next(sec)}. Sources", "h1"))
    f.extend(_sources(ctx))
    return f


# -- page 1 and 2: as in the US report ------------------------------------------------------------------------------

_LBL = ParagraphStyle("frl", fontName="Helvetica", fontSize=6.6, leading=8, textColor=MUTED)
_VAL = ParagraphStyle("frv", fontName="Helvetica-Bold", fontSize=15, leading=18, textColor=INK)
_DET = ParagraphStyle("frd", fontName="Helvetica", fontSize=7.6, leading=9.4, textColor=INK)


def tiles_table(ctx) -> Table:
    cells = [[Paragraph(esc(lbl.upper()), _LBL), Paragraph(esc(val), _VAL), Paragraph(esc(det), _DET)]
             for lbl, val, det in perils.tiles(ctx)]
    t = Table([cells], colWidths=[W / 4] * 4, hAlign="LEFT")
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("BOX", (0, 0), (-1, -1), 0.6, RULE),
                           ("LINEBEFORE", (1, 0), (-1, -1), 0.6, RULE),
                           ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                           ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]))
    return t


class Legend(Flowable):
    ITEMS = [("site", "Adresse"), ("strong", "Rafale de 100 km/h ou plus"), ("weak", "Rafale inférieure"),
             ("none", "Sans mesure de rafale")]
    NOTE = "Rafale max du jour en km/h ; * : heures manquantes"

    def __init__(self, items=None, note=None):
        super().__init__()
        self.items, self.note = items or self.ITEMS, self.NOTE if note is None else note

    def wrap(self, aw, ah):
        return W, 14

    def draw(self):
        c = self.canv
        x = 0
        c.setFont("Helvetica", 7)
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
        c.drawString(x + 4, 4.5, self.note)


def _note(text: str):
    return P(f"<i>{text}</i>", "small")


def _head(ctx) -> list:
    loc, day = ctx.loc, ctx.day.day
    where = loc.matched_address or loc.input_address
    retrieved = datetime.fromisoformat(ctx.snap.frozen_at) if ctx.snap.frozen_at else None
    got = f"le {day_fr(retrieved.date())} à {retrieved:%H:%M} UTC" if retrieved else "—"
    what = {"gel": "Date de la découverte du dégât", "route": "Date de l'accident"}.get(ctx.kind, "Date du sinistre")
    return [Lockup("Relevé météo à l'adresse"), Spacer(1, 6),
            P(f"Référence <b>{ctx.report_id}</b> · Données récupérées {got}", "small"), Spacer(1, 12),
            P(esc(where), "big"),
            P(f"<b>{esc(ctx.kind_label if ctx.kind != 'autre' else 'Relevé tous phénomènes')}</b> · {what} : <b>{day_fr(day, weekday=True)}</b> · journée en heure de "
              f"Paris ({offset(ctx.day.start_utc)})", "body"), Spacer(1, 10)]


def _location(ctx) -> Table:
    loc = ctx.loc
    method = ("adresse trouvée dans la Base Adresse Nationale" if loc.method == "ban"
              else "point placé sur la carte par l'acheteur")
    return _kv([
        ("Coordonnées", f"{loc.lat:.5f}, {loc.lon:.5f}"),
        ("Commune", esc(loc.commune or "—") + (f" ({esc(loc.citycode)})" if loc.citycode else "")
         + (f" — {esc(loc.dep_name)}" if loc.dep_name else "")),
        ("Méthode", method),
        ("Adresse saisie", esc(loc.input_address)),
        ("Journée", f"{day_fr(ctx.day.day, weekday=True)}, 00h00 à 24h00 heure de Paris "
                    f"({ctx.day.start_utc:%Y-%m-%d %H:%M} à {ctx.day.end_utc:%Y-%m-%d %H:%M} UTC)"),
    ])


def _findings_table(ctx) -> Table:
    rows = [[P(esc(k), "cell"), P(v, "cell")] for k, v in perils.rows(ctx)]
    t = Table(rows, colWidths=[2.3 * 72, W - 2.3 * 72])
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 0), (-1, -1), 0.25, RULE),
                           ("ROWBACKGROUNDS", (0, 0), (-1, -1), [colors.white, SHADE]),
                           ("LEFTPADDING", (0, 0), (-1, -1), 4), ("TOPPADDING", (0, 0), (-1, -1), 2.5),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5)]))
    return t


def cover(ctx) -> list:
    out = _head(ctx)
    if ctx.kind in SHORT:
        out += [SHORT[ctx.kind][0](ctx, W), Spacer(1, 2), _note(SHORT[ctx.kind][1](ctx)), Spacer(1, 8)]
    elif ctx.area is not None:
        out += [StationMap(ctx), Spacer(1, 5), Legend(), Spacer(1, 8)]
    out += [tiles_table(ctx), Spacer(1, 8),
            _note("Chaque chiffre indique la mesure dont il vient ; le détail et les limites suivent. Les mesures des "
                  "stations proches n'établissent pas à elles seules les conditions à l'adresse.")]
    for n in ctx.station_notes + ctx.daily_notes:
        out.append(P(esc(n), "small"))
    return out


def findings(ctx) -> list:
    return [PageBreak(), P("Localisation", "h1"), _location(ctx), Spacer(1, 14),
            P("Constatations", "h1"), _findings_table(ctx), Spacer(1, 4),
            _note("Chaque constatation nomme sa source. La grêle et les orages ne sont notés que par quelques stations "
                  "principales : leur absence aux stations ne prouve pas leur absence à l'adresse. Le détail suit."),
            Spacer(1, 12), KeepTogether([P("La journée heure par heure", "h2"), day_chart(ctx, W)])]


# -- the two short reports ----------------------------------------------------------------------------------------
def _week_caption(ctx) -> str:
    sd = ctx.nearest_with("temp", NEAR_KM_DEFAULT)
    return (f"Température heure par heure du {day_fr(ctx.day.day - timedelta(days=7))} au {day_fr(ctx.day.day)}"
            + (f" à {esc(station_label(sd.station.name))} ({sd.station.where})" if sd else "")
            + ". En bleu : les heures à 0 °C ou moins.")


def _road_caption(ctx) -> str:
    return ("La journée heure par heure : visibilité à la station la plus proche qui la mesure, pluie à l'adresse, "
            "température de l'air (et de la chaussée là où elle est mesurée).")


def _frost_section(ctx) -> list:
    from .perils import OFFSETS_WEEK, observed, temps
    out = [P("Le froid avant la date", "h1")]
    t = temps(ctx, OFFSETS_WEEK)
    if t is None:
        return out + [P("Aucun thermomètre Météo-France à moins de 30 km.", "body")]
    sd = t[0]
    out.append(P(f"Température de l'air à {esc(station_label(sd.station.name))} ({sd.station.where}), jour par jour, pour "
                 "les sept jours avant la date et la date.", "body"))
    rows = [["Jour", "Min. °C", "Max. °C", "Heures à 0 °C ou moins", "Heures à -5 °C ou moins", "Pluie mm",
             "Observé aux stations principales"]]
    lows = []
    for o in OFFSETS_WEEK:
        hours = ctx.day_hours(sd, o)
        d = ctx.day.day + timedelta(days=o)
        tv = [h.temp for h in hours if h.temp is not None]
        mins = [h.tn if h.tn is not None else h.temp for h in hours if (h.tn if h.tn is not None else h.temp) is not None]
        lo_h = mins
        rr, _ = mf.rain_total(hours, len(hours))
        seen = []
        for flag, what in (("NEIG", "neige"), ("VERGLAS", "verglas"), ("GELEE", "gelée"), ("BROU", "brouillard")):
            if observed(ctx, (flag,), d)[0]:
                seen.append(what)
        lows.append(min(mins) if mins else None)
        rows.append([day_fr(d, weekday=True).rsplit(" ", 1)[0], num(min(mins) if mins else None),
                     num(max(tv) if tv else None), str(sum(1 for v in lo_h if v <= 0)),
                     str(sum(1 for v in lo_h if v <= -5)), num(rr), ", ".join(seen) or "—"])
    known = [v for v in lows if v is not None]
    cold = [i for i, v in enumerate(lows, 1) if known and v == min(known)]
    for i in cold:
        rows[i][1] = P(f"<b>{rows[i][1]}</b>", "cell")
    tbl = table(rows, [W * x for x in (0.2, 0.09, 0.09, 0.13, 0.13, 0.1, 0.26)], small=True)
    for i in cold:
        tbl.setStyle(TableStyle([("BACKGROUND", (0, i), (-1, i), colors.HexColor("#fdf5e8"))]))
    out += [tbl, Spacer(1, 3), _note("Min. : la plus basse des minimums horaires. Une heure compte quand la "
                                     "température y est descendue à la valeur indiquée. En gras : le plus froid. Le "
                                     "dernier jour est la date indiquée.")]
    below = [h for h in t[6] if (v := h.tn if h.tn is not None else h.temp) is not None and v <= 0]
    if below:
        f, l = below[0].t.astimezone(PARIS), below[-1].t.astimezone(PARIS)
        out.append(P(f"Première heure à 0 °C ou moins : <b>{day_fr(f.date())}, {hm(below[0].t, True)}</b>. "
                     f"Dernière : <b>{day_fr(l.date())}, {hm(below[-1].t, True)}</b>.", "body"))
    else:
        out.append(P("Aucune heure à 0 °C ou moins pendant ces huit jours.", "body"))
    out += [Spacer(1, 8), P("Vigilance le jour de la date", "h2"), *_vigilance(ctx),
            Spacer(1, 6), _note("Il s'agit de l'air extérieur à la station, sous abri. Le relevé ne montre pas la "
                                "température à l'intérieur du bâtiment, si le chauffage fonctionnait, ni ce qui a fait "
                                "geler une canalisation.")]
    return out


def _road_section(ctx) -> list:
    from .perils import visibility
    out = [P("Heure par heure", "h1")]
    v = visibility(ctx)
    sd = v[0] if v else ctx.nearest_with("temp", NEAR_KM_DEFAULT)
    if sd is None:
        return out + [P("Aucune station Météo-France proche n'a transmis de mesures ce jour-là.", "body")]
    rain = {h.t: h.mm for h in ctx.rain.hours} if ctx.rain is not None and ctx.rain.available else {}
    out.append(P(f"Mesures de {esc(station_label(sd.station.name))} ({sd.station.where})"
                 + (" et pluie à l'adresse (maille de 1 km)" if rain else "") + ". Chaque ligne couvre l'heure qui se "
                 "termine à l'heure indiquée.", "body"))
    rows = [["Heure (fin)", "Visibilité", "Temp. air", "Temp. chaussée", "Pluie station", "Pluie adresse",
             "Rafale max"]]
    hours = ctx.day_hours(sd)
    lowest = min((h.vv for h in hours if h.vv is not None), default=None)
    for h in hours:
        vis = _vis(h.vv)
        if h.vv is not None and h.vv == lowest:
            vis = P(f"<b>{vis}</b>", "cell")
        rows.append([hm(h.t, True), vis, "—" if h.temp is None else num(h.temp) + " °C",
                     "—" if h.road is None else num(h.road) + " °C", "—" if h.rr1 is None else num(h.rr1) + " mm",
                     "—" if rain.get(h.t) is None else num(rain[h.t]) + " mm", kmh_s(h.fxi)])
    out += [table(rows, [W * x for x in (0.13, 0.14, 0.13, 0.15, 0.15, 0.15, 0.15)], small=True), Spacer(1, 3),
            _note("En gras : la visibilité la plus faible.")]
    out += [Spacer(1, 8), P("Phénomènes observés aux stations principales", "h2"), *_observed(ctx),
            Spacer(1, 8), P("Vigilance Météo-France", "h2"), *_vigilance(ctx),
            Spacer(1, 6), _note("Températures et visibilité sont mesurées à la station, pas sur la route de "
                                "l'accident. Le relevé ne montre pas l'état de la chaussée à cet endroit et ne dit "
                                "pas qui est responsable.")]
    return out


SHORT = {"gel": (lambda ctx, w: week_chart(ctx, w), _week_caption, _frost_section),
         "route": (lambda ctx, w: road_chart(ctx, w), _road_caption, _road_section)}


# -- annex: the rows as published ---------------------------------------------------------------------------------
ANNEX_COLS = ["AAAAMMJJHH", "RR1", "QRR1", "FF", "DD", "FXY", "FXI", "QFXI", "DXI", "HXI", "T", "QT", "TN", "VV",
              "TCHAUSSEE", "NEIGETOT"]


def _raw_lines(ctx, sd: mf.StationDay, offsets=(0,)) -> list[list[str]]:
    """The station's rows for those days, as published: the columns the report reads, values untouched."""
    lo = min(local_day(ctx.day.day + timedelta(days=o), "Europe/Paris").start_utc for o in offsets)
    hi = max(local_day(ctx.day.day + timedelta(days=o), "Europe/Paris").end_utc for o in offsets)
    rows = {}
    for name in sorted(n for n in ctx.snap.sources if n.startswith(mf.PREFIX)):
        body = ctx.snap.read(name)
        if not body:
            continue
        lines = body.decode("utf-8", "replace").splitlines()
        ix = {c: i for i, c in enumerate(lines[0].split(";"))}
        for line in lines[1:]:
            p = line.split(";")
            if p[ix["NUM_POSTE"]] != sd.station.num:
                continue
            t = datetime.strptime(p[ix["AAAAMMJJHH"]], "%Y%m%d%H").replace(tzinfo=timezone.utc)
            if lo < t <= hi:
                rows[t] = {c: (p[ix[c]].strip() if c in ix and ix[c] < len(p) else "") for c in ANNEX_COLS}
    if not rows:
        return []
    cols = [c for c in ANNEX_COLS if any(r[c] for r in rows.values())]
    return [cols] + [[rows[t][c] for c in cols] for t in sorted(rows)]


def annex(ctx) -> list:
    shown = []
    first = {"gel": [ctx.nearest_with("temp", NEAR_KM_DEFAULT)],
             "route": [ctx.nearest_with("vv", mf.RADIUS_KM)]}.get(ctx.kind, [ctx.primary])
    for sd in first + [ctx.nearest_with("temp", NEAR_KM_DEFAULT)]:
        if sd is not None and sd not in shown:
            shown.append(sd)
    out = []
    for i, sd in enumerate(shown[:2]):
        lines = _raw_lines(ctx, sd, perils.OFFSETS_WEEK if ctx.kind == "gel" else (0,))
        if not lines:
            continue
        s = sd.station
        out += [PageBreak(), P(f"Annexe {'AB'[i]} — Lignes Météo-France telles que publiées, {esc(station_label(s.name))}",
                               "h1"),
                P(f"Station n° {s.num}, {s.lat:.4f}, {s.lon:.4f}, altitude {num(s.alt, 0)} m. Une ligne par heure, "
                  "reprise du fichier horaire de Météo-France sans modification, pour les colonnes que le relevé "
                  "utilise. AAAAMMJJHH : fin de l'heure en UTC. RR1 : pluie (mm) ; FF, FXY, FXI : vent moyen, vent "
                  "moyen max., rafale max. (m/s) ; DD, DXI : directions (degrés) ; HXI : heure de la rafale (hhmm UTC) "
                  "; T, TN : température, minimum de l'heure (°C) ; VV : visibilité (m) ; TCHAUSSEE : température de "
                  "la chaussée (°C) ; NEIGETOT : neige au sol (cm) ; Q... : codes qualité.", "body"), Spacer(1, 4)]
        widths = [max(len(r[j]) for r in lines) + 1.5 for j in range(len(lines[0]))]
        unit = W / sum(widths)
        t = Table(lines, colWidths=[w * unit for w in widths], repeatRows=1, hAlign="LEFT")
        t.setStyle(TableStyle([("FONT", (0, 0), (-1, -1), "Courier", 6.4), ("FONT", (0, 0), (-1, 0), "Courier-Bold", 6.4),
                               ("ALIGN", (1, 0), (-1, -1), "RIGHT"), ("LINEBELOW", (0, 0), (-1, 0), 0.5, RULE),
                               ("TOPPADDING", (0, 0), (-1, -1), 0.6), ("BOTTOMPADDING", (0, 0), (-1, -1), 0.6),
                               ("LEFTPADDING", (0, 0), (-1, -1), 1.5), ("RIGHTPADDING", (0, 0), (-1, -1), 1.5),
                               ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, SHADE])]))
        out.append(t)
    return out


def render_report(ctx) -> bytes:
    where = ctx.loc.matched_address or ctx.loc.input_address
    f = cover(ctx)
    if ctx.kind in SHORT:
        f += [PageBreak(), *SHORT[ctx.kind][2](ctx)]
        f += [PageBreak(), P("Localisation", "h1"), _location(ctx), Spacer(1, 10),
              P("Constatations", "h1"), _findings_table(ctx), Spacer(1, 10)]
        f += _tail(ctx, iter(range(1, 40)), catnat=False)
    else:
        f += findings(ctx)
        f += _details(ctx)
    f += annex(ctx)
    return render(f, ctx.report_id, f"{PRODUCT_FR} — {where} — {ctx.day.day.isoformat()}", pagesize=A4,
                  footer=footer_fr, author=PRODUCT_FR)



LIMITS = [
    "<b>Ce que le relevé montre.</b> Les valeurs mesurées et les phénomènes observés par les stations de "
    "Météo-France autour de l'adresse, tels que Météo-France les publie, avec pour chacun la station, sa distance, "
    "sa direction et l'heure ; la pluie de chaque heure sur la maille de 1 km qui contient l'adresse (réanalyse "
    "COMEPHORE) ; les vigilances en vigueur ; les arrêtés de catastrophe naturelle. Rien n'est interpolé ni estimé "
    "par Weather Evidence : seules les vitesses sont converties en km/h et les heures en heure de Paris.",
    "<b>Ce qu'il ne montre pas.</b> Le vent, la température ou la visibilité exactement à l'adresse : aucune station "
    "n'est à l'adresse, et ces valeurs peuvent changer en quelques kilomètres selon le relief, les bâtiments et la "
    "trajectoire d'un orage. La grêle et les orages ne sont notés que par quelques stations principales : leur "
    "absence aux stations ne prouve pas leur absence à l'adresse. Le relevé ne dit pas ce qui a causé un dommage.",
    "<b>Journées et heures.</b> La journée du relevé va de 0h à 24h, heure de Paris. Les relevés quotidiens suivent "
    "la journée climatologique de Météo-France : la pluie de 24 h va de 7h ce jour-là à 7h le lendemain (8h en "
    "été) ; la température minimale couvre la nuit précédente et la matinée. Les phénomènes observés sont notés par "
    "jour civil.",
    "<b>Pluie à l'adresse.</b> COMEPHORE combine les radars de Météo-France et ses pluviomètres, sur des mailles de "
    "1 km. C'est une estimation de référence, pas une mesure à l'adresse ; Météo-France la publie environ un à deux "
    "mois après chaque mois.",
    "<b>Qualité des données.</b> Météo-France valide ses données après coup. Une valeur marquée « brute, non encore "
    "validée » peut encore être corrigée ; une valeur « douteuse » est en cours de vérification. Les valeurs "
    "manquantes restent manquantes : elles ne sont jamais comptées comme zéro.",
    "<b>Statut du document.</b> Ce relevé est établi par Weather Evidence à partir des données publiques de "
    "Météo-France. Ce n'est pas un certificat délivré par Météo-France, ni une expertise, ni un avis juridique ou "
    "d'assurance. Weather Evidence n'est pas affilié à Météo-France. La décision d'indemnisation appartient à "
    "l'assureur, selon votre contrat.",
]


def _sources(ctx) -> list:
    out = [P("Chaque source est conservée telle que reçue, avec son adresse, l'heure de récupération et son empreinte "
             "SHA-256. Le même jeu de données produit toujours le même fichier et la même référence.", "body"),
           Spacer(1, 4)]
    rows = [["Source", "Récupérée le (UTC)", "Statut / empreinte"]]
    tiles = sorted(n for n in ctx.snap.sources if n.startswith(fr_areamap.PREFIX + "_"))
    if tiles:
        ok = sum(1 for n in tiles if ctx.snap.sources[n]["status"] == "ok")
        last = max(ctx.snap.sources[n]["retrieved_at"] for n in tiles)
        rows.append([P(f"IGN, Plan IGN v2 : {len(tiles)} tuile(s) du fond de carte<br/><font size=5.8 "
                       f"color='#5b6675'>data.geopf.fr/wmts (empreintes dans le manifeste du relevé)</font>", "tiny"),
                     last.replace("T", " ").replace("+00:00", ""), f"{ok} récupérée(s)"])
    for name in sorted(ctx.snap.sources):
        if name in tiles:
            continue
        s = ctx.snap.sources[name]
        label = name
        if name.startswith(mf.PREFIX):
            label = f"Météo-France, données horaires : {name.removeprefix(mf.PREFIX)}.csv.gz"
        elif name.startswith("ban_"):
            label = "Base Adresse Nationale (" + ("recherche" if name == "ban_search" else "point le plus proche") + ")"
        elif name == "georisques_catnat":
            label = "Géorisques, arrêtés de catastrophe naturelle"
        elif name.startswith(quotidien.PREFIX):
            label = f"Météo-France, données quotidiennes : {name.removeprefix(quotidien.PREFIX)}.csv.gz"
        elif name == vg.NAME:
            n = len((s.get("params") or {}).get("bulletins") or [])
            label = f"Météo-France, bulletins de vigilance ({n} bulletin(s), empreintes dans le manifeste)"
        elif name == comephore.NAME:
            n = len((s.get("params") or {}).get("files") or [])
            label = f"Météo-France, réanalyse COMEPHORE ({n} fichier(s) horaire(s), empreintes dans le manifeste)"
        if s["status"] == "ok":
            sha = (s.get("params") or {}).get("file_sha256") or s.get("sha256", "")
            what = f"fichier complet : {sha[:16]}…" if (s.get("params") or {}).get("file_sha256") else f"{sha[:16]}…"
        else:
            what = f"indisponible : {s.get('error', '')[:80]}"
        rows.append([P(f"{esc(label)}<br/><font size=5.8 color='#5b6675'>{esc(s['url'])}</font>", "tiny"),
                     s["retrieved_at"].replace("T", " ").replace("+00:00", ""), what])
    out.append(table(rows, [W * 0.58, W * 0.17, W * 0.25], small=True))
    out.append(Spacer(1, 6))
    out.append(P(f"Données : {mf.LICENCE}. Adresses : {BAN_ATTRIBUTION}. Fond de carte : IGN, "
                 f"Plan IGN v2, Licence Ouverte. Catastrophes naturelles : "
                 f"{catnat_src.ATTRIBUTION}. Les données Météo-France sont reproduites sans modification, sauf la "
                 "conversion des vitesses en km/h et des heures UTC en heure de Paris.", "small"))
    out.append(P("Codes qualité Météo-France : " + " ; ".join(f"{k} = {v}" for k, v in mf.QUALITY.items()) + ".",
                 "small"))
    return [KeepTogether(out[:2]), *out[2:]]
