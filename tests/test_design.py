"""The layout standard of docs/design-guide.md: every page lines up with the header, and shared values come from tokens.

New pages are covered without editing this file: every GET route without a path parameter is rendered.
"""
import re
from dataclasses import replace
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from wxreport import config, site, warnings_page, web

ROOT = Path(__file__).resolve().parents[1] / "wxreport"
# Routes with a path parameter, one example each (add new kinds of page here).
PAGES = ["/guides/hail-damage-claim", "/reports/car-hail-damage", "/fr/releves/tempete", "/fr/guides/grele-assurance-preuve"]
CONTAINER = re.compile(r'class="(?:[^"]*\s)?page(?:\s[^"]*)?"')


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("design")
    cfg = replace(config.load(), base_url="https://reports.test", data_dir=tmp, storm_sync=False, warnings_sync=False)
    return TestClient(web.create_app(cfg))


def html_routes(client):
    paths = sorted({r.path for r in client.app.routes
                    if "GET" in (getattr(r, "methods", None) or set()) and "{" not in r.path
                    and not r.path.startswith(("/static", "/admin"))})
    return paths + PAGES


def test_every_page_starts_with_a_standard_container(client):
    checked = 0
    for path in html_routes(client):
        r = client.get(path, follow_redirects=True)
        if r.status_code != 200 or "text/html" not in r.headers.get("content-type", ""):
            continue
        main = re.search(r"<main[^>]*>\s*(?:<style>.*?</style>\s*)?(<[a-z]+[^>]*>)(.{0,300})", r.text, re.S)
        if not main:
            continue
        first, after = main.groups()
        full_bleed_band = 'class="wrap' in after                 # a hero or band whose content sits in .wrap
        assert CONTAINER.search(first) or full_bleed_band, f"{path}: <main> starts with {first[:90]}"
        checked += 1
    assert checked > 30


def all_css():
    return {"site.CSS": site.CSS, "warnings_page.CSS": warnings_page.CSS}


def test_no_page_wrapper_sets_its_own_width():
    """Only .wrap and .page centre content at a width: a page class that does it too drifts from the header."""
    for name, css in all_css().items():
        for rule in re.findall(r"([^{}]+)\{([^{}]*max-width:\s*\d+px[^{}]*margin:0 auto[^{}]*padding[^{}]*)\}", css):
            raise AssertionError(f"{name}: {rule[0].strip()} sets its own page width; use .page (docs/design-guide.md)")
    assert "--w-page:1160px" in site.CSS and ".wrap{max-width:var(--w-page)" in site.CSS


def test_radii_come_from_tokens():
    for path in [*ROOT.glob("*.py"), *ROOT.glob("fr/*.py")]:
        if path.name == "admin.py":                              # the founder's own page, outside the site's look
            continue
        for value in re.findall(r"border-radius:([^;}\"']+)", path.read_text()):
            for px in re.findall(r"(\d+)px", value):
                assert int(px) <= 3, f"{path.name}: border-radius:{value} — use var(--r-xs|sm|md|lg|pill)"
