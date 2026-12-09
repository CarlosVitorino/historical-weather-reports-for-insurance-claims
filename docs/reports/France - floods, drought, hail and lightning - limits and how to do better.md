# France: floods, drought, hail and lightning — why we skip them today, and what would change that (2026-12-09)

Follow-up to `France - which damage angle for pages and ads.md`. Founder's questions:
- How confident are we in wind as the lead?
- Why do we skip floods and drought?
- Why is "hail observed" weak, and how could it be better without our own sensors? How do other companies do it?
- The founder works in weather events and could guide a more complex build if that is the key to a better angle.

Web research done today. Points not verified from a primary source are marked **(to verify)**.

## 1. How sure are we about wind as the lead?

**About 70 % sure for the paid trial this winter. Much less sure that it is the best long-term angle.**

For wind:
- The proof requirement is written into contracts: about 100 km/h, or several neighbouring buildings damaged.
- Buyers say it in their own words: "mon assurance me demande une preuve que le vent a soufflé à plus de 100 km/h".
- Our data answers it exactly (every station's gust, with distance and hour).
- Storm geography can be targeted automatically.
- December to March is storm season, so the trial runs in season.

Against:
- The volumes are small: hundreds of searches a month, with peaks during named storms.
- Hail costs insurers more than twice as much as wind does.
- We have **no conversion data yet**. Every argument above is about demand, not about who pays 14,99 €.

How the trial tests this without extra spend: each angle is its own ad group (storm surge, evergreen "attestation",
roof leak). Umami's campaign and term report and the admin "Campaigns" table show orders per ad group. If roof
leak converts better than wind after 8 weeks, we switch the lead. The decision should rest on orders, not on this
report.

## 2. Floods: why we skip them in ads, and the limits

**How a flood claim works:**
- A flood on a home is paid under the **CatNat regime** only if an interministerial decree recognises a natural
  disaster in the commune.
- The commune applies (within 24 months), and a commission decides using Météo-France's technical report. For
  rain-driven floods and runoff, that report gives the **return period** of the rain.
- Once the decree is in the Journal officiel, the homeowner has **30 days** to claim.
- **No decree means no CatNat cover**, however much water came in.
- The ordinary guarantees (storm, water damage, sometimes "événements climatiques") can still apply without a
  decree, depending on the contract. Then **the homeowner must prove that the natural event was the deciding
  cause** (Kohen Avocats, 2026).

Why we skip it in ads:
- In the common case (a decree exists), the decree is the proof. The homeowner doesn't need us, and our report
  already lists the decrees.
- Search demand is small: inondation catastrophe naturelle 90/month, inondation assurance 30.

Where a report **would** matter. These are real but narrow:
1. **No decree, or a refused decree**, while the contract's storm or water-damage cover could apply. The homeowner
   has to show the rain was exceptional at their address.
2. **The commune's application.** Mayors gather evidence for the prefecture. A rain return period at street level
   (COMEPHORE 1 km, archived since 1997) is exactly the commission's yardstick.

**What we lack today: rain intensity expressed as a return period.** We give millimetres per hour. We don't say "at
this address, 62 mm in 3 hours is roughly a 1-in-25-year event". That number is what the CatNat commission and
insurers think in. With 29 years of hourly COMEPHORE at 1 km, we could compute it per cell. That is a real, fairly
complex build, and it suits the founder's field (statistics of extremes; spatial pooling, because 29 years is short
for a 1 km cell).

The catch is the same as before: COMEPHORE is published 1–2 months late. For the first weeks after an event, the
return period could only come from the rain gauges.

## 3. Drought: why we skip it, and the limits

**How a drought claim works:**
- Cracks from clay shrink-swell (RGA) are paid **only** under a drought CatNat decree.
- The decree rests on Météo-France's **SWI** (soil wetness index) on an 8 × 8 km grid.
- The 2024 reform:
  - The main criterion is a seasonal SWI return period of at least ~10 years.
  - It added a "succession of droughts over 5 years" criterion.
  - It allows recognising a commune that touches one that qualifies.
- Since 1 Jan 2025 a decree governs the drought expertise itself.
- Refusal rates are high, and the 8 km grid is widely criticised (Senate).

**Why an address report doesn't help a homeowner:**
- The decision is per commune, from Météo-France's SWI, not from anything measured at the house.
- After the decree, the insurer's expert argues about **causation** (foundations, trees, building faults). That is
  geotechnics, not weather.
