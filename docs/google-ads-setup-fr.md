# Google Ads: France trial setup, step by step

For an existing Google Ads account that has never run a campaign for weatherevidence.com. Menu names are given in
English with the French label in brackets. Google moves menus often: if one isn't where this says, use the search
box at the top of Google Ads.

The plan behind every number here: `docs/ads-trial-plan.md`.
- Budget: about 300 € over 8 weeks.
- Hard stop at 150 € spent with no sale.

## 0. Before Google Ads (our side)

1. creem: create the 14,99 € product (tax included in the price).
2. On the server's env file:
   - `CREEM_PRODUCT_ID_FR=…` and `PRICE_CENTS_FR=1499`
   - `ADS_TARGETS_KEY=` set to the output of `openssl rand -hex 24`
3. Deploy main, then run `wxreport check`. It must not report problems.
4. Check in a browser:
   - `https://weatherevidence.com/fr` shows **14,99 €**.
   - `https://weatherevidence.com/api/fr/ads-targets.json?key=<your key>` returns JSON. Without the key it returns 404.
   - `https://weatherevidence.com/fr/guides/fuite-toiture-forte-pluie-assurance` opens.

## 1. Account settings (Admin → Account settings)

In the current interface, the left-hand menu has **Create (+), Campaigns, Goals, Tools, Billing, Admin**. Admin is the
gear icon, at the bottom. Everything in this step is on **Admin → Account settings**: click a row's arrow (⌄) to open
it, change it, and press **Save** inside that row.

| Row | Do | Why |
|---|---|---|
| Account Status | Reload the page after reactivating; it should no longer say "Cancelled" | — |
| Time zone | **Leave it.** It can't be changed. WET is one hour behind Paris | It only shifts when the daily budget "day" starts. We use no ad schedule |
| Auto-tagging | Open it, **tick** "Tag the URL that people click…", Save | Adds `gclid` to each ad click. The server keeps it for the Purchase import (step 2b); UTM tags still work alongside |
| Tracking | Open it, paste the suffix below into **Final URL suffix**, leave "Tracking template" empty, Save | Every ad click then arrives tagged with campaign, ad group and keyword |
| Negative keywords | Open it, paste the list from step 3, Save | Account-level negatives apply to both campaigns at once |
| Auto-apply | Already **Turned off**. Leave it | Stops Google adding broad keywords or raising budgets by itself |
| Data protection contacts | Optional: your name and email | Google's GDPR contact; not needed to run ads |
| Everything else | Leave as is | — |

The Final URL suffix:
```
utm_source=google&utm_medium=cpc&utm_campaign={campaignid}&utm_content={adgroupid}&utm_term={keyword}
```

Other places:
- **Billing** (card icon): your card, the old 2,87 € balance (it will be charged; normal), and **Promotions**.
- **Tools** (wrench icon) → *Bulk actions* → **Scripts** (step 6); *Troubleshooting* → **Ad preview and diagnosis**
  (step 7).
- **Campaigns** → *Insights and reports* → **Search terms** (step 8).

The account is already in Expert mode: Smart mode has no Account settings page like this one.

## 2. The 400 € promotion

Clicking the offer attaches it to the account. Check its terms in **Billing → Promotions** (in Billing → *Summary* if
there is no Promotions entry). They are usually "spend 400 € on ads within 60 days, then 400 € of credit is added",
but the page gives the exact amount, deadline and progress.

- The credit is added automatically once the spend condition is met. You don't enter anything.
- It then pays for later clicks.
- **It does not change the trial's rules.** Our plan spends about 300 € in 8 weeks, and the hard stop at 150 € with no
  sale still applies. Reaching 400 € only makes sense if sales have started by about week 4. Then the credit
  effectively pays for the next 400 € of clicks.
- Note the deadline. Re-check this decision at week 4.

## 2b. The Purchase conversion (imported, no Google tag)

