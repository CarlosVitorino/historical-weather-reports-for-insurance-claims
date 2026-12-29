# Expansion check 6 — US territories, Latin America, South Africa, Gulf (2026-12-24)

Scope: Puerto Rico / US Virgin Islands / Guam, Mexico, Brazil, Argentina, Chile, Colombia, Uruguay,
Caribbean group (Bahamas, Cayman, Barbados…), South Africa, UAE, Saudi Arabia, Qatar.

Method and limits (read first):
- No earlier report in `docs/reports/` covers any of these countries (checked by text search), so nothing is reused here except the method and the French/German keyword baselines in "International demand check.md" (France `relevé météo` = 140/month for scale).
- US territories were tested **directly against the live data sources our code already uses** (GHCNh station list and year files, NCEI Storm Events CSVs, NCEI SWDI hail, NCEI NLDN tiles, IEM warnings and storm reports, US Census geocoder). Those results are measured, not desk research.
- Every other country was researched by web search only. This session's network blocks most foreign government sites (`smn.conagua.gob.mx`, `portal.inmet.gov.br` and `planalto.gov.br` all failed to resolve), so licence pages could not be opened directly. Wherever a licence or a price could not be read on the official page it says **not verified**.
- Keyword volumes come from one OpenSEO/DataForSEO call per market (Google Ads monthly searches). Puerto Rico is not offered as a location in that tool, so PR demand could not be measured that way.

---

## 1. Puerto Rico (plus USVI and Guam)

**Verdict.** Our US pipeline already almost covers Puerto Rico. Station data, Storm Events, radar hail and NWS warnings all exist and are federal public-domain data. Lightning tiles do not cover the island, and address geocoding is weak. This is a cheap add-on, not a new country. Demand is unproven: hurricanes and floods, not hail.

### Need
- Main perils: hurricane wind (Maria 2017, Fiona 2022), flash flood, landslide. Hail is minor. Storm Events 2024 for PR: 746 entries, mostly Flood (207), Flash Flood (189), Debris Flow (78), Thunderstorm Wind (35), Tropical Storm (29) (measured from the NCEI 2024 details file).
- Claim fights are real. After Maria insurers faced about 279,000 claims. A PR government report in Oct 2018 found **30% closed without payment**. In an April 2018 snapshot, 33% of residential property claims had been closed without payment.
  - https://www.insurancejournal.com/news/national/2018/10/25/505580.htm
  - https://www.carriermanagement.com/news/2018/10/25/185769.htm
- Insurance take-up is low. RMS estimated about 60% of exposure was insured. A secondary source says only about 50% of houses had wind cover. Fewer than 0.5% of homes had federal flood (NFIP) policies. The cause is income: average income is about $20k.
  - https://www.businessinsurance.com/Hurricane-Maria-insured-losses-30-billion-dollars-Risk-Management-Solutions/
  - https://www.startribune.com/almost-no-puerto-rican-households-have-flood-insurance/450600983
- Claim rules: PR law sets a minimum windstorm deductible of 1% of the policy limit (at least $500), 26 L.P.R.A. § 2708a. Whether a "hurricane" or a plain "windstorm" deductible applies has been fought in court (the USIC case after Georges). A report showing wind, warnings in force and named-storm status at the address fits that dispute.
  - https://d1tvxue8o4w0fl.cloudfront.net/statute/laws-of-puerto-rico/title-twenty-six-insurance/subtitle-1-insurance-generally/chapter-27-unfair-practices-and-frauds/2708a-prohibited-property-insurance-practices
  - https://propertyinsurancecoveragelaw.com/?p=26908
- The regulator (OCS) tracks storm claims monthly by event code and runs a complaints system (querellas.ocs.pr.gov). No published complaint counts were found for Fiona.
  - https://docs.pr.gov/files/OCS/English/Legal%20Affairs/Circular%20Letters/2022-CC-2022-2002-D.pdf
- Who sells proof today: the same US players (NCEI certified data, private hail/wind report sellers). Whether US competitors cover PR well was **not verified**. Their hail-first products are a poor fit for an island with little hail.
- Search demand: **not measurable**, because the keyword tool has no PR location.

