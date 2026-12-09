"""IndexNow: the key file, and submitting only new and changed sitemap URLs."""
from dataclasses import replace

import requests
from fastapi.testclient import TestClient

from wxreport import indexnow, web

from test_web import FakeResp, env  # noqa: F401  (fixture)

KEY = "0123456789abcdef0123456789abcdef"


def sitemap(*entries):
    urls = "".join(f"<url><loc>{u}</loc><lastmod>{m}</lastmod></url>" for u, m in entries)
    return f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>'


def test_key_file_is_served_only_when_set(env):  # noqa: F811
    app, client, _ = env
    assert client.get(f"/{KEY}.txt").status_code == 404
    keyed = TestClient(web.create_app(replace(app.state.cfg, indexnow_key=KEY), app.state.store))
    r = keyed.get(f"/{KEY}.txt")
    assert r.status_code == 200 and r.text == KEY and r.headers["content-type"].startswith("text/plain")
    assert keyed.get("/sitemap.xml").status_code == 200


def test_submits_new_and_changed_urls_only(env, monkeypatch):  # noqa: F811
    app, _, _ = env
    cfg = replace(app.state.cfg, base_url="https://weatherevidence.com", indexnow_key=KEY)
    sent = []
    monkeypatch.setattr(requests, "post", lambda url, json=None, headers=None, timeout=None:
                        sent.append((url, json)) or FakeResp(202, {}))
    b = cfg.base_url
    first = sitemap((f"{b}/", "2026-11-06"), (f"{b}/order", "2026-11-06"), ("https://elsewhere.com/x", "2026-01-01"))
    assert indexnow.run_once(cfg, first) == 2
    url, body = sent[0]
    assert url == indexnow.ENDPOINT and body["host"] == "weatherevidence.com" and body["key"] == KEY
    assert body["keyLocation"] == f"{b}/{KEY}.txt" and body["urlList"] == [f"{b}/", f"{b}/order"]
    assert indexnow.run_once(cfg, first) == 0 and len(sent) == 1   # nothing changed: no request
    second = sitemap((f"{b}/", "2026-12-01"), (f"{b}/order", "2026-11-06"), (f"{b}/storm-reports", "2026-12-01"))
    assert indexnow.run_once(cfg, second) == 2 and sent[1][1]["urlList"] == [f"{b}/", f"{b}/storm-reports"]
    assert indexnow.run_once(cfg, second, force=True) == 3


def test_failed_submission_is_retried(env, monkeypatch):  # noqa: F811
    app, _, _ = env
    cfg = replace(app.state.cfg, base_url="https://weatherevidence.com", indexnow_key=KEY)
    monkeypatch.setattr(requests, "post", lambda *a, **k: FakeResp(429, {}))
    xml = sitemap((f"{cfg.base_url}/", "2026-11-06"))
    try:
        indexnow.run_once(cfg, xml)
        raise AssertionError("expected a failure")
    except RuntimeError:
        pass
    monkeypatch.setattr(requests, "post", lambda *a, **k: FakeResp(200, {}))
    assert indexnow.run_once(cfg, xml) == 1


def test_never_sent_from_development(env):  # noqa: F811
    app, _, _ = env
    for base, key in [("https://reports.test", KEY), ("http://localhost:8000", KEY),
                      ("https://weatherevidence.com", ""), ("https://weatherevidence.com", "short")]:
        assert not indexnow.enabled(replace(app.state.cfg, base_url=base, indexnow_key=key))
