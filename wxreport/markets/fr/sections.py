"""The French report, page by page (A4, in French). Its building blocks (map, legend, tables, annex) are in blocks.py.

What changes, and why (review of 2026-12-10):
- Page 1 is the whole answer: the verdict in one sentence for the claim type, the map, the four key facts and the
  day's curve. A competitor's certificate is one page; ours can be read the same way.
- Page 2 keeps only what matters for the claim: the claim type's own lines, then any other phenomenon only if
  something happened; the rest is one "Rien de signalé" line. Then the gusts station by station (stations that
  measure gusts only) and the days around the date, without m/s, station numbers or UTC ranges.
- Everything else moves to clearly labelled technical annexes: one hour-by-hour table (the nearest station, not
  two), warnings and observed phenomena, rain hour by hour, limits and sources, the rows as published.
Built-in PDF fonts only cover WinAnsi: no "≥" or "→" in this file's printed text.
"""
from datetime import timedelta

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import CondPageBreak, KeepTogether, PageBreak, Paragraph, Spacer, Table, TableStyle

from ...pdf import ACCENT, INK, MUTED, RULE, SHADE, P, esc, render, table
from . import NEAR_KM_DEFAULT, PRODUCT_FR, THRESHOLDS_KMH, meteofrance as mf, perils
from .chart import HourChart, Panel, Series, LIGHT, STRONG as CSTRONG, _rain_panel, _src, _temp_panel
from .fmt import day_fr, direction, hm, kmh, kmh_s, num, plural, station_label
from .blocks import (ACCENT as DOT, GREYDOT, LIMITS, SHORT, STRONG, W, Legend, StationMap, _head, _observed,
                     _rain_hours, _vigilance, _daily_table, annex, footer_fr, tiles_table)

GREEN = colors.HexColor("#1f6b3a")
RED = colors.HexColor("#a33a2b")

# The phenomena that always belong to a claim type (perils.ROWS keys); the others show only when notable.
CORE = {"tempete": ("vent", "vigilance"), "grele": ("orage", "vent", "vigilance"),
        "eau": ("pluie", "vigilance", "catnat"), "gel": ("froid", "vigilance"),
        "route": ("visibilite", "froid", "pluie", "vigilance"),
        "autre": ("vent", "pluie", "orage", "froid", "visibilite", "vigilance", "catnat")}
# Other phenomena that can matter to a claim type: shown in full when notable. A notable phenomenon outside this list
# (fog on the day of a water-damage claim) gets one "Aussi noté" line, its detail in the annexes.
RELATED = {"tempete": ("pluie", "orage", "catnat"), "grele": ("pluie", "catnat"), "eau": ("orage", "vent", "froid"),
           "gel": ("pluie",), "route": ("vent", "orage"),
           "autre": ("vent", "pluie", "orage", "froid", "visibilite", "vigilance", "catnat")}
NAMES = {"vent": "vent fort", "pluie": "pluie", "orage": "orage, grêle", "froid": "gel, neige, verglas",
         "visibilite": "brouillard", "vigilance": "vigilance", "catnat": "catastrophe naturelle"}


# -- what is notable -------------------------------------------------------------------------------------------------
def _notable(ctx, key: str) -> bool:
    if key == "vent":
        g = perils.gust(ctx)
        return bool(g and g[1] and kmh(g[1].fxi) >= 80)
    if key == "pluie":
        r = perils.rain_at_address(ctx)
        g = perils.gauge(ctx)
        total = r.total if r else (g[1] if g else None)
        return bool(total and total >= 10)
    if key == "orage":
        return bool(perils.observed(ctx, ("GRELE", "GRESIL", "ORAG", "ECLAIR"))[0])
    if key == "froid":
        t = perils.temps(ctx)
        seen = perils.observed(ctx, ("NEIG", "VERGLAS", "GELEE"))[0]
        return bool((t and t[4]) or seen or perils.snow(ctx))
    if key == "visibilite":
        v = perils.visibility(ctx)
        return bool((v and v[2] >= 3) or perils.observed(ctx, ("BROU",))[0])
    if key == "vigilance":
        return bool(perils.warnings_for(ctx))
    if key == "catnat":
        return bool(ctx.catnat)
    return True


