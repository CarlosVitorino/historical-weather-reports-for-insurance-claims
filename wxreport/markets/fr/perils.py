"""What the weather did, in short lines: the four tiles of page 1 and the "Constatations" table of page 2.

Same shape as the US report (summary.key_facts, sections.findings): each line names the record it comes from, the
station, its distance and direction. The claim type (KINDS) picks the tiles and orders the lines; every full report
shows every phenomenon, because a claim often turns on one the buyer did not expect.

Built-in PDF fonts only cover WinAnsi: no "≥" or "→" in the text.
"""
from datetime import date, timedelta

from ...pdf import esc
from . import KINDS, NEAR_KM_DEFAULT, THRESHOLDS_KMH, meteofrance as mf, vigilance as vg
from .fmt import PARIS, hm, kmh, num, plural, station_label

# Vigilance phenomena that belong with each phenomenon.
VIGILANCE_FOR = {"vent": ("1",), "pluie": ("2", "4"), "orage": ("3",), "froid": ("5", "7"), "visibilite": ("5",)}
FOG_M = 1000           # visibility below 1 km: fog (WMO definition)


def _st(s: mf.Station) -> str:
    return f"{station_label(s.name)}, {s.where}"


def _list(stations: list, limit: int = 2) -> str:
    out = " ; ".join(_st(s.station) for s in stations[:limit])
    return out + (f" et {plural(len(stations) - limit, 'autre')}" if len(stations) > limit else "")


# -- what was measured ------------------------------------------------------------------------------------------------
def gust(ctx, sd=None):
    """(station, hour of the max gust, hours without a gust) at sd or the nearest gust station."""
    sd = sd or ctx.primary
    if sd is None:
        return None
    return sd, mf.max_gust(ctx.day_hours(sd)), ctx.gust_gap(sd)


def near_gusts(ctx) -> list:
    return [s for s in ctx.gust_stations if s.station.distance_km <= NEAR_KM_DEFAULT]


def strongest_near(ctx):
    near = near_gusts(ctx)
    return max(near, key=lambda s: mf.max_gust(ctx.day_hours(s)).fxi) if near else None


def over(ctx, kmh_min: int) -> int:
    return sum(1 for s in near_gusts(ctx) if kmh(mf.max_gust(ctx.day_hours(s)).fxi) >= kmh_min)


def rain_at_address(ctx):
    r = ctx.rain
    return r if r is not None and r.available and r.total is not None else None


def gauge(ctx):
    """(station, total, missing hours, wettest hour) at the nearest hourly rain gauge."""
    sd = ctx.nearest_with("rr1", NEAR_KM_DEFAULT)
    if sd is None:
        return None
    hours = ctx.day_hours(sd)
    total, missing = mf.rain_total(hours, ctx.day.hours)
    wet = max((h for h in hours if h.rr1 is not None), key=lambda h: (h.rr1, -h.t.timestamp()), default=None)
    return sd, total, missing, wet


def wettest_daily(ctx, day: date | None = None):
    day = day or ctx.day.day
    vals = [(s, s.days[day].rr) for s in ctx.daily if s.station.distance_km <= NEAR_KM_DEFAULT
            and day in s.days and s.days[day].rr is not None]
    return (max(vals, key=lambda x: x[1]), len(vals)) if vals else (None, 0)


def observed(ctx, flags: tuple[str, ...], day: date | None = None) -> tuple[list, list]:
    """(stations that reported one of the flags that day, stations that report those flags at all)."""
    day = day or ctx.day.day
    watch = [s for s in ctx.daily if any(s.observes(f) for f in flags)]
    seen = [s for s in watch if day in s.days and any(s.days[day].flags.get(f) == 1 for f in flags)]
    return seen, watch


# Present weather (WW, WMO code 4677) at the main stations, hour by hour: when the storm and the hail were seen.
HAIL_WW = {27, 87, 88, 89, 90, 93, 94, 96, 99}          # hail or small hail, now or in the past hour
THUNDER_WW = {17, 29, *range(91, 100)}                  # thunderstorm, now or in the past hour


def ww_hours(ctx, sd, codes, offset: int = 0) -> list:
    return [h for h in ctx.day_hours(sd, offset) if h.ww in codes]


def reports_ww(ctx, sd) -> bool:
    return any(h.ww is not None for h in ctx.day_hours(sd))


