"""The common report model. Every quantity is SI (km, m/s, mm, °C) and every time is UTC; units.py and the
catalogs turn them into what a reader of each market expects."""
from dataclasses import dataclass, field
from datetime import date, datetime


@dataclass(frozen=True)
class Place:
    address: str                 # as the customer typed it
    matched: str | None          # as the geocoder matched it, when it did
    lat: float
    lon: float
    tz: str


@dataclass(frozen=True)
class Hour:
    t: datetime                  # the observation time (UTC)
    temp_c: float | None = None
    wind_ms: float | None = None
    gust_ms: float | None = None
    precip_mm: float | None = None


@dataclass
class Station:
    id: str
    name: str
    lat: float
    lon: float
    distance_km: float
    bearing_deg: float
    network: str = ""
    status: str = "ok"           # ok | no_data | unavailable
    hours: list[Hour] = field(default_factory=list)   # the local day's observations, oldest first
    precip_total_mm: float | None = None   # the day's total, when the network reports totals rather than hourly amounts
    precip_gaps: int | None = None         # periods missing from that total; None: count the hours without an amount

    def _peak(self, attr: str, pick) -> tuple[datetime, float] | None:
        vals = [(h.t, getattr(h, attr)) for h in self.hours if getattr(h, attr) is not None]
        return pick(vals, key=lambda x: x[1]) if vals else None

    @property
    def peak_gust(self) -> tuple[datetime, float] | None:
        return self._peak("gust_ms", max)

    @property
    def max_temp(self) -> tuple[datetime, float] | None:
        return self._peak("temp_c", max)

    @property
    def min_temp(self) -> tuple[datetime, float] | None:
        return self._peak("temp_c", min)

    @property
    def precip_mm(self) -> float | None:
        """The day's total, or the sum of the hourly amounts; None when the station reported no amount at all
        (missing is not zero)."""
        if self.precip_total_mm is not None:
            return self.precip_total_mm
        vals = [h.precip_mm for h in self.hours if h.precip_mm is not None]
        return sum(vals) if vals else None

    @property
    def precip_partial(self) -> bool:
        """The total leaves out periods the station did not report: it is a minimum."""
        if self.precip_gaps is not None:
            return self.precip_gaps > 0
        return self.precip_total_mm is None and self.precip_mm is not None and \
            any(h.precip_mm is None for h in self.hours)


@dataclass(frozen=True)
class Warning:
    name: str                    # in the issuing service's own words (Tornado Warning, vigilance orange vent violent)
    issuer: str                  # NWS office, Météo-France, ...
    start: datetime
    end: datetime
    level: str = ""              # the service's own level, when it has one (orange)


@dataclass(frozen=True)
class SourceNote:
    name: str
    licence: str
    url: str = ""
    status: str = "ok"           # ok | unavailable
    note: str = ""               # why unavailable, or what to know about it


@dataclass
class Report:
    market: str                  # Market.code
    report_id: str
    day: date                    # the local date of loss
    place: Place
    stations: list[Station] = field(default_factory=list)   # nearest first
    warnings: list[Warning] = field(default_factory=list)
    sources: list[SourceNote] = field(default_factory=list)

    @property
    def reporting(self) -> list[Station]:
        return [s for s in self.stations if s.status == "ok" and s.hours]

    @property
    def peak_gust(self) -> tuple[Station, datetime, float] | None:
        """Highest gust any station measured on the day, with the station that measured it."""
        best = None
        for s in self.reporting:
            g = s.peak_gust
            if g and (best is None or g[1] > best[2]):
                best = (s, *g)
        return best

    def unavailable(self) -> list[SourceNote]:
        return [s for s in self.sources if s.status != "ok"]
