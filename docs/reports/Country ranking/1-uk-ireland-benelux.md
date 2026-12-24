# Expansion check: United Kingdom, Ireland, Netherlands, Belgium, Luxembourg

Desk research, 2026-12-24. Web search only (standard mode). Most official pages could not be
opened directly: WebFetch was blocked in this session for datahub.metoffice.gov.uk and
catalogue.ceda.ac.uk, so these facts rest on search-result summaries of official pages. Anything
marked "not verified" needs a direct check before launch.

Earlier work reused: `docs/reports/Other markets - social demand hunt.md` (UK: WeatherNet and
Met Office reports are manual, no public price, no instant consumer product; NL: roofers fetch KNMI
data, windkracht 7+). Nothing in the earlier reports covered Ireland, Belgium or Luxembourg.

A point that applies to all four EU countries (IE, NL, BE, LU). The EU High-Value Datasets
regulation (Implementing Regulation (EU) 2023/138) has applied since 2024. Meteorological data is
one of its six categories. It requires the data free of charge, machine-readable, under CC BY 4.0
or a less restrictive licence. That is a strong legal basis for commercial reuse. The exact annex
scope (station granularity, radar, warnings) is not verified.
https://eur-lex.europa.eu/eli/reg_impl/2023/138/oj ·
https://data.europa.eu/en/news-events/news/high-value-datasets-what-has-changed-and-what-will-come-next

The UK is outside the EU, so this rule does not apply there.

---

## United Kingdom

**Verdict.** The need is the clearest of the five: a gust threshold, ombudsman cases that turn on
weather evidence, and no instant consumer product. Data is the problem. The open archive
(MIDAS Open, OGL) arrives about once a year, and the free live feed keeps only 48 hours. Yellow
until we prove we can cover recent loss dates from official open data.

### Need
- Perils: windstorm first, then flood, escape of water, and freeze. The ABI says insurers paid a
  record £585m for weather damage to homes in 2024, up 28% on 2023. All property claims, home and
  commercial, came to £5.7bn. There were 12 named storms in 2023/24.
  https://www.claimsjournal.com/news/national/2025/02/11/328916.htm ·
  https://insuranceage.co.uk/insight/7956056/weather-related-domestic-damage-cost-insurers-ps585m-in-2024-says-abi
- Measurable threshold: many insurers use the ABI storm definition, gusts of at least 48 knots
  (55 mph). Some also use a rainfall criterion of 25 mm per hour. The burden is on the
  policyholder to show storm conditions.
  https://www.ageas.co.uk/help/policy/home-insurance/claims/storm-damage/what-counts-as-storm-damage/ ·
  https://moneyweek.com/personal-finance/insurance/how-storm-damage-definition-affects-home-insurance-claim
- Ombudsman: the Financial Ombudsman Service applies a three-question test. The first question is
  whether storm conditions occurred on or around the date. It weighs weather-station readings and
  how far the station is from the property: a station within 2 miles counted as accurate, while
  one 14 miles away was "not fully representative". Some complainants brought their own weather
  reports. This fits our distance-and-bearing format exactly.
  https://www.financial-ombudsman.org.uk/decision/DRN-4123830.pdf ·
  https://www.financial-ombudsman.org.uk/decisions-case-studies/case-studies/insurer-refuses-storm-damage-claim-our-investigation-shows-wind-was-indeed-the-cause
- No state natural-catastrophe pool for windstorm. Flood Re is a flood reinsurance scheme and
  does not remove the need for individual proof (from general knowledge, not checked in this
  session).
- Who sells proof today:
  - Insurers use WeatherNet, a postcode-level tool, internally (Ageas and RIAS say so publicly).
    The consumer cannot see it.
  - WeatherNet sells legal reports with no public price. It says the Met Office no longer offers
    this service and calls itself an authorised supplier of Met Office data (its own claim, not
    verified).
  - The Met Office prices custom requests individually. A forum post mentions a £150 minimum,
    which is anecdotal and possibly old.
  - No instant self-serve PDF product was found. Forum users are told to "pop your postcode in".
  https://www.ageas.co.uk/need-help/weather-hub/weathernet/ ·
  https://www.metoffice.gov.uk/policies/foi/publication/pricing-schedule ·
  https://forums.moneysavingexpert.com/discussion/6494350/insurance-claim-for-storm-damage