- Selling a "drought report" to a homeowner would suggest an influence on the outcome it doesn't have. That is close
  to misleading.

**Where something could exist (not now):**
- A commune-level **"Ma commune peut-elle être reconnue ?"** check. It would reproduce the CatNat SWI criteria from
  Météo-France's open SIM2 data, which includes daily SWI per 8 km cell **(to verify: exact SWI field and licence)**.
- It serves homeowners and associations deciding whether to push the mayor to apply, and mayors themselves.
- Search demand: sécheresse fissure maison 260/month (880 at peak), catastrophe naturelle sécheresse 170.
- It is a different product (commune, not address), and it is politically sensitive: we would be second-guessing
  Météo-France's published indices. **Not a first-version item.**

## 4. Hail: why our evidence is weak

**What we have:**
- "Hail observed" comes from the present-weather codes of Météo-France's **main stations** only, a few per
  département.
- Hail falls in **swaths a few hundred metres to ~10 km wide**. Most hailstorms pass between stations, so "no hail
  observed" proves nothing.
- We also show what surrounds hail (thunderstorm vigilance, gusts, intense hourly rain). That makes a claim
  *consistent*; it doesn't *locate* the hail.

**How others do it:**

| Who | Method | Data | For us |
|---|---|---|---|
| US (NOAA MRMS, HailTrace, Interactive Hail Maps, DTN) | **MESH** (maximum expected size of hail) from 3D radar reflectivity, swaths on a ~1 km grid, checked against spotter and Storm Events reports | NEXRAD is public in the US | Our US report already leans on this kind of public data. In France, the 3D radar input is not open (below) |
| Switzerland (MeteoSwiss) | **POH / MESHS** from radar volumes, calibrated with very dense crowdsourced hail reports from the MeteoSwiss app | On request; research use | Shows the method works in Europe |
| Météo-France (internal) | **HYDRE** hydrometeor classification every 5 min (graupel / medium / large hail) from dual-polarisation radar plus AROME; a **CNN severe-hail detector** on dual-pol radar (thesis funded by Météo-France and **Descartes Underwriting**, a parametric insurer) | Raw dual-pol radar is available via AERIS under an **R&D licence** only | Not usable commercially. Shows insurers pay for exactly this |
| catnat.net "Grêle Sentinelle" | Hail detection from **radar reflectivity** on a 1 × 1 km grid, updated every 6 h | Radar, commercial service | The closest to what we could build from open mosaics |
| Keraunos | **Volunteer observer network** plus radar plus reports; sells a commune-level hail database (KeraunosData) | Proprietary | Ground truth we don't have |
| ESWD (ESSL) | Europe's quality-checked severe weather reports (hail size, place, time) | **Non-commercial licence**; commercial use by agreement and a fee | The best ground truth in Europe, but it needs a paid deal |

## 5. How we could do better on hail and lightning without sensors

These are open or nearly open inputs, most promising first. Each needs its licence checked before launch (brief rule).

### A. Météo-France 5-minute radar mosaics (Etalab open licence): a 2D hail proxy
- **What:**
  - Météo-France's radar API serves the latest 5-minute reflectivity mosaics (1 km and 500 m) under the Licence
    Ouverte. **It has no archive.**
  - We would **archive it ourselves from day one**, every 5 minutes, and derive per-event swaths of maximum
    reflectivity.
  - Cores of 55 dBZ or more, sustained over several scans, are a classic (crude) hail proxy.
- **Strength:** a 1 km "the storm core passed over / 3 km south of your address at 17:40" map, which no station gives.
- **Limits:**
  - 2D maximum reflectivity is not MESH; it flags intense convection, not hail size.
  - Heavy rain can look the same.
  - **History starts the day we start archiving**, so the first useful season is May–Aug 2027.
  - Storage: ~2 × 288 files a day, manageable.
- **Wording:** "noyau orageux intense (≥ 55 dBZ) à X km", never "grêle confirmée".
- **Licence:** Licence Ouverte 2.0 allows commercial use with attribution.
- **Effort:** an archiver (cron, retries, checksums like our snapshots), a swath builder, and a map in the PDF.
  Medium.

