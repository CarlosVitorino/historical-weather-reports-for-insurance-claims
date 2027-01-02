"""The top of a French storm page: what is happening now in the département (now_card), drawn by the shared block
(components/now.py) like the US and Belgian pages. This module turns Météo-France's bulletin into its rows:

* the storm that is passing and the official Météo-France warning with its hours, and what the bulletin expects (the
  highest gust or rain it names, its own text folded below). Republished, never a forecast of our own;
* what to do, after Météo-France's advice for that warning, and the way to our free check and report.
Its words: the "now." keys of i18n/<lang>.py.

sync_now() reads the latest bulletin every round of the storm sync (wind.start) into the meta table ("vig_now").
"""
import json
import logging
import re
from contextlib import closing
from datetime import date, datetime, timedelta

import requests

from ...components.now import Past, Place, Warn, card
from . import PREFIX, WORDS
from . import meteofrance as mf
from . import vigilance
from .places import remembered
from .storms import COMMUNES, Commune, stations_near
from .wind import HISTORY_FROM, PARIS, WindDB, lowland, storm_window

log = logging.getLogger("wxreport.markets.fr.live")
STALE_HOURS = 26            # Météo-France issues at least two bulletins a day: an older one is not "now"
ADVICE_URL = "https://vigilance.meteofrance.fr/fr/consequences-conseils"
OFFICIAL = "https://vigilance.meteofrance.fr/fr"
# What to do under an orange or red warning: our short wording of Météo-France's advice (ADVICE_URL, read 2027-01-01),
# "now.advice.<phenomenon>"; a red warning adds "now.advice.red" first and drops the lines it makes stronger.
ADVISED = {"1": "1", "2": "2", "3": "3", "4": "2", "5": "5", "8": "8", "9": "9"}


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


def advice(pid: str, colour: int, lang: str) -> tuple[str, ...]:
    if colour < 3 or pid not in ADVISED:
        return ()
    t = WORDS(lang)
    rows = t(f"now.advice.{ADVISED[pid]}").splitlines()
    if colour == 4:     # "stay at home" replaces "travel as little as possible" and "avoid travelling"
        stronger = {t("now.advice.1").splitlines()[0], t("now.advice.3").splitlines()[2]}
        rows = t("now.advice.red").splitlines() + [x for x in rows if x not in stronger]
    return tuple(rows[:4])


def bulletin_text(words: dict) -> str:
    """The bulletin's own text for one phenomenon, one paragraph a line (it stays in French)."""
    if not words.get("next"):
        return ""
    return (f"Déjà observé. {words['seen']}\n" if words.get("seen") else "") + words["next"]


def _warn(it: dict, texts: dict, lang: str) -> Warn:
    t = WORDS(lang)
    what = t(f"now.phen.{it['pid']}") if it["pid"] in vigilance.PHENOMENA else ""
    words = texts.get(it["pid"]) or {}
    facts = []
    v = expected(words.get("next", ""), it["pid"])
    if v:
        facts.append((t("now.expected_gusts") if it["pid"] == "1" else t("now.expected_rain"), t("now.up_to", v=v)))
    return Warn(it["pid"], it["pid"], it["colour"], t(f"now.warning.{it['colour']}", what=what),
                t("now.label", colour=t(f"now.colour.{it['colour']}"), what=what), it["begin"], it["end"],
                bulletin_text(words), "", tuple(facts), advice(it["pid"], it["colour"], lang))


def now_card(w: dict | None, storm: dict | None, now: datetime, dep_name: str, price: str, lang: str = "fr",
             town: Commune | None = None, picked: date | None = None, asked: bool = False) -> str:
    """The storm, the warning and its hours, what is expected, what to do, and our check. What the title says is the
    shared block's rule (components/now.py); here: a storm still under a wind warning today is passing right now
    (Past.live), else it has passed, dated by its own day, with its gusts or when they come out."""
    from . import check as fr_check
    from .storm_pages import day_txt, short
    t = WORDS(lang)
    today = now.astimezone(PARIS).date()
    items = w["items"] if w else []
    texts = w["texts"] if w else {}
    current = [i for i in items if i["on"] or i["begin"].astimezone(PARIS).date() <= today]     # in force, or later today
    blowing = any(i["pid"] == "1" for i in current)
    past = None
    if storm:
        waiting = storm["waiting"]
        live = waiting and storm["day"] == today and blowing
        if waiting:
            facts = ((t("now.measured_today"), t("now.out_tomorrow")) if storm["day"] >= today else
                     (t("now.measured_yesterday"), t("now.out_today")),)
        else:
            near = (of_town(town.name) if lang == "fr" else town.name) if town else ""
            facts = ((t("now.highest_gust_near", near=near) if town else t("now.highest_gust"), f"{storm['kmh']:.0f} km/h"),
                     (t("now.measured_on"), short(storm["day"], lang)))
        note = t(f"now.over.{storm['colour']}") if waiting and not live and w and not blowing else ""
        past = Past(t("now.storm", name=storm["name"]), storm["day"], facts, note, ready=not waiting, live=live)

    def hook(d: date | None, ready: bool):
        text = (t("now.photos") + " " + (t("now.ready") if ready else t("now.ready_tomorrow") if d >= today else t("now.ready_today"))
                if d else t("now.any_day"))
        return text, fr_check.path(lang) + (f"?date={d.isoformat()}" if d else ""), t("now.fine", price=price)

    return card(Place(
        lang, "Europe/Paris", dep_name, lambda x: hour(x, lang), lambda d: day_txt(d, lang).removesuffix(f" {today.year}"),
        t("now.source"), f"{PREFIX}/alertes-meteo", t("now.source_text"), t("now.read_more"), hook,
        lambda d: fr_check.box_form(lang, d), official=(t("now.official"), OFFICIAL), bulletin=True,
        text_lang="fr" if lang != "fr" else "", text=bulletin_text(texts.get("") or {}),
        advice_src=t("now.advice_src", url=ADVICE_URL), checked=w["issued"] if w else None,
        warns=[_warn(i, texts, lang) for i in items], past=past, picked=picked, asked=asked), now)
