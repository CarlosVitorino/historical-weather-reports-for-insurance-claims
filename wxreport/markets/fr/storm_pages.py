"""French storm pages (/fr/tempetes), on the layout of the US Storm Reports (wxreport/storm_pages.py): a strict tree
index → département → town, one filterable table, and a town page with its record and a workspace (storm days, the
picked day as a card with a map). Built from wxreport.markets.fr.storms; wording never says official or certified.

Also the national day pages (/fr/tempetes/<date>, named storms such as /fr/tempetes/ciaran), linked from the index's
"great storms" list and from each town's storm card.

Every page also reads in English under /fr/en/storms (same tree, same slugs): each function takes the page's
language, and t(français, English) keeps the two texts side by side.
"""
import json
from dataclasses import dataclass, replace
from datetime import date, datetime, timedelta
from html import escape
from urllib.parse import urlencode

from ...site import asset
from ...storm_ui import FILTER_ICON, PAGE_SIZE, tiles
from . import STORMS, home, link, tr, words
from . import live
from .departements import DEPARTEMENTS
from .meteofrance import compass_fr as compass
from .storms import STRONG_KMH, Commune
from .vigilance import FIRST_DAY as VIGILANCE_FROM
from .wind import EXPOSED, HISTORY_FROM, LOWLAND_MAX_ALT, STORM_KMH, day_fr, day_path, hm, lowland, named_for, storm_window

MOIS_COURT = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]
JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
GUIDES = [("Tempête : la règle des 100 km/h", "The 100 km/h storm rule", "/fr/guides/tempete-100-km-h-assurance"),
          ("Assurance : contester un refus", "Contesting a refused claim", "/fr/guides/refus-assurance-tempete"),
          ("Grêle : prouver le sinistre", "Proving hail damage", "/fr/guides/grele-assurance-preuve"),
          ("Vigilance orange ou rouge et assurance", "Orange or red warnings and insurance",
           "/fr/guides/vigilance-orange-rouge-assurance")]
SOURCES = {
    "fr": ('<p class="fine sr-src">Sources : Météo-France, données climatologiques horaires et quotidiennes et '
           'archive des vigilances (Licence Ouverte). Weather Evidence est indépendant et n\'est pas affilié à '
           'Météo-France. Une station mesure le vent à l\'endroit où elle se trouve : ces pages ne disent pas ce '
           'qui s\'est passé à une adresse précise. Valeurs récentes éventuellement non encore validées par '
           'Météo-France.</p>'),
    "en": ('<p class="fine sr-src">Sources: Météo-France hourly and daily climate data and the archive of weather '
           'warnings (Licence Ouverte). Weather Evidence is independent and not affiliated with Météo-France. A '
           'station measures the wind where it stands: these pages do not say what happened at a particular '
           'address. Recent values may not yet be validated by Météo-France.</p>')}
SOURCES_NOTE = SOURCES["fr"]


# -- words -----------------------------------------------------------------------------------------------------------
def short(d: date, lang: str = "fr") -> str:
    if lang == "en":
        return f"{d.day} {d:%b} {d.year}"
    return f"{'1er' if d.day == 1 else d.day} {MOIS_COURT[d.month - 1]} {d.year}"


def day_txt(d: date, lang: str = "fr") -> str:
    """'2 novembre 2023' or '2 November 2023'."""
    return f"{d.day} {d:%B %Y}" if lang == "en" else day_fr(d)


def long(d: date, lang: str = "fr") -> str:
    return f"{d:%A} {day_txt(d, lang)}" if lang == "en" else f"{JOURS[d.weekday()]} {day_fr(d)}"


def at(iso: str, lang: str = "fr") -> str:
    """Paris time of a gust: '14h05', or '14:05' in English."""
    return hm(iso).replace("h", ":") if lang == "en" else hm(iso)


def direction(deg: float, lang: str = "fr") -> str:
    c = compass(deg)
    return c.replace("O", "W") if lang == "en" else c


def colour(c: int, lang: str = "fr") -> str:
    return words(lang)(f"colour.{c}")


def section(lang: str = "fr") -> str:
    return STORMS["en" if lang == "en" else "fr"]


def town_path(town: Commune, lang: str = "fr") -> str:
    return link(town.path, lang)


def dpath(day: str, lang: str = "fr") -> str:
    return link(day_path(day), lang)


def kmh(v: float | None) -> str:
    return f"{v:.0f} km/h" if v is not None else "—"


def plural(n: int, word: str, many: str = "") -> str:
    return f"{n} {word if n == 1 else many or word + 's'}"


def join(names: list[str], lang: str = "fr") -> str:
    word = " and " if lang == "en" else " et "
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + word + names[-1] if names else ""


def vig_tag(d: dict, lang: str = "fr") -> str:
    c = d.get("vigilance")
    if not c or c < 3:
        return ""
    t = tr(lang)
    what = join([x for x, v in ((t("vent", "wind"), d["vig_wind"]), (t("orages", "thunderstorms"), d["vig_orage"]))
                 if v == c], lang)
    label = t(f"Vigilance {colour(c)}", f"{colour(c, 'en').capitalize()} warning")
    title = t(f"Vigilance {colour(c)} {what}", f"{colour(c, 'en').capitalize()} warning: {what}")
    return f'<span class="sr-tag vig-{c}" title="{title}">{label}</span>'


def summary(d: dict, lang: str = "fr") -> str:
    """A storm day in a few words: '132 km/h · grêle'."""
    t = tr(lang)
    bits = []
    if d["n_storm"]:
        bits.append(kmh(d["gust"]))
    if d["hail"]:
        bits.append(t("grêle", "hail"))
    if d["orage"] and not d["hail"]:
        bits.append(t("orage", "thunderstorm"))
    return " · ".join(bits) or kmh(d["gust"])


def crumbs(trail: list[tuple[str, str | None]], lang: str = "fr") -> str:
    parts = [f'<a href="{p}">{escape(n)}</a>' if p else f'<span aria-current="page">{escape(n)}</span>'
             for n, p in trail]
    label = "Breadcrumb" if lang == "en" else "Fil d\'Ariane"
    return f'<nav class="crumbs" aria-label="{label}">{" / ".join(parts)}</nav>'


