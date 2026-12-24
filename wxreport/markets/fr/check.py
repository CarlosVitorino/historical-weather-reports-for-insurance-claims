"""La vérification gratuite : une adresse et une date, une réponse courte, puis le relevé payant.

Only data/fr_wind.db is read (the storm pages' database: every station's highest gust per day since 2020, the
stations that observed hail or a thunderstorm, and orange/red vigilance on the days already read), so a check makes no
request to Météo-France. What stays in the paid report: gust times, the direction and list of every station, rain at
the address, hour by hour, catastrophe naturelle, the PDF. See wxreport/check.py for the shared page.
"""
from contextlib import closing
from datetime import date, timedelta
from math import cos, radians

from ...check import Page, Result, Words, box as check_box, check_href, form as check_form
from ...geo import bearing_deg
from ...snapshot import SourceUnavailable
from . import checkdata
from . import EN_PREFIX, KINDS, MIN_DATE, PREFIX, home, tr
from .fmt import station_label
from .storms import km
from .wind import EXPOSED, HISTORY_FROM, STORM_KMH, lowland, named_for

PATHS = {"fr": f"{PREFIX}/verifier", "en": f"{EN_PREFIX}/check"}
RADIUS_KM = checkdata.RADIUS_KM
WIND_KMH = 80                       # the lower of the two thresholds French policies use (fr.THRESHOLDS_KMH)
MOIS_COURT = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]
JOURS_COURT = ["lun.", "mar.", "mer.", "jeu.", "ven.", "sam.", "dim."]
JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre",
        "décembre"]


def words(lang: str) -> Words:
    t = tr(lang)
    return Words(t("Adresse du sinistre", "Address of the loss"), t("12 rue de Siam, Brest", "12 rue de Siam, Brest"),
                 t("Date", "Date"), t("Vérifier gratuitement", "Check for free"), t("Gratuit, sans inscription.",
                 "Free, no sign-up."), t("Voir un exemple de relevé", "View a sample report"),
                 f"{home(lang)}#exemple", t("ou commander directement", "or order directly"), t("fr", "en-GB"))


def path(lang: str) -> str:
    return PATHS["en" if lang == "en" else "fr"]


def part_path(lang: str) -> str:
    """The answer alone, which the result page loads once the measurements are read."""
    return path(lang) + ("/result" if lang == "en" else "/resultat")


def api(lang: str) -> str:
    return "/api/fr"


def fmt_km(x: float, lang: str = "fr") -> str:
    s = f"{x:.0f} km" if x >= 10 else f"{x:.1f} km"
    return s if lang == "en" else s.replace(".", ",")


def kmh(v: float) -> str:
    return f"{v:.0f} km/h"


def day_long(d: date, lang: str) -> str:
    if lang == "en":
        return f"{d:%A} {d.day} {d:%B} {d.year}"
    return f"{JOURS[d.weekday()]} {'1er' if d.day == 1 else d.day} {MOIS[d.month - 1]} {d.year}"


def day_short(d: date, lang: str) -> str:
    if lang == "en":
        return f"{d:%a} {d.day} {d:%b}"
    return f"{JOURS_COURT[d.weekday()]} {d.day} {MOIS_COURT[d.month - 1]}"