- Market: the UK is Europe's largest home-insurance market. The average combined policy cost
  £395 in 2024.

### Data — score: Weak to Partial
- **MIDAS Open** (Met Office data via CEDA) is under the Open Government Licence v3. The OGL
  allows commercial reuse with attribution. You need a free CEDA account.
  - The hourly weather dataset holds about 92% of full MIDAS, excluding METAR.
  - Gusts (max gust speed, direction and time) sit in the separate "mean wind" dataset.
  - Releases come about once a year. v202507 was published in July 2025 and covered data up to
    the end of 2024. A v202607 release is mentioned, with data to 2025. Update frequency is
    listed as "Not Planned".
  - **So a loss from last month is not in the open archive.**
  https://csw.ceda.ac.uk/geonetwork/srv/api/records/c50776e4903942cdb329589da70b83fe ·
  https://csw.ceda.ac.uk/geonetwork/srv/api/records/91cb9985a6c2453d99084bde4ff5f314
- The **full MIDAS** dataset is updated monthly but is restricted: you apply for access, and the
  licence is not open.
- **Met Office Weather DataHub, Land Observations**: free, 360 calls a day, about 150 sites, 9
  hourly parameters, and only the past 48 hours. We could archive it ourselves from now on. Whether
  its T&Cs allow redistribution in a paid report is **not verified** (contact:
  licensing@metoffice.gov.uk). https://datahub.metoffice.gov.uk/pricing/observations
- Radar (NIMROD on CEDA) is restricted, with a request-access licence. Lightning (ATDnet) has no
  open feed. There is no official storm or event database and no official hail data. Named-storm
  pages exist on the Met Office site. No open warnings archive was found (not verified).
- HadISD is under the OGL but is built from NOAA ISD. That breaks the founder's rule (NOAA's copy
  of foreign stations), so do not use it.

### Sell
- No UK law licenses who may provide weather information (none found; not verified with a lawyer).
- English, GBP, creem.io handles VAT. FOS decisions show the ombudsman accepts weather evidence
  from non-insurer sources.
- Legal flag: Met Office DataHub T&Cs. If they forbid redistribution, recent data is blocked.

### Proposed class: **Yellow**
- Would move to Green: written confirmation from the Met Office that DataHub Land Observations
  can be reused commercially, plus a plan to archive it daily. Or a Met Office open product with
  monthly or faster updates.
- Would move to Red: if neither route gives open recent gust data.

---

## Ireland

**Verdict.** Small English-speaking market with a real recent shock: Storm Éowyn brought 33,768
claims. Open data under CC BY 4.0, but the network is thin (about 25 synoptic stations), validated
hourly files arrive monthly, and there is no open radar, hail or lightning data. The only
competitor is a slow official report billed by meteorologist hours. Yellow.

### Need
- Perils: windstorm dominates, then flooding. Storm Éowyn (January 2025) was the costliest event
  in Irish insurance history: 33,768 claims and €301m. Homes accounted for 22,530 claims and
  €129.4m. Storm Chandra (2026) cost about €26m.
  https://www.irishtimes.com/business/2025/08/15/storm-eowyn-was-most-expensive-event-in-history-for-irish-insurers-final-bill-shows ·
  https://www.irishtimes.com/business/2026/03/10/storm-chandra-and-aftermath-caused-estimated-26m-of-insured-damage
- No published Irish storm threshold was found, and no complaint practice at the Financial
  Services and Pensions Ombudsman (FSPO) was found (not verified). Irish insurers probably follow
  UK-style gust definitions (not verified).
- No state natural-catastrophe pool found.
- Who sells proof today: Met Éireann's "Weather Report for legal purposes", an expert opinion.
  - Fee: meteorologist hours, a minimum of 1 hour plus half an hour per extra day.
  - Turnaround: 2 to 4 working weeks, or 3 working days with a 50% surcharge.
  - Exact hourly rate not found.
  - No reliance for third parties who are not the client.
  - This is slow and expensive, which is a plus for us. No private instant product was found.
  https://cli.fusio.net/cli/legal/TermsConditions.html (hosted off met.ie; official page is
  met.ie/about-us/legal-reports-information, not opened)

