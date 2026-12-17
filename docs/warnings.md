# Weather warnings page

`/warnings` (US site, English, US tab first) and `/fr/alertes-meteo` (French site, Europe tab first) show the
official weather warnings in force and coming up, as a map or a list, with a left sidebar for the view, hazard, level
and one or more countries or states (a Filters sheet on phones). It is side information next to the reports: we republish what the official services
issue, unchanged, and make no forecast of our own. Decided by the founder on 2026-12-17, as an exception to the
brief's "no real-time or forecast data".

## Sources

| Tab | Source | Licence | Notes |
|---|---|---|---|
| US | NWS `api.weather.gov/alerts/active` | Public domain | Marine-only products and statements left out. Advisory and Watch → level 2, Warning → 3, Extreme severity → 4. Zones drawn from `api.weather.gov/zones/...`, projected like the base map (`wxreport/usmap.py`). |
| Europe | MeteoAlarm JSON feeds `feeds.meteoalarm.org/api/v1/warnings/feeds-<country>` (Atom feed for the Netherlands and Israel, whose JSON carries 30+ MB of polygons) | Terms equivalent to CC BY 4.0, plus MeteoAlarm's own conditions | Yellow, orange and red; green is left out. |
| Base maps | us-atlas (US Census), world-atlas (Natural Earth) | Public domain | Built by `scripts/warning-maps/build.mjs`. |

## MeteoAlarm conditions and what the page does

- Name the source as "EUMETNET – MeteoAlarm" for several countries, or the national service for one: the source
  line does the first, each warning names its issuer.
- Show the issue time: each warning shows "issued ...".
- Link to meteoalarm.org: the source line, and each warning links to its MeteoAlarm area page.
- Carry their disclaimer: **to do**, the exact wording is on meteoalarm.org (blocked from the build environment);
  the page has our own "may be incomplete, only the official sites are authoritative" line until then.
- Don't change the warnings: levels, times and areas are shown as issued.

**Open before launch:** MeteoAlarm has not confirmed that commercial use is allowed (sources disagree). Ask
meteoalarm@geosphere.at, and ask in the same email for the shapes of their EMMA_ID areas, which would let the
Europe map show regions instead of whole countries.

## The report link

The bottom-of-page "get the report" box was dropped: a report records what happened, a warning says what may
happen, so selling one next to the other mixed the two. Instead, the "Ended (last 3 days)" view lists warnings
whose end time has passed, and those in the US and in France carry a "Record of that day" link,
which opens the order page with that date filled in.
