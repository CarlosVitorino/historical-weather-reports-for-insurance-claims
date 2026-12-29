# Expansion check 5 — Asia-Pacific and Israel

Date: 2026-12-24. Scope: Australia, New Zealand, Japan, South Korea, Taiwan, Singapore, Hong Kong, Israel, plus short notes on China and India.

## How this was done, and its limits

- Built on earlier desk research in `docs/reports/`:
  - "International demand check.md": Australia is the second-best non-US market on search volume ("historical weather data" 210/month, KD 12; "hail report by address" 10/month, 7–14× smaller than in the US).
  - "Other markets - social demand hunt.md": in AU, NZ and JP, weather proof is sold mainly through government channels, with manual ordering. It checked Japan only for certificate wording.
- Web search only. Page fetches were refused because this session's network settings do not allow bom.gov.au, reg.bom.gov.au, niwa.co.nz and business.weatherzone.com.au. So every fact below comes from search-result extracts of official pages, not from reading the pages in full. Anything marked "not verified" needs a direct read before we act on it.
- The founder's rules apply throughout: the country's own government data, a licence that allows commercial use, no paid feeds, no forecasts, and stop on legal issues.

---

## Australia

**Verdict:** Need is strong (hail is the top insured peril and the ombudsman weighs station distance), and some search demand exists. The blocker is the data licence. BoM's default terms forbid commercial use unless a dataset says CC BY, and hourly history is mostly behind fees. **Yellow.**

### Need
- Insured losses from extreme weather were about A$3.5 bn from 264,000 claims in 2025. The October/November hailstorms alone caused more than A$1.4 bn. One trade report says the total was later revised to A$4.8 bn (single source). 2024: A$581 m. 2023: A$2.35 bn. https://insurancecouncil.com.au/resource/extreme-weather-cost-3-5-billion-in-2025
- Catastrophe 255 (Qld/NSW hail): about 92,900 claims and A$1.78 bn incurred as of March 2026 (ICA data hub, per search extract).
- **Burden of proof sits with the claimant, and weather evidence matters.** AFCA (the ombudsman) treats BoM data as one input among several. In one ruling it noted that the insurer's weather data came from a station about 10 km from the home. That is our distance-and-bearing feature exactly. https://www.insurancenews.com.au/daily/afca-rejects-insurer-u-turn-on-storm-damage
- No state natural-catastrophe pool for home storm or hail. Storm and hail are covered by private home and motor policies (general knowledge; no source pulled this session).
- **Who sells proof today:**
  - **BoM free "Storm Confirmation" tool:** thunderstorms and strong wind within 50 km of a place and date, last four years only. It can confirm that a storm was reported, but it cannot prove one did not happen. https://www.bom.gov.au/climate/storms/ This free incumbent is a minus, but it is coarse (50 km, no station values, no hail).
  - **BoM subscription:** monthly storm confirmation reports from 2009, with a setup fee plus an annual fee. Hail is not included; hail enquiries cost extra. https://www.bom.gov.au/climate/storms/subscription/
  - **BoM paid data requests (2026/27, incl. GST):** standard climate data request A$206, assisted A$257, priority +A$255, certified copy for court on quote. https://reg.bom.gov.au/climate/data-services/charges.shtml (from search extract, not fetched). Slow and expensive, which is a plus for us.
  - **Weatherzone / DTN "StormQuery":** commercial, pay-per-report PDFs of lightning and severe weather, time-stamped to an address. Aimed at businesses; price not public. https://business.weatherzone.com.au/products/stormquery/ This is the closest competitor.
  - US contractor tools (HailTrace) also cover Australia (per the Canada report).