Paid orders reach Google Ads as **offline click conversions**: the server keeps the ad's `gclid`, the buyer ticks an
optional box before paying, and the script `deploy/google-ads/purchase-conversions.js` uploads those sales every hour.
How it works: `wxreport/adclicks.py`.

1. **Goals → Conversions → Summary → + Create conversion action.** If a flow offering "Set up with a Google tag" is
   open, press **Cancel** (or the ✕) first: that path makes a website action that needs the tag.
2. Choose **Import** → **Other data sources or CRMs** → **Track conversions from clicks** → **Continue**. If Google
   offers *Data Manager* instead, pick the *Google Ads click conversions file / clicks* option there.
3. Settings:
   - Goal and action optimization: **Purchase**.
   - Conversion name: **Purchase** (exactly; the script uses this name, or set `ADS_CONVERSION_NAME`).
   - Value: **Use different values for each conversion**, default **14.99 EUR**.
   - Count: **One**.
   - Click-through conversion window: **90 days**.
   - Attribution: leave the default (data-driven).
4. **Save and continue**, then **Done**. Skip "upload a file now": the script does it.
5. **Goals → Summary**: on **Purchase**, make sure it says *Primary* (Account default). On **Phone call leads**, open
   the ⋮ menu → **Set as secondary** (or remove the goal). We have no phone line.
6. **Admin → Account settings → Auto-tagging**: ticked (step 1).
7. Script: step 6, second script.

With *Maximize clicks* the conversions don't change bidding; they show which campaigns and keywords sold. Bid on them
(Maximize conversions or target CPA) only after about 15–30 imported sales.

## 3. Negative keywords (account level, both campaigns)

In Admin → Account settings → **Negative keywords**, paste one per line:

```
demain
aujourd'hui
prévision
prévisions
10 jours
15 jours
en direct
radar
heure par heure
la chaine météo
vigilance
emploi
recrutement
stage
formation
couvreur
artisan
devis
moto
assurance auto
comparateur
simulation
pas cher
résiliation
loi hamon
chômage
congés
btp
animaux
```

## 4. Campaign 1: "FR evergreen" (always on)

**Campaigns** (Campagnes) → **+** → *New campaign*.

1. Objective: **Create a campaign without guidance** (Créer une campagne sans objectif).
2. Campaign type: **Search** (Réseau de Recherche). Untick the conversion goal boxes if offered.
   - Conversion goal: keep **Purchase** (step 2b). Don't install the Google tag: our privacy pages promise no ad
     cookies.
3. Name: **FR evergreen**.
4. Bidding (Enchères):
   - Click *Or, select a bid strategy directly* (Ou sélectionnez directement une stratégie) → **Manual CPC** (CPC
     manuel). Leave *Enhanced CPC* unticked.
   - If Manual CPC isn't offered: pick *Maximize clicks* with a **maximum CPC bid limit of 1,20 €** and switch it to
     Manual CPC in Settings after publishing.
5. Networks (Réseaux): **untick** *Search partners* and **untick** *Display Network*.
6. Locations:
   - Location: **France**.
   - Open *Location options* and choose **Presence: people in or regularly in your targeted locations**.
7. Languages: **French**.
8. EU political ads: **No**.
9. Broad match (Requête large): **off**.
10. More settings: *Automatically created assets* (Éléments créés automatiquement) **off**. *Ad rotation*: leave
    "Optimize".
11. Budget: **3 € per day**.

### Ad group A: "Attestation"
- Default bid: **1,20 €**.
- Final URL: `https://weatherevidence.com/fr`
- Keywords: one per line. The brackets and quotes are part of the keyword.

```
[attestation météo pour assurance]
[attestation météo]
"attestation météo assurance"
"relevé météo assurance"
"relevé vent assurance"
"preuve vent 100 km/h assurance"
"assurance demande preuve vent"
```

Ad (Responsive search ad):

