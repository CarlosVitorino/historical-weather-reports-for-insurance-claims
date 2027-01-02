"""The header and footer of every page, in every country and language (header, footer), with the region picker.

A country gives its links as data (Menu, Foot); the shape is the same everywhere: a "Reports" dropdown, a few bare
links, a "Resources" dropdown, the Order button with the price, the region picker, and on phones one menu built from
the same links. The footer: the brand and the country's disclaimer, the site's links, the legal links, the country's
other languages and the other countries, contact, and the fine print.
"""
from dataclasses import dataclass, field
from html import escape

from .. import BRAND, DOMAIN, SUPPORT_EMAIL
from ..brand import mark_svg
from . import WORDS

LOGO = mark_svg(28)
CHEVRON = ('<svg width="10" height="10" viewBox="0 0 10 10" aria-hidden="true"><path d="M1.5 3.5 5 7l3.5-3.5" fill="none" '
           'stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg>')
GLOBE = ('<svg width="15" height="15" viewBox="0 0 16 16" aria-hidden="true"><g fill="none" stroke="currentColor" '
         'stroke-width="1.3"><circle cx="8" cy="8" r="6.5"/><path d="M1.5 8h13M8 1.5c-2.2 2.4-2.2 10.6 0 13M8 1.5c2.2 '
         '2.4 2.2 10.6 0 13"/></g></svg>')
NAV_SCRIPT = """<script>document.addEventListener("click",function(e){document.querySelectorAll(".mnav[open],.ndrop[open]").forEach(
function(m){if(!m.contains(e.target)||e.target.closest("a"))m.removeAttribute("open")})});
document.addEventListener("keydown",function(e){if(e.key!=="Escape")return;var m=document.querySelector(
".mnav[open],.ndrop[open]");if(m){m.removeAttribute("open");m.querySelector("summary").focus()}});</script>"""


@dataclass(frozen=True)
class Link:
    text: str
    href: str
    note: str = ""          # the small line under it in a dropdown
    new_tab: bool = False
    lang: str = ""          # hreflang, for a link to a page in another language


@dataclass(frozen=True)
class Menu:
    """A country's header, in one language."""
    reports: list[Link]                 # the "Reports" dropdown
    top: list[Link]                     # bare links beside it on wide screens ("Storms", "Warnings")
    resources: list[Link]               # the "Resources" dropdown
    order: str                          # the order page
    price: str
    all_reports: str = ""               # the reports index, at the foot of the dropdown


@dataclass(frozen=True)
class Foot:
    """A country's footer, in one language."""
    home: str
    disclaimer: str                     # who we are not (HTML): the issuer's name, "not an official certificate"
    links: list[Link]                   # the site's pages
    legal: list[Link]                   # terms, privacy, legal notice…
    fine: str                           # data credits and payments (HTML)
    extra: list[Link] = field(default_factory=list)


def _a(x: Link, cls: str = "") -> str:
    attrs = (f' class="{cls}"' if cls else "") + (' target="_blank" rel="noopener"' if x.new_tab else "") + \
        (f' hreflang="{x.lang}" lang="{x.lang}"' if x.lang else "")
    return f'<a href="{escape(x.href, quote=True)}"{attrs}>'


def dropdown(name: str, links: str) -> str:
    """<details>, like the phone menu: opens and closes without JavaScript."""
    return f'<details class="ndrop"><summary>{name}{CHEVRON}</summary><div class="ndrop-panel">{links}</div></details>'


def _panel_links(links: list[Link]) -> str:
    return "".join(f"{_a(x)}<b>{escape(x.text)}</b>{f'<small>{escape(x.note)}</small>' if x.note else ''}</a>" for x in links)


def header(menu: Menu, market: str, lang: str, here: dict | None = None) -> str:
    """The header's links, the Order button and the region picker; on phones, one menu with the same links.
    here: this page's address in each of the market's languages (the home pages if None)."""
    t = WORDS(lang)
    reports = _panel_links(menu.reports) + (f'<a class="ndrop-all" href="{menu.all_reports}">{escape(t("shell.all_reports"))}</a>'
                                            if menu.all_reports else "")
    desktop = (dropdown(escape(t("shell.reports")), reports) + "".join(f"{_a(x, 'hide-sm')}{escape(x.text)}</a>" for x in menu.top)
               + dropdown(escape(t("shell.resources")), _panel_links(menu.resources)))
    plain = lambda links: "".join(f"{_a(x)}{escape(x.text)}</a>" for x in links)  # noqa: E731
    phone = (f'<details class="mnav"><summary aria-label="{escape(t("shell.menu"))}"><span></span><span></span><span></span></summary>'
             f'<div class="mnav-panel">{region_menu(market, lang, here)}'
             f'<p class="mnav-h">{escape(t("shell.reports"))}</p>{plain(menu.reports)}'
             f'<p class="mnav-h">{escape(t("shell.resources"))}</p>{plain(menu.top + menu.resources)}</div></details>{NAV_SCRIPT}')
    return (f'{desktop}<a class="btn btn-amber" href="{menu.order}">{escape(t("shell.order"))}<span class="nav-price"> · '
            f'{escape(menu.price)}</span></a>{region_switch(market, lang, here)}{phone}')