### Data (measured, 2026-12-24)
| Input | PR | USVI | Guam |
|---|---|---|---|
| GHCNh hourly stations | 49 records (12 with ICAO). 2025 files present for TJSJ San Juan, TJBQ Aguadilla, Ponce, TJIG. San Juan 2025: 13,165 rows, 1,414 with gusts, 6,510 with precipitation | 12 records. TIST and TISX 2025 files present | 12 records. PGUM and PGUA 2025 files present |
| NCEI Storm Events | yes, 340 (2022) / 746 (2024) entries | 9 / 27 | 23 / 57 |
| NEXRAD hail (SWDI nx3hail) | yes, radar TJUA. 22–23 detections a month in May 2023 and May 2024 | probably covered by TJUA (not tested) | almost none (2 rows in June 2024) |
| NLDN lightning tiles | **no**. The public tile grid stops at about 70°W at 18°N | no | no |
| NWS warnings (IEM VTEC) | yes, office code **JSJ** (777 events in 2022). Code `SJU` returns nothing | yes (JSJ) | yes, office GUM (311 events in 2023) |
| Local Storm Reports (IEM) | yes, 782 in 2024 (JSJ) | yes (JSJ) | not tested |
| US Census geocoder | covers PR, but match quality is poor. A test address in Old San Juan matched to "1 CALLE E, SAN JUAN, PR 00915" | **no address match** | **no address match**. The coordinate lookup does work |

- Licence: all of this is US federal data (public domain), the same as our live US product. Founder rule 1 ("its own government sources") is met, because the federal government is the territories' own government. The data is not "NOAA's copy of foreign stations".
- Score: **Partial→Full.** Everything except lightning. NOAA GOES-GLM lightning (free, public domain) would cover PR, but it would be a new feed.
- Code facts (read, not changed): `wxreport/sources/ghcnh.py` keeps only station IDs that start with `US`, but PR IDs start with `RQ`, USVI with `VQ` and Guam with `GQ`. So PR stations are currently skipped. `geocode.py` maps state FIPS 72 (PR) but not 78 (VI) or 66 (GU). `usmap.py` draws no inset for PR, VI or GU. Each is a small change.

### Sell
- No legal blocker found. PR is US jurisdiction and has no meteorological-services licensing. Creem already sells to US buyers. Consumer complaints in PR go to DACO and OCS (normal US-style rules).
- Language: PR is officially bilingual, but most homeowners speak Spanish. An English report works for lawyers, public adjusters and contractors. A Spanish report would widen reach. Our report text is fixed and deterministic, so translation is a one-off job.
- Courts: the US District Court for PR works in English. Local courts work in Spanish.

**Proposed class: GREEN for Puerto Rico. YELLOW for USVI and Guam.**
Reason: almost free to switch on with data we already trust. The need (hurricane deductible and denied-wind disputes) is real but unmeasured, and hail, our US money-maker, barely exists there.
What would change it:
- To Gold: a handful of paid PR orders after we switch on the `RQ` stations, or PR traffic in our analytics.
- To Yellow: if the geocoder cannot place PR addresses reliably. Then a map-pin or coordinates input is needed.
- USVI/Guam: no address geocoding (pin input needed), tiny markets, no lightning.

---

## 2. Brazil

**Verdict.** The strongest *new-country* need in this batch. Home policies cover windstorm (vendaval) only above a wind threshold (often >54 km/h), "proven by a meteorological report" (laudo meteorológico), and courts decide cases on such reports. Data is good technically (INMET hourly gusts), but the licence is unverified and there is a regulated-profession question. Portuguese, BRL.

### Need
- Perils: windstorm/vendaval, hail (South and Southeast), floods (Rio Grande do Sul, May 2024: by Dec 2024 about R$6 bn paid on 57,638 claims, 29,831 of them residential, per CNseg).
  - https://jornaldebrasilia.com.br/noticias/brasil/indenizacoes-pagas-a-afetados-por-enchentes-no-rs-somam-r-6-bilhoes-diz-cnseg/
  - https://agenciabrasil.ebc.com.br/geral/noticia/2024-05/tragedia-no-rs-ja-soma-rs-167-bilhao-em-indenizacoes-de-seguros