| Headlines (max 30) | |
|---|---|
| Relevé météo pour assurance | Rafales, pluie, orage, grêle |
| Attestation météo : le relevé | Toute date depuis 2000 |
| Le temps à votre adresse | Stations proches + distance |
| Vent et pluie heure par heure | PDF en 1 minute : 14,99 € |
| À joindre à votre déclaration | Contester un refus d'assureur |
| Relevé indépendant | Sans abonnement ni compte |

Descriptions (max 90):
1. Les rafales, la pluie, l'orage et la grêle mesurés près de chez vous le jour du sinistre.
2. Chaque station à 50 km, sa distance, sa direction. PDF en 1 minute, 14,99 €.
3. Vent insuffisant selon l'assureur ? Vérifiez toutes les stations proches.
4. Relevé indépendant établi à partir des données publiques de Météo-France.

### Ad group B: "Fuite toiture"
- Default bid: **1,00 €**.
- Final URL: `https://weatherevidence.com/fr/guides/fuite-toiture-forte-pluie-assurance`

Keywords:
```
"fuite toiture forte pluie assurance"
"infiltration toiture assurance"
"fuite toiture assurance tempête"
"fuite toiture assurance"
```

Ad-group negatives (open the ad group → Keywords → *Negative keywords*):
```
couvreur
réparation
bâche
locataire
propriétaire
copropriété
syndic
bail
```

| Headlines (max 30) | |
|---|---|
| Fuite de toiture après pluie ? | Tempête ou usure du toit ? |
| Vent et pluie ce jour-là | Le vent et la pluie mesurés |
| Relevé météo : 14,99 € | Pour l'assurance habitation |
| Pluie heure par heure | Rafales des stations proches |
| PDF en 1 minute | Relevé indépendant |

Descriptions:
1. Le vent a-t-il abîmé le toit ? Rafales et pluie mesurées près de chez vous ce jour-là.
2. Tempête ou dégât des eaux : l'assureur cherche la cause. Voyez ce que le temps a fait.
3. Rafales proches, pluie heure par heure, orage observé. PDF en 1 minute, 14,99 €.
4. Relevé indépendant établi à partir des données publiques de Météo-France.

### Campaign assets
Add these on the campaign (Assets / Éléments). They make the ad bigger for free.

- **Sitelinks** (Liens annexes):
  - "Relevé tempête" → `/fr/releves/tempete`
  - "Relevé pluie" → `/fr/releves/pluie-inondation`
  - "Le seuil de 100 km/h" → `/fr/guides/tempete-100-km-h-assurance`
  - "Comment c'est construit" → `/fr/methodologie`
- **Callouts** (Accroches): Paiement unique · PDF en 1 minute · Toute date depuis 2000 · Sans compte
- **Structured snippet** (Extraits de site), header *Types*: Tempête, Grêle, Fortes pluies, Gel, Accident de la route
- **Business name**: Weather Evidence. Add a logo if you have one.

### Negatives on this campaign
- The account-level list (step 3) already applies here. Also add **intempérie** and **intempéries** here (campaign level). "Certificat intempérie" searches are mostly from
  builders.

Publish.

## 5. Campaign 2: "FR storm surge" (the script switches it on and off)

Same steps as campaign 1, with these differences:

1. Name: exactly **FR storm surge**. The script finds it by this name.
2. Manual CPC. Budget **10 € per day**.
3. Location: one temporary département, for example **Finistère**, with **Presence**. The script replaces it.
4. One ad group, "Tempête", default bid **0,80 €**.
   - Final URL: `https://weatherevidence.com/fr/releves/tempete`

Keywords:
```
"tempête assurance"
"assurance tempête vitesse du vent"
"dégât toiture tempête assurance"
"assurance habitation tempête"
"déclaration sinistre tempête"
"tempête arbre tombé assurance"
```

When Météo-France names a storm (for example "Nils"), add these with a **0,15 €** bid, and remove them about 6 weeks
later:
```
"tempête nils assurance"
"tempête nils dégâts"
```

