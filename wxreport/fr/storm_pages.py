"""French storm pages (/fr/tempetes), on the layout of the US Storm Reports (wxreport/storm_pages.py): a strict tree
index → département → town, one filterable table, and a town page with its record and a workspace (storm days, the
picked day as a card with a map). Built from wxreport.fr.storms; wording never says official or certified.

Also the national day pages (/fr/tempetes/<date>, named storms such as /fr/tempetes/ciaran), linked from the index's
"great storms" list and from each town's storm card.
"""
import json
from dataclasses import dataclass, replace
from datetime import date, datetime, timedelta
from html import escape
from urllib.parse import urlencode

from ..site import asset
from ..storm_pages import FILTER_ICON, PAGE_SIZE, tiles
from . import PREFIX
from .departements import DEPARTEMENTS
from .storms import CITY_MIN_DAYS, SECTION, STRONG_KMH, Commune, compass, indexable
from .vigilance import FIRST_DAY as VIGILANCE_FROM
from .wind import EXPOSED, HISTORY_FROM, LOWLAND_MAX_ALT, STORM_KMH, day_fr, day_path, hm, lowland, named_for

MOIS_COURT = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]
JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
COLOUR = {3: "orange", 4: "rouge"}
GUIDES = [("Tempête : la règle des 100 km/h", f"{PREFIX}/guides/tempete-100-km-h-assurance"),
          ("Assurance : contester un refus", f"{PREFIX}/guides/refus-assurance-tempete"),
          ("Grêle : prouver le sinistre", f"{PREFIX}/guides/grele-assurance-preuve"),
          ("Vigilance orange ou rouge et assurance", f"{PREFIX}/guides/vigilance-orange-rouge-assurance")]
SOURCES_NOTE = ('<p class="fine sr-src">Sources : Météo-France, données climatologiques horaires et quotidiennes et '
                'archive des vigilances (Licence Ouverte). Weather Evidence est indépendant et n\'est pas affilié à '
                'Météo-France. Une station mesure le vent à l\'endroit où elle se trouve : ces pages ne disent pas ce '
                'qui s\'est passé à une adresse précise. Valeurs récentes éventuellement non encore validées par '
                'Météo-France.</p>')


# -- words -----------------------------------------------------------------------------------------------------------
def short(d: date) -> str:
    return f"{'1er' if d.day == 1 else d.day} {MOIS_COURT[d.month - 1]} {d.year}"


def long(d: date) -> str:
    return f"{JOURS[d.weekday()]} {day_fr(d)}"


def kmh(v: float | None) -> str:
    return f"{v:.0f} km/h" if v is not None else "—"


def plural(n: int, word: str, many: str = "") -> str:
    return f"{n} {word if n == 1 else many or word + 's'}"


def join(names: list[str]) -> str:
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " et " + names[-1] if names else ""


def vig_tag(d: dict) -> str:
    c = d.get("vigilance")
    if not c or c < 3:
        return ""
    what = join([x for x, v in (("vent", d["vig_wind"]), ("orages", d["vig_orage"])) if v == c])
    return f'<span class="sr-tag vig-{c}" title="Vigilance {COLOUR[c]} {what}">Vigilance {COLOUR[c]}</span>'


def summary(d: dict) -> str:
    """A storm day in a few words: '132 km/h · grêle'."""
    bits = []
    if d["n_storm"]:
        bits.append(kmh(d["gust"]))
    if d["hail"]:
        bits.append("grêle")
    if d["orage"] and not d["hail"]:
        bits.append("orage")
    return " · ".join(bits) or kmh(d["gust"])


def crumbs(trail: list[tuple[str, str | None]]) -> str:
    parts = [f'<a href="{p}">{escape(n)}</a>' if p else f'<span aria-current="page">{escape(n)}</span>'
             for n, p in trail]
    return f'<nav class="crumbs" aria-label="Fil d\'Ariane">{" / ".join(parts)}</nav>'


def order_href(day: date, kind: str = "tempete") -> str:
    return f"{PREFIX}/commande?{urlencode({'loss_date': day.isoformat(), 'type': kind})}"


