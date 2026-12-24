"""The US report in the common model (wxreport/report/model.py): what the standard sections print."""
from ...report.model import Hour, Place, Report, SourceNote, Station, Warning
from ...report.sources import status_in
from ...geo import KM_PER_MI
from .report import ReportContext

PUBLIC_DOMAIN = "US government work, public domain (17 U.S.C. § 105)"
# (name, snapshot source prefix, url): the public inputs a US report reads.
SOURCES = [
    ("NOAA NCEI Global Historical Climatology Network hourly (GHCNh)", "ghcnh",
     "https://www.ncei.noaa.gov/products/global-historical-climatology-network-hourly"),
    ("National Weather Service warnings (VTEC), via the Iowa Environmental Mesonet archive", "iem_vtec",
     "https://mesonet.agron.iastate.edu/vtec/"),
    ("NOAA NCEI Storm Events Database", "stormevents", "https://www.ncdc.noaa.gov/stormevents/"),
    ("NOAA NCEI Severe Weather Data Inventory (radar hail, lightning)", "swdi_nx3hail", "https://www.ncei.noaa.gov/swdi/"),
]


def build(ctx: ReportContext) -> Report:
    loc = ctx.loc
    stations = []
    for sd in ctx.stations:
        st = sd.station
        hours = [Hour(o.t, temp_c=o.values.get("temperature"), wind_ms=o.values.get("wind_speed"),
                      gust_ms=o.values.get("wind_gust")) for o in sd.log_obs]
        pk = sd.peak_gust()          # a "PK WND" remark can beat every gust field: keep it as its own hour
        if pk and pk[2] != "gust":
            hours = sorted([*hours, Hour(pk[0], gust_ms=pk[1])], key=lambda h: h.t)
        pr = sd.precipitation(ctx.day)   # METAR totals run since the last routine report: use the station's total
        stations.append(Station(st.id, st.name, st.lat, st.lon, st.distance_mi * KM_PER_MI, st.bearing,
                                network=sd.network, status=sd.status, hours=hours,
                                precip_total_mm=pr[0] if pr and pr[1] else None,
                                precip_gaps=pr[2] if pr and pr[1] else None))
    warnings = [Warning(w.name, f"NWS {w.wfo}", w.issue, w.expire) for w in ctx.warnings]
    sources = [SourceNote(name, PUBLIC_DOMAIN, url, status_in(ctx.snap, prefix)) for name, prefix, url in SOURCES]
    return Report("us", ctx.report_id, ctx.day.day, Place(loc.input_address, loc.matched_address, loc.lat, loc.lon,
                                                          loc.tz), stations, warnings, sources)
