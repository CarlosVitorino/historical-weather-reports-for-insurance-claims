# Where to expand next: every country ranked (2026-12-24)

Desk research, no code changed. For every country we asked three questions:

1. **Need.** Would someone pay for an address-and-date weather report for a claim? We looked at claim rules (burden of proof, wind or rain thresholds), state pools that make proof unnecessary, and who already sells weather proof and at what price.
2. **Data.** Can we build the report from the country's own government data, under a licence that allows commercial use? This is the founder's rule.
3. **Sell.** Is there any law, licence or payment problem in the way? "Legal issues" is the founder's stop condition.

Method: a first pass ruled out most of the world in one line each. About 55 countries got a deep check in six regional batches (files in this folder, `1-…` to `6-…`). Search demand comes from Google Ads volumes via OpenSEO (DataForSEO). Earlier repo reports were reused for France, Denmark, the Nordics, Canada and the 2026-10 demand check.

**Limits.** The research network blocked direct reads of most met-service websites (DWD, Met Office, BoM, IMGW, ČHMÚ, INMET and others). Most licence facts therefore come from search extracts of the official pages. Every licence has to be read on the official page, or confirmed in writing, before a build. Search volumes for Belgian French came back empty, which looks like a gap in the data tool rather than zero demand.

## Headline

- **One Gold: Belgium.** A Royal Decree (24 Dec 1992, art. 15) defines a storm as a gust of at least 100 km/h *at the nearest weather station*, or similar damage within 10 km. The only proof on sale is RMI's (the Belgian met office) attestation, reported at about €62 + VAT and ordered by email. RMI publishes station data with gusts under CC BY 4.0. We can reuse most of the French site and report. This is the closest any country comes to the French setup.
- **Seven Greens:** Germany, the Netherlands, Czechia, Finland, Norway, Puerto Rico (an add-on to the US product) and Slovakia (only as an add-on to Czechia).
- **No country beats the US or France on all three questions.** Outside those two, nobody publishes open hail or lightning data, and nobody has a database like NCEI Storm Events. So every new country gets "station readings with distance and bearing, plus warnings" and not the full four-gap report. The two exceptions are partial: Puerto Rico (US data) and Switzerland (14 days of radar hail).
- **The UK and Australia have the strongest demand but fail on data.** Each could move up with a single licence answer.

## The table

Need: High / Med / Low. Data: Full / Partial / Weak / None (Full = station obs with gusts + events + hail/lightning, all open for commercial use). Sell: OK / Constraints / Blocked.

### Gold: do it as soon as possible

| Country | Need | Data | Sell | Why |
|---|---|---|---|---|
| 🇧🇪 Belgium | High | Partial | OK | A legal 100 km/h threshold at the nearest station and a paid, emailed €62 official attestation. RMI open data is CC BY 4.0 with gusts (about 15 AWS stations with 10-minute data since 1995, and about 29 SYNOP stations). French and Dutch copy; the French half is mostly built. Use only the CC BY datasets: RMI's paid-data terms forbid "value-added services". |

### Green: good to build

| Country | Need | Data | Sell | Why |
|---|---|---|---|---|
| 🇩🇪 Germany | Med | Partial | OK | The policyholder must prove wind force 8 (≥ 62 km/h), and courts put the full burden on them. ADAC names station distance as the usual weak point. DWD data is CC BY 4.0 with 10-minute gusts and radar from 2001. DWD's own expert report was quoted at €1,000–1,200 and took months; no instant product exists. Biggest EU search volumes: "hagelschaden auto" 2,900, "wetterrückblick" 2,900, "sturmschaden versicherung" 390. No open hail or lightning. Avoid the word "Gutachten". |
| 🇳🇱 Netherlands | Med | Full (no lightning) | OK | The best open data in Europe: KNMI hourly gusts since 1951 and radar hail since 2012. Storm = windkracht 7, and the Kifid ombudsman puts the burden on the consumer. But KNMI data is free to look up and insurers check it themselves. Demand: "stormschade" 880, "hagelschade auto" 880, "knmi daggegevens" 480. Willingness to pay is unproven. |
| 🇨🇿 Czechia | Med | Partial | OK | ČHMÚ publishes 10-minute and hourly data under CC BY 4.0. Storm = ≥ 75 km/h at the loss site. "archiv počasí" gets 2,400 searches a month. Risks: ČHMÚ runs a claims app for insurers, and its terms forbid presenting the product as official or building warnings on its data. |
| 🇫🇮 Finland | Med–High | Full | OK | Policies test wind of 15–21 m/s "at the station nearest the loss site", and claims are refused on it. FMI data is CC BY 4.0, including lightning (NORDLIS) and radar. FMI's address analysis is paid by the hour. Search demand is small ("säähistoria" 390, "myrskyvahinko" 30). Finnish language. |
| 🇳🇴 Norway | Med–High | Partial | OK | The natural-perils pool pays storm only from 20.8 m/s, so the pool *creates* the need for proof. Complaint boards argue over which station counts and over topography. MET Norway's Frost API is CC BY 4.0 / NLOD. No incumbent found. Demand: "stormskade forsikring" 720 (CPC €7.90), "seklima" 480. |
| 🇵🇷 Puerto Rico | Med | Partial → Full | OK | Same US federal public-domain data, tested live: 49 GHCNh stations with gusts, 746 Storm Events entries in 2024, the San Juan NEXRAD radar, and IEM warnings under office `JSJ`. After Maria, 279,000 claims were filed and 30% were closed without payment. A few days of code: allow `RQ` station IDs in `ghcnh.py`, add a geocoding fallback, and optionally a Spanish report. No lightning (NLDN tiles stop near 70°W). Demand can't be measured because the keyword tool has no PR location. |
| 🇸🇰 Slovakia | Low–Med | Partial | OK | Clean CC BY 4.0 data from SHMÚ. Only worth doing once Czechia exists: shared language family, same pages. |