- **Measurable threshold plus burden of proof.** Insurers (e.g. Mapfre) define vendaval as wind above 54 km/h, proven by a meteorological report, with wide press coverage accepted as a fallback. A TJSP ruling upheld a denial because the laudo showed winds under 54 km/h. It held that the burden of proof is on the insured. A TJPR ruling went the other way, again because of a laudo. A reported case turned on an INMET station 40 km from the house, which is exactly our "distance and bearing" point.
  - https://www.tupi.fm/?p=2501100
  - https://legismap.com.br/conteudos/artigos-e-noticias/professor-da-conhecer-seguros-explica-decisao-do-tjsp-que-negou-indenizacao-por-danos-atribuidos-a-vendaval
  - https://www.legjur.com/jurisprudencia/eme/558.4586.4889.6213
- Vendaval and hail are usually an add-on to basic home cover (basic cover is fire, lightning, explosion).
  - https://www.correiobraziliense.com.br/aqui/?p=37818
- No national cat pool for homes.
- Who sells proof: private meteorology firms issue CREA-signed laudos (example: a MetSul laudo for a 2022 storm in Canoas-RS, hosted by the city). Prices were **not found online**, which suggests quote-based expert work. INMET partners with insurers (parametric products, CNseg warnings). No INMET certificate for consumers was found.
  - https://www.canoas.rs.gov.br/laudosdefesacivil/laudo-meteriologico-metsul-15-08
  - https://portal.inmet.gov.br/noticias/inmet-firma-acordo-de-cooperação-técnica-com-sombrero-seguros
- Search demand (DataForSEO, Brazil, pt): `laudo meteorológico` **110/month** (CPC R$0.95), `dados históricos inmet` 20. That is the same order as France's `relevé météo` (140). It is the best non-US signal in this batch.

### Data
- INMET runs about 600 automatic stations with hourly data including **gust (rajada máxima, m/s)** and precipitation. The portal's interactive query only serves the last 90 days. Yearly bulk files of automatic-station hourly data are widely used (R package `rinmet`, a UFRGS mirror on Zenodo with hourly gusts). I could not open INMET's own download page from this session.
  - https://portal.inmet.gov.br/servicos/esta%C3%A7%C3%B5es-autom%C3%A1ticas
  - https://github.com/filipemsc/rinmet
  - https://zenodo.org/records/17544339
- Licence: **not verified**. No INMET licence statement was found. Brazil has a federal open-data policy, but INMET's terms for commercial reuse must be read on the source.
- Events: there is no Storm Events equivalent. Civil Defence disaster records (S2iD) exist; open status was not verified. Hail: no open national radar hail product found. Lightning: the national networks (INPE/ELAT, private BrasilDAT) are not open (not verified). Warnings: INMET "Alert-AS" warnings exist; whether an archive exists was not verified.
- Score: **Partial** (station obs with gusts is good; events, hail and lightning are gaps).

### Sell
- **Legal flag: meteorologist is a regulated profession** (Lei 6.835/1980, registration with CREA/CONFEA). The published laudos are signed by CREA-registered meteorologists. I could not read Art. 7 in full, so I could not check whether issuing "laudos/pareceres" is reserved to them. If it is, our report must be framed as a "data extract", not a "laudo", or be co-signed. **Needs a Brazilian lawyer's check before launch.**
  - https://www2.camara.leg.br/legin/fed/lei/1980-1987/lei-6835-14-outubro-1980-366113-publicacaooriginal-1-pl.html
- Consumer law (CDC) applies. Portuguese is mandatory. Brazilians expect Pix and BRL. Whether creem.io supports Brazilian buyers and Pix was **not verified**.

**Proposed class: YELLOW (best new country of this batch).**
Constraints to clear: (1) the INMET licence for commercial reuse, (2) the meteorologist-profession rule, (3) payments in BRL/Pix.
- To Green: if both legal points come back clean. The need is the clearest outside the US and France.
- To Red: if laudos are a reserved act.

---

## 3. Mexico

