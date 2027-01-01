"""The Belgian storm pages, in French, Dutch and English: the index, one page per storm day, one per town.

They use the same page parts as the French and US storm pages (the sr-* styles in site.py, the Leaflet map of
storms.js, the day switcher of storm-city.js) on the data of storms.py. Each page answers the Belgian question, the
Royal Decree's: did the RMI station nearest the place reach THRESHOLD_KMH?
"""
import json
from datetime import date, datetime
from html import escape

from ...assets import asset
from ...check import box as check_box, form as check_form
from ...storm_ui import tiles
from . import MIN_DATE, NEAR_KM, PATHS, THRESHOLD_KMH, path, tx
from . import check as be_check
from .fmt import Fmt
from .storms import TOWNS, Day, Town, TownDay, slug, town_days, towns_hit

RECENT_DAYS = 365     # an unnamed storm day with a single station at 100 km/h+ is indexed for this long


def section(lang: str) -> str:
    return PATHS["storms"][lang]


def day_path(d: date, lang: str) -> str:
    return f"{section(lang)}/{d.isoformat()}"


def town_path(town: Town, lang: str) -> str:
    return f"{section(lang)}/{slug(town.name(lang))}"


def unit(lang: str) -> str:
    return "km/u" if lang == "nl" else "km/h"


def kmh(v: float, lang: str) -> str:
    return f"{int(round(v))} {unit(lang)}"


def at(g: dict, lang: str) -> str:
    """When the gust was measured: to the 10 minutes (AWS) or the hour it falls in (SYNOP), Brussels time."""
    f, t = Fmt(lang), datetime.fromisoformat(g["t"].replace("Z", "+00:00"))
    return f.hour_range(t) if g.get("net") == "synop" else f.time(t)


def where(g: dict, lang: str) -> str:
    f = Fmt(lang)
    return tx(lang)(f"à {f.km(g['km'])} au {f.direction(g['bearing'])}", f"op {f.km(g['km'])} ten {f.direction(g['bearing'])}",
                    f"{f.km(g['km'])} {f.direction(g['bearing'])}")


def storm_label(d: Day, lang: str) -> str:
    t = tx(lang)
    return t(f"Tempête {d.name}", f"Storm {d.name}", f"Storm {d.name}") if d.name else t("Coup de vent", "Storm", "Gale")


def indexable(d: Day, today: date) -> bool:
    """Named storms, days with two stations or more at THRESHOLD_KMH, and the last year's days go to search engines."""
    return bool(d.name) or len(d.strong) >= 2 or (today - d.day).days <= RECENT_DAYS


def crumbs(trail: list[tuple[str, str | None]], lang: str) -> str:
    parts = [f'<a href="{p}">{escape(n)}</a>' if p else f'<span aria-current="page">{escape(n)}</span>' for n, p in trail]
    return f'<nav class="crumbs" aria-label="{tx(lang)("Fil d&#39;Ariane", "Kruimelpad", "Breadcrumb")}">{" / ".join(parts)}</nav>'


def trail_home(lang: str) -> list[tuple[str, str]]:
    t = tx(lang)
    return [(t("Accueil", "Home", "Home"), path("home", lang)), (t("Tempêtes", "Stormen", "Storms"), section(lang))]


def sources(lang: str) -> str:
    return '<p class="fine sr-src">' + tx(lang)(
        "Source : Institut royal météorologique (IRM), données ouvertes des stations automatiques (valeurs de 10 "
        "minutes) et synoptiques (valeurs horaires), CC BY 4.0. Weather Evidence est indépendant et n'est pas affilié "
        "à l'IRM. Une station mesure le vent là où elle se trouve : ces pages ne disent pas ce qui s'est passé à une "
        "adresse précise. Une rafale très au-dessus de toutes les stations voisines le même jour est écartée comme "
        "panne probable du capteur. Les valeurs récentes peuvent ne pas être encore validées par l'IRM. Heures de "
        "Bruxelles.",
        "Bron: Koninklijk Meteorologisch Instituut (KMI), open data van de automatische stations (10-minutenwaarden) "
        "en de synoptische stations (uurwaarden), CC BY 4.0. Weather Evidence is onafhankelijk en niet verbonden aan "
        "het KMI. Een station meet de wind waar het staat: deze pagina's zeggen niet wat er op een bepaald adres "
        "gebeurde. Een windstoot ver boven alle nabije stations op dezelfde dag wordt weggelaten als waarschijnlijke "
        "sensorfout. Recente waarden zijn mogelijk nog niet gevalideerd door het KMI. Uren in Brusselse tijd.",
        "Source: Royal Meteorological Institute of Belgium (RMI), open data from the automatic stations (10-minute "
        "values) and the synoptic stations (hourly values), CC BY 4.0. Weather Evidence is independent and not "
        "affiliated with the RMI. A station measures the wind where it stands: these pages do not say what happened "
        "at a particular address. A gust far above every nearby station on the same day is left out as a likely "
        "sensor fault. Recent values may not yet be validated by the RMI. Brussels time.") + "</p>"


