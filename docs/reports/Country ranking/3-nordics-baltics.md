# Expansion check 3 — Nordics and Baltics (2026-12-24)

Countries: Denmark, Norway, Sweden, Finland, Iceland, Estonia, Latvia, Lithuania.

**How this was done.** Desk research only. Denmark, and the data side of Norway, Sweden and Finland, reuse
the repository reports `docs/reports/International expansion and data sources - Nordics.md` (2026-11-06,
"Nordics doc") and `docs/reports/Denmark - demand, willingness to pay and site UX.md` (2026-12-08,
"Denmark doc"). Everything else comes from web search.

**Limitation.** This session's network blocked direct page fetches. That included met.no, smhi.se,
ilmatieteenlaitos.fi, vedur.is, meteo.lt, ilmateenistus.ee and data.gov.lv. Facts below come from
search-result extracts of the cited pages, not from reading them in full. Anything marked
"not verified" needs a human check on the official page before launch.

**Headline.**
- No country is Gold.
- **Finland and Norway are Green.** Both have open CC BY data, and claim rules that turn on a
  measured wind at "the nearest station". Neither has a free incumbent we found.
- **Denmark and Sweden are Yellow** because of strong incumbents: a free insurer lookup in Denmark,
  and SMHI's own signed certificates in Sweden.
- **The Baltics are small markets.** Lithuania and Estonia are Yellow because their data licences
  are unclear. Latvia is Red for now: its data is CC0, but the feed keeps only a rolling 1-year
  archive and we found no demand evidence.
- **Iceland is Red.** Its licence is the cleanest of all, but the market is tiny and its wind
  thresholds are very high.
- **Hail is a minor line everywhere.** Like the Nordics doc, I found no hail-loss figures. The
  product here is wind + rain + lightning.
- **Shared help: NORDLIS lightning.** NORDLIS is the Nordic–Baltic lightning network (FI, NO, SE,
  EE, LV, LT). ECMWF says FMI Open Data supplies it under CC BY 4.0, with exact strike locations
  and times. This one source could fill the lightning gap for all the Baltics. Not verified: how
  far back FMI's open copy goes.
- **No Storm Events equivalent anywhere.** ESWD bans commercial use (Nordics doc). The European
  warnings archive (MeteoAlarm) covers all eight countries for the warnings line.

---

## 🇩🇰 Denmark — Yellow (summary of existing docs)

**Verdict.** The need is real but narrow: cloudburst claims that the insurers' free lookup has
already rejected. DMI data is free, but radar is kept only 180 days and raw data is not
quality-controlled. No legal blocker was found.

**Need** (Denmark doc)
- The burden of proof is on the policyholder. Ankenævnet for Forsikring, the insurance complaints
  board, rejects claims without evidence.
- Thresholds: storm = 17.2 m/s gust (insurance practice); cloudburst = 15 mm in 30 min (some
  policies use about 40 mm in 24 h).
- Volumes: about 23,000 cloudburst claims in 2023 and about 12,000 in 2025; 53,399 storm claims in
  2023 (Forsikring & Pension).
- **Free incumbent:** forsikringsvejret.dk, run by the insurers' trade body with DMI data. Insurers
  use it to reject claims.
- **Paid incumbent:** a DMI radar analysis costs about DKK 4,500.
- The gap is cloudburst after a rejection. Estimated 2,000–7,000 buyers a year (the Denmark doc's
  judgement, not data).
- The other markets doc (`Other markets - social demand hunt.md`) calls Denmark "closed" because of
  the free lookup. The Denmark doc is more nuanced and is the one to follow.

**Data** — Partial
- DMI: free API with a free key; lightning since 2002; about 250 rain gauges.
- Radar API keeps only the **last 180 days**. Raw data is not quality-controlled.
- DMI terms of use: free reuse with attribution (Nordics doc).

**Sell** — OK with constraints
- Danish-language PDF.
- MobilePay/Dankort expected; creem support not verified.
- EU withdrawal-right consent needed at checkout.
- The report must not look like a DMI or Forsikring & Pension document.

**Would change the class**
- Green: a Danish keyword test or sold reports show people pay after a rejection, **and** a radar
  archive is in place (start saving DMI composites now).

Sources: see the Denmark doc. Key ones: https://forsikringsvejret.dk/ ·
https://www.dmi.dk/kontakt/spoergsmaal-og-svar/skybrud-lyn-og-torden ·
https://opendatadocs.dmi.govcloud.dk/Data/Radar_Data

