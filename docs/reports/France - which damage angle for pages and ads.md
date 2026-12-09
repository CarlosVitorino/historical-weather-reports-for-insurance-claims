# France: wind, hail, rain, lightning or floods? Which angle for the page and the ads (2026-12-09)

Question from the founder: in France we lead with wind damage (in the US, hail). Is wind the right angle, or is
there a better one for the landing page and the Google Ads trial? And who are the competitors?

Inputs:
- OpenSEO keyword metrics for France in French (76 terms, 31 with data).
- Six Google SERPs (France, desktop).
- Web research on insurance rules and claim costs.
- Our own data coverage (`wxreport/fr/`).

About 650 OpenSEO credits were used across both sessions.

## Short answer

**Keep wind as the lead angle for the storm-surge campaign. Add "heavy rain / roof leak" as the second angle, on the
page first and in ads only in a small, capped way. Do not advertise hail, lightning, floods or drought.**

Wind is not the biggest peril in France by money; hail is. But wind is the peril where all three of these hold:

1. **The insurer asks the customer for proof.** The storm guarantee usually needs gusts of about 100 km/h nearby, or
   several buildings damaged in the area.
2. **Our open data answers that exact question.** Every Météo-France station gust, with its hour, distance and
   bearing, sits next to the contract's threshold.
3. **We can target it in real time.** Wind vigilance plus station gusts of 100 km/h or more give us towns and
   départements (`fr-ads-targets`).

None of the other perils meets all three.

## Peril by peril

| Peril | Money at stake (France Assureurs 2025) | Must the customer prove it? | Our open data | Search demand (vol/month, FR) | Verdict |
|---|---|---|---|---|---|
| **Wind / storm** | Large and recurring; the storm-hail-snow guarantee is the main climate cost | **Yes**: ~100 km/h threshold, usually checked against Météo-France | **Strong**: station gusts, hour, distance; wind vigilance | tempête assurance 110 (320 in storm months); assurance tempête vitesse du vent 50 (210); dégât toiture tempête assurance 70; named storms 3k–33k at < 0,10 € | **Lead. Keep the surge campaign as planned.** |
| **Heavy rain / roof leak** | Water damage is the most frequent home claim | **Often**: the insurer separates "storm damaged the roof" (storm guarantee) from "wear and lack of upkeep" (refused) | **Unique**: COMEPHORE rain at the address on a 1 km grid, hour by hour. No competitor seen offers it. **But it is published 1–2 months late**; until then, only nearby rain gauges | fuite toiture forte pluie 720; fuite toiture assurance 320 (720 in winter); fuite toiture forte pluie assurance 210 @2,03 €; infiltration toiture assurance 90; assurance habitation fuite toiture 70 | **Second angle.** A dedicated guide page now; a small evergreen ad group with a hard cap |
| **Hail** | **The biggest**: 2,2 bn € of 5,2 bn € in 2025 | Sometimes. A weather report plus a neighbour's statement was accepted in court (Nîmes, May 2026) | **Weak**: "hail observed" flags at main stations only; no hail map or radar hail product in the open data | grêle voiture assurance 320 (1 600 in summer); grêle aujourd'hui 480 (curiosity); grêle toiture/habitation assurance 10 | **Don't lead.** Car hail is checked by the insurer's expert, not disputed on the weather. Optional summer test, capped |
| **Lightning** | Electrical appliances; frequent in the south-east, Aquitaine and Corsica | **Yes**: the "attestation de foudroiement" is often mandatory | **None**: no open strike-level data (Météorage and Keraunos are proprietary) | impact de foudre 9 900 (33k in summer, mostly maps and curiosity); attestation de foudroiement 10; relevé impact foudre assurance 30 | **Skip.** We cannot answer it, and promising it would be misleading |
| **Flood / mudslide** | Large, under the CatNat regime | **No**: the CatNat decree for the commune decides; the customer has 30 days after it is published | CatNat decrees via Géorisques (already in the report) | inondation catastrophe naturelle 90; inondation assurance 30 | **Skip in ads.** The report already shows the decree |
| **Drought cracks** | ~1 bn €, CatNat | **No**: decided by the decree and Météo-France's soil-moisture index (8 km grid), not by an individual report | — | sécheresse fissure maison 260 (880 peak); catastrophe naturelle sécheresse 170 | **Skip.** A report cannot change the outcome; selling one would be close to misleading |
| **Frost / snow** | Small | Sometimes | Good (temperatures, hours below zero) | too small to measure | Keep the guide; no ads |