def trail_home(lang: str = "fr") -> list[tuple[str, str]]:
    """The first two steps of every storm page's breadcrumb: home, then the storm index."""
    t = tr(lang)
    return [(t("Accueil", "Home"), home(lang)), (t("Tempêtes", "Storms"), section(lang))]


def cta(price: str, day: date | None = None, where: str = "", lang: str = "fr") -> str:
    """The free check (fr/check.py), where the storm pages used to link to the order form."""
    from . import check as fr_check   # check imports storms, which this module's callers load first
    return fr_check.box(lang, price, day, where)


def claim_guides(lang: str = "fr") -> str:
    t = tr(lang)
    chips = "".join(f'<li><a href="{link(p, lang)}">{escape(t(fr, en))}</a></li>' for fr, en, p in GUIDES)
    return (f'<section class="sr-block"><h2>{t("Utiliser ces mesures pour un sinistre", "Using these measurements for a claim")}'
            f'</h2><ul class="sr-chips">{chips}</ul></section>')


# -- map -------------------------------------------------------------------------------------------------------------
def storm_map(stations: list[dict], label: str, town: Commune | None = None, lang: str = "fr") -> str:
    """Stations on the map (storms.js): gusts of STORM_KMH+ as wind dots, hail as diamonds, the rest in grey."""
    t = tr(lang)
    points = []
    for s in stations:
        kind = "hail" if s.get("grele") else "wind" if (s.get("gust") or 0) >= STORM_KMH and s.get("low", True) \
            else "station"
        bits = [s["name"].title(), kmh(s.get("gust")) if s.get("gust") is not None else ""]
        if s.get("grele"):
            bits.append(t("grêle observée", "hail observed"))
        elif s.get("orag"):
            bits.append(t("orage observé", "thunderstorm observed"))
        points.append([s["lat"], s["lon"], kind, " · ".join(b for b in bits if b)])
    data: dict = {"points": points, "paths": []}
    ring = ""
    if town:
        data |= {"center": [town.lat, town.lon, town.name], "ring_mi": town.radius_km / 1.609344}
        ring = (f'<span><i class="lg lg-ring"></i>{town.radius_km:.0f} '
                f'{t("km autour de la mairie", "km around the town hall")}</span>')
    kinds = {p[2] for p in points}
    legend = "".join(item for kind, item in (
        ("wind", f'<span><i class="lg lg-wind"></i>{t("Rafale", "Gust")} ≥ {STORM_KMH} km/h</span>'),
        ("hail", f'<span><i class="lg lg-report"></i>{t("Grêle observée", "Hail observed")}</span>'),
        ("station", f'<span><i class="lg lg-grey"></i>{t("Autre station", "Other station")}</span>')) if kind in kinds)
    attr = escape(json.dumps(data, separators=(",", ":")), quote=True)
    return (f'<figure class="sr-map"><div id="storm-map" data-storm="{attr}" role="img" aria-label="{escape(label)}">'
            f'</div><figcaption class="sr-mleg">{legend}{ring}</figcaption></figure>')


def station_list(stations: list[dict], town: Commune | None, day: date, lang: str = "fr") -> str:
    """Every station of the day, strongest gust first, with its distance and direction from the town hall."""
    t = tr(lang)
    rows = ""
    for s in stations:
        kind = "hail" if s["grele"] else "wind" if (s["gust"] or 0) >= STORM_KMH and s["low"] else "grey"
        seen = [x for x, f in ((t("grêle observée", "hail observed"), s["grele"]),
                               (t("orage observé", "thunderstorm observed"), s["orag"])) if f]
        head = kmh(s["gust"]) if s["gust"] is not None else t("Pas de mesure du vent", "No wind measurement")
        if s["gust"] is not None and s.get("hrs") and s["hrs"] < 24 and s["gust"] >= STORM_KMH:
            head = t(f"au moins {head}", f"at least {head}")
        if town:
            where = t(f"{s['km']:.1f} km {direction(s['bearing'])} du centre {live.of_town(town.name)}".replace(".", ","),
                      f"{s['km']:.1f} km {direction(s['bearing'], 'en')} of central {town.name}")
        else:
            where = DEPARTEMENTS.get(s["dep"], ("",))[0]
        exposed = EXPOSED.get(s.get("num"))
        meta = [t(f"{s['alt']:.0f} m d'altitude", f"{s['alt']:.0f} m above sea level") if s["alt"] is not None else "",
                (t(exposed, "anemometer at the top of the Eiffel Tower") if exposed else
                 t("station de montagne", "mountain station")) if not s["low"] else ""]
        extra = f'<p class="sr-remark">{escape(" · ".join(seen)).capitalize()}</p>' if seen else ""
        when = at(s["at"], lang) if s.get("at") and s["gust"] is not None else ""
        rows += (f'<li class="k-{kind}"><span class="sr-t">{escape(when)}</span><div><b>{escape(head)}</b>'
                 f'<span class="sr-pl">{escape(s["name"].title())} · {escape(where)}</span>'
                 f'<span class="sr-ml">{escape(" · ".join(m for m in meta if m))}</span>{extra}</div></li>')
    return f'<ul class="sr-list">{rows}</ul>'


# -- storm table: the index and the département pages --------------------------------------------------------------
# The table's filters; their labels are the catalog's "storms.<filter>.<key>" (filter_labels).
PERIODS = ("30d", "12m", "year", "all")
KINDS = ("all", "vent", "grele", "vigilance")
SORTS = ("date", "gust")


def filter_labels(name: str, keys: tuple[str, ...], lang: str) -> dict[str, str]:
    t = words(lang)
    return {k: t(f"storms.{name}.{k}", year=HISTORY_FROM.year, kmh=STORM_KMH) for k in keys}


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


def period_start(period: str, today: date) -> date:
    return {"30d": today - timedelta(days=29), "12m": today - timedelta(days=364), "year": date(today.year, 1, 1),
            "all": HISTORY_FROM}[period]


def table_rows(towns: list[tuple[Commune, list[dict]]], tq: TableQuery, today: date) -> list[tuple[Commune, dict]]:
    start = period_start(tq.period, today)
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


def day_href(town: Commune, day: date, latest: date, lang: str = "fr") -> str:
    p = town_path(town, lang)
    return p if day == latest else f"{p}?jour={day.isoformat()}"


