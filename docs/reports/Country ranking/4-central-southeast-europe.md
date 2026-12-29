# Expansion check 4: Central and South-East Europe (2026-12-24)

Countries: Poland, Czechia, Slovakia, Hungary, Slovenia, Croatia, Romania, Bulgaria, Greece, Cyprus, Malta, Turkey.

## How this was done, and its limits

- Earlier repo reports cover none of these countries. I reuse only their method and two findings:
  - "International demand check.md": claim-shaped search terms ("hail report by address" and translations) are zero outside the US. Abroad, the entry term is "historical weather data".
  - "International expansion and data sources - Nordics.md" and "France - floods, drought, hail and lightning…": ESWD (Europe's severe weather report database) is non-commercial. We cannot use it as a free event source anywhere in Europe.
- **Direct page fetches were blocked** in this session (the network allow-list refused imgw.pl, chmi.cz, met.hu, shmu.sk and every other met service). All facts below come from web search summaries of the official pages, which I link. Anything I could not confirm is marked "not verified".
- Search volumes: DataForSEO via OpenSEO, Google monthly searches, one small call each for PL, CZ, HU.

## One rule that matters for all EU countries here

- EU Implementing Regulation 2023/138 (High-Value Datasets, HVD) has applied since June 2024. It lists "meteorological" as an HVD category. Public bodies must publish those datasets free, by API and bulk download, under CC BY 4.0 or something less restrictive. Source: [EUR-Lex 2023/138](https://eur-lex.europa.eu/eli/reg_impl/2023/138/oj), [data.europa.eu](https://data.europa.eu/en/news-events/news/high-value-datasets-what-has-changed-and-what-will-come-next).
- My reading of the annex (I could not open it, so the details are not verified): it covers station observations, validated climate data, weather warnings, radar data and model data. Lightning is not listed.
- In practice, compliance is uneven (see Poland and Croatia). HVD gives a legal basis for asking for a written commercial-use confirmation. It does not replace one.
- Turkey is not in the EU. HVD does not apply there.

## Search demand (claim-shaped terms vs history terms)

| Market | Term | Monthly searches |
|---|---|---|
| Czechia | archiv počasí | **2,400** |
| Czechia | historie počasí | 720 |
| Poland | archiwum pogody / pogoda archiwum | 720 / 390 |
| Poland | imgw dane archiwalne | 90 |
| Hungary | időjárás archívum | 210 |
| Hungary | jégkár (hail damage) / viharkár (storm damage) | 110 / 50 |
| PL, CZ, HU | "zaświadczenie imgw", "ekspertyza meteorologiczna", "potvrzení o počasí", "időjárási igazolás" and similar claim-certificate terms | **0 (below floor)** |

Same pattern as Germany/Spain: nobody searches for a claim certificate by name. But the history terms are large. Czechia's 2,400 is four times Germany's "historische wetterdaten" (590). Poland is about twice Germany.

---

## Poland

**Verdict:** Biggest market in the group, with a clear wind threshold that IMGW measurements decide. But the open-data licence is the problem. IMGW's own reported position is that only HVD data is CC BY 4.0, and the rest is non-commercial. **Yellow** until IMGW confirms in writing which hourly series we may use commercially.

### Need
- Home policies (OWU) define "huragan" by measured wind speed, set by IMGW. Common threshold 17.5 m/s (63 km/h). Warta uses 24 m/s, "confirmed by WARTA at IMGW". One PZU-style wording uses 24.5 m/s. If no IMGW opinion exists, the event is judged from the damage at and around the site. Sources: [UNIQA guide](https://www.uniqa.pl/porady-nieruchomosci/szkody-spowodowane-silnym-wiatrem-jak-zglosic-roszczenie-do-ubezpieczyciela-szkode-w-nieruchomosci-jak-dziala-ubezpieczenie-domu-od-wiatru/), [UNIQA huragan](https://www.uniqa.pl/porady-nieruchomosci/jakie-szkody-pokrywa-ubezpieczenie-od-huraganu-kiedy-mozesz-liczyc-na-odszkodowanie-z-ubezpieczenia-nieruchomosci/), [Warta WU](https://www.warta.pl/documents/bancassurance_i_affinity/WARTA_WU_ruchomosci_dla_klientow_spolek_celowych_powolanych_przez_PFR_Nieruchomosci_S.A..pdf), [Pocztowy OWU](https://www.pocztowy.pl/pdf/ubezpieczenia/owu_nieruchomosci.pdf).
- A municipal tender answer says insurers set wind speed at the site "using IMGW data or other accredited bodies". So often **the insurer itself fetches IMGW data**. The policyholder's need appears when the nearest station is far away, or the insurer refuses. [Tender answer](https://bip-v1-files.idcom-jst.pl/sites/46837/wiadomosci/400968/files/odpowiedzi_dla_wykonawcow_zestaw_3.pdf).
- Perils: windstorms (several "wichury" a year), hail, cloudbursts, the September 2024 flood. Weather events cost about PLN 970 m in 2021, against PLN 289 m five years earlier. Nat-cat and other property claims paid in Q1 2025 were PLN 1.3 bn, up 43% year on year. 2024 flood claims were PLN 2.1 bn. Sources: [xyz.pl summary of PIU/Warta data](https://xyz.pl/polisa-nie-wystarczy-jak-zmiany-klimatu-zmieniaja-rynek-ubezpieczen/), [bank.pl PIU 2025](https://bank.pl/polska-izba-ubezpieczen-ocenia-stan-rynku-ubezpieczeniowego-w-2025-roku/), [PAP on KNF report](https://www.pap.pl/aktualnosci/najdrozsza-katastrofa-naturalna-od-lat-raport-knf-po-powodzi-z-2024-roku).
- Penetration: only about 60% of single-family houses were insured in 2018 (PIU figure cited by the Financial Ombudsman). [Rzecznik Finansowy webinar](https://rf.gov.pl/wp-content/uploads/2024/04/Odszkodowania_po_wichurach_i_powodziach_www.pdf).
- No state nat-cat pool for homes. Flood and wind are in ordinary private home policies.
- Who sells proof today: IMGW-PIB through a paid "Bank Danych" shop (data from 2002) and on request under its data regulations. Fees are "no more than direct costs", quoted case by case. No public price list for a single-site certificate was found. The 100–300 PLN figure in the hint is **not verified**. Sources: [IMGW Bank Danych](https://archiwum.imgw.pl/wydarzenia/bank-danych-imgw-pib-sklep-z-produktami-meteo-hydro-i-klimatycznymi), [di.com.pl on IMGW pricing](https://di.com.pl/dane-imgw-nie-dostaniemy-ich-darmo-a-ceny-bywaja-zaporowe-46012).
- No private instant PDF seller was found, and no free insurer-run lookup. No priced "ekspertyza meteo" firm was found either (not verified that none exist).
- The Supreme Court line, as summarised by the Financial Ombudsman: the insurer must pay for a private opinion if it was needed to get a correct payout. That helps a paid report in a dispute. Source: [prawo.pl](https://www.prawo.pl/biznes/odszkodowanie-za-wypadek-kto-pokrywa-koszty-opinii-eksperta-w,467168.html) (the ruling concerns motor claims).

### Data
- Portal: danepubliczne.imgw.pl. Synoptic, climate and precipitation station data, plus 10-minute telemetry from automatic stations (not validated). Warnings archive in monthly zip files.
- Licence: the regulations require citing IMGW-PIB. The commercial position is unclear:
  - Third-party reading of § 5: free for private use, and for any use for HVD datasets. Other business use needs an agreement with IMGW (biznes@imgw.pl).
  - wetterdienst PR #3792 (Nov 2026) reports IMGW's answer: HVD data is CC BY 4.0, **all other data CC BY-NC-ND 4.0** (non-commercial, no derivatives). An earlier PR noted IMGW had not declared which datasets are HVD.
  - Sources: [IMGW regulamin](https://danepubliczne.imgw.pl/docs/regulamin_udostepniania_danych.pdf), [wetterdienst PR 3792](https://github.com/earthobservations/wetterdienst/pull/3792), [PR 3178](https://github.com/earthobservations/wetterdienst/pull/3178), [Fibric summary](https://www.fibric.io/integrations/c/sg-imgw-public-data).
- Gusts: not verified whether the public hourly synop files carry gusts.
- Events: no official storm-events database found. Hail: no open radar hail product found. Lightning (PERUN network): not found as open data. Radar archive: not verified.
- **Score: Partial, with a licence risk.**

### Sell
- No law found that limits who may publish historical weather information. IMGW's role is defined in the Water Law (Prawo wodne). A 2016 Senate document called commercial use of IMGW data a "grey zone". [Senate document](https://www.senat.gov.pl/gfx/senat/userfiles/_public/k9/dokumenty/konsultacje_ustawy/078/078_skp.pdf).
- PLN pricing and a Polish-language site are needed. creem: Poland is EU, so no issue expected.
- Insurer acceptance of a private report: not verified. The policy wordings name IMGW, so the report must clearly show IMGW-measured values and name each station.

**Class: Yellow.** It turns Green if IMGW confirms in writing that the synop/telemetry observations we use are HVD under CC BY 4.0, or if the Bank Danych terms allow redistribution at no cost. It turns Red if IMGW says commercial use needs a paid agreement.

---

## Czechia

**Verdict:** The best mix in the group. Open CC BY 4.0 data at 10-minute and hourly resolution, a measurable 75 km/h storm threshold "at the place of loss", and the largest history-search demand found in any European market so far. The risk: ČHMÚ also serves insurers directly. **Green.**

### Need
- Typical home wording: "vichřice" = wind of at least 75 km/h at the place of loss. If the speed cannot be established, the insured must show other circumstances, so the **burden is partly on the policyholder**. Sources: [Renomia broker note](https://www.renomia.cz/files/tornado-a-pojisteni-majetku-update.pdf), [lawinsider CZ wording](https://lawinsider.com/cs/contracts/35bQD584ko5).
- Perils: windstorms, hail, cloudbursts, tornado (South Moravia, June 2021), floods (2024).
- No state pool. Floods and storms are in private property policies.
- Who sells proof: ČHMÚ sells "posudky a oficiální vyjádření" (expert opinions and official statements) for insurers and courts, based on station data and radar. No price or turnaround found. Raw station data was reported at about €3 per station-day in an older article. Sources: [ČHMÚ posudky](https://en.chmi.cz/web/chmi.cz/o-chmu/produkty-a-sluzby/posudky-a-oficialni-vyjadreni), [iRozhlas](https://www.irozhlas.cz/zpravy-domov/data-statni-spravy-otevrena-data-chmu_1809140600_hm).
- **Minus:** since 2023, ČHMÚ has offered insurers an application for checking weather on claims (ČSOB Pojišťovna was an early user). Insurers that use it may need less proof from customers. Not a free public lookup like Denmark's. Sources: [ČHMÚ news 2025](https://www.chmi.cz/o-chmu/aktuality/2025/efektivnejsi-vyrizovani-pojistnych-udalosti-diky-chmu), [e15](https://www.e15.cz/finexpert/pojisteni/csob-pojistovna-zjednodusuje-setreni-pojistnych-udalosti-1424807), [Měšec](https://www.mesec.cz/aktuality/csob-pojistovna-slibuje-rychlejsi-vyplatu-pojistneho-plneni-diky-analyze-pocasi/).
- No private instant PDF seller found.
- Search: "archiv počasí" 2,400 a month, "historie počasí" 720. Claim-certificate terms: 0.

### Data
- opendata.chmi.cz: station observations at 10-minute, hourly, daily and monthly resolution, CSV, no login. [wetterdienst CHMI](https://wetterdienst.readthedocs.io/en/latest/_sources/data/provider/chmi/index.md).
- Licence: ČHMÚ states CC BY 4.0. Its terms of use reportedly add: credit ČHMÚ, **do not suggest the product is official or endorsed**, no ČHMÚ logo, do not change the meaning of the data, **no use for warnings or crisis-management products**, and no excessive automated downloads. Sources: [ČHMÚ: how may I use the open data](https://www.chmi.cz/-/jak-mohu-pou%C5%BE%C3%ADvat-otev%C5%99en%C3%A1-data-%C4%8Dhm%C3%BA-), [GitHub summary of the terms](https://github.com/JerryWoof/MeteoVerdict/pull/5).
- Gusts in the 10-minute/hourly files: likely, not verified.
- Events/hail/lightning: no official events database found. ČHMÚ's radar and lightning products are sold under paid contracts, outside the open licence. [Placené služby](https://data.samecdigital.com/zdroj/chmu-placene-sluzby/). Radar archive in open data: not verified.
- **Score: Partial (strong station data, gaps in hail and lightning).**

### Sell
- No law found restricting private historical weather reports.
- The "no warnings product" clause means the Czech page must not republish ČHMÚ warnings as our own product. MeteoAlarm already covers Czechia, which fits the founder's /warnings exception, but its terms need a separate check.
- The report must say it is not an official ČHMÚ document.
- Czech-language site, CZK pricing. EU: no creem issue expected.

**Class: Green.** It turns Gold if insurers turn out to ask customers for weather proof, or if ČHMÚ's posudek is slow and costs well above ~CZK 500. That needs one email to ČHMÚ (klima@chmi.cz) and a check of 2–3 insurers' claim pages. It falls back to Yellow if most large insurers use the ČHMÚ insurer app.

---

## Hungary

**Verdict:** Clear measurable threshold (15 m/s, 54 km/h) and insurers rely on official measurements. But the open-data terms ban changes to data without written consent. **Yellow.**

### Need
- Common wording: wind of at least 15 m/s (54 km/h) causing damage. The insurer judges it "using data measured and authenticated by an independent meteorological service". [lawinsider HU clause](https://www.lawinsider.com/hu/clause/vihar), [VG](https://www.vg.hu/hirdetes/2020/05/lakasbiztositas-es-viharkar-ezekrol-mindenkepp-tudnia-kell), [Bank360: insurers do not pay every storm claim](https://bank360.hu/blog/nem-minden-viharkarra-fizet-a-biztosito).
- Perils: windstorms and hail (jégkár 110 searches a month).
- No state pool for storms (not verified for Hungary's small agricultural damage scheme).
- Who sells proof: HungaroMet (successor of OMSZ since 1 Jan 2024, now a nonprofit company). Price and turnaround not found.

### Data
- odp.met.hu open data server: 10-minute to century station series. [climateexplorer](https://climateexplorer.app/explorers/hungaromet/).
- Licence conflict: HungaroMet's 2024 EMS abstract says CC BY-SA. The portal's General Terms say the data may be used freely **only without modification**, and any change needs prior written consent. Citation examples for "averaged" values suggest some derived uses are expected. Sources: [ODP General Terms](https://odp.met.hu/ODP_General_Terms_of_Use.pdf), [EMS2024 abstract](https://meetingorganizer.copernicus.org/EMS2024/EMS2024-1149.html), [wetterdienst issue 4803](https://github.com/earthobservations/wetterdienst/issues/4803).
- HungaroMet is now a company. Whether HVD obligations bind it as a "public undertaking" is not verified.
- Events/hail/lightning open: not found.
- **Score: Partial, with a licence risk.**

### Sell
- No law found restricting private reports. Hungarian language, HUF pricing.

**Class: Yellow.** It turns Green with a written OK from service@met.hu that showing unchanged station values with distance and bearing is allowed for a paid report.

---

## Slovakia

**Verdict:** Clean CC BY 4.0 data. Small market (5.4 m people). Probably the same 75 km/h "víchrica" idea as Czechia (not verified). **Green as an add-on to Czechia, not on its own.**

- Need: not researched in depth. Wording and certificate prices not verified.
- Data: opendata.shmu.sk README says weather and climate data are free, with no registration, under **CC BY 4.0**. A Windy forum post claims a wider public-domain release from 30 June 2025 (not verified). Sources: [SHMÚ README](https://opendata.shmu.sk/README.txt), [wetterdienst issue 4804](https://github.com/earthobservations/wetterdienst/issues/4804), [Windy](https://community.windy.com/topic/40777/shmu-model-aladin-and-other-data). Resolution, gusts and history depth: not verified. **Score: Partial.**
- Sell: no blocker found. Slovaks read Czech, but a Slovak page and EUR pricing are better.

---

## Slovenia

**Verdict:** Good open archive (all stations since 1955). Hail is a major peril. Very small market (2.1 m). **Yellow (small, demand not checked).**

- Data: ARSO says its information is free to reuse with credit "ARSO", under Article 14 of the national weather service law. Several ARSO datasets on podatki.gov.si are CC BY 4.0, including synoptic station measurements and observations. Others have no licence stated. Sources: [ARSO copyright](https://meteo.arso.gov.si/uploads/meteo/help/sl/copyright.html), [podatki.gov.si synoptic stations](https://podatki.gov.si/dataset/podatki-o-meritvah-in-opazovanjih-vremena-na-sinopticnih-postajah/resource/efd21600-8a37-4106-ad82-5bef7adb4fec), [arso-meteo-dl](https://github.com/ZeevoX/arso-meteo-dl) (no bulk export; the API was reverse-engineered). **Score: Partial.**
- Need: ARSO sells services under a price list ("Cenik lastne dejavnosti ARSO"). Insurer wording and demand were not researched. [ARSO order form](https://www.gov.si/assets/organi-v-sestavi/ARSO/O-Agenciji/Narocilo-storitve-pravna-oseba.pdf).
- Sell: no blocker found.

---

## Weaker countries (brief)

| Country | Need | Data | Sell / legal | Class |
|---|---|---|---|---|
| **Croatia** | Not researched in depth. Hail and Adriatic bora wind are real perils. | DHMZ: basic data free, **other data charged**. The national registry lists a fee, **no redistribution** and a citation duty. One third-party project cites the Croatian Open Licence. HVD compliance not verified. [DHMZ catalogue (2021)](https://webcf.waybackmachine.org/web/20210728114741/https://klima.hr/razno/katalog_i_cjenikDHMZ.pdf), [NIPP registry](https://registri.nipp.hr/tcpdf/print/izvor_javno.php?id=86) | No legal blocker found | **Red** for now. Weak data. |
| **Romania** | The PAID pool (compulsory home cover) covers earthquake, flood and landslide only, not storm or hail. Optional cover for those is thin (not verified). | ANM: no open hourly data found. Its tariffs are set by its board. | Law 139/2000 makes meteorology a national-interest and defence/security activity. Wikipedia says ANM has a legal monopoly on forecasting (not verified, and we do not forecast). [Law 139/2000](https://legeaz.net/legea-139-2000-activitatea-meteorologie/), [Law 281/2015](https://legeaz.net/monitorul-oficial-863-2015/legea-281-2015) | **Red.** No open data, plus a legal grey zone. |
| **Bulgaria** | NIMH issues paid documents on hail and heavy snow "for insurers and courts", which is a sign of demand. [NIMH services](https://www.meteo.bg/meteo/en/node/59) | No open hourly data found. NIMH sells point data through its market unit. | No blocker found | **Red.** Data is not open. Recheck when NIMH meets HVD. |
| **Greece** | Owners are told to get a certificate of weather phenomena from EMY (HNMS) for car and home claims, which shows demand. [nextdeal.gr](https://nextdeal.gr/epikairotita/aytokinito/125172/pos-i-emy-empleketai-stin-apozimiosi-ton-aytokiniton-sas) | HNMS: no open data licence found. The NOA/meteo.gr network (584 stations, 10-minute) needs a **purpose-limited data agreement**. [NOA agreement](https://www.iersd.noa.gr/2025/agreement_EN.docx) | No blocker found | **Red.** Demand exists but there is no open data. Recheck HNMS's HVD compliance. |
| **Cyprus** | Tiny market. Not researched. | Department of Meteorology: about 40 climate stations and 18 automatic stations (2005 figure). No open data found. | — | **Red.** |
| **Malta** | Tiny market. | The Met Office is run by Malta International Airport plc, a listed company. Its data is probably not public-sector open data. | — | **Red.** |
| **Turkey** | DASK (compulsory) covers earthquake only. Storm and hail sit in private policies. | MGM **sells** data under a 2026 price list (Law 3254, Article 22). No open licence. [MGM price pages](https://mgm.gov.tr/site/urunler.aspx?u=tum) | Outside the EU, so no HVD. The law, renamed "Law on Meteorological Services", gives MGM responsibility for all meteorological activities. Rules for private providers not verified. Lira volatility. creem: Turkey's status on the unsupported list not verified. [creem countries](https://docs.creem.io/merchant-of-record/supported-countries) | **Red.** Paid data breaks the founder's rule. |

---

## Summary table

| Country | Need | Data | Sell | Proposed class | One-line reason |
|---|---|---|---|---|---|
| Czechia | Med | Partial | OK | **Green** | CC BY 4.0 10-minute/hourly data, 75 km/h at-site threshold, "archiv počasí" 2,400/month. Watch the ČHMÚ insurer app. |
| Poland | Med–High | Partial (licence risk) | Constraints | **Yellow** | Biggest market, IMGW-measured thresholds. IMGW reportedly says non-HVD data is non-commercial (CC BY-NC-ND). |
| Hungary | Med | Partial (licence risk) | Constraints | **Yellow** | 54 km/h threshold judged on official data. Terms ban modifying data without consent. |
| Slovakia | Low–Med (not verified) | Partial | OK | **Green (add-on to CZ)** | Clean CC BY 4.0, but too small to go first. |
| Slovenia | Low–Med (not verified) | Partial | OK | **Yellow** | Good archive, CC BY 4.0 on key datasets, tiny market. |
| Croatia | Med (not verified) | Weak | OK | **Red** | DHMZ charges for data and limits redistribution. |
| Romania | Low | Weak | Constraints | **Red** | No open data. Pool covers quake/flood only. Law 139/2000 treats meteorology as a state security activity. |
| Bulgaria | Med | Weak | OK | **Red** | NIMH sells claim documents, which shows demand, but its data is not open. |
| Greece | Med | Weak | OK | **Red** | Claims need an EMY certificate, but there is no open data licence. |
| Cyprus | Low | Weak | OK | **Red** | Tiny, no open data found. |
| Malta | Low | None | OK | **Red** | Tiny, and the met office belongs to an airport company. |
| Turkey | Med (not verified) | None (paid) | Constraints | **Red** | MGM sells data, no HVD, currency and creem risk. |

**No Gold in this group.** The most useful next actions are two emails. (1) Ask ČHMÚ the price and turnaround of a claim posudek, and confirm that CC BY 4.0 covers a paid report. (2) Ask IMGW (biznes@imgw.pl) which synop/telemetry datasets are HVD under CC BY 4.0.
