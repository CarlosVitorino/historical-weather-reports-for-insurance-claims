"""The /fr landing page's pictures, drawn from the real sample reports (scripts/fr_sample.py writes static/fr/art.json).

Light mini-charts for "Ce que vous obtenez" (same style as static/wind-chart.svg on the US home), navy card headers
for the claim types that have no open-licence photo, and the facts beside each. Nothing here is invented: every
curve and number comes from the sample's snapshot.
"""
from html import escape

from . import THRESHOLDS_KMH, meteofrance as mf, perils
from .fmt import hm, kmh, num, station_label

INK, FAINT, GRID = "#14202e", "#7b8899", "#e3e8ee"
NAVY, NAVY2, AMBER, SKY = "#1c3554", "#9db4cc", "#f2a93b", "#3d7fc2"
MONO = "Geist Mono,monospace"
SANS = "Geist,sans-serif"


def where_en(where: str) -> str:
    """'12,4 km SSO' → '12.4 km SSW': the French distance-and-direction in English."""
    if where == "à l'adresse":
        return "at the address"
    km, _, comp = where.partition(" km ")
    return f"{km.replace(',', '.')} km {comp.replace('O', 'W')}"


VIGILANCE_EN = {"vert": "Green", "jaune": "Yellow", "orange": "Orange", "rouge": "Red"}
PHENOMENA_EN = {"vent violent": "violent wind", "pluie-inondation": "rain-flood", "orages": "thunderstorms",
                "crues": "floods", "neige-verglas": "snow-ice", "grand froid": "extreme cold", "canicule": "heatwave",
                "avalanches": "avalanches", "vagues-submersion": "waves-flooding", "inondation": "flooding"}


def _svg(w, h, label, body) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" '
            f'aria-label="{escape(label, quote=True)}">{body}</svg>')


def _hours_axis(x0, x1, y, n, colour=FAINT) -> str:
    out = ""
    for i, lbl in ((0, "0h"), (6, "6h"), (12, "12h"), (18, "18h"), (24, "24h")):
        x = x0 + (x1 - x0) * i / 24
        out += f'<text x="{x:.1f}" y="{y}" font-size="9.5" fill="{colour}" text-anchor="middle" font-family="{SANS}">{lbl}</text>'
    return out


def _x_of(ctx, x0, x1):
    start, n = ctx.day.start_utc, ctx.day.hours
    return lambda t: x0 + (x1 - x0) * (t - start).total_seconds() / 3600 / n


