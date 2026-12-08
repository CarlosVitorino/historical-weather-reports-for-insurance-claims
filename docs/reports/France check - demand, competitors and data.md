# France check — demand, competitors and data (2026-12-08)

Desk research, no code changed. Follows up `Other markets - social demand hunt.md`, which ranked
France as the best market outside the US. This is the same check we ran for Denmark.

## Headline

**France has real, paying demand, but it is already served: about seven sellers, one of them an
instant PDF at €32. It is a second US, not an open market.** The one angle nobody serves is a
homeowner checking the "bad weather days" their house builder claims. It is small and unproven.

## 1. Is there a free route? No.

- The "gratuit" in guide titles is misleading. No organisation issues a free *certificate*.
  Météo-France's raw readings are free to download, but they are not a certificate.
- Some insurers refund the certificate if the claim is paid.
- The official Météo-France certificate costs about **€62.50 excl. VAT / €73.20**. Forum users
  report about €74 and **almost a week** to receive it.
- A 2018 prefecture guidance note says **all insurers accept paid certificates**, and that the
  only differences between providers are **price and delivery time**. This answers the hunt's
  open question about acceptance. It is not a single-source claim: commercial providers say the
  same.

So, unlike Denmark, there is no free tool that insurers already accept.

## 2. How storm and hail claims work for consumers

- **Storm cover is compulsory** in any home policy that covers fire (Code des assurances
  L122-7). Cover does not depend on a government disaster decree, so homeowners must prove the
  storm themselves.
- **The 100 km/h threshold is contractual.** Most insurers use 100 km/h, some use 80 or no
  figure. Most policies accept either of two proofs:
  - wind above the threshold at the **nearest Météo-France station**; or
  - other well-built buildings damaged within about 5 km.

  A comparison of five policies found all five accept the "neighbours damaged" route; only two
  (MAAF, MACSF) also accept wind speed.
- **There is a known pain point:** "the nearest station may be 15–20 km away" and did not record
  the gust. French lawyers are publishing heavily in 2026 on refusals because "the wind did not
  reach 100 km/h" (several articles a month from one Paris firm alone). Courts have gone both
  ways: one accepted proof above 100 km/h, another rejected a claim when the expert measured
  86 km/h.
- **Hail:** a certificate is asked for mainly in isolated areas or when the event is not widely
  known. Car hail goes through the car insurer, not the home policy.
- **Deadline:** 5 working days to report.

This is the same job as our US product: a homeowner needs proof at the address, and the
nearest station is far away.

## 3. Competitors: crowded, including instant

| Seller | Price | Delivery | Notes |
|---|---|---|---|
| **CertiMétéo** (certi-meteo.fr, NOVAPEAK) | **€32–36 incl. VAT**; daily reading €30 | **PDF by email in under 5 minutes**, 24/7 | Direct equivalent of us. Independent of Météo-France. Also targets building sites. |
| Ubyrisk (catnat.net) | from €36 incl. VAT; packs of 10–40; building sites from €39 excl. VAT per month | 24 h (working days) | Volume offer for professionals |
| Keraunos | €34 wind/rain; €49 lightning | not stated | Minimum €15 kept if data is insufficient |
| Météo-Villes | €49.99 | about 1 working day | |
| Prévimétéo | not published | — | Cited on forums as cheaper than Météo-France |
| Kitempu / Imensi | €24 excl. VAT (construction) | 48 h | Construction only |
| Timpesta | published tariffs | — | Construction and claims |
| Météo-France | €62.50 excl. VAT / about €73 | up to about a week | The official reference |

**The hunt report missed CertiMétéo,** which already sells an instant PDF in France at about €32.
The price band is €24–50, with Météo-France at €73.

## 4. Construction: smaller than it looked

- **The building-trade unemployment scheme does not need certificates.** Construction firms in
  France get paid for weather stoppages through a fund called the CIBTP. The fund checks
  Météo-France orange or red weather warnings itself, so firms attach no certificate.
- **The real construction demand is delay penalties on house-building contracts.**
  - Under a CCMI (a fixed-price contract to build a single house), a builder who delivers late
    owes the owner at least 1/3000 of the contract price per day. On a €300,000 house, 60 days
    late is €6,000.
  - Bad weather is a valid excuse, but the builder must justify it day by day, usually with
    readings from the station nearest the site.
  - Kitempu, Timpesta, CertiMétéo and Ubyrisk sell these certificates to **builders**.