# -- numbers -------------------------------------------------------------------------------------------------------
def around(db, lat: float, lon: float, days: list[date]) -> dict[date, list[dict]]:
    """Every station within RADIUS_KM with its reading on each day: gust (km/h, or None), hail, thunderstorm,
    distance, direction and whether it counts (lowland, usual 10 m sensor)."""
    dlat = RADIUS_KM / 111.0 + 0.01
    dlon = RADIUS_KM / (111.0 * cos(radians(lat))) + 0.01
    keys = [d.isoformat() for d in days]
    q = ",".join("?" * len(keys))
    with closing(db._conn()) as c:
        stations = {r["num"]: dict(r) for r in c.execute(
            "SELECT num, name, lat, lon, alt, dep FROM station WHERE lat BETWEEN ? AND ? AND lon BETWEEN ? AND ?",
            (lat - dlat, lat + dlat, lon - dlon, lon + dlon))}
        stations = {n: s | {"km": km(lat, lon, s["lat"], s["lon"])} for n, s in stations.items()}
        stations = {n: s for n, s in stations.items() if s["km"] <= RADIUS_KM}
        nums = list(stations)
        if not nums:
            return {d: [] for d in days}
        qn = ",".join("?" * len(nums))
        gusts = {(r["num"], r["day"]): r["fxi"] for r in c.execute(
            f"SELECT num, day, fxi FROM daymax WHERE day IN ({q}) AND num IN ({qn}) AND fxi IS NOT NULL",
            keys + nums)}
        flags = {(r["num"], r["day"]): (r["grele"], r["orag"]) for r in c.execute(
            f"SELECT num, day, grele, orag FROM flag WHERE day IN ({q}) AND num IN ({qn})", keys + nums)}
    out = {}
    for d, k in zip(days, keys):
        rows = []
        for n, s in stations.items():
            g, f = gusts.get((n, k)), flags.get((n, k), (0, 0))
            if g is None and not any(f):
                continue
            rows.append(s | {"gust": g * 3.6 if g is not None else None, "grele": f[0], "orag": f[1],
                             "low": lowland(n, s["alt"]) and n not in EXPOSED,
                             "bearing": bearing_deg(lat, lon, s["lat"], s["lon"])})
        out[d] = sorted(rows, key=lambda r: -(r["gust"] or 0))
    return out


def vigilance(db, day: date, dep: str | None) -> int | None:
    """Highest orange/red colour (wind or thunderstorms) for the département that day; 1 when read and below
    orange; None when that day's bulletins were never read."""
    if not dep:
        return None
    with closing(db._conn()) as c:
        if not c.execute("SELECT 1 FROM vigday WHERE day = ?", (day.isoformat(),)).fetchone():
            return None
        r = c.execute("SELECT wind, orage FROM vig WHERE day = ? AND dep = ?", (day.isoformat(), dep)).fetchone()
    return max(r["wind"], r["orage"]) if r else 1


HAIL_WW = {27, 87, 88, 89, 90, 93, 94, 96, 99}          # perils.HAIL_WW: hail, now or in the past hour
THUNDER_WW = {17, 29, *range(91, 100)}                  # perils.THUNDER_WW
SNOW_WW = {*range(70, 80), 68, 69, 83, 84, 85, 86}      # snow, sleet or snow showers
HEAVY_RAIN_MM = 30
FROST_C = 0.0


def flags(db, lat: float, lon: float, day: date) -> tuple[set[str], set[str]]:
    """Station numbers that observed hail, and a thunderstorm, that day (the daily files, via fr_wind.db)."""
    if db is None:
        return set(), set()
    try:
        rows = around(db, lat, lon, [day]).get(day, [])
    except Exception:            # the database is a bonus here, never a reason to fail the check
        return set(), set()
    return {r["num"] for r in rows if r["grele"]}, {r["num"] for r in rows if r["orag"]}


def day_summary(sds: list, day: date, hail_nums: set[str] = frozenset(), storm_nums: set[str] = frozenset()) -> dict:
    """One local day around the address, from the stations' hours: temperatures and rain at the nearest station
    measuring them, the strongest lowland gust, and what was observed (thunderstorm, hail, snow)."""
    start, end = checkdata.utc(day)
    out = {"tmin": None, "tmax": None, "t_st": None, "rain": None, "rain_st": None, "gust": None, "gust_st": None,
           "n": 0, "n_storm": 0, "thunder": None, "hail": None, "snow": None, "stations": []}
    for sd in sds:                                   # nearest first
        hours = sd.within(start, end)
        if not hours:
            continue
        st = sd.station
        out["stations"].append(st)
        temps = [h.temp for h in hours if h.temp is not None]
        if out["t_st"] is None and len(temps) >= 18:
            lows = [h.tn for h in hours if h.tn is not None] + temps
            out["tmin"], out["tmax"], out["t_st"] = min(lows), max(temps), st
        rain = [h.rr1 for h in hours if h.rr1 is not None]
        if out["rain_st"] is None and len(rain) >= 20:
            out["rain"], out["rain_st"] = round(sum(rain), 1), st
        gusts = [h.fxi for h in hours if h.fxi is not None]
        if gusts and lowland(st.num, st.alt):
            g = max(gusts) * 3.6
            out["n"] += 1
            out["n_storm"] += g >= STORM_KMH - 1e-6
            if out["gust"] is None or g > out["gust"]:
                out["gust"], out["gust_st"] = g, st
        ww = {h.ww for h in hours if h.ww is not None}
        if out["hail"] is None and (ww & HAIL_WW or st.num in hail_nums):
            out["hail"] = st
        if out["thunder"] is None and (ww & THUNDER_WW or st.num in storm_nums):
            out["thunder"] = st
        if out["snow"] is None and (ww & SNOW_WW or any((h.snow_cm or 0) > 0 for h in hours)):
            out["snow"] = st
    return out


