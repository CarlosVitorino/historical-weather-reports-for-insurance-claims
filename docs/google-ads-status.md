# Google Ads: status and troubleshooting log

This is the running log of the Google Ads trial in France: the account's current state, what was changed and why,
and what we are testing now. The plan and the original setup are in `ads-trial-plan.md` and
`google-ads-setup-fr.md`. Add new entries at the top of "Log".

## Resolved 2026-12-17: the cause was a security hold for account inactivity

Google support removed it on 17 Dec. The section below records how we diagnosed it.

## The problem (as of 2026-12-16)

Both campaigns have had **0 impressions since launch** (FR evergreen since 9 Dec, FR storm surge since 10 Dec).
Everything visible in the interface and through the API looks healthy:

- **Account:** enabled, not a test account, EUR, time zone Europe/Lisbon. It is an old account (billing set up in
  February 2021) that had been dormant, and it still holds a removed 2021 Smart campaign ("COVID-19") with a
  policy-limited ad.
- **Billing and verification:** billing approved, with no spending limit and no end date, and credit available
  (97,13 €). Advertiser verification is complete, and the GDPR contact details are filled in. No banners or alerts.
- **Campaigns:** both Enabled / Serving / Eligible, with no status reasons. They use Google Search only (no search
  partners, no Display, AI Max off), have no ad schedule, and have no language restriction (all languages).
  Audiences are set to Observation, there are no device exclusions, and Location is set to Presence.
- **Ads:** 3 responsive search ads, all approved. Ad strength: Attestation *Average*, Fuite toiture *Good*, Tempête
  *Average*.
- **Keywords:** the core terms are eligible. FR evergreen bids 1,50 €, above the first-page estimate on most core
  terms (for example `[attestation météo]` has an estimate of 0,41 €).

What we could not get to work:

- **Ad preview and diagnosis** says "No diagnoses results were found because no keywords in your account matched your
  query" for `attestation météo` (Paris, French). The keyword exists and its text is clean, with no hidden characters
  and the accent stored normally. This looks like a bug or delay in the tool, not a real diagnosis.
- **A manual check over a VPN to Paris (15 Dec):** with the owner's Google account, Google showed the "Your Google Ads
  summary" box with *FR evergreen: Eligible* and the ad, but that session was located in Finland, not Paris. With
  another Google account, located in Paris, the sponsored results showed Espace Météo and Previmeteo, and our ad was
  not among them.

Things we ruled out: a missing manager account, API access, the 0,01 € ad group bids (now fixed), quotes and brackets
in the keywords (that is only how match types are displayed), language, audiences, devices, location exclusions,
negatives blocking keywords, billing, and the tracking suffix.

Open hypotheses:

1. **Very low search volume plus a weak ad rank for a new ad with no history.** The core keywords in FR evergreen add
   up to about 500 searches a month in France (about 15 a day, probably fewer in practice), and competitors pay
   about 3,40–4,90 € per click on these terms.
2. **An account-level block Google doesn't show** (for example a silent security review after a dormant account
   reactivates, gets a new manager link and gets API access the same week). Google's help says such reviews give
   "zero impressions" with "no specific notification on your dashboard".

Note: the search impression share metrics all read 0 % (including lost to rank and lost to budget). With zero
impressions, Google often can't calculate these metrics, so they don't distinguish between the two hypotheses.

## Current test (started 2026-12-16, 15:34 CET)

The test is meant to decide between hypotheses 1 and 2. We added three keywords with high volume and few advertisers
to **FR evergreen → Attestation** (landing on `/fr`). All three are phrase match and were added through the Google Ads API with a keyword-level max CPC of 0,50 €.
The owner then raised all three to 1,50 € on 16 Dec, and all three were approved the same day:

| Keyword | Searches/month (FR) | Criterion ID |
|---|---|---|
| "historique météo" | 2 400 | 339040524458 |
| "météo passée" | 590 | 882605745253 |
| "relevé météo" | 590 | 401015127797 |

That makes about 3 600 searches a month, or roughly 120 a day. 

**Reading the result after about 24 h (17 Dec, afternoon):**

- **Some impressions:** the account serves. The problem is volume and ad rank on the core keywords. Next steps are the
  Attestation ad copy (below), bids, and possibly keeping the historical-weather keywords if their search terms look
  like buyers.
