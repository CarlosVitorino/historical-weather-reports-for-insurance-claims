# Canada check — demand, competitors and data (2026-12-17)

Desk research, no code changed. Same check we ran for France and Denmark: is there demand, who already serves
it, and is there free public data we may sell from. Demand figures are Google Ads monthly searches from
DataForSEO via OpenSEO (project "Weather Evidence"; Canada = location 2124, run in English and in French).

## Headline

**Not now.** Canada has almost no search demand for a claim report, and a Canadian report built only on Canadian
government data would be thinner than the US and French ones. The part that is good news is that nobody
sells an instant per-address report there and the data licence allows commercial use. But an empty market with
no searches is not a proven market, and neither the US nor France has repeatable sales yet. Revisit once one of
them does.

## 1. Demand: about a tenth of the US, almost none in French

Same keywords in both countries (Canada has about 1/9 of the US population):

| Keyword | Canada | US | CA / US |
|---|---|---|---|
| historical weather | 1,300 | 12,100 | 11% |
| historical weather data | 1,000 | 6,600 | 15% |
| past weather | 1,000 | 9,900 | 10% |
| historical weather report | 40 | 320 | 13% |
| hail map | 40 | 1,600 | 3% |
| hail damage claim | 40 | 110 | 36% |
| hail report by address | not measurable | 140 | — |
| hail report near me | not measurable | 210 | — |
| certified weather report | not measurable | 50 | — |
| weather history by date | 20 | 880 | 2% |

- **Every claim-intent phrasing is below Google's floor in Canada** ("weather report for insurance claim",
  "weather verification", "certified weather data", "weather data for insurance claim", "storm report").
  In the US the measurable money terms were the "hail report by address" family; in Canada that family
  does not register at all.
- **French (Québec) is close to zero.** "historique météo" 210, "historique météo québec" 30, "tempête québec"
  170. "certificat météo", "certificat d'intempérie", "attestation météo", "attestation intempérie",
  "rapport météo assurance" and "grêle assurance" all return nothing. The French-language angle that works in
  France does not carry over.
- **Where Canadian demand does exist, it is local and event-driven:** "tornado ottawa" 6,600, "hail calgary" 1,600,
  "calgary hail storm" 1,300, "calgary historical weather" / "edmonton historical weather" 480 each, "calgary hail
  damage" 210. Hail is the Prairie story (Calgary 2024: about $2.8 billion insured, 130,000+ claims).
- **Much of the hail-claim search is about cars through public insurers:** "mpi hail damage claim" 590, "sgi hail
  damage claim" 90, "does car insurance cover hail damage" 140. Manitoba (MPI) and Saskatchewan (SGI) run auto
  insurance themselves and handle storm verification in bulk, so the claimant rarely needs to prove the weather.
- "environment canada historical weather" (590) and "historical weather data canada" (260) show people already
  know where the free data is. The SERP for "historical weather data canada" is led by climate.weather.gc.ca.

## 2. Competitors: no instant product, but no one asking for one either

- **Canadian SERPs have no seller.** "weather report for insurance claim" (Canada) returns news about Calgary
  hailstorms and IBC claim tips. "certified weather report canada" returns Environment Canada and The Weather
  Network. "hail report by address" returns ECCC data endpoints and radar sites. No one sells a per-address
  PDF in these results, in English or in French.