Notes:
- The generic "certificate" terms cover every peril: attestation météo 70 @3,32 €; attestation météo pour assurance
  30 @3,76 €; certificat d'intempérie 40 @4,91 €. "Certificat intempérie gratuit" (50) and "certificat intempérie
  météo france" (50) are mostly people looking for free or official copies.
- *Certificat d'intempérie* is also the building trade's word for weather stoppages. The 3rd-ranking site sells to
  builders ("Attestation Météo BTP, 39 € HT"). That is why the trial keeps "intempérie" negative on evergreen.

## What the SERPs show (France, desktop, top 8 organic)

- **"attestation météo assurance" and "certificat intempérie"**:
  - Results are mostly small certificate sellers and how-to articles:
    - Météo-Contact PRO;
    - an "attestation et relevé météo (assurance, chantier)" seller at #1 for *certificat intempérie*;
    - Météo-France's own page (intramet);
    - JMA (quotes Météo-France at 61 € HT);
    - Attestation Météo BTP (39 € HT);
    - Normandie Météo.
  - A **hail-certificate article dated 15 Sept 2026** shows new sellers are writing per-peril pages.
  - An AI Overview and a "People also ask" box sit at the top of every query checked.
- **"attestation de foudroiement"**:
  - Every result is a seller with lightning data: catnat.net (36 € TTC, "vent, foudre, neige, pluie, grêle"), Météo
    Dordogne, an "Attestation Sinistre" site, and Météo-France outre-mer.
  - This confirms the lightning angle belongs to whoever holds strike data.
- **"fuite toiture forte pluie assurance" and "grêle toiture assurance"**:
  - **No certificate seller ranks.** The top 8 are all advice pages: roofers, insurers, comparison and legal blogs.
  - Several of them say outright that whether the storm guarantee applies depends on the wind or the weather that day,
    which is exactly the question our report answers.
  - This is the **gap**: a roof-leak searcher is never shown "here is what the weather did at your address".
- **"assurance tempête vitesse du vent"**:
  - Advice pages, insurer pages, and a forum post: *"Mon assurance me demande une preuve que le vent a soufflé à plus
    de 100 km/h"*.
  - That is our buyer in their own words. It is a strong confirmation of the wind angle.
- **Ads**: none appeared in these six results. The tool may not capture every ad, but it matches the low competition
  index (0,04–0,3). Real CPCs will likely sit well below the estimates.

## Competitors (prices for a homeowner's single certificate)

