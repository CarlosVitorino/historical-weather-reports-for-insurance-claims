"""Static files with a fingerprint in their URL, shared by every page module."""
import hashlib
from pathlib import Path

STATIC = Path(__file__).parent / "static"   # served at /static
DATA = Path(__file__).parent / "data"       # tables built by scripts/ (cities, communes)


def asset(name: str) -> str:
    """URL of a static file with a fingerprint of its contents, so browsers never run a stale copy after a deploy."""
    path = STATIC / name
    if not path.exists():
        return f"/static/{name}"
    return f"/static/{name}?v={hashlib.sha256(path.read_bytes()).hexdigest()[:10]}"