def spans(hours) -> str:
    """Hours ending at t (UTC) as Paris-time ranges: '20h-22h, 23h-24h'."""
    ts = sorted(h.t for h in hours)
    if not ts:
        return ""
    out, a, b = [], ts[0] - timedelta(hours=1), ts[0]
    for t in ts[1:]:
        if t - b <= timedelta(hours=1):
            b = t
        else:
            out.append((a, b))
            a, b = t - timedelta(hours=1), t
    out.append((a, b))
    return ", ".join(f"{_h(x)}-{_h(y, True)}" for x, y in out)


def _h(t, end=False) -> str:
    return hm(t, end).replace("h00", "h")


def storm_stations(ctx) -> list:
    """Hourly stations that report the present weather, nearest first, with their storm and hail hours that day."""
    out = []
    for sd in ctx.stations:
        if reports_ww(ctx, sd):
            out.append((sd, ww_hours(ctx, sd, THUNDER_WW | HAIL_WW), ww_hours(ctx, sd, HAIL_WW)))
    return out


def temp_drop(ctx, sd):
    """(largest fall of the air temperature from one hour to the next, the hour it ended) at sd that day."""
    hours = [h for h in ctx.day_hours(sd) if h.temp is not None]
    best = None
    for a, b in zip(hours, hours[1:]):
        if b.t - a.t == timedelta(hours=1) and (best is None or a.temp - b.temp > best[0]):
            best = (a.temp - b.temp, b)
    return best if best and best[0] > 0 else None


def storm_summary(ctx):
    """(station, storm hours, hail hours) at the nearest station that saw a storm that day, else None."""
    for sd, storm, hail in storm_stations(ctx):
        if storm and sd.station.distance_km <= mf.RADIUS_KM:
            return sd, storm, hail
    return None


def temps(ctx, offsets=(0,)):
    """(station, lowest hour, its value, highest, hours at or below 0 °C, hours at or below -5 °C, hours) at the
    nearest thermometer over the given days."""
    sd = ctx.nearest_with("temp", NEAR_KM_DEFAULT)
    if sd is None:
        return None
    hours = [h for o in offsets for h in ctx.day_hours(sd, o)]
    low_of = lambda h: h.tn if h.tn is not None else h.temp  # noqa: E731
    known = [h for h in hours if low_of(h) is not None]
    if not known:
        return None
    low = min(known, key=lambda h: (low_of(h), h.t))
    high = max((h.temp for h in hours if h.temp is not None), default=None)
    return (sd, low, low_of(low), high, sum(1 for h in hours if (low_of(h) is not None and low_of(h) <= 0)),
            sum(1 for h in hours if low_of(h) is not None and low_of(h) <= -5), hours)


def longest_run(hours, limit: float = 0) -> int:
    best = run = 0
    prev = None
    for h in hours:
        v = h.tn if h.tn is not None else h.temp
        cold = v is not None and v <= limit
        run = run + 1 if cold and prev is not None and (h.t - prev).total_seconds() <= 3600 else (1 if cold else 0)
        prev = h.t
        best = max(best, run)
    return best


def coldest_daily(ctx):
    d = ctx.day.day
    vals = [(s, s.days[d].tn) for s in ctx.daily if s.station.distance_km <= NEAR_KM_DEFAULT
            and d in s.days and s.days[d].tn is not None]
    return (min(vals, key=lambda x: x[1]), len(vals)) if vals else (None, 0)


def road(ctx):
    for s in ctx.stations:
        if s.station.distance_km > mf.RADIUS_KM:
            break
        vals = [h for h in ctx.day_hours(s) if h.road is not None]
        if vals:
            low = min(vals, key=lambda h: (h.road, h.t))
            return s, low
    return None


def snow(ctx):
    vals = [(s, d.snow_cm) for s in ctx.daily if (d := s.days.get(ctx.day.day)) and d.snow_cm]
    return max(vals, key=lambda x: x[1]) if vals else None


def visibility(ctx):
    sd = ctx.nearest_with("vv", mf.RADIUS_KM)
    if sd is None:
        return None
    hours = [h for h in ctx.day_hours(sd) if h.vv is not None]
    low = min(hours, key=lambda h: (h.vv, h.t))
    return sd, low, sum(1 for h in hours if h.vv < FOG_M)


def vis_s(v: float) -> str:
    return f"{int(v)} m" if v < 1000 else f"{num(v / 1000)} km"


def warnings_for(ctx, key: str | None = None) -> list:
    """Phenomena yellow or above that day, all or those belonging to key; highest first."""
    v = ctx.vigilance
    if v is None or not v.available:
        return []
    return [p for p in v.phenomena if p.max_colour >= 2 and (key is None or p.pid in VIGILANCE_FOR[key])]