def findings_rows(ctx) -> list[tuple[str, str]]:
    from . import KINDS
    order = KINDS[ctx.kind][1]
    core = CORE[ctx.kind]
    rows, quiet, also = [], [], []
    for k in order:
        if k in core or (k in RELATED[ctx.kind] and _notable(ctx, k)):
            got = perils.ROWS[k](ctx)
            rows += got[:1] if (ctx.kind, k) == ("grele", "vent") else got   # hail: the nearest gust is enough
        elif _notable(ctx, k):
            also.append(NAMES[k])
        else:
            quiet.append(NAMES[k])
    if also:
        rows.append(("Aussi noté ce jour-là", esc(", ".join(also).capitalize())
                     + " <font color='#5b6675'>(sans lien direct avec ce sinistre ; détail en annexe)</font>"))
    if quiet:
        rows.append(("Rien de signalé", esc(", ".join(quiet).capitalize())
                     + " <font color='#5b6675'>(détail en annexe)</font>"))
    return rows


# -- page 1: the answer ----------------------------------------------------------------------------------------------
_VERDICT = ParagraphStyle("v2v", fontName="Helvetica-Bold", fontSize=12.5, leading=16, textColor=INK)
_VSUB = ParagraphStyle("v2s", fontName="Helvetica", fontSize=8.6, leading=11.5, textColor=INK)


def _verdict(ctx) -> tuple[str, str, colors.Color]:
    """(headline, supporting line, colour of the side bar)."""
    g = perils.gust(ctx)
    t1 = THRESHOLDS_KMH[0]
    vig = perils.warning_text(ctx, "vent") if ctx.vigilance and ctx.vigilance.available else None
    if ctx.kind in ("tempete", "autre") and g and g[1]:
        sd, h, gap = g
        v = kmh(h.fxi)
        reached = v >= t1
        head = (f"Seuil de {t1} km/h {'atteint' if reached else 'non atteint'} à la station la plus proche : "
                f"{'au moins ' if gap else ''}{v} km/h à {hm(h.gust_at or h.t)}")
        n = len(perils.near_gusts(ctx))
        sub = (f"{esc(station_label(sd.station.name))}, {sd.station.where} de l'adresse. "
               + (f"{perils.over(ctx, t1)} sur {plural(n, 'station')} à moins de {NEAR_KM_DEFAULT} km ont mesuré "
                  f"{t1} km/h ou plus." if n else "")
               + (f" Vigilance vent : {vig}." if vig else ""))
        return head, sub, (RED if reached else MUTED)
    if ctx.kind == "grele":
        seen, watch = perils.observed(ctx, ("GRELE", "GRESIL"))
        storm, _ = perils.observed(ctx, ("ORAG", "ECLAIR"))
        st = perils.storm_summary(ctx)
        when = ""
        if st:
            sd, hours, hail = st
            when = (f"Orage noté à {esc(station_label(sd.station.name))} : {perils.spans(hours)}, heure de Paris"
                    + (f" (grêle : {perils.spans(hail)})" if hail else ""))
            drop = perils.temp_drop(ctx, sd)
            if drop and drop[0] >= 3:
                when += f" ; l'air y a perdu {num(drop[0])} °C en une heure"
            when += ". "
        if seen:
            more = f" et {plural(len(seen) - 1, 'autre station')}" if len(seen) > 1 else ""
            return (f"Grêle observée ce jour-là à {station_label(seen[0].station.name)}, {seen[0].station.where}"
                    f"{more}", when + "Observation des stations principales de Météo-France.", RED)
        if storm:
            return (f"Orage observé à {station_label(storm[0].station.name)}, {storm[0].station.where} ; "
                    "pas de grêle notée aux stations", when + "La grêle tombe en couloirs étroits : son absence aux "
                    "stations ne prouve pas son absence à l'adresse.", ACCENT)
        return ("Ni grêle ni orage notés aux stations principales proches", f"{plural(len(watch), 'station')} "
                "observent la grêle dans le rayon du relevé.", MUTED)
    if ctx.kind == "eau":
        r = perils.rain_at_address(ctx)
        if r:
            w = r.wettest
            return (f"{num(r.total)} mm de pluie à l'adresse dans la journée",
                    f"Heure la plus pluvieuse : {num(w.mm)} mm entre {hm(w.t - timedelta(hours=1))} et "
                    f"{hm(w.t, True)} (réanalyse radar et pluviomètres, maille de 1 km).", ACCENT)
    rows = perils.rows(ctx)
    k, v = rows[0]
    return (f"{k} : {v}", "", ACCENT)