def _cell_gust(d: dict, lang: str = "fr") -> str:
    if d["gust"] is None:
        return '<span class="sr-none">—</span>'
    sub = (f'<small>{plural(d["n_storm"], "station")} {"at" if lang == "en" else "à"} {STORM_KMH}+</small>'
           if d["n_storm"] else "")
    return f'<b>{kmh(d["gust"])}</b>{sub}'


def day_row(town: Commune, d: dict, href: str, lang: str = "fr") -> str:
    t = tr(lang)
    hail = f'<b>{t("Observée", "Observed")}</b>' if d["hail"] else '<span class="sr-none">—</span>'
    return (f'<tr><td class="sr-cd" data-label="Date">{short(d["day"], lang)}</td>'
            f'<td class="sr-cc" data-label="{t("Commune", "Town")}"><a class="sr-rl" href="{href}">{escape(town.name)}</a>'
            f'<span class="sr-st">{town.dep}</span>{vig_tag(d, lang)}</td>'
            f'<td class="sr-cn" data-label="{t("Plus forte rafale", "Highest gust")}">{_cell_gust(d, lang)}</td>'
            f'<td class="sr-cn" data-label="{t("Grêle", "Hail")}">{hail}</td></tr>')


def storm_table(path: str, tq: TableQuery, rows: list[tuple[Commune, dict]], towns: list[Commune],
                latest: dict[str, date], deps: list[tuple[str, str, int]], dep_slug: str = "", lang: str = "fr") -> str:
    t = tr(lang)
    periods, kinds, sorts = (filter_labels(n, keys, lang) for n, keys in
                             (("period", PERIODS), ("kind", KINDS), ("sort", SORTS)))
    sec = section(lang)
    dep_opts = {"": t("Tous les départements", "All départements")} | {s: f"{name} ({n})" for s, name, n in deps}
    names = "".join(f'<option value="{escape(c.label, quote=True)}">' for c in sorted(towns, key=lambda c: c.name))
    active = sum([bool(dep_slug), tq.period != "12m", tq.kind != "all"])
    count = f'<span class="sr-fcount">{active}</span>' if active else ""
    filters = t("Filtres", "Filters")
    form = (f'<form class="sr-filters" method="get" action="{sec}" data-autosubmit '
            f'data-defaults="{escape(json.dumps(DEFAULTS), quote=True)}">'
            f'<label class="sr-f sr-fq"><span>{t("Commune", "Town")}</span><input type="search" name="q" list="sr-cities" '
            f'value="{escape(tq.q, quote=True)}" placeholder="{t("Chercher une commune", "Search for a town")}" autocomplete="off">'
            f'<datalist id="sr-cities">{names}</datalist></label>'
            f'<button class="sr-fbtn" type="button" aria-expanded="false" aria-controls="sr-fsheet" hidden>'
            f'{FILTER_ICON}<span class="sr-vh">{filters}</span>{count}</button>'
            f'<div class="sr-fsheet" id="sr-fsheet" role="group" aria-label="{filters}">'
            f'<div class="sr-fsh"><b>{filters}</b><button class="sr-fclose" type="button" aria-label="{t("Fermer", "Close")}">×</button></div>'
            f'{_select("state", dep_opts, dep_slug, "Département")}{_select("period", periods, tq.period, t("Période", "Period"))}'
            f'{_select("kind", kinds, tq.kind, t("Tempête", "Storm"))}{_select("sort", sorts, tq.sort, t("Trier par", "Sort by"), "sr-fsort")}'
            f'<div class="sr-factions"><a class="btn btn-ghost" href="{sec}">{t("Effacer", "Clear")}</a>'
            f'<button class="btn btn-navy" type="submit">{t("Appliquer", "Apply")}</button></div></div></form>'
            f'<script defer src="{asset("storm-filters.js")}"></script>')
    pages = max(1, -(-len(rows) // PAGE_SIZE))
    page = min(tq.page, pages)
    shown = rows[(page - 1) * PAGE_SIZE:page * PAGE_SIZE]

    def th(key: str, cls: str = "") -> str:
        on = tq.sort == key
        attrs = ' aria-sort="descending"' if on else ""
        return (f'<th class="{cls}"{attrs}><a href="{escape(tq.url(path, sort=key, page=1), quote=True)}"'
                f'{" class=on" if on else ""}>{sorts[key]}{" ↓" if on else ""}</a></th>')
    body = "".join(day_row(c, d, day_href(c, d["day"], latest[c.insee], lang), lang) for c, d in shown)
    if shown:
        table = (f'<div class="sr-tw"><table class="sr-table"><thead><tr>{th("date")}<th>{t("Commune", "Town")}</th>'
                 f'{th("gust", "sr-cn")}<th class="sr-cn">{t("Grêle", "Hail")}</th></tr></thead><tbody>{body}</tbody></table></div>')
    else:
        widen = "" if tq.period == "all" else (f' <a href="{escape(tq.url(path, period="all", page=1), quote=True)}">'
                                               f'{t("Afficher depuis", "Show since")} {HISTORY_FROM.year}</a>.')
        table = f'<p class="sr-empty">{t("Aucun jour de tempête pour ces filtres.", "No storm days for these filters.")}{widen}</p>'
    nav = ""
    if pages > 1:
        prev = (f'<a href="{escape(tq.url(path, page=page - 1), quote=True)}">← {t("Plus récents", "Newer")}</a>'
                if page > 1 else "<span></span>")
        nxt = (f'<a href="{escape(tq.url(path, page=page + 1), quote=True)}">{t("Plus anciens", "Older")} →</a>'
               if page < pages else "<span></span>")
        nav = (f'<nav class="sr-pager" aria-label="Pages">{prev}<span>{t(f"Page {page} sur {pages}", f"Page {page} of {pages}")}'
               f'</span>{nxt}</nav>')
    reset = f' · <a href="{path}">{t("Effacer les filtres", "Clear filters")}</a>' if tq.filtered else ""
    n = t(plural(len(rows), "jour de tempête", "jours de tempête"), plural(len(rows), "storm day"))
    return form + f'<p class="sr-count" role="status">{n} · {periods[tq.period]}{reset}</p>' + table + nav


def town_search(lang: str = "fr", dep: str = "", other: bool = False) -> str:
    """Find any commune of France, by name, postcode or position (storm-town.js). Without JavaScript the form opens
    the index filtered by that name."""
    t = tr(lang)
    label = t("Voir une autre commune", "See another town") if other else t("Et dans votre commune ?", "What about your town?")
    return f"""<form class="st-find" method="get" action="{section(lang)}" role="search" data-town-search data-lang="{lang}" data-dep="{dep}">
<label for="st-q">{label}</label><div class="st-fr"><div class="ac"><input id="st-q" name="q" type="search" autocomplete="off" role="combobox"
 aria-autocomplete="list" aria-expanded="false" aria-controls="st-list" placeholder="{t("Nom ou code postal", "Name or postcode")}">
<ul id="st-list" role="listbox" hidden></ul></div>
<button class="btn btn-navy st-near" type="button" hidden>{PIN}<span>{t("Autour de moi", "Near me")}</span></button></div>
<p class="st-msg" role="status" hidden data-none="{t("Commune introuvable. Essayez le code postal.", "Town not found. Try the postcode.")}"
 data-far="{t("Votre position n’est pas disponible. Tapez le nom de votre commune.", "Your position is not available. Type the name of your town.")}"></p></form>
<script defer src="{asset("storm-town.js")}"></script>"""


PIN = ('<svg width="16" height="16" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 21s7-6.2 7-11.5A7 7 0 0 0 5 9.5C5 14.8 12 21 12 21z" '
       'fill="none" stroke="currentColor" stroke-width="2"/><circle cx="12" cy="9.5" r="2.4" fill="currentColor"/></svg>')


def storms_by_day(path: str, tq: TableQuery, rows: list[tuple[Commune, dict]], latest: dict[str, date],
                  tops: dict[date, dict], national: set[str], lang: str = "fr") -> str:
    """A département's storms, one line a day: the highest gust measured in it, and every town it reached.
    tops: day → live.dep_days' row, for the days at STORM_KMH+ of the period. A day that reached none of the towns
    followed still counts: it names the station instead."""
    t = tr(lang)
    days: dict[date, list[tuple[Commune, dict]]] = {k: [] for k in tops}
    for c, d in rows:
        days.setdefault(d["day"], []).append((c, d))
    gust = {k: max([d["gust"] or 0 for _, d in hit] + ([tops[k]["kmh"]] if k in tops else [])) for k, hit in days.items()}
    order = sorted(days, key=lambda k: (gust[k], k) if tq.sort == "gust" else (k,), reverse=True)
    items = ""
    for k in order:
        hit = sorted(days[k], key=lambda r: (-(r[1]["gust"] or 0), -r[0].population))
        n = named_for(k.isoformat())
        names = [c.name for c, _ in hit]
        more = len(names) - 3
        where = (", ".join(names[:3]) + (t(f" et {plural(more, 'autre')}", f" and {plural(more, 'other')}") if more > 0 else "")
                 if hit else t("Station de ", "Station: ") + tops[k]["station"].title())
        title = f'{t("Tempête", "Storm")} {n[1]}' if n else short(k, lang)
        sub = f"{short(k, lang)} · {where}" if n else where
        hail = f'<span class="sr-tag st-hail">{t("Grêle", "Hail")}</span>' if any(d["hail"] for _, d in hit) else ""
        tags = (vig_tag(hit[0][1], lang) if hit else "") + hail
        href = (day_href(hit[0][0], k, latest[hit[0][0].insee], lang) if hit else
                dpath(k.isoformat(), lang) if k.isoformat() in national else "")
        inner = (f'<span class="st-l"><b>{escape(title)}</b><small>{escape(sub)}</small>'
                 f'{f"""<span class="st-tags">{tags}</span>""" if tags else ""}</span>'
                 f'<span class="st-v">{f"{gust[k]:.0f}<small> km/h</small>" if gust[k] else "—"}</span>')
        items += f'<li><a href="{href}">{inner}</a></li>' if href else f"<li><div>{inner}</div></li>"
    periods = filter_labels("period", PERIODS, lang)
    tabs = "".join(f'<a href="{escape(tq.url(path, period=p, page=1), quote=True)}"{" aria-current=true" if tq.period == p else ""}>'
                   f'{periods[p]}</a>' for p in ("12m", "all"))
    body = (f'<ul class="st-days"{" data-more=12" if len(order) > 15 else ""}>{items}</ul>' if items else
            f'<p class="sr-empty">{t("Aucune rafale à 100 km/h ni grêle sur cette période.", "No 100 km/h gust or hail in this period.")}</p>')
    return (f'<section class="sr-block"><div class="sr-head"><h2>{t("Toutes les tempêtes", "All the storms")}</h2>'
            f'<nav class="st-tabs" aria-label="{t("Période", "Period")}">{tabs}</nav></div>{body}</section>')


def storm_name(day: str, lang: str = "fr") -> str:
    """'Tempête Ciarán du 2 novembre 2023', 'Storm Ciarán, 2 November 2023', or 'Coup de vent du …' / 'Gale, …'."""
    n = named_for(day)
    d = day_txt(date.fromisoformat(day), lang)
    if lang == "en":
        return f"{'Storm ' + n[1] if n else 'Gale'}, {d}"
    return f"{'Tempête ' + n[1] if n else 'Coup de vent'} du {d}"


def great_storms(days: list[dict], limit: int = 8, lang: str = "fr") -> str:
    """The national storm days with the most stations at STORM_KMH+, as links to their day pages."""
    t = tr(lang)
    items = ""
    for d in days[:limit]:
        n, top = d["n"], f'{d["top"] * 3.6:.0f}'
        sub = t(f"{n} stations à {STORM_KMH} km/h ou plus · jusqu'à {top} km/h",
                f"{n} stations at {STORM_KMH} km/h or more · up to {top} km/h")
        items += (f'<li><a href="{dpath(d["day"], lang)}"><b>{escape(storm_name(d["day"], lang))}</b>'
                  f'<span>{sub}</span></a></li>')
    if not items:
        return ""
    return (f'<section class="sr-block"><h2>{t("Les plus fortes tempêtes en France depuis", "The strongest storms in France since")} '
            f'{HISTORY_FROM.year}</h2><ul class="glist">{items}</ul></section>')


def storm_index(path: str, heading: str, lede: str, trail: list, table: str, price: str, where: str = "",
                extra: str = "", lang: str = "fr", banner: str = "") -> str:
    return f"""<div class="page sr-wrap">{crumbs(trail, lang)}
<header class="sr-intro"><p class="eyebrow">{tr(lang)("Tempêtes", "Storms")}</p><h1>{escape(heading)}</h1><p class="lede">{lede}</p></header>{banner}
<section class="sr-block sr-tbl">{table}</section>
{cta(price, where=where, lang=lang)}{extra}{claim_guides(lang)}{SOURCES[lang]}</div>"""


def dep_page(path: str, name: str, code: str, trail: list, tq: TableQuery, rows: list, towns: list[Commune], latest: dict,
             price: str, lang: str, now: str, rank: str, stations: list[dict], tops: dict[date, dict],
             last: dict | None, national: set[str]) -> str:
    """A département: what is happening now, the strongest storms, then one line a storm. now, rank: live.py."""
    t = tr(lang)
    chips = "".join(f'<li><a href="{town_path(c, lang)}">{escape(c.name)}</a></li>'
                    for c in sorted(towns, key=lambda c: -c.population))
    the_map = ""
    lede = ""
    if last:
        last_day = date.fromisoformat(last["day"])
        n = named_for(last["day"])
        v, at_ = kmh(last["kmh"]), escape(last["station"].title())
        lede = t(f"Dernière tempête mesurée : {'tempête ' + n[1] + ', ' if n else ''}le {day_fr(last_day)}, {v} à la station de {at_}.",
                 f"Latest storm measured: {'Storm ' + n[1] + ', ' if n else ''}{day_txt(last_day, 'en')}, {v} at the {at_} station.")
    if stations and last:
        label = t(f"Carte des rafales du {day_fr(last_day)} : {name}", f"Map of the gusts on {day_txt(last_day, 'en')}: {name}")
        the_map = (f'<section class="sr-block"><h2>{t("Les rafales du", "The gusts on")} {day_txt(last_day, lang)}</h2>'
                   f'{storm_map(stations, label, lang=lang)}</section>')
    follow = (f'<section class="sr-block st-gap"><h2>{t("Les communes les plus peuplées", "The largest towns")}</h2>'
              f'<ul class="sr-chips">{chips}</ul></section>') if chips else ""
    about = t(f"Une tempête, ici : un jour où une station Météo-France du département ou proche d'une de ses villes a mesuré une rafale d'au "
              f"moins {STORM_KMH} km/h, ou observé de la grêle, depuis {HISTORY_FROM.year}.",
              f"A storm, here: a day on which a Météo-France station in the département, or near one of its towns, measured a gust of at "
              f"least {STORM_KMH} km/h, or observed hail, since {HISTORY_FROM.year}.")
    return f"""<div class="page sr-wrap">{crumbs(trail, lang)}
<header class="sr-intro"><h1>{t(f"Tempêtes et rafales\u00a0: {name}", f"Storms and gusts: {name}")}</h1><p class="lede">{lede}</p></header>
<div class="st-top"><div>{now}{town_search(lang, code)}</div>{rank}</div>
{storms_by_day(path, tq, rows, latest, tops, national, lang)}<p class="fine">{about}</p>{the_map}{follow}
{cta(price, lang=lang)}{claim_guides(lang)}{SOURCES[lang]}</div>"""


def latest_storm(towns: list[tuple[Commune, list[dict]]], lang: str = "fr") -> str:
    """One sentence that answers "when was the last storm here": the newest storm day and its highest gust."""
    rows = [(d["day"], d["gust"], c) for c, days in towns for d in days if d["n_storm"] and d["gust"]]
    if not rows:
        return ""
    day, gust, town = max(rows, key=lambda r: (r[0], r[1]))
    n = named_for(day.isoformat())
    if lang == "en":
        return f"Latest storm measured: {'Storm ' + n[1] + ', ' if n else ''}{day_txt(day, 'en')}, {kmh(gust)} near {town.name}."
    return (f"Dernière tempête mesurée : {'tempête ' + n[1] + ', ' if n else ''}le {day_fr(day)}, {kmh(gust)} près "
            f"{live.of_town(town.name)}.")


def banner(db, national: list[dict], today: date, dep: str, dep_name: str, lang: str = "fr") -> str:
    """The named storm that is passing or has just passed, on the index and on the pages of the départements it
    concerns. Before its measurements are out: that the département was under an orange or red wind warning, as
    Météo-France issued it, and when the gusts come out. After: the day page. Never a forecast."""
    from . import check as fr_check
    now = storm_window(today)
    if not now:
        return ""
    _, name, first, last = now
    t = tr(lang)
    warned = db.warned(first.isoformat(), min(last, today).isoformat())
    days = {k: v for k, v in warned.items() if not dep or dep in v}
    measured = [d for d in national if first.isoformat() <= d["day"] <= last.isoformat()]
    if dep and not days and not any(r["dep"] == dep and lowland(r["num"], r["alt"]) and r["fxi"] * 3.6 >= STORM_KMH
                                    for d in measured for r in db.day(d["day"])):
        return ""
    title = t(f"Tempête {name}", f"Storm {name}")
    # A warned day whose gusts are not out yet comes first: the day before, often windy too, must not stand for it.
    waiting = bool(days) and (db.last_day() or "") < max(days)
    if measured and not waiting:
        d = max(measured, key=lambda x: x["n"])
        day, n = date.fromisoformat(d["day"]), d["n"]
        text = t(f"Le {day_fr(day)}, {n} stations de plaine ont mesuré {STORM_KMH} km/h ou plus en France.",
                 f"On {day_txt(day, 'en')}, {n} lowland stations in France measured {STORM_KMH} km/h or more.")
        more = (f'<a href="{dpath(d["day"], lang)}">{t("Les rafales station par station", "The gusts station by station")}</a>')
    elif waiting:
        k = max(days)
        day, level = date.fromisoformat(k), max([days[k][dep]] if dep else days[k].values())
        where = (t(f"{dep_name} en vigilance", f"{dep_name} was under") if dep else
                 t(f"{plural(len(days[k]), 'département')} en vigilance", f"{plural(len(days[k]), 'département')} under"))
        text = t(f"{where} {colour(level)} vent violent le {day_fr(day)}. Météo-France publie les rafales mesurées le "
                 f"lendemain matin.", f"{where} {'an' if level == 3 else 'a'} {colour(level, 'en')} wind warning on "
                 f"{day_txt(day, 'en')}. Météo-France publishes the measured gusts the next morning.")
        more = ""
    else:
        return ""
    check = (f'<a class="btn btn-amber" href="{fr_check.path(lang)}?date={day.isoformat()}">'
             f'{t("Vérifier mon adresse", "Check my address")}</a>')
    return (f'<aside class="sr-now" aria-label="{escape(title, quote=True)}"><div><b>{escape(title)}</b><p>{escape(text)} '
            f'{more}</p></div>{check}</aside>')


# -- town page -------------------------------------------------------------------------------------------------------
def chip_bit(d: dict, lang: str = "fr") -> str:
    if d["n_storm"]:
        return kmh(d["gust"])
    return tr(lang)("Grêle", "Hail") if d["hail"] else kmh(d["gust"])


def _chip_day(d: date, lang: str) -> str:
    return f"{d.day} {d:%b}" if lang == "en" else f"{d.day} {MOIS_COURT[d.month - 1]}"


def day_strip(town: Commune, days: list[dict], selected: dict, lang: str = "fr") -> str:
    t = tr(lang)
    latest = days[0]
    chips = "".join(
        f'<a class="sr-chip{" major" if d["major"] else ""}" href="{day_href(town, d["day"], latest["day"], lang)}#storm" '
        f'data-day{" aria-current=true" if d is selected else ""}><b>{_chip_day(d["day"], lang)}'
        f'{"" if d["day"].year == latest["day"].year else " " + str(d["day"].year)}</b>'
        f'<span>{escape(chip_bit(d, lang))}</span></a>' for d in days)
    return (f'<nav class="sr-strip" aria-label="{t("Jours de tempête près de", "Storm days near")} {escape(town.name)}">'
            f'<div class="sr-chips-x">{chips}</div><a class="sr-all" href="#storm-days" data-sheet>'
            f'{t(f"Les {len(days)} jours", f"All {len(days)} days" if len(days) > 1 else "1 day")}</a></nav>')


def _vig_tile(d: dict, lang: str = "fr") -> tuple[str, str, str]:
    t = tr(lang)
    name = t("Vigilance", "Warning")
    if d["vigilance"] is None:
        return (name, "—", t(f"archive dès {short(VIGILANCE_FROM)}", f"archived from {short(VIGILANCE_FROM, 'en')}")
                if d["day"] < VIGILANCE_FROM else t("non lue", "not read"))
    if d["vigilance"] < 3:
        return (name, "—", t("ni orange ni rouge", "neither orange nor red"))
    what = join([x for x, v in ((t("vent violent", "violent wind"), d["vig_wind"]),
                                (t("orages", "thunderstorms"), d["vig_orage"])) if v == d["vigilance"]], lang)
    return (name, colour(d["vigilance"], lang).capitalize(), what)


def storm_panel(town: Commune, days: list[dict], selected: dict, national: set[str], price: str,
                lang: str = "fr") -> str:
    from . import check as fr_check
    t = tr(lang)
    i = next(n for n, d in enumerate(days) if d is selected)
    d, latest = selected, days[0]
    href = lambda x: day_href(town, x["day"], latest["day"], lang)  # noqa: E731
    named = named_for(d["day"].isoformat())
    pills = ((f'<span class="sr-pill">{t("Dernière", "Latest")}</span>' if d is latest else
              f'<a class="sr-tolatest" href="{town_path(town, lang)}#storm" data-day>{t("Dernière tempête", "Latest storm")} →</a>') +
             (f'<span class="sr-pill">{t("Tempête", "Storm")} {escape(named[1])}</span>' if named else "") + vig_tag(d, lang))
    top = next((s for s in d["stations"] if s["low"] and s["gust"] is not None), None)
    n_low = sum(1 for s in d["stations"] if s["low"] and s["gust"] is not None)
    r = f"{town.radius_km:.0f}"
    figures = tiles([
        (t("Plus forte rafale", "Highest gust"), kmh(d["gust"]), top["name"].title() if top else t("aucune mesure", "no measurement")),
        (f"Stations ≥ {STORM_KMH} km/h", str(d["n_storm"]), t(f"sur {n_low} à moins de {r} km", f"of {n_low} within {r} km")),
        (t("Grêle", "Hail"), t("Observée", "Observed") if d["hail"] else "—",
         d["hail"][0]["name"].title() if d["hail"] else (t("orage observé", "thunderstorm observed") if d["orage"]
                                                         else t("non observée", "not observed"))),
        _vig_tile(d, lang)])
    newer = (f'<a href="{href(days[i - 1])}#storm" data-day>← {t("Tempête plus récente", "Newer storm")}</a>'
             if i > 0 else "<span></span>")
    older = (f'<a href="{href(days[i + 1])}#storm" data-day>{t("Tempête plus ancienne", "Older storm")} →</a>'
             if i + 1 < len(days) else "<span></span>")
    france = (f'<p class="sr-also">{t("Ce jour-là dans toute la France :", "That day across France:")} '
              f'<a href="{dpath(d["day"].isoformat(), lang)}">{t("les rafales station par station", "the gusts station by station")}'
              f'</a></p>' if d["day"].isoformat() in national else "")
    kind = "grele" if d["hail"] and not d["n_storm"] else "tempete"
    label = t(f"Carte des stations Météo-France près {live.of_town(town.name)} le {day_fr(d['day'])}",
              f"Map of the Météo-France stations near {town.name} on {day_txt(d['day'], 'en')}")
    count = t(f"{plural(len(d['stations']), 'station')} à moins de {r} km",
              f"{plural(len(d['stations']), 'station')} within {r} km")
    return f"""<article class="sr-panel" id="storm" tabindex="-1" aria-labelledby="storm-title">
<header class="sr-ph"><p class="sr-pk">{t(f"Tempête près {live.of_town(town.name)}", f"Storm near {town.name}")}</p>
<h2 id="storm-title">{long(d["day"], lang)[:1].upper() + long(d["day"], lang)[1:]}</h2><div class="sr-pills">{pills}</div></header>
{day_strip(town, days, d, lang)}<div class="sr-pb">{figures}
{storm_map(d["stations"], label, town, lang)}
<h3 class="sr-pt">{count}</h3>
{station_list(d["stations"], town, d["day"], lang)}{france}{fr_check.box(lang, price, d["day"], kind=kind, sticky=True)}</div>
<footer class="sr-pf"><nav class="sr-pager" aria-label="{t("Autres tempêtes près de", "Other storms near")} {escape(town.name)}">{newer}{older}</nav></footer></article>"""


def storm_days_list(town: Commune, days: list[dict], selected: dict, lang: str = "fr") -> str:
    t = tr(lang)
    latest = days[0]
    groups = ""
    for year in sorted({d["day"].year for d in days}, reverse=True):
        items = ""
        for d in (d for d in days if d["day"].year == year):
            cur = ' aria-current="true"' if d is selected else ""
            wd = f'{d["day"]:%a}' if lang == "en" else f'{JOURS[d["day"].weekday()][:3]}.'
            items += (f'<li><a href="{day_href(town, d["day"], latest["day"], lang)}#storm" data-day{cur}>'
                      f'<span class="sr-ld">{wd} {_chip_day(d["day"], lang)}</span>'
                      f'<span class="sr-ls">{escape(summary(d, lang))}</span>{vig_tag(d, lang)}</a></li>')
        n = sum(1 for d in days if d["day"].year == year)
        groups += f'<h3>{year} <span>{plural(n, t("jour", "day"))}</span></h3><ul>{items}</ul>'
    return (f'<nav class="sr-dlist" id="storm-days" aria-label="{t("Jours de tempête près de", "Storm days near")} {escape(town.name)}">'
            f'<h2>{t("Jours de tempête", "Storm days")} <span>{len(days)}</span><button class="sr-fclose" type="button" data-sheet-close '
            f'aria-label="{t("Fermer", "Close")}" hidden>×</button></h2><div class="sr-dscroll">{groups}</div></nav>')


def town_page(town: Commune, days: list[dict], selected: dict | None, nearby: list[Commune], national: set[str],
              price: str, lang: str = "fr", now: str = "", rank: str = "") -> str:
    """now, rank: live.py's blocks. A town can have no storm day at all (days empty, selected None): then the ranking
    of its strongest gusts is the page."""
    t = tr(lang)
    big = max((d for d in days if d["gust"] is not None), key=lambda d: (d["gust"], d["day"]), default=None)
    hail_days = sum(1 for d in days if d["hail"])
    vig_days = sum(1 for d in days if d["major"])
    first_year = HISTORY_FROM.year
    r, name = f"{town.radius_km:.0f}", escape(town.name)
    lede = t(f"Les rafales mesurées par Météo-France à moins de {r} km de la mairie, depuis {first_year}.",
             f"The gusts Météo-France measured within {r} km of the town hall, since {first_year}.")
    record = tiles([
        (t("Jours de tempête", "Storm days"), str(len(days)), t(f"rafale {STORM_KMH} km/h+ ou grêle", f"gust {STORM_KMH} km/h+ or hail")),
        (t("Plus forte rafale", "Highest gust"), kmh(big["gust"]) if big else "—",
         short(big["day"], lang) if big else t("aucune", "none")),
        (t("Jours de grêle", "Hail days"), str(hail_days), t("observée à une station", "observed at a station")),
        (t("Vigilance orange ou rouge", "Orange or red warning"), str(vig_days),
         t(f"vent ou orages, depuis {VIGILANCE_FROM.year}", f"wind or thunderstorms, since {VIGILANCE_FROM.year}"))])
    near_block = ""
    if nearby:
        chips = "".join(f'<li><a href="{town_path(c, lang)}">{escape(c.label)}</a></li>' for c in nearby)
        near_block = (f'<section class="sr-block"><h2>{t("Communes proches", "Nearby towns")}</h2><ul class="sr-chips">{chips}</ul>'
                      f'</section>')
    trail = [*trail_home(lang), (town.dep_name, f"{section(lang)}/{town.dep_slug}"), (town.name, None)]
    if days:
        history = f"""<section class="sr-record" aria-label="{name} {t("depuis", "since")} {first_year}"><p class="sr-rk">{name}
{t("depuis", "since")} {first_year}<span> · {t(f"à moins de {r} km de la mairie", f"within {r} km of the town hall")}</span></p>{record}</section>
<div class="sr-work" data-bar-from>{storm_panel(town, days, selected, national, price, lang)}
{storm_days_list(town, days, selected, lang)}</div>
"""
    else:
        history = (f'<p class="st-none">{t(f"Aucune rafale de {STORM_KMH} km/h ni grêle mesurée près {live.of_town(name)} depuis {first_year}.", f"No {STORM_KMH} km/h gust or hail measured near {name} since {first_year}.")}</p>'
                   + cta(price, lang=lang))
    return f"""<div class="page sr-wrap">{crumbs(trail, lang)}
<header class="sr-intro"><p class="eyebrow">{t("Tempêtes", "Storms")} · {escape(town.dep_name)}</p>
<h1>{t(f"{name}\u00a0: historique des tempêtes et de la grêle", f"{name}: storm and hail history")}</h1><p class="lede">{lede}</p></header>
<div class="st-top"><div>{now}{town_search(lang, town.dep, other=True)}</div>{rank}</div>
{history}{near_block}{claim_guides(lang)}{SOURCES[lang]}</div>
<script defer src="{asset("storm-city.js")}"></script>"""


def town_title(town: Commune, days: list[dict], lang: str = "fr") -> str:
    if not days:
        return (f"{town.name} ({town.dep}): the strongest gusts measured" if lang == "en" else
                f"Tempête {town.name} ({town.dep}) : les plus fortes rafales mesurées")
    if lang == "en":
        return (f"{town.name} ({town.dep}): storm and hail history, {plural(len(days), 'day')} since "
                f"{days[-1]['day'].year}")
    return (f"Tempête {town.name} ({town.dep}) : rafales mesurées, {plural(len(days), 'jour')} depuis "
            f"{days[-1]['day'].year}")


def town_description(town: Commune, days: list[dict], lang: str = "fr") -> str:
    big = max((d["gust"] or 0 for d in days), default=0)
    if not days:
        return (f"The strongest gusts Météo-France has measured near {town.name} since {HISTORY_FROM.year}." if lang == "en"
                else f"Les plus fortes rafales mesurées par Météo-France près {live.of_town(town.name)} depuis {HISTORY_FROM.year}.")
    if lang == "en":
        out = (f"Gusts and hail measured by Météo-France near {town.name} ({town.dep_name}): "
               f"{plural(len(days), 'storm day')} since {days[-1]['day'].year}")
        out += f", up to {big:.0f} km/h." if big else "."
        return out + f" Latest storm on {day_txt(days[0]['day'], 'en')}: {summary(days[0], 'en')}."
    out = (f"Rafales et grêle mesurées par Météo-France près {live.of_town(town.name)} ({town.dep_name}) : "
           f"{plural(len(days), 'jour')} de tempête depuis {days[-1]['day'].year}")
    out += f", jusqu'à {big:.0f} km/h." if big else "."
    return out + f" Dernière tempête le {day_fr(days[0]['day'])} : {summary(days[0])}."


# -- national day page -----------------------------------------------------------------------------------------------
def day_page(day: str, rows: list[dict], towns: list[tuple[Commune, dict]], price: str,
             lang: str = "fr") -> tuple[str, str, str, str]:
    """(title, h1, description, body) for one storm day across France. rows: every station's gust that day."""
    t = tr(lang)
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
    name = t(f"Tempête {n[1]}" if n else "Coup de vent", f"Storm {n[1]}" if n else "Gale")
    dd, alt = day_txt(d, lang), LOWLAND_MAX_ALT
    h1 = t(f"{name} du {dd} : les rafales mesurées", f"{name}, {dd}: the gusts measured")
    top = strong[0] if strong else None
    stations = plural(len(strong), "station")
    if lang == "en":
        lede = (f"On {dd}, {len(strong)} Météo-France {'station' if len(strong) == 1 else 'stations'} in the lowlands "
                f"(below {alt} m) measured a gust of at least "
                f"{STORM_KMH} km/h"
                f"{', the strongest: ' + kmh(top['gust']) + ' at ' + escape(top['name'].title()) if top else ''}. "
                f"Times are Paris time.")
    else:
        lede = (f"Le {dd}, {stations} Météo-France en plaine (sous {alt} m) "
                f"{'a' if len(strong) == 1 else 'ont'} mesuré une rafale d'au moins {STORM_KMH} km/h"
                f"{', la plus forte : ' + kmh(top['gust']) + ' à ' + escape(top['name'].title()) if top else ''}. "
                f"Heures en heure de Paris.")
    figures = tiles([
        (t("Plus forte rafale", "Highest gust"), kmh(top["gust"]) if top else "—", top["name"].title() if top else ""),
        (f"Stations ≥ {STORM_KMH} km/h", str(len(strong)), t(f"sous {alt} m d'altitude", f"below {alt} m")),
        (t(f"Rafales ≥ {STRONG_KMH} km/h", f"Gusts ≥ {STRONG_KMH} km/h"), str(sum(1 for r in strong if r["gust"] >= STRONG_KMH)),
         t("en plaine", "in the lowlands")),
        ("Départements", str(len(deps)), t(f"touchés à {STORM_KMH} km/h", f"hit at {STORM_KMH} km/h"))])
    town_block = ""
    if towns:
        chips = "".join(f'<li><a href="{town_path(c, lang)}?jour={day}">{escape(c.label)} <span>{kmh(x["gust"])}</span></a></li>'
                        for c, x in sorted(towns, key=lambda t: -(t[1]["gust"] or 0)))
        town_block = (f'<section class="sr-block"><h2>{t("Communes touchées", "Towns hit")}</h2>'
                      f'<ul class="sr-chips">{chips}</ul></section>')
    mountain_block = ""
    if mountain:
        k = len(mountain)
        if not any(r.get("num") in EXPOSED for r in mountain):
            what = t(f'{plural(k, "station de montagne", "stations de montagne")} au-dessus de {alt} m',
                     f'{plural(k, "mountain station")} above {alt} m')
        else:
            what = t(f'{plural(k, "station non comptée", "stations non comptées")} (montagne au-dessus de {alt} m, ou '
                     f'capteur en hauteur comme la tour Eiffel)',
                     f'{plural(k, "station")} not counted (mountains above {alt} m, or a raised sensor such as the '
                     f'Eiffel Tower)')
        mountain_block = (f'<details class="sr-more"><summary>{what}</summary>'
                          f'{station_list(mountain[:30], None, d, lang)}</details>')
    label = t(f"Carte des stations à {STORM_KMH} km/h ou plus le {dd}", f"Map of the stations at {STORM_KMH} km/h or more on {dd}")
    body = f"""<div class="page sr-wrap">{crumbs([*trail_home(lang), (dd, None)], lang)}
<header class="sr-intro"><p class="eyebrow">{t("Tempêtes", "Storms")}</p><h1>{escape(h1)}</h1><p class="lede">{lede}</p></header>
<section class="sr-block">{figures}
{storm_map(strong, label, lang=lang)}</section>
{town_block}<section class="sr-block"><h2>{t("Les plus fortes rafales en plaine", "The strongest gusts in the lowlands")}</h2>
<div class="sr-group">{station_list(strong[:40], None, d, lang)}</div>{mountain_block}</section>
{cta(price, d, lang=lang)}{claim_guides(lang)}{SOURCES[lang]}</div>"""
    if lang == "en":
        title = f"{name} ({dd}): gusts measured station by station — Weather Evidence"
        description = (f"{name}, {dd}: {len(strong)} stations at {STORM_KMH} km/h or more, gusts station by station "
                       f"and the towns hit, from Météo-France data.")
    else:
        title = (f"{name} ({dd}) : rafales mesurées par station — Weather Evidence" if n else
                 f"Tempête du {dd} : rafales mesurées par station — Weather Evidence")
        description = (f"{name} du {dd} : {len(strong)} stations à {STORM_KMH} km/h ou plus, rafales station par "
                       f"station et communes touchées, d'après Météo-France.")
    return title, h1, description, body


def synced_day(synced: str | None) -> date:
    return datetime.fromisoformat(synced).date() if synced else date.today()
