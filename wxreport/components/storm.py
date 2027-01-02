"""The storm pages' shared components: the US, Belgian and French pages give the data and the words, this draws them.

    crumbs, tiles        the breadcrumb; a row of figures
    storm_days           the workspace of a town page: the picked storm day as a card, with the list of all days
    (components/now)     the "right now" block that opens the page, with the page's one offer

One offer a page (founder, 2027-01-01): the free check stands in the "right now" block only. A day card has a link that
takes its own date there (data-check-day, static/check.js), never a second box.
"""
from dataclasses import dataclass
from datetime import date
from html import escape

from ..assets import asset


def crumbs(trail: list[tuple[str, str | None]], label: str = "Breadcrumb") -> str:
    parts = [f'<a href="{p}">{escape(n)}</a>' if p else f'<span aria-current="page">{escape(n)}</span>' for n, p in trail]
    return f'<nav class="crumbs" aria-label="{escape(label)}">{" / ".join(parts)}</nav>'


def tiles(items: list[tuple[str, str, str]]) -> str:
    cells = "".join(f"<div><dt>{escape(k)}</dt><dd><b>{escape(v)}</b><span>{escape(sub)}</span></dd></div>"
                    for k, v, sub in items)
    return f'<dl class="sr-tiles">{cells}</dl>'


FILTER_ICON = ('<svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 6h16M7 12h10M10 18h4" '
               'fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>')

PAGE_SIZE = 50


# -- a town's storm days ---------------------------------------------------------------------------------------------
@dataclass(frozen=True)
class DayRow:
    """One storm day, as the strip of chips (phones) and the list say it."""
    day: date
    href: str
    chip: str               # "Dec 31"
    chip_bit: str           # "Tornado", "112 km/h"
    label: str              # "Thu, Dec 31"
    summary: str
    tag: str = ""           # HTML
    major: bool = False


@dataclass(frozen=True)
class DayWords:
    """The fixed words around the storm days, in the page's language and for its town."""
    kicker: str             # "Storm near Plano"
    days_near: str          # "Storm days near Plano"
    others_near: str        # "Other storms near Plano"
    storm_days: str         # "Storm days"
    all_days: str           # "All 12 days"
    close: str
    latest: str
    latest_storm: str
    newer: str
    older: str
    year_count: tuple[str, str]     # ("storm day", "storm days")
    button: str             # the phone bar's button


@dataclass(frozen=True)
class DayCard:
    """The picked day, in full."""
    title: str              # "Thursday, December 31, 2026"
    pills: str              # HTML
    figures: str            # HTML, tiles()
    check: str              # "Check my address for December 31"
    check_href: str
    bar: str                # "Damage on Dec 31?"
    body: str               # HTML: map, reports or stations
    status: str = ""        # HTML
    foot: str = ""          # HTML, before the pager


def storm_days(rows: list[DayRow], picked: int, w: DayWords, c: DayCard) -> str:
    """The card of the picked day and the list of all days, newest first. storm-city.js swaps both (#storm,
    #storm-days) when another day is picked."""
    return f'<div class="sr-work" data-bar-from>{_card(rows, picked, w, c)}\n{_list(rows, picked, w)}</div>' \
           f'<script defer src="{asset("check.js")}"></script>'


def _card(rows: list[DayRow], i: int, w: DayWords, c: DayCard) -> str:
    newest = rows[0]
    chips = "".join(f'<a class="sr-chip{" major" if r.major else ""}" href="{r.href}#storm" data-day'
                    f'{" aria-current=true" if n == i else ""}><b>{escape(r.chip)}</b><span>{escape(r.chip_bit)}</span></a>'
                    for n, r in enumerate(rows))
    strip = (f'<nav class="sr-strip" aria-label="{escape(w.days_near)}"><div class="sr-chips-x">{chips}</div>'
             f'<a class="sr-all" href="#storm-days" data-sheet>{escape(w.all_days)}</a></nav>')
    latest = (f'<span class="sr-pill">{escape(w.latest)}</span>' if i == 0 else
              f'<a class="sr-tolatest" href="{newest.href}#storm" data-day>{escape(w.latest_storm)} →</a>')
    step = lambda n, text: f'<a href="{rows[n].href}#storm" data-day>{text}</a>' if 0 <= n < len(rows) else "<span></span>"  # noqa: E731
    href = escape(c.check_href, quote=True)
    return f"""<article class="sr-panel" id="storm" tabindex="-1" aria-labelledby="storm-title">
<header class="sr-ph"><p class="sr-pk">{escape(w.kicker)}</p>
<h2 id="storm-title">{escape(c.title)}</h2><div class="sr-pills">{latest}{c.pills}</div></header>
{strip}<div class="sr-pb">{c.figures}{c.status}<p class="sr-check"><a href="{href}" data-check-day>{escape(c.check)}</a></p>
{c.body}</div>
<footer class="sr-pf">{c.foot}<nav class="sr-pager" aria-label="{escape(w.others_near)}">{step(i - 1, "← " + escape(w.newer))}{step(i + 1, escape(w.older) + " →")}</nav></footer>
<div class="qc-sticky" hidden><span>{escape(c.bar)}</span><a class="btn btn-amber" href="{href}" data-check-day>{escape(w.button)}</a></div></article>"""


def _list(rows: list[DayRow], i: int, w: DayWords) -> str:
    groups = ""
    for year in sorted({r.day.year for r in rows}, reverse=True):
        mine = [(n, r) for n, r in enumerate(rows) if r.day.year == year]
        items = "".join(f'<li><a href="{r.href}#storm" data-day{" aria-current=" + chr(34) + "true" + chr(34) if n == i else ""}>'
                        f'<span class="sr-ld">{escape(r.label)}</span><span class="sr-ls">{escape(r.summary)}</span>{r.tag}</a></li>'
                        for n, r in mine)
        groups += f'<h3>{year} <span>{len(mine)} {escape(w.year_count[len(mine) != 1])}</span></h3><ul>{items}</ul>'
    return (f'<nav class="sr-dlist" id="storm-days" aria-label="{escape(w.days_near)}"><h2>{escape(w.storm_days)} <span>{len(rows)}</span>'
            f'<button class="sr-fclose" type="button" data-sheet-close aria-label="{escape(w.close)}" hidden>×</button></h2>'
            f'<div class="sr-dscroll">{groups}</div></nav>')
