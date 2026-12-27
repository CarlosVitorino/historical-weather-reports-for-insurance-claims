"""The French report in the common model (wxreport/report/model.py): what the standard sections print."""
from ...report.model import Hour, Place, Report, SourceNote, Station, Warning
from ...report.sources import status_in
from . import comephore, meteofrance, vigilance
from .report import ReportContext

ETALAB = "Licence Ouverte / Etalab 2.0"
# (name, snapshot source prefix, url): the public inputs a French report reads.
SOURCES = [
    ("Météo-France, données climatologiques horaires", meteofrance.PREFIX,
     "https://meteo.data.gouv.fr/datasets/donnees-climatologiques-de-base-horaires"),
    ("Météo-France, réanalyse COMEPHORE", comephore.NAME, "https://meteo.data.gouv.fr"),
    ("Météo-France, vigilance météorologique", vigilance.NAME, "https://vigilance.meteofrance.fr"),
    ("Géorisques, arrêtés de catastrophe naturelle", "georisques_catnat", "https://www.georisques.gouv.fr"),
]


def build(ctx: ReportContext) -> Report:
    loc = ctx.loc
    stations = []
    for sd in ctx.stations:
        st = sd.station
        hours = [Hour(h.t, temp_c=h.temp, wind_ms=h.ff, gust_ms=h.fxi, precip_mm=h.rr1) for h in ctx.day_hours(sd)]
        stations.append(Station(st.num, st.name, st.lat, st.lon, st.distance_km, st.bearing,
                                network="Météo-France", hours=hours))
    warnings = []
    if ctx.vigilance and ctx.vigilance.available:
        warnings = [Warning(f"vigilance {vigilance.COLOURS[s.colour]} {p.name}", "Météo-France", s.start, s.end,
                            level=vigilance.COLOURS[s.colour])
                    for p in ctx.vigilance.phenomena for s in p.spells]
    sources = []
    for name, prefix, url in SOURCES:
        if prefix == vigilance.NAME and ctx.vigilance and not ctx.vigilance.available:   # e.g. before the archive
            sources.append(SourceNote(name, ETALAB, url, "unavailable", ctx.vigilance.note or ""))
        else:
            sources.append(SourceNote(name, ETALAB, url, status_in(ctx.snap, prefix)))
    return Report("fr", ctx.report_id, ctx.day.day, Place(loc.input_address, loc.matched_address, loc.lat, loc.lon,
                                                          loc.tz), stations, warnings, sources)
