# Paid ads trial: progress and plan (handoff, 2026-12-09)

Start here in a fresh session. The full research and reasoning are in
`docs/reports/Paid ads - channels, economics and storm-triggered targeting.md`: the main report, Addendum 1
(France at 14,99 €) and Addendum 2 (Google-only trial). This file is the short version: what is decided, what is
done, and what comes next.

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
- **Tracking uses UTM tags, not click IDs.** With manual CPC caps, Google doesn't need sales sent back to it. So
  there is no gclid storage, no conversion upload, no ad cookies and no consent banner for now. `analytics.js`
  already keeps `utm_*` and drops `gclid` before anything reaches Umami.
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

## Next, in order

### 1. Keyword research for France with OpenSEO (no code)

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

### 2. Builds for the trial (small; keep commits small)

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
4. One line in the privacy pages (`wxreport/legal.py`, `wxreport/fr/legal.py`) saying that ad links carry campaign
   tags. They still promise no ad cookies, which stays true. Lawyer review L1–L4 also covers the French ad copy: no
   "certifié", no "officiel", no "Météo-France" as a claim, price shown TTC.

### 3. Founder's setup in Google Ads (by hand)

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
- `wxreport ads-targets fr --since 45` (a radius-target CSV built from `wxreport/fr/storms.py`) and an operator email
  at new orange or red vigilance.
- Click-ID capture, conversion upload and a consent banner, if Google's automatic bidding is wanted.
- US: the same setup before the hail season (April).
