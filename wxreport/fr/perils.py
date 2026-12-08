"""Page 1's short answer, phenomenon by phenomenon: what was measured or observed, where, and how sure it is.

Each function returns a Finding: a label, one or two sentences (ReportLab markup, French) and whether anything
notable happened. The claim type (KINDS) decides the order; every report shows every phenomenon, because a claim
often turns on one the buyer did not expect (a "dégât des eaux" that was really a hailstorm).

Built-in PDF fonts only cover WinAnsi: no "≥" or "→" in the text.
"""
from dataclasses import dataclass
from datetime import date, timedelta

from ..pdf import esc
from . import KINDS, NEAR_KM_DEFAULT, THRESHOLDS_KMH, meteofrance as mf, vigilance as vg
from .fmt import hm, kmh, num

# Vigilance phenomena that belong with each finding.
VIGILANCE_FOR = {"vent": ("1",), "pluie": ("2", "4"), "orage": ("3",), "froid": ("5", "7"),
                 "visibilite": ("5",)}
FOG_M = 1000           # visibility below 1 km: fog (WMO definition)
LABELS = {"vent": "Vent", "pluie": "Pluie", "orage": "Orage, grêle", "froid": "Gel, neige, verglas",
          "visibilite": "Brouillard, visibilité", "vigilance": "Vigilance Météo-France",
          "catnat": "Catastrophe naturelle"}


@dataclass
class Finding:
    key: str
    text: str
    notable: bool = False

    @property
    def label(self) -> str:
        return LABELS[self.key]


def _name(s: mf.Station) -> str:
    return esc(s.name.title())


def _at(s: mf.Station) -> str:
    return f"{_name(s)} ({s.where})"


def _vig(ctx, key: str) -> str:
    v = ctx.vigilance
    if v is None or not v.available:
        return ""
    parts = []
    for ph in v.phenomena:
        if ph.pid in VIGILANCE_FOR.get(key, ()) and ph.max_colour >= 2:
            parts.append(f"vigilance <b>{vg.COLOURS[ph.max_colour]}</b> « {ph.name} »")
    return (" Météo-France avait émis une " + " et une ".join(parts) + " pour le département ce jour-là.") if parts \
        else ""


# -- wind ----------------------------------------------------------------------------------------------------------
def wind(ctx) -> Finding:
    t1, t2 = THRESHOLDS_KMH
    p = ctx.primary
    if p is None:
        return Finding("vent", f"Aucune station mesurant les rafales n'a transmis de données à moins de "
                               f"{mf.RADIUS_KM} km.")
    g = mf.max_gust(ctx.day_hours(p))
    v = kmh(g.fxi)
    gap = ctx.gust_gap(p)
    text = (f"Rafale maximale à la station la plus proche : <b>{'au moins ' if gap else ''}{v} km/h</b> à "
            f"{hm(g.gust_at or g.t)}, {_at(p.station)}.")
    near = [s for s in ctx.gust_stations if s.station.distance_km <= NEAR_KM_DEFAULT]
    if near:
        best = max(near, key=lambda s: mf.max_gust(ctx.day_hours(s)).fxi)
        bg = mf.max_gust(ctx.day_hours(best))
        over = sum(1 for s in near if kmh(mf.max_gust(ctx.day_hours(s)).fxi) >= t1)
        if best is not p:
            text += f" La plus forte à moins de {NEAR_KM_DEFAULT} km : {kmh(bg.fxi)} km/h, {_at(best.station)}."
        text += f" {over} station(s) sur {len(near)} à moins de {NEAR_KM_DEFAULT} km ont dépassé {t1} km/h."
    if gap:
        text += f" La station n'a rien transmis pendant {gap} h : la rafale réelle a pu être plus forte."
    if ctx.kind == "tempete":
        text += (f" Seuil de {t1} km/h à la station la plus proche : <b>{'atteint' if v >= t1 else 'non atteint'}"
                 f"</b> (certains contrats retiennent {t2} km/h : c'est votre contrat qui fait foi).")
    return Finding("vent", text + _vig(ctx, "vent"), v >= t2)


