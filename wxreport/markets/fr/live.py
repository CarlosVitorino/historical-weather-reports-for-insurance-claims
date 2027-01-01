"""The top of a French storm page: what is happening now, and how strong it was compared with every storm since 2020.

* **Now** (now_card): the official Météo-France warning in force or announced for the département, with its hours, as
  the latest bulletin gives it, and the named storm that is passing. Never a forecast of our own.
* **The ranking** (ranking): the strongest storms measured near a town, or in a département, and where the current one
  stands once Météo-France has published its measurements (the next morning).

sync_now() reads the latest bulletin every round of the storm sync (wind.start) into the meta table ("vig_now").
"""
import json
import logging
from contextlib import closing
from datetime import date, datetime, timedelta
from html import escape

import requests

from . import PREFIX, link, tr
from . import meteofrance as mf
from . import notify, vigilance
from .places import remembered
from .storms import COMMUNES, Commune, stations_near
from .wind import HISTORY_FROM, PARIS, WindDB, day_path, lowland, named_for, storm_window

log = logging.getLogger("wxreport.markets.fr.live")
STALE_HOURS = 26            # Météo-France issues at least two bulletins a day: an older one is not "now"
TOP = 5
PHENOMENA_EN = {"1": "violent wind", "2": "rain and flooding", "3": "thunderstorms", "4": "river flooding",
                "5": "snow and ice", "6": "heatwave", "7": "extreme cold", "8": "avalanches", "9": "coastal flooding"}
COLOUR = {2: ("jaune", "Yellow"), 3: ("orange", "Orange"), 4: ("rouge", "Red")}


# -- the bulletin ----------------------------------------------------------------------------------------------------
def read_bulletin(doc: dict) -> dict:
    """{"issued", "deps": {dep: [[phenomenon, colour, begin, end], …]}}: yellow and above, today and tomorrow, hours
    that follow each other in one colour joined (the bulletin cuts them at midnight)."""
    p = doc["product"]
    deps: dict[str, list] = {}
    for per in p.get("periods", []):
        for dom in per.get("timelaps", {}).get("domain_ids", []):
            for ph in dom.get("phenomenon_items", []):
                for it in ph.get("timelaps_items") or []:
                    if int(it["color_id"]) < 2:
                        continue
                    rows = deps.setdefault(dom["domain_id"], [])
                    same = next((r for r in rows if r[0] == ph["phenomenon_id"] and r[1] == int(it["color_id"])
                                 and r[3] == it["begin_time"]), None)
                    if same:
                        same[3] = it["end_time"]
                    else:
                        rows.append([ph["phenomenon_id"], int(it["color_id"]), it["begin_time"], it["end_time"]])
    return {"issued": (doc.get("meta") or {}).get("product_datetime") or p.get("update_time"), "deps": deps}


def sync_now(db: WindDB) -> None:
    """Keep the latest bulletin. Just after midnight the day has none yet: yesterday's last one covers it."""
    today = datetime.now(PARIS).date()
    dirs = vigilance._bulletin_dirs(today) or vigilance._bulletin_dirs(today - timedelta(days=1))
    if not dirs or db.get_meta("vig_now_url") == dirs[-1]:
        return
    r = requests.get(f"{dirs[-1]}/CDP_CARTE_EXTERNE.json", timeout=60, headers={"User-Agent": mf.USER_AGENT})
    r.raise_for_status()
    db.set_meta("vig_now", json.dumps(read_bulletin(r.json())))
    db.set_meta("vig_now_url", dirs[-1])


def warnings_now(db: WindDB, dep: str, now: datetime) -> dict | None:
    """{"issued", "items": [{pid, colour, begin, end, on}]}: in force first, then announced, highest colour first.
    None when we hold no recent bulletin, so the page says nothing rather than "no warning"."""
    raw = db.get_meta("vig_now")
    if not raw:
        return None
    b = json.loads(raw)
    issued = vigilance._iso(b["issued"])
    if now - issued > timedelta(hours=STALE_HOURS):
        return None
    items = []
    for pid, colour, begin, end in b["deps"].get(dep, []):
        s, e = vigilance._iso(begin), vigilance._iso(end)
        if e > now:
            items.append({"pid": pid, "colour": colour, "begin": s, "end": e, "on": s <= now})
    return {"issued": issued, "items": sorted(items, key=lambda x: (not x["on"], -x["colour"], x["begin"], x["pid"]))}