def _bit(s: dict, lang: str) -> str:
    bits = []
    if s["gust"] is not None:
        bits.append(kmh(s["gust"]))
    if s["rain"] is not None:
        bits.append(mm(s["rain"], lang))
    return " · ".join(bits) or "—"


def stn(st) -> str:
    return station_label(st.name)


def at(st, lang: str) -> str:
    return f"{stn(st)} · {fmt_km(st.distance_km, lang)}"


def mm(v: float, lang: str) -> str:
    return (f"{v:.1f} mm" if lang == "en" else f"{v:.1f} mm".replace(".", ",")).replace(",0 mm", " mm").replace(
        ".0 mm", " mm")


def deg(v: float, lang: str) -> str:
    s = f"{v:.0f}"
    return "0" if s == "-0" else s


def result(db, lat: float, lon: float, day: date, address: str, dep: str | None = None, kind: str = "",
           lang: str = "fr", today: date | None = None, sds: list | None = None) -> Result:
    """The answer for one address and day. sds: the stations' hours (checkdata.stations), read on demand when not
    given."""
    t = tr(lang)
    today = today or date.today()
    if day < checkdata.FREE_FROM:
        return _none(lang, "old")
    if sds is None:
        try:
            sds = checkdata.stations(lat, lon, dep, day)
        except SourceUnavailable:
            return _none(lang, "down")
    days = [d for d in (day - timedelta(days=1), day, day + timedelta(days=1)) if d < today]
    by_day = {}
    for d in days:
        hail_nums, storm_nums = flags(db, lat, lon, d)
        by_day[d] = day_summary(sds, d, hail_nums, storm_nums)
    s = by_day[day]
    if not s["stations"]:
        return _none(lang, "empty")
    strip = [(day_short(d, lang), _bit(x, lang), check_href(path(lang), address, d, lat, lon, kind), d == day)
             for d, x in by_day.items()]
    vig = vigilance(db, day, dep) if db is not None else None
    named = named_for(day.isoformat())
    gust, top = s["gust"] or 0, s["gust_st"]
    seen = [(t("Grêle", "Hail"), s["hail"]), (t("Orage", "Thunderstorm"), s["thunder"]), (t("Neige", "Snow"), s["snow"])]
    seen = [(w, st) for w, st in seen if st is not None]
    frost = s["tmin"] is not None and s["tmin"] < FROST_C
    tiles = [
        (t("Températures", "Temperatures"),
         f"{deg(s['tmin'], lang)} / {deg(s['tmax'], lang)} °C" if s["t_st"] else "—",
         at(s["t_st"], lang) if s["t_st"] else t("pas de mesure", "no reading")),
        (t("Pluie sur la journée", "Rain over the day"), mm(s["rain"], lang) if s["rain_st"] else "—",
         at(s["rain_st"], lang) if s["rain_st"] else t("pas de mesure", "no reading")),
        (t("Plus forte rafale", "Strongest gust"), kmh(gust) if top else "—",
         at(top, lang) if top else t("pas de mesure", "no reading")),
        (t("Observé", "Observed"),
         seen[0][0] if seen else (t("Gel", "Frost") if frost else "—"),
         t(f"à {stn(seen[0][1])}, {fmt_km(seen[0][1].distance_km, lang)}", f"at {stn(seen[0][1])}, "
           f"{fmt_km(seen[0][1].distance_km, lang)}") if seen else (t("sous 0 °C", "below 0 °C") if frost else
                                                               t("ni orage, ni grêle, ni neige",
                                                                 "no thunderstorm, hail or snow")))]
    # The day in one sentence, whatever happened.
    bits = []
    if s["t_st"]:
        bits.append(t(f"de {deg(s['tmin'], lang)} à {deg(s['tmax'], lang)} °C", f"{deg(s['tmin'], lang)} to "
                      f"{deg(s['tmax'], lang)} °C"))
    if s["rain_st"]:
        bits.append(t(f"{mm(s['rain'], lang)} de pluie", f"{mm(s['rain'], lang)} of rain"))
    if top:
        bits.append(t(f"rafale maximale {kmh(gust)}", f"strongest gust {kmh(gust)}"))
    day_line = (t("Ce jour-là près de chez vous : ", "That day near your address: ") + ", ".join(bits) + ".") if bits else ""
    vig_line = (t(f" Vigilance {'rouge' if vig == 4 else 'orange'} en vigueur dans le département.",
                  f" {'Red' if vig == 4 else 'Orange'} warning in force in the département.")
                if (vig or 0) >= 3 else "")
    storm_name = f" ({t('tempête', 'storm')} {named[1]})" if named else ""
    rain = s["rain"] or 0
    if gust >= STORM_KMH - 1e-6:
        level, title = "storm", t("Une tempête a été mesurée près de chez vous ce jour-là.",
                                  "A storm was measured near your address that day.")
        lead = t(f"{s['n_storm']} station{'s' if s['n_storm'] > 1 else ''} sur {s['n']} à moins de {RADIUS_KM} km "
                 f"{'ont' if s['n_storm'] > 1 else 'a'} dépassé {STORM_KMH} km/h, jusqu'à {kmh(gust)} à {stn(top)}, "
                 f"{fmt_km(top.distance_km, lang)} de votre adresse{storm_name}.",
                 f"{s['n_storm']} of the {s['n']} stations within {RADIUS_KM} km passed {STORM_KMH} km/h, up to "
                 f"{kmh(gust)} at {stn(top)}, {fmt_km(top.distance_km, lang)} from your address{storm_name}.")
    elif s["hail"]:
        level, title = "storm", t("De la grêle a été observée près de chez vous ce jour-là.",
                                  "Hail was observed near your address that day.")
        lead = t(f"À {stn(s['hail'])}, {fmt_km(s['hail'].distance_km, lang)} de votre adresse.",
                 f"At {stn(s['hail'])}, {fmt_km(s['hail'].distance_km, lang)} from your address.")
    elif gust >= WIND_KMH:
        level, title = "wind", t("Un coup de vent a été mesuré près de chez vous ce jour-là.",
                                 "Strong wind was measured near your address that day.")
        lead = t(f"Jusqu'à {kmh(gust)} à {stn(top)}. Beaucoup de contrats retiennent 100 km/h, certains 80 km/h : le "
                 f"relevé compare les mesures aux deux.", f"Up to {kmh(gust)} at {stn(top)}. Many French policies use "
                 f"100 km/h, some 80 km/h: the report compares the measurements with both.")
    elif rain >= HEAVY_RAIN_MM:
        level, title = "wind", t("De fortes pluies sont tombées près de chez vous ce jour-là.",
                                 "Heavy rain fell near your address that day.")
        lead = t(f"{mm(rain, lang)} à {stn(s['rain_st'])}. Le relevé ajoute la pluie tombée sur votre adresse même, "
                 f"heure par heure (lame d'eau radar).", f"{mm(rain, lang)} at {stn(s['rain_st'])}. The report adds the "
                 f"rain that fell on your address itself, hour by hour (radar).")
    elif s["thunder"]:
        level, title = "wind", t("Un orage a été observé près de chez vous ce jour-là.",
                                 "A thunderstorm was observed near your address that day.")
        lead = t(f"À {stn(s['thunder'])}, {fmt_km(s['thunder'].distance_km, lang)} de votre adresse.",
                 f"At {stn(s['thunder'])}, {fmt_km(s['thunder'].distance_km, lang)} from your address.")
    elif s["snow"] or frost:
        level = "wind"
        title = (t("De la neige est tombée près de chez vous ce jour-là.", "Snow fell near your address that day.")
                 if s["snow"] else t("Il a gelé près de chez vous ce jour-là.", "It froze near your address that day."))
        lead = t("Le relevé donne la température heure par heure et la durée sous 0 °C.",
                 "The report gives the temperature hour by hour and how long it stayed below 0 °C.")
    else:
        level, title = "calm", t("Pas de phénomène marquant près de chez vous ce jour-là.",
                                 "Nothing remarkable near your address that day.")
        lead = ""
    text = " ".join(x for x in (lead, day_line) if x) + vig_line
    first = None
    if top:
        first = (kmh(gust), t(f"{stn(top)} · à {fmt_km(top.distance_km, lang)}", f"{stn(top)} · {fmt_km(top.distance_km, lang)} away"),
                 t(f"{top.alt:.0f} m d'altitude", f"{top.alt:.0f} m above sea level") if top.alt is not None else "")
    r = Result(level, title, text, tiles, strip, first, max(len(s["stations"]) - 1, 0) if first else 0)
    r.kind = ("tempete" if gust >= WIND_KMH else "grele" if (s["hail"] or s["thunder"]) else
              "eau" if rain >= HEAVY_RAIN_MM else "gel" if (s["snow"] or frost) else "")
    return r