def cta(price: str, day: date | None = None, where: str = "") -> str:
    if day:
        head = "Votre logement était-il dans cette tempête ?"
        text = (f"Les mesures pour une adresse le {day_fr(day)} : rafales aux stations proches, pluie à l'adresse, "
                f"orage et grêle observés, vigilances, avec distance et direction. PDF, {price}.")
        href = order_href(day)
    else:
        head = f"Vérifier une adresse{' à ' + where if where else ''} à une date"
        text = ("Rafales aux stations proches, pluie à l'adresse, orage et grêle observés et vigilances Météo-France "
                f"pour une adresse et une date de sinistre, avec distance et direction. PDF, {price}.")
        href = f"{PREFIX}/commande"
    return (f'<aside class="cta-box"><div><b>{escape(head)}</b><span>{escape(text)}</span></div>'
            f'<a class="btn btn-amber" href="{href}">Obtenir mon relevé</a></aside>')


def claim_guides() -> str:
    chips = "".join(f'<li><a href="{p}">{escape(t)}</a></li>' for t, p in GUIDES)
    return f'<section class="sr-block"><h2>Utiliser ces mesures pour un sinistre</h2><ul class="sr-chips">{chips}</ul></section>'


# -- map -------------------------------------------------------------------------------------------------------------
def storm_map(stations: list[dict], label: str, town: Commune | None = None) -> str:
    """Stations on the map (storms.js): gusts of STORM_KMH+ as wind dots, hail as diamonds, the rest in grey."""
    points = []
    for s in stations:
        kind = "hail" if s.get("grele") else "wind" if (s.get("gust") or 0) >= STORM_KMH and s.get("low", True) \
            else "station"
        bits = [s["name"].title(), kmh(s.get("gust")) if s.get("gust") is not None else ""]
        if s.get("grele"):
            bits.append("grêle observée")
        elif s.get("orag"):
            bits.append("orage observé")
        points.append([s["lat"], s["lon"], kind, " · ".join(b for b in bits if b)])
    data: dict = {"points": points, "paths": []}
    ring = ""
    if town:
        data |= {"center": [town.lat, town.lon, town.name], "ring_mi": town.radius_km / 1.609344}
        ring = f'<span><i class="lg lg-ring"></i>{town.radius_km:.0f} km autour de la mairie</span>'
    kinds = {p[2] for p in points}
    legend = "".join(item for kind, item in (
        ("wind", f'<span><i class="lg lg-wind"></i>Rafale ≥ {STORM_KMH} km/h</span>'),
        ("hail", '<span><i class="lg lg-report"></i>Grêle observée</span>'),
        ("station", '<span><i class="lg lg-grey"></i>Autre station</span>')) if kind in kinds)
    attr = escape(json.dumps(data, separators=(",", ":")), quote=True)
    return (f'<figure class="sr-map"><div id="storm-map" data-storm="{attr}" role="img" aria-label="{escape(label)}">'
            f'</div><figcaption class="sr-mleg">{legend}{ring}</figcaption></figure>')


def station_list(stations: list[dict], town: Commune | None, day: date) -> str:
    """Every station of the day, strongest gust first, with its distance and direction from the town hall."""
    rows = ""
    for s in stations:
        kind = "hail" if s["grele"] else "wind" if (s["gust"] or 0) >= STORM_KMH and s["low"] else "grey"
        seen = [x for x, f in (("grêle observée", s["grele"]), ("orage observé", s["orag"])) if f]
        head = kmh(s["gust"]) if s["gust"] is not None else "Pas de mesure du vent"
        if s["gust"] is not None and s.get("hrs") and s["hrs"] < 24 and s["gust"] >= STORM_KMH:
            head = f"au moins {head}"
        where = (f"{s['km']:.1f} km {compass(s['bearing'])} du centre de {town.name}".replace(".", ",") if town
                 else DEPARTEMENTS.get(s["dep"], ("",))[0])
        meta = [f"{s['alt']:.0f} m d'altitude" if s["alt"] is not None else "",
                EXPOSED.get(s.get("num"), "station de montagne") if not s["low"] else ""]
        extra = f'<p class="sr-remark">{escape(" · ".join(seen)).capitalize()}</p>' if seen else ""
        when = hm(s["at"]) if s.get("at") and s["gust"] is not None else ""
        rows += (f'<li class="k-{kind}"><span class="sr-t">{escape(when)}</span><div><b>{escape(head)}</b>'
                 f'<span class="sr-pl">{escape(s["name"].title())} · {escape(where)}</span>'
                 f'<span class="sr-ml">{escape(" · ".join(m for m in meta if m))}</span>{extra}</div></li>')
    return f'<ul class="sr-list">{rows}</ul>'


