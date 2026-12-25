"""RMI (KMI / IRM) open data: the station network and its observations, through the RMI's WFS service.

https://opendata.meteo.be/service/{aws,synop}/wfs — GeoJSON, no key. Licence: CC BY 4.0 (high-value datasets under
EU Implementing Regulation 2023/138), source to be named next to the data: "RMI / KMI / IRM".

Two networks, and the report uses each for what it measures best:
- AWS (automatic weather stations, ~14): 10-minute values. WIND_GUSTS_SPEED is the highest 3-second wind of the
  10 minutes, so the day's peak gust has a time to the 10 minutes. Also rain, temperature, humidity, pressure.
- SYNOP (synoptic stations, ~30, many at airports and air bases run by skeyes and the Air Component): hourly
  temperature and mean wind, and WIND_PEAK_SPEED, the hour's peak gust in whole metres per second.
  Where a station is in both networks, the AWS series is used.
Every value carries its station, distance and direction from the address. Missing is never zero.
"""
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
import json

from ...geo import bearing_deg, distance_km
from ...snapshot import Snapshot, SourceUnavailable

WFS = "https://opendata.meteo.be/service/{ds}/wfs"
NAME = "rmi"                     # snapshot source prefix
LICENCE = "CC BY 4.0"
ATTRIBUTION = "RMI / KMI / IRM — opendata.meteo.be (CC BY 4.0)"
MAX_KM = 60.0                    # stations read around the address (at least MIN_STATIONS, whatever their distance)
MIN_STATIONS = 6
AWS_FIELDS = ("code,timestamp,precip_quantity,temp_dry_shelter_avg,wind_speed_10m,wind_speed_avg_30m,"
              "wind_direction,wind_gusts_speed,humidity_rel_shelter_avg,pressure,qc_flags")
SYNOP_FIELDS = "code,timestamp,temp,wind_speed,wind_speed_unit,wind_direction,wind_peak_speed,weather_current,pressure"
KNOT = 0.514444

# Display names (the feed's are upper case). Brussels-region names in both languages, as the RMI writes them.
NAMES = {
    "6400": "Koksijde", "6407": "Middelkerke", "6414": "Beitem", "6418": "Zeebrugge", "6428": "Semmerzake",
    "6432": "Chièvres", "6434": "Melle", "6438": "Stabroek", "6439": "Sint-Katelijne-Waver", "6446": "Uccle/Ukkel",
    "6447": "Uccle/Ukkel", "6449": "Gosselies", "6450": "Antwerpen-Deurne", "6451": "Zaventem/Melsbroek",
    "6455": "Dourbes", "6456": "Florennes", "6458": "Beauvechain", "6459": "Ernage", "6464": "Retie",
    "6465": "Schaffen", "6472": "Humain", "6476": "Saint-Hubert", "6477": "Diepenbeek", "6478": "Bierset",
    "6479": "Kleine-Brogel", "6484": "Buzenol", "6490": "Spa", "6494": "Mont Rigi", "6496": "Elsenborn",
    "10101002": "De Haan",
}


@dataclass(frozen=True)
class Station:
    code: str
    name: str
    lat: float
    lon: float
    altitude: float | None
    network: str                 # "aws" | "synop"
    distance_km: float = 0.0
    bearing: float = 0.0


@dataclass(frozen=True)
class Obs:
    """One observation. t is the end of the period it covers (UTC); `minutes` is that period's length for the gust:
    10 for AWS, 60 for a SYNOP hourly peak (None when the row has no gust)."""
    t: datetime
    gust_ms: float | None = None
    wind_ms: float | None = None
    wind_dir: float | None = None
    temp_c: float | None = None
    precip_mm: float | None = None
    humidity: float | None = None
    pressure: float | None = None
    minutes: int | None = None
    weather: int | None = None   # SYNOP present-weather code (WMO 4677)
    checked: bool = True         # AWS: the RMI's quality control has validated the gust (False: provisional)