def _spells(p) -> str:
    spells = [s for s in p.spells if s.colour == p.max_colour]
    return ", ".join(f"{hm(s.start)}-{hm(s.end, True)}" for s in spells)


def warning_text(ctx, key: str | None = None) -> str:
    v = ctx.vigilance
    if v is None or not v.available:
        return esc(v.note if v else "Non disponible.")
    on = warnings_for(ctx, key)
    if not on:
        return "Aucune (vigilance verte)" if key is None else "Aucune pour ces phénomènes"
    return " ; ".join(f"<b>{vg.COLOURS[p.max_colour]}</b> « {p.name} » ({_spells(p)})" for p in on)


# -- the "Constatations" rows ---------------------------------------------------------------------------------------
def _rows_vent(ctx) -> list:
    g = gust(ctx)
    if g is None:
        return [("Rafale maximale", f"Aucune station mesurant les rafales à moins de {mf.RADIUS_KM} km")]
    sd, h, gap = g
    out = [("Rafale maximale, station la plus proche",
            f"<b>{'au moins ' if gap else ''}{kmh(h.fxi)} km/h</b> à {hm(h.gust_at or h.t)} — {esc(_st(sd.station))}"
            + (f" ({gap} h sans mesure)" if gap else ""))]
    best = strongest_near(ctx)
    if best is not None and best is not sd:
        bg, bgap = mf.max_gust(ctx.day_hours(best)), ctx.gust_gap(best)
        out.append((f"Rafale maximale à moins de {NEAR_KM_DEFAULT} km",
                    f"<b>{'au moins ' if bgap else ''}{kmh(bg.fxi)} km/h</b> à {hm(bg.gust_at or bg.t)} — "
                    f"{esc(_st(best.station))}"))
    n = len(near_gusts(ctx))
    if n:
        t1, t2 = THRESHOLDS_KMH
        out.append((f"Stations à moins de {NEAR_KM_DEFAULT} km au-dessus des seuils",
                    f"{over(ctx, t1)} sur {n} à {t1} km/h ou plus ; {over(ctx, t2)} sur {n} à {t2} km/h ou plus"))
    if ctx.kind == "tempete":
        out.append((f"Seuil de {THRESHOLDS_KMH[0]} km/h à la station la plus proche",
                    f"<b>{'atteint' if kmh(h.fxi) >= THRESHOLDS_KMH[0] else 'non atteint'}</b> (la définition de "
                    "votre contrat s'applique)"))
    return out


def _rows_pluie(ctx) -> list:
    out = []
    r = rain_at_address(ctx)
    if r:
        w = r.wettest
        out.append(("Pluie à l'adresse (radar et pluviomètres, 1 km)",
                    f"<b>{num(r.total)} mm</b> dans la journée" + (" (au moins)" if r.missing else "")
                    + (f" ; heure la plus pluvieuse : {num(w.mm)} mm, {hm(w.t - timedelta(hours=1))}-"
                       f"{hm(w.t, True)}" if w.mm else "")))
    elif ctx.rain is not None and ctx.rain.note:
        out.append(("Pluie à l'adresse", esc(ctx.rain.note)))
    g = gauge(ctx)
    if g:
        sd, total, missing, wet = g
        out.append(("Pluviomètre horaire le plus proche",
                    f"<b>{num(total)} mm</b>" + (" (au moins)" if missing else "")
                    + (f", au plus {num(wet.rr1)} mm en une heure" if wet and wet.rr1 else "")
                    + f" — {esc(_st(sd.station))}"))
    (best, n) = wettest_daily(ctx)
    if best:
        s, v = best
        out.append((f"Pluviomètre le plus arrosé à moins de {NEAR_KM_DEFAULT} km (24 h, de 7h à 7h)",
                    f"<b>{num(v)} mm</b> — {esc(_st(s.station))} ({n} pluviomètres)"))
    return out or [("Pluie", "Aucune mesure disponible près de l'adresse")]


