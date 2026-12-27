"""The standard report's words in English. Keys are what the sections ask for; {fields} are filled in."""
MESSAGES = {
    "title": "Historical weather report",
    "product": "Weather Evidence Report",
    "footer": "{product} · {domain} — Page {page} of {total} — ID: {report_id}",
    "decimal": ".",
    "months": "January,February,March,April,May,June,July,August,September,October,November,December",
    "date": "{month} {day}, {year}",
    "compass": "N,NNE,NE,ENE,E,ESE,SE,SSE,S,SSW,SW,WSW,W,WNW,NW,NNW",
    "missing": "—",
    "partial": "at least {value}",
    "unavailable": "not available",

    "cover.address": "Address",
    "cover.matched": "Located as",
    "cover.date": "Date of loss",
    "cover.tz": "Local day, {tz}",
    "cover.id": "Report ID",

    "short.heading": "Short answer",
    "short.gust": "Highest gust measured: {speed} at {station}, {distance} {direction} of the address, at {time}.",
    "short.no_gust": "No station within reach measured a gust on this date.",
    "short.precip": "Precipitation at {station} ({distance} {direction}): {amount}.",
    "short.no_precip": "No nearby station reported a precipitation amount for this date.",
    "short.temp": "Temperature at {station}: low {low}, high {high}.",
    "short.warnings": "{n} official warning(s) covered the address during the day.",
    "short.no_warnings": "No official warning covered the address during the day.",

    "stations.heading": "Stations and what they measured",
    "stations.intro": "Each value names the station that measured it and where it stands from the address.",
    "stations.col.station": "Station",
    "stations.col.where": "Distance",
    "stations.col.gust": "Peak gust",
    "stations.col.wind": "Max wind",
    "stations.col.temp": "Low / high",
    "stations.col.precip": "Precipitation",
    "stations.partial": "“at least”: the station did not report every hour, so its total is a minimum.",
    "stations.none": "No station reported on this date.",

    "warnings.heading": "Official warnings",
    "warnings.col.name": "Warning",
    "warnings.col.issuer": "Issued by",
    "warnings.col.from": "From",
    "warnings.col.to": "Until",
    "warnings.none": "None in force at the address during the day.",

    "limits.heading": "What this report can and cannot say",
    "limits.text": "Stations measure the weather where they stand, not at the address; the nearer the station, the "
                   "closer its values are to what happened at the address. A value missing from a station's record "
                   "is shown as missing, never as zero. This report states what public government sources "
                   "recorded; it is not an inspection of the property or an opinion on the cause of a loss.",

    "sources.heading": "Sources",
    "sources.col.name": "Source",
    "sources.col.licence": "Licence",
    "sources.col.status": "Status",
    "sources.ok": "read",
}