- **0 impressions** once the keywords are approved: it is an account-level block. Contact a human at Google Ads
  Support (chat or phone, not the AI assistant) with the evidence above.

Afterwards, pause the test keywords unless the search terms justify keeping them. While the test runs, don't search
for our own ads or use Ad Preview: an impression with no click lowers the expected CTR.

## Pending

- **Rewrite the Attestation ad** (not done yet; nothing in Change history as of 16 Dec):
  - Pin `Attestation météo assurance` and `Attestation météo en 1 minute` to headline 1.
  - Add `Attestation pour l'assureur`, `Justificatif d'intempérie` and `Attestation intempérie 14,99 €`, replacing
    "Attestation météo : le relevé", "Le temps à votre adresse" and "Relevé indépendant".
  - Replace two descriptions with:
    - "Attestation météo pour votre assurance : rafales, pluie et grêle le jour du sinistre."
    - "Attestation d'intempérie à votre adresse, toute date depuis 2000. Sans compte, 14,99 €."
  - Change the display path to `attestation` / `meteo-assurance`.
  - Never write "officiel" or "certificat officiel": the report is not a Météo-France document.
- **FR storm surge, after evergreen is confirmed to serve:**
  - Add as phrase match: `dégât vent assurance`, `assurance vent violent`, `assurance tempête vent`,
    `assurance tempête toiture`, `assurance dégâts tempête`.
  - Add as negatives: `franchise`, `définition`, `garantie`.
  - Most of Google's 33 suggested keywords (`docs/samples/Keywords+2026-12-15-131509.csv`) are research queries or
    duplicates: don't add them.
- **Dismiss Google Recommendations** that add broad match or loosely related keywords. Recommendations auto-added
  keywords twice already (the "gratuit" terms and broad storm terms on 11 Dec).

## Current configuration (2026-12-16)

- **FR evergreen** (id 24621362311): Manual CPC (enhanced CPC off), 5 €/day since 22 Dec (was 10 €).
  - Attestation (id 205632499431): 0,80 € default bid since 22 Dec (was 1,50 €), landing on `/fr`.
  - Fuite toiture (id 201453436286): **paused 22 Dec** (85 % of spend, no engagement). 1,50 € default bid, landing on `/fr/guides/fuite-toiture-forte-pluie-assurance`.
  - Paused: `"fuite toiture assurance"`. Its first-page bid is 4,80 €, which the 14,99 € price can't pay for.
  - Removed: the broad match keywords `attestation meteo gratuite` and `attestation meteo tempete gratuit`.
  - Campaign negatives: chantier, travaux, bâtiment, gratuit, gratuite. There is also the account-level negative list
    (29 terms).
  - `"certificat intempérie"` sits below its first-page bid (1,77 €). It stays: `"certificat d'intempérie"` is
    eligible at 0,17 €.
- **FR storm surge** (id 24623806762): Manual CPC since 18 Dec, Tempête ad group bid 1,50 €, 5 €/day. Its locations are driven by the hourly
  script `deploy/google-ads/fr-storm-surge.js` (radius targets), Zero impressions on calm days is expected.
- **Access:** we read the account through the Google Ads MCP server (googleads/google-ads-mcp), using manager account
  "Weather Evidence Manager" 300-647-9674 as the login customer and the Google Cloud project `mirror-458814`.
  Keyword changes the MCP server can't make go through the google-ads Python library with the same credentials.

## Log

- **2027-01-01:** paused the keyword `"relevé météo"` (Attestation, criterion 401015127797) through the google-ads Python
  library, on the owner's decision. Since 17 Dec: 221 impressions, 25 clicks, 12,27 €, no sale; in the last two days it
  brought 18 of the 25 ad visitors and one completed check. The searches are mostly people looking for a weather
  station's readings. The campaign's 5 €/day now goes to the remaining Attestation terms. Status read back: PAUSED.