| Seller | Price | Perils | Gap we exploit |
|---|---|---|---|
| Météo-France (certificat d'intempérie) | ~61 € HT / ~73 € TTC | all, from its stations | price, delay (days), no distance or bearing to your address |
| Keraunos | 34 € wind/rain, 49 € lightning | wind, rain, hail, lightning (own network) | price; we show every nearby station, not one |
| catnat.net / Ubyrisk | from 36 € TTC | wind, lightning, snow, rain, hail | price |
| CertiMétéo | 32–36 €, instant PDF | wind, rain | price; no rain at the address |
| Météo-Villes | 49,99 € | wind, rain, temperature | price |
| Météo-Contact, Normandie Météo, Météo Dordogne, JMA, Prévimétéo | ~30–60 € | regional, often by hand | instant, national |
| Kitempu / Imensi, Attestation Météo BTP | 24–39 € HT | builders' weather stoppages | not our buyer |
| **Weather Evidence** | **14,99 €** | wind, rain (at the address), hail flags, frost, visibility, vigilance, CatNat | — |

At 14,99 € we are less than half the cheapest instant competitor. Rain at the address on a 1 km grid is something no
competitor showed.

## Recommendation

### Page (organic, no ad spend)
1. **Keep the home page neutral**: "Quel temps faisait-il chez vous le jour du sinistre ?" plus the claim cards. It
   is already multi-peril, so no change is needed.
2. **New guide: "Fuite de toiture après de fortes pluies : l'assurance paie-t-elle ?"**
   - Target *fuite toiture forte pluie assurance* (210), *fuite toiture assurance* (320) and *infiltration toiture
     assurance* (90).
   - Answer the question the advice pages leave open: if wind damaged the roof, the storm guarantee applies; if the
     roof leaked by itself, water damage applies or the insurer refuses for wear. Then show what we measure (station
     gusts plus rain) and what we don't.
   - Be honest that rain at the address arrives 1–2 months after the month. Before that, the report gives the
     nearest rain gauges.
   - The existing guide `/fr/guides/pluie-degat-des-eaux-inondation` stays the flood/CatNat page. The new one should be
     a sibling page, not a rewrite, because the search intent is different.
3. **Light edits to the hail guide**: say plainly that we show the main stations' hail observations plus the storm,
   wind and rain, not a hail map.

### Ads (the 300 € trial)
1. **Surge campaign: unchanged, wind only.**
   - Targeting: wind vigilance orange or red, or station gusts of 100 km/h or more.
   - Add "preuve vent 100 km/h assurance" and "assurance demande preuve vent" as phrase match. They had too little
     volume to measure, but they are the forum buyer's exact words.
2. **Evergreen campaign: add one small ad group, "Fuite toiture / forte pluie".**
   - Phrase match: "fuite toiture forte pluie assurance", "infiltration toiture assurance", "fuite toiture assurance
     tempête".
   - CPC cap 1,00 €, below the 2,03 € estimate. Because of the low competition it may still win cheap clicks; if not,
     it simply won't spend.
   - Negatives: couvreur, devis, réparation, bâche, locataire, propriétaire, copropriété, syndic, bail.
   - Landing page: the new guide, with the "eau" claim type preselected.
   - Ad copy: "Vent et pluie mesurés près de chez vous le jour de la fuite — 14,99 €". Do **not** promise "à votre
     adresse" for the last two months.
3. **Optional hail test, June–August 2027 only**, if the trial is a go:
   - Keyword: "grêle toiture assurance" (phrase match), cap 0,50 €.
   - Exclude anything with *voiture* or *carrosserie*.
4. **Not in ads:** lightning, flood, drought, frost.

### What would change this verdict
- An open, licensable lightning or hail data source from Météo-France. Lightning would become a third angle with
  clear demand, but only after checking its commercial-use licence (as the brief requires).
- If the roof-leak ad group's searches turn out to be mostly "who pays, tenant or landlord", drop it and keep only
  the guide.

## Sources
- France Assureurs 2025 climate claims, as reported by Europe 1, Boursorama and Assurances Labs: 5,2 bn € total,
  hail 2,2 bn €, drought ~1 bn €.
- Code des assurances L122-7 (storm guarantee) and the CatNat regime (30 days after the decree is published).
- Kohen Avocats on the Nîmes ruling of 28 May 2026 about proving hail.
- Lightning certificate practice and prices: Météo-France (61 € HT), Keraunos (49 €), catnat.net (from 36 € TTC).
- OpenSEO project 5ef2b631, France and French, search volumes as of Oct 2026 with 12-month trend; SERPs
  2026-12-09.
- `wxreport/fr/comephore.py`: COMEPHORE publication delay of 1–2 months.
