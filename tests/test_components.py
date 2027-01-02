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
}
NOW = datetime(2027, 1, 1, 18, 0, tzinfo=timezone.utc)
PLANO = next(c for c in CITIES.values() if c.label == "Plano, TX")
ARLON = next(t for t in be_storms.TOWNS if t.en == "Arlon")


def text(html: str) -> str:
    return " ".join(re.sub(r"<[^>]+>", " ", html).split())


def test_no_country_draws_a_shared_part():
    for path in MARKETS.rglob("*.py"):
        src = path.read_text()
        for component, (marks, parts) in OWNED.items():
            for m in marks:
                assert f'class="{m}' not in src and f"class='{m}" not in src, f"{path}: draws {m}, which {component} owns"
            imported = re.findall(r"from \.\.\.components\.now import ([^\n]+)", src)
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
