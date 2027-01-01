"""The "right now" block that opens the US and Belgian storm pages, from the warnings we already collect (wxwarnings).

France decides for itself what the title says (markets/fr/live.py: Météo-France's bulletins say more, and its
measurements come out on another clock) and draws it with the same parts (shell, warn_list, advice_box, hook_box). Same
rules everywhere (founder, 2027-01-01):

* one subject in the title, and the line above it says when: an orange/red warning (US: a Warning) of today, else a
  storm that has just passed, dated by its own day, else the first warning, else none;
* whatever is not that subject stands apart below, under "right now" or "coming up";
* the official text unchanged, folded; short safety advice; always our free check and report;
* nothing about warnings when our last reading is too old (MAX_AGE), rather than an old one.
"""
import re
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from html import escape
from typing import Callable
from zoneinfo import ZoneInfo

MAX_AGE = timedelta(minutes=40)
RECENT = 3          # days a storm that has passed stays in the title
SERIOUS = 3         # orange and red; in the US, a Warning

# lang → text. Belgian French says "avertissement" (the RMI's word), not "vigilance".
TEXT = {
    "now": ("En ce moment", "Nu", "Right now"), "today": ("Aujourd’hui", "Vandaag", "Today"),
    "yesterday": ("Hier", "Gisteren", "Yesterday"), "coming": ("À venir", "Binnenkort", "Coming up"),
    "calm": ("Aucun avertissement en cours", "Geen waarschuwing van kracht", "No weather warning in force"),
    "do_now": ("Que faire maintenant", "Wat nu te doen", "What to do now"), "do": ("Que faire", "Wat te doen", "What to do"),
    "damage": ("Des dégâts chez vous\u00a0?", "Schade bij u?", "Damage at your home?"),
    "check": ("Vérifier mon adresse", "Mijn adres controleren", "Check my address"),
    "until": ("jusqu'à {b}", "tot {b}", "until {b}"), "from": ("de {a} à {b}", "van {a} tot {b}", "from {a} to {b}"),
    "on_day": ("{d}, {s}", "{d}, {s}", "{d}, {s}"), "tomorrow": ("demain", "morgen", "tomorrow"),
    "over": ("Terminé à {b}", "Afgelopen om {b}", "Ended at {b}"),
}
# What to do, by hazard (Belgium; the US follows weather.gov/safety: markets/us/live.py).
ADVICE = {
    "wind": [("Limitez vos déplacements", "Verplaats u zo weinig mogelijk", "Travel as little as possible"),
             ("Rentrez ou attachez ce que le vent peut emporter", "Haal binnen of maak vast wat kan wegwaaien", "Bring in or tie down what the wind can carry"),
             ("Attention aux chutes d'arbres et d'objets", "Let op voor vallende bomen en voorwerpen", "Watch for falling trees and objects"),
             ("Ne montez pas sur le toit", "Ga niet op het dak", "Do not go up on the roof")],
    "storm": [("Abritez-vous dans un bâtiment en dur", "Schuil in een stevig gebouw", "Go inside a sturdy building"),
              ("Éloignez-vous des fenêtres", "Blijf weg van de ramen", "Stay away from windows"),
              ("Ne vous abritez pas sous un arbre", "Schuil niet onder een boom", "Do not shelter under a tree")],
    "rain": [("Éloignez-vous des cours d'eau et des points bas", "Blijf weg van waterlopen en laaggelegen plaatsen", "Keep away from rivers and low ground"),
             ("Ne prenez jamais une route inondée", "Rijd nooit door een overstroomde weg", "Never walk or drive through flood water"),
             ("Ne descendez pas au sous-sol", "Ga niet naar de kelder", "Keep out of a flooded basement")],
    "snow": [("Limitez vos déplacements", "Verplaats u zo weinig mogelijk", "Travel as little as possible"),
             ("En voiture : couvertures, eau et de quoi manger", "In de auto: dekens, water en eten", "In the car: blankets, water and food"),
             ("Groupe électrogène : toujours dehors", "Stroomgenerator: altijd buiten", "Generator: always outdoors")],
    "coastal": [("Éloignez-vous de la côte et des digues", "Blijf weg van de kust en de dijken", "Keep away from the shore"),
                ("Ne prenez pas la mer", "Vaar niet uit", "Do not go out to sea")],
}
ADVICE["flood"] = ADVICE["rain"]


@dataclass(frozen=True)
class Warn:
    """One warning as a page says it. text: the issuer's own words, in the page's language when it gives them."""
    key: str            # hazard, and for the US the product: one row each
    haz: str
    level: int          # 2 yellow, 3 orange, 4 red
    title: str          # alone: "Orange warning: wind", "Tornado Warning"
    label: str          # in a list: "Orange: wind"
    start: datetime
    end: datetime | None
    text: str = ""
    url: str = ""
    facts: tuple = ()   # ((name, value), …)
    advice: tuple | list = ()