**Verdict.** Big hail and rain losses (CDMX), but no sign that policyholders must prove weather: adjusters attend on site. Zero measurable search demand. The SMN automatic-station archive is not openly downloadable as far as could be seen.

- **Need:** AMIS reports insured hydro-meteorological payouts of MXN 11.3 bn in 2025 (+70% on 2024), about 39% of it motor. Hail is not broken out. No SMN certificate product for insurance claims was found.
  - https://www.cronista.com/mexico/finanzas-economia/el-clima-extremo-le-pasa-factura-a-los-seguros-los-pagos-subieron-70-en-2025
  - https://www.eluniversal.com.mx/cartera/llegan-primeras-reclamaciones-a-aseguradoras-por-afectaciones-de-fuertes-lluvias-en-cdmx-reportan-costo-medio-de-70-mil-pesos-en-autos/
  - Keywords (Mexico, es): `reporte de granizo`, `constancia meteorológica`, `informe meteorológico seguro`, `historial del clima por fecha` etc. are **all below the floor (no volume)**.
- **Data:** SMN EMAs record 10-minute averages, sent by satellite (CONAGUA presentation). The historical download and gust fields were **not verified**, and `smn.conagua.gob.mx` was unreachable from this session. The national open licence "Libre Uso MX" allows commercial use, but it was **not verified** that SMN data is published under it. Some CONAGUA hourly wind sets on mirrors date from 2019. There is no public storm-event database, hail product or lightning product.
  - https://www.gob.mx/cms/uploads/attachment/file/449572/12.__EstacionesMeteorol_gicas_RH.pdf
  - https://wiki.openstreetmap.org/wiki/ES:LIBRE_USO_MX
  - Score: **Weak.**
- **Sell:** no weather-service licensing law found (not verified). Spanish.

**Proposed class: RED.** No proven need and weak data. Would change if SMN publishes a full EMA archive under Libre Uso MX and policies are found that require weather proof.

---

## 4. Argentina

**Verdict.** The official SMN *charges* for weather-on-a-day certificates, which is a plus for need. But it treats its data as a priced product, and no licence is stated on its open data, which is the blocker.

- **Need:** hail on cars in Córdoba, Mendoza and Tucumán is a known claim driver. Home policies list "huracán, vendaval, ciclón o tornado" (wind thresholds not found).
  - https://bancopatagonia.com.ar/personas/seguros/docs/swiss-medical/Poliza_Seguro_Hogar_Madera_SM.pdf
  - https://www.lagaceta.com.ar/nota/976822/economia/ultimas-granizadas-obligan-revisar-seguros.html
- **Paid official incumbent:** the SMN tariff lists "estado del tiempo de un día y un lugar" at 1.0 UVB, a day-weather analysis at 1.5 UVB and "fenómeno excepcional" at 4.0 UVB. A Boletín Oficial notice (13 Feb 2026) sets the UVB at ARS 35,000 and requires anyone wanting "elaborated" meteorological information to pay.
  - https://www.boletinoficial.gob.ar/pdf/aviso/primera/301692/20260213
  - https://servicios.infoleg.gob.ar/infolegInternet/anexos/410000-414999/414659/disp80.pdf
- **Data:** datos.gob.ar has SMN "datos meteorológicos horarios" (temperature, pressure, wind, humidity). Precipitation and gusts were not confirmed. The datasets show "No se especificó la licencia" (no licence). The SMN data policy (Disposición 25) governs external access. One older SMN item is CC BY-NC (non-commercial).
  - https://www.datos.gob.ar/dataset?organization=smn
  - https://www.datos.gob.ar/dataset/smn-estado-tiempo-presente
  - https://argentina.gob.ar/normativa/361173_disp25_pdf/archivo
  - Score: **Weak** (no stated licence, SMN sells the same product).
- **Sell:** reselling SMN-derived certificates would compete with a priced state service whose data has no stated licence. That is a legal and licence risk. Payments in ARS are hard (capital controls history; not checked).

**Proposed class: RED (for now).** Would change if SMN states an open commercial licence for hourly data, gusts and precipitation included.

---

## 5. Chile