def _rows_orage(ctx) -> list:
    out = []
    for flags, label, what in ((("GRELE", "GRESIL"), "Grêle observée", "la grêle"),
                               (("ORAG", "ECLAIR"), "Orage observé", "les orages")):
        seen, watch = observed(ctx, flags)
        if seen:
            out.append((label, f"<b>Oui</b> — {esc(_list(seen))}"))
        elif watch:
            out.append((label, f"Non, aux {plural(len(watch), 'station')} qui observent {what} (la plus proche : "
                               f"{esc(_st(watch[0].station))})"))
        else:
            out.append((label, f"Aucune station à moins de {mf.RADIUS_KM} km n'observe {what}"))
    st = storm_summary(ctx)
    if st:
        sd, storm, hail = st
        out.append(("Heures de l'orage (heure de Paris)", f"<b>{spans(storm)}</b> — {esc(_st(sd.station))}"
                    + (f" ; grêle notée {spans(hail)}" if hail else "")))
        drop = temp_drop(ctx, sd)
        if drop and drop[0] >= 3:
            out.append(("Chute de température en une heure",
                        f"<b>-{num(drop[0])} °C</b> (heure finissant à {hm(drop[1].t, True)}) — "
                        f"{esc(_st(sd.station))}. Un orage de grêle refroidit l'air brutalement."))
    return out


def _rows_froid(ctx) -> list:
    out = []
    t = temps(ctx)
    if t:
        sd, low, lo, hi, below, _, _ = t
        out.append(("Température min. / max., station la plus proche",
                    f"<b>{num(lo)} °C</b> (heure finissant à {hm(low.t, True)}) / {num(hi)} °C — "
                    f"{esc(_st(sd.station))}"))
        out.append(("Heures descendues à 0 °C ou moins", f"<b>{below}</b> sur {ctx.day.hours}"))
    (best, n) = coldest_daily(ctx)
    if best and (not t or best[0].station.num != t[0].station.num):
        out.append((f"Thermomètre le plus froid à moins de {NEAR_KM_DEFAULT} km",
                    f"{num(best[1])} °C — {esc(_st(best[0].station))} ({n} thermomètres)"))
    rd = road(ctx)
    if rd:
        out.append(("Chaussée, température la plus basse",
                    f"{num(rd[1].road)} °C (heure finissant à {hm(rd[1].t, True)}) — {esc(_st(rd[0].station))}"))
    seen = []
    for flag, what in (("NEIG", "neige"), ("VERGLAS", "verglas"), ("GELEE", "gelée")):
        s, _ = observed(ctx, (flag,))
        if s:
            seen.append(f"{what} : {esc(_list(s, 1))}")
    _, watch = observed(ctx, ("NEIG", "VERGLAS", "GELEE"))
    if watch:
        out.append(("Neige, verglas, gelée observés", "<b>" + " ; ".join(seen) + "</b>" if seen
                    else f"Non, aux {plural(len(watch), 'station')} qui les observent"))
    sn = snow(ctx)
    if sn:
        out.append(("Neige au sol", f"<b>{num(sn[1], 0)} cm</b> — {esc(_st(sn[0].station))}"))
    return out or [("Température", "Aucune mesure disponible près de l'adresse")]


def _rows_visibilite(ctx) -> list:
    out = []
    v = visibility(ctx)
    if v:
        sd, low, fog = v
        out.append(("Visibilité la plus faible", f"<b>{vis_s(low.vv)}</b> (heure finissant à {hm(low.t, True)}) — "
                                                 f"{esc(_st(sd.station))}"))
        out.append(("Heures avec une visibilité sous 1 km", f"{fog} sur {ctx.day.hours}"))
    seen, watch = observed(ctx, ("BROU",))
    if seen:
        out.append(("Brouillard observé", f"<b>Oui</b> — {esc(_list(seen))}"))
    elif watch:
        out.append(("Brouillard observé", f"Non, aux {plural(len(watch), 'station')} qui l'observent"))
    return out or [("Visibilité", f"Aucune station à moins de {mf.RADIUS_KM} km ne la mesure")]


def _rows_vigilance(ctx) -> list:
    dep = ctx.vigilance.dep if ctx.vigilance else ""
    return [(f"Vigilance Météo-France ({dep})", warning_text(ctx))]


def _rows_catnat(ctx) -> list:
    if ctx.catnat:
        return [("Catastrophe naturelle (commune)", f"<b>{plural(len(ctx.catnat), 'arrêté')}</b> : "
                                                    + esc(", ".join(sorted({a.risk for a in ctx.catnat}))))]
    return [("Catastrophe naturelle (commune)", esc(ctx.catnat_note or "Aucun arrêté autour de cette date"))]


ROWS = {"vent": _rows_vent, "pluie": _rows_pluie, "orage": _rows_orage, "froid": _rows_froid,
        "visibilite": _rows_visibilite, "vigilance": _rows_vigilance, "catnat": _rows_catnat}