# -- the strongest storms --------------------------------------------------------------------------------------------
def _daily_top(db: WindDB, nums: list[str]) -> list[dict]:
    """The highest gust of each day among these stations: {day, kmh, station}."""
    if not nums:
        return []
    with closing(db._conn()) as c:
        q = ",".join("?" * len(nums))
        return [{"day": r["day"], "kmh": r["top"] * 3.6, "station": r["name"]} for r in c.execute(
            f"""SELECT d.day, MAX(d.fxi) top, s.name FROM daymax d JOIN station s USING (num)
                WHERE d.num IN ({q}) AND d.fxi IS NOT NULL AND d.day >= ? GROUP BY d.day""",
            (*nums, HISTORY_FROM.isoformat()))]


def storms_of(rows: list[dict]) -> list[dict]:
    """The days as storms, strongest first: a named storm once, at its strongest day, and likewise for an unnamed one
    that lasted over midnight (the days next to a stronger day belong to it)."""
    out, taken, names = [], set(), set()
    for r in sorted(rows, key=lambda r: (-round(r["kmh"]), r["day"])):
        d, n = date.fromisoformat(r["day"]), named_for(r["day"])
        if (n and n[0] in names) or (not n and d in taken):
            continue
        if n:
            names.add(n[0])
        taken |= {d + timedelta(days=i) for i in (-1, 0, 1)}
        out.append(r | {"name": n[1] if n else "", "slug": n[0] if n else ""})
    return out


def dep_stations(db: WindDB, dep: str) -> set[str]:
    """A département's lowland stations, and those just over its border that its towns' pages use (Orly for Évry), so
    its ranking, its list and its towns tell the same story."""
    def build():
        with closing(db._conn()) as c:
            own = {r["num"] for r in c.execute("SELECT num, alt FROM station WHERE dep = ?", (dep,))
                   if lowland(r["num"], r["alt"])}
        near = stations_near(db, {k: c for k, c in COMMUNES.items() if c.dep == dep})
        return own | {s["num"] for ss in near.values() for s in ss if lowland(s["num"], s["alt"])}
    return remembered(("stations", str(db.path), db.get_meta("synced"), dep), build)


def dep_days(db: WindDB, dep: str) -> list[dict]:
    """The highest gust of each day at those stations: {day, kmh, station}."""
    def build():
        return _daily_top(db, sorted(dep_stations(db, dep)))
    return remembered(("days", str(db.path), db.get_meta("synced"), dep), build)


def strongest(db: WindDB, town: Commune | None = None, dep: str = "") -> list[dict]:
    """Every storm near a town (lowland stations within its radius) or in a département, strongest first."""
    def build():
        if not town:
            return storms_of(dep_days(db, dep))
        return storms_of(_daily_top(db, [s["num"] for s in stations_near(db, {town.insee: town}).get(town.insee, [])
                                         if lowland(s["num"], s["alt"])]))
    from . import wind
    return remembered(("top", str(db.path), db.get_meta("synced"), town.insee if town else "", dep, len(wind.NAMED)),
                      build)


def passing(db: WindDB, dep: str, today: date, storms: list[dict]) -> dict | None:
    """The named storm of the moment here: {name, slug, day, waiting, rank, kmh}. waiting: the département was under an
    orange or red wind warning on a day whose measurements are not out yet. None when it did not concern this place."""
    now = storm_window(today)
    if not now:
        return None
    slug, name, first, last = now
    warned = [k for k, v in db.warned(first.isoformat(), min(last, today).isoformat()).items() if dep in v]
    if warned and (db.last_day() or "") < max(warned):
        return {"name": name, "slug": slug, "day": date.fromisoformat(max(warned)), "waiting": True}
    hit = next(((i, s) for i, s in enumerate(storms, 1) if s["slug"] == slug), None)
    if hit and (warned or hit[1]["kmh"] >= 90):
        return {"name": name, "slug": slug, "day": date.fromisoformat(hit[1]["day"]), "waiting": False,
                "rank": hit[0], "kmh": hit[1]["kmh"]}
    return None


