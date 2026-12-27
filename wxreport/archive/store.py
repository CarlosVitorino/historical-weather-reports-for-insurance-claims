"""Where saved observations live: DATA_DIR/archive/<country>/<source>/YYYY/MM/DD/, one file per response.

Each file is the response exactly as the weather service sent it (gzipped, unless the format is already compressed),
so a future report can show the reading and prove where it came from. Next to the files, one manifest line per save
records the URL, the retrieval time (UTC), the SHA-256 of the raw bytes and their size. An unchanged response (same
bytes as the last save under the same name) is not saved again.

A small state file per country (state.json) keeps the last hash per name, the collector's own notes (for example the
UK site list) and the outcome of the last run, for `wxreport archive status`.
"""
import gzip
import hashlib
import json
import os
import threading
from datetime import datetime, timezone
from pathlib import Path

RAW_EXTENSIONS = {"h5", "gz", "zip"}   # already compressed: stored as they come


class ArchiveError(Exception):
    """A weather service refused or answered with something we can't save; the run is retried at the next interval."""


class Archive:
    def __init__(self, data_dir: Path, country: str):
        self.country = country
        self.root = Path(data_dir) / "archive" / country
        self._lock = threading.Lock()
        self._state_path = self.root / "state.json"
        self.state = self._load_state()

    def _load_state(self) -> dict:
        try:
            return json.loads(self._state_path.read_text())
        except (FileNotFoundError, ValueError):
            return {}

    def save_state(self) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        tmp = self._state_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.state, indent=1, sort_keys=True))
        os.replace(tmp, self._state_path)

    def save(self, source: str, name: str, url: str, body: bytes, retrieved: datetime, ext: str = "json",
             day: datetime | None = None, dedupe: bool = True) -> Path | None:
        """Store one response. Returns its path, or None when it is identical to the last one saved as `name`.

        `day` files it under the date the data is about (MeteoSwiss items), else under the retrieval date.
        `dedupe=False` is for names that are never repeated (the caller tracks what it already has), so the state
        file doesn't grow with every file saved.
        """
        retrieved = retrieved.astimezone(timezone.utc)
        sha = hashlib.sha256(body).hexdigest()
        with self._lock:
            hashes = self.state.setdefault("last_sha256", {})
            key = f"{source}/{name}"
            if dedupe and hashes.get(key) == sha:
                return None
            d = (day or retrieved).strftime("%Y/%m/%d")
            folder = self.root / source / d
            folder.mkdir(parents=True, exist_ok=True)
            stamp = retrieved.strftime("%H%M%SZ")
            if ext in RAW_EXTENSIONS:
                path = folder / f"{name}.{ext}"
                if path.exists():                      # a re-issued file: keep both versions
                    path = folder / f"{name}.{stamp}.{ext}"
                path.write_bytes(body)
            else:
                path = folder / f"{stamp}-{name}.{ext}.gz"
                path.write_bytes(gzip.compress(body, compresslevel=9, mtime=0))
            line = {"file": str(path.relative_to(self.root)), "url": url, "retrieved_at": retrieved.isoformat(),
                    "sha256": sha, "bytes": len(body)}
            with (folder.parent / "manifest.jsonl").open("a") as m:   # one manifest per month
                m.write(json.dumps(line, sort_keys=True) + "\n")
            if dedupe:
                hashes[key] = sha
                self.save_state()
            return path

    def note_run(self, ok: bool, saved: int, error: str = "") -> None:
        with self._lock:
            now = datetime.now(timezone.utc).isoformat(timespec="seconds")
            run = self.state.setdefault("runs", {})
            run["last_run"] = now
            run["last_saved"] = saved
            if ok:
                run["last_ok"] = now
                run.pop("last_error", None)
            else:
                run["last_error"] = f"{now} {error}"[:500]
            self.save_state()

    def disk_usage(self) -> tuple[int, int]:
        """(bytes on disk, number of saved files) for this country."""
        size = files = 0
        if self.root.exists():
            for p in self.root.rglob("*"):
                if p.is_file() and p.name not in ("state.json", "manifest.jsonl"):
                    size += p.stat().st_size
                    files += 1
        return size, files
