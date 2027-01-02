"""The "right now" block that opens every storm page, in the three countries (card). The country turns its own source
into Warn and Past rows and fills in a Place: markets/us/live.py (NWS alerts), markets/be/live.py (RMI warnings, via
MeteoAlarm), markets/fr/live.py (Météo-France's bulletin). This module decides what the block says, the same way
everywhere (founder, 2027-01-01):

* one subject in the title, and the line above it says when: a storm passing right now under its warning (Place.past
  with live), else an orange/red warning (US: a Warning) of today, else a storm that has just passed, dated by its own
  day, else the first warning, else none;
* whatever is not that subject stands apart below, under "right now" or "coming up";
* the official text unchanged, folded; short safety advice; always our free check and report;
* nothing about warnings when our last reading is too old (the country's fresh()), rather than an old one;
* "no warning" is said of our own reading, dated, with the official page beside it: a warning can be issued minutes
  after we read the feed (review, 2027-01-02). Every time the block gives carries its date, because search snippets
  and AI answers quote it later; the block is data-nosnippet.

Where the countries differ a little, Place takes an option (bulletin, text_lang, advice_src, more), not a copy.
"""
import re
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from html import escape
from typing import Callable
from zoneinfo import ZoneInfo

from . import WORDS

MAX_AGE = timedelta(minutes=40)
RECENT = 3          # days a storm that has passed stays in the title
SERIOUS = 3         # orange and red; in the US, a Warning


@dataclass(frozen=True)
class Warn:
    """One warning as a page says it. text: the issuer's own words, in the page's language when it gives them (one
    paragraph a line)."""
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
    advice: tuple = ()  # what to do, in the page's language, most important first


@dataclass(frozen=True)
class Past:
    """A storm that has passed here. ready: its measurements or reports are in, so the report can be ordered.
    live: it is still blowing today under its warning: it takes the title, with today's warnings listed under it."""
    title: str
    day: date
    facts: tuple = ()
    note: str = ""
    ready: bool = True
    live: bool = False