### Data — score: Partial
- Licence: CC BY 4.0, with Met Éireann attribution (five required statements). Commercial reuse
  is allowed. The listings also say Met Éireann "retains IPR"; confirm with them.
  https://data.gov.ie/dataset/dublin-airport-hourly-data
- Hourly station files exist per station on data.gov.ie and met.ie, covering about 30 years, and
  are "updated monthly". There are about 25 synoptic stations, plus climate stations that are
  mostly daily.
  - Hourly fields include rain and mean wind. Gust is not clearly in the hourly files; the daily
    files carry the highest gust (not verified).
  https://data.gov.ie/ga/dataset/cork-airport-hourly-data
- A near-real-time XML feed (latest synoptic observations, including gusts) can be archived
  forward to cover the monthly lag. It is raw and not quality-controlled.
  https://data.gov.ie/dataset/latest__observations
- Warnings archive: yes, CC BY 4.0, from April 2012 to 2025 (national, yellow, orange and red).
  https://data.gov.ie/dataset/archived-weather-warnings
- Radar archive, hail, lightning: no open product found. No storm or event database.

### Sell
- No licensing law for weather services found (not verified). English, EUR, creem.io.
- Small market: roughly 2 million households (general knowledge, not verified here).

### Proposed class: **Yellow**
- Constraints to resolve: (1) gusts at hourly resolution and the monthly lag, which needs our own
  archive of the live feed; (2) whether claimants actually buy proof, since no FSPO or
  forum evidence was found yet.
- Would move to Green: hourly gusts confirmed in open files, plus signs of disputed Éowyn-type
  claims.

---

## Netherlands

**Verdict.** The best data of the five: CC BY 4.0, hourly gusts since 1951, and a radar hail
archive since 2012. There is a clear threshold (windkracht 7), and the consumer carries the burden
at the Kifid (the Dutch financial complaints body). But insurers check KNMI themselves, KNMI raw
data is free to look up, and no paid consumer product exists. Willingness to pay is unproven.
Green.

### Need
- Perils: storm, plus hail and cloudburst. Rain and hail damage to cars and buildings runs at
  about €360m a year. In 2021 KNMI and the Dutch insurers' association (Verbond van
  Verzekeraars) agreed to share extreme-weather damage data.
  https://nltimes.nl/2021/02/24/meteorologists-insurers-team-prevent-extreme-weather-damage
- Threshold: insurers treat damage as storm damage from **windkracht 7** (Beaufort 7), "measured
  at an official station". Below that the insurer may refuse. The storm deductible is often
  €200–250. Some hail policies use hail > 5 mm and storm > Beaufort 8.
  https://radar.avrotros.nl/hulp-tips/hulpartikelen/item/schade-door-storm-hoe-ben-je-verzekerd/ ·
  https://www.consumentenbond.nl/woonverzekering/stormschade
- Burden of proof: in Kifid rulings the consumer must show storm damage. In 2024-0809 (a fence)
  the claim was refused because storm was not established. In 2024-0499 the Kifid said KNMI does
  not record every local gust, and the consumer still lost. Both cases are typical buyers for an
  address report with nearby stations and radar.
  https://www.kifid.nl/media/sizcpxke/uitspraak-2024-0809-bindend.pdf ·
  https://www.kifid.nl/media/eetlksc1/uitspraak-2024-0499-bindend.pdf
- Who sells proof today:
  - Consumer guides say the insurer checks KNMI itself, so you need not fetch it.
  - KNMI hourly data is free on the web (raw tables, no address report).
  - A parliamentary letter says private weather bureaus serve the insurance market.
  - No KNMI paid "weerverklaring" was found (not verified) and no instant consumer PDF was found.
  - The earlier hunt found roofers fetching KNMI data, so the contractor may be the buyer.
  https://zoek.officielebekendmakingen.nl/stcrt-2026-12631.odt
- No state pool for storm or hail. Flood from rivers is generally excluded or limited (not
  verified here).

### Data — score: Full (lightning not verified)
- Licence: CC BY 4.0 on the KNMI Data Platform and data.overheid.nl, with an Open Data API, an
  EDR API and a notification service.
  https://data.overheid.nl/en/dataset/69151-hourly--validated-and-automated-in-situ-ground-based-meteorological-observations-in-the-nether
