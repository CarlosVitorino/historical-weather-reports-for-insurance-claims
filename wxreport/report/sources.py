"""The contract a data source meets, and how sources are read for one report.

A source that cannot be read raises snapshot.SourceUnavailable. read_all turns that into a SourceNote marked
"unavailable" with an empty result, so a report prints "not available" for it and never a zero.
"""
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import date
from typing import Any, Protocol

from ..snapshot import Snapshot, SourceUnavailable
from .model import Place, SourceNote


class Source(Protocol):
    name: str
    licence: str
    url: str

    def read(self, place: Place, day: date, snap: Snapshot) -> Any:
        """What the source holds for the place and day. Raises SourceUnavailable when it cannot be read."""


@dataclass
class Read:
    results: dict[str, Any] = field(default_factory=dict)    # source name → result (None when unavailable)
    notes: list[SourceNote] = field(default_factory=list)

    def ok(self, name: str) -> bool:
        return any(n.name == name and n.status == "ok" for n in self.notes)


def read_all(sources: Iterable[Source], place: Place, day: date, snap: Snapshot) -> Read:
    out = Read()
    for src in sources:
        try:
            out.results[src.name] = src.read(place, day, snap)
            out.notes.append(SourceNote(src.name, src.licence, src.url))
        except SourceUnavailable as e:
            out.results[src.name] = None
            out.notes.append(SourceNote(src.name, src.licence, src.url, status="unavailable", note=str(e)))
    return out


def status_in(snap: Snapshot, prefix: str) -> str:
    """A source's status from what the snapshot recorded under names starting with prefix: "unavailable" when every
    request failed, else "ok" (no request at all is "ok": the source had nothing to read for this report)."""
    entries = [v for k, v in snap.sources.items() if k.startswith(prefix)]
    return "unavailable" if entries and all(e["status"] == "error" for e in entries) else "ok"