def cta(lang: str, price: str, day: date | None = None, where_: str = "", sticky: bool = False) -> str:
    """The free check, with the storm's date filled in on a day or town page."""
    t, f = tx(lang), Fmt(lang)
    form = check_form(be_check.path(lang), be_check.words(lang), be_check.API, day=day, variant="box",
                      max_day=be_check.yesterday(), min_day=MIN_DATE,
                      address_ph=t(f"Votre adresse à {where_}", f"Uw adres in {where_}", f"Your address in {where_}")
                      if where_ else "")
    if day:
        return check_box(
            t(f"Des dégâts chez vous le {f.date(day)}\u00a0?", f"Schade bij u op {f.date(day)}?", f"Damage at your home on {f.date(day)}?"),
            t(f"La garantie tempête de votre assurance incendie joue si la station de l'IRM la plus proche a mesuré "
              f"{THRESHOLD_KMH} km/h. Vérifiez gratuitement votre adresse ; le relevé PDF est à {price}.",
              f"De stormdekking van uw brandverzekering speelt als het dichtstbijzijnde KMI-station {THRESHOLD_KMH} km/u "
              f"mat. Controleer gratis uw adres; het pdf-rapport kost {price}.",
              f"Your fire policy's storm cover applies if the nearest RMI station measured {THRESHOLD_KMH} km/h. Check "
              f"your address for free; the PDF report is {price}."), form,
            t(f"Des dégâts le {f.date(day)} ?", f"Schade op {f.date(day)}?", f"Damage on {f.date(day)}?") if sticky else "",
            t("Vérifier", "Controleren", "Check"))
    return check_box(
        t("Vérifier une adresse à une date", "Een adres op een datum controleren", "Check an address on a date"),
        t(f"Gratuit : la station de l'IRM la plus proche a-t-elle atteint {THRESHOLD_KMH} km/h ce jour-là ? Les mesures, "
          f"station par station, sont dans le relevé PDF à {price}.",
          f"Gratis: haalde het dichtstbijzijnde KMI-station die dag {THRESHOLD_KMH} km/u? De metingen, station per "
          f"station, staan in het pdf-rapport van {price}.",
          f"Free: did the nearest RMI station reach {THRESHOLD_KMH} km/h that day? The measurements, station by "
          f"station, are in the {price} PDF report."), form)


# -- map and lists ---------------------------------------------------------------------------------------------------
def storm_map(gusts: list[dict], label: str, lang: str, town: Town | None = None) -> str:
    t = tx(lang)
    points = [[g["lat"], g["lon"], "wind" if g["kmh"] >= THRESHOLD_KMH else "station",
               f'{g["name"]} · {kmh(g["kmh"], lang)}'] for g in gusts]
    data: dict = {"points": points, "paths": []}
    ring = ""
    if town:
        data |= {"center": [town.lat, town.lon, town.name(lang)], "ring_mi": NEAR_KM / 1.609344}
        ring = f'<span><i class="lg lg-ring"></i>{NEAR_KM} km</span>'
    kinds = {p[2] for p in points}
    legend = "".join(item for kind, item in (
        ("wind", f'<span><i class="lg lg-wind"></i>{t("Rafale", "Windstoot", "Gust")} ≥ {THRESHOLD_KMH} {unit(lang)}</span>'),
        ("station", f'<span><i class="lg lg-grey"></i>{t("Autre station", "Ander station", "Other station")}</span>')) if kind in kinds)
    attr = escape(json.dumps(data, separators=(",", ":"), ensure_ascii=False), quote=True)
    return (f'<figure class="sr-map"><div id="storm-map" data-storm="{attr}" role="img" aria-label="{escape(label)}">'
            f'</div><figcaption class="sr-mleg">{legend}{ring}</figcaption></figure>')