@dataclass
class Place:
    """What the block needs to know about the page."""
    locale: str                                 # fr | fr-BE | nl | en: the components' words (components/i18n)
    tz: str
    name: str                                   # the area the warnings are for
    clock: Callable[[datetime], str]
    day: Callable[[date], str]                  # "1 January"
    source: str                                 # the link under an official text: "Full text from the NWS"
    source_href: str                            # our warnings page
    source_text: str                            # "National Weather Service, checked {t}"; t: when, with its date
    read_more: str                              # the folded official text's title
    hook: Callable[[date | None, bool], tuple[str, str, str]]   # (day, ready) → text, link, small print
    form: Callable[[date | None], str]          # the check's form, with a day filled in
    official: tuple[str, str] = ("", "")        # (name, link) of the issuer's own live page, said beside "no warning"
    bulletin: bool = False                      # the source is a bulletin the issuer dates, not a feed we read
    text_lang: str = ""                         # the official text's language when the page's is another
    text: str = ""                              # the issuer's general text, when no warning carries its own
    advise: bool = True                         # False on a page about a whole state or country
    advice_src: str = ""                        # HTML
    more: str = ""                              # HTML under the list
    checked: datetime | None = None             # our last reading, or the bulletin's time; None: too old to say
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
    label = f' aria-label="{escape(kicker)}"' if kicker else ""
    return (f'<section class="st-now l{level}"{label} data-nosnippet>{top}'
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
    t = WORDS(p.locale)
    tz = ZoneInfo(p.tz)
    today = now.astimezone(tz).date()

    def day_name(d: date) -> str:
        return t("now.tomorrow") if d == today + timedelta(days=1) else p.day(d)

    def moment(x: datetime) -> str:
        local = x.astimezone(tz)
        d = local.date()
        if local.hour == 0 and local.minute == 0 and d > today:     # the end of a day: midnight, not "0 h tomorrow"
            return t("now.midnight") if d == today + timedelta(days=1) else t("now.midnight_tomorrow")
        return p.clock(x) if d <= today else t("now.at", c=p.clock(x), d=day_name(d))

    def hours(w: Warn) -> str:
        if w.start <= now:
            return t("now.until", b=moment(w.end)) if w.end else ""
        a = w.start.astimezone(tz).date()
        if w.end and a > today and w.end.astimezone(tz).date() == a:
            return t("now.on_day", d=day_name(a), s=t("now.from", a=p.clock(w.start), b=p.clock(w.end)))
        return t("now.from", a=moment(w.start), b=moment(w.end)) if w.end else moment(w.start)

    def stamp(x: datetime) -> dict:
        return {"c": p.clock(x), "d": p.day(x.astimezone(tz).date())}

    live = sorted((w for w in p.warns if not w.end or w.end > now), key=lambda w: (w.start > now, -w.level, w.start, w.key))
    today_ = [w for w in live if w.start.astimezone(tz).date() <= today]
    lead = next((w for w in sorted(today_, key=lambda w: (-w.level, w.start)) if w.level >= SERIOUS), None)
    storm = p.past if p.past and p.past.live and today_ else None
    if storm and not lead:
        lead = today_[0]
    past = p.past if p.past and not storm and not lead and (today - p.past.day).days <= RECENT else None
    if not lead and not past:
        lead = next(iter(live), None)
    rows = lambda ws: warn_list([(w.level, w.label, hours(w)) for w in ws])  # noqa: E731

    def once(ws: list[Warn]) -> list[Warn]:
        """A hazard comes back in a list only when it gets worse."""
        seen: dict = {}
        return [w for w in ws if w.level > seen.get(w.key, 0) and not seen.update({w.key: w.level})]
    facts: list = []
    mine = [lead] if lead else []
    if storm:
        on = lead.start <= now
        kicker, level, mine = t("now.now") if on else t("now.today"), lead.level if on else 2, today_
        note = f'<p class="st-w">{escape(storm.note)}</p>' if storm.note else ""
        head = f"<h2>{escape(storm.title)}</h2>{note}" + rows(once(today_))
        facts = list(lead.facts) + list(storm.facts)
    elif past:
        ago = {0: t("now.today"), 1: t("now.yesterday")}.get((today - past.day).days)
        kicker = t("now.kicker_day", w=ago, d=p.day(past.day)) if ago else p.day(past.day)
        head = f"<h2>{escape(past.title)}</h2>" + (f'<p class="st-w">{escape(past.note)}</p>' if past.note else "")
        level, facts = 0, list(past.facts)
    elif lead:
        on = lead.start <= now
        kicker = t("now.now") if on else t("now.today") if lead in today_ else t("now.coming")
        level = lead.level if on else 2
        h = hours(lead)
        head = f'<h2><i class="v{lead.level}"></i>{escape(lead.title)}</h2><p>{escape(p.name)}{", " + escape(h) if h else ""}</p>'
        facts = list(lead.facts)
    elif p.checked:
        kicker, level = t("now.now"), 1
        calm = t("now.calm_bulletin" if p.bulletin else "now.calm_check", c=p.clock(p.checked))
        name, href = p.official
        src = f'<a href="{escape(href, quote=True)}" rel="noopener">{escape(name)}</a>' if href else ""
        live_line = f'<p class="st-w">{t("now.live", src=src)}</p>' if src else ""
        head = f'<h2><i class="v1"></i>{escape(calm)}</h2><p>{escape(p.name)}</p>{live_line}'
    else:
        kicker, level, head = "", 0, ""

    worst = {w.key: w.level for w in reversed(mine)}
    rest = []
    for w in live:
        if w not in mine and w.level > worst.get(w.key, 0):
            worst[w.key] = w.level
            rest.append(w)
    also = rows([w for w in rest if w.start <= now])
    if lead and not storm and lead.start <= now:     # all in force now: one list under the title, as the line above says
        head, also = head + also, ""
    below = [(t("now.now"), also), (t("now.coming"), rows([w for w in rest if w.start > now]))]
    advised = lead if lead and lead.level >= SERIOUS else None
    advice = (advice_box(t("now.do_now") if advised.start <= now else t("now.do"), list(advised.advice)[:4], p.advice_src)
              if advised and p.advise and advised.advice else "")
    subject = storm or past
    day, ready = (subject.day, subject.ready) if subject else (today, False) if advised and advised.start <= now else (None, True)
    told = lead or next(iter(live), None)
    words = (told.text if told else "") or (p.text if live or subject else "")
    own = ""
    if words:
        link = (f'<p><a href="{escape(told.url, quote=True)}" rel="noopener">{escape(p.source)}</a></p>'
                if told and told.url and told.text else "")
        lang = f' lang="{p.text_lang}"' if p.text_lang else ""
        paras = "".join(f"<p>{escape(x)}</p>" for x in words.splitlines() if x.strip())
        own = f'<details class="st-own"><summary>{escape(p.read_more)}</summary><div{lang}>{paras}{link}</div></details>'
    src = (f'<a class="st-src" href="{escape(p.source_href, quote=True)}">'
           f'{escape(p.source_text.format(t=t("now.stamp", **stamp(p.checked))))}</a>') if p.checked else ""
    return shell(level, kicker, src, head, facts, advice, _hook(p, t, day, ready, beside=bool(advice)), below, p.more + own)


def form_day(subject: date | None, picked: date | None, asked: bool) -> date | None:
    """The date the form opens with: the day the visitor asked for, else the block's subject, else the day shown below."""
    return picked if asked and picked else subject or picked


def _hook(p: Place, t, day: date | None, ready: bool, beside: bool) -> str:
    text, href, fine = p.hook(day, ready)
    return hook_box(t("now.damage"), text, fine, "" if beside or not ready else p.form(form_day(day, p.picked, p.asked)),
                    href, t("now.check"))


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