### Data
- **Licence:** BoM's copyright page says: "unless stated otherwise", content may be used only for personal use or within your organisation, and it "must not be supplied to any other person or used for any commercial purpose". Some material is CC BY 4.0. Commercial use otherwise needs the paid **Bureau of Meteorology Data Licence Agreement**. That agreement defines "Commercial Benefit" as any revenue and bars supplying the data in its original form. https://www.bom.gov.au/copyright · https://www.bom.gov.au/sites/default/files/2026-10/bureau-of-meteorology-data-licence-agreement-october-2026.pdf
- Each dataset in the BoM catalogue carries its own "Dataset Constraints". Climate Data Online's own licence was **not verified**: the data.gov.au listing says "Not Specified". https://www.bom.gov.au/metadata/catalogue/license.shtml
- **Hourly or sub-hourly history:**
  - Free files cover only the last 72 hours of half-hourly observations (anonymous FTP).
  - Longer history is a paid request. One-minute AWS data exists only since 2020 and is paid.
  - Daily Weather Observations (including max gust) are free on the website for the last 13 months.
  - https://www.bom.gov.au/catalogue/72_hr_historical_obs.pdf
- **Events:** the BoM **Severe Storms Archive** (hail, wind, rain, tornado, lightning reports) is downloadable as CSV. Its licence was **not verified**. https://www.bom.gov.au/australia/stormarchive/storm.php?stormType=hail
- **Radar archive:** the Australian Unified Radar Archive is on AWS Open Data. Its licence was **not verified**; one related BoM research radar collection is CC BY-NC-SA, which would rule out commercial use.
- **Lightning:** no open government lightning archive found. BoM uses third-party networks.
- **Warnings archive:** not found as open data.
- **Score: Weak.** Data exists, but the default licence is non-commercial, and hourly history plus the licence would cost money. That breaks the "no paid feeds" rule.

### Sell
- No law found that restricts who may give past-weather information in Australia.
- English language, so the US flow transfers almost unchanged. Creem (our merchant of record) handles GST (assumed; not checked for AU).
- The Australian Consumer Law needs accurate claims, so we must not call the report "official" or "certified".

**Proposed class: Yellow.** What would change it:
1. Written confirmation from BoM that Climate Data Online daily data and the Severe Storms Archive are CC BY 4.0. A daily-granularity product would then be possible: **Green**.
2. If commercial use needs the paid Data Licence Agreement: **Red** under the founder's rules.

---

## New Zealand

**Verdict:** Small market. Climate data is free only for non-commercial use, and commercial use pays fees. **Red.**

### Need
- Insured losses: about NZ$4 bn in 2023 (Auckland floods plus Cyclone Gabrielle), but only NZ$278 m in 2025. The largest 2025 event was the October South Island storms: NZ$158.9 m from 16,885 claims. https://www.icnz.org.nz/?p=9630 · https://www.insurancebusinessmag.com/nz/news/catastrophe/kaikoura-floods-extend-south-islands-costly-weather-run-581546.aspx
- State scheme: the Natural Hazards Commission (formerly EQC) covers storm and flood damage to residential **land**, not the house. The house is covered by private policies. (General knowledge; not verified this session.)
- No ombudsman (IFSO) case found that turned on weather data.
- Proof today: paid NIWA data on enquiry (per the earlier hunt). No instant product found.

### Data
- NIWA merged with GNS Science on 1 July 2025 to form **Earth Sciences New Zealand**.
- CliFlo is being replaced by **DataHub**. "No fees for non-commercial use and fees apply for commercial use." https://data.niwa.co.nz/pages/clidb-on-datahub
- The NIWA/DataHub non-commercial licences bar commercialising the data or passing it to third parties without written consent. https://niwa.co.nz/about-niwa/datahub-non-commercial-use-licence
- MetService is a state-owned commercial company; its data is sold, not open.
- **Score: Weak** (good data, but commercial use is paid).

### Sell
- No legal blocker found. English language.

**Proposed class: Red.** What would change it: Earth Sciences NZ releasing station data under CC BY for commercial use.

---

## Japan

**Verdict:** The best data in this group: JMA past data is free for commercial reuse, and the windstorm and hail claim volume is large. The official certificate is slow (¥5,300, 1–3 weeks), but many insurers accept a free printout of JMA data. Needs a Japanese-language product. **Yellow, leaning Green.**