---

## 🇳🇴 Norway — Green

**Verdict.** A storm is covered only at **≥ 20.8 m/s** (the Norsk Naturskadepool rule), and
disputes turn on station measurements and local topography. MET Norway's Frost API is open
(CC BY 4.0 / NLOD), with about 2,200 stations and lightning. No paid certificate or free insurer
lookup was found.

**Need**
- Storm damage is a natural peril, compensated through the state-backed pool via private insurers.
  The general threshold is 20.8 m/s, and **the gust is what counts in principle**.
  https://www.smartepenger.no/skadeforsikring/3241-naturskadeforsikring
- Below 20.8 m/s the pool does not apply. That is where "frustration" arises, according to a
  consumer site. https://www.bytt.no/forsikring/husforsikring/a-yenm/vindskade-pa-huset-slik-unngar-du-den-store-forsikringsfellen-etter-uveret
- Disputes go to Klagenemnda for naturskade and Finansklagenemnda (FinKN):
  - In FinKN-2018-884 the board used stations in the area and noted that wind "varies a lot
    locally because of topography".
  - In that case one board found storm "not made probable", and the other later found cover.
  - Measured evidence plus distance is exactly the point of contention.
  https://publisering.finkn.no/api/statements/openPDF/2018-884
- The state pool does **not** remove individual proof. It sets the threshold the proof must meet.
  Good for us.
- Incumbents: no MET Norway consumer certificate and no price found. MET does commissioned work
  ("oppdragsverksemd"), such as site wind assessments. Not verified: whether MET sells per-claim
  certificates, and at what price.
- Pool annual report: https://res.cloudinary.com/forsikringsdrift/image/upload/05-2026-Attachment-1-Annual-report-2025-for-Norwegian-Natural-Perils-Pool.pdf
  (claim counts not extracted here).

**Data** — Partial (strong on stations and lightning)
- Frost API: free client ID, about 2,200 stations, 10-minute to annual resolution, CC BY 4.0 /
  NLOD, lightning in UALF format (Nordics doc).
- Gusts are available. Not verified here: how deep the gust archive goes per station.
- No official events database. Hail is negligible.

**Sell** — OK
- No law restricting private weather documents was found. Not verified.
- Norwegian-language report needed. NOK pricing. Norway is in the EEA but outside the EU; creem
  as merchant of record should handle Norwegian VAT, but not verified.

**Would change the class**
- Gold: a check of FinKN/naturskade rulings shows complainants losing for lack of measurements,
  and Norwegian search terms show volume.
- Down: if insurers turn out to run a free lookup like Denmark's.

---

## 🇸🇪 Sweden — Yellow

**Verdict.** A clear 21 m/s threshold. Good CC BY 4.0 data. But SMHI already sells
meteorologist-signed weather certificates (väderintyg) to insurers through Försäkringsväder, and
these can be used in court.

**Need**
- Storm is normally **≥ 21 m/s** for home and villa cover (Konsumenternas Försäkringsbyrå,
  2020–2026). Trees falling on the house can be covered at lower wind.
  https://www.konsumenternas.se/arkiv---nyheter-bloggar-och-poddar/nyheter/2026/oktober/stormskador--sa-galler-forsakringarna/
- Storm deductible about SEK 1,500–3,000 (older article).
- Burden of proof under ARN (the consumer complaints board) practice: not verified.
- **Incumbent: SMHI Försäkringsväder**, sold to insurers:
  - Per-claim station lookups, radar and lightning.
  - Väderintyg written by a meteorologist, usable in court.
  - Tiers include 3 or 6 free certificates a year.
  - Orders go through SMHI customer service.
  - Price for private buyers: not found.
  https://www.smhi.se/professionella-tjanster/sakerhet-och-beredskap/smhi-forsakringsvader
- Our angle would be a consumer or contractor who wants their own evidence before arguing with
  an insurer that holds SMHI's certificate. That is a harder sell.

**Data** — Partial / near Full (Nordics doc)
- SMHI metobs API: no key, CC BY 4.0, quality-controlled archive.
- Lightning archive API.

**Sell** — OK
- No restriction found. Swedish language. SEK.

**Would change the class**
- Green: if SMHI does not sell väderintyg to private persons, or charges a high price with a slow
  turnaround. Ask SMHI customer service.

---

## 🇫🇮 Finland — Green (upgraded from the Nordics doc's "deprioritise")

