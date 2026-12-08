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

1. **Lawyer review** of the French wording: CGV, confidentialité, mentions légales, the withdrawal waiver, and the
   report's "ce relevé n'est pas un certificat délivré par Météo-France" limits. Using "Météo-France" by name to
   describe the source is factual; confirm it is fine to do so in titles and guides. If anything here is a legal
   blocker, that is the brief's stop condition: tell me before more is built.
2. Fill in the host in `/fr/mentions-legales` (`wxreport/fr/legal.py`, "[hébergeur …]"): LCEN requires it.
3. Create the EUR product in creem and set `CREEM_PRODUCT_ID_FR`. Check creem shows French VAT correctly.
4. Allow the four hosts above on the server; set `FR_WIND_SYNC=1` (or run `wxreport fr-wind sync` once). The first
   sync streams every département file once (several GB downloaded, not kept), then only the small "latest" files daily.
5. Add `/fr` to Google Search Console and submit the sitemap.
6. Sell a handful, as for the US: watch whether people who land from "refus assurance tempête" searches buy.

## Not built, on purpose

- Overseas départements (DOM): different files, cyclone rules; later if demand shows.
- Hail, lightning and radar: Météo-France's are not free. No paid feeds (brief).
- A Météo-France–style official certificate, expert opinions, insurer integrations (brief).
