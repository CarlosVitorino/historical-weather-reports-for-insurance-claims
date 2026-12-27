"""The Belgian report, page by page (A4), in the language the buyer chose.

Page 1 is the whole answer: the Royal Decree's question in one sentence (100 km/h at the nearest RMI station?), the
map, four key facts and the day's curve. Page 2: the findings, every station's gust, the days around. Annexes: the
reference station hour by hour, the RMI's 10-minute rows around the peak as published, limits and method, sources.
Built-in PDF fonts only cover WinAnsi: no "≥" or "→" in printed text.
"""
from datetime import datetime, timedelta, timezone

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import CondPageBreak, KeepTogether, PageBreak, Paragraph, Spacer, Table, TableStyle

from ...pdf import ACCENT, INK, MUTED, RULE, SHADE, Lockup, P, esc, render, table
from ..fr.chart import LIGHT, RAIN, STRONG as CSTRONG, WARM, HourChart, Panel, Series
from . import LOWER_KMH, NEAR_KM, THRESHOLD_KMH
from .bemap import Legend, StationMap
from .fmt import BRUSSELS, Fmt
from .report import ReportContext, kmh

W = A4[0] - 1.5 * 72
GREEN = colors.HexColor("#1f6b3a")
RED = colors.HexColor("#a33a2b")
AMBERBAR = colors.HexColor("#c98a1b")
_VERDICT = ParagraphStyle("bev", fontName="Helvetica-Bold", fontSize=13, leading=16.5, textColor=INK)
_VSUB = ParagraphStyle("bevs", fontName="Helvetica", fontSize=8.6, leading=11.6, textColor=INK)
_LBL = ParagraphStyle("bel", fontName="Helvetica", fontSize=6.6, leading=8, textColor=MUTED)
_VAL = ParagraphStyle("bevl", fontName="Helvetica-Bold", fontSize=15, leading=18, textColor=INK)
_DET = ParagraphStyle("bed", fontName="Helvetica", fontSize=7.6, leading=9.4, textColor=INK)
_CELL = ParagraphStyle("bec", fontName="Helvetica", fontSize=8, leading=10, textColor=INK)
_TINY = ParagraphStyle("bet", fontName="Helvetica", fontSize=7, leading=8.4, textColor=INK)
_RED = ParagraphStyle("ber", fontName="Helvetica-Bold", fontSize=7.4, leading=8.6, textColor=RED)
_BOLD = ParagraphStyle("beb", fontName="Helvetica-Bold", fontSize=7.4, leading=8.6, textColor=INK)
_NOTE = ParagraphStyle("ben", fontName="Helvetica", fontSize=6.4, leading=7.6, textColor=colors.HexColor("#8a5a12"))


def _u(f: Fmt, text: str) -> str:
    """km/h → km/u in Dutch text built from shared pieces."""
    return text.replace("km/h", "km/u") if f.lang == "nl" else text


class Chart(HourChart):
    def __init__(self, f: Fmt, *a, **kw):
        super().__init__(*a, **kw)
        self.tz, self.caption, self.decimal = BRUSSELS, f.t("r.chart.caption"), f.t("decimal")
        if f.lang != "fr":
            self.hour_label = lambda h: f"{h:02d}" if f.lang == "en" else f"{h} u"


# -- page 1 ----------------------------------------------------------------------------------------------------------
def head(ctx: ReportContext, f: Fmt) -> list:
    t, loc = f.t, ctx.loc
    got = datetime.fromisoformat(ctx.snap.frozen_at) if ctx.snap.frozen_at else None
    ref = t("r.ref", report_id=ctx.report_id, date=f.date(got.date()) if got else "—",
            time=got.astimezone(timezone.utc).strftime("%H:%M") if got else "—")
    return [Lockup(t("r.title")), Spacer(1, 6), P(ref, "small"), Spacer(1, 12),
            P(esc(loc.matched_address or loc.input_address), "big"),
            P(t("r.dateline", date=f.date_long(ctx.day.day), offset=f.offset(ctx.day.day)), "body"), Spacer(1, 6)]