**Verdict.** Good technical access (DMC API with 15-minute data). But the DMC sells climate reports and official documents as commercial services, and the licence is unknown. The need is modest (windstorms, heavy rain).

- **Need:** not quantified. Earthquakes dominate the cat market; wind and rain storms (e.g. Aug 2024 central Chile) also cause home claims. No evidence was found that policyholders must prove weather.
- **Incumbent:** DMC "servicios comerciales": standardized climate reports, official documents, priced on DGAC tariffs, paid by bank transfer, turnaround depends on the request. Slow and paid is a plus for us.
  - https://chileatiende.gob.cl/fichas/4472-servicios-comerciales-de-la-direccion-meteorologica-de-chile
- **Data:** climatologia.meteochile.gob.cl JSON services (email plus token): recent minute data network-wide, and per station by year/month at 15-minute steps. Terms of use and licence were **not found**.
  - https://climatologia.meteochile.gob.cl/application/documentacion/getDocumento/1
  - https://climatologia.meteochile.gob.cl/application/documentacion/getDocumento/2
  - No hail, lightning or event database found. Score: **Partial (obs) / licence unknown.**
- **Sell:** Spanish. No licensing law found (not verified).

**Proposed class: YELLOW (low priority).** Constraints: the API terms (commercial reuse) and unproven demand. Would change to Green if the terms allow resale and a wind-threshold policy wording is found.

---

## 6. Colombia

- **Need:** low evidence. Hail in Bogotá and wind events make news, but no claim-proof requirement was found. IDEAM issues hydrometeorological certifications to public and private users (procedure GDI-P001, July 2025); price not found.
  - https://ideam.gov.co/file-download/download/public/12678
- **Data:** IDEAM data on datos.gov.co and in DHIME (free download). Parameters vary by station. The licence was **not verified** (datos.gov.co datasets carry per-dataset licences).
  - https://ideam.gov.co/sites/default/files/transparencia/planeacion/manual_consumo_de_datos.pdf
  - Score: **Partial/Weak.**
- **Class: RED.** No need signal. Revisit only if the IDEAM datasets carry CC BY and a demand signal appears.

## 7. Uruguay

- Small market (3.4 m people). INUMET's public viewer shows only the last **72 hours**. By law (Ley 19.158) INUMET keeps a national data bank, but no open historical download or licence was found.
  - https://inumet.gub.uy/sites/default/files/inline-files/Folleto%20INUMET.pdf
  - https://www.impo.com.uy/bases/leyes/19158-2013
- **Class: RED.** Tiny market, no open archive.

## 8. Caribbean group (Bahamas, Cayman, Barbados, etc.)

- The perils are real (hurricanes), but the markets are tiny, and met offices publish little. CIMH (Barbados) holds hourly synoptic records since about 1970 and usually charges for archived data. Bahamas data was judged not open, not free and not machine-readable (2015 Open Data Index). Cayman: nothing found. Government cat cover runs through the CCRIF parametric pool, which does not help homeowners.
  - https://cimh.edu.bb/?p=archive
  - https://2015.index.okfn.org/place/bahamas/weather/
- The founder's rule forbids using NOAA's copy of their airport METARs.
- **Class: RED.**

---

## 9. South Africa

**Verdict.** Real hail need (Gauteng), but the data is sold, and resale of bought data is forbidden. The law makes the weather service the only voice for severe-weather warnings. Forget for now.

- **Need:** Gauteng hail is a major motor and home peril. Santam paid more than R1 bn in hail- and weather-related personal claims in one year (year not stated). Single storms produce thousands of claims.
  - https://www.citizen.co.za/business/gauteng-residents-flood-insurers-with-claims-after-hailstorm
  - https://citizen.co.za/news/south-africa/r1bn-claim-storm-hits-sa-insurers
- **Data:** SAWS keeps a climate databank (hourly for selected stations back to 1950), sold on request. **Purchased data is for the buyer's own use and may not be resold.** No open licence was found. Score: **None (for our model).**
  - https://www.gov.za/documents/south-african-weather-service-act
