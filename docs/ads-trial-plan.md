# Paid ads trial: progress and plan (handoff, updated 2026-12-09)

Start here in a fresh session. The full research and reasoning are in
`docs/reports/Paid ads - channels, economics and storm-triggered targeting.md`: the main report, Addendum 1
(France at 14,99 €) and Addendum 2 (Google-only trial). This file is the short version: what is decided, what is
done, and what comes next.

## Founder's to-do before the first euro

1. **creem**: a new EUR product at 14,99 € TTC. Set `CREEM_PRODUCT_ID_FR` to it and `PRICE_CENTS_FR=1499`, then run
   `wxreport check`. It fails if the displayed price and the creem product disagree.
2. **Server**: set `ADS_TARGETS_KEY` (for example `openssl rand -hex 24`) and deploy main (everything is merged).
3. **Google Ads**: follow `docs/google-ads-setup-fr.md`.
   - an "FR evergreen" campaign, with France as its location;
   - an "FR storm surge" campaign, paused, with one temporary location;
   - the tracking suffix on both, and keywords and négatifs from "Keywords" below;
   - the hourly script from `deploy/google-ads/` (dry run first).
4. **Umami**: in the website's Reports, check that Revenue and Attribution show the `purchase` event after the first
   sale.

## Live in Google Ads (2026-12-09)

- **FR evergreen**: Search only, France (Presence), 3 €/day, published 9 Dec 2026.
  - Bidding is *Maximise clicks* with a 1,20 € cap instead of Manual CPC: the creation flow didn't offer Manual CPC,
    and Google estimates about 0,38 € per click.
  - AI Max, broad match, automatically created assets, search partners and Display are all off.
  - Ad groups:
    - **Attestation**: 7 keywords, landing on `/fr`.
    - **Fuite toiture**: 4 keywords, landing on the roof-leak guide.
  - Negatives are set at account level (Admin → Account settings), plus the roof-leak list on the Fuite toiture ad
    group.
- **FR storm surge**: live since 10 Dec 2026. Maximise clicks with a 0,80 € cap, 10 €/day, one ad group (Tempête).
  The script "FR storm surge targets" runs hourly with `DRY_RUN: false`. Its first run targeted Haute-Corse and
  Corse-du-Sud (orange wind vigilance, 23 Nov) plus 46 towns with gusts of 100 km/h or more in the last 42 days.
  Authorising the script was delayed: Google holds a new passkey for 6 days, so it was approved with an older passkey
  on another device.
- **Still to do**:
  - Remove the old "Phone call leads" goal from the campaign.
  - The creem 14,99 € product and `PRICE_CENTS_FR=1499`: the ads already say 14,99 €.
- The account's time zone is WET (Lisbon) and can't be changed. The budget day starts at 01:00 Paris time.

## Beyond the trial: better angles (research 2026-12-09, nothing built)

Full report: `docs/reports/France - floods, drought, hail and lightning - limits and how to do better.md`.
- Wind stays the lead for this winter's trial: about 70 % confidence. The trial's per-ad-group orders decide.
- Floods and drought: a CatNat decree decides, so we skip them in ads. A rain **return period** at the address
  (from COMEPHORE since 1997) would strengthen the rain and flood angle.
