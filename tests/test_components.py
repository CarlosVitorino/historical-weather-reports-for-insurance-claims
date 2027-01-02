"""The shared components are the only place a page part is drawn: a country gives data and words, never its own copy.

Founder, 2027-01-02: "a backbone of shared components, used for all the languages, with minor differences that the
components support". Each page family that moves into wxreport/components adds its marks here."""
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

from wxreport.markets.be import live as be_live, storms as be_storms
from wxreport.markets.fr import live as fr_live
from wxreport.markets.us import live as us_live
from wxreport.markets.us.storms import CITIES

MARKETS = Path(__file__).resolve().parents[1] / "wxreport" / "markets"
# The component → marks of its HTML that only it may write, and its drawing parts no country may call.
OWNED = {
    "components/now.py": (("st-now", "st-hook", "st-do", "st-warn", "st-own", "st-facts"),
                          ("shell", "hook_box", "advice_box", "warn_list")),
    "components/shell.py": (("mnav", "ndrop", "rg-"), ("dropdown", "region_switch", "region_menu", "NAV_SCRIPT")),
    "components/order.py": (("stepper", "form-card", "includes", "consent"), ()),
}
# The multi-day report is a product sold in every market: its pages follow the same rule.
SOURCES = [*MARKETS.rglob("*.py"), *(MARKETS.parent / "multiday").rglob("*.py")]
NOW = datetime(2027, 1, 1, 18, 0, tzinfo=timezone.utc)
PLANO = next(c for c in CITIES.values() if c.label == "Plano, TX")
ARLON = next(t for t in be_storms.TOWNS if t.en == "Arlon")


def text(html: str) -> str:
    return " ".join(re.sub(r"<[^>]+>", " ", html).split())


def test_no_country_draws_a_shared_part():
    for path in SOURCES:
        src = path.read_text()
        assert 'id="confirm-map"' not in src and "status_block" not in src, f"{path}: draws an order step (components/order.py)"
        for component, (marks, parts) in OWNED.items():
            for m in marks:
                assert f'class="{m}' not in src and f"class='{m}" not in src, f"{path}: draws {m}, which {component} owns"
            assert "<footer" not in src, f"{path}: draws its own footer (components/shell.footer)"
            module = component.removeprefix("components/").removesuffix(".py")
            imported = re.findall(rf"from \.\.\.components\.{module} import ([^\n]+)", src)
            for p in parts:
                assert not any(re.search(rf"\b{p}\b", line) for line in imported), f"{path}: calls {p} from {component}"


def calm_cards():
    checked = (NOW - timedelta(minutes=10)).strftime("%Y-%m-%dT%H:%M:%SZ")
    us = us_live.now_card({"us": {"checked": checked, "active": [], "ended": []}}, "$9.99", NOW, PLANO, [])
    be = {lang: be_live.now_card({"eu": {"checked": checked, "countries": {"BE": "ok"}, "active": [], "ended": []}}, [], lang,
                                 "14,99 €", NOW, ARLON, []) for lang in ("fr", "nl", "en")}
    fr = {lang: fr_live.now_card({"issued": NOW - timedelta(hours=2), "texts": {}, "items": []}, None, NOW, "Finistère", "14,99 €", lang)
          for lang in ("fr", "en")}
    return us, be, fr


def test_no_warning_is_said_of_our_reading_with_its_date_and_the_official_page():
    """Review, 2027-01-02: "No weather warning in force" could be 40 minutes old, and a tornado warning can start in
    that gap. Every country says when it looked, dated, and where the warnings come out as they are issued."""
    us, be, fr = calm_cards()
    said = text(us)
    assert "No warning at our 11:50 AM CST check" in said and "checked 11:50 AM CST, January 1" in said
    assert 'href="https://forecast.weather.gov/MapClick.php?lat=' in us and "in force" not in said
    assert "Aucun avertissement à notre relevé de 18h50" in text(be["fr"]) and "lu le 1 janvier" in text(be["fr"])
    assert "Geen waarschuwing bij onze controle" in text(be["nl"]) and "No warning at our 18:50 check" in text(be["en"])
    assert all('href="https://www.meteo.be/' in h for h in be.values())
    assert "Aucune vigilance au bulletin de 17 h" in text(fr["fr"]) and "bulletin du 1er janvier à 17 h" in text(fr["fr"])
    assert "No warning in the 17:00 bulletin" in text(fr["en"]) and 'href="https://vigilance.meteofrance.fr/fr"' in fr["en"]
    for html in (us, *be.values(), *fr.values()):
        assert html.startswith('<section class="st-now') and "data-nosnippet" in html.split(">")[0]