- **Legal:** SAWS Act 8 of 2001 s.4(3) makes SAWS the sole issuer of severe-weather warnings. The 2013 amendment (Act 48 of 2013) was meant to make issuing warnings without SAWS's written permission an offence (enacted text not verified). Our /warnings page, which republishes official warnings, would need permission there.
  - https://pmg.org.za/committee-meeting/13875/
- **Class: RED.** No open data; resale ban; warnings restriction.

## 10. UAE, Saudi Arabia, Qatar (grouped)

- **Need:** rare, one-off events. The UAE floods of April 2024 caused an estimated USD 1.8–2.3 bn of insured property loss (Gallagher Re) and 30k–50k damaged vehicles (Guy Carpenter). Most claims were paid within 3 months, so there was no sign of evidence disputes. Home insurance take-up among residents is low (not quantified).
  - https://www.insuranceinsider.com/article/2ddofo0mnyzn6n86bthc0/brokers-section/insured-property-losses-from-uae-floods-at-1-8bn-2-3bn-gallagher-re
  - https://www.insurancebusinessmag.com/us/news/reinsurance/middle-east-flooding-losses-may-reach-850-million--guy-carpenter-487226.aspx
  - https://www.khaleejtimes.com/business/uae-rains-majority-of-insurance-firms-have-paid-out-claims-of-record-april-2024-rainfall
- **Data:** UAE NCM (more than 100 stations, 9 radars) gives climate data to registered users, partly for a fee. The public site shows only recent days. Saudi NCM offers its archive to researchers and publishes real-time obs to WMO WIS2; no open commercial archive was found. Qatar: nothing found. Score: **Weak/None.**
  - https://2015.index.okfn.org/place/united-arab-emirates/weather/
  - https://ds.data.jma.go.jp/tcc/RaiiInfoshare/member/uae.html
  - https://saudigazette.com.sa/article/641960
- **Sell:** Arabic, and media and publishing rules apply to weather content (not checked).
- **Class: RED** (all three). Event frequency is too low and the data is closed.

---

## Summary table

| Country | Need | Data | Sell | Proposed class | One-line reason |
|---|---|---|---|---|---|
| Puerto Rico | Med | Partial→Full (all but lightning; federal public domain) | OK | **Green** | Near-free extension of our US pipeline (stations skipped only by an `US`-prefix filter); hurricane/wind disputes real but demand unmeasured, little hail |
| US Virgin Islands / Guam | Low | Partial (stations, events, warnings; no hail/lightning) | OK | **Yellow** | Same data, but Census geocoder can't match addresses (pin input needed) and markets are tiny |
| Brazil | High | Partial (INMET hourly gusts; licence not verified; no events/hail/lightning) | Constraints | **Yellow** (top new country) | Policies require a laudo proving wind >54 km/h; `laudo meteorológico` 110/mo; check INMET licence + meteorologist-profession law + BRL/Pix |
| Chile | Low–Med | Partial (DMC API 15-min; terms unknown) | Constraints | **Yellow** (low priority) | DMC sells official reports (a plus) but API reuse terms unknown and demand unproven |
| Mexico | Low | Weak | OK (not verified) | **Red** | Zero search demand, adjusters attend on site, SMN station archive not openly downloadable |
| Argentina | Med | Weak | Constraints | **Red** | SMN sells day-weather certificates itself; hourly open data has no stated licence |
| Colombia | Low | Partial/Weak | OK (not verified) | **Red** | No demand signal; IDEAM licence unverified |
| Uruguay | Low | Weak (72-h public data) | OK | **Red** | Tiny market, no open archive |
| Caribbean (Bahamas, Cayman, Barbados…) | Low | None | OK | **Red** | Tiny markets, data charged or closed; NOAA copy not allowed |
| South Africa | High | None | Blocked | **Red** | SAWS sells data and forbids resale; SAWS Act restricts warnings |
| UAE | Low | Weak/None | Constraints | **Red** | Rare events, claims paid without disputes, data fee/registration |
| Saudi Arabia | Low | Weak/None | Constraints | **Red** | No open archive found; low home-insurance demand |
| Qatar | Low | None found | Not checked | **Red** | Nothing open found; tiny market |

No country in this batch reaches Gold.
