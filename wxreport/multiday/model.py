"""The multi-day report in one shape for every market. Quantities are SI (km, m/s, mm, °C), times UTC; the PDF turns
them into what the market's readers expect (wxreport/report/sections.py Units)."""
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta

from ..report.model import Place, SourceNote, Warning


@dataclass(frozen=True)
class Day:
    """One local day at one station. None is "not reported", never zero."""
    day: date
    reports: int = 0                       # observations that fell in the day
    tmin: float | None = None
    tmax: float | None = None
    gust: float | None = None              # highest gust, m/s
    gust_at: datetime | None = None
    wind: float | None = None              # highest mean wind, m/s
    precip: float | None = None            # total, mm
    precip_partial: bool = False           # the total leaves out periods the station did not report: a minimum


@dataclass
class StationDays:
    id: str
    name: str
    lat: float
    lon: float
    distance_km: float
    bearing_deg: float
    network: str = ""
    status: str = "ok"                     # ok | no_data | unavailable
    days: list[Day] = field(default_factory=list)

    @property
    def reported(self) -> bool:
        return self.status == "ok" and any(d.reports for d in self.days)

    def has(self, attr: str) -> bool:
        return any(getattr(d, attr) is not None for d in self.days)


@dataclass
class Period:
    market: str
    report_id: str
    start: date
    end: date
    place: Place
    stations: list[StationDays] = field(default_factory=list)    # nearest first
    warnings: list[Warning] = field(default_factory=list)
    sources: list[SourceNote] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)              # what could not be read, in English

    @property
    def dates(self) -> list[date]:
        return [self.start + timedelta(days=i) for i in range((self.end - self.start).days + 1)]

    def nearest_with(self, attr: str) -> StationDays | None:
        """The nearest station that reported this quantity on at least one day of the period."""
        return next((s for s in self.stations if s.reported and s.has(attr)), None)

    @property
    def reporting(self) -> list[StationDays]:
        return [s for s in self.stations if s.reported]
