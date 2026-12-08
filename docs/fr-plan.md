# France (/fr) — plan and status

Decided by the founder on 2026-12-08: open France at **9,99 € TTC**, cheaper than every alternative (Météo-France's
own certificate at about 60–75 €, and the paid resellers). The bet: people who dispute a refused storm claim will pay
for a relevé that pins each measurement to a named station with its distance and direction. The hard part is
getting found, so SEO was built in from the start. Research: `docs/reports/France check - demand, competitors and
data.md`. Season: the storm peak runs from October to March, so the launch lands in season.

## What a buyer gets

One A4 PDF in French for an address in metropolitan France and a date from 2000 onwards:

- **En bref**: the strongest gust at the nearest station that measures wind, the strongest within 30 km, how many
  stations reached 100 km/h and 80 km/h, and the 100 km/h threshold "atteint / non atteint" with the reminder that
  the contract's definition applies.
- A plot of the stations around the address (rings every 10 km), then a table of every station within 50 km: gust,
  time (Paris time), direction, 10-minute mean wind, rain, quality code.
- Day before / day / day after (storms straddle midnight, dates are often uncertain).
- Hour-by-hour tables for the two nearest stations that measure gusts.
- The commune's CatNat decrees from Géorisques around the date (wind itself is not CatNat: the page says so).
- Limits, sources with retrieval times and SHA-256 hashes, and the reference `WEF-<date>-<hash>`: same inputs, same
  bytes.
- **Gaps are never hidden.** A station that stopped transmitting (Pointe du Raz during Ciarán) shows "au moins …
  (N h sans mesure)". Doubtful or raw values carry their Météo-France quality label.

Checked against live data on 2026-12-08: 10 Rue de Siam, Brest, 2 November 2023 (Ciarán) gives Brest-Guipavas
156 km/h at 03h26, the figure Météo-France published. This report is the public sample
(`wxreport/static/fr/exemple-releve.pdf`, `scripts/fr_sample.py`).

## Sources (all public, Licence Ouverte / Etalab 2.0 or equivalent)

| Source | Use | Host |
|---|---|---|
| Météo-France, données climatologiques de base horaires | Station measurements | meteofrance.s3.sbg.io.cloud.ovh.net (listed in data.gouv.fr's catalogue) |
| Base Adresse Nationale via the IGN Géoplateforme | Address search and reverse | data.geopf.fr |
| Géorisques (GASPAR) | CatNat decrees | georisques.gouv.fr |

The data.gouv.fr API resets connections from some cloud addresses, so the file list comes from the object store
first, with data.gouv.fr as fallback and the last list kept on disk.

## SEO

- One domain, subfolder `/fr`, `lang="fr"`, `og:locale fr_FR`. `hreflang` en-US / fr-FR / x-default on both home
  pages and as `xhtml:link` in the sitemap.
- JSON-LD: Product in EUR on `/fr`, Article + BreadcrumbList on guides and storm pages.
- **Guides** aimed at what people search when an insurer refuses a storm claim: certificat d'intempérie, the
  100 km/h rule, contesting a refusal, the nearest weather station, weather history for a date; plus a methodology
  page.
- **Data pages**, built only from stored measurements (no invented storm facts), 404 without data:
  - `/fr/tempetes`: the windiest days since 2020, ranked by stations at 100 km/h or more.
  - `/fr/tempetes/<date>` (named storms redirect, e.g. `/fr/tempetes/ciaran`): gusts by station and département.
  - `/fr/rafales/<département>`: every 100 km/h day in that département.
  - A storm day needs 5 stations below 800 m at 100 km/h (summit stations would otherwise make a page of every
    windy day). A Finistère-only sync gives 100 storm days since 2020; expect a few hundred nationally.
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
- Hail, lightning and radar: Météo-France's are not free. No paid feeds (brief).
- A Météo-France–style official certificate, expert opinions, insurer integrations (brief).