| Headlines (max 30) | |
|---|---|
| Tempête : prouvez le vent | Le vent a-t-il fait 100 km/h ? |
| Rafales mesurées chez vous | Rafale max à votre adresse |
| Seuil de 100 km/h atteint ? | Relevé tempête : 14,99 € |
| Toiture, arbre, clôture | Pour votre assureur |
| Toutes les stations à 50 km | Heure et distance de la rafale |
| PDF en 1 minute | Refus pour vent insuffisant ? |

Descriptions:
1. La rafale max de chaque station proche, son heure, sa distance, face aux 100 km/h.
2. Toit, arbre, clôture abîmés ? Joignez les mesures du jour à votre déclaration.
3. 14,99 € TTC, paiement unique. Toutes les stations à moins de 50 km de votre adresse.
4. Relevé indépendant établi à partir des données publiques de Météo-France.

Finish:
- Add the same sitelinks and callouts (the account-level negatives already apply).
- Publish, then **pause the campaign right away** (Campaigns list → status dot → *Pause*).

## 6. The script (switches the storm campaign by itself)

1. Go to Tools → Bulk actions (Actions groupées) → **Scripts** → **+** → *New script*.
2. Paste all of `deploy/google-ads/fr-storm-surge.js`.
3. In `CONFIG`:
   - Put your key in `URL` (replace `PUT_ADS_TARGETS_KEY_HERE`).
   - Put your email in `NOTIFY`.
   - Keep `DRY_RUN: true`.
4. **Authorize** (Autoriser), then **Preview** (Aperçu). Read the log. It should list the towns and départements it
   would target, or say "no storm since …".
5. If it looks right:
   - Set `DRY_RUN: false` and save.
   - Next to the script, set the frequency to **Hourly** (Toutes les heures).
6. From then on you get an email each time it switches the campaign on or off.

## 7. Check before spending

- **Ad status.** Ads show "Under review", then "Eligible", usually within one working day.
  - If one is "Disapproved" (for example for the Météo-France name in description 4, as a trademark), delete that
    description. The other three are enough.
- **Don't search for your own ads** over and over. It lowers their quality score. Use Tools → Troubleshooting →
  **Ad preview and diagnosis** (Aperçu et diagnostic des annonces), with location France and language French.
- **Test the tracking.**
  - Open `https://weatherevidence.com/fr?utm_source=google&utm_medium=cpc&utm_campaign=test&utm_term=test` once.
  - Check that it shows in Umami (Sources / UTM) and in /admin → Campaigns.
  - The `test` rows are harmless.

## 8. Routine while it runs (10 minutes, twice a week)

1. **Search terms** (Termes de recherche) under each campaign. For anything irrelevant, tick it and choose *Add as
   negative keyword*, at campaign level or in Admin → Account settings → Negative keywords. This is the most useful action of all.
2. **Spend and sales.** Compare Google's cost per campaign with orders per campaign in /admin → Campaigns (or Umami →
   Revenue / Attribution, filtered by `utm_campaign`, which is the campaign's number).
3. **Hard stop:** at **150 €** spent with no sale, pause both campaigns and tell me what the search terms looked like.
4. **The "gratuit" test:** after the first week, if searches with "gratuit" got clicks but no sales, add
   **gratuit** to the account's negative keywords.
5. **Leave bids alone** for the first 2 weeks. Then:
   - if an ad group shows "Below first page bid" and its search terms look right, raise its cap by 0,10 €;
   - never go above 1,50 €.

## 9. Reading the result (after 8 weeks or about 150 clicks)

Per ad group (Attestation, Fuite toiture, Tempête), from /admin → Campaigns:

| Click → purchase | Decision |
|---|---|
| **8 % or more** | go: keep it, raise budget step by step |
| **3–8 %** | keep only the best ad group and named-storm keywords |
| **under 3 %** | stop ads; keep the free channels |

Whichever ad group sells best becomes the lead angle for France.