def station_list(gusts: list[dict], lang: str, town: Town | None = None) -> str:
    t = tx(lang)
    rows = ""
    for g in gusts:
        kind = "wind" if g["kmh"] >= THRESHOLD_KMH else "grey"
        place = where(g, lang) if town else ""
        meta = t(f"{g['alt']:.0f} m d'altitude", f"{g['alt']:.0f} m hoogte", f"{g['alt']:.0f} m above sea level") \
            if g.get("alt") is not None else ""
        period = t("rafale de 3 s, valeur de 10 min", "windstoot van 3 s, 10-minutenwaarde", "3-second gust, 10-minute value") \
            if g.get("net") == "aws" else t("pointe horaire", "uurpiek", "hourly peak")
        rows += (f'<li class="k-{kind}"><span class="sr-t">{escape(at(g, lang))}</span><div><b>{escape(kmh(g["kmh"], lang))}</b>'
                 f'<span class="sr-pl">{escape(g["name"])}{" · " + escape(place) if place else ""}</span>'
                 f'<span class="sr-ml">{escape(" · ".join(x for x in (period, meta) if x))}</span></div></li>')
    return f'<ul class="sr-list">{rows}</ul>'


def loading_body(h1: str, trail: list, price: str, lang: str, where_: str | None = None) -> str:
    """While the RMI history is still being read: no totals, which would be partial (and false)."""
    t = tx(lang)
    return (f'<div class="page sr-wrap">{crumbs(trail, lang)}'
            f'<header class="sr-intro"><p class="eyebrow">{t("Tempêtes", "Stormen", "Storms")}</p><h1>{escape(h1)}</h1>'
            f'<p class="lede">{t("Les mesures de l&#39;IRM se chargent. Revenez dans quelques minutes.", "De KMI-metingen worden geladen. Kom over enkele minuten terug.", "The RMI measurements are loading. Please come back in a few minutes.")}</p></header>'
            f'{cta(lang, price, where_=where_) if where_ else cta(lang, price)}{sources(lang)}</div>')