class ClaimMap(StationMap):
    """Page 1 map, labelled for the claim: the day's rain for water damage, hail and storms for hail, gusts else."""

    def mark(self, sd) -> tuple:
        ctx = self.ctx
        if ctx.kind == "eau":
            hours = ctx.day_hours(sd)
            if not any(h.rr1 is not None for h in hours):
                return GREYDOT, 2.6, None
            total, missing = mf.rain_total(hours, ctx.day.hours)
            if missing > ctx.day.hours // 4:
                return GREYDOT, 2.6, None
            return DOT, 3.6, f"{num(total, 0)} mm" + (" *" if missing else "")
        if ctx.kind == "grele":
            day = ctx.day.day
            d = next((x for x in ctx.daily if x.station.num == sd.station.num), None)
            flags = d.days[day].flags if d and day in d.days else {}
            hail = perils.ww_hours(ctx, sd, perils.HAIL_WW) or any(flags.get(f) == 1 for f in ("GRELE", "GRESIL"))
            storm = perils.ww_hours(ctx, sd, perils.THUNDER_WW) or any(flags.get(f) == 1 for f in ("ORAG", "ECLAIR"))
            if hail:
                return STRONG, 4, "grêle"
            if storm:
                return DOT, 3.6, "orage"
            watches = perils.reports_ww(ctx, sd) or any(f in flags for f in ("GRELE", "ORAG"))
            return GREYDOT, 3.2 if watches else 2.2, None
        return super().mark(sd)


def legend(ctx) -> Legend:
    if ctx.kind == "eau":
        return Legend([("site", "Adresse"), ("weak", "Pluviomètre horaire"), ("none", "Sans pluviomètre")],
                      "Pluie du jour en mm, de 0h à 24h ; * : heures manquantes")
    if ctx.kind == "grele":
        return Legend([("site", "Adresse"), ("strong", "Grêle observée"), ("weak", "Orage observé"),
                       ("none", "Rien de noté, ou station sans observation")], "Stations de Météo-France")
    return Legend()


def verdict_box(ctx) -> Table:
    head, sub, bar = _verdict(ctx)
    cells = [[Paragraph(head, _VERDICT)]] + ([[Paragraph(sub, _VSUB)]] if sub else [])
    t = Table(cells, colWidths=[W])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), SHADE), ("LINEBEFORE", (0, 0), (0, -1), 4, bar),
                           ("LEFTPADDING", (0, 0), (-1, -1), 11), ("RIGHTPADDING", (0, 0), (-1, -1), 9),
                           ("TOPPADDING", (0, 0), (-1, 0), 7), ("BOTTOMPADDING", (0, -1), (-1, -1), 7)]))
    return t


def _page1_chart(ctx):
    """The claim's own curve, compact: gusts for wind, rain for water and hail, the short reports' own chart."""
    g = ctx.primary
    if ctx.kind == "grele":     # rain and temperature, the storm's hours shaded: a hailstorm is a burst and a drop
        st = perils.storm_summary(ctx)
        marks = [h.t for h in st[1]] if st else []
        panels = [_rain_panel(ctx, height=44), _temp_panel(ctx, height=38)]
        panels[1].rules = []
        for p in panels:
            p.marks = marks
        if marks:
            panels[0].source = panels[0].source[:2] + ["violet : heures d'orage"]
    elif ctx.kind == "eau":
        panels = [_rain_panel(ctx, height=62)]
    else:
        gusts = [(h.t, kmh(h.fxi)) for h in ctx.day_hours(g)] if g else []
        mean = [(h.t, kmh(h.ff)) for h in ctx.day_hours(g)] if g else []
        top = max([v for _, v in gusts if v is not None] + [0])
        from .chart import ACCENT as CACC
        panels = [Panel("Rafales, km/h", _src(g) + ["trait clair : vent moyen"],
                        [Series(mean, LIGHT, width=0.8, dots=False), Series(gusts, CACC)],
                        rules=[(THRESHOLDS_KMH[0], f"{THRESHOLDS_KMH[0]} km/h", CSTRONG)] if top > 70 else [],
                        height=78)]
    return HourChart(panels, ctx.day.start_utc, ctx.day.hours, W)