def verdict(ctx: ReportContext, f: Fmt) -> tuple[str, str, colors.Color]:
    t = f.t
    p = ctx.primary
    km = NEAR_KM
    if p is None:
        return t("r.v.none"), t("r.v.none_text", km=km), MUTED
    g = ctx.peak(p)
    v = kmh(g.gust_ms)
    speed = f.kmh(g.gust_ms, at_least=bool(ctx.gaps(p)) and v < THRESHOLD_KMH)
    if v >= THRESHOLD_KMH:
        headline, bar = t("r.v.reached", threshold=THRESHOLD_KMH, speed=speed, time=f.obs_time(g)), RED
    elif v >= LOWER_KMH:
        headline, bar = t("r.v.lower", threshold=THRESHOLD_KMH, lower=LOWER_KMH, speed=speed), AMBERBAR
    else:
        headline, bar = t("r.v.below", threshold=THRESHOLD_KMH, speed=speed), GREEN
    sub = [t("r.v.station", station=esc(p.station.name), where=f.where(p.station))]
    n, m = ctx.count_at(THRESHOLD_KMH)
    sub.append(t("r.v.count", n=n, m=m, km=km, threshold=THRESHOLD_KMH) if m else t("r.v.count_none", km=km))
    s = ctx.strongest_near
    if s is not None and s is not p:
        sub.append(t("r.v.strongest", km=km, speed=f.kmh(ctx.peak(s).gust_ms), station=esc(s.station.name),
                     where=f.where(s.station)))
    sub.append(f'<font color="#5b6675">{t("r.v.law", threshold=THRESHOLD_KMH)}</font>')
    return _u(f, headline), _u(f, " ".join(sub)), bar


def verdict_box(ctx, f) -> Table:
    headline, sub, bar = verdict(ctx, f)
    t = Table([[Paragraph(headline, _VERDICT)], [Paragraph(sub, _VSUB)]], colWidths=[W])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), SHADE), ("LINEBEFORE", (0, 0), (0, -1), 4, bar),
                           ("LEFTPADDING", (0, 0), (-1, -1), 11), ("RIGHTPADDING", (0, 0), (-1, -1), 9),
                           ("TOPPADDING", (0, 0), (-1, 0), 7), ("BOTTOMPADDING", (0, -1), (-1, -1), 7)]))
    return t


def tiles(ctx: ReportContext, f: Fmt) -> list[tuple[str, str, str]]:
    t, w = f.t, ctx.window()
    out = []
    p = ctx.primary
    if p:
        g = ctx.peak(p)
        out.append((t("r.tile.gust"), f.kmh(g.gust_ms), f"{f.obs_time(g)} · {p.station.name}, {f.where(p.station)}"))
    else:
        out.append((t("r.tile.gust"), t("r.tile.none"), ""))
    n, m = ctx.count_at(THRESHOLD_KMH)
    out.append((_u(f, t("r.tile.count", threshold=THRESHOLD_KMH)), t("r.tile.count_value", n=n, m=m),
                t("r.tile.count_note", km=NEAR_KM)))
    rs = ctx.rain_station()
    if rs:
        total, gaps = rs.precip(w.start_utc, w.end_utc)
        out.append((t("r.tile.rain"), f.t("at_least", value=f.mm(total)) if gaps > 6 else f.mm(total),
                    f"{rs.station.name}, {f.where(rs.station)}"))
    else:
        out.append((t("r.tile.rain"), t("r.tile.none"), ""))
    ts = ctx.temp_station()
    if ts:
        lo, hi = ts.temps(w.start_utc, w.end_utc)
        out.append((t("r.tile.temp"), f"{f.num(lo.temp_c, 1)} / {f.num(hi.temp_c, 1)} °C",
                    f"{ts.station.name}, {f.where(ts.station)}"))
    else:
        out.append((t("r.tile.temp"), t("r.tile.none"), ""))
    return out