# -- words -----------------------------------------------------------------------------------------------------------
def of_town(name: str) -> str:
    """'près ' + of_town: du Havre, des Mureaux, de La Rochelle, d'Évry, de Brest."""
    if name.startswith("Le "):
        return "du " + name[3:]
    if name.startswith("Les "):
        return "des " + name[4:]
    vowel = name[0] in "AEIOUÉÈÊÎÔŒ" or name[:2] in ("Hy", "Hé") or (name[0] == "Y" and name[1:2] not in tuple("aeiouéè"))
    return ("d'" if vowel else "de ") + name


def hour(t: datetime, lang: str) -> str:
    x = t.astimezone(PARIS)
    if lang == "en":
        return f"{x:%H:%M}"
    return f"{x.hour} h" + (f" {x.minute:02d}" if x.minute else "")


def _spell(it: dict, now: datetime, lang: str) -> str:
    t = tr(lang)
    today = now.astimezone(PARIS).date()

    def when(x: datetime) -> str:
        p = x.astimezone(PARIS)
        if p.hour == 0 and p.minute == 0:
            days = (p.date() - today).days
            return t("minuit", "midnight") if days <= 1 else t("demain minuit", "midnight tomorrow")
        return hour(x, lang) + (t(" demain", " tomorrow") if p.date() > today else "")
    if it["on"]:
        return t(f"jusqu'à {when(it['end'])}", f"until {when(it['end'])}")
    a, b = it["begin"].astimezone(PARIS), it["end"].astimezone(PARIS)
    if a.date() == b.date() > today:
        return t(f"demain, de {hour(a, lang)} à {hour(b, lang)}", f"tomorrow, from {hour(a, lang)} to {hour(b, lang)}")
    return t(f"de {when(it['begin'])} à {when(it['end'])}", f"from {when(it['begin'])} to {when(it['end'])}")


def _what(it: dict, lang: str) -> str:
    return PHENOMENA_EN.get(it["pid"], "") if lang == "en" else vigilance.PHENOMENA.get(it["pid"], "")


def ordinal(n: int, lang: str) -> str:
    if lang == "en":
        return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"
    return "1re" if n == 1 else f"{n}e"


# -- blocks ----------------------------------------------------------------------------------------------------------
def now_card(w: dict | None, storm: dict | None, now: datetime, dep_name: str, lang: str = "fr",
             town: Commune | None = None) -> str:
    """What is happening: the official warning with its hours, and the storm that is passing. "" when nothing is."""
    if w is None and storm is None:
        return ""
    t = tr(lang)
    body, level, when = "", 1, t("En ce moment", "Right now")
    if w and w["items"]:
        first = w["items"][0]
        level = first["colour"] if first["on"] else 2
        when = when if first["on"] else t("À venir", "Coming up")
        fr, en = COLOUR[first["colour"]]
        head = t(f"Vigilance {fr} {_what(first, lang)}", f"{en} warning: {_what(first, lang)}")
        rest = "".join(f'<li><i class="v{it["colour"]}"></i>{escape(t(COLOUR[it["colour"]][0].capitalize(), COLOUR[it["colour"]][1]))} '
                       f'{escape(_what(it, lang))}, {escape(_spell(it, now, lang))}</li>' for it in w["items"][1:4])
        body = (f'<h2><i class="v{first["colour"]}"></i>{escape(head)}</h2><p>{escape(dep_name)}, '
                f'{escape(_spell(first, now, lang))}.</p>' + (f'<ul>{rest}</ul>' if rest else ""))
    elif w:
        body = (f'<h2><i class="v1"></i>{t("Aucune vigilance en cours", "No weather warning in force")}</h2>'
                f'<p>{escape(dep_name)}{t(" : rien de signalé par Météo-France pour aujourd’hui et demain.", ": nothing reported by Météo-France for today and tomorrow.")}</p>')
    src = ""
    if w:
        src = (f'<a class="st-src" href="{PREFIX}/alertes-meteo">{t("Météo-France, bulletin de", "Météo-France, bulletin of")} '
               f'{hour(w["issued"], lang)}</a>')
    return (f'<section class="st-now l{level}" aria-label="{when}"><div class="st-k">'
            f'<span>{when}</span>{src}</div>{body}{_storm_line(storm, lang, town)}</section>')