# -- rain ----------------------------------------------------------------------------------------------------------
def rain(ctx) -> Finding:
    r = ctx.rain
    parts, notable = [], False
    if r is not None and r.available and r.total is not None:
        w = r.wettest
        start = w.t - timedelta(hours=1)
        parts.append(f"À l'adresse même (réanalyse radar et pluviomètres, maille de 1 km) : <b>{num(r.total)} mm</b> "
                     f"sur la journée" + (f", dont {num(w.mm)} mm entre {hm(start)} et {hm(w.t)}" if w.mm else "")
                     + (f" ({r.missing} h manquantes : au moins)" if r.missing else "") + ".")
        notable = r.total >= 20 or (w.mm or 0) >= 10
        around = max((h.max_around_mm for h in r.hours if h.max_around_mm is not None), default=None)
        if around is not None and w.mm is not None and around >= w.mm + 2:
            parts.append(f"Jusqu'à {num(around)} mm en une heure à moins de 3 km.")
    elif r is not None and r.note:
        parts.append(esc(r.note))
    sd = ctx.nearest_with("rr1", NEAR_KM_DEFAULT)
    if sd:
        total, missing = mf.rain_total(ctx.day_hours(sd), ctx.day.hours)
        wet = max((h for h in ctx.day_hours(sd) if h.rr1 is not None), key=lambda h: h.rr1, default=None)
        parts.append(f"Pluviomètre horaire le plus proche, {_at(sd.station)} : {num(total)} mm"
                     + (" (au moins)" if missing else "")
                     + (f", au plus {num(wet.rr1)} mm en une heure (fin à {hm(wet.t, True)})" if wet and wet.rr1 else "")
                     + ".")
        notable = notable or (total or 0) >= 20
    day_rr = [(s, s.days[ctx.day.day].rr) for s in ctx.daily if s.station.distance_km <= NEAR_KM_DEFAULT
              and ctx.day.day in s.days and s.days[ctx.day.day].rr is not None]
    if day_rr:
        s, v = max(day_rr, key=lambda x: x[1])
        parts.append(f"Le plus arrosé des {len(day_rr)} pluviomètres à moins de {NEAR_KM_DEFAULT} km : "
                     f"{num(v)} mm, {_at(s.station)} (relevé de 24 h de 7h ce jour-là à 7h le lendemain, 8h en "
                     f"été).")
    if not parts:
        parts.append("Aucune mesure de pluie disponible près de l'adresse.")
    return Finding("pluie", " ".join(parts) + _vig(ctx, "pluie"), notable)


# -- thunderstorm, hail --------------------------------------------------------------------------------------------
def _observed(ctx, flags: tuple[str, ...], day: date | None = None) -> tuple[list, list]:
    """(stations that reported one of the flags that day, stations that report those flags at all)."""
    day = day or ctx.day.day
    watch = [s for s in ctx.daily if any(s.observes(f) for f in flags)]
    seen = [s for s in watch if day in s.days and any(s.days[day].flags.get(f) == 1 for f in flags)]
    return seen, watch


def _list(stations: list, limit: int = 3) -> str:
    out = ", ".join(_at(s.station) for s in stations[:limit])
    return out + (f" et {len(stations) - limit} autre(s)" if len(stations) > limit else "")


def storm(ctx) -> Finding:
    parts = []
    orag, watch_o = _observed(ctx, ("ORAG", "ECLAIR"))
    hail, watch_h = _observed(ctx, ("GRELE", "GRESIL"))
    if hail:
        parts.append(f"<b>Grêle observée</b> ce jour-là à {_list(hail)}.")
    if orag:
        parts.append(f"<b>Orage observé</b> à {_list(orag)}.")
    if not watch_o and not watch_h:
        parts.append(f"Aucune station à moins de {mf.RADIUS_KM} km ne signale les orages et la grêle.")
    elif not orag and not hail:
        parts.append(f"Ni orage ni grêle signalé par les {len({id(s) for s in watch_o + watch_h})} station(s) "
                     f"principales à moins de {mf.RADIUS_KM} km qui les observent (la plus proche : "
                     f"{_at((watch_h or watch_o)[0].station)}).")
    else:
        if not hail and watch_h:
            parts.append(f"Pas de grêle signalée par les {len(watch_h)} station(s) qui l'observent.")
    if watch_h or hail:
        parts.append("La grêle tombe en couloirs étroits : son absence aux stations ne prouve pas son absence à "
                     "l'adresse.")
    return Finding("orage", " ".join(parts) + _vig(ctx, "orage"), bool(orag or hail))


