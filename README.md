# Historical weather reports for insurance claims

Someone buys an address-specific historical weather report confirming conditions at a loss site — e.g. a $9.99 paid PDF — instead of getting it from free weather data or an enterprise forensic engagement.

- **Start here.** A deterministic PDF generator that takes one address + loss date and produces the $9.99 report for a single region, closing the four gaps the sample shows (station-pinned measurements, distance-and-bearing proximity, Storm Events database, hail/lightning feeds) — then sell a handful against the existing StormRecord report to see if claims adjusters pay.
- **Stop if.** Legally issues

This repository was handed off from BuildCase. Open it in Cursor, Claude Code, Replit, Bolt or any coding tool and ask it to start.

- `build-brief.md` — the full brief
- `AGENTS.md` — how to work on it
- `docs/build-plan.md` — the phases
- `docs/materials/` — files gathered along the way, each with a text reading beside it
## Running it

```sh
make setup                                   # create .venv and install
make report ADDRESS="401 N College Ave, Bloomington, IN" DATE=2026-02-19
make report ADDRESS="..." DATE=... LAT=39.1696 LON=-86.5386   # when the geocoder can't match the address
make test
make serve                                   # order page on http://localhost:8000 (+ /admin)
```

Reports are written to `reports/<report-id>.pdf`. Raw source responses are kept in `data/snapshots/` with
retrieval times and SHA-256 hashes. Re-running the same request replays the stored snapshot and gives a
byte-identical PDF. Use `.venv/bin/python -m wxreport.cli report ... --refresh` to re-retrieve everything.

## Selling it

`make serve` runs the order page. A buyer enters the address, loss date and email, confirms the geocoded location,
pays through creem.io, and is sent back to a status page that turns into a download link. The report is also
emailed through Resend from `report@weatherevidence.com`, with replies going to `support@weatherevidence.com`.
`/admin` (HTTP Basic auth, password `ADMIN_PASSWORD`) shows visitors, the funnel, revenue, where visitors came from,
why order forms were rejected, and every order, with retry and re-send buttons.

The operator is emailed (`ALERT_EMAIL`, default the support address) about every new sale, failed report, failed
report email, refund and dispute. creem's `refund.created` marks the order refunded; refunds themselves are issued
in the creem dashboard.

Configuration lives in environment variables; see `.env.example`. For a local dry run without creem, set
`ENVIRONMENT=development` and orders are marked paid at checkout, even if creem keys are set.

`.venv/bin/python -m wxreport.cli check` tests a filled-in `.env`: it fetches the creem product with the key (and
compares its price with `PRICE_CENTS`), and with `--email-to you@example.com` sends a test email through Resend.

### Testing a real creem payment locally

1. creem test mode: create a one-time $9.99 product, copy a `creem_test_…` API key and the product ID into `.env`,
   set `ENVIRONMENT=production` and `BASE_URL=http://localhost:8000`.
2. `npx @creem_io/cli listen --forward-to http://localhost:8000/webhooks/creem` and put the signing secret it prints
   in `CREEM_WEBHOOK_SECRET`. No public URL needed.
3. `make serve`, order a report, pay with card `4111 1111 1111 1111` (any future date, any CVC). The webhook
   arrives through the CLI, the report builds, and `/admin` shows the order as paid and ready.

### Limits and housekeeping

- Per-IP rate limits (`wxreport/ratelimit.py`): 10 order forms, 20 checkout clicks, 120 address suggestions,
  30 geocodes and 60 map-pin lookups per 10 minutes. Above that the visitor gets a 429.
- Geoapify (autocomplete) is used for at most `GEOAPIFY_DAILY_LIMIT` calls a UTC day (default 2,500 of the free
  3,000); after that suggestions come from Photon until midnight UTC.
- At start-up and then daily, the server deletes unpaid drafts older than `DRAFT_TTL_HOURS` (default 24) with
  their snapshots, and writes a consistent copy of the database to `DATA_DIR/backups/app-<date>.db.gz`
  (`BACKUP_KEEP`, default 14). Orders that reached checkout are never deleted: creem may still confirm them.

