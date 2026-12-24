# France (/fr) — plan and status

Decided by the founder on 2026-12-08: open France at **9,99 € TTC**, cheaper than every alternative (Météo-France's
own certificate at about 60–75 €, and the paid resellers). The bet: people who dispute a refused storm claim will pay
for a relevé that pins each measurement to a named station with its distance and direction. The hard part is
getting found, so SEO was built in from the start. Research: `docs/reports/France check - demand, competitors and
data.md`. Season: the storm peak runs from October to March, so the launch lands in season.

## What a buyer gets

Broadened on 2026-12-08 at the founder's request (the wind-only first version read as a niche product): the report
now answers **"what did the weather do at my address that day"** for every weather claim, like the US report.

One A4 PDF in French for an address in metropolitan France and a date from 2000 onwards. The buyer picks a claim
type on the order form (tempête, grêle/orage, pluie/dégât des eaux/inondation, gel/neige, accident de la route,
autre); it only decides what page 1 shows first. Every report holds all the data:

Layout reworked on 2026-12-10 after a review against French competitors (`wxreport/markets/fr/sections.py`, with
its building blocks in `blocks.py`; the previous layout was retired): a competitor's certificate is one page, so page 1 is the whole
answer (a one-sentence verdict for the claim type, the map, four tiles and the day's curve); page 2 keeps the claim
type's own findings plus any other phenomenon only when something happened ("Rien de signalé" for the rest), the
gusts of the stations that measure wind and the days around; everything else moves to labelled "Annexes
techniques" (one hour-by-hour table, warnings, observed phenomena, rain, limits, compact sources, the rows as
published). Samples went from 9-15 pages to 5-7. The description below is the earlier layout, kept for reference.

Earlier layout, aligned with the US report on 2026-12-08:

- **Page 1**: address, reference, claim type and date; the IGN map of stations with a legend; four key-fact tiles
  chosen by claim type (`perils.tiles`, e.g. tempête: strongest gust, stations at 100 km/h, vigilance vent, rain at
  the address; gel: lowest temperature, hours at 0 °C or below, hours at -5 °C over 8 days, longest frost spell).
- **Page 2, Localisation and Constatations**: one row per phenomenon, in claim-type order, each with its station,
  distance and direction:
  - Vent: strongest gust at the nearest station, strongest within 30 km, stations at 100 km/h.
  - Pluie: rain at the address itself (COMEPHORE, 1 km, hour by hour), nearest hourly gauge, wettest daily gauge.
  - Orage, grêle: observed by the main stations (absence at a station is not absence at the address).
  - Gel, neige, verglas: min/max temperature, hours at 0 °C or below, road surface temperature, snow depth.
  - Brouillard, visibilité: lowest visibility, hours under 1 km, fog observed.
  - Vigilance: colours in force in the département, hour spans in Paris time (archive from 2022-11-28).
  - Catastrophe naturelle: decrees for the commune around the date.
  Then the day hour by hour (gusts, rain at the address, temperature).
