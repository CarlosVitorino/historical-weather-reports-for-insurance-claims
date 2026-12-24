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
    assert set(MARKETS) == {"us", "fr"}
    assert all(code == m.code for code, m in MARKETS.items())
    assert of({"market": "fr"}).status_path("ord_1", "t") == "/fr/commandes/ord_1/t"
    assert of({"market": "us"}).confirm_path("ord_1", "t") == "/order/ord_1/t"