### Visit statistics (Umami)

Public pages load Umami (self-hosted at stats.huntingapps.io, cookieless) when `UMAMI_WEBSITE_ID` is set; empty in
development, so nothing is sent from localhost. The tracker is served from our own origin: the edge Caddy
(`huntingApps/deploy/edge/Caddyfile`) sends `/u/script.js` and `/u/api/send` on weatherevidence.com to Umami.
Order, status and admin pages carry no tracker (their addresses hold order tokens), and `static/analytics.js` strips
every query key but the filters, `day`, `loss_date` and `utm_*` before anything is sent. It also holds the events:
`order_cta`, `order_submit`, `sample_report`, `storm_day`, `storm_filter`. To leave your own visits out, open /admin
on each browser and device and press "Don't count this browser" (Umami's `umami.disabled` plus our `nostats` cookie).

### IndexNow (Bing)

With `INDEXNOW_KEY` set (8–128 letters, digits or dashes), the server answers `/<key>.txt` with the key and, 15
minutes after start-up and then daily, submits the sitemap's new and changed URLs (by `lastmod`) to
api.indexnow.org, which passes them to Bing, Yandex, Seznam and Naver. What was submitted is kept in
`DATA_DIR/indexnow.json`; the first run submits every URL. `wxreport indexnow` submits now, `--all` resubmits
everything. Nothing is sent from development (non-https or `.test`/`.local` base URLs). Google ignores IndexNow and
keeps reading `sitemap.xml`.

### How the code is organised (markets)

Shared code never names a country; it asks the order's market (`wxreport/markets/`, see
[docs/architecture guide](https://claude.ai/artifact/4EjZ6G7XopNjKkNHxr1527) for the reasoning):

- `wxreport/` is the shared core: config, order store, fulfilment, payments, email, snapshots, PDF primitives,
  geometry (`geo.py`), units, the page shell (`site.py`), the shared order flow (`orders.py`) and the app (`web.py`).
- `wxreport/markets/base.py` defines a `Market` (code, prefix, currency, languages, gather, render, email, units...);
  `wxreport/markets/__init__.py` registers them in `MARKETS`. Each order stores its `market`. Settings follow the
  market: `CREEM_PRODUCT_ID` and `PRICE_CENTS` for the US, `..._FR` for France.
- `wxreport/markets/<code>/` holds everything of one country: its data sources, report, pages, legal pages and
  emails. Its `web.register(app, ctx)` adds its routes, startup hooks and sitemap entries.
- `wxreport/report/` is the common report model in SI units (`model.py`), the source contract (`sources.py`, a
  failed source is "unavailable", never zero) and the standard sections (`sections.py`) every market can print in any
  of its languages. Each market fills the model in `markets/<code>/standard.py`.
- Words: `wxreport/i18n.py` loads one table per language (`<package>/i18n/<lang>.py`); `tests/test_i18n.py` checks
  every table has every key. France's page templates still hold their French and English text side by side
  (`t("…", "…")`).

Adding a country: create `wxreport/markets/<code>/` with `market.py` (its `Market`), `standard.py` and `web.py`,
register it in `MARKETS`, add its name to `wxreport/markets/i18n/*.py`. Before launch, check each of its government
data sources allows commercial use.

### Report types

One engine, one price. `wxreport/markets/us/reporttypes.py` lists the kinds: property (the default), car hail damage, car accident,
slip and fall on ice and frozen pipes. Property holds every record for an address and date. The others are short: each
answers one question, reads only the records for it (`ReportType.reads`) and has a chart where property has its map
(`wxreport/markets/us/focus.py`, `wxreport/markets/us/charts.py`, with `wxreport/markets/us/timeline.py` for the station's hours around the date). Car accident
and slip and fall also ask for a time. A kind other than property is part of the request, so its report has its own ID;
the property request is unchanged, so its reports keep theirs.

Each kind has a public page at `/reports/<slug>` (`wxreport/markets/us/report_pages.py`), listed in the Reports menu, on the home
page and at `/reports`, and orders through `/order?type=<slug>`. Samples are real reports, built with
`wxreport.cli report --type <slug> [--time HH:MM]` and stored as `static/sample-<slug>.pdf`.
Each kind's chart (`charts.py`, `focus.figure`) is drawn once for the PDF and the page alike. `scripts/make_report_art.py`
rebuilds the samples, their page images and the data on each report's page, and
`scripts/make_report_photos.py` crops and tones the card photos. Their sources and licences are in `report_pages.PHOTOS`
and are credited wherever the cards appear.

### Storm Reports

Public pages at `/storm-reports`: an index with a city search and a feed of recent storms, state hubs and city pages
("Plano, TX hail storm history") (`wxreport/markets/us/storms.py` for data and rules, `wxreport/markets/us/storm_pages.py` for pages, plan in
`docs/storm-reports-plan.md`). Data covers the whole US; pages exist only where a storm earned one:

- A city of 50,000+ (`wxreport/data/us_cities.csv`, 817 cities, built by `scripts/make_cities.py` from Census files
  and Wikidata) gets a page on its first hail of 1 inch or more, or tornado, within its radius on or after
  `PAGES_SINCE` (2026-10-21). The page shows the city's history since 2021 and is indexed once it has 3+ storm days.
- A city's centre is its Wikidata coordinate (downtown, where people put it), not the Census internal point. Its
  radius is 8 mi for most cities, more for sprawling ones (land area → equivalent circle + 2 mi, at most 20 mi:
  Phoenix 15, Dallas 12). Changing the city list re-links stored reports on the next sync (`wxreport storms relink`).
- Hail of 2 inches or more, or a tornado, tags that storm day "Major storm".

Data lives in `DATA_DIR/storms.db` (about 180 MB for 2021 to today), rebuilt from the sources whenever needed, so it
is not backed up.

- The server keeps it current: on first start with an empty database it loads every reviewed NCEI Storm Events year
  (about a minute), then fetches NWS Local Storm Reports for the last 3 days every hour and checks NCEI for a new
  edition daily. `STORM_SYNC=0` turns this off.
- `wxreport storms backfill | refresh | status` does the same by hand; `status` lists the pages that exist.

### Weather warnings (/warnings, /fr/alertes-meteo)

Official warnings in force and coming up, on a map with a list: NWS for the US, MeteoAlarm for Europe. The server
refreshes them every 15 minutes into `DATA_DIR/warnings.json` (`WARNINGS_SYNC=0` turns this off) and caches each NWS
zone outline it meets in `DATA_DIR/warning_zones/`. Base maps are committed under `wxreport/static/warnings/`;
`scripts/warning-maps/` rebuilds them. Sources, licence status and open points: [docs/warnings.md](docs/warnings.md).

### France (/fr)

A French edition for metropolitan France, in parallel to the US one (plan and status in `docs/fr-plan.md`):

- `wxreport/markets/fr/`: Météo-France hourly station files (`meteofrance.py`), daily values and observed phenomena
  (`quotidien.py`), the vigilance archive (`vigilance.py`), COMEPHORE rain at the address (`comephore.py`), BAN
  address search (`geocode.py`), Géorisques CatNat decrees (`catnat.py`), the A4 French PDF (`report.py`,
  `perils.py` for page 1, `chart.py`, `sections.py` with its pieces in `blocks.py`), pages and order flow (`site.py`,
  `web.py`), guides (`content.py`), CGV / confidentialité / mentions légales (`legal.py`) and the storm pages
  (`wind.py`). Each order's `market` column picks the market that builds it; the rest is shared.
- Paid with a separate euro creem product, `CREEM_PRODUCT_ID_FR`. The confirm page requires the buyer to waive the
  withdrawal right for immediate digital delivery (Code de la consommation L221-28 13°); the order logs `consent_fr`.
- Claim types (`KINDS` in `wxreport/markets/fr/__init__.py`: tempete, grele, eau, gel, route, autre) are picked on the order
  form and stored as `report_type` `fr-<type>`; they decide page 1's tiles and the order of the findings (gel and route get short reports led by their chart).
  Every report holds all the data. The report layout follows the US one; `scripts/fr_sample.py` rebuilds the
  samples and the /fr landing visuals (`wxreport/markets/fr/art.py`).
- `wxreport fr-report --address "10 Rue de Siam, 29200 Brest" --date 2023-11-02 --type tempete` builds one locally.
- `/fr/tempetes` (index → département → town, like the US Storm Reports; `wxreport/markets/fr/storms.py`,
  `storm_pages.py`) is built only from stored measurements: `wxreport fr-wind sync` (or `FR_WIND_SYNC=1`) loads each
  station's daily maximum gust, the daily hail/thunderstorm flags and the vigilance colours of storm days into
  `DATA_DIR/fr_wind.db`. A town of 20,000+ gets a page on its first storm (gust of 100 km/h or hail within its
  radius) from `PAGES_SINCE`. Until the first sync `/fr/tempetes` is a short noindex "loading" page.
- Hosts the server must reach: `meteofrance.s3.sbg.io.cloud.ovh.net` (the Météo-France files, vigilance bulletins,
  COMEPHORE and their lists),
  `www.data.gouv.fr` (fallback list), `data.geopf.fr` (addresses), `georisques.gouv.fr` (CatNat).

## Deploying

It runs on the shared host with huntingapps.io and narrator.guru: one container on the `edge` Docker network,
behind the shared Caddy in `huntingApps/deploy/edge/` (which already has the `weatherevidence.com` block). Budget:
`cpus: 1`, `mem_limit: 768m`; the core came out of the narrator's worker (`huntingApps/docs/18-the-shared-host.md`).

1. Point `weatherevidence.com` and `www.weatherevidence.com` at the host. Let DNS settle first: Caddy requests a
   certificate as soon as it reloads, and failures count against Let's Encrypt's rate limits.
2. Clone the repo to `~/weatherevidence` (next to `~/narrator`), `cp .env.example deploy/.env`, fill it in with live creem keys and
   `ENVIRONMENT=production`.
3. `docker compose -f deploy/compose.yml up -d --build`, then
   `docker compose -f deploy/compose.yml exec web python -m wxreport.cli check --email-to you@example.com`.
4. Reload the edge Caddy: `docker compose -f ~/huntingApps/deploy/edge/compose.yml restart caddy`.
5. In the creem dashboard, set the webhook URL to `https://weatherevidence.com/webhooks/creem`.
6. Before creem's account review: set `LEGAL_OWNER` and `LEGAL_ADDRESS` (the legal pages and `/imprint` say Draft
   until you do), make sure `support@weatherevidence.com` receives mail, and enter the same address in creem →
   Settings → Business Details. The review checks /terms, /privacy, the visible price and that email.
7. Off-host backups: root's cron runs `deploy/backup-offsite.sh` nightly with `BACKUP_REMOTE` set (instructions in
   the script). Until that runs, the only copies are on the same disk.

8. France (`/fr`, `/fr/en`): in creem create a one-time 9,99 € product with tax included in the price, and set
   `CREEM_PRODUCT_ID_FR` (same webhook, same key). Set `LEGAL_HOST` (the host's name | address | phone, required in
   the mentions légales) and `LEGAL_MEDIATOR` (a consumer mediator you have joined: French law requires one for
   consumer sales). Set `FR_WIND_SYNC=1` for the storm pages (a few GB downloaded once). `wxreport check` reports
   each of these. Then submit the sitemap in Google Search Console; it lists every France page with its hreflang
   pair (fr-FR / en-FR).

Everything is stored in the `weatherevidence_data` volume (`/data` in the container): `app.db` (orders and events),
`orders/<id>/` (snapshots and PDFs, ~12 MB per paid order) and `backups/`.