# -- index -----------------------------------------------------------------------------------------------------------
def index_page(days: list[Day], price: str, lang: str, now: str = "") -> tuple[str, str, str]:
    """(title, description, body)."""
    t, f = tx(lang), Fmt(lang)
    if not days:
        h1 = t("Les tempêtes en Belgique", "Stormen in België", "Storms in Belgium")
        return h1, "", loading_body(h1, [*trail_home(lang)[:1], (trail_home(lang)[1][0], None)], price, lang)
    first = min(d.day for d in days).year
    big = max(days, key=lambda d: d.top["kmh"])
    latest = days[0]
    lede = t(f"Chaque jour où une station de l'IRM a mesuré une rafale d'au moins {THRESHOLD_KMH} km/h depuis {first} : "
             f"le seuil de l'arrêté royal pour la garantie tempête, station par station, avec les communes touchées.",
             f"Elke dag waarop een KMI-station sinds {first} een windstoot van minstens {THRESHOLD_KMH} km/u mat: de "
             f"drempel van het koninklijk besluit voor de stormdekking, station per station, met de getroffen gemeenten.",
             f"Every day an RMI station measured a gust of at least {THRESHOLD_KMH} km/h since {first}: the Royal "
             f"Decree's threshold for storm cover, station by station, with the towns hit.")
    record = tiles([
        (t("Jours de tempête", "Stormdagen", "Storm days"), str(len(days)), t(f"depuis {first}", f"sinds {first}", f"since {first}")),
        (t("Plus forte rafale", "Hoogste windstoot", "Highest gust"), kmh(big.top["kmh"], lang), f"{big.top['name']}, {f.date(big.day)}"),
        (t("Dernière tempête", "Laatste storm", "Latest storm"), f.date(latest.day), f"{kmh(latest.top['kmh'], lang)} · {latest.top['name']}"),
        (t("Tempêtes nommées", "Stormen met een naam", "Named storms"), str(len({d.name for d in days if d.name})),
         ", ".join(sorted({d.name for d in days if d.name}, key=lambda n: next(d.day for d in days if d.name == n),
                          reverse=True)[:3]))])
    rows = "".join(
        f'<tr><td class="sr-cd" data-label="{t("Date", "Datum", "Date")}">{escape(f.date(d.day))}</td>'
        f'<td class="sr-cc" data-label="{t("Tempête", "Storm", "Storm")}"><a class="sr-rl" href="{day_path(d.day, lang)}">'
        f'{escape(storm_label(d, lang))}</a></td>'
        f'<td class="sr-cn" data-label="{t("Plus forte rafale", "Hoogste windstoot", "Highest gust")}"><b>{escape(kmh(d.top["kmh"], lang))}</b>'
        f'<small>{escape(d.top["name"])}</small></td>'
        f'<td class="sr-cn" data-label="Stations ≥ {THRESHOLD_KMH} {unit(lang)}"><b>{len(d.strong)}</b></td></tr>' for d in days)
    table = (f'<div class="sr-tw"><table class="sr-table"><thead><tr><th>{t("Date", "Datum", "Date")}</th>'
             f'<th>{t("Tempête", "Storm", "Storm")}</th><th class="sr-cn">{t("Plus forte rafale", "Hoogste windstoot", "Highest gust")}</th>'
             f'<th class="sr-cn">Stations ≥ {THRESHOLD_KMH} {unit(lang)}</th></tr></thead><tbody>{rows}</tbody></table></div>')
    counts = [(town, sum(1 for td in town_days(town, days) if td.rule_met)) for town in TOWNS]
    chips = "".join(f'<li><a href="{town_path(town, lang)}">{escape(town.name(lang))} <span>{n}</span></a></li>'
                    for town, n in sorted(counts, key=lambda x: x[0].name(lang)))
    body = f"""<div class="page sr-wrap">{crumbs([*trail_home(lang)[:1], (trail_home(lang)[1][0], None)], lang)}
<header class="sr-intro"><p class="eyebrow">{t("Tempêtes", "Stormen", "Storms")}</p><h1>{t(f"Les tempêtes en Belgique depuis {first}", f"Stormen in België sinds {first}", f"Storms in Belgium since {first}")}</h1><p class="lede">{lede}</p></header>
{now}<section class="sr-record">{record}</section>
<section class="sr-block"><h2>{t("Par commune", "Per gemeente", "By town")}</h2>
<p class="sr-note">{t(f"Le chiffre : les jours où la station de l&#39;IRM la plus proche de la commune a atteint {THRESHOLD_KMH} km/h.", f"Het cijfer: de dagen waarop het KMI-station het dichtst bij de gemeente {THRESHOLD_KMH} km/u haalde.", f"The number: days on which the RMI station nearest the town reached {THRESHOLD_KMH} km/h.")}</p>
<ul class="sr-chips">{chips}</ul></section>
<section class="sr-block sr-tbl" id="storm-days"><h2>{t("Tous les jours de tempête", "Alle stormdagen", "Every storm day")} ({len(days)})</h2>{table}</section>
{cta(lang, price)}{sources(lang)}</div>"""
    title = t(f"Tempêtes en Belgique depuis {first} : rafales de l'IRM jour par jour", f"Stormen in België sinds {first}: "
              f"KMI-windstoten dag per dag", f"Storms in Belgium since {first}: RMI gusts day by day")
    description = t(f"{len(days)} jours avec une rafale de {THRESHOLD_KMH} km/h ou plus à une station de l'IRM depuis {first}, "
                    f"dont {big.name or f.date(big.day)} ({kmh(big.top['kmh'], lang)}) : les stations et les communes touchées.",
                    f"{len(days)} dagen met een windstoot van {THRESHOLD_KMH} km/u of meer aan een KMI-station sinds {first}, "
                    f"waaronder {big.name or f.date(big.day)} ({kmh(big.top['kmh'], lang)}): de stations en de getroffen gemeenten.",
                    f"{len(days)} days with a gust of {THRESHOLD_KMH} km/h or more at an RMI station since {first}, including "
                    f"{big.name or f.date(big.day)} ({kmh(big.top['kmh'], lang)}): the stations and the towns hit.")
    return title, description, body