def cover(ctx) -> list:
    out = _head(ctx)[:-1] + [Spacer(1, 6), verdict_box(ctx), Spacer(1, 8)]
    if ctx.kind in SHORT:
        out += [SHORT[ctx.kind][0](ctx, W), Spacer(1, 6)]
    elif ctx.area is not None:
        out += [ClaimMap(ctx), Spacer(1, 4), legend(ctx), Spacer(1, 6)]
    out += [tiles_table(ctx), Spacer(1, 8)]
    if ctx.kind not in SHORT:
        out += [KeepTogether([P("La journée heure par heure", "h2"), _page1_chart(ctx)]), Spacer(1, 4)]
    out.append(P("<i>Les pages 1 et 2 suffisent pour une déclaration ; les annexes donnent le détail station par "
                 "station et les données brutes. Les mesures des stations proches n'établissent pas à elles seules "
                 "les conditions à l'adresse.</i>", "small"))
    for n in ctx.station_notes + ctx.daily_notes:
        out.append(P(esc(n), "small"))
    return out


# -- page 2: findings ------------------------------------------------------------------------------------------------
def _findings_table(ctx) -> Table:
    rows = [[P(esc(k), "cell"), P(v, "cell")] for k, v in findings_rows(ctx)]
    t = Table(rows, colWidths=[2.1 * 72, W - 2.1 * 72])
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 0), (-1, -1), 0.25, RULE),
                           ("ROWBACKGROUNDS", (0, 0), (-1, -1), [colors.white, SHADE]),
                           ("LEFTPADDING", (0, 0), (-1, -1), 4), ("TOPPADDING", (0, 0), (-1, -1), 3),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    return t


def _where(ctx) -> Paragraph:
    loc = ctx.loc
    how = "adresse de la Base Adresse Nationale" if loc.method == "ban" else "point placé sur la carte"
    return P(f"Lieu : {esc(loc.commune or '')}"
             f"{f', {esc(loc.dep_name)}' if loc.dep_name else ''} · GPS {num(loc.lat, 5)}, {num(loc.lon, 5)} · {how}. "
             "Journée de 0h à 24h, heure de Paris.", "small")


def _gusts(ctx) -> list:
    rows = [["Station", "Distance", "Alt.", "Rafale max", "Heure", "Direction", "Vent moyen max"]]
    for sd in ctx.gust_stations:
        hours = ctx.day_hours(sd)
        g = mf.max_gust(hours)
        fxy = max((h.fxy for h in hours if h.fxy is not None), default=None)
        gap = ctx.gust_gap(sd)
        v = kmh(g.fxi)
        hot = v >= THRESHOLDS_KMH[0]
        val = (f"<font color='#a33a2b'>" if hot else "") + f"<b>{'au moins ' if gap else ''}{v} km/h</b>" + (
            "</font>" if hot else "") + (
            f"<br/><font size=6 color='#7a4f09'>{gap} h sans mesure</font>" if gap else "")
        if g.q_fxi and g.q_fxi != "1":
            val += f"<br/><font size=6 color='#7a4f09'>{esc(mf.QUALITY.get(g.q_fxi, g.q_fxi))}</font>"
        rows.append([esc(station_label(sd.station.name)), sd.station.where,
                     "—" if sd.station.alt is None else f"{num(sd.station.alt, 0)} m", P(val, "cell"),
                     hm(g.gust_at or g.t), direction(g.dxi), kmh_s(fxy)])
    if len(rows) == 1:
        return [P(f"Aucune station mesurant les rafales à moins de {mf.RADIUS_KM} km.", "body")]
    return [table(rows, [W * x for x in (0.27, 0.14, 0.08, 0.17, 0.09, 0.12, 0.13)], small=True)]


