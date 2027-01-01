"""The top of a French storm page: what is happening now in the département, in one block (now_card).

* The storm that is passing and the official Météo-France warning with its hours, and what the bulletin expects (the
  highest gust or rain it names, its own text folded below). Republished, never a forecast of our own.
* What to do, after Météo-France's advice for that warning, and the way to our free check and report.

sync_now() reads the latest bulletin every round of the storm sync (wind.start) into the meta table ("vig_now").
"""
import json
import logging
import re
from contextlib import closing
from datetime import date, datetime, timedelta
from html import escape

import requests

from . import PREFIX, tr
from . import meteofrance as mf
from . import notify, vigilance
from .places import remembered
from .storms import COMMUNES, Commune, stations_near
from .wind import HISTORY_FROM, PARIS, WindDB, lowland, storm_window

log = logging.getLogger("wxreport.markets.fr.live")
STALE_HOURS = 26            # Météo-France issues at least two bulletins a day: an older one is not "now"
PHENOMENA_EN = {"1": "violent wind", "2": "rain and flooding", "3": "thunderstorms", "4": "river flooding",
                "5": "snow and ice", "6": "heatwave", "7": "extreme cold", "8": "avalanches", "9": "coastal flooding"}
ADVICE_URL = "https://vigilance.meteofrance.fr/fr/consequences-conseils"
# What to do under an orange or red warning: our short wording of Météo-France's advice (ADVICE_URL, read 2027-01-01).
ADVICE = {
    "1": [("Limitez vos déplacements", "Travel as little as possible"),
          ("Rentrez ou attachez ce que le vent peut emporter", "Bring in or tie down what the wind can carry"),
          ("Attention aux chutes d'arbres et d'objets", "Watch for falling trees and objects"),
          ("Ne montez pas sur le toit", "Do not go up on the roof")],
    "2": [("Éloignez-vous des cours d'eau et des points bas", "Keep away from rivers and low ground"),
          ("Ne prenez jamais une route inondée", "Never drive into a flooded road"),
          ("Ne descendez pas au sous-sol", "Do not go down to the basement"),
          ("Mettez vos biens hors d'eau", "Move your belongings above the water")],
    "3": [("Abritez-vous dans un bâtiment en dur", "Shelter in a solid building"),
          ("Éloignez-vous des arbres et des cours d'eau", "Keep away from trees and rivers"),
          ("Évitez de vous déplacer", "Avoid travelling"),
          ("Évitez le téléphone et les appareils électriques", "Avoid the phone and electrical appliances")],
    "5": [("Limitez vos déplacements", "Travel as little as possible"),
          ("Sur la route : équipements spéciaux, vivres et couvertures", "On the road: winter equipment, food and blankets"),
          ("Groupe électrogène : toujours dehors", "Generator: always outdoors")],
    "8": [("Ne sortez pas en montagne", "Do not go out in the mountains"),
          ("Respectez les consignes des stations", "Follow the ski resorts' safety rules")],
    "9": [("Éloignez-vous des côtes et des estuaires", "Keep away from the coast and estuaries"),
          ("Ne prenez pas la mer", "Do not go out to sea"),
          ("Protégez ce qui peut être inondé", "Protect what could be flooded")]}
ADVICE["4"] = ADVICE["2"]
RED = [("Restez chez vous", "Stay at home"), ("N'utilisez pas votre voiture", "Do not use your car")]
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


def read_texts(doc: dict) -> dict:
    """{dep: {phenomenon: {"next": what is expected, "seen": what was observed}, "": {"next": the situation}}}: the
    département bulletins' own words, unchanged."""
    out: dict[str, dict] = {}
    for b in doc["product"].get("text_bloc_items", []):
        if b.get("bloc_id") != "BULLETIN_DEPARTEMENTAL":
            continue
        for g in b.get("bloc_items", []):
            for item in g.get("text_items", []):
                for term in item.get("term_items", []):
                    for sub in term.get("subdivision_text", []):
                        title, text = sub.get("bold_text", ""), "\n".join(x.strip() for x in sub.get("text", []) if x.strip())
                        key = ("next" if title.startswith(("Évolution", "Situation générale")) else
                               "seen" if title.startswith("Observations") and re.search(r"\d", text) else "")
                        if key and text and g["id"] in ("DEP_SUIVI", "DEP_SITUATION"):
                            mine = out.setdefault(b["domain_id"], {}).setdefault(item.get("hazard_code") or "", {})
                            mine[key] = (mine[key] + "\n" if key in mine else "") + text
    return out