### B. EUMETNET OPERA open radar data (CC BY 4.0): Europe composites and possibly single-radar volumes
- **What:**
  - OPERA composites became openly licensed (CC BY 4.0) from the **2025b release (Nov 2025)**.
  - Single-site data is licensed by each provider, "most CC BY 4.0, with some exceptions".
  - The archive is "being populated, newest to oldest".
- **Why it matters:**
  - If Météo-France's **3D polar volumes** are in ORD under CC BY, we could compute **real MESH / POH** for France,
    like the US and Switzerland.
  - The composite would also give past events back to before our own archive starts.
- **To verify first:**
  - Is France in ORD?
  - Volumes or only composites?
  - Licence and archive depth.
- **Effort:** high. Volume processing (Py-ART or wradlib), freezing-level heights from AROME or reanalysis, and
  calibration.

### C. EUMETSAT MTG Lightning Imager (open, CC BY 4.0 as listed in the Data Store): lightning near the address
- **What:**
  - Since 2024, MTG-I1's Lightning Imager sees lightning over Europe from space.
  - Products: flashes, groups, and accumulated flash radiance, every 10 minutes, at about 4.5 km pixels.
  - The Data Store lists them "free and unrestricted, CC BY 4.0" **(to verify for the flash product itself and the
    current data policy)**.
- **What it gives us:**
  - A credible "activité électrique à moins de X km de l'adresse entre 17:00 et 18:00" section.
  - A lightning-jump signal that also supports hail.
- **Limits:**
  - It sees total lightning (mostly in-cloud), with **kilometre-scale location error**.
  - The "attestation de foudroiement" insurers ask for is about **cloud-to-ground strikes located to a few hundred
    metres** (Météorage ground network). We could not sell an "attestation de foudroiement" and must not imply it.
  - We could offer "lightning activity near your address that hour" for 14,99 € as context, telling the buyer that
    some insurers require a Météorage certificate.
- **Effort:** medium. NetCDF ingestion (~0.5 MB per 10 min) and spatial queries.

### D. Ground truth: crowd and press reports
- ESWD needs a commercial agreement (a fee, amount unknown). It is the only quality-controlled hail-size dataset.
- Worth a single email to ESSL **only if A or B is built** and needs ground truth to calibrate.

### What we would sell once A and C exist
- Hail claim: "storm core ≥ 55 dBZ passed X km from your address at HH:MM, with lightning activity and gusts at the
  same time".
- Lightning: context only.

That makes hail a real second angle for the 2027 season (hail is the biggest claims cost in France). It also makes
the summer hail ad test meaningful.

## 6. Where this leaves the angles

| Angle | Now | With the builds above |
|---|---|---|
| Wind | **Lead**, strong data | unchanged |
| Rain / roof leak | Second; gauges now, COMEPHORE 1 km after 1–2 months | + return period ("1-in-N-year rain at your address"): stronger for refusals and for CatNat-adjacent cases |
| Hail | weak (station flags) | **A** (+B) + C: a credible "storm core over your address" map → summer 2027 angle |
| Lightning | none | C: context only, never an "attestation de foudroiement" |
| Flood | skip (decree decides) | return period helps the no-decree cases and communes' applications (small) |
| Drought | skip (decree on 8 km SWI) | separate commune-level checker, not a first-version item |

## Recommendation on builds (for the founder to choose; none started)
1. **Start the radar archiver now (A)**, even before deciding the product. It costs little, and every day not archived
   is lost for good. By May 2027 we would have a full season ready to use.
2. **Check B's licence and France coverage** (one email or a docs read). If volumes are open, MESH for France becomes
   possible, and that is the founder's field.
3. **Rain return periods from COMEPHORE**: the best fit with what we already have, and useful year-round.
4. **MTG lightning (C)** after the licence is confirmed: context for summer claims.

Don't build:
- a drought checker;
- anything that resells ESWD, Keraunos or Météorage data;
- anything labelled "attestation de foudroiement".