def _around(ctx) -> list:
    day = ctx.day.day
    days = [(-1, "Veille"), (0, "Jour"), (1, "Lendemain")]
    head = ["Station", "Distance"] + [f"{lbl} {(day + timedelta(days=o)):%d/%m}" for o, lbl in days]
    rows = [head]
    for sd in [s for s in ctx.stations if s.has_gusts and s.station.distance_km <= NEAR_KM_DEFAULT][:6]:
        cells = []
        for o, _ in days:
            g = mf.max_gust(ctx.day_hours(sd, o))
            cells.append("—" if g is None else f"{kmh(g.fxi)} km/h à {hm(g.gust_at or g.t)}")
        rows.append([esc(station_label(sd.station.name)), sd.station.where, *cells])
    if len(rows) == 1:
        return []
    return [table(rows, [W * x for x in (0.28, 0.15, 0.19, 0.19, 0.19)], small=True)]


def _storm_table(ctx) -> list:
    """Hail report: each main station near the address, what it saw that day and when."""
    day = ctx.day.day
    hourly = {sd.station.num: sd for sd in ctx.stations}
    daily = {d.station.num: d for d in ctx.daily if any(d.observes(f) for f in ("GRELE", "GRESIL", "ORAG", "ECLAIR"))}
    ww = {sd.station.num: (storm, hail) for sd, storm, hail in perils.storm_stations(ctx)}
    nums = sorted(set(daily) | set(ww), key=lambda n: (daily.get(n) or hourly[n]).station.distance_km)
    rows = [["Station", "Distance", "Grêle", "Orage", "Heures d'orage", "Chute temp. 1 h", "Pluie max 1 h"]]

    def flag(d, flags):
        if d is None or day not in d.days or not any(f in d.days[day].flags for f in flags):
            return None
        return any(d.days[day].flags.get(f) == 1 for f in flags)

    for n in nums:
        d, sd = daily.get(n), hourly.get(n)
        st = (d or sd).station
        if st.distance_km > mf.RADIUS_KM or len(rows) > 8:
            continue
        storm, hail = ww.get(n, ([], []))
        h, o = flag(d, ("GRELE", "GRESIL")), flag(d, ("ORAG", "ECLAIR"))
        h = True if hail else h
        o = True if storm else o
        cell = lambda v: "—" if v is None else ("<font color='#a33a2b'><b>Oui</b></font>" if v else "Non")  # noqa
        drop = perils.temp_drop(ctx, sd) if sd else None
        wet = max((x.rr1 for x in ctx.day_hours(sd) if x.rr1 is not None), default=None) if sd else None
        rows.append([esc(station_label(st.name)), st.where, P(cell(h), "cell"), P(cell(o), "cell"),
                     perils.spans(storm) or "—", f"-{num(drop[0])} °C" if drop and drop[0] >= 1 else "—",
                     "—" if wet is None else f"{num(wet)} mm"])
    if len(rows) == 1:
        return [P(f"Aucune station à moins de {mf.RADIUS_KM} km n'observe la grêle ou les orages.", "body")]
    return [table(rows, [W * x for x in (0.25, 0.14, 0.08, 0.08, 0.19, 0.13, 0.13)], small=True)]


def _rain_table(ctx) -> list:
    """Water damage: the hourly rain gauges within 30 km, the day before, the day and the day after."""
    days = [(-1, "Veille"), (0, "Jour"), (1, "Lendemain")]
    rows = [["Station", "Distance"] + [f"{lbl} {(ctx.day.day + timedelta(days=o)):%d/%m}" for o, lbl in days]
            + ["Max en 1 h", "Heure (fin)"]]
    for sd in [x for x in ctx.stations if x.station.distance_km <= NEAR_KM_DEFAULT
               and any(h.rr1 is not None for h in ctx.day_hours(x))][:8]:
        cells = []
        for o, _ in days:
            hours = ctx.day_hours(sd, o)
            total, missing = mf.rain_total(hours, ctx.day.hours if o == 0 else 24)
            cells.append("—" if total is None or missing > 12 else f"{'au moins ' if missing else ''}{num(total)} mm")
        wet = max((h for h in ctx.day_hours(sd) if h.rr1 is not None), key=lambda h: (h.rr1, -h.t.timestamp()))
        rows.append([esc(station_label(sd.station.name)), sd.station.where, *cells[:1],
                     P(f"<b>{cells[1]}</b>", "cell"), cells[2], f"{num(wet.rr1)} mm", hm(wet.t, True)])
    if len(rows) == 1:
        return []
    return [table(rows, [W * x for x in (0.24, 0.13, 0.13, 0.15, 0.13, 0.11, 0.11)], small=True)]