def wind_svg(ctx, lang: str = "fr") -> tuple[str, str]:
    """Gusts and mean wind at the nearest gust station through the day, the 100 km/h line marked."""
    sd = ctx.primary
    hours = ctx.day_hours(sd)
    W, H, L, R, T, B = 360, 132, 26, 352, 12, 110
    top = max([kmh(h.fxi) or 0 for h in hours] + [THRESHOLDS_KMH[0] + 20])
    vmax = (top // 50 + 1) * 50
    Y = lambda v: B - (B - T) * v / vmax  # noqa: E731
    X = _x_of(ctx, L, R)
    body = ""
    for v in range(0, vmax + 1, 50):
        body += (f'<line x1="{L}" x2="{R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="{GRID}"/>'
                 f'<text x="{L - 6}" y="{Y(v) + 3.5:.1f}" font-size="9.5" fill="{FAINT}" text-anchor="end" '
                 f'font-family="{MONO}">{v}</text>')
    y100 = Y(THRESHOLDS_KMH[0])
    body += (f'<line x1="{L}" x2="{R}" y1="{y100:.1f}" y2="{y100:.1f}" stroke="#d9442e" stroke-dasharray="4 3"/>'
             f'<text x="{R}" y="{y100 - 4:.1f}" font-size="9" fill="#d9442e" text-anchor="end" '
             f'font-family="{MONO}">100 km/h</text>')
    body += _hours_axis(L, R, 126, ctx.day.hours)
    mean = " ".join(f"{X(h.t):.1f},{Y(kmh(h.ff)):.1f}" for h in hours if h.ff is not None)
    body += f'<polyline points="{mean}" fill="none" stroke="{NAVY2}" stroke-width="1.6" stroke-linejoin="round"/>'
    gust = " ".join(f"{X(h.t):.1f},{Y(kmh(h.fxi)):.1f}" for h in hours if h.fxi is not None)
    body += f'<polyline points="{gust}" fill="none" stroke="{NAVY}" stroke-width="2" stroke-linejoin="round"/>'
    g = mf.max_gust(hours)
    gx, gy = X(g.t), Y(kmh(g.fxi))
    body += (f'<circle cx="{gx:.1f}" cy="{gy:.1f}" r="4.5" fill="{AMBER}" stroke="{INK}" stroke-width="1.5"/>'
             f'<text x="{gx + 8:.1f}" y="{gy + 3:.1f}" font-size="11" font-weight="600" fill="{INK}" '
             f'font-family="{SANS}">{kmh(g.fxi)} km/h · {hm(g.gust_at or g.t)}</text>')
    if lang == "en":
        return (_svg(W, H, f"Gusts measured at {station_label(sd.station.name)} through the day", body),
                f"STATION {sd.station.name.upper()} · {where_en(sd.station.where).upper()} FROM THE ADDRESS · KM/H")
    cap = f"STATION {sd.station.name.upper()} · {sd.station.where.upper()} DE L'ADRESSE"
    return _svg(W, H, f"Rafales mesurées à {station_label(sd.station.name)} pendant la journée", body), cap


def rain_svg(ctx, lang: str = "fr") -> tuple[str, str]:
    """Rain at the address hour by hour (COMEPHORE)."""
    r = ctx.rain
    W, H, L, R, T, B = 360, 132, 26, 352, 14, 110
    X = _x_of(ctx, L, R)
    top = max([h.mm or 0 for h in r.hours] + [1]) * 1.3       # headroom for the total above the bars
    step = next(st for st in (1, 2, 5, 10, 20, 25, 50) if top / st <= 3)
    vmax = step * -(-top // step)
    Y = lambda v: B - (B - T) * v / vmax  # noqa: E731
    body = _grid(L, R, Y, [step * i for i in range(int(vmax // step) + 1)], lambda v: f"{v:g}")
    bw = (R - L) / ctx.day.hours
    w = r.wettest
    for h in r.hours:
        if h.mm:
            fill = AMBER if h is w else SKY
            body += (f'<rect x="{X(h.t) - bw + 1:.1f}" y="{Y(h.mm):.1f}" width="{bw - 2:.1f}" '
                     f'height="{B - Y(h.mm):.1f}" rx="1.5" fill="{fill}"/>')
    body += _hours_axis(L, R, 126, ctx.day.hours)
    right = w is not None and X(w.t) > (L + R) / 2
    total = f"{r.total:.1f} mm that day" if lang == "en" else f"{num(r.total)} mm dans la journée"
    body += (f'<text x="{L + 8 if right else R}" y="{T + 8}" font-size="11" font-weight="600" fill="{INK}" '
             f'text-anchor="{"start" if right else "end"}" font-family="{SANS}">{total}</text>')
    if lang == "en":
        return _svg(W, H, "Rain hour by hour at the address", body), "RAIN AT THE ADDRESS · 1 KM GRID · MM PER HOUR"
    cap = "PLUIE À L'ADRESSE · MAILLE DE 1 KM · MM PAR HEURE"
    return _svg(W, H, "Pluie heure par heure à l'adresse", body), cap


def rows(ctx, lang: str = "fr") -> list[tuple[str, str]]:
    """The third card: what Météo-France observed and warned, as (text, chip)."""
    out = []
    v = ctx.vigilance
    if v and v.available:
        for p in [p for p in v.phenomena if p.max_colour >= 3][:2]:
            colour = perils.vg.COLOURS[p.max_colour]
            out.append((f"<b>{VIGILANCE_EN[colour]} warning</b> · {PHENOMENA_EN.get(p.name, p.name)}", f"dept {v.dep}")
                       if lang == "en" else (f"<b>Vigilance {colour}</b> · {p.name}", f"dép. {v.dep}"))
    for flags, what, what_en in ((("ORAG", "ECLAIR"), "Orage observé", "Thunderstorm observed"),
                                 (("GRELE", "GRESIL"), "Grêle observée", "Hail observed")):
        seen, _ = perils.observed(ctx, flags)
        if seen:
            st = seen[0].station
            out.append((f"<b>{what_en}</b> · {station_label(st.name)}", where_en(st.where)) if lang == "en"
                       else (f"<b>{what}</b> · {station_label(st.name)}", st.where))
    if ctx.catnat:
        out.append((f"<b>Natural disaster</b> · {len(ctx.catnat)} decree(s)", "town") if lang == "en"
                   else (f"<b>Catastrophe naturelle</b> · {len(ctx.catnat)} arrêté(s)", "commune"))
    return out[:4]


def header_svg(kind: str, ctx) -> str:
    """A navy 800 x 500 card header drawn from the sample's data, for claim types without a photo."""
    W, H = 800, 500
    body = f'<rect width="{W}" height="{H}" fill="#0b1a2e"/>'
    for i in range(1, 6):
        body += f'<line x1="0" x2="{W}" y1="{i * H / 6:.0f}" y2="{i * H / 6:.0f}" stroke="#16304f" stroke-width="2"/>'
    X = _x_of(ctx, 40, W - 40)
    if kind == "tempete":
        sd = ctx.primary
        hours = ctx.day_hours(sd)
        vmax = 200
        Y = lambda v: H - 90 - (H - 170) * v / vmax  # noqa: E731
        pts = [(X(h.t), Y(kmh(h.fxi))) for h in hours if h.fxi is not None]
        area = f"40,{H - 90} " + " ".join(f"{x:.0f},{y:.0f}" for x, y in pts) + f" {pts[-1][0]:.0f},{H - 90}"
        body += f'<polygon points="{area}" fill="rgba(157,180,204,.18)"/>'
        body += (f'<polyline points="{" ".join(f"{x:.0f},{y:.0f}" for x, y in pts)}" fill="none" stroke="#9db4cc" '
                 f'stroke-width="6" stroke-linejoin="round"/>')
        y100 = Y(100)
        body += f'<line x1="40" x2="{W - 40}" y1="{y100:.0f}" y2="{y100:.0f}" stroke="{AMBER}" stroke-width="3" stroke-dasharray="14 10"/>'
    elif kind == "eau":
        r = ctx.rain
        bw = (W - 80) / ctx.day.hours
        top = max(h.mm or 0 for h in r.hours) or 1
        for h in r.hours:
            if h.mm:
                hh = (H - 190) * h.mm / top
                body += (f'<rect x="{X(h.t) - bw + 4:.0f}" y="{H - 90 - hh:.0f}" width="{bw - 8:.0f}" '
                         f'height="{hh:.0f}" rx="5" fill="#3d7fc2" opacity=".85"/>')
    else:   # autre: the stations around the address by distance and bearing, rings every 10 km
        from math import cos, radians, sin
        cx, cy, per_km = W / 2, H / 2, 6.5
        for rr in (10, 20, 30):
            body += f'<circle cx="{cx}" cy="{cy}" r="{rr * per_km}" fill="none" stroke="#2c4a6e" stroke-width="2"/>'
        for sd in ctx.stations:
            st = sd.station
            g = mf.max_gust(ctx.day_hours(sd))
            if st.distance_km > 34 or g is None:
                continue
            x = cx + st.distance_km * per_km * sin(radians(st.bearing))
            y = cy - st.distance_km * per_km * cos(radians(st.bearing))
            col = "#d9442e" if kmh(g.fxi) >= THRESHOLDS_KMH[0] else "#9db4cc"
            body += f'<circle cx="{x:.0f}" cy="{y:.0f}" r="10" fill="{col}"/>'
        body += f'<circle cx="{cx}" cy="{cy}" r="16" fill="{AMBER}" stroke="#f4f1ea" stroke-width="5"/>'
    return _svg(W, H, "", body)


def _grid(L, R, Y, ticks, fmt=lambda v: f"{v:g}") -> str:
    return "".join(f'<line x1="{L}" x2="{R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="{GRID}"/>'
                   f'<text x="{L - 6}" y="{Y(v) + 3.5:.1f}" font-size="9.5" fill="{FAINT}" text-anchor="end" '
                   f'font-family="{MONO}">{fmt(v)}</text>' for v in ticks)


def _path(pts) -> str:
    """Polyline segments; a missing value breaks the line."""
    out, seg = "", []
    for p in pts + [None]:
        if p is None:
            if len(seg) > 1:
                out += (f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in seg)}" fill="none" '
                        f'stroke="{NAVY}" stroke-width="1.8" stroke-linejoin="round"/>')
            seg = []
        else:
            seg.append(p)
    return out


def week_svg(ctx, lang: str = "fr") -> tuple[str, str]:
    """Temperature over the 8 days to the date at the nearest thermometer, hours at or below 0 °C shaded."""
    from datetime import timedelta
    from ...timewin import local_day
    from . import TZ
    sd = ctx.nearest_with("temp", perils.NEAR_KM_DEFAULT)
    hours = [h for o in perils.OFFSETS_WEEK for h in ctx.day_hours(sd, o)]
    W, H, L, R, T, B = 360, 132, 26, 352, 10, 110
    start = local_day(ctx.day.day + timedelta(days=perils.OFFSETS_WEEK[0]), TZ).start_utc
    n = (ctx.day.end_utc - start).total_seconds() / 3600
    X = lambda t: L + (R - L) * (t - start).total_seconds() / 3600 / n  # noqa: E731
    vals = [h.temp for h in hours if h.temp is not None]
    lo, hi = 5 * (min(vals + [0]) // 5), 5 * (max(vals + [0]) // 5 + 1)
    Y = lambda v: B - (B - T) * (v - lo) / (hi - lo)  # noqa: E731
    bw = (R - L) / n
    body = "".join(f'<rect x="{X(h.t) - bw:.1f}" y="{T}" width="{bw + .3:.1f}" height="{B - T}" fill="#d6e6f7"/>'
                   for h in hours if h.temp is not None and h.temp <= 0)
    body += _grid(L, R, Y, range(int(lo), int(hi) + 1, 5))
    body += _path([(X(h.t), Y(h.temp)) if h.temp is not None else None for h in hours])
    for i in range(0, 8, 2):
        d = ctx.day.day + timedelta(days=perils.OFFSETS_WEEK[0] + i)
        body += (f'<text x="{L + (R - L) * i / 8:.1f}" y="126" font-size="9.5" fill="{FAINT}" text-anchor="middle" '
                 f'font-family="{SANS}">{d:%d/%m}</text>')
    cap = (f"THERMOMÈTRE {sd.station.name.upper()} · {sd.station.where.upper()} · °C SUR 8 JOURS · "
           "EN BLEU : 0 °C OU MOINS")
    if lang == "en":
        return (_svg(W, H, "Temperature hour by hour over 8 days", body),
                f"THERMOMETER {sd.station.name.upper()} · {where_en(sd.station.where).upper()} · °C OVER 8 DAYS · "
                "BLUE: 0 °C OR BELOW")
    return _svg(W, H, "Température heure par heure sur 8 jours", body), cap


def vis_svg(ctx, lang: str = "fr") -> tuple[str, str]:
    """Visibility through the day at the nearest station that measures it, capped at 10 km."""
    sd = ctx.nearest_with("vv", mf.RADIUS_KM)
    hours = ctx.day_hours(sd)
    W, H, L, R, T, B = 360, 132, 26, 352, 12, 110
    X = _x_of(ctx, L, R)
    Y = lambda v: B - (B - T) * min(v, 10) / 10  # noqa: E731
    body = _grid(L, R, Y, (0, 5, 10))
    body += (f'<line x1="{L}" x2="{R}" y1="{Y(1):.1f}" y2="{Y(1):.1f}" stroke="#d9442e" stroke-dasharray="4 3"/>'
             f'<text x="{L + 4}" y="{Y(1) - 4:.1f}" font-size="9" fill="#d9442e" '
             f'font-family="{MONO}">1 km</text>')
    body += _path([(X(h.t), Y(h.vv / 1000)) if h.vv is not None else None for h in hours])
    low = min((h for h in hours if h.vv is not None), key=lambda h: (h.vv, h.t))
    x, y = X(low.t), Y(low.vv / 1000)
    body += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.5" fill="{AMBER}" stroke="{INK}" stroke-width="1.5"/>'
    body += _hours_axis(L, R, 126, ctx.day.hours)
    cap = (f"VISIBILITÉ À {sd.station.name.upper()} · {sd.station.where.upper()} · KM · "
           f"MINIMUM {perils.vis_s(low.vv).upper()} À {hm(low.t, end=True).upper()}")
    if lang == "en":
        low_s = perils.vis_s(low.vv).replace(",", ".").upper()
        return (_svg(W, H, "Visibility hour by hour", body),
                f"VISIBILITY AT {sd.station.name.upper()} · {where_en(sd.station.where).upper()} · KM · "
                f"LOWEST {low_s} AT {hm(low.t, end=True).upper()}")
    return _svg(W, H, "Visibilité heure par heure", body), cap


__all__ = ["wind_svg", "rain_svg", "week_svg", "vis_svg", "rows", "header_svg", "where_en"]