@dataclass(frozen=True)
class Past:
    """A storm that has passed here. ready: its measurements or reports are in, so the report can be ordered."""
    title: str
    day: date
    facts: tuple = ()
    note: str = ""
    ready: bool = True


@dataclass
class Place:
    """What the block needs to know about the page."""
    lang: str                                   # fr | nl | en
    tz: str
    name: str                                   # the area the warnings are for
    clock: Callable[[datetime], str]
    day: Callable[[date], str]                  # "1 January"
    source: str                                 # "RMI", "National Weather Service"
    source_href: str
    source_text: str                            # "RMI warnings, read at {t}"
    read_more: str                              # the folded official text's title
    hook: Callable[[date | None, bool], tuple[str, str, str]]   # (day, ready) → text, link, small print
    form: Callable[[date | None], str]          # the check's form, with a day filled in
    advise: bool = True                         # False on a page about a whole state or country
    advice_src: str = ""                        # HTML
    more: str = ""                              # HTML under the list
    checked: datetime | None = None
    warns: list[Warn] = field(default_factory=list)
    past: Past | None = None
    picked: date | None = None                  # the storm day the page shows below, and whether the visitor asked for it
    asked: bool = False


def when(s: str | None) -> datetime | None:
    return datetime.fromisoformat(s.replace("Z", "+00:00")) if s else None


def fresh(checked: str | None, now: datetime) -> datetime | None:
    """The time of our last reading, or None when it is too old to say anything about now."""
    t = when(checked)
    return t if t and now - t <= MAX_AGE else None


def up_to(text: str, unit: str) -> int | None:
    """The highest figure a text expects, in km/h or mm. None when it only gives a floor ("more than 100 km/h")."""
    if re.search(r">|more than|over \d|plus de|supérieur|meer dan|hoger dan|boven", text, re.I):
        return None
    found = [int(n) for n in re.findall(rf"(\d{{2,3}})\s*{unit}", text)]
    return max(found, default=None)


def warn_list(rows: list[tuple[int, str, str]]) -> str:
    """(level, name, hours) → one aligned row each."""
    items = "".join(f'<li><i class="v{lv}"></i><span>{escape(name)}</span><span>{escape(hours)}</span></li>' for lv, name, hours in rows)
    return f'<ul class="st-warn">{items}</ul>' if items else ""


def shell(level: int, kicker: str, src: str, head: str, facts: list[tuple[str, str]], advice: str, hook: str,
          below: list[tuple[str, str]], own: str) -> str:
    """The block's frame: title and facts, then advice and our check side by side, then what is not the title's
    subject (below: (heading, list)), then the official text."""
    tiles = ('<dl class="st-facts">' + "".join(f"<div><dt>{escape(k)}</dt><dd>{escape(v)}</dd></div>" for k, v in facts) + "</dl>"
             if facts else "")
    other = "".join(f'<div class="st-next"><h3>{escape(h)}</h3>{rows}</div>' for h, rows in below if rows)
    top = (f'<div class="st-k"><span>{escape(kicker)}</span>{src}</div><div class="st-cols"><div>{head}</div>{tiles}</div>'
           if head else "")                     # no reading and no storm: the offer alone
    return (f'<section class="st-now l{level}"{f" aria-label={chr(34)}{escape(kicker)}{chr(34)}" if kicker else ""}>{top}'
            f'<div class="st-cols st-boxes">{advice}{hook}</div>{other}{own}</section>')


def hook_box(title: str, text: str, fine: str, form: str = "", href: str = "", button: str = "") -> str:
    """The page's one offer. form: the check's own form, when the box has the full width and the day can be checked;
    else a button to the check."""
    action = form or f'<a class="btn btn-amber" href="{escape(href, quote=True)}">{escape(button)}</a>'
    return (f'<div class="st-hook" id="qc-box"><h3>{escape(title)}</h3><p>{escape(text)}</p><div>{action}'
            f'<p class="fine">{escape(fine)}</p></div></div>')


def advice_box(title: str, rows: list[str], source: str = "") -> str:
    fine = f'<p class="fine">{source}</p>' if source else ""
    return f'<div class="st-do"><h3>{escape(title)}</h3><ul>{"".join(f"<li>{escape(x)}</li>" for x in rows)}</ul>{fine}</div>'