def fetch(folder: str) -> dict:
    """One bulletin: its warnings, and its texts when that file can be read."""
    def get(name):
        r = requests.get(f"{folder}/{name}.json", timeout=60, headers={"User-Agent": mf.USER_AGENT})
        r.raise_for_status()
        return r.json()
    b = read_bulletin(get("CDP_CARTE_EXTERNE"))
    try:
        b["texts"] = read_texts(get("CDP_TEXTES_VIGILANCE"))
    except (requests.RequestException, ValueError, KeyError) as e:
        log.warning("bulletin texts: %s", e)
    return b


def expected(text: str, pid: str) -> str:
    """The highest gust (km/h) or rain total (mm) a bulletin expects, or "". Only from sentences about gusts or totals."""
    word, unit = {"1": ("rafale", "km/h"), "2": ("cumul", "mm")}.get(pid, ("", ""))
    if not word:
        return ""
    found = [int(n) for part in re.split(r"(?<=\.)\s|\n", text) if word in part.lower()
             for n in re.findall(rf"(\d{{2,3}})\s*{unit}", part)]
    return f"{max(found)} {unit}" if found else ""


def sync_now(db: WindDB) -> None:
    """Keep the latest bulletin. Just after midnight the day has none yet: yesterday's last one covers it."""
    today = datetime.now(PARIS).date()
    dirs = vigilance._bulletin_dirs(today) or vigilance._bulletin_dirs(today - timedelta(days=1))
    if not dirs or db.get_meta("vig_now_url") == dirs[-1]:
        return
    db.set_meta("vig_now", json.dumps(fetch(dirs[-1])))
    db.set_meta("vig_now_url", dirs[-1])


def warnings_now(db: WindDB, dep: str, now: datetime) -> dict | None:
    """{"issued", "texts", "items": [{pid, colour, begin, end, on}]}: in force first, then announced, highest colour first.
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
    return {"issued": issued, "texts": b.get("texts", {}).get(dep, {}),
            "items": sorted(items, key=lambda x: (not x["on"], -x["colour"], x["begin"], x["pid"]))}


# -- the measurements ------------------------------------------------------------------------------------------------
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


def town_days(db: WindDB, town: Commune) -> list[dict]:
    """The same near a town: the lowland stations within its radius."""
    def build():
        return _daily_top(db, [s["num"] for s in stations_near(db, {town.insee: town}).get(town.insee, [])
                               if lowland(s["num"], s["alt"])])
    return remembered(("town tops", str(db.path), db.get_meta("synced"), town.insee), build)


def passing(db: WindDB, dep: str, today: date, days: list[dict]) -> dict | None:
    """The named storm of the moment here: {name, day, waiting, colour or kmh}. waiting: the département was under an orange or
    red wind warning on a day whose measurements are not out yet. None when it did not concern this place.
    days: dep_days or town_days."""
    now = storm_window(today)
    if not now:
        return None
    _, name, first, last = now
    warned = {k: v[dep] for k, v in db.warned(first.isoformat(), min(last, today).isoformat()).items() if dep in v}
    if warned and (db.last_day() or "") < max(warned):
        return {"name": name, "day": date.fromisoformat(max(warned)), "waiting": True,
                "colour": warned[max(warned)]}
    hit = max((d for d in days if first.isoformat() <= d["day"] <= last.isoformat()), key=lambda d: d["kmh"], default=None)
    if hit and (warned or hit["kmh"] >= 90):
        return {"name": name, "day": date.fromisoformat(hit["day"]), "waiting": False, "kmh": hit["kmh"]}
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


def _hook(storm: dict | None, on: bool, today: date, price: str, lang: str) -> str:
    """Damage at home? To the free check, on the storm's day."""
    from . import check as fr_check
    t = tr(lang)
    day = storm["day"] if storm else today if on else None
    photos = t("Prenez des photos avant de réparer et prévenez votre assureur sous 5 jours ouvrés. ",
               "Take photos before you repair, and tell your insurer within 5 working days. ")
    if day and (not storm or storm["waiting"]):
        text = photos + (t("Le relevé des mesures d'aujourd'hui près de chez vous sera prêt demain matin.",
                           "The report of today's measurements near you will be ready tomorrow morning.") if day >= today else
                         t("Le relevé des mesures d'hier près de chez vous sera prêt dans la journée.",
                           "The report of yesterday's measurements near you will be ready later today."))
    elif day:
        text = photos + t("Le relevé des rafales mesurées près de chez vous est disponible.",
                          "The report of the gusts measured near you is ready.")
    else:
        text = t("Voyez si une tempête a touché votre adresse, à la date de votre choix.",
                 "See whether a storm reached your address, on any date.")
    href = fr_check.path(lang) + (f"?date={day.isoformat()}" if day else "")
    return (f'<div class="st-hook"><h3>{t("Des dégâts chez vous\u00a0?", "Damage at your home?")}</h3><p>{text}</p>'
            f'<div><a class="btn btn-amber" href="{href}">{t("Vérifier mon adresse", "Check my address")}</a>'
            f'<p class="fine">{t(f"Vérification gratuite. Relevé PDF\u00a0: {price}.", f"Free check. PDF report: {price}.")}</p></div></div>')


