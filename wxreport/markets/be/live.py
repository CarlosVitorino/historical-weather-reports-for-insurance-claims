"""What is happening now on the Belgian storm pages: the RMI's warnings for the province (from MeteoAlarm, already
collected by wxwarnings) and the last storm its stations measured. The block itself: wxreport/nowblock.py."""
from datetime import date, datetime

from ... import warnings_page
from ...nowblock import ADVICE, MAX_AGE, RECENT, Past, Place, Warn, card, fresh, merge, up_to, when  # noqa: F401
from . import TZ, check as be_check, tx
from .fmt import BRUSSELS, Fmt
from .storms import Day, Town, TownDay

# MeteoAlarm areas: the provinces (Brussels is in Brabant) and the coast.
COAST = "BE801"
ZONES = {
    "BE001": ("Arlon", "Bastogne"), "BE002": ("Antwerp", "Mechelen", "Turnhout"),
    "BE003": ("Ghent", "Aalst", "Sint-Niklaas", "Dendermonde"), "BE004": ("Brussels", "Leuven", "Vilvoorde", "Wavre"),
    "BE005": ("Charleroi", "Mons", "La Louvière", "Tournai", "Mouscron"), "BE006": ("Namur", "Dinant"),
    "BE007": ("Hasselt", "Genk", "Sint-Truiden"), "BE008": ("Liège", "Seraing", "Verviers", "Eupen"),
    "BE009": ("Bruges", "Kortrijk", "Ostend", "Roeselare", "Ypres", "Knokke-Heist"), COAST: ("Ostend", "Knokke-Heist")}
NAMES = {
    "BE001": ("Luxembourg", "Luxemburg", "Luxembourg"), "BE002": ("Anvers", "Antwerpen", "Antwerp"),
    "BE003": ("Flandre orientale", "Oost-Vlaanderen", "East Flanders"), "BE004": ("Brabant et Bruxelles", "Brabant en Brussel", "Brabant and Brussels"),
    "BE005": ("Hainaut", "Henegouwen", "Hainaut"), "BE006": ("Namur", "Namen", "Namur"), "BE007": ("Limbourg", "Limburg", "Limburg"),
    "BE008": ("Liège", "Luik", "Liège"), "BE009": ("Flandre occidentale", "West-Vlaanderen", "West Flanders"), COAST: ("Littoral", "Kust", "Coast")}
HAZ = {"wind": ("vent", "wind", "wind"), "rain": ("pluie", "regen", "rain"), "storm": ("orages", "onweer", "thunderstorms"),
       "snow": ("neige et verglas", "sneeuw en gladheid", "snow and ice"), "cold": ("grand froid", "strenge koude", "extreme cold"),
       "heat": ("chaleur", "hitte", "heat"), "flood": ("inondation", "overstroming", "flooding"),
       "coastal": ("marée de tempête", "stormtij", "storm tide"), "fog": ("brouillard", "mist", "fog")}
COLOUR = {2: ("jaune", "geel", "yellow"), 3: ("orange", "oranje", "orange"), 4: ("rouge", "rood", "red")}
ATTRIBUTE = {2: "Gele", 3: "Oranje", 4: "Rode"}      # Dutch, before "waarschuwing"


def zones_of(town: Town) -> list[str]:
    return [z for z, towns in ZONES.items() if town.en in towns]


def _title(r: dict, lang: str) -> str:
    t = tx(lang)
    c, h = COLOUR[r["level"]], HAZ.get(r["haz"])
    what = t(*h) if h else ""
    return t(f"Avertissement {c[0]}", f"{ATTRIBUTE[r['level']]} waarschuwing", f"{c[2].capitalize()} warning") + \
        (t(f"\u00a0: {what}", f": {what}", f": {what}") if what else "")


def _warn(r: dict, lang: str, now: datetime, areas: bool) -> Warn:
    t, f = tx(lang), Fmt(lang)
    own = (r.get("loc") or {}).get(lang) or {}
    label = t(*COLOUR[r["level"]]).capitalize() + t("\u00a0: ", ": ", ": ") + t(*HAZ.get(r["haz"], ("autre", "andere", "other")))
    if areas:
        names = list(dict.fromkeys(t(*NAMES[z]) for z in r["zones_all"] if z in NAMES))
        label += f" ({', '.join(names)})" if len(names) < 6 else ""
    facts = []
    if r["haz"] in ("wind", "storm") and (v := up_to(r["text"], "km/h")):
        facts.append((t("Rafales attendues", "Verwachte windstoten", "Expected gusts"), t("jusqu'à ", "tot ", "up to ") + f.kmh_value(v)))
    return Warn(r["haz"], r["haz"], r["level"], _title(r, lang), label, when(r["onset"]) or now, when(r["ends"]),
                own.get("text") or r["text"], own.get("url") or r["url"], tuple(facts), ADVICE.get(r["haz"], ()))