def tiles_table(ctx, f) -> Table:
    cells = [[Paragraph(esc(lbl.upper()), _LBL), Paragraph(esc(val), _VAL), Paragraph(esc(det), _DET)]
             for lbl, val, det in tiles(ctx, f)]
    tb = Table([cells], colWidths=[W / 4] * 4, hAlign="LEFT")
    tb.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("BOX", (0, 0), (-1, -1), 0.6, RULE),
                            ("LINEBEFORE", (1, 0), (-1, -1), 0.6, RULE),
                            ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                            ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, -1), (-1, -1), 8)]))
    return tb


def _src(sd, f) -> list[str]:
    return [sd.station.name, f.where(sd.station)] if sd else [f.t("r.tile.none")]


def day_chart(ctx, f, compact: bool = True) -> HourChart:
    t = f.t
    p = ctx.primary
    hours = ctx.hours(p)
    gusts = [(h.t, kmh(h.gust_ms)) for h in hours]
    mean = [(h.t, kmh(h.wind_ms)) for h in hours]
    top = max([v for _, v in gusts if v is not None] + [0])
    wind = Panel(_u(f, t("r.chart.gust")), _src(p, f) + [t("r.chart.gust_note")],
                 [Series(mean, LIGHT, width=0.8, dots=False), Series(gusts, ACCENT)],
                 rules=[(THRESHOLD_KMH, _u(f, f"{THRESHOLD_KMH} km/h"), CSTRONG)] if top > 70 else [],
                 empty=t("r.chart.empty"), height=54 if compact else 90)
    rs = ctx.rain_station()
    rain = Panel(t("r.chart.rain"), _src(rs, f), [Series([(h.t, h.precip_mm) for h in ctx.hours(rs)], RAIN,
                                                         bars=True)], empty=t("r.chart.empty"), height=32)
    ts = ctx.temp_station()
    temp = Panel(t("r.chart.temp"), _src(ts, f), [Series([(h.t, None if h.temp_c is None else round(h.temp_c, 1))
                                                          for h in ctx.hours(ts)], WARM)],
                 floor_zero=False, rules=[(0, "0 °C", RAIN)], empty=t("r.chart.empty"), height=32)
    return Chart(f, [wind, rain, temp], ctx.day.start_utc, ctx.day.hours, W)


def cover(ctx, f) -> list:
    out = head(ctx, f) + [verdict_box(ctx, f), Spacer(1, 8), StationMap(ctx, f), Spacer(1, 4), Legend(f),
                          Spacer(1, 6), tiles_table(ctx, f), Spacer(1, 8),
                          KeepTogether([P(f.t("r.chart.heading"), "h2"), day_chart(ctx, f)]), Spacer(1, 4),
                          P(f"<i>{f.t('r.p1.note')}</i>", "small")]
    return out