### Need
- Wind, flood and hail claims are very large. Disasters of FY2024 (from April 2024) led to about 149,600 claims and ¥136 bn paid as of 31 March 2025 (secondary report of General Insurance Association of Japan data). https://www.asiainsurancereview.com/News/View-NewsLetter-Article/id/91673/Type/eDaily/Conferences/Gallery
- 火災保険 (home policies) usually include 風災・雹災 (wind/hail). Claimants must show the damage came from an event (general knowledge).
- **JMA's own certificate (気象証明):** ¥5,300 per document of up to 5 pages (¥5,200 online at some offices). Issued by the local observatory, by post or e-Gov. Takes about one week to 14 business days, sometimes 1–2 months. It certifies observed facts (wind, rain, thunder). https://www.data.jma.go.jp/nagoya/shosai/app/shoumei.html · https://www.data.jma.go.jp/kyoto/5_shoumei/index.html
- **Minus:** JMA offices themselves say some insurers accept a free printout of the observation records instead. https://www.data.jma.go.jp/shimonoseki/shosai/html/certificate.html · https://www.data.jma.go.jp/hiroshima/syoumei_index.html
- JMA does not issue lightning-strike certificates. https://www.data.jma.go.jp/matsuyama/shinsei/shoumei/index.html This is a gap we could not fill either: no open lightning archive.
- **Reputation risk:** "your insurance will pay for it" repair-solicitation scams are a big consumer problem. Consumer-centre complaints went from 111 (FY2010) to 2,684 (FY2019), peaking in typhoon season, and insurers set up special desks. A paid "weather proof" product could be lumped in with these firms. https://www.kokusen.go.jp/news/data/n-20201001_1.html
- No private instant certificate seller found.

### Data
- **Licence:** e-Gov's data catalogue lists JMA's "過去の気象データ・ダウンロード" (past weather data download) under the **Government of Japan Standard Terms of Use**. Version 2.0 is compatible with CC BY 4.0. A JMA regional office page says content may be used freely, including commercially, and that numerical data are not copyrighted. https://data.e-gov.go.jp/data/en/dataset/mlit_20151130_0404/resource/55fb83d4-5c07-417d-8fd7-5235cd6349b7 · https://www.data.jma.go.jp/kyoto/10_about_hp/index.html
- **Stations:** AMeDAS, about 1,300 stations (general knowledge; count not verified this session). Hourly and 10-minute values, including max instantaneous gust (provided since 2008) and precipitation. CSV download is via a web form with no official bulk API. Automated-access rules are in the "利用上の留意事項" (usage notes), **not verified**. https://www.data.jma.go.jp/developer/index.html
- **Events:** JMA's tornado and gust database (竜巻等の突風データベース) exists (general knowledge; licence not verified).
- **Hail:** no official hail report database found.
- **Lightning:** JMA's LIDEN network has no open archive found.
- **Warnings archive:** not verified.
- **Score: Partial** (strong station data with gusts; weak on hail, lightning and events).

### Sell
- **Meteorological Service Act, Art. 17:** a licence is needed only for **forecasting**. JMA's own Q&A says showing or providing JMA data that is not a forecast needs no licence, but that we should state clearly that it is not a forecast. https://www.jma.go.jp/jma/kishou/minkan/q_a_m.html
- Whether a private document styled as a "weather certificate" (証明) raises any issue was **not verified**. Avoid the word 証明 and call it 気象記録レポート (weather record report).
- Japanese language and trust are needed. Consumption tax goes through the merchant of record (not checked).

**Proposed class: Yellow.** What would change it:
1. A test showing Japanese claimants pay ¥1,500–2,000 for speed when a free JMA printout is often enough. If yes: **Green**.
2. Any sign that regulators or insurers treat paid weather-proof sellers as part of the repair-scam problem would push it down.

---

## South Korea

**Verdict:** A clear **legal flag**. The Weather Industry Promotion Act makes "weather appraisal" (기상감정업) a registered business that needs a licensed weather appraiser. Our product fits that definition closely. KMA also issues weather certificates itself. **Red.**