# -- storm day -------------------------------------------------------------------------------------------------------
def day_page(d: Day, price: str, lang: str) -> tuple[str, str, str]:
    t, f = tx(lang), Fmt(lang)
    name, dd = storm_label(d, lang), f.date(d.day)
    strong, top = d.strong, d.top
    hit = towns_hit(d)
    h1 = t(f"{name} du {dd} : les rafales mesurées", f"{name} van {dd}: de gemeten windstoten",
           f"{name}, {dd}: the gusts measured")
    n = len(strong)
    lede = t(f"Le {dd}, {n} station{'s' if n > 1 else ''} de l'IRM {'ont' if n > 1 else 'a'} mesuré une rafale d'au "
             f"moins {THRESHOLD_KMH} km/h, la plus forte : {kmh(top['kmh'], lang)} à {top['name']} ({at(top, lang)}).",
             f"Op {dd} {'maten' if n > 1 else 'mat'} {n} KMI-station{'s' if n > 1 else ''} een windstoot van minstens "
             f"{THRESHOLD_KMH} km/u, de hoogste: {kmh(top['kmh'], lang)} in {top['name']} ({at(top, lang)}).",
             f"On {dd}, {n} RMI station{'s' if n > 1 else ''} measured a gust of at least {THRESHOLD_KMH} km/h, the "
             f"strongest: {kmh(top['kmh'], lang)} at {top['name']} ({at(top, lang)}).")
    figures = tiles([
        (t("Plus forte rafale", "Hoogste windstoot", "Highest gust"), kmh(top["kmh"], lang), f"{top['name']} · {at(top, lang)}"),
        (f"Stations ≥ {THRESHOLD_KMH} {unit(lang)}", str(n), t(f"sur {len(d.gusts)} mesurant le vent", f"van {len(d.gusts)} die wind meten",
                                                              f"of {len(d.gusts)} measuring wind")),
        (t("Communes", "Gemeenten", "Towns"), str(len(hit)), t(f"dont la station la plus proche a atteint {THRESHOLD_KMH} km/h",
                                                              f"waarvan het dichtstbijzijnde station {THRESHOLD_KMH} km/u haalde",
                                                              f"whose nearest station reached {THRESHOLD_KMH} km/h"))])
    town_block = ""
    if hit:
        chips = "".join(f'<li><a href="{town_path(tw, lang)}?jour={d.day.isoformat()}#storm">{escape(tw.name(lang))} '
                        f'<span>{kmh(g["kmh"], lang)}</span></a></li>'
                        for tw, g in sorted(hit, key=lambda x: -x[1]["kmh"]))
        town_block = (f'<section class="sr-block"><h2>{t("Communes touchées", "Getroffen gemeenten", "Towns hit")}</h2>'
                      f'<p class="sr-note">{t(f"La station de l&#39;IRM la plus proche de ces communes a mesuré {THRESHOLD_KMH} km/h ou plus : le test de l&#39;arrêté royal.", f"Het KMI-station het dichtst bij deze gemeenten mat {THRESHOLD_KMH} km/u of meer: de toets van het koninklijk besluit.", f"The RMI station nearest these towns measured {THRESHOLD_KMH} km/h or more: the Royal Decree&#39;s test.")}</p>'
                      f'<ul class="sr-chips">{chips}</ul></section>')
    label = t(f"Carte des stations de l'IRM le {dd}", f"Kaart van de KMI-stations op {dd}", f"Map of the RMI stations on {dd}")
    body = f"""<div class="page sr-wrap">{crumbs([*trail_home(lang), (dd, None)], lang)}
<header class="sr-intro"><p class="eyebrow">{t("Tempêtes", "Stormen", "Storms")}</p><h1>{escape(h1)}</h1><p class="lede">{escape(lede)}</p></header>
<section class="sr-block">{figures}
{storm_map(d.gusts, label, lang)}</section>
{town_block}<section class="sr-block"><h2>{t("Toutes les stations, de la plus forte rafale à la plus faible", "Alle stations, van de hoogste windstoot tot de laagste", "Every station, strongest gust first")}</h2>
<div class="sr-group">{station_list(d.gusts, lang)}</div></section>
{cta(lang, price, d.day)}{sources(lang)}</div>"""
    title = t(f"{name} du {dd} : rafales mesurées par l'IRM", f"{name} van {dd}: windstoten gemeten door het KMI",
              f"{name}, {dd}: gusts measured by the RMI")
    description = t(f"{name} du {dd} : {n} station{'s' if n > 1 else ''} à {THRESHOLD_KMH} km/h ou plus, jusqu'à "
                    f"{kmh(top['kmh'], lang)} à {top['name']}. Les rafales station par station et les communes touchées.",
                    f"{name} van {dd}: {n} station{'s' if n > 1 else ''} op {THRESHOLD_KMH} km/u of meer, tot "
                    f"{kmh(top['kmh'], lang)} in {top['name']}. De windstoten per station en de getroffen gemeenten.",
                    f"{name}, {dd}: {n} station{'s' if n > 1 else ''} at {THRESHOLD_KMH} km/h or more, up to "
                    f"{kmh(top['kmh'], lang)} at {top['name']}. Gusts station by station and the towns hit.")
    return title, description, body


# -- town ------------------------------------------------------------------------------------------------------------
def _chip_day(d: date, lang: str) -> str:
    return Fmt(lang).date(d).rsplit(" ", 1)[0]


def day_href(town: Town, d: date, latest: date, lang: str) -> str:
    return town_path(town, lang) if d == latest else f"{town_path(town, lang)}?jour={d.isoformat()}"