def _none(lang: str, why: str) -> Result:
    """No answer. why: old (before checkdata.FREE_FROM), down (Météo-France unreachable), empty (no station
    within RADIUS_KM had a reading that day). The report reads the same files later, so it still works."""
    t = tr(lang)
    full = t("Le relevé complet lit les fichiers horaires de Météo-France pour toute date depuis 2000 jusqu'à hier.",
             "The full report reads Météo-France's hourly files for any date from 2000 to yesterday.")
    if why == "old":
        return Result("none", t(f"La vérification gratuite commence en {checkdata.FREE_FROM.year}.",
                                f"The free check starts in {checkdata.FREE_FROM.year}."), full)
    if why == "down":
        return Result("none", t("Météo-France ne répond pas pour le moment.", "Météo-France isn't answering right now."),
                      t("Réessayez dans quelques minutes. ", "Please try again in a few minutes. ") + full)
    return Result("none", t("Aucune station Météo-France proche n'a de mesure ce jour-là.",
                            "No nearby Météo-France station has a reading for that day."),
                  t(f"Aucune mesure à moins de {RADIUS_KM} km. ", f"No reading within {RADIUS_KM} km. ") + full)


def page(lang: str, price: str, day: date) -> Page:
    t = tr(lang)
    return Page(
        eyebrow=t("Vérification gratuite", "Free check"),
        scope=t(f"{day_long(day, lang).capitalize()} · stations Météo-France à moins de {RADIUS_KM} km",
                f"{day_long(day, lang)} · Météo-France stations within {RADIUS_KM} km"),
        list_title=t("Station par station, dans le relevé", "Station by station, in the report"),
        list_sub=t("Heure de chaque rafale, distance et direction depuis votre adresse.",
                   "Time of each gust, distance and direction from your address."),
        buy_kicker=t("Relevé complet · PDF", "Full report · PDF"),
        buy_title=t("Le document à joindre à votre déclaration", "The document for your insurance claim"),
        buy_points=[t("Chaque station, sa distance, sa direction et l'heure de la rafale",
                      "Every station, its distance, direction and the time of the gust"),
                    t("La pluie tombée sur votre adresse même", "The rain that fell on your address itself"),
                    t("Heure par heure, orage, grêle et vigilances", "Hour by hour, storms, hail and warnings"),
                    t("Daté, sourcé Météo-France, prêt à envoyer", "Dated, sourced from Météo-France, in French")],
        buy_button=t(f"Obtenir le relevé · {price}", f"Get the report · {price}"),
        buy_fine=t("Adresse et date déjà remplies, il ne reste que votre e-mail. Ce résumé gratuit n'est pas une "
                   "attestation.", "Address and date already filled in: only your email is left. This free summary "
                   "is not a certificate."),
        sample=t("Voir un exemple", "View a sample"), sample_href=f"{home(lang)}#exemple",
        again=t("Vérifier une autre adresse ou une autre date", "Check another address or date"),
        days_label=t("Jours voisins", "Neighbouring days"),
        doc_title=t("Relevé météo à l'adresse", "Weather report for the address"),
        doc_tag=t("Aperçu", "Preview"),
        doc_labels=(t("Adresse", "Address"), "Date", "Sources"),
        doc_more=t("+ {n} autre{s} station{s} dans le relevé, avec l'heure de chaque rafale",
                   "+ {n} more station{s} in the report, with the time of each gust"),
        doc_aria=t("Aperçu de votre relevé", "Preview of your report"),
        bar_title=t("Votre relevé PDF", "Your PDF report"),
        bar_button=t(f"Obtenir · {price}", f"Get it · {price}"))


