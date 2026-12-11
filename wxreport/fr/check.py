"""La vérification gratuite : une adresse et une date, une réponse courte, puis le relevé payant.

Only data/fr_wind.db is read (the storm pages' database: every station's highest gust per day since 2020, the
stations that observed hail or a thunderstorm, and orange/red vigilance on the days already read), so a check makes no
request to Météo-France. What stays in the paid report: gust times, the direction and list of every station, rain at
the address, hour by hour, catastrophe naturelle, the PDF. See wxreport/check.py for the shared page.
"""
from contextlib import closing
from datetime import date, timedelta
from math import cos, radians

from ..check import Page, Result, Words, box as check_box, check_href, form as check_form
from ..geo import bearing_deg
from . import EN_PREFIX, MIN_DATE, PREFIX, home, tr
from .storms import km
from .wind import EXPOSED, HISTORY_FROM, STORM_KMH, lowland, named_for

PATHS = {"fr": f"{PREFIX}/verifier", "en": f"{EN_PREFIX}/check"}
RADIUS_KM = 25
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
                 f"{home(lang)}#exemple", t("ou commander directement", "or order directly"))


def path(lang: str) -> str:
    return PATHS["en" if lang == "en" else "fr"]


def api(lang: str) -> str:
    return "/api/fr"


def fmt_km(x: float) -> str:
    return f"{x:.0f} km" if x >= 10 else f"{x:.1f} km".replace(".", ",")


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


def summary(rows: list[dict]) -> dict:
    low = [r for r in rows if r["low"] and r["gust"] is not None]
    top = low[0] if low else None
    return {"top": top, "n": len(low), "n_storm": sum(1 for r in low if r["gust"] >= STORM_KMH - 1e-6),
            "hail": sorted((r for r in rows if r["grele"]), key=lambda r: r["km"]),
            "orage": sorted((r for r in rows if r["orag"]), key=lambda r: r["km"])}


def _bit(s: dict, lang: str) -> str:
    if s["top"]:
        return kmh(s["top"]["gust"])
    if s["hail"]:
        return tr(lang)("Grêle", "Hail")
    return "—"


def name(r: dict) -> str:
    return r["name"].title()


def result(db, lat: float, lon: float, day: date, address: str, dep: str | None = None, kind: str = "",
           lang: str = "fr", today: date | None = None) -> Result:
    t = tr(lang)
    today = today or date.today()
    if db is None:
        return _none(lang, "empty")
    if day < HISTORY_FROM:
        return _none(lang, "old")
    last = latest_day(db)
    if last is None or day > last:
        return _none(lang, "pending", last)
    days = [d for d in (day - timedelta(days=1), day, day + timedelta(days=1)) if d < today]
    rows = around(db, lat, lon, days)
    s = summary(rows.get(day, []))
    if not s["n"] and not s["hail"] and not s["orage"]:
        return _none(lang, "empty")
    by_day = {d: summary(r) for d, r in rows.items()}
    strip = [(day_short(d, lang), _bit(x, lang), check_href(path(lang), address, d, lat, lon, kind), d == day)
             for d, x in by_day.items()]
    top, hail, orage = s["top"], s["hail"], s["orage"]
    vig = vigilance(db, day, dep)
    named = named_for(day.isoformat())
    storm_name = f" ({t('tempête', 'storm')} {named[1]})" if named else ""
    seen = hail[0] if hail else (orage[0] if orage else None)
    tiles = [
        (t("Plus forte rafale", "Strongest gust"), kmh(top["gust"]) if top else "—",
         f"{name(top)} · {fmt_km(top['km'])}" if top else t("aucune mesure", "no reading")),
        (t(f"Stations ≥ {STORM_KMH} km/h", f"Stations ≥ {STORM_KMH} km/h"), t(f"{s['n_storm']} sur {s['n']}",
         f"{s['n_storm']} of {s['n']}"), t(f"à moins de {RADIUS_KM} km", f"within {RADIUS_KM} km")),
        (t("Orage, grêle", "Thunderstorm, hail"),
         t("Grêle", "Hail") if hail else (t("Orage", "Thunderstorm") if orage else "—"),
         t(f"observé à {name(seen)}, {fmt_km(seen['km'])}", f"observed at {name(seen)}, {fmt_km(seen['km'])}")
         if seen else t("non observé", "not observed")),
        (t("Vigilance", "Warning"),
         {4: t("Rouge", "Red"), 3: "Orange"}.get(vig, "—") if vig is not None else "—",
         t("vent ou orages", "wind or storms") if (vig or 0) >= 3 else
         (t("ni orange ni rouge", "neither orange nor red") if vig is not None else
          t("dans le relevé", "in the report")))]
    gust = top["gust"] if top else 0
    if gust >= STORM_KMH - 1e-6 or hail:
        level = "storm"
        if gust >= STORM_KMH - 1e-6:
            title = t("Une tempête a été mesurée près de chez vous ce jour-là.",
                      "A storm was measured near your address that day.")
            text = t(f"{s['n_storm']} station{'s' if s['n_storm'] > 1 else ''} sur {s['n']} à moins de {RADIUS_KM} km "
                     f"{'ont' if s['n_storm'] > 1 else 'a'} dépassé {STORM_KMH} km/h, jusqu'à {kmh(gust)} à "
                     f"{name(top)}, {fmt_km(top['km'])} de votre adresse{storm_name}.",
                     f"{s['n_storm']} of the {s['n']} stations within {RADIUS_KM} km passed {STORM_KMH} km/h, up to "
                     f"{kmh(gust)} at {name(top)}, {fmt_km(top['km'])} from your address{storm_name}.")
            if hail:
                text += t(" De la grêle a aussi été observée.", " Hail was also observed.")
        else:
            title = t("De la grêle a été observée près de chez vous ce jour-là.",
                      "Hail was observed near your address that day.")
            text = t(f"À la station de {name(hail[0])}, {fmt_km(hail[0]['km'])} de votre adresse.",
                     f"At the {name(hail[0])} station, {fmt_km(hail[0]['km'])} from your address.")
    elif gust >= WIND_KMH:
        level = "wind"
        title = t("Un coup de vent a été mesuré près de chez vous ce jour-là.",
                  "Strong wind was measured near your address that day.")
        text = t(f"Jusqu'à {kmh(gust)} à {name(top)}, {fmt_km(top['km'])} de votre adresse. Beaucoup de contrats "
                 f"retiennent 100 km/h, certains 80 km/h : le relevé compare les mesures aux deux.",
                 f"Up to {kmh(gust)} at {name(top)}, {fmt_km(top['km'])} from your address. Many French policies use "
                 f"100 km/h, some 80 km/h: the report compares the measurements with both.")
    else:
        level = "calm"
        title = t("Pas de tempête mesurée près de chez vous ce jour-là.", "No storm was measured near your address "
                  "that day.")
        text = (t(f"La plus forte rafale à moins de {RADIUS_KM} km : {kmh(gust)}. ",
                  f"The strongest gust within {RADIUS_KM} km: {kmh(gust)}. ") if top else "") + t(
            "Le relevé complet couvre aussi la pluie tombée à votre adresse, le gel, la neige et les orages : utile "
            "pour un dégât des eaux.", "The full report also covers the rain that fell at your address, frost, snow "
            "and thunderstorms: useful for water damage.")
    first = None
    if top:
        first = (kmh(top["gust"]), t(f"{name(top)} · à {fmt_km(top['km'])}", f"{name(top)} · {fmt_km(top['km'])} away"),
                 t(f"{top['alt']:.0f} m d'altitude", f"{top['alt']:.0f} m above sea level")
                 if top["alt"] is not None else "")
    return Result(level, title, text, tiles, strip, first, max(s["n"] - 1, 0) if first else 0)


