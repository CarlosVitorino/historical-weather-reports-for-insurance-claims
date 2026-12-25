"""The multi-day report's words in English. Keys are what pdf.py and pages.py ask for; {fields} are filled in."""
MESSAGES = {
    # -- formats --------------------------------------------------------------------------------------------------
    "decimal": ".",
    "months": "January,February,March,April,May,June,July,August,September,October,November,December",
    "months_short": "Jan,Feb,Mar,Apr,May,Jun,Jul,Aug,Sep,Oct,Nov,Dec",
    "weekdays": "Mon,Tue,Wed,Thu,Fri,Sat,Sun",
    "date": "{month} {day}, {year}",
    "date_short": "{month} {day}",
    "compass": "N,NNE,NE,ENE,E,ESE,SE,SSE,S,SSW,SW,WSW,W,WNW,NW,NNW",
    "missing": "—",
    "partial": "≥ {value}",
    "unavailable": "not available",
    "period": "{start} to {end}",
    "days": "{n} days",
    "one_day": "1 day",

    # -- PDF ------------------------------------------------------------------------------------------------------
    "title": "Weather over several days",
    "product": "Weather Evidence multi-day report",
    "footer": "{product} · {domain} — Page {page} of {total} — ID: {report_id}",
    "cover.address": "Address",
    "cover.matched": "Located as",
    "cover.period": "Period",
    "cover.days": "Days",
    "cover.days_value": "{n}, each a local calendar day ({tz})",
    "cover.id": "Report ID",
    "cover.intro": "What the nearest public weather stations measured on each day of the period: lowest and highest "
                   "temperature, rain and the highest gust. Every value names the station that measured it and "
                   "where it stands from the address.",

    "sum.heading": "The period at a glance",
    "sum.col.what": "Count of days",
    "sum.col.n": "Days",
    "sum.col.which": "Which days",
    "sum.rain_low": "Rain of {amount} or more",
    "sum.rain_high": "Rain of {amount} or more",
    "sum.frost": "Lowest temperature below {temp}",
    "sum.gust_low": "Gust of {speed} or more",
    "sum.gust_high": "Gust of {speed} or more",
    "sum.no_data": "no reading",
    "sum.none": "none",
    "sum.missing_days": "{n} of the {total} days have no reading at this station, so they are not counted.",
    "sum.facts": "Totals and extremes",
    "sum.total_rain": "Rain over the period",
    "sum.wettest": "Wettest day",
    "sum.strongest": "Strongest gust",
    "sum.coldest": "Coldest night",
    "sum.warmest": "Warmest day",
    "sum.at": "{value} on {day}",
    "sum.at_time": "{value} on {day} at {time}",
    "sum.no_station": "No station within reach reported this quantity during the period.",

    "ref.heading": "Reference stations",
    "ref.intro": "Each quantity is read at the nearest station that measures it. A day that station did not report "
                 "stays empty: the report never fills it from another station.",
    "ref.col.what": "Quantity",
    "ref.col.station": "Station",
    "ref.col.where": "From the address",
    "ref.col.days": "Days reported",
    "ref.temp": "Temperature",
    "ref.precip": "Rain",
    "ref.gust": "Gusts",

    "daily.heading": "Day by day",
    "daily.intro": "Temperature at {temp}; rain at {precip}; gusts at {gust}. “≥” marks a rain total that leaves out "
                   "hours the station did not report: the real amount is at least that.",
    "daily.col.date": "Date",
    "daily.col.low": "Low",
    "daily.col.high": "High",
    "daily.col.precip": "Rain",
    "daily.col.gust": "Highest gust",
    "daily.col.marks": "Thresholds",
    "daily.none": "no station",
    "mark.rain": "rain",
    "mark.heavy": "heavy rain",
    "mark.frost": "frost",
    "mark.wind": "wind",
    "mark.storm": "storm",

    "stations.heading": "Every station, day by day",
    "stations.intro": "The stations around the address, nearest first, each with its own measurements.",
    "stations.title": "{name} · {distance} {direction} · {network}",
    "stations.col.wind": "Highest wind",
    "stations.no_report": "This station published no observation for the period.",
    "stations.none": "No station within reach published observations for the period.",

    "warnings.heading": "Official warnings in the period",
    "warnings.col.name": "Warning",
    "warnings.col.issuer": "Issued by",
    "warnings.col.from": "From",
    "warnings.col.to": "Until",
    "warnings.none": "No official warning covered the address during the period.",
    "warnings.not_read": "This report does not include warnings for this country.",

    "limits.heading": "What this report can and cannot say",
    "limits.text": "Stations measure the weather where they stand, not at the address; the nearer the station, the "
                   "closer its values are to what happened at the address. A value missing from a station's record "
                   "is shown as missing, never as zero, and a day with no reading is never counted as a dry or calm "
                   "day. The thresholds are common reference values, not the terms of any contract or policy: compare "
                   "each day with the terms that apply to you. This report states what public government sources "
                   "recorded; it is not an inspection of the site or an opinion on the cause of a loss or a delay.",

    "sources.heading": "Sources",
    "sources.col.name": "Source",
    "sources.col.licence": "Licence",
    "sources.col.status": "Status",
    "sources.ok": "read",
    "sources.notes": "Not read when the report was built: {notes}",

    # -- page -----------------------------------------------------------------------------------------------------
    "name": "Several days",
    "menu": "Every day from one date to another, up to 31 days",
    "page.title": "Weather report over several days for an address — {price}",
    "page.description": "Every day from one date to another, up to 31 days, at the weather stations nearest an "
                        "address: low and high temperature, rain, highest gust. {price} for 1 to 31 days.",
    "page.eyebrow": "Weather over several days",
    "page.h1": "Every day of a period, at your address.",
    "page.lede": "Pick a first and a last day, up to 31 days. The report gives each day's low and high temperature, "
                 "rain and highest gust at the nearest weather stations, and counts the days over the usual "
                 "thresholds. {price} for the whole period, whatever its length.",
    "page.points": "Up to 31 days|One price, {price}|PDF in a few minutes",
    "page.form_title": "Address and period",
    "page.uses_title": "What people use it for",
    "page.uses": "Delays on a building site|Count the days of rain, frost or wind a builder claims, or check them, "
                 "day by day at the nearest station.##Damage that built up|A leak, damp or a roof that gave way after "
                 "a wet or freezing spell: the whole spell, not just the day it was found.##A storm over several "
                 "days|Gusts and rain from the first to the last day.##Unsure of the "
                 "date|The weeks around the loss, so the right day shows in the record.",
    "page.inside_title": "What's in the report",
    "page.inside": "A summary of the period: days with rain, frost and strong gusts, and the extremes|A day-by-day "
                   "table at the reference stations, with each station's distance and direction|Every nearby "
                   "station's own days|Sources, licences and limits",
    "page.inside_warnings": "The official warnings of the period",
    "page.preview_title": "A day-by-day table, like this",
    "page.preview_note": "Example rows. Your report shows the measured values for your address and dates.",
    "page.compare_title": "One day or several?",
    "page.compare": "For one date of loss, the standard report ({single}) goes into the day hour by hour. For a "
                    "stretch of days, this report lays every day side by side.",
    "page.faq_title": "Questions",
    "page.faq": "Is the price the same for 2 days and for 31?|Yes: {price} for any period from 1 to 31 days.##How far "
                "back can I go?|From {min_year}, up to yesterday.##Which stations are used?|The nearest public weather "
                "stations that reported during the period. Each value names its station, with its distance and "
                "direction from the address.##What if a station missed a day?|That day stays empty. The report never "
                "fills a gap with another station's value or counts it as a dry day.",
    "form.address": "Address",
    "form.address_ph": "Start typing the address",
    "form.map_hint": "Or click the map. The address and the pin stay in sync.",
    "form.pinned": "Pinned",
    "form.map_note": "Type the address above or click the place on the map.",
    "form.lat": "Latitude",
    "form.lon": "Longitude",
    "form.start": "First day",
    "form.end": "Last day",
    "form.span": "Up to 31 days, both included. Dates from {min} to yesterday.",
    "form.report_lang": "Report language",
    "form.email": "Email for the report",
    "form.email_ph": "you@example.com",
    "form.continue": "Continue",
    "form.fine": "Next you see the exact location and the period before paying {price}.",
    "form.count": "{n} days",

    "err.email": "Enter a valid email address: the report is sent there.",
    "err.start": "Enter the first day.",
    "err.end": "Enter the last day.",
    "err.order": "The last day comes before the first. Swap them, or pick the dates again.",
    "err.too_long": "That is {n} days. Pick 31 days or fewer.",
    "err.too_old": "Reports cover dates from {min}.",
    "err.not_over": "The last day isn't over yet at that address. Reports cover past days only.",
    "err.coords": "Latitude and longitude must be numbers.",
    "err.both": "Enter both latitude and longitude, or neither.",
    "err.no_address": "Enter the address, or place a pin on the map.",
    "err.not_found": "We couldn't find that address. Pick a suggestion, add the postcode and town, or place a pin on "
                     "the map.",
    "err.down": "The address service didn't answer. Try again in a minute, or place a pin on the map.",
    "err.outside": "That place is outside the area this site covers.",
    "err.title": "Check your details",

    # -- confirm and status ---------------------------------------------------------------------------------------
    "confirm.title": "Check your order",
    "confirm.step": "Step 2 of 3",
    "confirm.location": "Location",
    "confirm.report": "Report",
    "confirm.report_value": "Weather over several days: temperature, rain and gusts, day by day",
    "confirm.period": "Period",
    "confirm.lang": "Language",
    "confirm.to": "Sent to",
    "confirm.price": "Price",
    "confirm.price_note": "for the whole period · one report, no subscription",
    "confirm.vat": "incl. VAT",
    "confirm.pay": "Pay {price}",
    "confirm.edit": "Change details",
    "confirm.pin": "The report is centred on the pin shown. If it isn't the right place, choose Change details and "
                   "move the pin.",
    "confirm.not_ready": "Payments are not configured on this server yet.",
    "confirm.map": "Map of the report location",
    "confirm.how_pin": "map pin {lat}, {lon}",
    "confirm.how_address": "address match",
    "status.step": "Step 3 of 3",
    "status.heading": "Your weather report",
    "status.wait.title": "Waiting for payment",
    "status.wait.head": "Waiting for payment confirmation…",
    "status.wait.text": "This page refreshes by itself. If you closed the payment page before paying, nothing was "
                        "charged.",
    "status.building.title": "Building your report",
    "status.building.head": "Payment received: building your report",
    "status.building.text": "Reading every station's records for the {n} days. This usually takes a few minutes. "
                            "This page refreshes by itself, and the report is also emailed to {email}.",
    "status.ready.title": "Your report is ready",
    "status.ready.id": "Report ID",
    "status.ready.download": "Download the PDF",
    "status.ready.keep": "Bookmark this page to download it again.",
    "status.ready.sent": "A copy was emailed to {email}.",
    "status.ready.sending": "We're emailing a copy to {email}.",
    "status.refunded": "This order was refunded",
    "status.failed.title": "We're on it",
    "status.failed.head": "Your payment is safe, but the report hit a problem",
    "status.failed.text": "We've been notified and will email {email} with the report or a refund.",
    "status.unavailable.title": "Payment unavailable",
    "status.unavailable.text": "We couldn't open the payment page. Nothing was charged. Please try again in a minute.",
    "status.unavailable.retry": "Try again",

    # -- email ----------------------------------------------------------------------------------------------------
    "mail.subject": "Your weather report for {period} — {report_id}",
    "mail.ready": "Your multi-day weather report is ready.",
    "mail.download": "Download the report (PDF)",
    "mail.attached": "the PDF is also attached.",
    "mail.id": "Report ID",
    "mail.about": "The report compiles public weather records ({sources}). It is not a certified government record "
                  "or an expert opinion. Keep the report ID: the same ID always identifies the same file.",
    "mail.waiver": "Before paying, you asked for this digital content to be delivered immediately and acknowledged losing your right of withdrawal once it is delivered.",
    "mail.help": "Questions or a problem with the report? Reply to this email or write to",
}