def now_card(state: dict, days: list[Day], lang: str, price: str, now: datetime, town: Town | None = None,
             tds: list[TownDay] | None = None, asked: str | None = None) -> str:
    """The block for a town, or for the whole country on the index. state: wxwarnings' state."""
    t, f = tx(lang), Fmt(lang)
    today = now.astimezone(BRUSSELS).date()
    eu = state.get("eu") or {}
    checked = fresh(eu.get("checked"), now) if (eu.get("countries") or {}).get("BE") == "ok" else None
    mine = zones_of(town) if town else list(NAMES)

    def here(rows):
        return [r | {"zones_all": r["zones"]} for r in rows if r["region"] == "BE" and set(r["zones"]) & set(mine)]
    active = here(eu.get("active", [])) if checked else []
    if not town:
        active = merge(active, lambda r: (r["haz"], r["level"]), now)
        for r in active:
            r["zones_all"] = [z for x in here(eu.get("active", [])) if (x["haz"], x["level"]) == (r["haz"], r["level"]) for z in x["zones"]]

    # The storm that has just passed: what the stations measured, else an orange or red warning that has ended.
    past = None
    newest = (tds[0] if tds else None) if town else (days[0] if days else None)
    day = (newest.day.day if town else newest.day) if newest else None
    over = next((r for r in sorted(here(eu.get("ended", [])), key=lambda r: r["ends"], reverse=True)
                 if r["level"] >= 3 and r["haz"] in ("wind", "storm")), None) if checked else None
    over_day = when(over["ends"]).astimezone(BRUSSELS).date() if over else None
    if over and (today - over_day).days <= 1 and (day is None or over_day > day):
        said = (t("demain", "morgen", "tomorrow") if over_day == today else t("dans la journée", "in de loop van de dag", "later today"))
        past = Past(_title(over, lang), over_day, ((t("Rafales mesurées", "Gemeten windstoten", "Measured gusts"), said),),
                    t(f"Terminé à {f.time(when(over['ends']))}", f"Afgelopen om {f.time(when(over['ends']))}", f"Ended at {f.time(when(over['ends']))}"), False)
    elif newest:
        top = (newest.top or newest.nearest) if town else newest.top
        name = (newest.day if town else newest).name
        past = Past(t(f"Tempête {name}", f"Storm {name}", f"Storm {name}") if name else t("Coup de vent", "Stormwind", "Gale"), day,
                    ((t("Plus forte rafale", "Hoogste windstoot", "Highest gust"), f.kmh_value(round(top["kmh"]))),
                     (t("Station", "Station", "Station"), top["name"])))

    def hook(d: date | None, ready: bool):
        photos = t("Prenez des photos avant de réparer et prévenez votre assureur au plus vite. ",
                   "Neem foto's voor u herstelt en verwittig uw verzekeraar zo snel mogelijk. ",
                   "Take photos before you repair, and tell your insurer as soon as you can. ")
        if d and ready:
            text = photos + t("Le relevé des rafales mesurées à la station la plus proche est prêt.",
                              "Het rapport met de windstoten van het dichtstbijzijnde station is klaar.",
                              "The report of the gusts measured at the nearest station is ready.")
        elif d:
            text = photos + (t("Le relevé des mesures d'aujourd'hui sera prêt demain.", "Het rapport met de metingen van vandaag is morgen klaar.",
                               "The report of today's measurements will be ready tomorrow.") if d >= today else
                             t("Le relevé des mesures d'hier sera prêt dans la journée.", "Het rapport met de metingen van gisteren is vandaag klaar.",
                               "The report of yesterday's measurements will be ready later today."))
        else:
            text = t("Voyez si une tempête a touché votre adresse, à la date de votre choix.",
                     "Kijk of een storm uw adres heeft getroffen, op de datum die u kiest.",
                     "See whether a storm reached your address, on any date.")
        return (text, be_check.path(lang) + (f"?date={d.isoformat()}" if d and d < today else ""),
                t(f"Vérification gratuite. Relevé PDF\u00a0: {price}.", f"Gratis controle. Pdf-rapport: {price}.", f"Free check. PDF report: {price}."))

    place = Place(
        lang, TZ, t(*NAMES[mine[0]]) if town else (t("Une partie de la Belgique", "Een deel van België", "Parts of Belgium") if active else t("Belgique", "België", "Belgium")), f.time,
        lambda d: f.date(d).removesuffix(f" {d.year}"), t("Site de l'IRM", "Website van het KMI", "RMI website"), warnings_page.home_path(lang, "be"),
        t("IRM, lu à {t}", "KMI, gelezen om {t}", "RMI, read at {t}"),
        t("Lire l'avertissement de l'IRM", "Lees de waarschuwing van het KMI", "Read the RMI's warning"), hook,
        lambda d: be_check.box_form(lang, d, town.name(lang) if town else ""),
        advise=bool(town), checked=checked, warns=[_warn(r, lang, now, not town) for r in active], past=past,
        picked=next((x.day.day for x in tds or [] if x.day.day.isoformat() == asked), tds[0].day.day if tds else None), asked=bool(asked))
    return card(place, now)