def card(p: Place, now: datetime) -> str:
    i = ("fr", "nl", "en").index(p.lang)
    t = lambda key, **kw: TEXT[key][i].format(**kw)  # noqa: E731
    tz = ZoneInfo(p.tz)
    today = now.astimezone(tz).date()

    def moment(x: datetime) -> str:
        d = x.astimezone(tz).date()
        if d <= today:
            return p.clock(x)
        name = t("tomorrow") if d == today + timedelta(days=1) else p.day(d)
        return f"{name} {p.clock(x)}" if p.lang == "nl" else f"{p.clock(x)} {name}"

    def hours(w: Warn) -> str:
        if w.start <= now:
            return t("until", b=moment(w.end)) if w.end else ""
        a = w.start.astimezone(tz).date()
        if w.end and a > today and w.end.astimezone(tz).date() == a:
            d = t("tomorrow") if a == today + timedelta(days=1) else p.day(a)
            return t("on_day", d=d, s=t("from", a=p.clock(w.start), b=p.clock(w.end)))
        return t("from", a=moment(w.start), b=moment(w.end)) if w.end else moment(w.start)

    live = sorted((w for w in p.warns if not w.end or w.end > now), key=lambda w: (w.start > now, -w.level, w.start, w.key))
    today_ = [w for w in live if w.start.astimezone(tz).date() <= today]
    lead = next((w for w in sorted(today_, key=lambda w: (-w.level, w.start)) if w.level >= SERIOUS), None)
    past = p.past if p.past and not lead and (today - p.past.day).days <= RECENT else None
    if not lead and not past:
        lead = next(iter(live), None)
    facts: list = []
    if past:
        kicker = {0: t("today") + ", ", 1: t("yesterday") + ", "}.get((today - past.day).days, "") + p.day(past.day)
        head = f"<h2>{escape(past.title)}</h2>" + (f'<p class="st-w">{escape(past.note)}</p>' if past.note else "")
        level, facts = 0, list(past.facts)
    elif lead:
        on = lead.start <= now
        kicker = t("now") if on else t("today") if lead in today_ else t("coming")
        level = lead.level if on else 2
        h = hours(lead)
        head = f'<h2><i class="v{lead.level}"></i>{escape(lead.title)}</h2><p>{escape(p.name)}{", " + escape(h) if h else ""}</p>'
        facts = list(lead.facts)
    else:
        kicker, level = (t("now"), 1) if p.checked else ("", 0)
        head = f'<h2><i class="v1"></i>{t("calm")}</h2><p>{escape(p.name)}</p>' if p.checked else ""

    worst = {lead.key: lead.level} if lead else {}
    rest = []
    for w in live:
        if w is not lead and w.level > worst.get(w.key, 0):
            worst[w.key] = w.level
            rest.append(w)
    rows = lambda ws: warn_list([(w.level, w.label, hours(w)) for w in ws])  # noqa: E731
    also = rows([w for w in rest if w.start <= now])
    if lead and lead.start <= now:          # all in force now: one list under the title, as the line above says
        head, also = head + also, ""
    below = [(t("now"), also), (t("coming"), rows([w for w in rest if w.start > now]))]
    advised = lead if lead and lead.level >= SERIOUS else None
    advice = (advice_box(t("do_now") if advised.start <= now else t("do"), [a[i] for a in advised.advice][:4], p.advice_src)
              if advised and p.advise and advised.advice else "")
    day, ready = (past.day, past.ready) if past else (today, False) if advised and advised.start <= now else (None, True)
    told = lead or next(iter(live), None)
    own = ""
    if told and told.text:
        link = f'<p><a href="{escape(told.url, quote=True)}" rel="noopener">{escape(p.source)}</a></p>' if told.url else ""
        own = f'<details class="st-own"><summary>{escape(p.read_more)}</summary><div><p>{escape(told.text)}</p>{link}</div></details>'
    src = f'<a class="st-src" href="{escape(p.source_href, quote=True)}">{escape(p.source_text.format(t=p.clock(p.checked)))}</a>' if p.checked else ""
    return shell(level, kicker, src, head, facts, advice, _hook(p, t, day, ready, beside=bool(advice)), below, p.more + own)


def form_day(subject: date | None, picked: date | None, asked: bool) -> date | None:
    """The date the form opens with: the day the visitor asked for, else the block's subject, else the day shown below."""
    return picked if asked and picked else subject or picked


def _hook(p: Place, t, day: date | None, ready: bool, beside: bool) -> str:
    text, href, fine = p.hook(day, ready)
    return hook_box(t("damage"), text, fine, "" if beside or not ready else p.form(form_day(day, p.picked, p.asked)), href, t("check"))


def merge(rows: list[dict], key: Callable[[dict], tuple], now: datetime) -> list[dict]:
    """A whole state or country: the same warning in several areas is one row, over all their hours. Those in force
    and those still to come stay apart."""
    out: dict = {}
    for r in rows:
        k = (*key(r), (when(r["onset"]) or now) <= now)
        if k not in out:
            out[k] = r | {"areas": [r["area"]]}
            continue
        m = out[k]
        m["areas"].append(r["area"])
        m["text"], m["loc"] = "", {}        # one area's own text would not hold for the others
        m["onset"] = min(m["onset"] or "", r["onset"] or "")
        m["ends"] = max(m["ends"] or "9", r["ends"] or "9")
    return [m | {"ends": None if m["ends"] and m["ends"] == "9" else m["ends"]} for m in out.values()]


def utcnow() -> datetime:
    return datetime.now(timezone.utc)