**Verdict.** Insurers set their own storm thresholds (15–21 m/s, 10-minute mean) **measured at
the station nearest the loss**, and claims are refused on that basis. FMI data is CC BY 4.0,
including lightning and a radar archive. FMI's own address-level analysis is paid and billed
by the hour.

**Need**
- No common definition. Each insurer sets a threshold, mostly as a 10-minute mean, not gusts:
  - LähiTapiola and Turva: > 15 m/s.
  - Fennia: > 20 m/s.
  - FMI's meteorological storm: 21 m/s.
  - The source is FINE (the insurance and finance advisory board) via Yle, an article more than
    7 years old, so it may be outdated.
  https://yle.fi/a/3-10578796
- Turva's current home terms: a storm is a mean wind > 15 m/s **at the weather station nearest
  the loss site**. https://verkkouutiset.fi/a/myrskyvahinko-voi-jaada-korvaamatta-nama-ehdot-ratkaisevat
- Howden broker case studies:
  - Claims were refused on the nearest station's reading.
  - A housing company could not prove its residents' observations of stronger wind.
  - Another case was reopened after FMI data showed gusts of 19.3–22 m/s.
  - A flood case needed FMI's **paid, hourly-billed** address rainfall analysis, because the
    nearest gauge understated the rain.
  https://www.howdengroup.com/fi-fi/syysmyrsky-repi-kerrostalon-katon-irti ·
  https://www.howdengroup.com/fi-fi/vaarat-saatiedot-johtivat-vaaraan-paatokseen
- No state pool for storm.
- Incumbents: no free insurer lookup was found, and FMI's analysis is a paid manual job. This is
  the "slow, expensive official" pattern, which is a plus for us.
- Claim volumes: not found.

**Data** — Full-ish
- FMI open data: CC BY 4.0, WFS with no key, max 7 days per sub-daily request, so use batching
  (Nordics doc).
- Lightning: `fmi::observations::lightning` and NORDLIS, CC BY 4.0. https://confluence.ecmwf.int/x/eis_I
- Radar archive on AWS, CC BY 4.0.
- No events database or hail.

**Sell** — OK
- No restriction found. Euro (simple).
- Finnish language, with Swedish optional.
- The report must show the 10-minute mean as well as the gust, and name the nearest station,
  because that is what the policy terms test.

**Would change the class**
- Gold: Finnish keyword volume, or FINE rulings, confirm disputes are frequent; and a check
  shows FMI's open lightning archive goes back several years.

---

## 🇮🇸 Iceland — Red (for now)

**Verdict.** Iceland has the clearest licence of the eight. Market size is the problem. Wind
cover starts only at 28.5–30 m/s.

**Need**
- The state scheme (Náttúruhamfaratrygging Íslands) covers volcano, earthquake, landslide,
  avalanche and flood, **not wind**. https://www.althingi.is/lagas/nuna/1992055.html
- Wind falls under private policies:
  - Vörður: damage covered when wind exceeds **30 m/s** (storm-insurance page) or **28.5 m/s**
    (damage page). The two pages disagree.
  - https://www.vordur.is/en/insurance/business-insurance/storm-insurance ·
    https://www.vordur.is/en/damage/response-to-damage
- A measurable threshold exists, so proof matters. But the population is about 390,000.
- No demand evidence and no certificate price were found.

**Data** — Partial
- IMO terms: "no restrictions on the use of IMO data, neither for private nor commercial use",
  with credit to IMO and the download date. https://en.vedur.is/about-imo/the-web/conditions
- API declarations say CC BY 4.0; a third party says CC BY-SA. Confirm per dataset.
- api.vedur.is serves observations, including past and closed stations. It also includes Road
  Administration and Landsvirkjun stations, whose own terms were not checked.
- Lightning: very sparse. Not verified.

**Sell** — OK with a legal check
- The Weather Services Act 142/2004 defines "specialised weather services" for businesses and
  individuals. Article 11 lets the minister set rules by regulation. Not verified: whether any
  licence is required for private providers.
  https://www.althingi.is/lagas/157c/2004142.html
- Icelandic language. ISK.

**Would change the class**
- Yellow: only if there is evidence of paid demand (for example, contractors after a big storm).
  Cheap to add later because the licence is clean.

---

## 🇪🇪 Estonia — Yellow (low priority)

**Verdict.** A small market. The insurers' trade body uses 21 m/s as the line. The agency's own
paid analysis costs €28–56 per hour. The licence for hourly observations is not confirmed.

