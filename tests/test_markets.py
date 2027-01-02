"""Markets: shared code asks the order's market instead of naming a country."""
import re
from pathlib import Path

from wxreport.markets import MARKETS, of

PACKAGE = Path(__file__).resolve().parent.parent / "wxreport"
# A market told apart by its report type ("fr-…"), or a function that asks "is this France?"
COUNTRY_TEST = re.compile(r"""is_fr\(|startswith\(\s*["']fr-""")


def test_shared_code_never_tests_for_a_country():
    offenders = []
    for path in PACKAGE.rglob("*.py"):
        rel = path.relative_to(PACKAGE).as_posix()
        if rel.startswith(("fr/", "markets/fr/")):
            continue
        offenders += [f"{rel}:{n}" for n, line in enumerate(path.read_text().splitlines(), 1)
                      if COUNTRY_TEST.search(line)]
    assert not offenders, "ask the order's market (wxreport.markets.of) instead: " + ", ".join(offenders)


def test_every_market_is_registered_under_its_code():
    assert set(MARKETS) == {"us", "fr", "be"}
    assert all(code == m.code for code, m in MARKETS.items())
    assert of({"market": "fr"}).status_path("ord_1", "t") == "/fr/commandes/ord_1/t"
    assert of({"market": "us"}).confirm_path("ord_1", "t") == "/order/ord_1/t"


def test_settings_are_read_per_market(monkeypatch):
    from wxreport import config
    monkeypatch.setenv("CREEM_PRODUCT_ID", "prod_us")
    monkeypatch.setenv("CREEM_PRODUCT_ID_FR", "prod_fr")
    monkeypatch.setenv("PRICE_CENTS_FR", "1499")
    monkeypatch.delenv("PRICE_CENTS", raising=False)
    cfg = config.load()
    assert cfg.product_id("us") == "prod_us" and cfg.product_id("fr") == "prod_fr"
    assert cfg.price_cents("fr") == 1499 and cfg.price_cents("us") == config.DEFAULT_PRICE_CENTS
    assert cfg.product_id("be") == "" and MARKETS["fr"].env_suffix == "_FR" and MARKETS["us"].env_suffix == ""


def test_region_picker_lists_every_market(monkeypatch):
    from dataclasses import replace
    from wxreport import markets
    from wxreport.components import shell as site
    html = site.region_menu("fr", "en", {"fr": "/fr/guides", "en": "/fr/en/guides"})
    assert html.count('class="rg-row') == len(markets.MARKETS)
    assert 'href="/fr/en/guides" hreflang="fr" aria-current="page"' in html and "United States" in html
    assert "États-Unis" in site.region_menu("fr", "fr")
    assert '<a class="rg-main" href="/be" hreflang="fr">' in html and "Nederlands" in html
    # A new market is a new row, with no change to the picker.
    xx = replace(markets.MARKETS["fr"], code="xx", name="Testland", homes=(("fr-XX", "/xx"),), languages=("fr",))
    monkeypatch.setitem(markets.MARKETS, "xx", xx)
    monkeypatch.setitem(markets.WORDS.tables["en"], "market.xx", "Testland")
    html = site.region_menu("us")
    assert html.count('class="rg-row') == 4 and '<a class="rg-main" href="/xx" hreflang="fr">' in html
