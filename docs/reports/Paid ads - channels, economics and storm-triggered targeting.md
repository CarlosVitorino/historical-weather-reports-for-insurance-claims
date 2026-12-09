# Paid ads: channels, economics and storm-triggered targeting (2026-12-09)

The question was whether paid ads can pay off at a 9.99 price, in the US and in France. The idea is to bid only on
the right keywords, only in places a storm hit in the last few days or weeks, and on channels cheaper than Google
(ChatGPT, Microsoft and others).

This builds on earlier work. `docs/research_notes/Competitor SEO and ads positioning/google_ads.md` covers Google
policy, campaign structure and conversion tracking. `Keyword targets - verified volumes.md` has the real CPCs.
`Next steps - getting traffic.md` proposed the capped $10–20/day test. This report does not repeat that material. It
adds the channel comparison, the France numbers and a plan.

---

## The short answer

1. **Paid ads cannot be a profit engine at 9.99 per report. They can be a cheap measuring tool and a way to catch
   storm spikes**, if every click is fenced in by place, time and exact keyword. The spend that would pay off is spend
   that reaches **repeat buyers** (roofers, public adjusters, experts d'assuré), not one-off homeowners.
2. **"Visibility" barely compounds for this product.** A homeowner buys once, during one dispute, and never returns.
   Awareness spent on them is lost when the claim closes. Spend should be judged on cost per sale, not reach.
3. **The cheaper channels are cheaper per click, not per sale.** In order of fit:
   **Microsoft Ads > Google Ads (exact match, geo-fenced) > Nextdoor (US) > Reddit > ChatGPT ads > Meta.**
   Perplexity no longer sells ads.
4. **ChatGPT ads are the wrong buy today.** OpenAI's suggested starting bid is $3–5 per click and the floor is
   $25/day per campaign. Outside the US the targeting is coarse, and finance-adjacent ads are restricted. The free
   version of the same idea is better value: get the site **cited** in ChatGPT and Copilot answers. The guides and
   storm pages already work toward that.
5. **France is tighter than the US.** 9,99 € TTC nets about 7.50 € after VAT and creem, against 8.80–9.20 $ in the US.
   France has one large advantage: its storm triggers (orange or red vigilance, CatNat decrees) are public and already
   ingested by the product, so geo-fencing is precise.
6. **Before spending a cent, two things are missing.** The site doesn't capture `gclid`/`msclkid` (only `utm_*`), and
   there is no real visit-to-purchase rate yet. Without those, an ads test can't be read.

---

## 1. The margin: what one sale actually leaves

| | US | France |
|---|---|---|
| Price | $9.99 (sales tax added on top by creem as merchant of record) | 9,99 € TTC (VAT included) |
| VAT | — | −1.67 € (20 %) |
| creem fee, 3.9 % + 0.40 on the tax-inclusive amount | ≈ −$0.79 (more if sales tax applies) | ≈ −0.79 € |
| Payout fee (third-party sources: higher of $7 or 1 % per payout, unverified) | small per sale | small per sale |
| **Net per sale** | **≈ $9.0–9.2** | **≈ 7.5 €** |
| Running cost per report (CPU, Resend) | cents | cents |

A **chargeback** reportedly costs about $25 on top of losing the sale, per a third-party review that I did not check
against creem's docs. One dispute wipes out about three sales. Ads that attract the wrong buyers (people expecting a
"certified" or "official" document) carry this risk.

**The most you can pay for a sale is about $9 in the US and about 7.50 € in France.** What you can pay per click is that
figure times the share of clicks that buy:

| Click → purchase | US max CPC | FR max CPC |
|---|---|---|
| 2 % | $0.18 | 0.15 € |
| 5 % | $0.45 | 0.38 € |
| 10 % | $0.90 | 0.75 € |
| 20 % | $1.80 | 1.50 € |

These are **break-even** figures, with no profit. At 9.99 the honest target is **"ads that pay for themselves while
buying data and spike coverage"**.

### What the auctions charge

