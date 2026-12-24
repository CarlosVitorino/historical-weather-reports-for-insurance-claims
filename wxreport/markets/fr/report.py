"""Assemble one French report: locate the address, read what the weather did around it, render the PDF (in French).

What the weather did at the address on the date, phenomenon by phenomenon: wind gusts against the 100 km/h most
home policies use for "tempête"; rain at the address itself (COMEPHORE, 1 km) and at the rain gauges; frost, snow and
ice; thunderstorms, hail and fog where Météo-France's main stations observed them; the warnings (vigilance) in force;
and catastrophe naturelle recognitions. Every station value names the station, its distance and direction. The claim
type chosen on the order form decides what page 1 puts first; every report holds all the data.
"""
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from ...snapshot import DEFAULT_ROOT, Snapshot, report_id
from ...timewin import LocalDay, local_day
from . import ID_PREFIX_FR, MIN_DATE, RENDER_VERSION, REPORT_TYPE, TZ, kind_label, kind_of, meteofrance, quotidien
from . import areamap as fr_areamap
from . import catnat as catnat_src, comephore, vigilance as vigilance_src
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
    kind: str = "autre"              # claim type (KINDS)
    daily: list[quotidien.StationDays] = field(default_factory=list)   # daily values and observed phenomena
    daily_notes: list[str] = field(default_factory=list)
    vigilance: vigilance_src.Vigilance | None = None
    rain: comephore.Rain | None = None   # rain at the address, hour by hour

    @property
    def kind_label(self) -> str:
        return kind_label(self.kind, "fr")

    def nearest_with(self, attr: str, max_km: float = 50) -> meteofrance.StationDay | None:
        """Nearest station with a value of attr (an Hour field) during the day."""
        for sd in self.stations:
            if sd.station.distance_km > max_km:
                break
            if any(getattr(h, attr) is not None for h in self.day_hours(sd)):
                return sd
        return None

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
           now: datetime | None = None, report_type: str = REPORT_TYPE) -> ReportContext:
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
               "report_type": f"fr-{kind_of(report_type)}", "event_time": None}
    snap = Snapshot.open(request, root=root, offline=offline, refresh=refresh)
    loc = locate(snap, request["address"], lat, lon)
    ctx = ReportContext(loc, window, snap, kind=kind_of(report_type))
    # The day before and after too: a storm often spans midnight, and the claim date is not always exact.
    before = 7 if ctx.kind == "gel" else 1          # frozen pipes: the week of cold before the date
    start = local_day(day - timedelta(days=before), TZ).start_utc
    end = local_day(day + timedelta(days=1), TZ).end_utc
    ctx.stations, ctx.station_notes = meteofrance.collect(snap, loc.lat, loc.lon, near(loc.lat, loc.lon, loc.dep),
                                                          start, end)
    ctx.catnat, ctx.catnat_note = catnat_src.collect(snap, loc.citycode, day)
    deps = near(loc.lat, loc.lon, loc.dep)
    ctx.daily, ctx.daily_notes = quotidien.collect(snap, loc.lat, loc.lon, deps,
                                                   [day + timedelta(days=o) for o in range(-before, 2)])
    ctx.vigilance = vigilance_src.collect(snap, loc.dep, window)
    ctx.rain = comephore.collect(snap, loc.lat, loc.lon, window)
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