# -- storm table: the index and the département pages --------------------------------------------------------------
PERIODS = {"30d": "30 derniers jours", "12m": "12 derniers mois", "year": "Cette année", "all": f"Depuis {HISTORY_FROM.year}"}
KINDS = {"all": "Toutes", "vent": f"Rafales {STORM_KMH} km/h+", "grele": "Grêle", "vigilance": "Vigilance orange ou rouge"}
SORTS = {"date": "Date", "gust": "Plus forte rafale"}
DEFAULTS = {"q": "", "state": "", "period": "12m", "kind": "all", "sort": "date"}


@dataclass(frozen=True)
class TableQuery:
    q: str = ""
    period: str = "12m"
    kind: str = "all"
    sort: str = "date"
    page: int = 1

    @classmethod
    def parse(cls, params) -> "TableQuery":
        def pick(key, allowed, default):
            v = (params.get(key) or "").strip().lower()
            return v if v in allowed else default
        try:
            page = max(1, min(int(params.get("page") or 1), 10_000))
        except ValueError:
            page = 1
        return cls(" ".join((params.get("q") or "").split())[:60], pick("period", PERIODS, "12m"),
                   pick("kind", KINDS, "all"), pick("sort", SORTS, "date"), page)

    @property
    def filtered(self) -> bool:
        return self != TableQuery(page=self.page) or self.page > 1

    def url(self, path: str, **change) -> str:
        q = replace(self, **change)
        params = {k: v for k, v in (("q", q.q), ("period", q.period), ("kind", q.kind), ("sort", q.sort),
                                    ("page", q.page)) if v != getattr(TableQuery(), k)}
        return path + ("?" + urlencode(params) if params else "")


def _fold(s: str) -> str:
    import unicodedata
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower().replace("-", " ")


def table_rows(towns: list[tuple[Commune, list[dict]]], tq: TableQuery, today: date) -> list[tuple[Commune, dict]]:
    start = {"30d": today - timedelta(days=29), "12m": today - timedelta(days=364), "year": date(today.year, 1, 1),
             "all": HISTORY_FROM}[tq.period]
    match = {"all": lambda d: True, "vent": lambda d: d["n_storm"] > 0, "grele": lambda d: bool(d["hail"]),
             "vigilance": lambda d: d["major"]}[tq.kind]
    q = _fold(tq.q.replace(",", " ")).replace("(", " ").replace(")", " ").split()
    rows = [(c, d) for c, days in towns if all(w in _fold(c.name).split() or w in _fold(c.dep_name).split() or w == c.dep
                                              for w in q)
            for d in days if d["day"] >= start and match(d)]
    key = {"date": lambda r: (r[1]["day"], r[0].population), "gust": lambda r: (r[1]["gust"] or 0, r[1]["day"])}[tq.sort]
    return sorted(rows, key=key, reverse=True)


def _select(name: str, options: dict, value: str, label: str, cls: str = "") -> str:
    opts = "".join(f'<option value="{k}"{" selected" if k == value else ""}>{escape(v)}</option>'
                   for k, v in options.items())
    return f'<label class="sr-f {cls}"><span>{label}</span><select name="{name}">{opts}</select></label>'


def day_href(town: Commune, day: date, latest: date) -> str:
    return town.path if day == latest else f"{town.path}?jour={day.isoformat()}"


def _cell_gust(d: dict) -> str:
    if d["gust"] is None:
        return '<span class="sr-none">—</span>'
    sub = f'<small>{plural(d["n_storm"], "station")} à {STORM_KMH}+</small>' if d["n_storm"] else ""
    return f'<b>{kmh(d["gust"])}</b>{sub}'