# -- page 2 ----------------------------------------------------------------------------------------------------------
def findings(ctx: ReportContext, f: Fmt) -> list:
    t, loc, w = f.t, ctx.loc, ctx.window()
    km = NEAR_KM
    method = t("r.find.method.pin") if loc.method == "pin" else t("r.find.method.address")
    rows = []

    def at(o, sd):
        return t("r.find.value_at", value=f.kmh(o.gust_ms), time=f.obs_time(o), station=esc(sd.station.name),
                 where=f.where(sd.station))
    p = ctx.primary
    rows.append((t("r.find.gust_nearest"), at(ctx.peak(p), p) if p else t("r.find.none", km=km)))
    s = ctx.strongest_near
    rows.append((t("r.find.gust_near", km=km), at(ctx.peak(s), s) if s else t("r.find.none", km=km)))
    a, m = ctx.count_at(THRESHOLD_KMH)
    b, _ = ctx.count_at(LOWER_KMH)
    rows.append((t("r.find.count", km=km), t("r.find.count_value", a=a, b=b, m=m, threshold=THRESHOLD_KMH,
                                             lower=LOWER_KMH) if m else t("r.find.none", km=km)))
    if ctx.reached is not None:
        rows.append((t("r.find.threshold", threshold=THRESHOLD_KMH),
                     t("r.find.reached") if ctx.reached else t("r.find.not_reached", lower=LOWER_KMH)))
    rs = ctx.rain_station()
    if rs:
        total, gaps = rs.precip(w.start_utc, w.end_utc)
        wet = max((h for h in ctx.hours(rs) if h.precip_mm is not None), key=lambda h: h.precip_mm, default=None)
        where = f" — {esc(rs.station.name)}, {f.where(rs.station)}"
        if total and wet and wet.precip_mm:
            rows.append((t("r.find.rain"), t("r.find.rain_value", total=f.mm(total), hour_mm=f.mm(wet.precip_mm),
                                             hour=f.hour_range(wet.t)) + where))
        else:
            rows.append((t("r.find.rain"), t("r.find.rain_dry") + where))
        gauges = [(sd, sd.precip(w.start_utc, w.end_utc)[0]) for sd in ctx.stations
                  if sd.station.network == "aws" and sd.station.distance_km <= km]
        gauges = [(sd, v) for sd, v in gauges if v is not None]
        if len(gauges) > 1:
            sd, v = max(gauges, key=lambda x: x[1])
            rows.append((t("r.find.rain_max", km=km), f"<b>{f.mm(v)}</b> — {esc(sd.station.name)}, "
                                                      f"{f.where(sd.station)}"))
    else:
        rows.append((t("r.find.rain"), t("r.find.none", km=km)))
    ts = ctx.temp_station()
    if ts:
        lo, hi = ts.temps(w.start_utc, w.end_utc)
        rows.append((t("r.find.temp"), t("r.find.temp_value", low=f.temp(lo.temp_c), low_t=f.time(lo.t),
                                         high=f.temp(hi.temp_c), high_t=f.time(hi.t))
                     + f" — {esc(ts.station.name)}, {f.where(ts.station)}"))
        frost = sum(1 for h in ctx.hours(ts) if h.temp_c is not None and h.temp_c <= 0)
        rows.append((t("r.find.frost"), t("r.find.frost_value", n=frost, station=esc(ts.station.name)) if frost
                     else t("r.find.frost_none", station=esc(ts.station.name))))
    rows.append((t("r.find.warnings"), f'<font color="#5b6675">{t("r.find.warnings_value")}</font>'))
    data = [[Paragraph(esc(k), _CELL), Paragraph(_u(f, v), _CELL)] for k, v in rows]
    tb = Table(data, colWidths=[W * 0.34, W * 0.66])
    tb.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 0), (-1, -1), 0.4, RULE),
                            ("ROWBACKGROUNDS", (0, 0), (-1, -1), [colors.white, SHADE]),
                            ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
    commune = loc.commune or "—"
    place = t("r.find.place", commune=esc(commune), lat=f"{loc.lat:.5f}".replace(".", t("decimal")),
              lon=f"{loc.lon:.5f}".replace(".", t("decimal")), method=method)
    return [P(t("r.find.heading"), "h1"), P(place, "small"), Spacer(1, 5), tb, Spacer(1, 4),
            P(f"<i>{t('r.find.note')}</i>", "small")]


def gust_table(ctx: ReportContext, f: Fmt) -> list:
    t, w = f.t, ctx.window()
    head = [t("r.gusts.station"), t("r.gusts.network"), t("r.gusts.distance"), t("r.gusts.alt"), t("r.gusts.peak"),
            t("r.gusts.time"), t("r.gusts.dir"), t("r.gusts.mean")]
    rows = [head]
    for sd in ctx.stations:
        st = sd.station
        g = ctx.peak(sd)
        alt = f"{st.altitude:.0f} m" if st.altitude is not None else "—"
        net = st.network.upper()
        if g is None:
            why = t("r.gusts.unavailable") if sd.status == "unavailable" else t("r.gusts.no_data")
            rows.append([st.name, net, f.where(st), alt, Paragraph(f'<font color="#5b6675">{why}</font>', _TINY),
                         "", "", ""])
            continue
        v = kmh(g.gust_ms)
        gaps = ctx.gaps(sd)
        txt = f.kmh(g.gust_ms, at_least=bool(gaps) and v < THRESHOLD_KMH)
        notes = []
        if gaps:
            notes.append(t("r.gusts.gaps", n=gaps))
        if not g.checked:
            notes.append(t("r.gusts.provisional"))
        cell = [Paragraph(esc(txt), _RED if v >= THRESHOLD_KMH else _BOLD)]
        if notes:
            cell.append(Paragraph(esc(", ".join(notes)), _NOTE))
        mean = max((o.wind_ms for o in sd.within(w.start_utc, w.end_utc) if o.wind_ms is not None), default=None)
        d = f"{f.direction(g.wind_dir)} ({g.wind_dir:.0f}°)" if g.wind_dir is not None else "—"
        rows.append([st.name, net, f.where(st), alt, cell, f.obs_time(g), d, f.kmh(mean)])
    tb = table(rows, [W * x for x in (0.21, 0.08, 0.14, 0.07, 0.17, 0.11, 0.11, 0.11)], small=True)
    return [KeepTogether([P(t("r.gusts.heading", date=f.date(ctx.day.day)), "h2"),
                          P(_u(f, t("r.gusts.lede", threshold=THRESHOLD_KMH)), "small"), Spacer(1, 4), tb]),
            Spacer(1, 3), P(f"<i>{_u(f, t('r.gusts.note'))}</i>", "small")]