def latest_day(db) -> date | None:
    """The last day the gust database holds (it is refreshed once a day from Météo-France's "latest" files)."""
    with closing(db._conn()) as c:
        r = c.execute("SELECT MAX(day) d FROM daymax").fetchone()
    return date.fromisoformat(r["d"]) if r and r["d"] else None


def _none(lang: str, why: str, last: date | None = None) -> Result:
    """No answer from the database. why: old (before HISTORY_FROM), pending (after the last day loaded), empty (no
    station within RADIUS_KM had a reading that day). The report reads Météo-France's own files, so it still works."""
    t = tr(lang)
    full = t("Le relevé complet lit directement les fichiers horaires de Météo-France : il couvre toute date depuis "
             "2000 jusqu'à hier.", "The full report reads Météo-France's hourly files directly: it covers any date "
             "from 2000 to yesterday.")
    if why == "old":
        return Result("none", t(f"La vérification gratuite commence en {HISTORY_FROM.year}.",
                                f"The free check starts in {HISTORY_FROM.year}."), full)
    if why == "pending":
        upto = (t(f" Elle va pour l'instant jusqu'au {day_long(last, lang)}.", f" For now it goes up to "
                  f"{day_long(last, lang)}.") if last else "")
        return Result("none", t("Cette date n'est pas encore dans la vérification gratuite.",
                                "This date isn't in the free check yet."),
                      t("La base des rafales est mise à jour une fois par jour.", "The gust database is updated once "
                        "a day.") + upto + " " + full)
    return Result("none", t("Aucune station Météo-France proche n'a de mesure ce jour-là.",
                            "No nearby Météo-France station has a reading for that day."),
                  t(f"Aucune mesure dans notre base à moins de {RADIUS_KM} km. ", f"Nothing in our database within "
                    f"{RADIUS_KM} km. ") + full)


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
        days_label=t("Jours voisins", "Neighbouring days"))


# -- the hooks: heroes, storm pages, guides ----------------------------------------------------------------------------
# Claim types where the free check has something to say (wind, hail, thunderstorms). Rain, frost and road accidents
# need what only the report reads (rain at the address, hourly temperature, visibility): those pages keep their direct
# order button.
CHECK_KINDS = ("", "full", "tempete", "grele")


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
        return check_box(t(f"Et chez vous, le {d} ?", f"And at your address, on {d}?"),
                         t(f"Entrez votre adresse : on vous dit gratuitement ce que les stations les plus proches ont "
                           f"mesuré ce jour-là. Le relevé complet est à {price}.",
                           f"Enter your address: we tell you for free what the nearest stations measured that day. "
                           f"The full report is {price}."), f,
                         t(f"Et chez vous le {day.day} {MOIS_COURT[day.month - 1]} ?", f"Your address on {day.day} "
                           f"{day:%b}?") if sticky else "", t("Vérifier gratuitement", "Check for free"))
    return check_box(t(f"Vérifier une adresse{' à ' + where if where else ''} à une date",
                       f"Check an address{' in ' + where if where else ''} on a date"),
                     t(f"Gratuit : ce que les stations Météo-France les plus proches ont mesuré ce jour-là (rafales, "
                       f"orage, grêle, vigilance). Le relevé PDF complet est à {price}.",
                       f"Free: what the nearest Météo-France stations measured that day (gusts, thunderstorms, hail, "
                       f"warnings). The full PDF report is {price}."), f,
                     t("Que s'est-il passé chez vous ?", "What happened at your address?") if sticky else "",
                     t("Vérifier gratuitement", "Check for free"))
