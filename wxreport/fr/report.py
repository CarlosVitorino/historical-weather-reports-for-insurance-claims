"""Assemble one French report: locate the address, read the stations around it, render the PDF (in French).

The report answers the question French storm claims turn on: how strong were the gusts at the stations nearest to
the address on the date, measured against the 100 km/h (sometimes 80 km/h) that most home policies use to define a
"tempête". Every value names the Météo-France station that measured it, with its distance and direction.
"""
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from ..snapshot import DEFAULT_ROOT, Snapshot, report_id
from ..timewin import LocalDay, local_day
from . import ID_PREFIX_FR, MIN_DATE, RENDER_VERSION, REPORT_TYPE, TZ, meteofrance
from . import areamap as fr_areamap
from . import catnat as catnat_src
from .departements import near
from .geocode import Location, locate


class InvalidRequest(Exception):
    pass


@dataclass
class ReportContext:
    loc: Location
    day: LocalDay
    snap: Snapshot
    report_id: str = ""
    stations: list[meteofrance.StationDay] = field(default_factory=list)
    station_notes: list[str] = field(default_factory=list)
    catnat: list[catnat_src.Arrete] = field(default_factory=list)
    catnat_note: str | None = None
    area: object = None              # areamap.Extent: the page-1 map (IGN basemap), or None

    @property
    def gust_stations(self) -> list[meteofrance.StationDay]:
        """Stations that measured gusts on the day, nearest first."""
        return [s for s in self.stations if meteofrance.max_gust(self.day_hours(s))]

    @property
    def primary(self) -> meteofrance.StationDay | None:
        g = self.gust_stations
        return g[0] if g else None

    def day_hours(self, sd: meteofrance.StationDay, offset_days: int = 0) -> list[meteofrance.Hour]:
        w = local_day(self.day.day + timedelta(days=offset_days), TZ)   # DST-aware: 23, 24 or 25 hours
        return sd.within(w.start_utc, w.end_utc)

    def gust_gap(self, sd: meteofrance.StationDay, offset_days: int = 0) -> int:
        """Hours of that day without a gust value at a station that measures gusts: its maximum is then a minimum."""
        w = local_day(self.day.day + timedelta(days=offset_days), TZ)
        if not sd.has_gusts:
            return 0
        return w.hours - sum(1 for h in sd.within(w.start_utc, w.end_utc) if h.fxi is not None)


def gather(address: str, day_str: str, lat: float | None = None, lon: float | None = None,
           offline: bool = False, refresh: bool = False, root: Path = DEFAULT_ROOT,
           now: datetime | None = None) -> ReportContext:
    try:
        day = date.fromisoformat(day_str)
    except ValueError as e:
        raise InvalidRequest(f"La date doit être au format AAAA-MM-JJ, reçu {day_str!r}.") from e
    if day < MIN_DATE:
        raise InvalidRequest(f"Les relevés couvrent les dates à partir du {MIN_DATE:%d/%m/%Y}.")
    if (lat is None) != (lon is None):
        raise InvalidRequest("Indiquez la latitude et la longitude, ou aucune des deux.")
    if not address.strip():
        raise InvalidRequest("Une adresse est nécessaire.")
    window = local_day(day, TZ)
    if window.end_utc > (now or datetime.now(timezone.utc)):
        raise InvalidRequest(f"Le {day:%d/%m/%Y} n'est pas terminé : les relevés portent sur des jours passés.")
    request = {"address": address.strip(), "date": day.isoformat(), "lat": lat, "lon": lon,
               "report_type": REPORT_TYPE, "event_time": None}
    snap = Snapshot.open(request, root=root, offline=offline, refresh=refresh)
    loc = locate(snap, request["address"], lat, lon)
    ctx = ReportContext(loc, window, snap)
    # The day before and after too: a storm often spans midnight, and the claim date is not always exact.
    start = local_day(day - timedelta(days=1), TZ).start_utc
    end = local_day(day + timedelta(days=1), TZ).end_utc
    ctx.stations, ctx.station_notes = meteofrance.collect(snap, loc.lat, loc.lon, near(loc.lat, loc.lon, loc.dep),
                                                          start, end)
    ctx.catnat, ctx.catnat_note = catnat_src.collect(snap, loc.citycode, day)
    p = ctx.primary
    ctx.area = fr_areamap.collect(snap, fr_areamap.plan(loc.lat, loc.lon, p.station.distance_km if p else None))
    snap.freeze()
    ctx.report_id = report_id(day.isoformat(), snap, RENDER_VERSION, prefix=ID_PREFIX_FR)
    return ctx


def build_pdf(ctx: ReportContext) -> bytes:
    from .sections import render_report
    return render_report(ctx)


def generate(address: str, day_str: str, out_dir: Path = Path("reports"), **kw) -> tuple[Path, str]:
    ctx = gather(address, day_str, **kw)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{ctx.report_id}.pdf"
    path.write_bytes(build_pdf(ctx))
    return path, ctx.report_id