def rows(ctx) -> list[tuple[str, str]]:
    """Every phenomenon, in the order the claim type puts them."""
    return [r for k in KINDS[ctx.kind][1] for r in ROWS[k](ctx)]


# -- the four tiles of page 1 ---------------------------------------------------------------------------------------
def _t_gust(ctx):
    g = gust(ctx)
    if g is None:
        return ("Rafale maximale", "Non mesurée", f"Aucune station à moins de {mf.RADIUS_KM} km")
    sd, h, gap = g
    return ("Rafale maximale", f"{kmh(h.fxi)} km/h" + (" au moins" if gap else ""),
            f"{hm(h.gust_at or h.t)} · {_st(sd.station)}")


def _t_over(ctx):
    n = len(near_gusts(ctx))
    return (f"Stations à {THRESHOLDS_KMH[0]} km/h", f"{over(ctx, THRESHOLDS_KMH[0])} sur {n}",
            f"À moins de {NEAR_KM_DEFAULT} km de l'adresse" if n else "Aucune station proche ne mesure le vent")


def _t_rain(ctx):
    r = rain_at_address(ctx)
    if r:
        w = r.wettest
        return ("Pluie à l'adresse", f"{num(r.total)} mm",
                f"Dans la journée ; au plus {num(w.mm)} mm en une heure" if w.mm else "Dans la journée")
    g = gauge(ctx)
    if g:
        return ("Pluie, pluviomètre proche", f"{num(g[1])} mm", _st(g[0].station))
    return ("Pluie", "Non mesurée", "Aucun pluviomètre proche")


def _t_rain_hour(ctx):
    r = rain_at_address(ctx)
    if r and r.wettest and r.wettest.mm:
        w = r.wettest
        return ("Heure la plus pluvieuse", f"{num(w.mm)} mm", f"{hm(w.t - timedelta(hours=1))}-{hm(w.t, True)} à "
                                                               "l'adresse (maille de 1 km)")
    g = gauge(ctx)
    if g and g[3] and g[3].rr1:
        return ("Heure la plus pluvieuse", f"{num(g[3].rr1)} mm", f"Fin à {hm(g[3].t, True)} · {_st(g[0].station)}")
    return ("Heure la plus pluvieuse", "Non mesurée", "Aucun pluviomètre horaire proche")


def _t_flag(label: str, flags: tuple[str, ...], what: str):
    def tile(ctx):
        seen, watch = observed(ctx, flags)
        if seen:
            return (label, "Oui", _st(seen[0].station))
        if watch:
            return (label, "Non signalé", f"Aux {plural(len(watch), 'station')} qui observent {what}")
        return (label, "Non observé", f"Aucune station proche n'observe {what}")
    return tile


def _t_storm(ctx):
    for flags, what in ((("GRELE", "GRESIL"), "Grêle observée"), (("ORAG", "ECLAIR"), "Orage observé")):
        seen, _ = observed(ctx, flags)
        if seen:
            return ("Orage, grêle", what, _st(seen[0].station))
    _, watch = observed(ctx, ("ORAG", "GRELE"))
    return ("Orage, grêle", "Non signalé", f"Aux {plural(len(watch), 'station')} qui les observent" if watch
            else "Aucune station proche ne les observe")


def _t_warning(key: str | None, label: str = "Vigilance Météo-France"):
    def tile(ctx):
        v = ctx.vigilance
        if v is None or not v.available:
            return (label, "Non archivée", "Archive publique depuis le 28/11/2022")
        on = warnings_for(ctx, key)
        if not on:
            return (label, "Verte", f"Département {v.dep}, ce jour-là")
        p = on[0]
        return (label, vg.COLOURS[p.max_colour].capitalize(), f"« {p.name} » · {_spells(p)}")
    return tile


def _t_catnat(ctx):
    if ctx.catnat:
        return ("Catastrophe naturelle", plural(len(ctx.catnat), "arrêté"), ", ".join(sorted({a.risk for a in ctx.catnat}))[:60])
    return ("Catastrophe naturelle", "Aucun arrêté", "Pour la commune, autour de la date")


def _t_low(ctx):
    t = temps(ctx, OFFSETS_WEEK if ctx.kind == "gel" else (0,))
    if t is None:
        return ("Température la plus basse", "Non mesurée", "Aucun thermomètre proche")
    sd, low, lo, *_ = t
    d = low.t.astimezone(PARIS)
    when = f"{d:%d/%m} " if ctx.kind == "gel" else ""
    return ("Température la plus basse", f"{num(lo)} °C", f"{when}{hm(low.t, True)} · {_st(sd.station)}")