**Need**
- The Estonian Insurance Association says damage becomes likely above a **21 m/s average wind**.
  One in five homes is hit by storm once a decade. Storm claims average **over €1 million a
  year**, which is small. https://news.err.ee/997490/around-20-percent-of-estonian-residences-experience-storm-damage-per-decade
- Policy thresholds (kindlustustingimused) were not found.
- Incumbent: KAUR, the Environment Agency, which runs the weather service. Its paid
  meteorological data analysis is set in law at **€28–56 per hour**, under Regulation 7/2022,
  with a 2026 amendment pending. That is a slow, manual official route, a plus.
  https://www.riigikogu.ee/download/335b5b01-df67-43c2-af32-0e6c4292e2f8
- Non-life market about €383 million (2020; current figure not found).

**Data** — Partial
- ilmateenistus.ee: hourly XML of the latest observations, about 100 stations, no key.
- Verified historical data as CSV "from our website or by contacting customer service".
  https://www.ilmateenistus.ee/ilm/ilmavaatlused/vaatlusandmed/?lang=en
- Radar is published "without restrictions on use", by API and bulk download.
  https://keskkonnaportaal.ee/en/topics/remote-sensing/weather-radars
- Lightning: NORDLIS sensors in Estonia; 24,390 ground strikes in 2023.
- **Licence for station observations: not confirmed.** An older page asks for attribution to the
  agency.

**Sell** — OK
- Euro. Estonian language (Russian optional).
- No restriction found on private weather services. Not verified.

**Would change the class**
- Green: written confirmation of an open licence (or CC BY) for historical hourly observations,
  plus any sign of demand.
- Red: if historical hourly data is only available through paid customer service.

---

## 🇱🇻 Latvia — Red (for now)

**Verdict.** The data licence is the best in the Baltics: CC0 on data.gov.lv. But the open
feed keeps only 48 hours and a rolling 365-day archive from about 31–34 stations. There is no
demand evidence and claim volumes are small.

**Need**
- LVĢMC treats a **21 m/s gust** as a storm. Some policy terms define a storm as **> 15 m/s**,
  which is undated and may be outdated.
  https://lvportals.lv/skaidrojumi/243335-lai-vetra-neparsteidz-nesagatavotus-2012 ·
  https://lawinsider.com/lv/contracts/d1hdyg5LBl7
- A 2023 storm: €200,000 reserved for claims, about 75% of them home claims. That is small.
  https://lvportals.lv/dienaskartiba/355769-atlidzibas-par-nedelas-nogale-vetras-raditajiem-zaudejumiem-pirmdienas-rita-rezerveti-200-000-eiro-2023
- A 2025 investigation found policies sold that did not cover natural disasters.
  https://www.lsm.lv/raksts/zinas/ekonomika/15.05.2025-fiktivas-vetras-polises-vai-apdrosinataji-apzinati-nesarga-klientus-no-stihijam.a598957/
- LVĢMC certificate price: not found. The old 2005 price list was in lats.
- Non-life market about €378 million (2020).

**Data** — Weak for history, good licence
- data.gov.lv "Hidrometeoroloģiskie novērojumi": **CC0-1.0**, hourly, gusts included.
- Only 48 hours plus a 365-day archive in the open feed.
  https://data.gov.lv/dati/eng/dataset/hidrometeorologiskie-noverojumi
- The longer archive on LVĢMC's own site has no explicit open licence.
- Lightning: NORDLIS sensors exist, coverage via FMI open data not verified.

**Sell** — OK
- Euro. Latvian language. No restriction found. Not verified.

**Would change the class**
- If demand shows up, start archiving the CC0 feed now. In a year there would be enough history
  to sell. The cost is low.

---

## 🇱🇹 Lithuania — Yellow

**Verdict.** The largest Baltic market. A clean API with about 10 years of hourly data, including
gusts. The licence is contradictory: the website says "all rights reserved, no commercial use",
while third parties say the API is CC BY-SA 4.0.

**Need**
- The non-life market is **€1.34 billion** (2025); property premiums are €315 million and casco
  €304 million. https://viabaltica.fi/lithuania-insurance-market-up-9-in-2025/ ·
  https://www.lb.lt/en/news/the-insurance-market-grew-by-nearly-a-tenth-while-property-and-vehicle-insurance-is-still-more-common-than-health-insurance