def _advice(it: dict | None, lang: str) -> str:
    if not it or it["colour"] < 3 or it["pid"] not in ADVICE:
        return ""
    t = tr(lang)
    rows = ((RED if it["colour"] == 4 else []) + [x for x in ADVICE[it["pid"]] if it["colour"] < 4 or x not in (
        ADVICE["1"][0], ADVICE["3"][2])])[:4]
    items = "".join(f"<li>{escape(t(fr, en))}</li>" for fr, en in rows)
    return (f'<div class="st-do"><h3>{t("Que faire maintenant", "What to do now") if it["on"] else t("Que faire", "What to do")}</h3><ul>{items}</ul>'
            f'<p class="fine">{t("D’après les", "Based on")} <a href="{ADVICE_URL}" rel="noopener">{t("conseils de Météo-France", "Météo-France’s advice")}</a></p></div>')


def _warnings(items: list[dict], now: datetime, lang: str) -> str:
    """One row a hazard: name, then hours. A hazard comes back only when it gets worse."""
    t = tr(lang)
    rows, worst = "", {}
    for it in items:
        if worst.get(it["pid"], 0) >= it["colour"]:
            continue
        worst[it["pid"]] = it["colour"]
        name = f"{t(*COLOUR[it['colour']]).capitalize()}{t(chr(160) + ':', ':')} {_what(it, lang)}"
        rows += (f'<li><i class="v{it["colour"]}"></i><span>{escape(name)}</span>'
                 f'<span>{escape(_spell(it, now, lang))}</span></li>')
    return f'<ul class="st-warn">{rows}</ul>' if rows else ""