def page2(ctx) -> list:
    out = [PageBreak(), P("Constatations", "h1"), _where(ctx), Spacer(1, 5), _findings_table(ctx), Spacer(1, 3),
           P("<i>Chaque constatation nomme sa station, sa distance et sa direction. La grêle et les orages ne sont "
             "notés que par quelques stations principales : leur absence aux stations ne prouve pas leur absence à "
             "l'adresse.</i>", "small")]
    if ctx.kind == "grele":
        out += [Spacer(1, 12), KeepTogether([P(f"Orage et grêle du {day_fr(ctx.day.day)}, station par station", "h2"),
                                             P("Stations principales de Météo-France, de la plus proche à la plus "
                                               "éloignée. Heures d'orage : temps présent noté chaque heure (heure de "
                                               "Paris). « — » : la station ne l'observe pas.", "small"),
                                             Spacer(1, 3), *_storm_table(ctx)])]
        out += [Spacer(1, 10), KeepTogether([P("Veille et lendemain", "h2"),
                                             P("Un orage passe souvent minuit, et la date d'un sinistre de grêle "
                                               "n'est pas toujours sûre : ce que les stations ont noté les jours "
                                               "voisins.", "small"), Spacer(1, 3), *_observed(ctx)])]
    elif ctx.kind == "eau" and (rain := _rain_table(ctx)):
        out += [Spacer(1, 12), KeepTogether([P("Pluviomètres à moins de 30 km, jour par jour", "h2"),
                                             P("Pluie de 0h à 24h, heure de Paris, aux pluviomètres horaires, du "
                                               "plus proche au plus éloigné. La veille compte : un sol déjà gorgé "
                                               "d'eau déborde plus vite.", "small"), Spacer(1, 3), *rain])]
    elif ctx.kind in ("tempete", "autre"):
        out += [Spacer(1, 12), KeepTogether([P(f"Rafales du {day_fr(ctx.day.day)}, station par station", "h2"),
                                             P("Stations qui mesurent le vent, de la plus proche à la plus "
                                               "éloignée. En rouge : 100 km/h ou plus.", "small"), Spacer(1, 3),
                                             *_gusts(ctx)])]
        around = _around(ctx)
        if around:
            out += [Spacer(1, 10), KeepTogether([P("Veille et lendemain", "h2"),
                                                 P("Un épisode passe souvent minuit : rafale maximale des stations "
                                                   f"à moins de {NEAR_KM_DEFAULT} km les jours voisins.", "small"),
                                                 Spacer(1, 3), *around])]
    return out


# -- technical annexes -----------------------------------------------------------------------------------------------
def _hourly(ctx, sd) -> list:
    hours = ctx.day_hours(sd)
    vis = any(h.vv is not None for h in hours)
    qual = any(h.q_fxi and h.q_fxi != "1" for h in hours)
    rows = [["Heure", "Rafale max", "à", "Vent moyen", "Direction", "Pluie", "Temp."] + (["Visibilité"] if vis else [])
            + (["Qualité"] if qual else [])]
    for h in hours:
        rows.append([hm(h.t, True), P(f"<b>{kmh(h.fxi)} km/h</b>", "cell") if h.fxi is not None else "—",
                     hm(h.gust_at), kmh_s(h.ff), direction(h.dd), "—" if h.rr1 is None else num(h.rr1) + " mm",
                     "—" if h.temp is None else num(h.temp) + " °C"]
                    + ([("—" if h.vv is None else (f"{int(h.vv)} m" if h.vv < 1000 else f"{num(h.vv / 1000)} km"))]
                       if vis else []) + ([mf.QUALITY.get(h.q_fxi, h.q_fxi or "—")] if qual else []))
    cw = [0.6, 0.8, 0.55, 0.75, 0.8, 0.6, 0.6] + ([0.7] if vis else []) + ([0.9] if qual else [])
    s = W / (sum(cw) * 72)
    return [table(rows, [c * 72 * s for c in cw], small=True)]