def rule_pill(td: TownDay, lang: str) -> str:
    t = tx(lang)
    if td.rule_met:
        title = t(f"La station la plus proche a atteint {THRESHOLD_KMH} km/h", f"Het dichtstbijzijnde station haalde {THRESHOLD_KMH} km/u",
                  f"The nearest station reached {THRESHOLD_KMH} km/h")
        return f'<span class="sr-pill sr-major" title="{title}">{t("Seuil atteint", "Drempel gehaald", "Threshold met")}</span>'
    return ""


def storm_panel(town: Town, tds: list[TownDay], sel: TownDay, price: str, lang: str) -> str:
    t, f = tx(lang), Fmt(lang)
    i = tds.index(sel)
    latest = tds[0].day.day
    d = sel.day
    href = lambda x: day_href(town, x.day.day, latest, lang)  # noqa: E731
    pills = ((f'<span class="sr-pill">{t("Dernière", "Laatste", "Latest")}</span>' if i == 0 else
              f'<a class="sr-tolatest" href="{town_path(town, lang)}#storm" data-day>{t("Dernière tempête", "Laatste storm", "Latest storm")} →</a>')
             + (f'<span class="sr-pill">{escape(storm_label(d, lang))}</span>' if d.name else "") + rule_pill(sel, lang))
    chips = "".join(
        f'<a class="sr-chip{" major" if x.rule_met else ""}" href="{href(x)}#storm" data-day'
        f'{" aria-current=true" if x is sel else ""}><b>{_chip_day(x.day.day, lang)}'
        f'{"" if x.day.day.year == latest.year else " " + str(x.day.day.year)}</b>'
        f'<span>{kmh(x.nearest["kmh"], lang)}</span></a>' for x in tds)
    strip = (f'<nav class="sr-strip" aria-label="{t("Jours de tempête près de", "Stormdagen bij", "Storm days near")} {escape(town.name(lang))}">'
             f'<div class="sr-chips-x">{chips}</div><a class="sr-all" href="#storm-days" data-sheet>'
             f'{t(f"Les {len(tds)} jours", f"Alle {len(tds)} dagen", f"All {len(tds)} days")}</a></nav>')
    nb, top = sel.nearest, sel.top
    n_strong = sum(1 for g in sel.near if g["kmh"] >= THRESHOLD_KMH)
    figures = tiles([
        (t("Station la plus proche", "Dichtstbijzijnde station", "Nearest station"), kmh(nb["kmh"], lang),
         f"{nb['name']} · {f.km(nb['km'])}"),
        (t(f"Plus forte rafale à {NEAR_KM} km", f"Hoogste windstoot binnen {NEAR_KM} km", f"Highest gust within {NEAR_KM} km"),
         kmh(top["kmh"], lang) if top else "—", top["name"] if top else t("aucune station", "geen station", "no station")),
        (f"Stations ≥ {THRESHOLD_KMH} {unit(lang)}", str(n_strong),
         t(f"sur {len(sel.near)} à moins de {NEAR_KM} km", f"van {len(sel.near)} binnen {NEAR_KM} km", f"of {len(sel.near)} within {NEAR_KM} km"))])
    shown = sel.near if nb in sel.near else [nb, *sel.near]
    newer = (f'<a href="{href(tds[i - 1])}#storm" data-day>← {t("Tempête plus récente", "Recentere storm", "Newer storm")}</a>'
             if i > 0 else "<span></span>")
    older = (f'<a href="{href(tds[i + 1])}#storm" data-day>{t("Tempête plus ancienne", "Oudere storm", "Older storm")} →</a>'
             if i + 1 < len(tds) else "<span></span>")
    name, dd = escape(town.name(lang)), f.date(d.day)
    label = t(f"Carte des stations de l'IRM près de {town.name(lang)} le {dd}", f"Kaart van de KMI-stations bij {town.name(lang)} op {dd}",
              f"Map of the RMI stations near {town.name(lang)} on {dd}")
    return f"""<article class="sr-panel" id="storm" tabindex="-1" aria-labelledby="storm-title">
<header class="sr-ph"><p class="sr-pk">{t("Tempête près de", "Storm bij", "Storm near")} {name}</p>
<h2 id="storm-title">{escape(f.date_long(d.day)[:1].upper() + f.date_long(d.day)[1:])}</h2><div class="sr-pills">{pills}</div></header>
{strip}<div class="sr-pb">{figures}{cta(lang, price, d.day, town.name(lang), sticky=True)}
{storm_map(shown, label, lang, town)}
<h3 class="sr-pt">{t("Stations près de", "Stations bij", "Stations near")} {name}</h3>
{station_list(shown, lang, town)}
<p class="sr-also">{t("Ce jour-là dans toute la Belgique :", "Die dag in heel België:", "That day across Belgium:")} <a href="{day_path(d.day, lang)}">{t("les rafales station par station", "de windstoten per station", "the gusts station by station")}</a></p></div>
<footer class="sr-pf"><nav class="sr-pager" aria-label="{t("Autres tempêtes près de", "Andere stormen bij", "Other storms near")} {name}">{newer}{older}</nav></footer></article>"""