- Hourly validated observations since 1951, including FH (mean wind) and **FX (max gust in the
  hour)**, plus precipitation. 10-minute near-real-time data is also available.
  - Station count: about 50 automatic stations (general knowledge; an exact count was not found).
  - Validated values can be revised later.
- Hail: radar 5-minute **probability of hail** archive from 2012-07-28 to now, plus a 24-hour
  summary, both CC BY 4.0.
  https://dataplatform.knmi.nl/dataset/radar-tar-hail-warning-5min-1-0
- Radar rainfall: a 5-minute reflectivity composite since 2008, plus a gauge-corrected
  precipitation archive.
- Lightning: no KNMI ground-network open dataset found. Only a satellite lightning product
  (GLI/GOES, CC BY 4.0), which does not cover Europe usefully (not verified). This is the main gap.
- Warnings archive: not checked. MeteoAlarm is already used on our /warnings page.
- No official storm or event database.

### Sell
- No licensing law found. Private bureaus operate openly in the insurance market, per the
  parliamentary letter. Dutch language needed. EUR, creem.io.

### Proposed class: **Green**
- Would move to Gold: evidence that consumers or roofers pay for proof (ads test on
  "stormschade windkracht 7 bewijs"), and an open lightning source.
- Would move to Yellow: if the free KNMI lookup plus insurer self-checks leave no paid demand.

---

## Belgium