def day_row(town: Commune, d: dict, href: str) -> str:
    hail = '<b>Observée</b>' if d["hail"] else '<span class="sr-none">—</span>'
    return (f'<tr><td class="sr-cd" data-label="Date">{short(d["day"])}</td>'
            f'<td class="sr-cc" data-label="Commune"><a class="sr-rl" href="{href}">{escape(town.name)}</a>'
            f'<span class="sr-st">{town.dep}</span>{vig_tag(d)}</td>'
            f'<td class="sr-cn" data-label="Plus forte rafale">{_cell_gust(d)}</td>'
            f'<td class="sr-cn" data-label="Grêle">{hail}</td></tr>')


def storm_table(path: str, tq: TableQuery, rows: list[tuple[Commune, dict]], towns: list[Commune],
                latest: dict[str, date], deps: list[tuple[str, str, int]], dep_slug: str = "") -> str:
    dep_opts = {"": "Tous les départements"} | {s: f"{name} ({n})" for s, name, n in deps}
    names = "".join(f'<option value="{escape(c.label, quote=True)}">' for c in sorted(towns, key=lambda c: c.name))
    active = sum([bool(dep_slug), tq.period != "12m", tq.kind != "all"])
    count = f'<span class="sr-fcount">{active}</span>' if active else ""
    form = (f'<form class="sr-filters" method="get" action="{SECTION}" data-autosubmit '
            f'data-defaults="{escape(json.dumps(DEFAULTS), quote=True)}">'
            f'<label class="sr-f sr-fq"><span>Commune</span><input type="search" name="q" list="sr-cities" '
            f'value="{escape(tq.q, quote=True)}" placeholder="Chercher une commune" autocomplete="off">'
            f'<datalist id="sr-cities">{names}</datalist></label>'
            f'<button class="sr-fbtn" type="button" aria-expanded="false" aria-controls="sr-fsheet" hidden>'
            f'{FILTER_ICON}<span class="sr-vh">Filtres</span>{count}</button>'
            f'<div class="sr-fsheet" id="sr-fsheet" role="group" aria-label="Filtres">'
            f'<div class="sr-fsh"><b>Filtres</b><button class="sr-fclose" type="button" aria-label="Fermer">×</button></div>'
            f'{_select("state", dep_opts, dep_slug, "Département")}{_select("period", PERIODS, tq.period, "Période")}'
            f'{_select("kind", KINDS, tq.kind, "Tempête")}{_select("sort", SORTS, tq.sort, "Trier par", "sr-fsort")}'
            f'<div class="sr-factions"><a class="btn btn-ghost" href="{SECTION}">Effacer</a>'
            f'<button class="btn btn-navy" type="submit">Appliquer</button></div></div></form>'
            f'<script defer src="{asset("storm-filters.js")}"></script>')
    pages = max(1, -(-len(rows) // PAGE_SIZE))
    page = min(tq.page, pages)
    shown = rows[(page - 1) * PAGE_SIZE:page * PAGE_SIZE]

    def th(key: str, cls: str = "") -> str:
        on = tq.sort == key
        attrs = ' aria-sort="descending"' if on else ""
        return (f'<th class="{cls}"{attrs}><a href="{escape(tq.url(path, sort=key, page=1), quote=True)}"'
                f'{" class=on" if on else ""}>{SORTS[key]}{" ↓" if on else ""}</a></th>')
    body = "".join(day_row(c, d, day_href(c, d["day"], latest[c.insee])) for c, d in shown)
    if shown:
        table = (f'<div class="sr-tw"><table class="sr-table"><thead><tr>{th("date")}<th>Commune</th>'
                 f'{th("gust", "sr-cn")}<th class="sr-cn">Grêle</th></tr></thead><tbody>{body}</tbody></table></div>')
    else:
        widen = "" if tq.period == "all" else (f' <a href="{escape(tq.url(path, period="all", page=1), quote=True)}">'
                                               f'Afficher depuis {HISTORY_FROM.year}</a>.')
        table = f'<p class="sr-empty">Aucun jour de tempête pour ces filtres.{widen}</p>'
    nav = ""
    if pages > 1:
        prev = (f'<a href="{escape(tq.url(path, page=page - 1), quote=True)}">← Plus récents</a>' if page > 1
                else "<span></span>")
        nxt = (f'<a href="{escape(tq.url(path, page=page + 1), quote=True)}">Plus anciens →</a>' if page < pages
               else "<span></span>")
        nav = f'<nav class="sr-pager" aria-label="Pages">{prev}<span>Page {page} sur {pages}</span>{nxt}</nav>'
    reset = f' · <a href="{path}">Effacer les filtres</a>' if tq.filtered else ""
    n = plural(len(rows), "jour de tempête", "jours de tempête")
    return form + f'<p class="sr-count" role="status">{n} · {PERIODS[tq.period]}{reset}</p>' + table + nav


def great_storms(days: list[dict], limit: int = 8) -> str:
    """The national storm days with the most stations at STORM_KMH+, as links to their day pages."""
    items = ""
    for d in days[:limit]:
        n = named_for(d["day"])
        name = f"Tempête {n[1]}" if n else "Coup de vent"
        items += (f'<li><a href="{day_path(d["day"])}"><b>{escape(name)} du {day_fr(date.fromisoformat(d["day"]))}</b>'
                  f'<span>{d["n"]} stations à {STORM_KMH} km/h ou plus · jusqu\'à {d["top"] * 3.6:.0f} km/h</span>'
                  f'</a></li>')
    if not items:
        return ""
    return (f'<section class="sr-block"><h2>Les plus fortes tempêtes en France depuis {HISTORY_FROM.year}</h2>'
            f'<ul class="glist">{items}</ul></section>')


def storm_index(path: str, heading: str, lede: str, trail: list, table: str, price: str, where: str = "",
                extra: str = "") -> str:
    return f"""<div class="sr-wrap sr-wide">{crumbs(trail)}
<header class="sr-intro"><p class="eyebrow">Tempêtes</p><h1>{escape(heading)}</h1><p class="lede">{lede}</p></header>
<section class="sr-block sr-tbl">{table}</section>
{cta(price, where=where)}{extra}{claim_guides()}{SOURCES_NOTE}</div>"""


# -- town page -------------------------------------------------------------------------------------------------------
def chip_bit(d: dict) -> str:
    if d["n_storm"]:
        return kmh(d["gust"])
    return "Grêle" if d["hail"] else kmh(d["gust"])


def day_strip(town: Commune, days: list[dict], selected: dict) -> str:
    latest = days[0]
    chips = "".join(
        f'<a class="sr-chip{" major" if d["major"] else ""}" href="{day_href(town, d["day"], latest["day"])}#storm" '
        f'data-day{" aria-current=true" if d is selected else ""}><b>{d["day"].day} {MOIS_COURT[d["day"].month - 1]}'
        f'{"" if d["day"].year == latest["day"].year else " " + str(d["day"].year)}</b>'
        f'<span>{escape(chip_bit(d))}</span></a>' for d in days)
    return (f'<nav class="sr-strip" aria-label="Jours de tempête près de {escape(town.name)}"><div class="sr-chips-x">'
            f'{chips}</div><a class="sr-all" href="#storm-days" data-sheet>Les {len(days)} jours</a></nav>')


def _vig_tile(d: dict) -> tuple[str, str, str]:
    if d["vigilance"] is None:
        return ("Vigilance", "—", f"archive dès {short(VIGILANCE_FROM)}" if d["day"] < VIGILANCE_FROM else "non lue")
    if d["vigilance"] < 3:
        return ("Vigilance", "—", "ni orange ni rouge")
    what = join([x for x, v in (("vent violent", d["vig_wind"]), ("orages", d["vig_orage"])) if v == d["vigilance"]])
    return ("Vigilance", COLOUR[d["vigilance"]].capitalize(), what)


def storm_panel(town: Commune, days: list[dict], selected: dict, national: set[str], price: str) -> str:
    i = next(n for n, d in enumerate(days) if d is selected)
    d, latest = selected, days[0]
    href = lambda x: day_href(town, x["day"], latest["day"])  # noqa: E731
    named = named_for(d["day"].isoformat())
    pills = (('<span class="sr-pill">Dernière</span>' if d is latest else
              f'<a class="sr-tolatest" href="{town.path}#storm" data-day>Dernière tempête →</a>') +
             (f'<span class="sr-pill">Tempête {escape(named[1])}</span>' if named else "") + vig_tag(d))
    top = next((s for s in d["stations"] if s["low"] and s["gust"] is not None), None)
    n_low = sum(1 for s in d["stations"] if s["low"] and s["gust"] is not None)
    figures = tiles([
        ("Plus forte rafale", kmh(d["gust"]), top["name"].title() if top else "aucune mesure"),
        (f"Stations ≥ {STORM_KMH} km/h", str(d["n_storm"]), f"sur {n_low} à moins de {town.radius_km:.0f} km"),
        ("Grêle", "Observée" if d["hail"] else "—",
         d["hail"][0]["name"].title() if d["hail"] else ("orage observé" if d["orage"] else "non observée")),
        _vig_tile(d)])
    newer = (f'<a href="{href(days[i - 1])}#storm" data-day>← Tempête plus récente</a>' if i > 0 else "<span></span>")
    older = (f'<a href="{href(days[i + 1])}#storm" data-day>Tempête plus ancienne →</a>' if i + 1 < len(days)
             else "<span></span>")
    france = (f'<p class="sr-also">Ce jour-là dans toute la France : <a href="{day_path(d["day"].isoformat())}">les '
              f'rafales station par station</a></p>' if d["day"].isoformat() in national else "")
    kind = "grele" if d["hail"] and not d["n_storm"] else "tempete"
    return f"""<article class="sr-panel" id="storm" tabindex="-1" aria-labelledby="storm-title">
<header class="sr-ph"><p class="sr-pk">Tempête près de {escape(town.name)}</p>
<h2 id="storm-title">{long(d["day"]).capitalize()}</h2><div class="sr-pills">{pills}</div></header>
{day_strip(town, days, d)}<div class="sr-pb">{figures}
{storm_map(d["stations"], f"Carte des stations Météo-France près de {town.name} le {day_fr(d['day'])}", town)}
<h3 class="sr-pt">{plural(len(d["stations"]), "station")} à moins de {town.radius_km:.0f} km</h3>
{station_list(d["stations"], town, d["day"])}{france}</div>
<footer class="sr-pf"><div class="sr-porder"><b>Votre logement était-il dans cette tempête ?</b><span>Les mesures pour
une adresse le {day_fr(d["day"])} : rafales aux stations proches, pluie à l'adresse, orage et grêle observés,
vigilances. PDF, {price}.</span></div>
<a class="btn btn-amber" href="{order_href(d["day"], kind)}">Obtenir mon relevé</a>
<nav class="sr-pager" aria-label="Autres tempêtes près de {escape(town.name)}">{newer}{older}</nav></footer></article>"""


def storm_days_list(town: Commune, days: list[dict], selected: dict) -> str:
    latest = days[0]
    groups = ""
    for year in sorted({d["day"].year for d in days}, reverse=True):
        items = ""
        for d in (d for d in days if d["day"].year == year):
            cur = ' aria-current="true"' if d is selected else ""
            items += (f'<li><a href="{day_href(town, d["day"], latest["day"])}#storm" data-day{cur}>'
                      f'<span class="sr-ld">{JOURS[d["day"].weekday()][:3]}. {d["day"].day} '
                      f'{MOIS_COURT[d["day"].month - 1]}</span>'
                      f'<span class="sr-ls">{escape(summary(d))}</span>{vig_tag(d)}</a></li>')
        n = sum(1 for d in days if d["day"].year == year)
        groups += f'<h3>{year} <span>{plural(n, "jour")}</span></h3><ul>{items}</ul>'
    return (f'<nav class="sr-dlist" id="storm-days" aria-label="Jours de tempête près de {escape(town.name)}">'
            f'<h2>Jours de tempête <span>{len(days)}</span><button class="sr-fclose" type="button" data-sheet-close '
            f'aria-label="Fermer" hidden>×</button></h2><div class="sr-dscroll">{groups}</div></nav>')


def town_page(town: Commune, days: list[dict], selected: dict, nearby: list[Commune], national: set[str],
              price: str) -> str:
    big = max((d for d in days if d["gust"] is not None), key=lambda d: (d["gust"], d["day"]), default=None)
    hail_days = sum(1 for d in days if d["hail"])
    vig_days = sum(1 for d in days if d["major"])
    first_year = days[-1]["day"].year
    lede = (f"Chaque jour où une station Météo-France à moins de {town.radius_km:.0f} km de la mairie de "
            f"{escape(town.name)} a mesuré une rafale d'au moins {STORM_KMH} km/h ou observé de la grêle, depuis "
            f"{first_year}, avec les stations sur une carte.")
    if big:
        named = named_for(big["day"].isoformat())
        lede += (f" La plus forte rafale : {kmh(big['gust'])} le {day_fr(big['day'])}"
                 f"{' (tempête ' + escape(named[1]) + ')' if named else ''}.")
    record = tiles([
        ("Jours de tempête", str(len(days)), f"rafale {STORM_KMH} km/h+ ou grêle"),
        ("Plus forte rafale", kmh(big["gust"]) if big else "—", short(big["day"]) if big else "aucune"),
        ("Jours de grêle", str(hail_days), "observée à une station"),
        ("Vigilance orange ou rouge", str(vig_days), f"vent ou orages, depuis {VIGILANCE_FROM.year}")])
    near_block = ""
    if nearby:
        chips = "".join(f'<li><a href="{c.path}">{escape(c.label)}</a></li>' for c in nearby)
        near_block = (f'<section class="sr-block"><h2>Communes proches</h2><ul class="sr-chips">{chips}</ul>'
                      f'</section>')
    return f"""<div class="sr-wrap sr-wide">{crumbs([("Accueil", PREFIX), ("Tempêtes", SECTION),
                                        (town.dep_name, f"{SECTION}/{town.dep_slug}"), (town.name, None)])}
<header class="sr-intro"><p class="eyebrow">Tempêtes · {escape(town.dep_name)}</p>
<h1>{escape(town.name)} : historique des tempêtes et de la grêle</h1><p class="lede">{lede}</p></header>
<section class="sr-record" aria-label="{escape(town.name)} depuis {first_year}"><p class="sr-rk">{escape(town.name)}
depuis {first_year}<span> · à moins de {town.radius_km:.0f} km de la mairie</span></p>{record}</section>
<div class="sr-work">{storm_panel(town, days, selected, national, price)}
{storm_days_list(town, days, selected)}</div>
{near_block}{claim_guides()}{SOURCES_NOTE}</div>
<script defer src="{asset("storm-city.js")}"></script>"""


def town_title(town: Commune, days: list[dict]) -> str:
    return (f"{town.name} ({town.dep}) : historique des tempêtes et de la grêle, "
            f"{plural(len(days), 'jour')} depuis {days[-1]['day'].year}")


def town_description(town: Commune, days: list[dict]) -> str:
    big = max((d["gust"] or 0 for d in days), default=0)
    out = (f"Rafales et grêle mesurées par Météo-France près de {town.name} ({town.dep_name}) : "
           f"{plural(len(days), 'jour')} de tempête depuis {days[-1]['day'].year}")
    out += f", jusqu'à {big:.0f} km/h." if big else "."
    return out + f" Dernière tempête le {day_fr(days[0]['day'])} : {summary(days[0])}."


# -- national day page -----------------------------------------------------------------------------------------------
def day_page(day: str, rows: list[dict], towns: list[tuple[Commune, dict]], price: str) -> tuple[str, str, str, str]:
    """(title, h1, description, body) for one storm day across France. rows: every station's gust that day."""
    d = date.fromisoformat(day)
    n = named_for(day)
    for r in rows:
        r["gust"], r["low"] = r["fxi"] * 3.6, lowland(r.get("num"), r.get("alt"))
        r["grele"] = r["orag"] = 0
        r["km"] = r["bearing"] = 0
    low = [r for r in rows if r["low"] and r["dep"] in DEPARTEMENTS]
    strong = [r for r in low if r["gust"] >= STORM_KMH]
    mountain = [r for r in rows if not r["low"] and r["gust"] >= STORM_KMH and r["dep"] in DEPARTEMENTS]
    deps = sorted({r["dep"] for r in strong}, key=lambda k: -sum(1 for r in strong if r["dep"] == k))
    name = f"Tempête {n[1]}" if n else "Coup de vent"
    h1 = f"{name} du {day_fr(d)} : les rafales mesurées"
    top = strong[0] if strong else None
    lede = (f"Le {day_fr(d)}, {plural(len(strong), 'station')} Météo-France en plaine (sous {LOWLAND_MAX_ALT} m) "
            f"{'a' if len(strong) == 1 else 'ont'} mesuré une rafale d'au moins {STORM_KMH} km/h"
            f"{', la plus forte : ' + kmh(top['gust']) + ' à ' + escape(top['name'].title()) if top else ''}. "
            f"Heures en heure de Paris.")
    figures = tiles([
        ("Plus forte rafale", kmh(top["gust"]) if top else "—", top["name"].title() if top else ""),
        (f"Stations ≥ {STORM_KMH} km/h", str(len(strong)), f"sous {LOWLAND_MAX_ALT} m d'altitude"),
        (f"Rafales ≥ {STRONG_KMH} km/h", str(sum(1 for r in strong if r["gust"] >= STRONG_KMH)), "en plaine"),
        ("Départements", str(len(deps)), "touchés à " + str(STORM_KMH) + " km/h")])
    town_block = ""
    if towns:
        chips = "".join(f'<li><a href="{c.path}?jour={day}">{escape(c.label)} <span>{kmh(x["gust"])}</span></a></li>'
                        for c, x in sorted(towns, key=lambda t: -(t[1]["gust"] or 0)))
        town_block = f'<section class="sr-block"><h2>Communes touchées</h2><ul class="sr-chips">{chips}</ul></section>'
    mountain_block = ""
    if mountain:
        what = (f'{plural(len(mountain), "station de montagne", "stations de montagne")} au-dessus de {LOWLAND_MAX_ALT} m'
                if not any(r.get("num") in EXPOSED for r in mountain) else
                f'{plural(len(mountain), "station non comptée", "stations non comptées")} (montagne au-dessus de '
                f'{LOWLAND_MAX_ALT} m, ou capteur en hauteur comme la tour Eiffel)')
        mountain_block = (f'<details class="sr-more"><summary>{what}</summary>'
                          f'{station_list(mountain[:30], None, d)}</details>')
    body = f"""<div class="sr-wrap sr-wide">{crumbs([("Accueil", PREFIX), ("Tempêtes", SECTION), (day_fr(d), None)])}
<header class="sr-intro"><p class="eyebrow">Tempêtes</p><h1>{escape(h1)}</h1><p class="lede">{lede}</p></header>
<section class="sr-block">{figures}
{storm_map(strong, f"Carte des stations à {STORM_KMH} km/h ou plus le {day_fr(d)}")}</section>
{town_block}<section class="sr-block"><h2>Les plus fortes rafales en plaine</h2>
<div class="sr-group">{station_list(strong[:40], None, d)}</div>{mountain_block}</section>
{cta(price, d)}{claim_guides()}{SOURCES_NOTE}</div>"""
    title = (f"{name} ({day_fr(d)}) : rafales mesurées par station — Weather Evidence" if n else
             f"Tempête du {day_fr(d)} : rafales mesurées par station — Weather Evidence")
    description = (f"{name} du {day_fr(d)} : {len(strong)} stations à {STORM_KMH} km/h ou plus, rafales station par "
                   f"station et communes touchées, d'après Météo-France.")
    return title, h1, description, body


def synced_day(synced: str | None) -> date:
    return datetime.fromisoformat(synced).date() if synced else date.today()


__all__ = ["CITY_MIN_DAYS", "indexable"]