def now_card(w: dict | None, storm: dict | None, now: datetime, dep_name: str, price: str, lang: str = "fr",
             town: Commune | None = None) -> str:
    """The storm, the warning and its hours, what is expected, what to do, and our check. Always there, shorter when
    nothing is happening. One subject in the title, and the line above it says when:

    * a storm still under a wind warning: "right now" (or "today" before it starts), with today's warnings;
    * else another orange or red warning in force;
    * else a storm that has passed, dated by its own day, with its gusts or when they come out;
    * else the first warning, or none.
    Whatever is not the title's subject stands apart below, under "right now" or "coming up"."""
    from .storm_pages import day_txt, short
    t = tr(lang)
    today = now.astimezone(PARIS).date()
    items = w["items"] if w else []
    current = [i for i in items if i["on"] or i["begin"].astimezone(PARIS).date() <= today]     # in force, or later today
    first = items[0] if items else None
    waiting = bool(storm and storm["waiting"])
    active = waiting and storm["day"] == today and any(i["pid"] == "1" for i in current)
    past = storm if storm and not active and not (first and first["on"] and first["colour"] > 2) else None
    right_now, coming = t("En ce moment", "Right now"), t("À venir", "Coming up")
    calm = t("Aucune vigilance en cours", "No weather warning in force")
    place = escape(dep_name)
    title = f"<h2>{escape(t('Tempête', 'Storm'))} {escape(storm['name'])}</h2>" if storm else ""
    if active:
        kicker = right_now if first["on"] else t("Aujourd’hui", "Today")
        lead, head, mine = first, title + _warnings(current, now, lang), current
    elif past:
        d = past["day"]
        kicker = {0: t("Aujourd’hui, ", "Today, "), 1: t("Hier, ", "Yesterday, ")}.get((today - d).days, "") + day_txt(d, lang).removesuffix(f" {today.year}")
        over = ""
        if waiting and w and not any(i["pid"] == "1" for i in current):
            fr, en = COLOUR[past["colour"]]
            over = f'<p class="st-w">{t(f"La vigilance {fr} vent violent est terminée", f"The {en.lower()} wind warning is over")}</p>'
        lead, head, mine = None, title + over, []
    elif first:
        kicker = right_now if first["on"] else coming
        fr, en = COLOUR[first["colour"]]
        mine = [i for i in items if i["on"] == first["on"]]
        lead = first
        head = (f'<h2><i class="v{first["colour"]}"></i>{escape(t(f"Vigilance {fr} {_what(first, lang)}", f"{en} warning: {_what(first, lang)}"))}</h2>'
                f'<p>{place}, {escape(_spell(first, now, lang))}</p>'
                + _warnings([i for i in mine if i["pid"] != first["pid"]], now, lang))
    else:
        kicker, lead, mine = right_now, None, []
        head = f'<h2><i class="v1"></i>{calm}</h2><p>{place}</p>' if w else ""

    texts = w["texts"] if w else {}
    words = (texts.get(lead["pid"]) if lead else None) or (texts.get("") if items or storm else None) or {}
    facts = []
    if lead and lead["pid"] in texts:
        v = expected(words.get("next", ""), lead["pid"])
        if v:
            facts.append((t("Rafales attendues", "Expected gusts") if lead["pid"] == "1" else t("Pluie attendue", "Expected rain"),
                          t(f"jusqu'à {v}", f"up to {v}")))
    if waiting and (active or past):
        facts.append((t("Rafales mesurées aujourd’hui", "Gusts measured today"), t("publiées demain matin", "out tomorrow morning"))
                     if storm["day"] >= today else
                     (t("Rafales mesurées hier", "Gusts measured yesterday"), t("publiées dans la journée", "out later today")))
    elif past:
        facts += [(t("Plus forte rafale", "Highest gust") + (t(f" près {of_town(town.name)}", f" near {town.name}") if town else ""),
                   f"{past['kmh']:.0f} km/h"), (t("Mesurée le", "Measured on"), short(past["day"], lang))]
    tiles = ('<dl class="st-facts">' + "".join(f"<div><dt>{escape(k)}</dt><dd>{escape(v)}</dd></div>" for k, v in facts) + "</dl>"
             if facts else "")

    rest = [i for i in items if i not in mine]
    covered = {i["pid"]: i["colour"] for i in reversed(mine)}
    rest = [i for i in rest if i["colour"] > covered.get(i["pid"], 0)]
    other = "".join(f'<div class="st-next"><h3>{label}</h3>{_warnings(rows, now, lang)}</div>' for label, rows in (
        (right_now, [i for i in rest if i["on"]]), (coming, [i for i in rest if not i["on"]])) if rows)
    own = ""
    if words.get("next"):
        seen_txt = f'<p><b>Déjà observé.</b> {escape(words["seen"])}</p>' if words.get("seen") else ""
        own = (f'<details class="st-own"><summary>{t("Lire le bulletin de Météo-France", "Read Météo-France’s bulletin (in French)")}</summary>'
               f'<div lang="fr">{seen_txt}{"".join(f"<p>{escape(x)}</p>" for x in words["next"].splitlines())}</div></details>')
    src = (f'<a class="st-src" href="{PREFIX}/alertes-meteo">{t("Météo-France, bulletin de", "Météo-France, bulletin of")} '
           f'{hour(w["issued"], lang)}</a>') if w else ""
    level = 0 if past else 1 if not lead else lead["colour"] if lead["on"] else 2
    advised = lead or next((i for i in items if i["colour"] > 2), None)
    alert = bool(lead and lead["on"] and lead["colour"] > 2)
    return (f'<section class="st-now l{level}" aria-label="{escape(kicker)}"><div class="st-k"><span>{escape(kicker)}</span>{src}</div>'
            f'<div class="st-cols"><div>{head}</div>{tiles}</div>'
            f'<div class="st-cols st-boxes">{_advice(advised, lang)}{_hook(storm if active or past else None, alert, today, price, lang)}</div>'
            f'{other}{own}</section>')