OFFSETS_WEEK = tuple(range(-7, 1))     # the week before the date, and the date (frozen pipes)


def _t_hours_below(limit: float, label: str):
    def tile(ctx):
        t = temps(ctx, OFFSETS_WEEK)
        if t is None:
            return (label, "—", "Aucun thermomètre proche")
        hours = t[6]
        n = sum(1 for h in hours if (v := h.tn if h.tn is not None else h.temp) is not None and v <= limit)
        return (label, str(n), f"Sur {len(hours)} heures mesurées, en 8 jours")
    return tile


def _t_longest(ctx):
    t = temps(ctx, OFFSETS_WEEK)
    return ("Plus longue période à 0 °C ou moins", f"{longest_run(t[6]) if t else 0} h", "Heures consécutives")


def _t_vis(ctx):
    v = visibility(ctx)
    if v is None:
        return ("Visibilité la plus faible", "Non mesurée", f"Aucune station à moins de {mf.RADIUS_KM} km")
    sd, low, fog = v
    return ("Visibilité la plus faible", vis_s(low.vv), f"{hm(low.t, True)} · {_st(sd.station)}")


def _t_air_road(ctx):
    t, rd = temps(ctx), road(ctx)
    if t is None:
        return ("Température min.", "Non mesurée", "Aucun thermomètre proche")
    if rd:
        return ("Température min., air / chaussée", f"{num(t[2])} / {num(rd[1].road)} °C",
                f"{_st(t[0].station)}")
    return ("Température min. de l'air", f"{num(t[2])} °C", f"{hm(t[1].t, True)} · {_st(t[0].station)}")


def _t_ice_fog(ctx):
    found = []
    for flag, what in (("VERGLAS", "Verglas"), ("BROU", "Brouillard"), ("NEIG", "Neige")):
        s, _ = observed(ctx, (flag,))
        if s:
            found.append((what, s[0]))
    if found:
        return ("Verglas, brouillard, neige", " + ".join(w for w, _ in found[:2]), _st(found[0][1].station))
    _, watch = observed(ctx, ("VERGLAS", "BROU", "NEIG"))
    return ("Verglas, brouillard, neige", "Non signalés", f"Aux {plural(len(watch), 'station')} qui les observent"
            if watch else "Aucune station proche ne les observe")


def _t_storm_hours(ctx):
    st = storm_summary(ctx)
    if st:
        sd, storm, _ = st
        sp = spans(storm)
        if len(sp) > 16:
            ts = sorted(h.t for h in storm)
            sp = f"{_h(ts[0] - timedelta(hours=1))}-{_h(ts[-1], True)}"
        return ("Heures de l'orage", sp, _st(sd.station))
    return _t_flag("Orage observé", ("ORAG", "ECLAIR"), "les orages")(ctx)


def _t_drop(ctx):
    st = storm_summary(ctx)
    sd = st[0] if st else ctx.nearest_with("temp", NEAR_KM_DEFAULT)
    d = temp_drop(ctx, sd) if sd else None
    if not d:
        return ("Chute de température", "—", "Aucune baisse en une heure" if sd else "Aucun thermomètre proche")
    return ("Chute de température", f"-{num(d[0])} °C en 1 h", f"Fin à {hm(d[1].t, True)} · {_st(sd.station)}")


TILES = {
    "tempete": (_t_gust, _t_over, _t_warning("vent", "Vigilance vent violent"), _t_rain),
    "grele": (_t_flag("Grêle observée", ("GRELE", "GRESIL"), "la grêle"),
              _t_storm_hours, _t_drop, _t_rain_hour),
    "eau": (_t_rain, _t_rain_hour, _t_warning("pluie", "Vigilance pluie, crues"), _t_catnat),
    "gel": (_t_low, _t_hours_below(0, "Heures à 0 °C ou moins"), _t_hours_below(-5, "Heures à -5 °C ou moins"),
            _t_longest),
    "route": (_t_vis, _t_air_road, _t_rain, _t_ice_fog),
    "autre": (_t_gust, _t_rain, _t_storm, _t_warning(None)),
}


def tiles(ctx) -> list[tuple[str, str, str]]:
    return [f(ctx) for f in TILES[ctx.kind]]