### Need
- KMA's own **기상현상증명** (weather phenomenon certificate) certifies past weather from KMA records for courts, police and **insurers**, and can be requested online through KMA e-civil service. In 2021 KMA expanded it to six times more stations. Fee not verified. https://www.kma.go.kr/gangwon/html/main/2022_minwon_manual.pdf · https://www.asiae.co.kr/en/article/2021020816022591409
- A state-backed storm and flood insurance scheme (풍수해보험) exists for households (general knowledge; not verified this session).
- Need: **Low–Medium**.

### Data
- KMA content under **KOGL Type 1** (공공누리 제1유형) is free to reuse, commercial use included, with attribution. Material without KOGL needs prior agreement. https://www.kma.go.kr/kma/guide/copyright.jsp
- The open data portal (data.kma.go.kr) offers 30 data types including surface stations (ASOS/AWS), radar and lightning, as CSV and API. The exact licence of ASOS/AWS hourly data was **not verified**.
- **Score: Partial** (likely Full on data, not verified).

### Sell
- **Weather Industry Promotion Act (기상산업진흥법), Art. 6:** anyone running a weather forecasting, **weather appraisal**, consulting or equipment business must register with KMA, with prescribed staff and facilities. Since 2014 the staff minimum is one full-time person. https://www.kma.go.kr/kma/biz/biz_regist01.jsp
- **Definition:** "기상감정" (weather appraisal) means *estimating the weather at a specific location from observations, or judging its effect on a specific event*. "기상감정업" is providing that to specific customers. An address-specific report built from the nearest stations is very close to this. https://ko.wikisource.org/wiki/기상산업진흥법
- Penalties exist (Art. 26); the amount was not verified.
- Korean language needed.

**Proposed class: Red.** What would change it: a written KMA ruling that a raw data compilation with no estimate or judgement falls outside 기상감정업. Even then, we would be competing with a free official certificate.

---

## Taiwan

**Verdict:** The data is open and commercial use is allowed, but there is little need. The basic home policy pays a flat typhoon/flood amount, and claims rely on photos and village-chief certificates. **Red.**

### Need
- Basic home policy (住宅火災及地震基本保險) and typhoon/flood add-ons. The regulator (FSC) advises photos to speed up claims. No weather certificate is mentioned. https://culture.tainan.gov.tw/df_ufiles/215/11408-6消費者保護宣導-金管會提醒民眾如因豪雨淹水影響可申請住宅火災及地震基本保險或相關附加條款之颱風洪水理賠.pdf
- Some insurers accept a village-chief (里長) disaster certificate as proof. Parametric crop policies pay on CWA wind data, so no claimant proof is needed.
- CWA certificate fee: not verified.

### Data
- CWA's open data declaration grants free, non-exclusive, sub-licensable use, **including value-added products and services**, with attribution. https://www.cwa.gov.tw/V8/C/information.html
- "All stations hourly data" is free under the Government Open Data License v1. https://data.gov.tw/dataset/9176
- Long-history bulk download (CODiS) terms: not verified.
- **Score: Partial** (events, hail and lightning not checked).

### Sell
- A forecast-licence regime exists (general knowledge). Its treatment of past data was not verified. Traditional Chinese language needed.

**Proposed class: Red.** What would change it: evidence that motor or home insurers in Taiwan ask claimants for weather records.

---

## Singapore

**Verdict:** Licence is fine, but there is no hail or windstorm claim culture and the market is tiny. **Red.**

- **Need:** Low. Flash floods and car flood damage are the main perils (general knowledge). NEA sells certified records on request, with an administrative fee. https://www.nea.gov.sg/corporate-functions/weather/overview/singapore's-climate-information-data
- **Data:** Singapore Open Data Licence, "free forever for personal or commercial use". The historical daily records published there cover only 2009–2017 and are not quality-controlled. Real-time station APIs exist; their history depth was not verified. https://data.gov.sg/dataset/historical-daily-weather **Partial.**
- **Sell:** no blocker found. English.
- **Proposed class: Red.** What would change it: proof that motor insurers ask for flood-time rainfall evidence.

---

## Hong Kong

**Verdict:** The official certificate is slow and expensive (a plus), but HKO forbids commercial use without written authorisation, and the market is small. **Red.**