**Verdict.** The strongest need signal in this group. Belgian law defines storm as a peak gust of
at least 100 km/h **at the nearest RMI station**, and the RMI (Belgium's met office) sells a wind
attestation for €62 + VAT by email. Open RMI station data (CC BY 4.0) has gusts, but only about
40 stations, and radar, hail and lightning are not open. Green, and close to Gold.

### Need
- Perils: storm, hail, flood. March 2019 storms caused more than €200m in insured damage (Assuralia,
  the Belgian insurers' association, via VRT). The 2021 floods were extreme.
  https://www.vrt.be/vrtnws/nl/2019/05/22/meer-dan-200-miljoen-euro-schade-door-stormen-in-maar/
- **Legal threshold:** Royal Decree of 24 December 1992, art. 15 (simple-risk fire insurance).
  Storm means a peak wind of at least 100 km/h at the nearest weather station, or similar damage
  to other buildings within 10 km. Many insurers already pay from 80 km/h (Assuralia).
  - This is a station-pinned rule by law, the exact shape of our report.
  https://www.droitsquotidiens.be/fr/actualites/attention-vents-violents-que-faire-en-cas-de-degats ·
  https://www.rtbf.be/article/assurances-indemnisations-que-faire-si-vous-constatez-des-degats-chez-vous-apres-la-tempete-ciara-10429149
- Insurers ask for proof. Some ask for the measured values at the nearest national station "via
  a certificate". KBC says it checks RMI data itself.
  - A Test-Aankoop (Belgian consumer group) complaint shows an Ethias customer was asked to send
    the data behind their claim, then waited weeks.
  https://www.test-aankoop.be/klagen/publieke-klachten/klacht-si1295027624/CPTBE02020085-60
- Who sells proof today: the **RMI wind-speed attestation**, €62 excl. VAT. You order it by email
  (clim_info@meteo.be) or post. Turnaround is not stated. The RMI also sells wind-map
  subscriptions at €330 a year. No private instant product was found.
  https://www.meteo.be/fr/services/produits-et-services/new-page
- Natural-catastrophe cover (flood, runoff, earthquake, landslide) is compulsorily included in
  fire policies (general knowledge, not verified here). Storm and hail are covered by the fire
  policy itself, so there is no state declaration step for storm.
  - The Flemish disaster fund only steps in for gusts of at least 135 km/h, on RMI advice.

### Data — score: Partial
- Licence: CC BY 4.0 on opendata.meteo.be, no key needed.
  - Caution: the RMI's general conditions for its paid data forbid redistribution and
    "value-added services". Those apply to non-open products. Keep strictly to the
    CC BY 4.0 datasets.
  https://www.meteo.be/nl/switch-language/555?nis=21004
- **AWS network**: 10-minute, hourly and daily data since 1995, including **wind gusts** and
  precipitation. It has about 14–17 stations.
  https://wetterdienst.readthedocs.io/en/latest/data/provider/rmi/index.html ·
  https://data-portal.climatecentre.be/dataset/observations-quotidiennes-des-stations-meteorologiques-automatiques-aws
- **SYNOP**: 29 stations, including Skeyes (Belgian air-traffic control) and Belgian defence
  (MeteoWing) sites. BUFR and WMS, CC BY 4.0.
  https://inspire-geoportal.ec.europa.eu/srv/api/records/RMI_DATASET_SYNOP
- Radar: the RMI runs Wideumont and Jabbeke radars and has a hail POH archive since 2003, but no
  open archive was found. Lightning: the RMI's BELLS network has 10 sensors, and its data is not
  open (not verified).
- About 40 stations for a country of 30,500 km². Address-to-station distances will often be
  10–25 km.
- No official event database. Warnings archive not checked.

### Sell
- No licensing law for weather services found (not verified). French and Dutch needed; French
  text can be reused from the France product. EUR, creem.io.
- Legal check: whether a private report built on RMI data counts as "the nearest station"
  evidence under the Royal Decree. It should, if we cite the RMI station and value, but insurers
  may still insist on the RMI's own attestation.

### Proposed class: **Green**
- Would move to Gold: one or two insurers or brokers confirming they accept a private report that
  cites the RMI station value, and the RMI's 10-minute or hourly gust data confirmed live (not
  only historical).
- Would move to Yellow: if the open AWS and SYNOP feeds turn out to lag by months.

---

## Luxembourg

**Verdict.** Tiny market (about 270,000 households, not verified). The met service, MeteoLux,
publishes mainly the Findel airport station. Another 18 hourly stations come from the water
agency (AGE). Insurers likely follow French or Belgian-style 100 km/h wording (not verified).
Red for now. Fold it into Belgium later if Belgium works.

### Need
- No Luxembourg-specific storm threshold, ombudsman practice or certificate price was found.
  Home insurance is not compulsory. Flood cover has been an option since 2017.
  https://paperjam.lu/article/lassurance-climatique-une-preoccupation-croissante

### Data — score: Weak
- MeteoLux on data.public.lu (CC0): Findel airport only, with daily data since 1947, monthly
  reviews, warnings and forecasts. No open hourly gust series found.
  https://data.public.lu/en/datasets/monthly-weather-reviews-based-on-hourly-data-luxembourg-findel-airport-wmo-id-06590-wigos-id-0-20000-0-06590
- The water agency (AGE) publishes hourly data from 18 stations under CC0. Gusts are not
  confirmed. It is a government source but not the met service.
- No radar, hail or lightning data found.

### Sell
- No blocker found. French and German. EUR.

### Proposed class: **Red**
- Would change: Belgium launched and working, AGE stations confirmed to carry gusts, and then
  adding Luxembourg as a cheap extension.

---

## Summary

| Country | Need | Data | Sell | Proposed class | One-line reason |
|---|---|---|---|---|---|
| United Kingdom | High | Weak–Partial | Constraints | **Yellow** | Biggest, clearest demand (55 mph rule, FOS weighs station distance, no instant product), but open MIDAS lags about a year and DataHub reuse terms are unverified |
| Ireland | Med | Partial | OK | **Yellow** | Open CC BY data and a slow paid Met Éireann report, but about 25 stations, a monthly lag, gusts unclear hourly, and a small market |
| Netherlands | Med | Full (no lightning) | OK | **Green** | Best open data (hourly gusts since 1951, radar hail since 2012); windkracht 7 rule; buyer willingness unproven because KNMI data is free and insurers check it |
| Belgium | High | Partial | OK | **Green** (near Gold) | Law sets 100 km/h at the nearest RMI station; the RMI sells a €62 attestation by email; open CC BY gust data but only about 40 stations and no open radar or lightning |
| Luxembourg | Low | Weak | OK | **Red** | Tiny market; the met service publishes mainly one airport station |

**Suggested order:** Belgium first, since French copy can be reused and the legal threshold fits
the report. Then the Netherlands. Revisit the UK once the Met Office licence question is answered.
