# Weather warnings page

Every site works the same way (founder, 2027-01-01): it opens on its own country, and three tabs on every warnings page
lead to that country, to Europe and to the US, without leaving the site.

| Site | Opens on | Europe | US |
|---|---|---|---|
| US | `/warnings` (the US) | `/warnings/europe` | `/warnings` |
| France | `/fr/alertes-meteo` (France) | `/fr/alertes-meteo/europe` | `/fr/alertes-meteo/etats-unis` |
| Belgium | `/be/alertes-meteo`, `/be/nl/weerwaarschuwingen`, `/be/en/weather-warnings` | `…/europe`, `…/europa` | `…/etats-unis`, `…/verenigde-staten`, `…/us` |

Clicking a country or state opens its page on the same site, and "← Map of Europe" leads back. Old addresses (`?tab=us`,
`/fr/alertes-meteo/europe/france`) redirect. Each page has a left sidebar for the hazard, level and day (a Filters sheet
on phones). Belgium's page shows the RMI's own French or Dutch text, area names and page when the feed carries them
(`loc` on each row). On French and Dutch pages the European titles, which MeteoAlarm writes in English, are replaced by
the level and the hazard. France's and Belgium's ended warnings are kept at every level, because a report can follow.

While the data loads, a grey skeleton shows in place of the plain list (`skeleton()`); the list stays in the HTML for
search engines and readers without JavaScript. Each page asks only for its own part of the data
(`/api/warnings.json?tab=eu&region=FR`, about 10 kB; everything together is over 500 kB).

It is side information next to the reports: we republish what the official services
issue, unchanged, and make no forecast of our own. Decided by the founder on 2026-12-17, as an exception to the
brief's "no real-time or forecast data".

## On the French storm pages

Since 2027-01-01 the département and town pages under `/fr/tempetes` open with one "right now" block
(`wxreport/markets/fr/live.py`, `now_card`), which answers in this order: which storm is passing and the warning in force
with its hours; the highest gust or rain the bulletin expects; what to do; damage at home → our free check and report.
Météo-France's own text for the département is folded below, unchanged. Founder, 2027-01-01: no ranking of past storms,
technical facts and advice but no news, the report hook always there, and the search for another place at the end.

It comes from Météo-France's own bulletins (`CDP_CARTE_EXTERNE` and `CDP_TEXTES_VIGILANCE`, Licence Ouverte), read every
20 minutes, not from MeteoAlarm. It shows the bulletin's time, and no warning at all when our latest bulletin is over 26
hours old. The advice is our short wording of https://vigilance.meteofrance.fr/fr/consequences-conseils. We show no
live gusts of our own: the brief's "no real-time data" still holds there, and a day's gusts appear the next morning.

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

Each state and country has its own page under its site's Europe or US page: `/warnings/us/<state>`, `/fr/alertes-meteo/europe/<pays>`, `/be/nl/weerwaarschuwingen/europa/<land>`... Clicking the map opens these pages and the map page links to all of them. A page shows only that place's list. They are `noindex` and not in the sitemap (see below).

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

- **Only each site's own page is indexed**: `/warnings`, `/fr/alertes-meteo` and Belgium's three, in the sitemap (no
  hreflang between countries: their content differs). The Europe and US pages of the other sites and the state and country pages stay `noindex` (links still followed) and out of the sitemap for good: 93 pages × 2
  languages with the same template and warnings copied from the official services read to Google as scaled or
  doorway pages, and would have doubled the site in one day.
- **Google can render the page**: robots.txt allows `/api/warnings.json` (the rest of `/api/` stays blocked), and the
  strongest warnings are rendered into the HTML (`static_block`), not only in `<noscript>`. warnings.js replaces that
  block once it has drawn the map.
- **Honest lastmod**: the hubs' sitemap date is `state["changed"]`, the last time the warnings in force (id, level,
  end) changed, not the 15-minute fetch time.
- **Never an empty shell**: with no warning in force the page says so, and every page links to the storm records
  (US storm reports, French storm pages).

## On the US and Belgian storm pages

The same "right now" block opens the US city and state pages, the Belgian town pages and index, and the French
département and town pages (`wxreport/components/now.py`, fed by `markets/us/live.py`, `markets/be/live.py` and
`markets/fr/live.py`; tests in `tests/test_now_block.py`, `tests/test_components.py`). With no warning in force it says
"no warning at our 2:59 PM check" (the bulletin's time in France), never "no warning in force": a warning can be issued
after our last reading, so the block links the issuer's live page (weather.gov, meteo.be, vigilance.meteofrance.fr).
It reads the warnings already collected for the warnings pages: no new source, page or cost.

- **US**: a city gets the alerts naming its county or forecast zone (`data/us_city_zones.csv`, built by
  `scripts/make_us_city_zones.py`; run it again when a city is added). When the NWS drew an outline (tornado,
  thunderstorm, flash flood), the outline must also reach the city's radius. The US feed is read every 5 minutes
  (`US_REFRESH`), Europe every 15. Advice is from weather.gov/safety. A Watch never gives "take shelter" advice.
- **Belgium**: a town gets its province's RMI warnings, plus the coast's for Ostend and Knokke-Heist, in the page's language.
- A storm that has passed stays in the title for 3 days, dated by its own day.
- If our last reading is over 40 minutes old, the block says nothing about warnings.
