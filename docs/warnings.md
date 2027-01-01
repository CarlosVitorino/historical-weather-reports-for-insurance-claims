# Weather warnings page

`/warnings` (US site, English, US tab first) and `/fr/alertes-meteo` (French site, Europe tab first) show the
official weather warnings in force and coming up, as a map or a list, with a left sidebar for the view, hazard, level
and one or more countries or states (a Filters sheet on phones). The Belgian site has its own page, Belgium only, in its three languages: `/be/alertes-meteo`, `/be/nl/weerwaarschuwingen`,
`/be/en/weather-warnings` (`warnings_page.be_page`). It shows the RMI's warnings by province, with the RMI's own French
or Dutch text, area names and warnings page when the feed carries them (`loc` on each row), and its ended warnings at
every level, like France's, because the Belgian report can follow. It is side information next to the reports: we republish what the official services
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

**Launch decision (founder, 2026-12-18):** both tabs go live now. The warnings are complementary information next to the reports, not sold themselves, so the founder accepts launching before MeteoAlarm answers. MeteoAlarm has still not confirmed that commercial use is allowed (sources disagree). Ask
meteoalarm@geosphere.at, and ask in the same email for the shapes of their EMMA_ID areas, which would let the
Europe map show regions instead of whole countries.

## The report link

The bottom-of-page "get the report" box was dropped: a report records what happened, a warning says what may
happen, so selling one next to the other mixed the two. Instead, the "Ended (last 3 days)" view lists warnings
whose end time has passed, and those in the US and in France carry a "Record of that day" link,
which opens the order page with that date filled in.

## State and country pages

Each state and country has its own page: `/warnings/us/<state>`, `/warnings/europe/<country>`, and on the French site `/fr/alertes-meteo/etats-unis/<state>` and `/fr/alertes-meteo/europe/<pays>`. Clicking the map opens these pages and the map page links to all of them. A page shows only that place's list. They are `noindex` and not in the sitemap (see below).

## Ended US warnings

The NWS active feed drops a warning once it ends, so the server alone only sees the warnings that end while it runs. Once an hour it also reads the last 3 days of NWS alerts (`/alerts?start=…&region_type=land`) and keeps the last message of each warning that has ended. A warning whose last message is a cancellation is left out.

## European country maps

Each European country page shows that country's MeteoAlarm warning areas, coloured by the highest warning in each one. Clicking an area lists only that area's warnings.
- Shapes come from MeteoAlarm's own geocode file and alias list (https://gitlab.com/meteoalarm-pm-group/documents). They are built into `wxreport/static/warnings/eu/<ISO>.json` and `eu-aliases.json` by `scripts/warning-maps/build-eu-areas.mjs`. Re-run the script when MeteoAlarm publishes a new geocode file.
- Each warning row carries `zones`, the EMMA_ID areas it covers. Some services send NUTS2/NUTS3/WARNCELLID/CISORP/FIPS codes instead, and these are mapped to EMMA_ID through the alias list. Services that send polygons instead (Norway, Sweden, Switzerland, Estonia, Latvia, Slovenia) get a `poly` path drawn on the country's outline (Natural Earth).
- The UK, Luxembourg and Israel send neither codes nor polygons, so their pages show the list without a map.
- Licence: the repository states no licence. We use the file under the same MeteoAlarm terms as the warnings themselves, and the commercial-use question to MeteoAlarm should cover it too.

## Search engines

Decided by the founder on 2026-12-18, from the plan "Warnings page: SEO and go-live plan":

- **Only the two hubs are indexed**: `/warnings` and `/fr/alertes-meteo`, in the sitemap with en/fr alternates. The
  state and country pages stay `noindex` (links still followed) and out of the sitemap for good: 93 pages × 2
  languages with the same template and warnings copied from the official services read to Google as scaled or
  doorway pages, and would have doubled the site in one day.
- **Google can render the page**: robots.txt allows `/api/warnings.json` (the rest of `/api/` stays blocked), and the
  strongest warnings are rendered into the HTML (`static_block`), not only in `<noscript>`. warnings.js replaces that
  block once it has drawn the map.
- **Honest lastmod**: the hubs' sitemap date is `state["changed"]`, the last time the warnings in force (id, level,
  end) changed, not the 15-minute fetch time.
- **Never an empty shell**: with no warning in force the page says so, and every page links to the storm records
  (US storm reports, French storm pages).