### Yellow: possible, with constraints to sort out first

| Country | Need | Data | Sell | What has to be figured out |
|---|---|---|---|---|
| 🇬🇧 United Kingdom | High | Weak–Partial | Constraints | Clearest demand outside the US: a 55 mph storm rule, the Financial Ombudsman weighs station distance, no instant product, and "historical weather" gets 2,400 searches. But MIDAS Open (OGL) is released once a year (the 2025 release ended at Dec 2024). The live DataHub keeps only 48 hours and its reuse terms are unverified. HadISD is NOAA's copy, so it doesn't count. **Ask licensing@metoffice.gov.uk** whether DataHub observations may be redistributed commercially. |
| 🇦🇺 Australia | High | Weak | OK | About A$3.5bn of weather losses from 264,000 claims in 2025, A$1.4bn of it hail. AFCA notes when an insurer's station was 10 km away. "hail damage car insurance" 480 (CPC A$39). But BoM's default terms ban commercial use unless a dataset is CC BY, and half-hourly history is a paid request. **Ask BoM** whether Climate Data Online and the Severe Storms Archive are CC BY 4.0. Yes means Green; a paid licence means Red. |
| 🇧🇷 Brazil | High | Partial | Constraints | Home policies cover wind only above 54 km/h "proven by a laudo meteorológico" ("laudo meteorológico" 110/month, close to France's "relevé météo" 140). INMET has hourly gusts. To check: INMET's commercial licence; whether Lei 6.835/1980 reserves these reports to registered meteorologists (needs a Brazilian lawyer); creem support for BRL and Pix. |
| 🇯🇵 Japan | Med | Partial | Constraints | JMA data allows commercial reuse (CC BY-compatible government terms), and past data needs no forecasting licence. The official certificate costs ¥5,300 and takes 1–3 weeks. "過去の天気" gets 49,500 searches; "火災保険 風災" 390. But many insurers accept a free printout, there is no open hail or lightning data, it needs Japanese, and storm-repair scams make the topic touchy. Don't use 証明 ("certificate"). |
| 🇵🇱 Poland | Med–High | Partial (licence risk) | Constraints | The biggest CEE market, and policy wind thresholds (17.5–24.5 m/s) are judged on IMGW data. IMGW reportedly puts non-"high-value" data under CC BY-NC-ND, which bars commercial use. **Ask IMGW** which hourly datasets are HVD under CC BY 4.0. |
| 🇪🇸 Spain | Med | Partial | OK | Wind is covered from about 80 km/h, and the AEMET certificate is the reference. AEMET open data allows commercial use, but history is daily only (max gust and its time). Check the certificate's price and speed: if it is slow, Spain moves to Green. |
| 🇵🇹 Portugal | High | Weak | Constraints | 218,000 storm claims in early 2026. Claims are refused because the station "did not record enough wind", and an arbitration ruled that news reports can't replace a weather document. But IPMA publishes only about 24 hours of hourly data, and its terms are unclear. **Ask IPMA**; if the answer is no, Portugal is Red. |
| 🇦🇹 Austria | Low–Med | Partial | Constraints | 60 km/h threshold, but the standard terms make GeoSphere's information "decisive", and GeoSphere already sells a storm lookup to insurers. Cheap to add after Germany. |
| 🇨🇭 Switzerland | Low–Med | Full-minus | Constraints | Best open data (CC BY 4.0, including radar hail, but only 14 days of hail archive). Cantonal monopoly building insurers and hail drive-ins reduce the need for proof. Check Swiss VAT via creem. |
| 🇩🇰 Denmark | Med | Partial | Constraints | A real cloudburst gap after rejections, but insurers run a free address lookup (forsikringsvejret.dk), and DMI keeps radar for only 180 days. See the earlier Denmark report. |
| 🇸🇪 Sweden | Low–Med | Full | OK | 21 m/s rule and very good data, but SMHI already sells certificates signed by meteorologists and usable in court. |
| 🇮🇪 Ireland | Med | Partial | OK | CC BY 4.0 data and a slow, paid Met Éireann report. But about 25 stations, monthly refresh, gusts unclear in hourly files, small market. |
| 🇭🇺 Hungary | Med | Partial | Constraints | Storm = 54 km/h, judged on official data. The open-data terms forbid changing the data without written consent. |
| 🇸🇮 Slovenia | Low–Med | Partial | OK | CC BY 4.0 data back to 1955, but a tiny market. |
| 🇱🇹 Lithuania | Med | Partial | Constraints | About 10 years of hourly data with gusts, but meteo.lt says "personal use only", while third parties say CC BY-SA. Needs written confirmation. |
| 🇪🇪 Estonia | Low | Partial | OK | Storm claims only about €1m a year; licence for historical hourly data unconfirmed. Low priority. |
| 🇨🇱 Chile | Low–Med | Partial | Constraints | DMC sells official reports (good for us), but API reuse terms are unknown and demand is unproven. Low priority. |
| 🇻🇮 USVI / 🇬🇺 Guam | Low | Partial | OK | Same US data, but the Census geocoder can't match addresses there. Tiny markets; do them after Puerto Rico if it sells. |

### Red: forget for now

| Country | Why |
|---|---|
| 🇨🇦 Canada | Almost no claim-intent search; no events, hail or warnings history in open data (see `canada/canada-check.md`). Licence is fine; revisit after US/France sell steadily. |
| 🇮🇹 Italy | Insurers ask for hail certificates on cars, but national station data (Air Force) is not open, and about 20 regional services each have their own licence. |
| 🇰🇷 South Korea | **Legal stop.** "Weather appraisal" (estimating weather at a place from observations) needs KMA registration and a licensed appraiser under the Weather Industry Promotion Act. |
| 🇿🇦 South Africa | **Legal stop.** SAWS sells data with no-resale terms, and its Act makes SAWS the sole issuer of severe-weather warnings. |
| 🇨🇳 China | **Legal stop.** Foreign weather activity needs state approval, and weather data is treated as a security matter. |
| 🇷🇴 Romania | No open data; Law 139/2000 treats meteorology as a defence and security activity; the state pool skips wind. |
| 🇭🇰 Hong Kong | HKO forbids commercial use without written permission; typhoon covers pay automatically. |
| 🇳🇿 New Zealand | Earth Sciences NZ (formerly NIWA) charges for commercial use; small market. |
| 🇬🇷 Greece | Claims need an EMY certificate; no open licence; the meteo.gr network needs a purpose-limited agreement. |
| 🇧🇬 Bulgaria | Demand is real (the met service sells hail documents "for insurers and courts"), but its data is not open. |
| 🇭🇷 Croatia | Most data is paid and redistribution is restricted. |
| 🇦🇷 Argentina | SMN sells "weather on a day at a place" certificates itself (about ARS 35,000); open data has no stated licence. |
| 🇹🇷 Turkey | MGM sells data under a 2026 price list; currency risk. |
| 🇲🇽 Mexico | Zero search volume; the station archive can't be downloaded openly. |
| 🇮🇳 India | IMD data is sold, priced by purpose; low home-insurance penetration. |
| 🇱🇺 Luxembourg | Tiny; mostly one airport station is published. |
| 🇱🇻 Latvia | CC0, but only a rolling 365-day archive; tiny claim volumes. |
| 🇮🇸 Iceland | Clear licence, but about 390k people, wind cover starts at 28.5–30 m/s, and the state scheme excludes wind. |
| 🇹🇼 Taiwan, 🇸🇬 Singapore, 🇮🇱 Israel | Open or partly open data, but claims run on photos or flat payouts; no storm-proof culture. |
| 🇨🇴 Colombia, 🇺🇾 Uruguay | No demand signal; licence unknown (Colombia) or only 72 hours public (Uruguay). |
| 🇦🇪 UAE, 🇸🇦 Saudi Arabia, 🇶🇦 Qatar | Rare events, claims paid without disputes, data behind fees or registration. |
| 🇨🇾 Cyprus, 🇲🇹 Malta | Tiny; no open data (Malta's met office belongs to the airport company). |
| Caribbean (Bahamas, Cayman, Barbados, etc.) | Tiny markets; data charged or closed; NOAA's copy doesn't count. |
| **Rest of the world** (about 130 countries) | First-pass screen. Most of Africa, Central and South Asia, Southeast Asia (other than Singapore), Central America and the Pacific islands have low home-insurance penetration (well under 1% of GDP in non-life) and no open, commercially licensed hourly station archive. Russia, Belarus, Iran, North Korea, Syria, Cuba and Venezuela are also under sanctions or payment blocks. Gulf states not listed above match the UAE/Saudi profile. |

## Search demand, side by side

Monthly Google searches, 24 Dec 2026. Claim-certificate phrasings are near zero everywhere outside the US and France, as the October check found. Where demand exists, it is "past weather" or "storm/hail damage + insurance".

| Market | Past-weather term | Claim / damage term |
|---|---|---|
| US (reference) | historical weather 12,100 | hail report by address 140 |
| France (live) | relevé météo 140 | grêle assurance 70 |
| Germany | wetterrückblick 2,900 · historische wetterdaten 590 | hagelschaden auto 2,900 · sturmschaden versicherung 390 |
| UK | historical weather / past weather / weather history 2,400 each | storm damage insurance claim 50 |
| Netherlands | knmi daggegevens 480 · weer in het verleden 210 | stormschade 880 · hagelschade auto 880 · stormschade verzekering 260 |
| Belgium (nl) | — | stormschade 260 · hagelschade auto 210 · kmi storm 110 · stormschade verzekering 110 |
| Norway | seklima 480 · yr historikk 480 | stormskade forsikring 720 |
| Finland | säähistoria 390 | myrskyvahinko 30 |
| Czechia | archiv počasí 2,400 | (claim terms zero) |
| Poland | about 1,100 | (claim terms zero) |
| Australia | historical / past weather 590 each | hail damage car insurance 480 |
| Japan | 過去の天気 49,500 | 火災保険 風災 390 |
| Portugal | ipma vento 590 · rajada de vento 480 | — |
| Brazil | — | laudo meteorológico 110 |

## What I'd do, in order

1. **Belgium.** Build it as a third market on the French code: RMI CC BY 4.0 stations, a 100 km/h nearest-station check, MeteoAlarm warnings (already on /warnings), French first, Dutch second. Before building, read RMI's open-data licence page and have the lawyer who reviews the French legal pages look at it.
2. **Puerto Rico,** in parallel, because it is a few days of work on the US pipeline: `RQ` stations, the `JSJ` office code and a geocoding fix.
3. **Germany** after Belgium has a few sales: the biggest European search demand, an open DWD licence, and a burden of proof on the claimant.
4. **Send five short emails.** Each can move a Yellow up. Each is written to a government body, so I have not sent any of them.
   - Met Office (UK): commercial reuse of DataHub observations.
   - BoM (Australia): are Climate Data Online and the Severe Storms Archive CC BY?
   - IMGW (Poland): which hourly datasets are HVD under CC BY 4.0?
   - IPMA (Portugal): commercial reuse of hourly data.
   - ČHMÚ (Czechia): price and turnaround of their claim opinion.
5. **Keep the brief's rule.** Every new country runs on its own government data with a confirmed commercial licence. A paid data licence anywhere would break "no proprietary feeds", so those countries stay Red, not Yellow.

## Files

- `1-uk-ireland-benelux.md`: UK, Ireland, Netherlands, Belgium, Luxembourg
- `2-dach-italy-iberia.md`: Germany, Austria, Switzerland, Italy, Spain, Portugal
- `3-nordics-baltics.md`: Denmark, Norway, Sweden, Finland, Iceland, Estonia, Latvia, Lithuania
- `4-central-southeast-europe.md`: Poland, Czechia, Slovakia, Hungary, Slovenia, Croatia, Romania, Bulgaria, Greece, Cyprus, Malta, Turkey
- `5-asia-pacific.md`: Australia, New Zealand, Japan, South Korea, Taiwan, Singapore, Hong Kong, Israel, China, India
- `6-americas-africa-gulf.md`: Puerto Rico, USVI, Guam, Mexico, Brazil, Argentina, Chile, Colombia, Uruguay, Caribbean, South Africa, UAE, Saudi Arabia, Qatar

Each regional file has the source links behind every claim above. Belgian threshold cross-checked: [Test-Achats on storm cover](https://www.test-achats.be/argent/assurances-auto/dossier/assurance-auto-degats-tempete).