- Then: vigilance table, phenomena observed D-1/D/D+1, rain at the address hour by hour, daily rain and
  temperatures of every station within 30 km, gusts by station, days around, hour-by-hour tables, CatNat, limits,
  sources with SHA-256, and **Annexe**: the Météo-France rows as published (the report's columns, Courier tables).
- **Short reports** for gel and route (like the US frozen-pipes and car-accident reports): page 1 leads with their
  chart (gel: 8 days of temperature with frost hours shaded; route: visibility, rain, air and road temperature),
  then their own section, Constatations and the annex. Samples: `exemple-gel.pdf` (Brest, 11 Feb 2021) and
  `exemple-route.pdf` (Brest, 20 Nov 2026).
- **Gaps are never hidden.** A station that stopped transmitting (Pointe du Raz during Ciarán) shows "au moins …
  (N h sans mesure)". Doubtful or raw values carry their Météo-France quality label. COMEPHORE is published one to
  two months after each month: for recent dates the report says so and uses the gauges.

Checked against live data on 2026-12-08: 10 Rue de Siam, Brest, 2 November 2023 (Ciarán) gives Brest-Guipavas
156 km/h at 03h26 (the figure Météo-France published), 20.3 mm of rain at the address (Quimper station 49.9 mm =
COMEPHORE cell 49.9 mm on a cross-check), a thunderstorm observed at Lanvéoc, and red "vent violent" vigilance from
00h to 06h. This report is the public sample
(`wxreport/static/fr/exemple-releve.pdf`, `scripts/fr_sample.py`).

The /fr landing page mirrors the US home's visuals, all drawn from this sample (`wxreport/markets/fr/art.py`, written by
`scripts/fr_sample.py` to `static/fr/art.json`, `carte-*.svg` and `exemple-p<N>.webp`): the gust curve at
Brest-Guipavas, the rain bars at the address and the vigilance/observed rows in "Ce que vous obtenez"; one photo or
data-drawn card per claim type linking to the order form with that type (photos shared with the US cards, credited);
and a gallery of five sample pages.

One page per claim type, like the US report pages (`wxreport/markets/fr/releves.py`, `/fr/releves/<slug>`): tempete,
grele-orage, pluie-inondation, gel-canalisations, accident-route. Each has its own real sample, chosen to show what
that report is for without crowding it with events: Brest during Ciarán (wind), Pusignan on 13 Aug 2024 (hail and a
thunderstorm observed at Lyon-Saint-Exupéry 3.3 km away, 19.3 mm in one hour), Rive-de-Gier on 17 Oct 2024 (124 mm at
the address, red "crues" vigilance, CatNat), Brest in the February 2021 cold spell, Brest on a foggy evening. The
header has a Relevés menu (full report first, then the five types) and, on the right, a region picker (United
States / France) on both editions. The France row carries a Français | English switch.

English edition of the France site (`/fr/en`, `/fr/en/order`, `/fr/en/reports/<slug>`): same addresses, price and
flow, written in English for English-speaking residents of France. French stays the default. The switch takes you to
the same page in the other language. An order keeps the language it was placed in: its confirm, status and email
pages follow it, and `?lang=fr|en` on the private order pages changes it. The PDF report itself, the guides, the
storm pages and the legal pages stay in French: the report is the document filed with a French insurer, and the
legal texts are the binding French versions.

## Sources (all public, Licence Ouverte / Etalab 2.0 or equivalent)