def _storm_line(storm: dict | None, lang: str, town: Commune | None) -> str:
    if not storm:
        return ""
    from .storm_pages import day_txt
    t = tr(lang)
    name = escape(storm["name"])
    near = (t(f"près {of_town(town.name)}", f"near {town.name}") if town else t("dans le département", "in the département"))
    if not storm["waiting"]:
        k, v = storm["rank"], f"{storm['kmh']:.0f} km/h"
        place = (t("la plus forte tempête", "the strongest storm") if k == 1 else
                 t(f"{ordinal(k, lang)} tempête la plus forte", f"the {ordinal(k, lang)} strongest storm"))
        line = (t(f"{v} {near}, {place} depuis {HISTORY_FROM.year}.", f"{v} {near}, {place} since {HISTORY_FROM.year}.")
                if k <= 20 else t(f"{v} {near} au plus fort.", f"{v} {near} at its strongest."))
        return f'<div class="st-storm"><b>{t("Tempête", "Storm")} {name}</b><p>{escape(line)}</p></div>'
    day = storm["day"]
    when = (t("demain matin", "tomorrow morning") if day >= notify.today() else t("dans la journée", "later today"))
    line = t(f"Quelle a été la plus forte rafale {near} ? Météo-France publie les mesures du {day_txt(day)} {when}.",
             f"How strong was the wind {near}? Météo-France publishes the measurements for {day_txt(day, 'en')} {when}.")
    form = notify.town_form(lang, town, day) if town and notify.offered(day) else ""
    return f'<div class="st-storm"><b>{t("Tempête", "Storm")} {name}</b><p>{escape(line)}</p>{form}</div>'


def ranking(storms: list[dict], storm: dict | None, place: str, lang: str, href) -> str:
    """The TOP strongest storms as bars, and the current one on its own line when it is waiting or lower down.
    place: "Le Havre" or "Seine-Maritime". href(day) → a page about that day, or ""."""
    from .storm_pages import short
    if not storms:
        return ""
    t = tr(lang)
    full = max(s["kmh"] for s in storms[:TOP])

    def row(i: int | str, s: dict, cls: str = "") -> str:
        d = date.fromisoformat(s["day"])
        label = (f'<b>{escape(s["name"])}</b><small>{short(d, lang)}</small>' if s["name"] else f'<b>{short(d, lang)}</b>')
        to = href(s["day"])
        inner = (f'<span class="st-n">{i}</span><span class="st-l">{label}</span><span class="st-v">{s["kmh"]:.0f}'
                 f'<small> km/h</small></span><span class="st-bar"><i style="width:{max(8, 100 * s["kmh"] / full):.0f}%"></i></span>')
        return f'<li class="{cls}">' + (f'<a href="{escape(to, quote=True)}">{inner}</a>' if to else f"<div>{inner}</div>") + "</li>"
    mine = storm["slug"] if storm else None
    rows = "".join(row(i, s, "on" if s["slug"] and s["slug"] == mine else "") for i, s in enumerate(storms[:TOP], 1))
    if storm and storm["waiting"]:
        when = t("mesures demain matin", "measured tomorrow") if storm["day"] >= notify.today() else \
            t("mesures dans la journée", "measured later today")
        rows += (f'<li class="wait"><div><span class="st-n">?</span><span class="st-l"><b>{escape(storm["name"])}</b>'
                 f'<small>{short(storm["day"], lang)}</small></span><span class="st-v"><small>{when}</small></span>'
                 f'<span class="st-bar"></span></div></li>')
    elif storm and storm["rank"] > TOP:
        rows += row(storm["rank"], storms[storm["rank"] - 1], "on gap")
    y = HISTORY_FROM.year
    return (f'<section class="st-rank"><h2>{escape(place)}{t("\u00a0: les plus fortes tempêtes depuis ", ": the strongest storms since ")}{y}</h2>'
            f'<ol>{rows}</ol><p class="fine">{t("La plus forte rafale mesurée par une station Météo-France, montagne exclue.", "The highest gust measured at a Météo-France station, mountains excluded.")}</p></section>')


def national_href(national: set[str], lang: str):
    return lambda day: link(day_path(day), lang) if day in national else ""