def annexes(ctx) -> list:
    sec = iter("ABCDEFGHIJ")
    out = [PageBreak(), P("Annexes techniques", "h1"),
           P("Le détail derrière les pages 1 et 2, pour l'assureur, un expert ou un avocat qui veut vérifier chaque "
             "chiffre.", "body"), Spacer(1, 8)]
    sd = {"gel": ctx.nearest_with("temp", NEAR_KM_DEFAULT),
          "route": ctx.nearest_with("vv", mf.RADIUS_KM)}.get(ctx.kind, ctx.primary)
    if ctx.kind not in SHORT and sd is not None:
        out += [P(f"{next(sec)}. Heure par heure à {esc(station_label(sd.station.name))} ({sd.station.where})", "h2"),
                P(f"Station Météo-France n° {sd.station.num}, altitude {num(sd.station.alt, 0)} m. Chaque ligne "
                  "couvre l'heure qui se termine à l'heure indiquée.", "small"), Spacer(1, 3), *_hourly(ctx, sd),
                Spacer(1, 10)]
    if ctx.kind not in SHORT:      # the short reports' own section already shows the warnings
        out += [CondPageBreak(2.2 * 72),
                P(f"{next(sec)}. Vigilance Météo-France ({ctx.vigilance.dep if ctx.vigilance else ''})", "h2"),
                *_vigilance(ctx), Spacer(1, 8)]
    if ctx.kind == "grele":        # the hail report's page 2 shows storms; the gusts go here
        out += [CondPageBreak(2.2 * 72), P(f"{next(sec)}. Rafales du jour, station par station", "h2"),
                P("En rouge : 100 km/h ou plus.", "small"), Spacer(1, 3), *_gusts(ctx), Spacer(1, 8)]
    if ctx.kind not in ("route", "grele"):   # their own sections already show the observed phenomena
        out += [CondPageBreak(1.8 * 72), P(f"{next(sec)}. Phénomènes observés aux stations principales", "h2"),
                P("Quelques stations par département notent chaque jour orage, grêle, neige, verglas et brouillard.",
                  "small"), Spacer(1, 3), *_observed(ctx), Spacer(1, 8)]
    if ctx.kind not in SHORT:      # every full report keeps the rain hour by hour and the gauges
        out += [CondPageBreak(1.8 * 72), P(f"{next(sec)}. Pluie à l'adresse, heure par heure", "h2"),
                *_rain_hours(ctx), Spacer(1, 6), P("Pluviomètres à moins de 30 km (24 h, de 7h à 7h)", "small"),
                *_daily_table(ctx), Spacer(1, 8)]
    if ctx.catnat:
        rows = [["Phénomène", "Début", "Fin", "Arrêté du", "JO du"]]
        f = lambda d: d.strftime("%d/%m/%Y") if d else "—"  # noqa: E731
        rows += [[a.risk, f(a.start), f(a.end), f(a.arrete), f(a.jo)] for a in ctx.catnat]
        out += [P(f"{next(sec)}. Catastrophe naturelle", "h2"),
                table(rows, [W * x for x in (0.36, 0.16, 0.16, 0.16, 0.16)], small=True), Spacer(1, 8)]
    out += [CondPageBreak(3 * 72), P(f"{next(sec)}. Ce que ce relevé établit, et ce qu'il n'établit pas", "h2"),
            *[P(x, "small") for x in LIMITS], Spacer(1, 8),
            CondPageBreak(2.5 * 72), P(f"{next(sec)}. Sources", "h2"), *sources(ctx)]
    raw = annex(ctx)
    if raw:            # the rows as published, nearest station only
        cut = next((i for i, x in enumerate(raw[1:], 1) if isinstance(x, PageBreak)), len(raw))
        raw = raw[:cut]
        raw[1] = P(f"{next(sec)}. Lignes Météo-France telles que publiées, "
                   f"{esc(station_label((sd or ctx.primary).station.name)) if (sd or ctx.primary) else ''}", "h2")
        out += raw
    return out