def days_table(ctx: ReportContext, f: Fmt) -> list:
    t = f.t
    near = [s for s in ctx.stations if ctx.peak(s) or ctx.peak(s, -1) or ctx.peak(s, 1)][:5]
    if not near:
        return []
    d = ctx.day.day
    rows = [[t("r.gusts.station"), t("r.gusts.distance"), t("r.days.before", d=f.day_month(d - timedelta(days=1))),
             t("r.days.day", d=f.day_month(d)), t("r.days.after", d=f.day_month(d + timedelta(days=1)))]]
    for sd in near:
        cells = [sd.station.name, f.where(sd.station)]
        for off in (-1, 0, 1):
            g = ctx.peak(sd, off)
            cells.append(t("r.days.value", speed=f.kmh(g.gust_ms), time=f.obs_time(g)) if g else "—")
        rows.append(cells)
    tb = table(rows, [W * x for x in (0.24, 0.16, 0.2, 0.2, 0.2)], small=True)
    return [KeepTogether([P(t("r.days.heading"), "h2"), P(t("r.days.lede"), "small"), Spacer(1, 4), tb])]


def page2(ctx, f) -> list:
    return [PageBreak(), *findings(ctx, f), Spacer(1, 12), *gust_table(ctx, f), Spacer(1, 12), *days_table(ctx, f)]


# -- annexes ---------------------------------------------------------------------------------------------------------
def annex_hours(ctx, f, n: int) -> list:
    t = f.t
    p = ctx.primary or (ctx.stations[0] if ctx.stations else None)
    if p is None:
        return []
    st = p.station
    alt = f"{st.altitude:.0f} m" if st.altitude is not None else "—"
    rows = [[t("r.col.hour"), t("r.col.gust"), t("r.col.mean"), t("r.col.dir"), t("r.col.temp"), t("r.col.rain"),
             t("r.col.rh"), t("r.col.pressure")]]
    for h in ctx.hours(p):
        g = kmh(h.gust_ms)
        rows.append([f.hour_range(h.t),
                     Paragraph(f.kmh(h.gust_ms), _RED if g is not None and g >= THRESHOLD_KMH else _TINY),
                     f.kmh(h.wind_ms), f.direction(h.wind_dir) if h.wind_dir is not None else "—",
                     f.temp(None if h.temp_c is None else round(h.temp_c, 1)), f.mm(h.precip_mm),
                     "—" if h.humidity is None else f"{h.humidity:.0f} %",
                     "—" if h.pressure is None else f"{f.num(h.pressure, 1)} hPa"])
    tb = table(rows, [W * x for x in (0.15, 0.13, 0.13, 0.08, 0.11, 0.1, 0.13, 0.17)], small=True)
    title = t("r.annex.heading", n=n, title=t("r.annex.hours", station=st.name))
    lede = t("r.annex.hours_lede", station=esc(st.name), network=st.network.upper(), where=f.where(st), alt=alt)
    return [PageBreak(), P(esc(title), "h1"), P(lede, "small"), Spacer(1, 4), tb]


