"""One place for the archive's HTTP calls, so tests can replace it."""
import requests

from ..snapshot import USER_AGENT
from .store import ArchiveError


class Response:
    def __init__(self, status: int, body: bytes, url: str):
        self.status, self.body, self.url = status, body, url


def get(url: str, headers: dict | None = None, params: dict | None = None, timeout: int = 120) -> Response:
    try:
        r = requests.get(url, params=params, timeout=timeout, headers={"User-Agent": USER_AGENT, **(headers or {})})
    except requests.RequestException as e:
        raise ArchiveError(f"{url}: {e}") from e
    return Response(r.status_code, r.content, r.url)


def get_ok(url: str, headers: dict | None = None, params: dict | None = None, timeout: int = 120) -> Response:
    r = get(url, headers=headers, params=params, timeout=timeout)
    if r.status != 200:
        raise ArchiveError(f"{url}: HTTP {r.status} {r.body[:200]!r}")
    return r
