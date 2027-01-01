"""Umami: the tracker only on public pages, nothing in development, and the owner's own browser left out."""
from dataclasses import replace
from pathlib import Path

from fastapi.testclient import TestClient

from wxreport import config, site, web

from test_web import env, place_order  # noqa: F401  (fixture and helper)

SITE_ID = "949170a6-74b3-48ae-bcf5-22c087abe3f5"


def client_with(tmp_path, website_id: str) -> TestClient:
    cfg = replace(config.load(), base_url="https://weatherevidence.com", data_dir=tmp_path, storm_sync=False,
                  umami_website_id=website_id)
    return TestClient(web.create_app(cfg))


def test_tracker_on_public_pages_only(tmp_path):
    client = client_with(tmp_path, SITE_ID)
    for path in ["/", "/order", "/guides", "/storm-reports", "/privacy"]:
        html = client.get(path).text
        assert f'data-website-id="{SITE_ID}"' in html, path
        assert 'src="/u/script.js"' in html and 'data-domains="weatherevidence.com"' in html, path
        assert html.index("/static/analytics.js") < html.index("/u/script.js"), path   # the scrub loads first
    assert "/u/script.js" not in client.get("/does-not-exist").text


def test_no_tracker_without_a_website_id(tmp_path):
    assert "/u/script.js" not in client_with(tmp_path, "").get("/").text
    assert "/u/script.js" not in client_with(tmp_path, "not-a-uuid").get("/").text
    site.configure_analytics("", "")   # leave the module as the other tests expect it


def test_order_pages_send_no_page_view(env):  # noqa: F811
    _, client, _ = env
    site.configure_analytics(SITE_ID, "https://reports.test")
    try:
        oid, token = place_order(client)
        # The address holds the token: the confirm page sends funnel events only (auto-track off, address scrubbed).
        confirm = client.get(f"/order/{oid}/{token}").text
        assert confirm.count("/u/script.js") == 1 and 'data-auto-track="false"' in confirm
        assert '"order_confirm"' in confirm and '"checkout_start"' in confirm and '{"market": "us"}' in confirm
        assert "/u/script.js" not in client.get(f"/orders/{oid}/{token}").text   # unpaid: nothing to report
    finally:
        site.configure_analytics("", "")


def test_owner_browser_is_not_counted(env):  # noqa: F811
    app, client, _ = env
    store = app.state.store
    before = store.stats(None)["counts"].get("page_view", (0, 0))[0]
    client.cookies.set("nostats", "1")
    client.get("/")
    assert store.stats(None)["counts"].get("page_view", (0, 0))[0] == before
    client.cookies.delete("nostats")
    client.get("/")
    assert store.stats(None)["counts"].get("page_view", (0, 0))[0] == before + 1


def test_admin_offers_the_switch(env):  # noqa: F811
    _, client, _ = env
    html = client.get("/admin", auth=("admin", "pw")).text
    assert "Don't count this browser" in html and 'localStorage.setItem("umami.disabled", "1")' in html


def test_free_check_pages_carry_the_tracker(tmp_path):
    # The funnel's check_result and check_order are sent from these pages; they stay out of search results.
    client = client_with(tmp_path, SITE_ID)
    try:
        for path in ["/check", "/fr/verifier", "/fr/en/check", "/check?date=2999-01-01&address=x"]:
            r = client.get(path)
            assert r.status_code == 200, path
            assert 'src="/u/script.js"' in r.text and "noindex" in r.text, path
    finally:
        site.configure_analytics("", "")


def _run_tracker(path: str, script: str) -> str:
    """Run static/analytics.js in node as if on `path`, then `script`; returns what it prints."""
    import shutil
    import subprocess
    import pytest
    if not shutil.which("node"):
        pytest.skip("node is not installed")
    js = (Path(__file__).parent.parent / "wxreport" / "static" / "analytics.js").read_text()
    prelude = (f"var location = new URL('https://weatherevidence.com{path}'); var window = globalThis;"
               "var sent = []; window.umami = {track: function (n, d) { sent.push([n, d]); }};"
               "var document = {addEventListener: function () {}};")
    out = subprocess.run(["node", "-e", prelude + js + script], capture_output=True, text=True, timeout=30)
    assert out.returncode == 0, out.stderr
    return out.stdout.strip()


def test_order_keys_never_leave_the_browser_in_any_market():
    for page, fixed in (("/be/commande/ord_1/SECRET", "/order/confirm"), ("/be/commandes/ord_1/SECRET", "/orders/paid"),
                        ("/fr/commande/ord_1/SECRET", "/order/confirm"), ("/order/ord_1/SECRET", "/order/confirm"),
                        ("/orders/ord_1/SECRET", "/orders/paid"), ("/fr/commandes/ord_1/SECRET", "/orders/paid")):
        url = _run_tracker("/", f"console.log(weScrub('event', {{url: 'https://weatherevidence.com{page}'}}).url)")
        assert url == "https://weatherevidence.com" + fixed, page
    # the public order form keeps its own address
    url = _run_tracker("/", "console.log(weScrub('event', {url: 'https://weatherevidence.com/be/commande'}).url)")
    assert url == "https://weatherevidence.com/be/commande"


def test_events_name_the_market():
    for page, market in (("/be/verifier", "be"), ("/be/nl/bestellen", "be"), ("/be", "be"), ("/fr/tempetes", "fr"),
                         ("/fr", "fr"), ("/order", "us"), ("/storm-reports/pa/philadelphia", "us"),
                         ("/belgium-guide", "us")):
        got = _run_tracker(page, "weTrack('order_submit'); console.log(sent[0][1].market)")
        assert got == market, page
