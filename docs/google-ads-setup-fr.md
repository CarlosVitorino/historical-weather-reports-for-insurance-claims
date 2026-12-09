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

## 1. Check the account (10 minutes, once)

1. **Expert mode.** If the account opens in "Smart mode", go to Settings (Paramètres) → *Switch to Expert mode*
   (Passer en mode Expert). Smart campaigns can't use our keywords, caps or script.
2. **Currency and time zone.** Go to Admin → Account settings (Paramètres du compte).
   - Neither can be changed later.
   - **EUR** and **(GMT+01:00) Paris** are ideal.
   - If the account is in USD, it still works: set every cap in dollars (1,20 € ≈ $1.30). Or create a new EUR
     account under the same Google login (Admin → Access → *New account*). A new account is also more likely to get
     the new-advertiser credit (step 2).
3. **Billing.** Go to Billing (Facturation) → Settings.
   - Add a card.
   - Fill in your business details.
   - Add your VAT number if you have one, so VAT is reverse-charged rather than added.
4. **Advertiser verification.** If Google asks for it (a banner, or Billing → *Advertiser verification*), do it right
   away. Ads can be paused until it is done.
5. **Turn off auto-apply recommendations.** Go to Recommendations (Recommandations) → *Auto-apply* (Application
   automatique) and **untick everything**. Otherwise Google adds broad keywords and raises budgets by itself.
6. **Turn off auto-tagging.** Go to Admin → Account settings → *Auto-tagging* (Marquage automatique) and untick it.
   We use our own UTM tags, and the site drops `gclid` anyway.
7. **Tracking suffix for the whole account.** Go to Admin → Account settings → *Tracking* (Suivi) → *Final URL suffix*
   (Suffixe de l'URL finale) and paste:
   ```
   utm_source=google&utm_medium=cpc&utm_campaign={campaignid}&utm_content={adgroupid}&utm_term={keyword}
   ```
   If your account has no account-level field, paste it in each campaign instead (Settings → *Campaign URL options*).
8. **Optional: link Search Console.** Go to Tools → Data manager (Gestionnaire de données) → Search Console → link
   weatherevidence.com. It shows paid and organic searches side by side. Nothing else changes.

## 2. The "bonus" (promotional credit)

Google's credit for new advertisers usually works like this: "spend X € within 60 days, get X € of credit".

**Where to look:**
- **Billing → Promotions** (Facturation → Promotions). An offer already attached to the account is listed there, with
  its deadline and how much is left to spend.
- **The email address the Google Ads account belongs to.** Look for a message from Google Ads with a promotional code
  (search "code promotionnel" or "promotional code").
- **The Google Ads overview page.** Sometimes there is a banner there.

**To use a code:** go to Billing → Promotions → **+** and enter the code.
- Most codes must be entered **within 14 days of the account's first ad impression**, and only on an account that has
  never run ads before.
- Enter it **before** step 4 if you have one.

**Watch the spend condition.** If it says "spend 400 € to get 400 €", our 300 € trial would not reach it.
- Don't raise the budget just to win the credit.
- Decide at week 6, when we know whether sales are coming in.
- If it says "spend 100 € / get 100 €" or similar, it is free money for the trial.

## 3. Shared negative list (once, used by both campaigns)

Go to Tools → Shared library (Bibliothèque partagée) → **Exclusion lists** (Listes d'exclusion de mots clés) → **+**.
Name it **FR négatifs**. Paste one per line:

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
   - You will see "No conversion tracking" warnings. **Ignore them.** We measure sales in Umami and /admin.
   - Don't install the Google tag: our privacy pages promise no ad cookies.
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
- Attach the shared list: Campaign → Keywords → Negative keywords → *Use keyword list* → **FR négatifs**.
- Also add **intempérie** and **intempéries** here (campaign level). "Certificat intempérie" searches are mostly from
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
- Attach **FR négatifs**. Add the same sitelinks and callouts.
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
   negative keyword* to the **FR négatifs** list. This is the most useful action of all.
2. **Spend and sales.** Compare Google's cost per campaign with orders per campaign in /admin → Campaigns (or Umami →
   Revenue / Attribution, filtered by `utm_campaign`, which is the campaign's number).
3. **Hard stop:** at **150 €** spent with no sale, pause both campaigns and tell me what the search terms looked like.
4. **The "gratuit" test:** after the first week, if searches with "gratuit" got clicks but no sales, add
   **gratuit** to FR négatifs.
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