def summary(x: TownDay, lang: str) -> str:
    """'Melle 112 km/h · Eunice', or when the nearest station stayed below: 'Melle 94 km/h · Semmerzake 104 km/h'."""
    out = f'{x.nearest["name"]} {kmh(x.nearest["kmh"], lang)}'
    if not x.rule_met and x.top and x.top is not x.nearest:
        out += f' · {x.top["name"]} {kmh(x.top["kmh"], lang)}'
    return out + (f" · {x.day.name}" if x.day.name else "")


def days_list(town: Town, tds: list[TownDay], sel: TownDay, lang: str) -> str:
    t, f = tx(lang), Fmt(lang)
    latest = tds[0].day.day
    groups = ""
    for year in sorted({x.day.day.year for x in tds}, reverse=True):
        items = ""
        for x in (x for x in tds if x.day.day.year == year):
            cur = ' aria-current="true"' if x is sel else ""
            items += (f'<li><a href="{day_href(town, x.day.day, latest, lang)}#storm" data-day{cur}>'
                      f'<span class="sr-ld">{escape(f.date(x.day.day))}</span>'
                      f'<span class="sr-ls">{escape(summary(x, lang))}</span>{rule_pill(x, lang)}</a></li>')
        k = sum(1 for x in tds if x.day.day.year == year)
        groups += f'<h3>{year} <span>{k} {t("jour" if k == 1 else "jours", "dag" if k == 1 else "dagen", "day" if k == 1 else "days")}</span></h3><ul>{items}</ul>'
    return (f'<nav class="sr-dlist" id="storm-days" aria-label="{t("Jours de tempête près de", "Stormdagen bij", "Storm days near")} {escape(town.name(lang))}">'
            f'<h2>{t("Jours de tempête", "Stormdagen", "Storm days")} <span>{len(tds)}</span><button class="sr-fclose" type="button" data-sheet-close '
            f'aria-label="{t("Fermer", "Sluiten", "Close")}" hidden>×</button></h2><div class="sr-dscroll">{groups}</div></nav>')