- **The unserved side is the homeowner.** Forum threads (forumconstruire.com: "Un constructeur a
  le droit de nous mettre en intempéries combien de fois…", 59 messages) show owners
  **contesting the weather days their builder claims**. Lawyers advise asking the builder for
  its weather records by registered letter.
  - A report that takes a site and date range and marks each claimed day as "rain/frost/wind
    above threshold: yes/no" at the nearest station would serve that owner. No seller targets
    them.
  - This is a **hypothesis**. It rests on forum threads only, and we have no volume data for it.

## 5. Data: open and fine for commercial use

- Since **1 January 2024** Météo-France has made all its public data free, including
  observations, climatology and radar, through meteo.data.gouv.fr and APIs.
- It uses the **Etalab 2.0 open licence**, which allows commercial reuse with attribution. I did
  not read each dataset's terms individually.
- There is no Storm Events equivalent, but a disaster-decree database (arrêtés CatNat) and the
  vigilance (warnings) archive exist. Not checked in detail.

## 6. Verdict and options

France is **a proven market but not an open one**. Our differences from CertiMétéo would be
station distance and direction, several stations, a timeline and a map. They are real
differences, but small, in a €32 market where the buyer mostly needs "a certificate my insurer
accepts".

Options, in my order of preference:

1. **Don't enter France as a general storm-certificate seller.** It would mean entering a price
   war against four or more incumbents in a language we don't operate in.
2. **Test the homeowner-vs-builder weather-days report** with one French landing page and a few
   ads on CCMI delay terms. It is cheap to test, nobody serves that side, and buyers have
   thousands of euros of penalties at stake. It is a new report type, not a translation of the
   US one.
3. **Take the same idea back to the US first.** Homeowners and buyers dispute "weather delay
   days" claimed by contractors in the US too. It fits our existing data and site, and it needs
   no new market. Worth a quick demand check.

## Sources

**Free route and price:** [certi-meteo.fr: free or paid?](https://certi-meteo.fr/blog/certificat-intemperies-gratuit-ou-payant) ·
[Luko guide](https://www.fr.luko.eu/assurance-habitation/sinistre/certificat-intemperie-gratuit/) ·
[Assurland](https://www.assurland.com/assurance-habitation/legislation/certificat-intemperie/) ·
[Marne prefecture note](https://www.marne.gouv.fr/content/download/23661/151120/file/CERTIFICAT%20D%27INTEMPERIE%20%20-%20%20fiche%20cadrage.pdf) ·
[Que Choisir forum](https://forum.quechoisir.org/post636505.html) ·
[Hérault prefecture](https://www.herault.gouv.fr/Politiques-publiques/Securite-et-protection-de-la-population/Protection-civile/Reglementations/Garantie-de-catastrophe-naturelle/Demande-d-attestation-de-bulletin-climatologique)

**Storm claim rules:** [LesFurets: 100 km/h](https://www.lesfurets.com/assurance-habitation/guide/assurance-tempete-vitesse-du-vent) ·
[catnat.net: did the wind reach 100 km/h?](https://www.catnat.net/articles-non-categorises/25222-indemnisation-tempete-par-les-assurances-le-vent-a-t-il-atteint-les-100-km-h) ·
[Selectra](https://selectra.info/assurance/actualites/marche/tempete-toiture-vitesse-vent-assurance-habitation) ·
[Kohen avocats: refusal for insufficient wind](https://kohenavocats.fr/2026/09/28/tempete-assurance-habitation-refus-vents-insuffisants-contester-prouver-2026/) ·
[Kohen avocats: Météo-France wind attestation](https://kohenavocats.fr/2026/11/15/attestation-vent-meteo-france-assurance-tempete-obtenir-prouver/) ·
[Kohen avocats: 100 km/h refusal](https://kohenavocats.com/tempete-assurance-refus-vent-100-kmh-prouver-contester-2026/) ·
[Ouest-France Trucmania](https://trucmania.ouest-france.fr/je-photographiais-mes-tuiles-arrachees-en-attendant-tranquillement-l-expert-le-jour-ou-j-ai-relu-la-ligne-sur-le-vent-dans-mon-contrat-j-ai-compris-pourquoi-on-me-refusait-tout) ·
[LeLynx: hail](https://www.lelynx.fr/assurance-habitation/garantie/grele/)

**Competitors:** [CertiMétéo](https://certi-meteo.fr/certificat-intemperies) ·
[Ubyrisk / catnat.net](https://www.catnat.net/component/content/article/6610-certificats-d-intemperies-vent,-foudre,-gr%C3%AAle,-neige,-pluie?catid=55:prestations&Itemid=239) ·
[Keraunos](https://www.keraunos.org/services/details-produits-services/certificats-et-attestations/certificat-meteo-intemperie-attestation-pluie-vent-tornade) ·
[Météo-Villes](https://certificat-intemperie.meteo-villes.com/)

**Construction:** [service-public: building-trade weather-stoppage scheme](https://entreprendre.service-public.gouv.fr/vosdroits/F39855) ·
[CAPEB](https://www.capeb.fr/actualites/chomage-intemperies-dans-le-btp-fonctionnement-conditions-et-indemnisation) ·
[FFB: delays and weather](https://www.ffbatiment.fr/gestion-entreprise/passer-executer-un-marche/executer-un-marche/dossier-ba/intemperies-comment-obtenir-la-prolongation-des-delais-et-l-indemnisation-des-dommages) ·
[forumconstruire: weather days thread](https://www.forumconstruire.com/construire/topic-386700-constructeur-droit-mettre-intemperies.php) ·
[forumconstruire: late delivery](https://www.forumconstruire.com/construire/topic-440345-retard-livraison-precautions.php) ·
[Peyronnet avocat: CCMI delays](https://peyronnet-avocat.com/2026/02/05/avocat-retard-de-livraison-ccmi/)

**Data:** [Government: Météo-France data becomes free](https://www.info.gouv.fr/actualite/meteo-france-la-reutilisation-des-donnees-publiques-devient-gratuite) ·
[Météo-France on data.gouv.fr](https://www.data.gouv.fr/fr/organizations/meteo-france/) ·
[wetterdienst: Météo-France provider](https://wetterdienst.readthedocs.io/en/latest/data/provider/meteofrance/index.html)