- Hail: station flags are weak. The candidates are self-archived open Météo-France 5-minute radar mosaics (a storm
  core near the address; start archiving now, ready for summer 2027), EUMETNET OPERA open radar (verify licence and
  French volumes, which would allow MESH), and MTG Lightning Imager (CC BY; context only, never an "attestation de
  foudroiement").

## Decided (founder, 2026-12-09)

- **France first, Google Ads only.** Microsoft comes later, if Google works.
- **France price goes from 9,99 € to 14,99 € TTC.** Net per sale is about 11,50 € (−2,50 € VAT, −0,98 € creem fee).
  At 10 % click → purchase, a click can cost up to about 1,15 €.
- **Small trial: about 300 € ceiling over 8 weeks**, in storm season (December–January).
  - Evergreen campaign: exact and phrase match only, CPC cap 0,80 €, 3 €/day (≈ 170 €).
  - Storm-surge campaign: paused by default. At an orange or red Météo-France vigilance (vent or orages), add the
    départements under vigilance, set the end date to storm + 6 weeks and run at 10 €/day (≈ 130 €).
  - **Hard stop:** 150 € spent with no sale → pause everything.
  - Check the Google Ads account for a new-advertiser credit in France.
- **Reading the result** after about 300 clicks:
  - **go** if ≥ 8 % of clicks buy;
  - **partial** at 3–8 %: keep only the surge campaign and named-storm keywords;
  - **stop** under 3 %: drop ads and keep the free channels.
- **Tracking uses UTM tags, plus an opt-in Purchase import (2026-12-11).** Auto-tagging is on. The server keeps the
  `gclid`/`gbraid`/`wbraid` of the landing URL, and a buyer who came from an ad can tick a box to let us report the
  sale. Those sales are imported hourly as the "Purchase" offline click conversion (`wxreport/adclicks.py`,
  `deploy/google-ads/purchase-conversions.js`). Still no Google tag, no ad cookies and no consent banner.
  `analytics.js` keeps dropping click ids before anything reaches Umami.
- **Umami** (stats.huntingapps.io, self-hosted, cookieless) is the founder's main stats source. **/admin** is the
  check against creem's paid webhooks.
- **Ruled out for now:** ChatGPT ads (in the EEA they target the whole country only, insurance-adjacent copy is
  restricted, and the floor is $25/day), Perplexity (no longer sells ads), Meta paid, Reddit paid, Nextdoor (US only).
- **Free channels run alongside the ads:** Facebook groups of storm victims in the hit départements, local forums,
  and direct contact with experts d'assuré (repeat buyers; a pro pack comes later).

## Done

- [x] Research report and two addenda (`docs/reports/Paid ads - ….md`).
- [x] OpenSEO public skills copied into `.claude/skills/` (MIT, from every-app/open-seo @67c2238). The plugin itself
      was skipped because it targets hosted OpenSEO only.
- [x] OpenSEO connected as the claude.ai connector **Huntingapps_MCP** (self-hosted, seo.huntingapps.io).
      `whoami` and `list_projects` both work. Project **Weather Evidence** has id
      `5ef2b631-2ae7-4c26-91a9-f67c837801e1`. Its default market is US/English (2840/en), so pass **France
      (location 2250) and French (`fr`)** explicitly for French research. The credit balance isn't reported
      (self-hosted, so DataForSEO is billed directly).
- [ ] Not working: the network secret saved on the cloud environment for seo.huntingapps.io was rejected
      ("invalid token"). It isn't needed now that the connector works, so it can be deleted in the environment's
      settings.
- [ ] Umami is not readable from cloud sessions: stats.huntingapps.io is not on the environment's allowed hosts, and
      there's no token. This is optional.

## Done in the second session (2026-12-09)

- [x] **French keyword research** (OpenSEO, about 300 credits: one metrics call for 45 terms and one discovery call
      for 2 seeds). The 20 core terms are saved in the OpenSEO project under France/fr. Results and choices are in
      "Keywords" below.
- [x] **Campaign tracking**:
  - `utm_term`/`utm_content` are now logged.
  - /admin has a "Campaigns" table (first tagged visit → orders, paid, revenue by currency).
  - A Umami `purchase` event (revenue, currency, market) fires once per order when its status page first shows a
    confirmed payment. The tracker runs without page views, and the order address becomes `/orders/paid`.
  - Click ids (`gclid`) are still dropped.
  - The privacy pages (EN and FR) say so.
- [x] **Automatic storm targeting**:
  - `wxreport/markets/fr/adtargets.py` works out the places: départements under orange or red vigilance (re-read from
    Météo-France every 30 min) and towns with ≥ 100 km/h gusts or hail, over the last 42 days.
  - Serving it: `GET /api/fr/ads-targets.json|.csv?key=ADS_TARGETS_KEY`, and the CLI `wxreport fr-ads-targets [--csv]`.
  - The Google Ads Script `deploy/google-ads/fr-storm-surge.js` runs hourly. It sets the "FR storm surge" campaign's
    locations and switches the campaign on or off. Setup: `deploy/google-ads/README.md`.
  - Checked against live Météo-France data (today's bulletins read; the Ciarán day gives the right départements). The
    script was simulated against mock Google Ads objects: it switches on, makes no changes on a second run, pauses,
    leaves everything alone when the feed is down, and changes nothing in dry-run mode.
- [x] Tests: `tests/test_ads.py` (7 tests). Full suite: 143 passed.

## Keywords (OpenSEO, France, French, 2026-12-09)

**What the data says:**
- The French market for this is small: a few hundred searches a month on the intent terms.
- Competition is low (0.04–0.3) everywhere except the insurance-product terms.
- The Google CPC estimates on the "attestation" family are 2,2–3,8 €. That is above the ~1,15 € break-even at
  10 % conversion. Low competition often means real CPCs below the estimate, so start capped and watch impression
  share.
- Demand doubles or triples in storm months. Named storms bring huge but short spikes: *tempête Ciarán* reached 18,100
  searches in its peak month, and *tempête Nils* (33,100) and *tempête Goretti* (27,100) are similar, at CPCs under
  0,10 €.

### Trial set (slim): enough for the 300 € trial

| Campaign | Keyword (match) | Vol/month | CPC est. | Why |
|---|---|---|---|---|
| Evergreen | [attestation météo pour assurance] | 30 | 3,76 € | The exact need, transactional |
| Evergreen | [attestation météo] | 70 | 3,32 € | Same need, shorter |
| Evergreen | "attestation météo assurance" | (phrase) | — | Catches the variants |
| Evergreen | "relevé météo assurance" / "relevé vent assurance" | (phrase) | — | Our product's name for it |
| Surge | "tempête assurance" | 110 (320 in storm months) | 0,94 € | Claim in progress |
| Surge | "assurance tempête vitesse du vent" | 50 (210 peak) | — | The exact dispute: was the wind strong enough |
| Surge | "dégât toiture tempête assurance" | 70 | 0,39 € | Roof claim |
| Surge | "assurance habitation tempête" | 50 | 1,79 € | Claim in progress |
| Surge | "déclaration sinistre tempête" | 40 (170 peak) | — | Declaring now: the report goes with the declaration |
| Surge | "tempête [nom] assurance" / "tempête [nom] dégâts" for each named storm | spikes | < 0,10 € | Cheap; add them when a storm is named |

Settings:
- CPC cap 1,20 € on evergreen and 0,80 € on surge.
- Expect only **30–80 clicks a month on evergreen**, which is fewer than earlier assumed. The trial will likely
  underspend. That is fine: read it at the end of the 8 weeks, or at 150 clicks, rather than waiting for 300.

**Négatifs (starting list):** demain, aujourd'hui, prévision, 10 jours, 15 jours, en direct, radar, ciel, la chaine
météo, heure par heure, vigilance, emploi, recrutement, devis, couvreur, artisan, moto, auto, voiture (until the hail
season test), animaux, simulation, comparateur, pas cher, résiliation, loi hamon, chômage, btp, congés.
- Use "intempérie" as a negative on evergreen: *certificat intempérie* is mostly the building trade's weather-stoppage
  paperwork, not insurance.
- Add "gratuit" to evergreen once a week of search terms shows those clickers don't buy.

### Angle check (2026-12-09): wind stays the lead; rain/roof leak is the second angle
Full reasoning: `docs/reports/France - which damage angle for pages and ads.md`.
- **Surge**: wind only, unchanged. Add phrase match "preuve vent 100 km/h assurance" and "assurance demande preuve
  vent".
- **Evergreen**: add a small "Fuite toiture / forte pluie" ad group.
  - Phrase match: "fuite toiture forte pluie assurance", "infiltration toiture assurance", "fuite toiture assurance
    tempête".
  - Cap 1,00 €.
  - Négatifs: couvreur, devis, réparation, bâche, locataire, propriétaire, copropriété, syndic, bail.
  - Lands on `/fr/guides/fuite-toiture-forte-pluie-assurance` (written 2026-12-09).
  - Never promise rain "at your address" for the last two months: COMEPHORE is published 1–2 months late.
- **No ads** for lightning (no open strike data), flood or drought (decided by the CatNat decree), or frost (too small).
  Hail only as an optional summer test (June–August, "grêle toiture assurance", cap 0,50 €, no car terms).

### Options to buy more visibility later (not in the trial)

| Family | Examples (vol/month) | CPC est. | Use | Risk |
|---|---|---|---|---|
| Météo-France brand phrasing | attestation météo-france (110), attestation météo france pour assurance gratuit (110) | 2,2–2,5 € | Copy must say "relevé indépendant, pas Météo-France" | Misrepresentation and trademark: lawyer review first |
| Past-weather lookups | historique météo (2,400), météo passée (590), archives météo (590), quel temps faisait-il (110) | ≤ 3 € (many n/a) | Cap at 0,30 €; land on "the weather at your address on a date" | Low intent: mostly curiosity |
| Named storms (awareness) | tempête Nils (33,100), tempête Goretti (27,100), tempête Ciarán (3,600 avg, 18,100 peak) | < 0,10 € | Surge only, cap 0,15 €; land on the storm's page | Very low intent; only worth it at these prices |
| Tree and roof damage | tempête arbre qui tombe assurance (320), …locataire ou propriétaire (90) | ≤ 0,40 € | Surge, with a guide-style landing | Mostly "who pays" questions, not disputes |
| Hail (summer) | grêle assurance (70, 390 in June), assurance grêle voiture (320, 1,600 peak) | 0,26 € | Test in the May–August hail season | Car hail is rarely disputed; our hail evidence is station-observed only |
| Bigger "relevé" terms | relevé météo (260), relevé vent (140) | 4,15 € / — | Phrase match with insurance words only | Broad (gardeners, sailors) |
| Microsoft Ads | the same lists | ~30–40 % cheaper | One-click import once Google converts | Small French volume |

## Next, in order

### 1. ~~Keyword research for France with OpenSEO~~: done (see "Keywords" above)

The goal is to replace the blog CPC estimates with real figures before setting bids. Use the `keyword-research` skill
on project `5ef2b631-…`, with location 2250 and language `fr`. Ask before running a batch over 2,000 credits.

Seeds:
- **Evergreen:** relevé météo assurance, attestation météo sinistre, attestation météo tempête, preuve tempête
  assurance, relevé vent violent, relevé de rafales, certificat intempérie, certificat météo, historique météo date,
  météo d'un jour passé, vitesse du vent tempête [ville].
- **Storm-type:** tempête dégâts assurance, grêle assurance preuve, dégât des eaux pluie preuve, catastrophe naturelle
  arrêté commune, sinistre tempête refus assurance.
- **Named storms** (check how search volume moves after a named storm): tempête Ciarán, tempête Domingos, plus recent
  2025–26 storm names.

Output: a keyword list with volume, CPC and competition, tagged evergreen / surge / negative and saved in OpenSEO. Add
a short section with the verified figures to the ads report, and confirm or adjust the 0,80 € cap.

### 2. Builds for the trial: items 2–4 done; item 1 (creem 14,99 € product) is the founder's

1. **France price 14,99 €:**
   - the founder creates a new creem EUR product at 14,99 € TTC;
   - set `CREEM_PRODUCT_ID_FR` and `PRICE_CENTS_FR=1499` on the server (`wxreport/config.py` reads them, and the
     pages format the price from config);
   - update the tests and docs that state 9,99 € (`tests/test_fr_web.py`, `docs/fr-plan.md`, the
     `wxreport/cli.py` check message);
   - run `wxreport check`.
2. **First-touch UTM on the order, and an /admin table "by campaign / term"** showing visits, orders submitted, paid
   and revenue:
   - `log_view` in `wxreport/web.py` already logs `utm_source/medium/campaign`. Add `utm_term` and `utm_content`;
   - when an order is created, copy the visitor's first `utm_*` onto it;
   - sales come only from the signed creem webhook.
3. **Umami `purchase` event** with `revenue` and `currency` (EUR or USD), fired once per order the first time the
   status page shows "paid", through `weTrack` in `wxreport/static/analytics.js`. Document it in that file's
   event list. Umami's Revenue and Attribution reports then show euros per campaign and keyword.
4. One line in the privacy pages (`wxreport/legal.py`, `wxreport/markets/fr/legal.py`) saying that ad links carry campaign
   tags. They still promise no ad cookies, which stays true. Lawyer review L1–L4 also covers the French ad copy: no
   "certifié", no "officiel", no "Météo-France" as a claim, price shown TTC.

### 3. Founder's setup in Google Ads (by hand; the storm campaign's places are now automatic: `deploy/google-ads/README.md`)

**Click-by-click guide with the ads written: `docs/google-ads-setup-fr.md`.**

- Account in EUR; check for a new-advertiser credit.
- Final URL suffix: `utm_source=google&utm_medium=cpc&utm_campaign={campaignid}&utm_content={adgroupid}&utm_term={keyword}`.
- Campaign "FR evergreen":
  - keywords from step 1 in exact and phrase match;
  - manual CPC with a cap;
  - location France, "Presence" option;
  - négatifs: prévision, demain, aujourd'hui, radar, emploi, couvreur, devis, avocat, assurance auto, comparateur,
    pas cher, gratuit (test that one later).
- Campaign "FR storm surge": paused; storm and town keywords; landing on `/fr/tempetes/...` or
  `/fr/commander?loss_date=…&type=tempete`.
- Ad copy: honest ("relevé indépendant à partir des données publiques Météo-France"), price shown.

### 4. Later, only if the trial says go

- Add Microsoft Ads (one-click import).
- Price test at 19,99 €.
- Pro pack (for example 10 reports) for experts d'assuré, roofers and public adjusters.
- `wxreport ads-targets fr --since 45` (a radius-target CSV built from `wxreport/markets/fr/storms.py`) and an operator email
  at new orange or red vigilance.
- Click-ID capture, conversion upload and a consent banner, if Google's automatic bidding is wanted.
- US: the same setup before the hail season (April).
