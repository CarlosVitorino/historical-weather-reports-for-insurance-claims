"""This season's storm names, read from open sources instead of typed in by hand. wind.py keeps the reviewed list of
past seasons; this module adds the storms named since.

* AEMET's season table (https://www.aemet.es/es/conocermas/borrascas/<season>): every storm named by the south-west
  European group (Météo-France, AEMET, IPMA, RMI, MeteoLux, Andorra), with the day it was named and the service that
  named it. Official, and free to reuse with credit to AEMET. It is the source the reviewed list was made from. Météo-
  France's own names are always used; the others (a storm named for Portugal or Spain) only when they reached France.
* Wikipedia's English season page: storms named by the western group (Met Office, Met Éireann, KNMI), such as Austen,
  which the south-west table doesn't have. Only the name and its dates are used. It also tells which storms reached
  France: those whose own section talks about Météo-France or a French "vigilance".

A name alone never makes a page: it is only put on a day on which the stations measured a storm (wind.py), within
NAMED_SPAN days of the naming. A source that can't be read, or that changes its layout, keeps the names already stored.
"""
import html
import logging
import re
from datetime import date, timedelta

import requests

from .meteofrance import USER_AGENT

log = logging.getLogger("wxreport.markets.fr.names")
AEMET = "https://www.aemet.es/es/conocermas/borrascas/{season}"
WIKIPEDIA = "https://en.wikipedia.org/w/index.php"
MONTHS = {m: i for i, m in enumerate(("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
                                      "septiembre", "octubre", "noviembre", "diciembre"), 1)}
NAME = re.compile(r"[^\W\d_][^\W\d_'’ -]{1,24}")       # what a storm name looks like; anything else is refused
WESTERN = "Western"                                   # the legend of the western group's colour in the timeline
MAX_DAYS = 10                                         # a longer bar in the timeline is a typing mistake


def season(day: date) -> tuple[int, int]:
    """The naming season (1 September to 31 August) a day is in: 1 January 2027 → (2026, 2027)."""
    y = day.year if day.month >= 9 else day.year - 1
    return y, y + 1


def parse_aemet(page: str, years: tuple[int, int]) -> list[dict]:
    """The named rows of AEMET's table: [{name, start, by}]. Names still waiting for a storm have no date."""
    out = []
    for row in re.findall(r"<tr\b.*?</tr>", page, re.S | re.I):
        cells = [" ".join(html.unescape(re.sub(r"<[^>]+>", " ", c)).split())
                 for c in re.findall(r"<t[dh]\b.*?</t[dh]>", row, re.S | re.I)]
        if len(cells) < 4 or not NAME.fullmatch(cells[0]):
            continue
        m = re.fullmatch(r"(\d{1,2})(?: de)? ([a-z]+)(?: de)? (\d{4})", cells[2].lower())
        if not m or m[2] not in MONTHS or int(m[3]) not in years:
            continue
        try:
            out.append({"name": cells[0], "start": date(int(m[3]), MONTHS[m[2]], int(m[1])), "by": cells[3]})
        except ValueError:
            continue
    return out


def reached_france(text: str, name: str) -> bool:
    """Whether the season page's section on a storm talks about Météo-France or a French "vigilance"."""
    sec = re.search(r"^===\s*Storm " + re.escape(name) + r"\b.*?===\s*$(.*?)(?=^==|\Z)", text, re.S | re.M)
    return bool(sec and re.search(r"Météo-France|vigilance", sec[1]))


def parse_wikipedia(text: str, years: tuple[int, int]) -> list[dict]:
    """Western-group storms in the season timeline that reached France: [{name, start, end, by}]."""
    group = re.search(r"id:(\w+)\s+value:\S.*legend:" + WESTERN, text)
    if not group:
        return []
    out = []
    for a, b, colour, label in re.findall(
            r"from:(\d\d/\d\d/\d{4})\s+till:(\d\d/\d\d/\d{4})\s+color:(\w+)\s+text:\"([^\"]+)\"", text):
        name = label.strip()
        if colour != group[1] or not NAME.fullmatch(name):
            continue
        try:
            start, end = (date(int(x[6:]), int(x[3:5]), int(x[:2])) for x in (a, b))
        except ValueError:
            continue
        if start.year not in years or not 0 <= (end - start).days <= MAX_DAYS:
            continue
        if reached_france(text, name):
            out.append({"name": name, "start": start, "end": end, "by": "Met Office / Met Éireann / KNMI"})
    return out


def _get(url: str, **params) -> requests.Response:
    r = requests.get(url, params=params or None, timeout=30, headers={"User-Agent": USER_AGENT})
    r.raise_for_status()
    return r


def fetch(today: date) -> list[dict]:
    """The season's names from both sources, each row with its source URL. One source failing leaves the other."""
    years, out, wiki = season(today), [], ""
    title = f"{years[0]}–{years[1] % 100:02d} European windstorm season"
    try:
        wiki = _get(WIKIPEDIA, title=title, action="raw").content.decode("utf-8")
        source = f"{WIKIPEDIA}?title={title.replace(' ', '_')}"
        out += [r | {"source": source} for r in parse_wikipedia(wiki, years)]
    except requests.RequestException as e:
        log.warning("storm names: Wikipedia unavailable: %s", e)
    url = AEMET.format(season=f"{years[0]}-{years[1]}")
    try:
        for r in parse_aemet(_get(url).content.decode("iso-8859-15"), years):
            if "france" in r["by"].lower() or reached_france(wiki, r["name"]):
                out.append(r | {"end": None, "source": url})
    except requests.RequestException as e:
        log.warning("storm names: AEMET unavailable: %s", e)
    return out


def refresh(db, today: date) -> int:
    """Read the sources, store what they give and use it. Returns how many names the season has."""
    rows = [r for r in fetch(today) if r["start"] <= today + timedelta(days=1)]
    if rows:
        db.save_names(rows)
    from . import wind
    wind.use_names(db.names())
    return len(rows)