- **The official route is ECCC, at cost recovery:** archived data retrieval is $118 an hour, one hour minimum,
  typically 1–4 hours ([MSC cost-recovered services](https://eccc-msc.github.io/open-data/cost-recovered/readme_en)).
  Certified past-weather reports for court and insurance exist, ordered by email (listed in a
  [community directory](https://peel.cioc.ca/record/BRA0044?Number=1)). Our earlier hunt found the same
  (`Other markets - social demand hunt.md`).
- **Contractor tools reach Canada.** HailTrace says it maps hail and wind across the US, Canada and Australia;
  Interactive Hail Maps sells to roofers and adjusters (Canadian coverage not confirmed). That is the roofer-side
  market, the same as in the US.
- **Free data does the rest.** climate.weather.gc.ca shows station hourly and daily data free, and Canadians
  search for it by name.

Compared with France: France had about seven paid sellers and a 60–75 € official certificate, which proved people
pay. Canada has no such proof. The gap could be an opening, but the search data says it is more likely that the
need is met by the insurer, the free ECCC site or the roofer.

## 3. Open data: commercial use is allowed, but the report would be thinner

**Licence: good.** The ECCC Data Servers End-use Licence (v2.1, September 2022) is worldwide, royalty-free and
explicitly allows commercial use, on condition that ECCC is credited as the source. Weather alerts must be
reproduced without changing their content or intent
([licence](https://eccc-msc.github.io/open-data/licence/readme_en)). Older "limited use" texts still appear on
some climate.weather.gc.ca pages ([example](https://climate.weather.gc.ca/prods_servs/attachment1_e.html)), so a
lawyer should confirm which licence covers the bulk hourly download before launch. The brief's rule that a new
country must run on its own public data (not on NOAA's copy of Canadian stations) is met by ECCC.

**Data coverage against the four things that make our report different:**

| Differentiator | US / France | Canada (ECCC and public sources) |
|---|---|---|
| Station-pinned measurements | GHCNh / Météo-France hourly, with gusts | Hourly climate data is free (temperature, wind speed and direction, visibility, weather). As far as I know the hourly download has **no gust column**; gusts come from daily data ("Spd of Max Gust"), recorded only above about 30 km/h and only at some stations. Needs checking against a real file. |
| Distance and bearing from the address | Ours | Ours. Works the same. |
| Storm events database | NCEI Storm Events / CatNat decrees | **No equivalent.** The Integrated Canadian Hail Database (ECCC + Northern Hail Project) stops at 2022 and is a research dataset that asks users to contact the authors ([Zenodo](https://zenodo.org/records/8015925)). The Northern Tornadoes Project publishes tornado tracks (licence not checked). |
| Hail and lightning feeds | NOAA hail reports and MRMS / Météo-France | **No ongoing official hail feed.** Lightning: ECCC publishes a 2.5 km, 10-minute lightning density grid as open data ([open.canada.ca](https://open.canada.ca/data/en/dataset/75dfb8cb-9efc-4c15-bcb5-7562f89517ce)); how far back the archive goes is not confirmed. Raw strike data belongs to Vaisala and is out of scope under the brief. |
| Warnings in force | NWS alerts archive / vigilance archive | **Only the last month** is kept on MSC Datamart ([alerts readme](https://eccc-msc.github.io/open-data/msc-data/alerts/readme_alerts-datamart_en)). We would have to start archiving alerts ourselves and would have no history for past storms. |

So a Canadian report today would be "station readings with distance and direction", which is close to what
ECCC's free site already shows. Two of the four things that make the US report worth paying for would be
missing, and warnings would be missing for any date before launch.

## 4. Claims context

- Canadian home policies generally cover wind and hail. Refusals usually turn on maintenance or wear rather than on
  whether the wind was strong enough. There is no contractual wind threshold like France's 100 km/h, which is the
  thing that makes a station reading decisive there.
- Car hail in Manitoba, Saskatchewan and BC goes through the public insurers (MPI, SGI, ICBC), who verify storms in
  bulk.
- Disputes go to the insurer's internal ombudsman, then the provincial or general insurance ombudservice. I found
  no Canadian guidance that tells claimants to bring weather data, unlike France.

## 5. Recommendation

1. **Do not open Canada now.** The demand and data would both be weaker than in the markets already open, and
   adding a third market before either has repeatable sales spreads the effort thin.
2. **Revisit when** the US or France has a steady weekly sales count and a known cost per sale. Then the cheapest
   test is one Prairie hail page (Calgary, Edmonton, Winnipeg, Regina) in English only, since French demand is nil.
3. **Before any build, check three things:** (a) whether the ECCC hourly file carries gusts; (b) how far back the
   open lightning density archive goes; (c) whether the Northern Hail Project has opened its promised public data
   portal, and on what terms. Then have a lawyer confirm the licence for the bulk hourly download.

## Sources

- Keyword volumes, SERPs: DataForSEO via OpenSEO, 17 Dec 2026 (Canada 2124 en/fr, US 2840 en).
- [MSC cost-recovered services](https://eccc-msc.github.io/open-data/cost-recovered/readme_en) ·
  [ECCC End-use Licence](https://eccc-msc.github.io/open-data/licence/readme_en) ·
  [climate.weather.gc.ca licence attachment](https://climate.weather.gc.ca/prods_servs/attachment1_e.html) ·
  [MSC alerts on Datamart](https://eccc-msc.github.io/open-data/msc-data/alerts/readme_alerts-datamart_en) ·
  [MSC climate observations](https://eccc-msc.github.io/open-data/msc-data/climate_obs/readme_climateobs_en)
- [Integrated Canadian Hail Database (Zenodo)](https://zenodo.org/records/8015925) ·
  [Northern Hail Project](https://www.uwo.ca/nhp/about.html) ·
  [Lightning density data](https://open.canada.ca/data/en/dataset/75dfb8cb-9efc-4c15-bcb5-7562f89517ce) ·
  [Canadian Lightning Detection Network](https://www.canada.ca/en/environment-climate-change/services/lightning/canadian-detection-network.html)
- [Peel directory: ECCC certified reports](https://peel.cioc.ca/record/BRA0044?Number=1) ·
  [HailTrace with OneClick Code](https://www.rooferscoffeeshop.com/post/oneclick-code-partners-with-hailtrace-to-report-hail-and-wind-data-for-every-roof) ·
  [Interactive Hail Maps](https://www.interactivehailmaps.com)
- [The Weather Network: hail damage and insurance](https://www.theweathernetwork.com/en/news/weather/severe/hail-damage-heres-how-insurance-can-or-cant-help) ·
  [CBC: Calgary hailstorm claims](https://amp.cbc.ca/news/canada/calgary/hail-storm-calgary-weather-insurance-claims-1.7286567) ·
  [Epic Roofing: Calgary 2024 hailstorm](https://www.epicroofing.ca/news/six-months-later-the-lasting-impact-of-calgarys-historic-hailstorm)