def test_france_uses_the_shared_block():
    src = (MARKETS / "fr" / "live.py").read_text()
    assert "from ...components.now import Past, Place, Warn, card" in src


def test_every_country_has_the_same_header_and_footer():
    """One header and one footer for every country and language: the same parts, each country's own links and words."""
    from wxreport.markets.be import site as be_site
    from wxreport.markets.fr import site as fr_site
    from wxreport.markets.us import site as us_site
    headers = {"us": us_site.NAV, "fr": fr_site.nav("14,99 €"), "fr-en": fr_site.nav("€14.99", "en"),
               **{f"be-{lg}": be_site.nav("14,99 €", lg) for lg in ("fr", "nl", "en")}}
    for name, html in headers.items():
        assert html.count('<details class="ndrop">') == 2 and 'class="ndrop nregion"' in html, name
        assert html.count('class="mnav"') == 1 and 'class="btn btn-amber"' in html and 'class="nav-price"' in html, name
    assert ">Relevés<" in headers["fr"] and ">Rapporten<" in headers["be-nl"] and ">Reports<" in headers["us"]
    footers = {"us": us_site.FOOTER, "fr": fr_site.footer("fr"), "fr-en": fr_site.footer("en"), "be-nl": be_site.footer("nl")}
    for name, html in footers.items():
        assert html.count('<p class="links">') == 3 and "mailto:" in html and "Creem" in html, name
        # every other country is linked from every footer
        assert sum(f'href="{home}"' in html for home in ("/", "/fr", "/be")) >= 2, name
    assert 'href="/be/en" hreflang="en"' in footers["be-nl"] and 'href="/fr" hreflang="fr"' in footers["fr-en"]


def test_every_order_page_is_the_shared_one(tmp_path):
    """The order form, confirm page and status page: the same parts in every country, language and product."""
    from wxreport.markets.be import site as be_site
    from wxreport.markets.fr import site as fr_site
    from wxreport.markets.us import site as us_site
    forms = {"us": us_site.order_page(us_site.order_form({})), "fr": fr_site.order_page(fr_site.order_form({}), "14,99 €"),
             "be-nl": be_site.order_page(be_site.order_form({}, lang="nl"), "14,99 €", "nl")}
    for name, html in forms.items():
        assert html.count('<li') >= 7 and 'class="stepper"' in html and 'id="order-form"' in html and 'id="coords"' in html, name
    assert "1 · Adres en datum" in forms["be-nl"] and 'name="report_lang"' in forms["be-nl"] and 'name="type"' in forms["fr"]
    o = {"id": "x", "token": "y", "loss_date": "2026-12-31", "lat": None, "lon": None, "site_lat": 48.4, "site_lon": -4.5,
         "matched_address": "1 Rue X, Brest", "address": "", "county": "Finistère", "email": "a@b.fr", "report_type": "fr-tempete"}
    fr = fr_site.confirm(o, "14,99 €", "x", "y", "/back", True, lang="fr")
    be = be_site.confirm(o | {"report_type": "be-nl"}, "14,99 €", "/back", True, lang="nl", action="/pay")
    for html in (fr, be):
        assert 'class="consent"' in html and "Creem" in html and 'id="confirm-map"' in html
    assert "L221-28" in fr and "VI.53" in be and "Bestellen en betalen 14,99 €" in be