| Source | Use | Host |
|---|---|---|
| Météo-France, données climatologiques de base horaires | Station measurements | meteofrance.s3.sbg.io.cloud.ovh.net (listed in data.gouv.fr's catalogue) |
| Météo-France, données climatologiques de base quotidiennes (RR-T-Vent, autres paramètres) | Daily rain/temperature of every station; observed hail, thunderstorm, snow, ice, fog | same store, `BASE/QUOT/` |
| Météo-France, réanalyse COMEPHORE | Hourly rain on a 1 km grid at the address (since 1997; read by HTTP range from the monthly tar, index cached) | same store, `REANALYSES/COMEPHORE/` |
| Météo-France, archive des vigilances | Warning colours in force by département (since 2022-11-28) | same store, `data/vigilance/` |
| IGN Plan IGN v2 (WMTS) | Map background | data.geopf.fr |
| Base Adresse Nationale via the IGN Géoplateforme | Address search and reverse | data.geopf.fr |
| Géorisques (GASPAR) | CatNat decrees | georisques.gouv.fr |

The data.gouv.fr API resets connections from some cloud addresses, so the file list comes from the object store
first, with data.gouv.fr as fallback and the last list kept on disk.

## SEO

- One domain, subfolder `/fr`, `lang="fr"`, `og:locale fr_FR`. `hreflang` en-US / fr-FR / x-default on both home
  pages and as `xhtml:link` in the sitemap.
- JSON-LD: Product in EUR on `/fr`, Article + BreadcrumbList on guides and storm pages.
- **Guides** aimed at what people search after a weather claim: certificat d'intempérie, the 100 km/h rule,
  contesting a refusal, hail, heavy rain / water damage / CatNat, frozen pipes and snow, vigilance history, road
  accidents (ice, fog), the nearest weather station, weather history for a date; plus a methodology page.
- **Storm pages** (`/fr/tempetes`), the US Storm Reports logic on French data (`wxreport/markets/fr/storms.py`,
  `storm_pages.py`), built only from stored measurements:
  - A strict tree: index → département (`/fr/tempetes/finistere`) → town (`/fr/tempetes/finistere/brest`). Towns
    are the 455 communes of metropolitan France with 20,000+ people (`wxreport/data/fr_communes.csv`, from IGN ADMIN
    EXPRESS via `scripts/make_fr_communes.py`; centre = the town hall, radius 15 km, 18 km from 100,000 people, 22 km
    from 300,000).
  - A town's **storm day**: a station below 800 m within its radius measured a gust of 100 km/h or more, or a station
    within it observed hail (daily `autres-parametres` flags). Thunderstorms are shown but don't make a storm day.
  - A town **page is created** on its first storm day on or after `PAGES_SINCE` (2026-10-01) and then shows its whole
    history since 2020: new towns appear as new storms happen, as in the US.
  - The French "major storm": a **Vigilance orange / rouge** tag (vent violent or orages in the town's département),
    from the vigilance archive (from 28 Nov 2022), read only for the days the pages show.
  - Index and département pages: one filterable table (commune, département, période, type; default the last 12
    months); filtered views are noindex. Town page: record tiles, the storm days list, the picked day as a card with
    a map of the stations, each station's gust, time, distance and direction from the town hall, and a link to order
    the report for that date. `?jour=` shows another day (noindex, canonical to the town).
  - National day pages stay (`/fr/tempetes/<date>`, named storms such as `/fr/tempetes/ciaran`): tiles, map, towns
    hit, lowland stations first and mountain stations folded. Listed on the index as the strongest storms.
  - **Indexed slowly**, so a first full load (hundreds of pages) is not one sudden jump in the sitemap that search
    engines could read as mass-generated content. Every page is reachable at once, but a storm page is indexed and
    listed in the sitemap (and so sent to Bing by IndexNow) only once released: at most 15 a day
    (`storms.DAILY_RELEASE`), kept in fr_wind.db meta `released`. The server releases them as the sitemap or a storm
    page is asked for, and after each daily sync. Order (`storms.candidates`, rules of 2026-12-17):
    1. national storm days of the last 7 days;
    2. named storms, most searched first (`wind.NAMED`, 55 storms 2020–2026 from the AEMET/Météo-France tables, with
       their monthly searches in France: Goretti 60,500, Nils 40,500, Pedro 18,100, Thérèse 5,400…);
    3. national days with a red, then orange vigilance;
    4. towns with 3 storm days in the last 3 years, largest first;
    5. other national days of the last 12 months.
    A département page is indexed once one of its towns is. Older unnamed dates without orange/red vigilance stay
    reachable but noindex: Google left many of them "crawled, currently not indexed". Between 10 and 17 December all
    unnamed dates were noindex; Search Console then showed the recent ones had earned 7 of the site's ~29 Google
    clicks in 3 months ("tempête 22 novembre 2026", position 7), so recent and strong ones are indexed again. A page
    that stops being a candidate is forgotten, so if it comes back it queues like a new page.
  - **Look-alike towns are not indexed** (`storms.lookalikes`): a town within 25 km of a larger town with 75% of
    the same storm days (shared / either). The Paris suburbs, a few km apart, share the same few stations and would
    repeat Paris's page; only the largest town of such a group is indexed, the others stay reachable but noindex.
  - The first version's `/fr/rafales/<département>` pages redirect (301) to the département page, or the index.
  - Sync (`FR_WIND_SYNC=1` or `wxreport fr-wind sync`): hourly gusts, daily hail/thunder flags, then the vigilance
    colours of the storm days; daily afterwards. `wxreport fr-wind status` lists the town pages and how many are released.
- **Reports overview** `/fr/releves` (and `/fr/en/reports`), like the US `/reports`: the full report, the five
  claim types and a comparison; linked from the Relevés menu ("Tous les relevés").
- Not done yet: Google Search Console property for `/fr` (needs the founder's account), and more named storms in
  `wind.NAMED` (only Ciarán's dates have been checked; add others from Météo-France's storm pages, after checking
  their dates).

## Selling it

- Separate creem product in EUR: `CREEM_PRODUCT_ID_FR` (and `PRICE_CENTS_FR=999` for display). Without it the confirm
  page says payment is not configured; `ENVIRONMENT=development` uses fake payments.
- The confirm page requires the buyer to ask for immediate delivery and waive the 14-day withdrawal right (Code de la
  consommation L221-28 13°). The order logs `consent_fr`.
- French emails, French order pages, same delivery and re-download as the US.

## Before the first French sale (founder)

Decided 2026-12-08: no lawyer for this first version; the legal pages had a best-effort review instead (below).

1. **Host**: the site is hosted by ONETSOLUTIONS. Copy their legal name, address and phone from their own
   "mentions légales" or your invoice into `LEGAL_HOST="Name | address | phone"`. Until then `/fr/mentions-legales`
   shows a placeholder and the legal pages say "Projet".
2. **Mediator**: `LEGAL_MEDIATOR="Name | https://site"` if you join a consumer mediator. Empty, the CGV say plainly that
   no mediation is offered (acceptable for a trader outside France; for a French business it is mandatory).
3. **creem**: create the EUR product (9,99 €) and set `CREEM_PRODUCT_ID_FR`.
4. **Server**: allow the four hosts above; set `FR_WIND_SYNC=1` (or run `wxreport fr-wind sync` once).
5. **Google Search Console**: add `/fr`, submit the sitemap.
6. Sell a handful and watch whether visitors from "refus assurance tempête" searches buy.

### Best-effort legal review (2026-12-08, not legal advice)

Fixed:
- CGV: legal guarantee of conformity for digital content (L224-25-12 et seq.) added; the EU online dispute platform
  (closed July 2025) removed; mediation now names a mediator or says plainly there is none (L612-1, L616-1).
- Withdrawal: required checkbox before payment (L221-28 13°), logged as `consent_fr`, and confirmed in the delivery
  email (durable medium, L221-13).
- Order button reads "Commander et payer 9,99 €" (L221-14: the button must say it creates an obligation to pay).
- Mentions légales: editor, "directeur de la publication", host (LCEN art. 6).
- Privacy: Umami statistics described (no cookie, no IP kept).

Remaining risks, accepted for now:
- **Visitor cookie.** The one first-party cookie links an order to the visit it came from. The CNIL exempts
  audience-measurement cookies from consent only when they are used for statistics alone, so this use arguably
  needs consent. Lowest-cost fix if it matters: don't set the cookie on `/fr` pages, or add a consent banner.
- **Using Météo-France's name.** Factual description of the source, with "not affiliated" and "not a Météo-France
  certificate" on every page and in every report. No logo is used. Keep it that way.
- **Creem as merchant of record.** The contract of sale is formally with Creem; our CGV describe that. If Creem's own
  terms conflict on refunds or withdrawal, theirs govern the payment.

## Not built, on purpose

- Overseas départements (DOM): different files, cyclone rules; later if demand shows.
- Lightning strikes and radar hail (size, swaths): commercial only. Hail and thunderstorms come only from the
  main stations' daily observations, and the report says what that can and cannot show. No paid feeds (brief).
- A Météo-France–style official certificate, expert opinions, insurer integrations (brief).