# -- frost, snow, ice ----------------------------------------------------------------------------------------------
def cold(ctx) -> Finding:
    parts, notable = [], False
    sd = ctx.nearest_with("temp", NEAR_KM_DEFAULT)
    if sd:
        hours = ctx.day_hours(sd)
        low = min((h for h in hours if (h.tn if h.tn is not None else h.temp) is not None),
                  key=lambda h: h.tn if h.tn is not None else h.temp)
        lo = low.tn if low.tn is not None else low.temp
        high = max((h.temp for h in hours if h.temp is not None), default=None)
        below = sum(1 for h in hours if h.temp is not None and h.temp <= 0)
        parts.append(f"Température à la station la plus proche, {_at(sd.station)} : minimum <b>{num(lo)} °C</b> "
                     f"(heure finissant à {hm(low.t, True)}), maximum {num(high)} °C"
                     + (f" ; {below} heure(s) à 0 °C ou moins" if below else " ; pas de gel sous abri") + ".")
        notable = lo <= 0
    lows = [(s, s.days[ctx.day.day].tn) for s in ctx.daily if s.station.distance_km <= NEAR_KM_DEFAULT
            and ctx.day.day in s.days and s.days[ctx.day.day].tn is not None]
    if lows:
        s, v = min(lows, key=lambda x: x[1])
        if not sd or s.station.num != sd.station.num:
            parts.append(f"Le plus froid des {len(lows)} thermomètres à moins de {NEAR_KM_DEFAULT} km : "
                         f"{num(v)} °C, {_at(s.station)}.")
        notable = notable or v <= 0
    road = [(s, min(h.road for h in ctx.day_hours(s) if h.road is not None)) for s in ctx.stations
            if s.station.distance_km <= mf.RADIUS_KM and any(h.road is not None for h in ctx.day_hours(s))]
    if road:
        s, v = road[0]
        parts.append(f"Température de la chaussée la plus basse à {_at(s.station)} : {num(v)} °C.")
    for flag, what in (("VERGLAS", "Verglas"), ("NEIG", "Chute de neige"), ("GELEE", "Gelée")):
        seen, watch = _observed(ctx, (flag,))
        if seen:
            parts.append(f"<b>{what} observé{'e' if what != 'Verglas' else ''}</b> à {_list(seen, 2)}.")
            notable = True
    snow = [(s, d.snow_cm) for s in ctx.daily if (d := s.days.get(ctx.day.day)) and d.snow_cm]
    if snow:
        s, v = max(snow, key=lambda x: x[1])
        parts.append(f"Neige au sol : jusqu'à {num(v, 0)} cm, {_at(s.station)}.")
        notable = True
    if not parts:
        parts.append("Aucune mesure de température disponible près de l'adresse.")
    return Finding("froid", " ".join(parts) + _vig(ctx, "froid"), notable)


# -- fog, visibility -----------------------------------------------------------------------------------------------
def visibility(ctx) -> Finding:
    parts, notable = [], False
    sd = ctx.nearest_with("vv", mf.RADIUS_KM)
    if sd:
        hours = [h for h in ctx.day_hours(sd) if h.vv is not None]
        low = min(hours, key=lambda h: (h.vv, h.t))
        fog = sum(1 for h in hours if h.vv < FOG_M)
        v = f"{int(low.vv)} m" if low.vv < 1000 else f"{num(low.vv / 1000)} km"
        parts.append(f"Visibilité la plus faible à la station la plus proche qui la mesure, {_at(sd.station)} : "
                     f"<b>{v}</b> (heure finissant à {hm(low.t, True)})"
                     + (f" ; {fog} heure(s) sous 1 km" if fog else " ; jamais sous 1 km") + ".")
        notable = fog > 0
    seen, watch = _observed(ctx, ("BROU",))
    if seen:
        parts.append(f"<b>Brouillard observé</b> à {_list(seen, 2)}.")
        notable = True
    if not parts:
        parts.append(f"Aucune station à moins de {mf.RADIUS_KM} km ne mesure la visibilité.")
    return Finding("visibilite", " ".join(parts), notable)


# -- warnings, catnat ----------------------------------------------------------------------------------------------
def warnings(ctx) -> Finding:
    v = ctx.vigilance
    if v is None or not v.available:
        return Finding("vigilance", esc(v.note if v else "Non disponible."))
    on = [p for p in v.phenomena if p.max_colour >= 2]
    if not on:
        return Finding("vigilance", f"Aucune vigilance jaune, orange ou rouge pour le département ({v.dep}) ce "
                                    "jour-là : vigilance verte.")
    items = []
    for p in on:
        spells = [s for s in p.spells if s.colour == p.max_colour]
        hours = ", ".join(f"{hm(s.start)}–{hm(s.end, True)}" for s in spells)
        items.append(f"<b>{vg.COLOURS[p.max_colour]}</b> « {p.name} » ({hours})")
    return Finding("vigilance", f"En vigueur dans le département ({v.dep}) ce jour-là, heure de Paris : "
                                + " ; ".join(items) + ".", v.max_colour >= 3)


def catnat(ctx) -> Finding:
    if ctx.catnat:
        risks = sorted({a.risk for a in ctx.catnat})
        return Finding("catnat", f"<b>{len(ctx.catnat)} arrêté(s)</b> reconnaissant l'état de catastrophe naturelle "
                                 f"pour la commune autour de cette date : {esc(', '.join(risks))}.", True)
    return Finding("catnat", esc(ctx.catnat_note) if ctx.catnat_note else
                   "Aucun arrêté de catastrophe naturelle publié pour la commune autour de cette date (à ce jour).")


BUILD = {"vent": wind, "pluie": rain, "orage": storm, "froid": cold, "visibilite": visibility,
         "vigilance": warnings, "catnat": catnat}


def findings(ctx) -> list[Finding]:
    """All phenomena, in the order the claim type puts them."""
    return [BUILD[k](ctx) for k in KINDS[ctx.kind][1]]