- **Need:** Low–Medium. Typhoon and rainstorm damage. HKO sells certified data from about HK$750 for one day of hourly wind data at one station. https://www.hko.gov.hk/en/cis/reqform.htm A Swiss Re parametric product pays on Signal No. 8, so no proof is needed.
- **Data:** DATA.GOV.HK's general terms allow commercial use free of charge. https://data.gov.hk/en/terms-and-conditions But HKO's own terms say commercial use is "strictly prohibited" without prior written authorisation, with conditions. https://www.hko.gov.hk/en/appweb/commercial.htm Which terms cover HKO datasets on DATA.GOV.HK: **not verified**. **Weak** until clarified.
- **Sell:** HKO authorisation needed. English and Chinese.
- **Proposed class: Red.** What would change it: HKO written authorisation, plus evidence of claimant demand.

---

## Israel

**Verdict:** Data seems available through an IMS API with a token, but the terms are unknown, and convective-storm insurance claims are rare. **Red.**

- **Need:** Low (not verified). Winter storms and floods are occasional; hail is rare.
- **Data:** IMS offers historical hourly, 10-minute and 1-minute observations through the Envista API after registration and acceptance of its terms. Commercial-use terms: **not verified**. https://pypi.org/project/ims-envista/ **Partial (unverified licence).**
- **Sell:** no meteorological licensing law found (not searched in depth). Hebrew language needed.
- **Proposed class: Red.** What would change it: an IMS licence that allows commercial use, plus evidence of claim demand.

---

## China (short note)

**Red.** Foreign entities need approval from the meteorological authority to provide meteorological services in China. The "Measures for the Administration of Foreign-related Meteorological Observation and Data" (2022) regulate foreign collection, provision and use of weather data on national-security grounds. In 2023 the Ministry of State Security found hundreds of illegal foreign-linked weather stations and cited the Data Security Law. Add payment and internet barriers. https://leap.unep.org/en/countries/cn/national-legislation/measures-administration-foreign-related-meteorological · https://global.chinadaily.com.cn/a/202311/01/WS65418d01a31090682a5ebc1a.html

## India (short note)

**Red.** IMD data is chargeable: priced per user type and purpose, plus 18% GST. Payment is by demand draft against an estimate, and the data may be used only for the purpose stated. Hourly data exists only for some stations. That breaks the free-data rule. Home insurance penetration is also very low (general knowledge). https://mausam.imd.gov.in/patna/mcdata/Data_Supply_Procedure(ENGLISH).pdf

---

## Summary table

| Country | Need | Data | Sell | Proposed class | One-line reason |
|---|---|---|---|---|---|
| Australia | High | Weak | OK | **Yellow** | Hail claims are huge and AFCA weighs station distance, but BoM's default licence bans commercial use and hourly history is paid; needs BoM to confirm CC BY |
| Japan | Medium | Partial | Constraints | **Yellow** | JMA data is free for commercial reuse and the official certificate is ¥5,300 and slow, but insurers often take a free printout; no open hail or lightning; Japanese language; repair-scam stigma |
| New Zealand | Low–Med | Weak | OK | **Red** | Earth Sciences NZ charges for commercial use of climate data; small market |
| South Korea | Low–Med | Partial | Blocked | **Red** | Weather appraisal (기상감정업) is a registered, licensed business under the Weather Industry Promotion Act; KMA issues certificates itself |
| Taiwan | Low | Partial | OK | **Red** | Open commercial licence, but claims run on photos and flat typhoon/flood payouts |
| Singapore | Low | Partial | OK | **Red** | Open licence, but no hail or windstorm claim culture; tiny market |
| Hong Kong | Low–Med | Weak | Constraints | **Red** | HKO bans commercial use without written authorisation; small market; parametric typhoon cover |
| Israel | Low | Partial | OK | **Red** | IMS API terms not verified; few convective-storm claims |
| China | — | None (for us) | Blocked | **Red** | Foreign meteorological services need approval; weather data treated as a national-security issue |
| India | Low | Weak | Constraints | **Red** | IMD data is paid per purpose; low home insurance penetration |

No country in this group qualifies as Gold or Green today.
