"""Proposed French report layout (v2), to compare with the current one (sections.render_report).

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

from ..pdf import ACCENT, INK, MUTED, RULE, SHADE, P, esc, render, table
from . import NEAR_KM_DEFAULT, PRODUCT_FR, THRESHOLDS_KMH, meteofrance as mf, perils
from .chart import HourChart, Panel, Series, LIGHT, STRONG as CSTRONG, _rain_panel, _src, _temp_panel
from .fmt import day_fr, direction, hm, kmh, kmh_s, num, plural, station_label
from .sections import (LIMITS, SHORT, W, Legend, StationMap, _head, _observed, _rain_hours, _sources,
                       _vigilance, _daily_table, annex, footer_fr, tiles_table)

GREEN = colors.HexColor("#1f6b3a")
RED = colors.HexColor("#a33a2b")

# The phenomena that always belong to a claim type (perils.ROWS keys); the others show only when notable.
CORE = {"tempete": ("vent", "vigilance"), "grele": ("orage", "vent", "vigilance"),
        "eau": ("pluie", "vigilance", "catnat"), "gel": ("froid", "vigilance"),
        "route": ("visibilite", "froid", "pluie", "vigilance"),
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
    rows, quiet = [], []
    for k in order:
        if k in core or _notable(ctx, k):
            rows += perils.ROWS[k](ctx)
        else:
            quiet.append(NAMES[k])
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
        if seen:
            return (f"Grêle observée ce jour-là à {station_label(seen[0].station.name)}, {seen[0].station.where}",
                    "Observation d'une station principale de Météo-France.", RED)
        if storm:
            return (f"Orage observé à {station_label(storm[0].station.name)}, {storm[0].station.where} ; "
                    "pas de grêle notée aux stations", "La grêle tombe en couloirs étroits : son absence aux "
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
    if ctx.kind in ("eau", "grele"):
        panels = [_rain_panel(ctx, height=62)] + ([] if ctx.kind == "eau" else [])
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
        out += [StationMap(ctx), Spacer(1, 4), Legend(), Spacer(1, 6)]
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


def page2(ctx) -> list:
    out = [PageBreak(), P("Constatations", "h1"), _where(ctx), Spacer(1, 5), _findings_table(ctx), Spacer(1, 3),
           P("<i>Chaque constatation nomme sa station, sa distance et sa direction. La grêle et les orages ne sont "
             "notés que par quelques stations principales : leur absence aux stations ne prouve pas leur absence à "
             "l'adresse.</i>", "small")]
    if ctx.kind in ("tempete", "grele", "autre"):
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
    if ctx.kind != "route":        # the road report's own section already shows the observed phenomena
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
    from .sections import BAN_ATTRIBUTION, catnat_src, comephore as cph, fr_areamap, quotidien, vg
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
