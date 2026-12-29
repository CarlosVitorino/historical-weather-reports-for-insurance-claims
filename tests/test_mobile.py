"""The phone base of docs/mobile-guide.md: two breakpoints, no sideways rows but the picture strip, and the shared
phone behaviour on every page."""
import re
from dataclasses import replace
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from wxreport import config, site, web

ROOT = Path(__file__).resolve().parents[1] / "wxreport"
SOURCES = [p for p in [*ROOT.glob("*.py"), *ROOT.glob("*/*.py"), *ROOT.glob("markets/*/*.py")] if p.name != "admin.py"]
# The only sideways scrollers: the picture strip (sample pages) and the storm-reports filter chips.
SIDEWAYS_OK = {".gallery", ".rs .md-pages", ".sr-chips-x"}


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("mobile")
    cfg = replace(config.load(), base_url="https://reports.test", data_dir=tmp, storm_sync=False, warnings_sync=False)
    return TestClient(web.create_app(cfg))


def test_two_breakpoints_only():
    for path in SOURCES:
        for kind, px in re.findall(r"@media \((max|min)-width:\s*(\d+)px\)", path.read_text()):
            assert (kind, px) in {("max", "640"), ("max", "960"), ("min", "641"), ("min", "961")}, (
                f"{path.name}: @media ({kind}-width:{px}px) — use 640px or 960px (docs/mobile-guide.md)")


def test_no_sideways_rows_but_the_picture_strip():
    for path in SOURCES:
        css = re.sub(r"/\*.*?\*/", "", path.read_text(), flags=re.S)
        for sel in re.findall(r"([^{}]+)\{[^{}]*scroll-snap-type:\s*x", css):
            assert sel.strip() in SIDEWAYS_OK, f"{path.name}: {sel.strip()} scrolls sideways (docs/mobile-guide.md)"


def test_site_css_braces_balance():
    """A stray } silently drops the rule after it (it once hid the reduced-motion rule)."""
    depth = 0
    for ch in site.CSS:
        depth += {"{": 1, "}": -1}.get(ch, 0)
        assert depth >= 0, "site.CSS has a stray }"
    assert depth == 0


def test_hero_lede_keeps_its_first_sentence_on_phones():
    body = '<section class="hero"><p class="lede">First part here. Second part, $9.99.</p></section>'
    out = site._phone_lede(body)
    assert '<p class="lede">First part here. <span class="lede-more">Second part, $9.99.</span></p>' in out
    linked = '<section class="hero"><p class="lede">See <a href="/x">this. And</a> more. Rest.</p></section>'
    assert site._phone_lede(linked) == linked                     # never cut inside a link


@pytest.mark.parametrize("path", ["/", "/fr", "/be", "/be/nl", "/reports/frozen-pipes", "/fr/releves/tempete",
                                  "/reports/multi-day", "/warnings", "/check"])
def test_every_page_loads_the_phone_behaviour(client, path):
    html = client.get(path).text
    assert "/static/phone.js" in html


@pytest.mark.parametrize("path", ["/", "/fr", "/fr/en", "/be", "/be/nl", "/be/en"])
def test_homes_mark_their_panels_as_tabs(client, path):
    html = client.get(path).text
    assert "data-tabs" in html and html.count('data-tab="') == 3
