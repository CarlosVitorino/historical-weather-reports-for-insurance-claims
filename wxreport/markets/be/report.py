"""Assemble one Belgian report: locate the address, read the RMI stations around it, render the PDF.

The question a Belgian claim turns on is fixed by law: did the nearest RMI station measure a gust of 100 km/h or
more? Page 1 answers it, with the map of the stations and the day's curve; page 2 gives the findings and every
station's gust; the annexes give the hours and the rows as published. The report is printed in the language the
buyer chose (French, Dutch or English): the snapshot request carries it, so each language has its own report ID.
"""
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from ...snapshot import DEFAULT_ROOT, Snapshot, report_id
from ...timewin import LocalDay, local_day
from . import ID_PREFIX, MIN_DATE, NEAR_KM, RENDER_VERSION, THRESHOLD_KMH, TZ, report_lang, report_type, rmi
from .geocode import Location, locate


class InvalidRequest(Exception):
    pass


def kmh(ms: float | None) -> int | None:
    return None if ms is None else int(round(ms * 3.6))


@dataclass
class ReportContext:
    loc: Location
    day: LocalDay
    snap: Snapshot
    lang: str = "fr"
    report_id: str = ""
    stations: list[rmi.StationDay] = field(default_factory=list)   # nearest first
    notes: list[str] = field(default_factory=list)

    def window(self, offset_days: int = 0) -> LocalDay:
        return local_day(self.day.day + timedelta(days=offset_days), TZ)   # DST-aware: 23, 24 or 25 hours

    def peak(self, sd: rmi.StationDay, offset_days: int = 0) -> rmi.Obs | None:
        w = self.window(offset_days)
        return sd.peak_gust(w.start_utc, w.end_utc)

    def gaps(self, sd: rmi.StationDay, offset_days: int = 0) -> int:
        w = self.window(offset_days)
        return sd.gust_gaps(w.start_utc, w.end_utc)

    @property
    def with_gusts(self) -> list[rmi.StationDay]:
        return [s for s in self.stations if self.peak(s)]

    @property
    def primary(self) -> rmi.StationDay | None:
        """The nearest station that published a gust on the day: the Royal Decree's 'nearest station'."""
        g = self.with_gusts
        return g[0] if g else None

    @property
    def near(self) -> list[rmi.StationDay]:
        return [s for s in self.with_gusts if s.station.distance_km <= NEAR_KM]

    def count_at(self, kmh_min: int) -> tuple[int, int]:
        near = self.near
        return sum(1 for s in near if kmh(self.peak(s).gust_ms) >= kmh_min), len(near)

    @property
    def strongest_near(self) -> rmi.StationDay | None:
        near = self.near
        return max(near, key=lambda s: self.peak(s).gust_ms) if near else None

    @property
    def reached(self) -> bool | None:
        p = self.primary
        return None if p is None else kmh(self.peak(p).gust_ms) >= THRESHOLD_KMH

    def rain_station(self) -> rmi.StationDay | None:
        """Nearest AWS station with rain amounts on the day (SYNOP rows carry no usable hourly rain)."""
        w = self.window()
        return next((s for s in self.stations if s.station.network == "aws"
                     and s.precip(w.start_utc, w.end_utc)[0] is not None), None)

    def temp_station(self) -> rmi.StationDay | None:
        w = self.window()
        return next((s for s in self.stations if s.temps(w.start_utc, w.end_utc)), None)

    def hours(self, sd: rmi.StationDay | None, offset_days: int = 0) -> list[rmi.Obs]:
        if sd is None:
            return []
        w = self.window(offset_days)
        return sd.hourly(w.start_utc, w.end_utc)


def gather(address: str, day_str: str, lat: float | None = None, lon: float | None = None,
           offline: bool = False, refresh: bool = False, root: Path = DEFAULT_ROOT,
           now: datetime | None = None, report_type_value: str = "be-fr") -> ReportContext:
    try:
        day = date.fromisoformat(day_str)
    except ValueError as e:
        raise InvalidRequest(f"date must be YYYY-MM-DD, got {day_str!r}") from e
    if day < MIN_DATE:
        raise InvalidRequest(f"reports cover dates from {MIN_DATE.isoformat()}")
    if (lat is None) != (lon is None):
        raise InvalidRequest("give both latitude and longitude, or neither")
    if not address.strip():
        raise InvalidRequest("an address is needed")
    window = local_day(day, TZ)
    if window.end_utc > (now or datetime.now(timezone.utc)):
        raise InvalidRequest(f"{day.isoformat()} is not over yet")
    lang = report_lang(report_type_value)
    request = {"address": address.strip(), "date": day.isoformat(), "lat": lat, "lon": lon,
               "report_type": report_type(lang), "event_time": None}
    snap = Snapshot.open(request, root=root, offline=offline, refresh=refresh)
    loc = locate(snap, request["address"], lat, lon)
    ctx = ReportContext(loc, window, snap, lang)
    # The day before and after too: a storm often spans midnight, and the claim date is not always exact.
    start = local_day(day - timedelta(days=1), TZ).start_utc
    end = local_day(day + timedelta(days=1), TZ).end_utc
    ctx.stations, ctx.notes = rmi.collect(snap, loc.lat, loc.lon, start, end)
    snap.freeze()
    ctx.report_id = report_id(day.isoformat(), snap, RENDER_VERSION, prefix=ID_PREFIX)
    return ctx


def build_pdf(ctx: ReportContext) -> bytes:
    from .pdfreport import render_report
    return render_report(ctx)


def generate(address: str, day_str: str, out_dir: Path = Path("reports"), **kw) -> tuple[Path, str]:
    ctx = gather(address, day_str, **kw)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{ctx.report_id}.pdf"
    path.write_bytes(build_pdf(ctx))
    return path, ctx.report_id
