"""The Belgian report in the common model (wxreport/report/model.py): what the standard sections print."""
from ...report.model import Hour, Place, Report, SourceNote, Station
from ...report.sources import status_in
from . import rmi
from .report import ReportContext

SOURCES = [
    ("RMI / KMI / IRM, automatic weather stations (10 minutes)", "rmi_aws",
     "https://opendata.meteo.be/geonetwork/srv/eng/catalog.search#/metadata/RMI_DATASET_AWS_10MIN"),
    ("RMI / KMI / IRM, synoptic stations (hourly)", "rmi_synop",
     "https://opendata.meteo.be/geonetwork/srv/eng/catalog.search#/metadata/RMI_DATASET_SYNOP"),
]


def build(ctx: ReportContext) -> Report:
    loc = ctx.loc
    stations = []
    for sd in ctx.stations:
        st = sd.station
        hours = [Hour(o.t, temp_c=o.temp_c, wind_ms=o.wind_ms, gust_ms=o.gust_ms, precip_mm=o.precip_mm)
                 for o in ctx.hours(sd)]
        stations.append(Station(st.code, st.name, st.lat, st.lon, st.distance_km, st.bearing,
                                network=f"RMI {st.network.upper()}", status=sd.status, hours=hours))
    sources = [SourceNote(name, rmi.LICENCE, url, status_in(ctx.snap, prefix)) for name, prefix, url in SOURCES]
    return Report("be", ctx.report_id, ctx.day.day, Place(loc.input_address, loc.matched_address, loc.lat, loc.lon,
                                                          loc.tz), stations, [], sources)