def render_report(ctx) -> bytes:
    where = ctx.loc.matched_address or ctx.loc.input_address
    f = cover(ctx)
    if ctx.kind in SHORT:
        f += [PageBreak(), *SHORT[ctx.kind][2](ctx)]
    f += page2(ctx)
    f += annexes(ctx)
    return render(f, ctx.report_id, f"{PRODUCT_FR} — {where} — {ctx.day.day.isoformat()}", pagesize=A4,
                  footer=footer_fr, author=PRODUCT_FR)


def sources(ctx) -> list:
    """The sources, compact: one row per kind of source; Météo-France's station files listed by name and short
    SHA-256 in small print (a report near a département border reads a dozen of them)."""
    from . import areamap as fr_areamap, catnat as catnat_src, comephore as cph, quotidien, vigilance as vg
    from .geocode import ATTRIBUTION as BAN_ATTRIBUTION
    src = ctx.snap.sources
    out = [P("Chaque source est conservée telle que reçue, avec l'heure de récupération et son empreinte SHA-256 "
             "(16 premiers caractères ci-dessous). Le même jeu de données produit toujours le même fichier et la "
             "même référence.", "small"), Spacer(1, 3)]

    def short(s):
        if s["status"] != "ok":
            return f"indisponible : {esc(s.get('error', '')[:60])}"
        p = s.get("params") or {}
        return (p.get("file_sha256") or s.get("sha256", ""))[:16] + "…"

    def when(names):
        return max(src[n]["retrieved_at"] for n in names).replace("T", " ").replace("+00:00", "")[:16]

    rows = [["Source", "Récupérée (UTC)", "Empreinte"]]
    tiles = sorted(n for n in src if n.startswith(fr_areamap.PREFIX + "_"))
    if tiles:
        ok = sum(1 for n in tiles if src[n]["status"] == "ok")
        rows.append([P(f"IGN, Plan IGN v2 : fond de carte ({plural(ok, 'tuile')})", "tiny"), when(tiles),
                     "dans le manifeste"])
    single = [("ban_search", "Base Adresse Nationale (recherche)"), ("ban_reverse", "Base Adresse Nationale (point)"),
              ("georisques_catnat", "Géorisques, arrêtés de catastrophe naturelle"),
              (vg.NAME, "Météo-France, bulletins de vigilance"), (cph.NAME, "Météo-France, réanalyse COMEPHORE")]
    for name, label in single:
        for n in [x for x in src if x == name or (name.startswith("ban_") and x.startswith(name))]:
            p = src[n].get("params") or {}
            extra = (f" ({plural(len(p['bulletins']), 'bulletin')})" if p.get("bulletins") else "") + (
                f" ({plural(len(p['files']), 'fichier horaire', 'fichiers horaires')})" if p.get("files") else "")
            rows.append([P(esc(label + extra), "tiny"), when([n]), short(src[n])])
    for prefix, label in ((mf.PREFIX, "Météo-France, données horaires des stations"),
                          (quotidien.PREFIX, "Météo-France, données quotidiennes des stations")):
        names = sorted(n for n in src if n.startswith(prefix))
        if not names:
            continue
        files = "<br/>".join(f"{esc(n.removeprefix(prefix))}.csv.gz · {short(src[n])}" for n in names)
        rows.append([P(f"{label} ({plural(len(names), 'fichier')})<br/><font size=5.6 color='#5b6675'>{files}"
                       "</font>", "tiny"), when(names), "par fichier, ci-contre"])
    out.append(table(rows, [W * 0.62, W * 0.17, W * 0.21], small=True))
    out.append(Spacer(1, 4))
    out.append(P(f"Données : {mf.LICENCE}. Adresses : {BAN_ATTRIBUTION}. Fond de carte : IGN, Plan IGN v2, Licence "
                 f"Ouverte. Catastrophes naturelles : {catnat_src.ATTRIBUTION}. Codes qualité Météo-France : "
                 + " ; ".join(f"{k} = {v}" for k, v in mf.QUALITY.items()) + ".", "small"))
    return out