def town_page(town: Town, days: list[Day], price: str, lang: str, selected: str | None = None, loading: bool = False,
              now: str = "") -> tuple[str, str, str, bool]:
    """(title, description, body, has storm days). loading: the history is still being read, so say so."""
    t, f = tx(lang), Fmt(lang)
    if loading:
        h1 = t(f"{town.name(lang)} : historique des tempêtes", f"{town.name(lang)}: stormgeschiedenis",
               f"{town.name(lang)}: storm history")
        return h1, "", loading_body(h1, [*trail_home(lang), (town.name(lang), None)], price, lang, town.name(lang)), False
    tds = town_days(town, days)
    name = escape(town.name(lang))
    first = min((d.day for d in days), default=MIN_DATE).year
    trail = [*trail_home(lang), (town.name(lang), None)]
    others = "".join(f'<li><a href="{town_path(o, lang)}">{escape(o.name(lang))}</a></li>'
                     for o in sorted(TOWNS, key=lambda o: (o.lat - town.lat) ** 2 + (o.lon - town.lon) ** 2)[1:9])
    near_block = f'<section class="sr-block"><h2>{t("Communes proches", "Gemeenten in de buurt", "Nearby towns")}</h2><ul class="sr-chips">{others}</ul></section>'
    h1 = t(f"{name} : historique des tempêtes", f"{name}: stormgeschiedenis", f"{name}: storm history")
    if not tds:
        body = (f'<div class="page sr-wrap">{crumbs(trail, lang)}<header class="sr-intro"><p class="eyebrow">{t("Tempêtes", "Stormen", "Storms")}</p>'
                f'<h1>{h1}</h1><p class="lede">{t(f"Aucune station de l&#39;IRM proche de {name} n&#39;a mesuré {THRESHOLD_KMH} km/h depuis {first}.", f"Geen KMI-station bij {name} mat {THRESHOLD_KMH} km/u sinds {first}.", f"No RMI station near {name} has measured {THRESHOLD_KMH} km/h since {first}.")}</p></header>'
                f'{now or cta(lang, price, where_=town.name(lang))}{near_block}{sources(lang)}</div>')
        return h1, "", body, False
    sel = next((x for x in tds if x.day.day.isoformat() == selected), tds[0])
    rule_days = [x for x in tds if x.rule_met]
    big = max(tds, key=lambda x: x.top["kmh"] if x.top else x.nearest["kmh"])
    big_g = big.top or big.nearest
    usual = max({x.nearest["name"] for x in tds}, key=lambda n: sum(1 for x in tds if x.nearest["name"] == n))
    lede = t(f"Chaque jour depuis {first} où la station de l'IRM la plus proche de {name}, ou une station à moins de "
             f"{NEAR_KM} km, a mesuré une rafale d'au moins {THRESHOLD_KMH} km/h. La station la plus proche est le plus "
             f"souvent {escape(usual)} : c'est elle que regarde l'arrêté royal pour la garantie tempête.",
             f"Elke dag sinds {first} waarop het KMI-station het dichtst bij {name}, of een station binnen {NEAR_KM} km, "
             f"een windstoot van minstens {THRESHOLD_KMH} km/u mat. Het dichtstbijzijnde station is meestal "
             f"{escape(usual)}: naar dat station kijkt het koninklijk besluit voor de stormdekking.",
             f"Every day since {first} on which the RMI station nearest {name}, or a station within {NEAR_KM} km, "
             f"measured a gust of at least {THRESHOLD_KMH} km/h. The nearest station is usually {escape(usual)}: it is "
             f"the one the Royal Decree looks at for storm cover.")
    record = tiles([
        (t("Jours de tempête", "Stormdagen", "Storm days"), str(len(tds)), t(f"{THRESHOLD_KMH} km/h à moins de {NEAR_KM} km", f"{THRESHOLD_KMH} km/u binnen {NEAR_KM} km", f"{THRESHOLD_KMH} km/h within {NEAR_KM} km")),
        (t("À la station la plus proche", "Aan het dichtstbijzijnde station", "At the nearest station"), str(len(rule_days)),
         t("le test de l'arrêté royal", "de toets van het koninklijk besluit", "the Royal Decree's test")),
        (t("Plus forte rafale", "Hoogste windstoot", "Highest gust"), kmh(big_g["kmh"], lang), f"{big_g['name']}, {f.date(big.day.day)}"),
        (t("Dernière tempête", "Laatste storm", "Latest storm"), f.date(tds[0].day.day), kmh(tds[0].nearest["kmh"], lang))])
    body = f"""<div class="page sr-wrap">{crumbs(trail, lang)}
<header class="sr-intro"><p class="eyebrow">{t("Tempêtes", "Stormen", "Storms")}</p><h1>{h1}</h1><p class="lede">{lede}</p></header>
{now}<section class="sr-record" aria-label="{name}"><p class="sr-rk">{name} {t("depuis", "sinds", "since")} {first}</p>{record}</section>
<div class="sr-work">{storm_panel(town, tds, sel, price, lang)}
{days_list(town, tds, sel, lang)}</div>
{near_block}{sources(lang)}</div>
<script defer src="{asset("storm-city.js")}"></script>"""
    n = len(tds)
    title = t(f"{town.name(lang)} : historique des tempêtes, {n} jour{'s' if n > 1 else ''} depuis {first}",
              f"{town.name(lang)}: stormgeschiedenis, {n} dag{'en' if n > 1 else ''} sinds {first}",
              f"{town.name(lang)}: storm history, {n} day{'s' if n > 1 else ''} since {first}")
    description = t(f"Rafales mesurées par l'IRM près de {town.name(lang)} : {n} jours de tempête depuis {first}, dont "
                    f"{len(rule_days)} à {THRESHOLD_KMH} km/h ou plus à la station la plus proche. Dernière tempête le {f.date(tds[0].day.day)}.",
                    f"Windstoten gemeten door het KMI bij {town.name(lang)}: {n} stormdagen sinds {first}, waarvan "
                    f"{len(rule_days)} met {THRESHOLD_KMH} km/u of meer aan het dichtstbijzijnde station. Laatste storm op {f.date(tds[0].day.day)}.",
                    f"Gusts measured by the RMI near {town.name(lang)}: {n} storm days since {first}, {len(rule_days)} of "
                    f"them at {THRESHOLD_KMH} km/h or more at the nearest station. Latest storm on {f.date(tds[0].day.day)}.")
    return title, description, body, True