- Official hazard levels: dangerous wind ≥ 15 m/s; "very strong" 24–33 m/s (28–33 m/s on the
  coast). Insurers' policy thresholds: not found.
  https://www.vle.lt/straipsnis/audra/ ·
  https://e-seimas.lrs.lt/rs/legalact/TAD/9cbe44a09ae811ef955ff95815eb5ce5/
- One of LHMT's functions is giving information to insurers about a claim on request. So
  insurers go to the met service directly. Price: not found.
  https://www.meteo.lt/app/uploads/2023/10/LHMT-ataskaita-2022.pdf
- No demand evidence from claimants was found.

**Data** — Partial
- api.meteo.lt: hourly observations from 18 main stations, with **about 10 years of history**
  (since about 2013). Parameters include wind gust and precipitation.
  https://www.meteo.lt/en/2023/11/ ·
  https://wetterdienst.readthedocs.io/en/latest/_sources/data/provider/lhmt/observation/hourly.md
- Lightning and radar archive: not verified. NORDLIS has sensors in Lithuania.

**Sell** — Constraints
- **Licence conflict:**
  - The meteo.lt copyright page says the site's information is "for personal use only, without
    the right to … use for commercial purposes", with written consent needed.
    https://www.meteo.lt/en/organization/copyright/
  - Integrators say the API data is CC BY-SA 4.0.
    https://github.com/openwatersio/stillwell/issues/268
  - Get written confirmation from lhmt@meteo.lt.
- If the data is CC BY-SA, the share-alike duty on derived data needs a legal read before
  selling PDFs.
- Lithuanian language. Euro.
- Hydrometeorological activity law: not found or checked.

**Would change the class**
- Green: written licence confirmation, plus Lithuanian search volume or claimant complaints.
- Red: if LHMT says commercial reuse needs a paid agreement.

---

## Legal flags across the region

- **No law restricting private weather reports was found in any of the eight.** Iceland's Act
  142/2004 and any Baltic hydrometeorology laws were not checked in full. Not verified.
- **Licence:**
  - Clear for commercial use: DK, NO, SE, FI, IS, LV.
  - Unclear: EE.
  - Contradictory: LT.
  - CC BY-SA (possible in LT, and per a third party in IS) adds share-alike duties.
- **Official-looking documents:** SMHI, FMI, KAUR and LHMT all sell or provide official analyses.
  Our report must never look like theirs (same rule as the Denmark doc).
- **EU/EEA consumer law** everywhere: consent to immediate delivery and waiver of the 14-day
  withdrawal right before payment.
- **Payments:** creem support for local methods (MobilePay, Vipps, Swish) and for ISK and NOK
  not verified. Card checkout probably works.

---

## Summary table

| Country | Need | Data | Sell | Proposed class | One-line reason |
|---|---|---|---|---|---|
| 🇫🇮 Finland | Med–High | Full | OK | **Green** | Insurers test 15–21 m/s at the *nearest station* and refuse on it; FMI CC BY 4.0 incl. lightning/radar; FMI's own analysis is paid by the hour. |
| 🇳🇴 Norway | Med–High | Partial | OK | **Green** | 20.8 m/s gust threshold for the natural-perils pool; disputes turn on local station readings; Frost CC BY 4.0, no incumbent found. |
| 🇩🇰 Denmark | Med | Partial | Constraints | **Yellow** | Real cloudburst gap after rejections, but free insurer lookup + DMI radar only 180 days back (existing docs). |
| 🇸🇪 Sweden | Low–Med | Full | OK | **Yellow** | 21 m/s rule and great data, but SMHI already sells court-usable signed certificates to insurers. |
| 🇱🇹 Lithuania | Med (largest Baltic) | Partial | Constraints | **Yellow** | 10 yrs hourly with gusts via API, but website says "no commercial use" vs CC BY-SA claims: get written licence. |
| 🇪🇪 Estonia | Low | Partial | OK | **Yellow** (low priority) | ~€1 m/yr storm claims; official analysis €28–56/h; station-data licence unconfirmed. |
| 🇱🇻 Latvia | Low | Weak (history) | OK | **Red** (for now) | CC0 data but only a 365-day rolling archive; tiny claim volumes; no demand evidence. Start archiving if ever needed. |
| 🇮🇸 Iceland | Low | Partial | OK (law not fully checked) | **Red** (for now) | Cleanest licence, but ~390k people, wind cover only at 28.5–30 m/s, no demand evidence. |
