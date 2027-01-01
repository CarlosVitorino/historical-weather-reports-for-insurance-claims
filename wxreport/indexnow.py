"""IndexNow: tell Bing (and Yandex, Seznam, Naver, which share submissions) which pages are new or changed.

The key is INDEXNOW_KEY; the server answers /<key>.txt with it, which proves the site is ours. Once a day, a thread
inside the server reads the sitemap, compares each URL's lastmod with what it last submitted (DATA_DIR/indexnow.json)
and submits only the URLs that are new or changed. The first run submits every URL in the sitemap.

Google does not use IndexNow; it keeps reading sitemap.xml.
"""
import json
import logging
import re
import threading
import time
from collections.abc import Callable
from pathlib import Path
from urllib.parse import urlparse
from xml.etree import ElementTree

import requests

from .config import Settings

log = logging.getLogger("wxreport.indexnow")
ENDPOINT = "https://api.indexnow.org/indexnow"
KEY = re.compile(r"^[A-Za-z0-9-]{8,128}$")
BATCH = 10_000                 # the protocol's limit per request
FIRST_DELAY = 15 * 60          # let the storm sync add its pages before the first run after a start
INTERVAL = 24 * 3600
NS = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}


def valid_key(key: str) -> bool:
    return bool(KEY.match(key))


def enabled(cfg: Settings) -> bool:
    """Only with a valid key, on a public https site: never ping for localhost or a test host."""
    host = urlparse(cfg.base_url).hostname or ""
    return (valid_key(cfg.indexnow_key) and cfg.base_url.startswith("https://") and "." in host
            and not host.endswith((".test", ".local", ".localhost")))


def entries(sitemap_xml: str) -> dict[str, str]:
    """url → lastmod ('' when the sitemap gives none)."""
    root = ElementTree.fromstring(sitemap_xml)
    return {u.findtext("s:loc", "", NS).strip(): u.findtext("s:lastmod", "", NS).strip()
            for u in root.findall("s:url", NS)}


def state_path(cfg: Settings) -> Path:
    return cfg.data_dir / "indexnow.json"


def load_state(cfg: Settings) -> dict[str, str]:
    try:
        return json.loads(state_path(cfg).read_text())
    except (FileNotFoundError, ValueError):
        return {}


def save_state(cfg: Settings, state: dict[str, str]) -> None:
    path = state_path(cfg)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, sort_keys=True, indent=0))
    tmp.replace(path)


def submit(cfg: Settings, urls: list[str]) -> None:
    """POST the URLs in batches. 200 and 202 are success; anything else raises, so nothing is marked submitted."""
    host = urlparse(cfg.base_url).hostname
    for i in range(0, len(urls), BATCH):
        r = requests.post(ENDPOINT, json={"host": host, "key": cfg.indexnow_key,
                                          "keyLocation": f"{cfg.base_url}/{cfg.indexnow_key}.txt",
                                          "urlList": urls[i:i + BATCH]},
                          headers={"Content-Type": "application/json; charset=utf-8"}, timeout=30)
        if r.status_code not in (200, 202):
            raise RuntimeError(f"IndexNow answered {r.status_code}: {r.text[:200]}")


def run_once(cfg: Settings, sitemap_xml: str, force: bool = False) -> int:
    """Submit the sitemap's new and changed URLs (all of them with force). Returns how many were submitted."""
    if not enabled(cfg):
        return 0
    current = {u: m for u, m in entries(sitemap_xml).items() if u.startswith(cfg.base_url + "/")}
    done = {} if force else load_state(cfg)
    changed = sorted(u for u, m in current.items() if done.get(u) != m)
    if changed:
        submit(cfg, changed)
    save_state(cfg, current)   # URLs gone from the sitemap drop out; if they come back they are submitted again
    return len(changed)


_wake = threading.Event()


def wake() -> None:
    """New pages are out (a storm day was published): submit now instead of waiting for tomorrow's run."""
    _wake.set()


def start(cfg: Settings, sitemap: Callable[[], str]) -> threading.Thread | None:
    if not enabled(cfg):
        return None

    def loop():
        time.sleep(FIRST_DELAY)
        while True:
            try:
                log.info("indexnow: %d URLs submitted", run_once(cfg, sitemap()))
            except Exception:  # noqa: BLE001 — a failed submission retries tomorrow with the same URLs
                log.exception("indexnow failed")
            _wake.wait(INTERVAL)
            _wake.clear()

    t = threading.Thread(target=loop, name="indexnow", daemon=True)
    t.start()
    return t