@dataclass
class StationDay:
    station: Station
    obs: list[Obs] = field(default_factory=list)       # oldest first
    status: str = "ok"                                 # ok | no_data | unavailable

    def within(self, start: datetime, end: datetime) -> list[Obs]:
        return [o for o in self.obs if start < o.t <= end]

    def gusts(self, start: datetime, end: datetime) -> list[Obs]:
        """Rows with a gust whose period overlaps [start, end)."""
        return [o for o in self.obs if o.gust_ms is not None and o.t > start
                and o.t - timedelta(minutes=o.minutes or 0) < end]

    def peak_gust(self, start: datetime, end: datetime) -> Obs | None:
        g = self.gusts(start, end)
        return max(g, key=lambda o: o.gust_ms) if g else None

    def gust_gaps(self, start: datetime, end: datetime) -> int:
        """AWS: 10-minute periods of the window without a gust value (the peak is then a minimum)."""
        if self.station.network != "aws":
            return 0
        expected = int((end - start).total_seconds() // 600)
        return max(0, expected - len([o for o in self.within(start, end) if o.gust_ms is not None]))

    def precip(self, start: datetime, end: datetime) -> tuple[float | None, int]:
        """(total in mm, 10-minute periods missing). None when no period reported an amount."""
        rows = [o.precip_mm for o in self.within(start, end) if o.precip_mm is not None]
        if self.station.network != "aws" or not rows:
            return None, 0
        expected = int((end - start).total_seconds() // 600)
        return round(sum(rows), 1), max(0, expected - len(rows))

    def temps(self, start: datetime, end: datetime) -> tuple[Obs, Obs] | None:
        rows = [o for o in self.within(start, end) if o.temp_c is not None]
        if not rows:
            return None
        return min(rows, key=lambda o: o.temp_c), max(rows, key=lambda o: o.temp_c)

    def hourly(self, start: datetime, end: datetime) -> list[Obs]:
        """One row per hour ending at H (AWS: from the six 10-minute rows (H-1):10 … H:00, as the RMI aggregates:
        highest gust, mean wind and temperature, summed rain; SYNOP rows are hourly already)."""
        if self.station.network != "aws":
            return self.within(start, end)
        out, t = [], start + timedelta(hours=1)
        while t <= end:
            rows = self.within(t - timedelta(hours=1), t)
            if rows:
                def agg(attr, fn):
                    v = [getattr(o, attr) for o in rows if getattr(o, attr) is not None]
                    return fn(v) if v else None
                gust = agg("gust_ms", max)
                out.append(Obs(t, gust, agg("wind_ms", lambda v: sum(v) / len(v)),
                               next((o.wind_dir for o in rows if o.gust_ms == gust and gust is not None), None),
                               agg("temp_c", lambda v: sum(v) / len(v)),
                               agg("precip_mm", lambda v: round(sum(v), 2)) if len(
                                   [o for o in rows if o.precip_mm is not None]) >= 5 else None,
                               agg("humidity", lambda v: sum(v) / len(v)), agg("pressure", lambda v: sum(v) / len(v)),
                               60 if gust is not None else None))
            t += timedelta(hours=1)
        return out


def _ts(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def _iso(t: datetime) -> str:
    return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _wfs(layer: str, ds: str, cql: str | None = None, fields: str | None = None) -> tuple[str, dict]:
    params = {"service": "WFS", "version": "2.0.0", "request": "GetFeature", "typeName": f"{ds}:{layer}",
              "outputFormat": "application/json"}
    if cql:
        params["CQL_FILTER"] = cql
    if fields:
        params["propertyName"] = fields
    if layer not in ("aws_station", "synop_station"):
        params["sortBy"] = "timestamp"
    return WFS.format(ds=ds), params


def parse_stations(aws: dict, synop: dict, when: datetime) -> list[Station]:
    """Stations operating on `when`; a code in both networks counts once, as AWS."""
    out: dict[str, Station] = {}
    for net, data in (("aws", aws), ("synop", synop)):
        for f in data.get("features") or []:
            p = f["properties"]
            begin = _ts(p["date_begin"]) if p.get("date_begin") else None
            end = _ts(p["date_end"]) if p.get("date_end") else None
            if (begin and begin > when) or (end and end < when):
                continue
            code = str(p["code"])
            if code in out:
                continue
            lon, lat = f["geometry"]["coordinates"][:2]
            out[code] = Station(code, NAMES.get(code, str(p["name"]).title()), float(lat), float(lon),
                                p.get("altitude"), net)
    return list(out.values())


def nearest(stations: list[Station], lat: float, lon: float, max_km: float = MAX_KM,
            min_count: int = MIN_STATIONS) -> list[Station]:
    placed = sorted((Station(s.code, s.name, s.lat, s.lon, s.altitude, s.network,
                             round(distance_km(lat, lon, s.lat, s.lon), 1),
                             round(bearing_deg(lat, lon, s.lat, s.lon))) for s in stations),
                    key=lambda s: (s.distance_km, s.code))
    return [s for i, s in enumerate(placed) if s.distance_km <= max_km or i < min_count]


def _flags(p: dict) -> dict:
    try:
        return (json.loads(p.get("qc_flags") or "{}") or {}).get("validated") or {}
    except (TypeError, ValueError):
        return {}


def parse_aws(data: dict) -> dict[str, list[Obs]]:
    """AWS 10-minute rows by station code. Values are kept as published; `checked` says whether the RMI's quality
    control has validated the row's gust yet (recent data is provisional until it has)."""
    out: dict[str, list[Obs]] = {}
    for f in data.get("features") or []:
        p = f["properties"]
        ok = _flags(p)
        wind = p.get("wind_speed_10m") if p.get("wind_speed_10m") is not None else p.get("wind_speed_avg_30m")
        gust = p.get("wind_gusts_speed")
        out.setdefault(str(p["code"]), []).append(Obs(
            _ts(p["timestamp"]), gust, wind, p.get("wind_direction"), p.get("temp_dry_shelter_avg"),
            p.get("precip_quantity"), p.get("humidity_rel_shelter_avg"), p.get("pressure"),
            10 if gust is not None else None, checked=bool(ok.get("WIND_GUSTS_SPEED"))))
    for rows in out.values():
        rows.sort(key=lambda o: o.t)
    return out


# The RMI's documentation describes WIND_PEAK_SPEED as a 3- or 6-hour maximum, but the published rows carry a value
# every hour that rises and falls hour by hour (checked on Storm Eunice, 18 Feb 2022): it is read as the hour's peak.
SYNOP_PEAK_MINUTES = 60


def parse_synop(data: dict) -> dict[str, list[Obs]]:
    out: dict[str, list[Obs]] = {}
    for f in data.get("features") or []:
        p = f["properties"]
        t = _ts(p["timestamp"])
        k = KNOT if p.get("wind_speed_unit") in (3, 4) else 1.0
        peak = p.get("wind_peak_speed")
        wind = p.get("wind_speed")
        out.setdefault(str(p["code"]), []).append(Obs(
            t, None if peak is None else peak * k, None if wind is None else wind * k,
            p.get("wind_direction") if p.get("wind_direction") not in (None, 999) else None, p.get("temp"),
            None, None, p.get("pressure"), SYNOP_PEAK_MINUTES if peak is not None else None, p.get("weather_current")))
    for rows in out.values():
        rows.sort(key=lambda o: o.t)
    return out


def collect(snap: Snapshot, lat: float, lon: float, start: datetime, end: datetime
            ) -> tuple[list[StationDay], list[str]]:
    """Stations around the address and their observations from start to end (UTC). Never raises: a failed source is
    recorded in the snapshot and named in the notes (in English; the report words it in its own language)."""
    notes: list[str] = []
    try:
        aws_st = snap.fetch_json(f"{NAME}_aws_station", *_wfs("aws_station", "aws"))
        syn_st = snap.fetch_json(f"{NAME}_synop_station", *_wfs("synop_station", "synop"))
    except (SourceUnavailable, ValueError) as e:
        return [], [f"stations: {e}"]
    stations = nearest(parse_stations(aws_st, syn_st, start), lat, lon)
    days = {s.code: StationDay(s) for s in stations}
    window = f"timestamp DURING {_iso(start)}/{_iso(end)}"
    for net, parse, fields, layer in (("aws", parse_aws, AWS_FIELDS, "aws_10min"),
                                      ("synop", parse_synop, SYNOP_FIELDS, "synop_data")):
        codes = [s.code for s in stations if s.network == net]
        if not codes:
            continue
        try:
            data = snap.fetch_json(f"{NAME}_{layer}", *_wfs(layer, net, f"code IN ({','.join(codes)}) AND {window}",
                                                            fields))
        except (SourceUnavailable, ValueError) as e:
            notes.append(f"{layer}: {e}")
            for c in codes:
                days[c].status = "unavailable"
            continue
        rows = parse(data)
        for c in codes:
            days[c].obs = rows.get(c, [])
            if not days[c].obs:
                days[c].status = "no_data"
    return [days[s.code] for s in stations], notes