# -- the hooks: heroes, storm pages, guides ----------------------------------------------------------------------------
# Claim types whose pages lead with the free check: all of them, since it gives the day's temperatures, rain, gusts,
# thunderstorms, hail, snow and frost. The report adds what only it reads (rain at the address, the hour by hour,
# visibility, warnings).
CHECK_KINDS = ("", "full", *KINDS)


def yesterday() -> date:
    return date.today() - timedelta(days=1)


def hero(lang: str, kind: str = "", sample_href: str = "", order_href: str = "") -> str:
    w = words(lang)
    if sample_href:
        w = Words(*[sample_href if f == "sample_href" else getattr(w, f) for f in Words.__dataclass_fields__])
    return check_form(path(lang), w, api(lang), kind="" if kind == "full" else kind, variant="hero",
                      max_day=yesterday(), min_day=MIN_DATE, order_href=order_href)


def box(lang: str, price: str, day: date | None = None, where: str = "", kind: str = "", sticky: bool = False) -> str:
    t = tr(lang)
    f = check_form(path(lang), words(lang), api(lang), day=day, kind=kind, variant="box", max_day=yesterday(),
                   min_day=MIN_DATE, address_label=t("Votre adresse", "Your address"),
                   address_ph=t(f"Votre adresse à {where}", f"Your address in {where}") if where else
                   t("Votre adresse", "Your address"))
    if day:
        d = f"{'1er' if day.day == 1 else day.day} {MOIS[day.month - 1]} {day.year}" if lang != "en" else \
            f"{day.day} {day:%B %Y}"
        return check_box(t(f"Et chez vous, le {d}\u00a0?", f"And at your address, on {d}?"),
                         t(f"Entrez votre adresse : on vous dit gratuitement ce que les stations les plus proches ont "
                           f"mesuré ce jour-là. Le relevé complet est à {price}.",
                           f"Enter your address: we tell you for free what the nearest stations measured that day. "
                           f"The full report is {price}."), f,
                         t(f"Et chez vous le {day.day} {MOIS_COURT[day.month - 1]} ?", f"Your address on {day.day} "
                           f"{day:%b}?") if sticky else "", t("Vérifier gratuitement", "Check for free"))
    return check_box(t(f"Vérifier une adresse{' à ' + where if where else ''} à une date",
                       f"Check an address{' in ' + where if where else ''} on a date"),
                     t(f"Gratuit : ce que les stations Météo-France les plus proches ont mesuré ce jour-là (températures, "
                       f"pluie, rafales, orage, grêle). Le relevé PDF complet est à {price}.",
                       f"Free: what the nearest Météo-France stations measured that day (temperatures, "
                       f"rain, gusts, thunderstorms, hail). The full PDF report is {price}."), f,
                     t("Que s'est-il passé chez vous ?", "What happened at your address?") if sticky else "",
                     t("Vérifier gratuitement", "Check for free"))