def footer(foot: Foot, market: str, lang: str) -> str:
    """Brand and disclaimer, the site's links, the legal links with the market's other languages and the other
    countries, contact, fine print."""
    from ..markets import LANGUAGE_NAMES, MARKETS, WORDS as MARKET_WORDS, home_paths
    t, names = WORDS(lang), MARKET_WORDS(lang)
    m = MARKETS[market]
    homes = home_paths(m)
    langs = [Link(LANGUAGE_NAMES[x], homes[x], lang=x) for x in m.languages if x != lang and x in homes]
    others = [Link(names(f"market.{o.code}"), home_paths(o)[o.languages[0]], lang=o.languages[0])
              for o in MARKETS.values() if o.code != market]
    row = lambda links: "".join(f"{_a(x)}{escape(x.text)}</a>" for x in links)  # noqa: E731
    return (f'<footer><div class="wrap"><div><a class="brand" href="{foot.home}" style="margin-bottom:14px">{LOGO}'
            f'<span>{BRAND}</span></a><p>{foot.disclaimer}</p></div>'
            f'<div><p class="links">{row(foot.links)}</p><p class="links">{row(foot.legal + foot.extra + langs)}</p>'
            f'<p class="links">{row(others)}</p>'
            f'<p>{escape(t("shell.contact"))} <a href="mailto:{SUPPORT_EMAIL}">{SUPPORT_EMAIL}</a></p>'
            f'<p>{DOMAIN} · {foot.fine}</p></div></div></footer>')


# -- the region picker -----------------------------------------------------------------------------------------------
def _region_panel(current: str, lang: str, here_urls: dict | None) -> str:
    """Every market as rows of the same shape: code, name, and its languages as a small switch. Each country runs on
    its own public government data, so each is its own edition (wxreport.markets.MARKETS, in order).
    here_urls: language → the address of the page being shown in each of the current market's languages (its
    counterparts); None for the market's home pages."""
    from ..markets import LANGUAGE_NAMES, MARKETS, WORDS as MARKET_WORDS, home_paths
    t = MARKET_WORDS(lang)
    check = '<span class="rg-check" aria-hidden="true">✓</span>'
    rows = []
    for m in MARKETS.values():
        here = m.code == current
        urls = (here_urls or home_paths(m)) if here else home_paths(m)
        main_url = urls[lang] if here and lang in urls else urls[m.languages[0]]
        name = t(f"market.{m.code}")
        cur = ' aria-current="page"' if here else ""
        seg = "".join(f'<a href="{urls[c]}" hreflang="{c}" lang="{c}"{" class=\"on\"" if here and lang == c else ""}>'
                      f'{LANGUAGE_NAMES[c]}</a>' for c in m.languages)
        rows.append(f'<div class="rg-row{" here" if here else ""}"><a class="rg-main" href="{main_url}" '
                    f'hreflang="{m.languages[0]}"{cur}><span class="rg-code">{m.code.upper()}</span><b>{name}</b>'
                    f'{check if here else ""}</a><div class="rg-lang" role="group" aria-label="'
                    f'{t("region.language")} · {name}">{seg}</div></div>')
    return f'<p class="rg-h">{t("region.heading")}</p>' + "".join(rows)


def region_switch(current: str, lang: str = "en", here_urls: dict | None = None) -> str:
    """The header's region picker, at the right end of the header (a section of the phone menu: region_menu)."""
    from ..markets import MARKETS, WORDS as MARKET_WORDS
    m = MARKETS[current]
    code = m.code.upper() + ("" if lang == m.languages[0] else f" · {lang.upper()}")
    label = MARKET_WORDS(lang)("region.heading")
    return (f'<details class="ndrop nregion"><summary aria-label="{label}: {code}">{GLOBE}<span>{code}</span>{CHEVRON}'
            f'</summary><div class="ndrop-panel">{_region_panel(current, lang, here_urls)}</div></details>')


def region_menu(current: str, lang: str = "en", here_urls: dict | None = None) -> str:
    return f'<div class="rg-menu">{_region_panel(current, lang, here_urls)}</div>'