## Sources
- Météo-France radar data and licence: [Données radars (Confluence)](https://confluence-meteofrance.atlassian.net/wiki/spaces/OpenDataMeteoFrance/pages/670924818), [API Ciblée Radar](https://confluence-meteofrance.atlassian.net/wiki/spaces/OpenDataMeteoFrance/pages/853639355), [API Données Radar on data.gouv](https://www.data.gouv.fr/dataservices/api-donnees-radar), [Package Radar](https://www.data.gouv.fr/datasets/package-radar?resource_id=87668014-3d50-4074-9ba3-c4ef92882bd7), [Données Publiques: mosaïque radar](https://donneespubliques.meteofrance.fr/?fond=produit&id_produit=98)
- Météo-France raw radar via AERIS (research licence): [Radars MF portal](https://radarsmf.aeris-data.fr/en/home-page/), [Cat OPIDoR](https://cat.opidor.fr/index.php/Radars_MF), [AMT 2024 severe-hail CNN](https://amt.copernicus.org/articles/17/6707/2024/), [Thesis: hail detection with deep learning](https://theses.hal.science/tel-05070872/document), [Météo-France 2025 presentation](http://www.meteo.fr/cic/meetings/2025/JIA/presentations/s3_augros.pdf), [HYDRE (CNRM 2020)](https://www.umr-cnrm.fr/surfex/IMG/pdf/20200122-pre-journeesmontagnes_meteofrance.pdf)
- OPERA open data: [ORD API overview](https://eumetnet.github.io/openradardata-documentation/1-ORD-API-overview/), [ORD docs](https://github.com/EUMETNET/openradardata-documentation), [EUMETNET data policy](https://www.eumetnet.eu/data-access/data-policy/)
- MTG Lightning Imager: [LI accumulated flash radiance](https://user.eumetsat.int/catalogue/EO:EUM:DAT:0688), [LI lightning groups](https://user.eumetsat.int/catalogue/EO:EUM:DAT:0782), [MTG LI L2 guide](https://user.eumetsat.int/resources/user-guides/mtg-li-level-2-data-guide), [EUMETSAT data policy](https://www-cdn.eumetsat.int/files/2025-02/45173%20-%20Data_Policy(1442019%20V1).pdf)
- ESWD licence: [ESSL ESWD](https://www.essl.org/cms/european-severe-weather-database/), [Non-commercial user agreement 2026](https://www.essl.org/cms/wp-content/uploads/20260417_ESWD-User-Agreement-for-Non-Commercial-Use.pdf)
- Swiss POH/MESHS: [NHESS 2024 hail damage model](https://nhess.copernicus.org/articles/24/847/2024/), [POH/MESHS verification](https://egusphere.copernicus.org/preprints/2024/egusphere-2024-729/egusphere-2024-729.pdf), [MeteoSwiss automatic hail detection](https://www.meteoswiss.admin.ch/dam/jcr:ebcba4a5-8913-4f41-bd41-22c54596afbc/ab238.pdf)
- US hail swaths: [MESH tracks (NOAA WDTD)](https://vlab.noaa.gov/web/wdtd/-/mesh-trac-1), [DTN hail swath](https://dtn.com/wp-content/uploads/2024/09/ss-wx-hail-swath.pdf), [HailTrack (NOAA)](https://repository.library.noaa.gov/view/noaa/31633)
- Commercial hail and lightning in France: [catnat.net Grêle Sentinelle](https://www.catnat.net/services-meteo/services-sentinelle/grele-sentinelle/grele-sentinelle-vision), [KeraunosData](https://www.keraunos.org/keraunosdata-donnees-risques-meteo-france)
- Floods without a decree: [Kohen Avocats: is the decree enough?](https://kohenavocats.fr/2026/11/06/inondation-arrete-catastrophe-naturelle-indemnisation-assurance/), [Kohen Avocats: flooded home](https://kohenavocats.fr/2026/09/27/logement-inonde-tempete-catastrophe-naturelle-assurance-declarer-indemniser-contester-2026/), [Que Choisir](https://www.quechoisir.org/actualite-intemperies-et-catastrophe-naturelle-assurance-et-indemnisation-n21577/)
- Drought reform: [Ministère: adaptation du régime CatNat](https://www.ecologie.gouv.fr/presse/adaptation-du-regime-dindemnisation-catastrophes-naturelles), [Environnement Magazine 2024](https://www.environnement-magazine.fr/territoires/article/2024/05/14/148830/catastrophes-naturelles-modification-des-conditions-indemnisation), [Sénat report on RGA](https://www.senat.fr/rap/l23-613/l23-613_mono.html), [Altaïs: drought after the 2024 reform](https://altaisexpertises.fr/general/indemnisation-catastrophe-naturelle-secheresse/), [CCR CatNat 1982–2024](https://www.ccr.fr/wp-content/uploads/2026/02/20250610_BILAN_CAT_NAT_2024-3-3-1.pdf)