def annex_rows(ctx, f, n: int) -> list:
    """The RMI's own 10-minute rows around the reference station's peak, unchanged (UTC, m/s)."""
    t = f.t
    p = ctx.primary
    if p is None or p.station.network != "aws":
        return []
    g = ctx.peak(p)
    rows = [[t("r.col.utc"), "WIND_GUSTS_SPEED", "WIND_SPEED", "WIND_DIRECTION", "TEMP", "PRECIP", t("r.col.checked")]]
    for o in p.within(g.t - timedelta(hours=1, minutes=1), g.t + timedelta(hours=1)):
        mark = _RED if o.t == g.t else _TINY
        rows.append([o.t.strftime("%Y-%m-%d %H:%M"), Paragraph(f.num(o.gust_ms, 2), mark), f.num(o.wind_ms, 2),
                     "—" if o.wind_dir is None else f"{o.wind_dir:.0f}", f.num(o.temp_c, 1), f.num(o.precip_mm, 1),
                     t("r.yes") if o.checked else t("r.no")])
    tb = table(rows, [W * x for x in (0.2, 0.17, 0.14, 0.15, 0.1, 0.1, 0.14)], small=True)
    title = t("r.annex.heading", n=n, title=t("r.annex.rows"))
    return [Spacer(1, 14), CondPageBreak(200), P(esc(title), "h1"),
            P(t("r.annex.rows_lede", station=esc(p.station.name)), "small"), Spacer(1, 4), tb]


def annex_limits(ctx, f, n: int) -> list:
    t = f.t
    out = [Spacer(1, 14), CondPageBreak(160), P(esc(t("r.annex.heading", n=n, title=t("r.annex.limits"))), "h1")]
    for i in range(1, 7):
        out += [P(_u(f, esc(t(f"r.limits.{i}"))), "body"), Spacer(1, 4)]
    return out


def annex_sources(ctx, f, n: int) -> list:
    t = f.t
    src = ctx.snap.sources
    rows = [[t("r.src.name"), t("r.src.licence"), t("r.src.retrieved"), t("r.src.status")]]
    labels = [("rmi_aws_station", t("r.src.stations"), "CC BY 4.0"), ("rmi_synop_station", t("r.src.stations"),
              "CC BY 4.0"), ("rmi_aws_10min", t("r.src.aws"), "CC BY 4.0"), ("rmi_synop_data", t("r.src.synop"),
              "CC BY 4.0")]
    labels += [(k, t("r.src.address"), "") for k in sorted(src) if k.split("_")[0] in ("vl", "bxl", "wal")]
    seen = set()
    for key, label, lic in labels:
        s = src.get(key)
        if s is None or (key.startswith("rmi_") and key.endswith("_station") and label in seen):
            continue
        seen.add(label)
        status = t("r.src.ok") if s["status"] == "ok" else t("r.src.unavailable")
        rows.append([Paragraph(esc(label) + f'<br/><font size="6" color="#5b6675">{esc(s["url"])[:90]}</font>',
                               _TINY), lic, s["retrieved_at"].replace("T", " ").replace("+00:00", "")[:16] + " UTC",
                     status])
    tb = table(rows, [W * x for x in (0.55, 0.13, 0.2, 0.12)], small=True)
    return [Spacer(1, 14), CondPageBreak(160), P(esc(t("r.annex.heading", n=n, title=t("r.annex.sources"))), "h1"),
            tb, Spacer(1, 6), P(esc(t("r.src.credit")), "small")]


def render_report(ctx: ReportContext) -> bytes:
    f = Fmt(ctx.lang)
    where = ctx.loc.matched_address or ctx.loc.input_address
    flow = cover(ctx, f) + page2(ctx, f)
    n = 1
    for part in (annex_hours, annex_rows, annex_limits, annex_sources):
        chunk = part(ctx, f, n)
        if chunk:
            flow += chunk
            n += 1
    return render(flow, ctx.report_id, f"{f.t('r.product')} — {where} — {ctx.day.day.isoformat()}", pagesize=A4,
                  footer=lambda page, total, rid: f.t("r.footer", page=page, total=total, report_id=rid),
                  author=f.t("r.product"))