- **2026-12-22:** review of the first 5 days of serving (17–22 Dec): 66,17 €, 46 clicks, 0 sales. Fuite toiture took
  55,93 € (39 clicks), but 31 of its 33 visitors left the guide without acting: the searches are coverage questions
  ("fuite de toit assurance habitation", "assurance toiture maison"), not proof requests. Attestation: 10,24 € for
  7 clicks, and nearly every visitor tried the free check; several pressed it repeatedly because the form refused a
  missing, unreadable or same-day date without saying why (fixed in `static/check.js`, with a `check_blocked` event).
  Average CPC 1,45 € against first-page estimates of 0,17–0,41 € on most Attestation terms.
  Done through the MCP server: campaign negatives on FR evergreen `"temps réel"`, `"temps reel"`, `"en réel"`,
  `"en reel"`, `infoclimat`, `mairie`, `décennale`, `decennale`.
  Through the google-ads Python library: paused Fuite toiture, Attestation ad group bid 1,50 € → 0,80 € (keyword
  bid on `"relevé météo"` stays 0,50 €; `"certificat intempérie"`, first page 1,77 €, will mostly stop showing), FR
  evergreen budget 10 € → 5 €/day. Confirmed through the API afterwards.
- **2026-12-18 (afternoon):** both scripts run hourly and finish successfully (`FR storm surge targets` at :36,
  `Purchase Conversions` at :23). The live feed (`active: true`, window since 7 Nov) and the campaign's targets match
  exactly: 48 towns and 48 radius targets, plus the 2 Corsica départements (orange wind vigilance, 23 Nov). New
  today: Marseille, Aubagne and La Ciotat, with 116 km/h gusts on 18 Dec.
- **2026-12-18 14:02 CET:** changes made through the API. FR storm surge: Tempête ad group bid 0,01 € → 1,50 €,
  then the campaign switched to Manual CPC (enhanced CPC off). Conversion names: renamed the removed web action to
  "Purchase (old web, removed)" to free the name, then renamed the upload action "Purchase (1)" → "Purchase", so it
  now matches what the server sends. No server change needed.
- **2026-12-18:** serving confirmed. FR evergreen: 7 impressions from 17 Dec 08h to 18 Dec, all in the Attestation ad
  group (`certificat d'intempérie` 3, `relevé météo` 3, `attestation météo` 1), 4 desktop and 3 mobile, 0 clicks.
  Impression share is under 10 %. Lost to budget: 67 % with 0 € spent, which is the daily spending limit support
  mentioned. Lost to rank: 31 %. FR storm surge: 0 impressions, 90 % lost to rank (Maximize clicks bidding too low).
  Storm script: its last changes were on 10–12 Dec (2 Corsica départements plus about 48 radius targets), which is
  consistent with a stable feed. Its run log can't be read through the API.
  **Problem found:** the conversion action is named "Purchase (1)", because a removed web action already holds
  "Purchase", but the server sends "Purchase" (`ADS_CONVERSION_NAME`). The upload would fail on the first sale.
  Old 2021 Smart-campaign conversion actions (calls, directions) are still primary.
- **2026-12-17 (later):** Google Ads Support confirmed a **security hold for account inactivity** (not shown in the
  interface) and removed it, saying serving resumes within about 2 hours. A daily spending limit may remain for a
  while: keep activity steady and avoid big changes for a few days. At 09:43 CET, through the API: paused
  "historique météo" and "météo passée", and lowered "relevé météo" to 0,50 € to watch its search terms.
- **2026-12-17:** test result after about 16 h: **0 impressions** on all three test keywords
  (approved, eligible, 1,50 €, about 120 searches a day, few advertisers), and 0 on every other keyword since 9 Dec.
  Hypothesis 1 (low volume) is ruled out: it is an account-level block. Next step: Google Ads Support, a human
  agent. The test keywords stay live as evidence while support investigates (they cost nothing while nothing
  serves).
- **2026-12-16:** 0 impressions confirmed for 9–16 Dec. Rechecked devices, locations, negatives, billing and
  tracking: all fine. Added the three test keywords (above) at 0,50 €,
  then raised them to 1,50 €. All three approved and eligible.
- **2026-12-15:**
  - FR evergreen switched from Maximize clicks to Manual CPC, and the ad group default bids raised from 0,01 € to
    1,50 €. Both changes were made through Google Ads' AI assistant.
  - Paused `"fuite toiture assurance"`, removed the two "gratuit" broad keywords, and added the gratuit/gratuite
    negatives.
  - Ad Preview still says no keywords matched. Ran the manual VPN check described above.
- **2026-12-14/15:** set up the Google Ads MCP server, linked the manager account, and upgraded API access in Google
  Cloud. Found that both ad groups bid 0,01 €.
- **2026-12-11:** budgets and the CPC cap changed (cap 3 €). Recommendations auto-added broad keywords.
- **2026-12-10:** FR storm surge live.
- **2026-12-09:** FR evergreen live.
