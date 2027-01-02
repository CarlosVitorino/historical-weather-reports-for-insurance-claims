"""What is happening now on the Belgian storm pages: the RMI's warnings for the province (from MeteoAlarm, already
collected by wxwarnings) and the last storm its stations measured. The block itself: components/now.py. Its words:
the "now." keys of i18n/<lang>.py."""
from datetime import date, datetime

from ... import warnings_page
from ...components import WORDS as COMPONENT_WORDS
from ...components.now import MAX_AGE, RECENT, Past, Place, Warn, card, fresh, merge, up_to, when  # noqa: F401
from . import TZ, WORDS, check as be_check, lang_of
from .fmt import BRUSSELS, Fmt
from .storms import Day, Town, TownDay

# MeteoAlarm areas: the provinces (Brussels is in Brabant) and the coast. Their names: "now.zone.<area>".
COAST = "BE801"
ZONES = {
    "BE001": ("Arlon", "Bastogne"), "BE002": ("Antwerp", "Mechelen", "Turnhout"),
    "BE003": ("Ghent", "Aalst", "Sint-Niklaas", "Dendermonde"), "BE004": ("Brussels", "Leuven", "Vilvoorde", "Wavre"),
    "BE005": ("Charleroi", "Mons", "La Louvière", "Tournai", "Mouscron"), "BE006": ("Namur", "Dinant"),
    "BE007": ("Hasselt", "Genk", "Sint-Truiden"), "BE008": ("Liège", "Seraing", "Verviers", "Eupen"),
    "BE009": ("Bruges", "Kortrijk", "Ostend", "Roeselare", "Ypres", "Knokke-Heist"), COAST: ("Ostend", "Knokke-Heist")}
HAZARDS = ("wind", "rain", "storm", "snow", "cold", "heat", "flood", "coastal", "fog")
ADVISED = {"wind": "wind", "storm": "storm", "rain": "rain", "flood": "rain", "snow": "snow", "coastal": "coastal"}


def locale(lang: str) -> str:
    """The shared components' words: Belgian French says "avertissement" (the RMI's word), not "vigilance"."""
    return "fr-BE" if lang_of(lang) == "fr" else lang_of(lang)


def zones_of(town: Town) -> list[str]:
    return [z for z, towns in ZONES.items() if town.en in towns]


def _title(r: dict, lang: str) -> str:
    t = WORDS(lang)
    warning = t(f"now.warning.{r['level']}")
    return t("now.warning_of", warning=warning, what=t(f"now.haz.{r['haz']}")) if r["haz"] in HAZARDS else warning


def _warn(r: dict, lang: str, now: datetime, areas: bool) -> Warn:
    t, f = WORDS(lang), Fmt(lang)
    own = (r.get("loc") or {}).get(lang) or {}
    label = t("now.label", colour=t(f"now.colour.{r['level']}"), what=t(f"now.haz.{r['haz'] if r['haz'] in HAZARDS else 'other'}"))
    if areas:
        names = list(dict.fromkeys(t(f"now.zone.{z}") for z in r["zones_all"] if z in ZONES))
        label += f" ({', '.join(names)})" if len(names) < 6 else ""
    facts = []
    if r["haz"] in ("wind", "storm") and (v := up_to(r["text"], "km/h")):
        facts.append((t("now.expected_gusts"), t("now.up_to", v=f.kmh_value(v))))
    advice = tuple(t(f"now.advice.{ADVISED[r['haz']]}").splitlines()) if r["haz"] in ADVISED else ()
    return Warn(r["haz"], r["haz"], r["level"], _title(r, lang), label, when(r["onset"]) or now, when(r["ends"]),
                own.get("text") or r["text"], own.get("url") or r["url"], tuple(facts), advice)


def now_card(state: dict, days: list[Day], lang: str, price: str, now: datetime, town: Town | None = None,
             tds: list[TownDay] | None = None, asked: str | None = None) -> str:
    """The block for a town, or for the whole country on the index. state: wxwarnings' state."""
    t, f = WORDS(lang), Fmt(lang)
    today = now.astimezone(BRUSSELS).date()
    eu = state.get("eu") or {}
    checked = fresh(eu.get("checked"), now) if (eu.get("countries") or {}).get("BE") == "ok" else None
    mine = zones_of(town) if town else list(ZONES)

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
        said = t("now.out_tomorrow") if over_day == today else t("now.out_today")
        past = Past(_title(over, lang), over_day, ((t("now.measured_gusts"), said),),
                    COMPONENT_WORDS(locale(lang))("now.over", b=f.time(when(over["ends"]))), False)
    elif newest:
        top = (newest.top or newest.nearest) if town else newest.top
        name = (newest.day if town else newest).name
        past = Past(t("now.storm", name=name) if name else t("now.gale"), day,
                    ((t("now.highest_gust"), f.kmh_value(round(top["kmh"]))), (t("now.station"), top["name"])))

    def hook(d: date | None, ready: bool):
        text = (t("now.photos") + " " + (t("now.ready") if ready else t("now.ready_tomorrow") if d >= today else t("now.ready_today"))
                if d else t("now.any_day"))
        return text, be_check.path(lang) + (f"?date={d.isoformat()}" if d and d < today else ""), t("now.fine", price=price)

    place = Place(
        locale(lang), TZ, t(f"now.zone.{mine[0]}") if town else t("now.area.parts") if active else t("now.area.all"), f.time,
        lambda d: f.date(d).removesuffix(f" {d.year}"), t("now.source"), warnings_page.home_path(lang, "be"),
        t("now.source_text"), t("now.read_more"), hook, lambda d: be_check.box_form(lang, d, town.name(lang) if town else ""),
        official=(t("now.official"), t("now.official_href")),
        advise=bool(town), checked=checked, warns=[_warn(r, lang, now, not town) for r in active], past=past,
        picked=next((x.day.day for x in tds or [] if x.day.day.isoformat() == asked), tds[0].day.day if tds else None), asked=bool(asked))
    return card(place, now)