- **Google, US (measured, DataForSEO):** `hail report by address` $4.72, `hail history by address` $5.15,
  `hail verification report` $8.05, `wind verification report` $16.27, `weather history by date` $2.25. Roofers and
  public adjusters bid these terms up because a lead is worth thousands to them. Storm weeks add +200–400 %
  ([Stackmatix](https://www.stackmatix.com/blog/roofing-google-ads-storm-season)).
- **Google, France:** no measured figures for our terms. Blog estimates put the average at 1.50–4 € and insurance at
  3–15 € ([lionelz](https://lionelz.com/fr/blog/combien-coute-google-ads/),
  [iambeezy](https://blog.iambeezy.app/fr/google-ads-pme-france-budget-mots-cles-strategies-conversion-2026/)).
  Statista gave $4.12 for insurance in 2023
  ([Statista](https://www.statista.com/statistics/1402624/insurance-googleads-cpc/)). Terms like `relevé météo`,
  `attestation météo tempête` and `vent violent [commune] [date]` should be far cheaper than "assurance", but this
  needs checking in Keyword Planner.

**The only way through is the gap between the average CPC and what you actually pay** on narrow, low-competition
queries in a small area. You pay what the next bidder bids. On "hail report 75052 june 3" in one ZIP, that is often
the minimum. A $1 bid cap stops you from ever paying roofer prices. You will lose most auctions, and that is fine.

---

## 2. The channels, one by one

### Microsoft Ads (Bing, Copilot, Yahoo, DuckDuckGo, Ecosia, Qwant): **the best first buy after Google**

- CPCs are about 30–40 % below Google in vendor data, with an average near $1.54. These figures are vendor estimates,
  and Searchlab couldn't trace the "33 % lower" claim to a primary source
  ([Searchlab](https://searchlab.nl/en/statistics/microsoft-ads-statistics-2026),
  [The Ad Spend](https://www.theadspend.com/blog/google-ads-vs-microsoft-ads-2026)).
- **The audience fits.** Desktop users who are older, owners and insurance-office staff. Many adjusters work on
  Windows machines with Edge and Bing as the defaults.
- **France:** Bing has about 16 % of desktop search (Statcounter via
  [Searchlab](https://searchlab.nl/en/statistics/microsoft-ads-statistics-2026)), and the same network serves Qwant and
  Ecosia, which are popular in France. Ads in Bing's AI answers run in France now
  ([Leptidigital](https://www.leptidigital.fr/webmarketing/sea/bing-annonces-ai-overviews-microsoft-advertising-107158-107158/)).
- **This is the real "ChatGPT-style" channel today.** Opting into AI Max serves the same search ads inside Copilot
  answers ([Search Engine Land](https://searchengineland.com/microsoft-advertising-rolls-out-ai-max-globally-for-search-campaigns-485530)).
  It needs no extra campaign, $25/day floor or separate policy review.
- You can import a Google Ads campaign in one click, so it costs almost nothing to add once Google is set up.
- **Downside:** volume is about a tenth of Google's. With 140 searches a month on the best US term, expect a handful
  of clicks. It is cheap and slow.

### Google Ads: **run it, but only fenced in**

Keep it, because it is where most of the volume is, but only in the shape set out in section 3. On top of the earlier
plan, this report adds:
- **Location "Presence" only.** Count people who are in the area, not people interested in it. A radius of a few
  kilometres around the hit area, or a list of ZIP codes or communes. Google accepts up to 1,000 targets per campaign,
  so pasting in a storm's ZIP list works.
- **Exact and phrase match only, with a $1 (US) or 0.70 € (FR) CPC cap.** Broad match and Smart Bidding need
  conversion volume the account won't have for months.
- The **"Not a government website" automatic label** and the misrepresentation rules are covered in the notes file.
  Never use "officiel", "certifié" or "Météo-France" as a claim in French ads either.

### Nextdoor (US only): **the best geo-fence, but untested for this kind of product**

- Self-serve, with **ZIP code or radius** targeting since 2022, and neighbourhood boundaries since October 2026. The
  daily minimum is about $1 and the CPM is about $20 per third-party guides, not confirmed in Ads Manager
  ([Nextdoor](https://business.nextdoor.com/en-us/small-business/resources/blog/zip-code-targeting-on-nextdoor),
  [PPC Land](https://ppc.land/nextdoor-lets-advertisers-target-350-000-neighborhoods-instead-of-zip-codes/),
  [The Stacc](https://thestacc.com/blog/nextdoor-for-business/)).
- **Why it fits.** After a hailstorm the neighbourhood feed is full of "did your roof get hit?" posts. Those are the
  buyers, in the hit ZIPs, in the right week.
- **Why it might not.** It is display, not search. People are scrolling, not asking. At $20 CPM and a 0.5 % CTR a click
  costs $4. It only pays if the ad is extremely specific: "Hail on June 3 in 75052? See what the weather stations
  recorded at your address — $9.99."
- **Free first:** a Nextdoor business page and posts in hit neighbourhoods cost nothing. Try that before paying.

### Reddit: **cheap clicks, wrong moment**

- Average CPC is roughly $0.60–1.50, and ZIP targeting exists
  ([WordStream](https://www.wordstream.com/blog/reddit-advertising-cost),
  [Stackmatix](https://www.stackmatix.com/blog/reddit-ads-cost)).
- The buyers are in r/Insurance, r/Roofing and r/homeowners, but those subreddits are national, and a geo-filter
  shrinks them to almost nothing. Reddit users also distrust ads.
- **The organic plan in `Next steps - getting traffic.md` (answer questions honestly) is worth more than Reddit ads.**
  Skip paid Reddit for now.

### ChatGPT ads (OpenAI): **watch it, don't buy yet**

What's known (third-party guides; OpenAI publishes no benchmarks):
- Self-serve has run in the US since spring 2026 and now covers about 89 countries, France included. The **floor is
  $25/day per campaign**. The suggested starting bid is **$3–5 per click**, with reported clicks of $3–22. CPMs run
  about $18–65, and launch CPMs were a fixed $60
  ([Top Growth Marketing](https://topgrowthmarketing.com/how-much-do-chatgpt-ads-cost/),
  [Tryfocal](https://www.tryfocal.com/blog/how-much-do-chatgpt-ads-cost),
  [Everything-PR](https://everything-pr.com/chatgpt-ads-advertiser-guide),
  [GPT Ads AI](https://www.gptadsai.com/guides/chatgpt-ads-countries)).
- **Targeting:** in the US, state, DMA and ZIP. In the EEA, country only, with no custom audiences because ad
  personalisation is off there ([Relevant Audience](https://www.relevantaudience.com/ai/chatgpt-ad-policies-v1-7-november-2026/),
  [Seamwire](https://www.seamwire.com/guides/who-can-advertise-on-chatgpt)).
- **Policy:** financial and insurance ads are allowed case by case in the US and restricted elsewhere
  ([Relevant Audience](https://www.relevantaudience.com/ai/chatgpt-ad-policies-v1-7-november-2026/),
  [ChatGPT Ad Library](https://www.chatgptadlibrary.com/chatgpt-ads-policy)). We sell weather records, not insurance,
  but a reviewer who sees "insurance claim" in the copy may classify us as insurance. Expect friction in France.

**Verdict.** $3–5 per click against a $0.45–0.90 break-even is 4 to 10 times too expensive. The $25/day floor also
spends $750 a month before any signal arrives. The context is attractive (people literally ask ChatGPT "how do I prove
it hailed at my house"), but **being the cited answer costs nothing and converts better than an ad above the answer.**
Revisit once the auction matures or OpenAI publishes cost-per-acquisition data, and only in the US with ZIP targeting
during a storm.

**What makes us citable** (already mostly in place): the guides, `/methodology`, the storm pages, honest "what this
does and doesn't establish" language, and IndexNow for Bing. ChatGPT search and Copilot both draw on Bing's index.

### Perplexity: **gone**

Perplexity stopped taking new advertisers in October 2025 and is winding ads down
([MediaPost](https://www.mediapost.com/publications/article/409806/perplexity-stops-accepting-new-advertisers.html),
[eMarketer](https://www.emarketer.com/content/perplexity-retreat-ads-marks-split-on-ai-monetization-models),
[Campaign Asia](https://www.campaignasia.com/article/perplexity-pulls-the-plug-on-ads-citing-trust-concerns-for-ai/44kz4ahvfxx8q7nwkejtgjdgcr)).
It is not an option.

### Meta (Facebook and Instagram): **last**

- If Meta treats the ads as insurance-related (US special ad category, since January 2025), the geo-fence is lost: a
  15-mile minimum radius and **no ZIP targeting**
  ([Meta docs](https://developers.facebook.com/documentation/ads-commerce/marketing-api/audiences/special-ad-category),
  [Jon Loomer](https://www.jonloomer.com/special-ad-categories-meta-ads/)). We are not an insurer, but "insurance
  claim" in the copy invites the classification.
- It is interruption advertising for a product people need only in a narrow window. **But in France, local Facebook
  groups for storm victims ("sinistrés tempête X") are a free channel worth more than Meta ads.** Post there, as a
  person, with the free storm page.

### Channels that are not ads but beat them on economics

| Channel | Why | Cost |
|---|---|---|
| **Repeat buyers**: US public adjusters and roofers; FR **experts d'assuré**, couvreurs and associations of storm victims | One relationship brings many reports. They are the only audience for which "visibility" compounds | Time, plus a 10-report pack |
| **Being cited by ChatGPT and Copilot** | The free version of ChatGPT ads | Already being built (guides, storm pages, IndexNow) |
| **Storm pages + community answers** | Organic traffic arrives in the same spike | Built (US and FR) |

---

## 3. The storm-triggered setup (the part that can work)

The idea in the question, ads only for the right keywords in the hit area for the last X days, is the right one. Here
is the concrete shape.

### Which days the "last X days" should cover

Buyers don't search the day after the storm. They search when an adjuster disputes or denies the claim.
- **US:** claims are usually filed within days to weeks. Denials and lowball offers come 2 to 8 weeks later. Hail
  claims often remain open for up to a year, and longer in some states. **Window: from 3 days to about 60 days after
  the event**, weighted towards weeks 2 to 6. This is an inference, not a sourced figure: measure it with the storm
  pages' traffic.
- **France:** policyholders must declare a tempête or grêle loss within 5 working days. A catastrophe naturelle claim
  can be filed up to **30 days after the arrêté is published in the Journal officiel**, which itself comes weeks or
  months after the event. That gives **two windows**: from the orange or red vigilance until about 6 weeks after, and
  a second burst from the day a CatNat arrêté names a commune until about 45 days after. The second window is unique
  to France and very precise, because the arrêté lists the communes by name.

### Where the triggers come from (already in the product)

| | Trigger | Already ingested? | Geo-fence unit |
|---|---|---|---|
| US | SPC/NWS storm reports (hail ≥ 1", wind ≥ 58 mph), NWS warnings | Yes (LSRs, warnings, storm pages) | ZIPs within ~5–10 mi of the reports |
| FR | Vigilance orange/rouge (vent, orages, pluie-inondation, neige-verglas) | Yes (vigilance archive) | Département, then narrowed to communes where stations recorded ≥ 100 km/h gusts or COMEPHORE shows heavy rain |
| FR | CatNat arrêté naming the commune | Yes (Géorisques CatNat) | Communes listed in the arrêté |

So the product can already answer "where did a storm hit in the last 60 days". The missing piece is a small operator
command, something like `wxreport ads-targets --since 60d`, that prints the ZIP or commune list for pasting into
Google and Microsoft. It is operator tooling, not a marketing site, so it stays within the brief. **Don't build it
until the manual test below has shown that people click.**

### Campaign shape (both countries)

- **One "evergreen" campaign, always on, at $3–5/day.** Exact match on the money terms only, with the $1 / 0.70 € cap.
  It buys the base click-to-purchase rate.
- **One "storm surge" campaign, paused by default.** On a trigger: paste the ZIPs or communes, set Presence targeting,
  run at $10–20/day for the window, then pause. Its keywords carry the place and date (`hail [city] june 3`,
  `orage [commune] 13 août`) and point to **that storm's page**, which ends in the address form. The storm page is the
  best landing page because it proves the storm happened before asking for 9.99.
- **Mirror both in Microsoft Ads** with the Google import.
- **Negatives:** the list in `google_ads.md` §5, plus in French: `prévision`, `demain`, `aujourd'hui`, `radar`,
  `gratuit` (test it later), `emploi`, `couvreur`, `devis`, `avocat`, `assurance auto`, `comparateur`, `pas cher`.

### What "success" means for the test

Over the first ~300 paid clicks per country (about $150–300 / 150–250 € at the caps):
- **Go:** click → purchase ≥ 10 % and CPA ≤ $9 / 7.50 €. Scale the surge campaign and build `ads-targets`.
- **Partial:** 3–10 %. Keep only the surge campaign with tighter keywords, and work on the price or pack (section 4).
- **Stop:** under 3 %. Ads aren't the channel. Put the money into the repeat-buyer channel.

---

## 4. How to make ads pay: raise what a click is worth

At 9.99, ads at best break even. Three levers raise revenue per buyer without touching the 9.99 entry price, and none
of them is on the "do not build" list:

1. **Pro pack** (for example 10 reports for 79): for roofers, public adjusters and experts d'assuré. One pack sale pays
   for about 80 clicks. This was already flagged in `Next steps` §4.
2. **Second date or second address in the same order** (for example +4.99): many disputes involve "it was the storm on
   the 3rd, not the 12th".
3. **A price test at 14.99 or 19.99 on ad traffic only.** The French alternative (Météo-France's certificate) costs
   60–75 €. US rivals charge $14.95–49.95. A buyer in a dispute is not very price-sensitive. If the conversion rate
   holds, the break-even CPC rises by 50–100 %.

---

## 5. Before the first euro: prerequisites

1. **Click-ID capture.** Store `gclid`/`gbraid`/`wbraid`/`msclkid` with the visit, pass them into creem metadata, and
   record them on the paid order (steps in `google_ads.md` §5). Without this, ad sales can't be told apart from
   organic ones. **This is the only build this report recommends now.** It is small.
2. **Conversion upload.** At first, a manual weekly CSV upload to Google and Microsoft is enough. Automate later.
3. **France legal check on ad copy.** Rules on comparative advertising and "trompeur" claims; no "certifié" or
   "officiel"; show the price TTC. This is the same L1–L4 lawyer review, extended to ad copy.
4. **Check two things in the ad accounts directly:** that Google and Microsoft don't classify the ads as
   insurance/financial (France has the EU financial-services verification), and the real Keyword Planner CPCs for the
   French terms.

---

## Recommendation

| Order | What | Budget | Country |
|---|---|---|---|
| 1 | Build click-ID capture into the order flow | — | both |
| 2 | Google evergreen exact match + Microsoft import, $1 / 0.70 € cap | $3–5 / 3–5 € per day | US + FR |
| 3 | Pause-by-default surge campaigns; switch on by hand at the next orange/red vigilance (FR, in season now) or the next big hail day (US, spring) | $10–20 / day during a window | both |
| 4 | Free channels in hit areas: Nextdoor posts (US), Facebook storm-victim groups (FR), pro outreach to public adjusters and experts d'assuré | time | both |
| 5 | Read the numbers after ~300 clicks per country; go, partial or stop as in §3 | — | — |
| later | ChatGPT ads (US only, ZIP-targeted, during a storm), Nextdoor paid, `ads-targets` command, pro pack | — | — |
| no | Perplexity (closed), Meta paid, paid Reddit | — | — |

**France timing:** the storm season runs October to March, so a France test can start right away. In the US the hail
season starts around April, so an evergreen test there now mostly measures the base rate on low winter volume.

---

## Addendum (2026-12-09): France at 14,99 €, a concrete trial plan

### Economics at 14,99 € TTC

14,99 € − 2,50 € VAT − 0,98 € creem (3.9 % + 0,40) = **about 11,50 € net per sale**, against 7,50 € at 9,99 €.
That is +53 % of room per click, and it is still a fifth of Météo-France's certificate (60–75 €).

| Click → purchase | Max CPC at 9,99 € | Max CPC at 14,99 € |
|---|---|---|
| 5 % | 0,38 € | 0,58 € |
| 10 % | 0,75 € | 1,15 € |
| 15 % | 1,13 € | 1,73 € |

Changing the price on our side: a new creem EUR product at 14,99 € TTC, `CREEM_PRODUCT_ID_FR` and
`PRICE_CENTS_FR=1499`. The pages already format the price from config. Then the tests and docs that state 9,99 €,
and `wxreport check`.

### Channels for France

1. **Google Search:** most of the volume.
2. **Microsoft Ads:** imported from Google. It also covers Qwant, Ecosia and Copilot.
3. **Free, alongside:** Facebook groups of storm victims and local forums in the hit départements, and direct contact
   with experts d'assuré.
4. **Not for this trial:** ChatGPT ads (in the EEA they target the whole country only, insurance-adjacent copy is
   restricted, and the floor is $25/day), Meta paid, Reddit.

### Keywords: named storms are the cheap inventory

Météo-France names major storms (Ciarán, Domingos…). After a named storm, searches like "tempête Ciarán dégâts",
"tempête X assurance" and "rafales tempête X [ville]" spike. Few advertisers bid on them because roofers bid on
"couvreur". Each surge campaign gets:
- the storm's name plus `dégâts / assurance / indemnisation / rafales / vent`;
- `[ville] tempête [date]`, `vent violent [ville]` and `orage grêle [ville] [date]` for the hit communes;
- evergreen exact terms: `relevé météo assurance`, `attestation météo sinistre`, `preuve tempête assurance`,
  `relevé vent violent`, `relevé de rafales`, `certificat intempérie` (only with honest copy: "relevé indépendant,
  pas un certificat Météo-France").

Landing page: the town's storm page (`/fr/tempetes/...`) or `/fr/commander?loss_date=...&type=tempete`, prefilled.

### Changes on our side

**A. Sales tracking (needed before any spend)**
1. On every landing, store `gclid`, `gbraid`, `wbraid`, `msclkid` and `utm_*` (first touch) with the visitor id.
   `log_view` already stores `utm_*`.
2. Copy them onto the order when it is created, so a paid order carries its click.
3. In `/admin`: a table by campaign (visits, orders, paid, revenue), and a **conversions CSV** in Google's offline
   import format (gclid, conversion name, time, value, EUR) and Microsoft's (msclkid). Upload it by hand once a week;
   Google can also fetch it on a schedule from an HTTPS URL. No Ads API integration.
4. **Consent (France/EU).** Google requires consent signals for EEA users' conversions (Consent Mode v2 /
   `ad_user_data`). CNIL treats ad-conversion measurement as needing consent. The French privacy page currently
   promises "aucun cookie publicitaire ou de suivi tiers". So: a minimal consent banner on /fr (refusing must be as
   easy as accepting), click IDs kept only when consent is given, and an updated privacy page. This goes to the
   lawyer review too.

**B. Targeting the right places for the right time**
1. `wxreport ads-targets fr --since 45`: from the storm days already computed (`wxreport/fr/storms.py`: stations at
   ≥ 100 km/h, hail, vigilance colour) it writes a CSV of **radius targets** (lat, lon, ~15 km around each storm
   station, or the commune) plus the storm name, dates and keyword ideas. Google Ads Editor and Microsoft Ads Editor
   import radius targets in bulk.
2. An **operator alert** (the existing `Fulfiller.alert` email) when a new orange or red vigilance or a
   ≥ 100 km/h day appears: "switch on the surge campaign", with the CSV attached.
3. **Time limit:** set the campaign end date at activation (≈ 6 weeks after the storm). No code needed.
4. CatNat (second window): our CatNat lookup is per commune. A national "new arrêtés this week" list needs checking
   against Géorisques' API before building.

### Budget for the first trial (8 weeks, December–January, in season)

| Line | Setting | Cost |
|---|---|---|
| Google evergreen | exact/phrase, CPC cap 0,90 €, 5 €/day | ≈ 280 € |
| Microsoft evergreen | imported, cap 0,70 €, 2 €/day | ≈ 110 € |
| Surge windows | 15–20 €/day, Google + Microsoft, on vigilance orange/red only; assume 2–3 windows of ~10 days | ≈ 300–500 € |
| **Total ceiling** | | **≈ 700–900 €** |

Expected: about 700–1,000 clicks. Read it after 300 clicks:
- **Go:** ≥ 8 % buy (CPA ≤ 11,50 €). Keep it, raise the surge budget, consider 19,99 €.
- **Partial:** 3–8 %. Keep only the surge campaigns and named-storm keywords.
- **Stop:** < 3 %. Stop the ads and keep the free channels.

**Hard stop:** pause everything once 400 € has been spent with no sale.

---

## Addendum 2 (2026-12-09): one channel, smallest useful trial

**Google only, not Microsoft.** Microsoft is cheaper per click, but it carries about 10–15 % of French searches. On a
niche this small it would take months to reach the ~300 clicks needed to read the result. Google reaches them within
the trial. Microsoft becomes the cheap add-on if Google works.

### Budget: about 300 € ceiling over 8 weeks

| Line | Setting | Max |
|---|---|---|
| Evergreen | exact/phrase only, CPC cap 0,80 €, 3 €/day | ≈ 170 € |
| Storm surge | switched on by hand at an orange or red vigilance (vent, orages); target the départements under vigilance; 10 €/day; campaign end date = storm + 6 weeks | ≈ 130 € |
| **Ceiling** | | **≈ 300 €** |
| Hard stop | 150 € spent with no sale → pause everything | |

Check the Google Ads account for a new-advertiser credit in France ("dépensez X €, recevez X €"). If one is offered,
it can cover most of this. Google sets the terms, so read them first.

### Tracking without click IDs or a consent banner

The trial uses **manual CPC caps**, so Google doesn't need conversions sent back to bid well. That makes the
heavier parts unnecessary for now: no `gclid` storage, no upload to Google, no ad cookies, and no consent banner
(the privacy pages can stay as they are, except for a mention of campaign tags).

- In Google Ads, set a **final URL suffix**: `utm_source=google&utm_medium=cpc&utm_campaign={campaignid}&utm_content={adgroupid}&utm_term={keyword}`.
  `analytics.js` already keeps `utm_*` and drops everything else, `gclid` included, before anything reaches Umami.
- **Umami (main source):** paid visits appear under UTM source `google`, campaign and term. Add a **`purchase` event
  with `revenue` and `currency`** on the order status page the first time it shows "paid". Umami's Revenue and
  Attribution reports then show euros per campaign and keyword, next to the existing `order_cta` and
  `order_submit` events.
- **/admin (check against creem):** attach the visit's first-touch `utm_*` to the order, and add a table "by campaign /
  term": visits, orders submitted, paid, revenue. Sales come from the signed creem webhook, so this is the figure to
  trust if Umami and the admin disagree (Umami can miss a buyer who blocks scripts).
- Cost per sale = spend in Google Ads ÷ paid orders in that campaign. Done by hand once a week.

Upgrade later, only if the trial works and you want Google's automatic bidding: click-ID capture, conversion upload,
and the consent banner (Addendum 1 §A).

### Geographic targeting for the trial: by hand, no build

Google Ads targets French **départements** directly. At an orange or red vigilance: open the surge campaign, add the
départements, set the end date and switch it on. That takes five minutes. Our `/fr/tempetes` pages show which towns
had ≥ 100 km/h, for narrowing the area or choosing town keywords. The `ads-targets` export and the email alert
(Addendum 1 §B) are built only once storms come often enough that this becomes a chore.

### Builds needed for the trial (small)

1. France price at 14,99 €: new creem product, `CREEM_PRODUCT_ID_FR`, `PRICE_CENTS_FR=1499`, the tests and docs
   that state 9,99 €.
2. First-touch `utm_*` on the order, and the "by campaign / term" table in /admin.
3. The Umami `purchase` event with revenue, fired once per order.
