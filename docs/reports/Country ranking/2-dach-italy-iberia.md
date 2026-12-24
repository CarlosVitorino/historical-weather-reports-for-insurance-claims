# Expansion check: Germany, Austria, Switzerland, Italy, Spain, Portugal

Desk research, 24 December 2026. Three questions per country: is there a need, is there open
government data we may use commercially, and can we sell there.

**How this was done, and its limits**
- I started from the repository reports: `International demand check.md` (search volumes) and
  `Other markets - social demand hunt.md` (competitor map). I say where I rely on them.
- This session could not open official pages directly. dwd.de, opendata.dwd.de, geosphere.at,
  data.hub.geosphere.at and opendatadocs.meteoswiss.ch were all blocked by the network settings.
  So most facts come from web-search extracts of official pages, not from reading the full pages.
  Before any build, re-check each licence on the official page.
- "Not verified" means I looked and could not confirm it.

---

## Germany

**Verdict.** There is a real proof burden: storm cover starts at wind force 8, and the policyholder must prove it.
The DWD data is open under CC BY 4.0 and strong for stations and radar. Lightning and hail are not open.
Nobody sells an instant product. All sellers work on quotes. Search demand is small but real.

### Need
- Perils: storm and hail cause most claims. In 2025 storm and hail caused about €1 bn of insured
  building/contents losses across about 479,000 claims. "Elementar" perils (cloudburst, flood) added about €400 m
  across 88,000 claims. Car insurers paid €650 m for natural perils (2024: about €1.2 bn). 2025 was a quiet year.
  [cash-online](https://www.cash-online.de/a/naturgefahren-bei-14-milliarden-euro-warum-ein-ruhiges-schadenjahr-truegerisch-sein-kann-717416/),
  [autohaus.de](https://www.autohaus.de/nachrichten/schadenbusiness/gdv-naturgefahrenbilanz-2025-deutlich-weniger-schaeden-durch-wetterextreme-3755273)
- Threshold: in almost all German terms (VGB, VHB, AKB) storm cover starts at wind force 8 (about 62 km/h).
  Some newer tariffs start at force 7.
  [ADAC](https://www.adac.de/produkte/versicherungen/ratgeber/sturmschaden/), [R+V](https://www.ruv.de/service/schadenabc/unwetter/weiteren-schaden-verhindern)
- Burden of proof: the policyholder carries it. ADAC names a DWD query as the first evidence, and says the
  distance to the nearest station is the usual problem with local storms. That is exactly the gap our
  distance-and-bearing report addresses. Courts are strict. OLG Naumburg 4 U 79/12 held that "probably force 8"
  is not proof. OLG Nürnberg 8 U 775/24 gave car owners no easing of the burden.
  [iww.de](https://www.iww.de/vk/sachwertversicherung/sturm-und-hagelversicherung-das-muessen-sie-beim-nachweis-eines-bedingungsgemaessen-sturmschadens-beachten-f74059),
  [gesetze-bayern.de](https://www.gesetze-bayern.de/Content/Pdf/Y-300-Z-BECKRS-B-2024-N-14392?all=True)
- No state nat-cat pool. About half of buildings lack "Elementar" cover (GDV, via cash-online above).
- Who sells proof today:
  - DWD "Wetterauskunft/Wettergutachten": paid, and priced by quote after a web form. In a 2020 letter (FOI release),
    DWD quoted €1,000–1,200 for a one-day hail expert report, with a turnaround of at least 12 months.
    [wetterdienst.de page](https://www.wetterdienst.de/Service/Wetterauskunft/),
    [FragDenStaat PDF](https://media.frag-den-staat.de/files/foi/480976/0596-2020Hr.NAMEErkelenzHagelAntwortII_mU.pdf)
  - Private firms, all priced by quote: MeteoRisk (Q.met / wetter.net) delivers a PDF by e-mail and says it can be used in court.
    WetterWelt, wettergutachten.com, MeteoIQ and Ubimet's insurer portal (CIS) are also active.
    [wetter.net](https://www.wetter.net/wetter-news/unwetterschaden-belegen-wetterauskunft-fuer-versicherung),
    [Ubimet CIS](https://www.ubimet.com/wp-content/uploads/2020/01/CIS_DE_Web.pdf)
  - No free insurer-run lookup like Denmark's was found. No instant fixed-price PDF was found. This matches the repo hunt.
- Search demand (repo report): `historische wetterdaten` 590/month (KD 16), `wettergutachten` 20, `hagelgutachten` 10
  at a €11 CPC. It is the best of the six countries, but small.

### Data
- Licence: DWD open data (CDC) is under **CC BY 4.0**. Attribution: "Quelle: Deutscher Wetterdienst" for unchanged data,
  "Datenbasis: Deutscher Wetterdienst, eigene Bearbeitung" for changed data. One rule needs care: if you change an
  official warning, you must remove the DWD attribution.
  [Terms of use PDF](https://opendata.dwd.de:443/climate_environment/CDC/Terms_of_use.pdf),
  [Nutzungsbedingungen](https://opendata.dwd.de/climate_environment/CDC/Nutzungsbedingungen_German.pdf),
  [attribution templates (third-party copy)](https://raw.githubusercontent.com/maschinenlesbar-org/dwd-cli/HEAD/DATA_LICENSE.md)
- Stations: 10-minute and hourly files per station (wind, gusts / "extreme_wind", precipitation, temperature).
  There are "historical" (quality-checked) and "recent" files. A 2020 document gives about 400 active climate stations.
  Gust series mostly start in the 1990s. The current station count is not verified.
  [Liesmich CDC](https://opendata.dwd.de/climate_environment/CDC/Liesmich_intro_CDC-FTP.pdf),
  [wetterdienst docs](https://wetterdienst.readthedocs.io/en/latest/data/provider/dwd/observation/)
- Radar rainfall: the RADOLAN archive runs from 2005 and RADKLIM from 2001, both 1 km and open.
  [RADKLIM DOI page](https://opendata.dwd.de/climate_environment/CDC/help/landing_pages/doi_landingpage_RADKLIM_RW_V2016.003-en.html)
- Lightning: only a **monthly** 0.05° grid of strike counts (LINET, from 2007) is open. There is no open strike-level archive.
  Strike data is commercial (BLIDS, now owned by ALDIS/OVE).
  [DWD lightning grid](https://opendata.dwd.de/climate_environment/CDC/grids_europe/monthly/lightning/DESCRIPTION_1c266171-e0fe-446e-b88c-43a508d900ad_en.pdf),
  [OVE press release](https://www.ove.at/fileadmin/userdaten/docs/presseinfos/PA_OVE_ALDIS_%C3%9Cbernahme_BLIDS.pdf)
- Hail: no open DWD hail radar product or hail-report database was found (not verified). ESSL/ESWD is not a government source.
- Warnings: current warnings are open (DWD Geoserver). A historical warnings archive is **not verified**. MeteoAlarm is already used on /warnings.
- Storm-event database: no official one, like NCEI Storm Events, was found.
- **Score: Partial.** Stations, gusts and radar rain are excellent. Hail, lightning and events are missing.

### Can we sell
- No German law licensing private weather services was found. Private Gutachten firms operate openly (not verified in statute).
- Do not call the product a "Gutachten" or "amtlich". Those words imply an expert or official document, and the
  unfair-competition law (UWG) sanctions misleading claims. Call it a "Wetterbericht / Wetterdaten-Nachweis".
- EU digital-content withdrawal-right consent, an Impressum, and German-language terms are needed. creem.io acts as merchant of record for EU VAT (repo assumption).
- Acceptance: DWD data is the standard evidence. A report that names DWD stations should be accepted as "Indiz" (supporting evidence), not as an expert opinion.

**Proposed class: GREEN.** What would make it Gold: an open hail or lightning source (e.g. EUMETSAT MTG lightning imager,
whose licence and the founder's "own national source" rule both need checking), or proof that buyers pay (a test page
on `historische wetterdaten`).

---

## Austria

**Verdict.** There is a clear storm threshold (60 km/h). The standard terms make GeoSphere Austria's information the
"decisive" source, so insurers go straight to GeoSphere. The data is open under CC BY 4.0. The market is small. It is
cheap to add after Germany because it uses the same language and code shape.

### Need
- Perils: hail, storm, floods. 2024 was a record year (storm Anett / September floods, VVO expected €600–700 m).
  Wiener Städtische alone recorded €227 m of weather losses in 2024.
  [Wiener Städtische PDF](https://wienerstaedtische.at/fileadmin/user_upload/Dokumente/Unternehmen/Presse/Pressemeldungen/2025/02_Naturkatastrophen-Bilanz.pdf),
  [salzburg24](https://www.salzburg24.at/news/oesterreich/unwetter-rekordschaeden-von-bis-zu-700-millionen-euro-erwartet-art-280167)
- Threshold: standard storm terms (ÖAStB 2013/2024) define storm as wind of more than 60 km/h at the insured location.
  **"The information from GeoSphere Austria is decisive"** for that speed.
  [ÖAStB 2024](https://versich.at/fileadmin/import/pdf/astb2024.pdf),
  [Zurich IPID](https://edge.sitecorecloud.io/zurichinsurf8c0-zwpshared-prod-d824/media/project/zurich-headless/zurich-austria/docs/eigenheimversicherung/ipids/ipid-sturm-versicherung.pdf)
- GeoSphere's own offers: expert reports on past weather "from about €150 net". There is also an "Expert-Portal" for insurers and experts with a
  storm query by address and date (hourly max gust plus a storm indicator, as a PDF). Its price is on request.
  [GeoSphere expertise](https://geosphere.at/en/data/services/expertise-on-past-weather),
  [Expert-Portal](https://geosphere.at/en/data/services/expert-portal) (pages not opened, search extracts only)
- No state nat-cat pool for homes (Katastrophenfonds pays limited public aid; not checked in detail).
- No instant private product found. The repo hunt found the same for DACH.

### Data
- Licence: GeoSphere Data Hub datasets are listed as **CC BY 4.0** (e.g. `klima-v2-10min`).
  [Data Hub dataset](https://data.hub.geosphere.at/en/dataset/klima-v2-10min)
- Stations: 10-minute data since 1992, about 260 stations (mostly TAWES), quality-checked since 2006. Access via API and bulk download.
  Gusts are included (not verified field by field).
- Gridded analysis (INCA) is on the Data Hub. The licence of the archive is not verified.
- Lightning: ALDIS (OVE, a private association company) is commercial. Not open.
  [ALDIS](https://Www.Wikipedia.org/wiki/Austrian_Lightning_Detection_%26_Information_System)
- Hail: no open hail product found (not verified). Warnings archive: not verified.
- **Score: Partial.**

### Can we sell
- No licensing law found. GeoSphere's separate terms (AGB) for its commercial products forbid resale, but these cover
  forecast products, not the Data Hub. Still to check.
- Constraint: our report would rest on the same GeoSphere data that the policy calls decisive. That is good for
  credibility, but the insurer can query it itself. Our buyer is the policyholder who wants to check or contest.

**Proposed class: YELLOW.** Constraints: GeoSphere is the contractually decisive source and already sells to insurers.
The market is small (9 m people). What would change it: run it as a cheap add-on once Germany is live, and test demand.

---

## Switzerland

**Verdict.** The data is now excellent and open (OGD since 2025, CC BY 4.0), including radar hail.
But in most cantons the state building insurer handles storm and hail itself. Car hail is assessed at insurer "drive-ins".
So individual proof is needed less often.

### Need
- Perils: hail dominates, mostly on cars. One late-summer hail/storm event cost private insurers nearly CHF 1 bn and damaged
  over 100,000 vehicles (year not visible in the extract). AXA: CHF 132 m of storm losses in 2024, and 292/239/143 m in 2021–23.
  [SRF](https://www.srf.ch/news/schweiz/im-schweizer-mittelland-privatversicherte-hagelschaeden-im-milliardenbereich),
  [AXA](https://www.axa.ch/de/ueber-axa/medien/medienmitteilungen/aktuelle-medienmitteilungen/2025/20250604-unwetterstatistik.html)
- Thresholds: the private-insurer nat-cat terms say storm = at least 75 km/h. Cantonal building insurers use a 10-minute mean of
  63 km/h or gusts of 100 km/h (sources differ). The burden is on the insured. MeteoSwiss data is used in disputes,
  and station distance is the problem.
  [comparis](https://www.comparis.ch/hausrat-versicherung/schaden/sturm-schaden-versicherung),
  [Obergericht SH](https://obergerichtsentscheide.sh.ch/CMS/get/file/a31cacd4-97da-4f63-baaf-9532142f47da),
  [Beobachter](https://www.beobachter.ch/geld/versicherungen/wann-die-versicherung-fur-sturm-schaden-aufkommt-165478)
- State schemes: building insurance is compulsory, and in about 19 cantons it is a cantonal monopoly insurer that settles
  storm and hail itself (the count of cantons was not re-verified). For contents and cars, private insurers run a uniform nat-cat pool.
  Car hail is assessed by scanning at insurer "hail drive-ins".
  [Helvetia drive-in](https://www.helvetia.com/ch/web/de/privatkunden/ratgeber/unterwegs/helvetia-hagel-drive-in.html),
  [SRF drive-ins](https://www.srf.ch/news/schweiz/totalschaden-oder-nicht-hagel-drive-ins-von-versicherungen-scannen-beulen-von-autos)
- Sellers: MeteoNews, Meteotest and MeteoIQ do expert reports by quote. No instant product found. MeteoSwiss certificate price not found.

### Data
- Licence: MeteoSwiss OGD is under **CC BY 4.0**. Commercial use is explicitly allowed. Credit "Source: MeteoSwiss".
  Released in stages since May 2025.
  [terms of use](https://opendatadocs.meteoswiss.ch/general/terms-of-use),
  [press release](https://www.meteoswiss.admin.ch/about-us/media/press-releases/2025/weather-and-climate-data-freely-available.html)
- Stations: automatic network, every 10 minutes, hourly and daily, with file download plus a STAC API. Gust fields and
  how far back the files go are not verified.
- Hail: radar **POH and MESHS** are open, but the STAC collection holds only the **last 14 days**. The archive is "on request".
  Products run only from 1 April to 30 September. Hail climatology grids are open.
  [hail products](https://opendatadocs.meteoswiss.ch/d-radar-data/d3-hail-radar-products),
  [STAC](https://data.geo.admin.ch/api/stac/v1/collections/ch.meteoschweiz.ogd-radar-hail)
- Lightning: not found in OGD (not verified). Warnings archive: not verified.
- **Score: Full-minus.** It is Full if we archive POH/MESHS daily from now on, or get the archive.

### Can we sell
- No law found restricting private weather reports. Not in the EU: Swiss VAT applies to foreign digital sellers above
  CHF 100k worldwide turnover. Whether creem.io covers Swiss VAT is **not verified**.
- Languages: German, French and Italian.

**Proposed class: YELLOW.** Constraints: cantonal monopoly insurers and hail drive-ins reduce the need for proof.
The hail archive is only 14 days unless MeteoSwiss supplies it. Check creem.io for Swiss VAT.
What would change it: proof that private-insured storm/contents claims get disputed, plus the hail archive.
Then it becomes Green, because the data quality is the best in this group.

---

## Italy

**Verdict.** There is real demand around car hail: insurers ask for a "bulletin from the nearest observatory", and small
firms sell hail certificates by quote. But there is no single open national station dataset. The Air Force data is sold,
and the regions each have their own licences. Home insurance penetration is very low.

### Need
- Perils: hail is the top climate peril for insurers. In 2023 it took over 60% of climate premiums and over 70% of claim costs
  (IVASS, via press). Hail cover on cars is an optional "eventi atmosferici" add-on costing about €150–200 a year.
  [quotidianomotori](https://www.quotidianomotori.com/automobili/grandine-auto-garanzia-eventi-atmosferici-rimborso-danni/)
- Proof: consumer guides say a hail claim needs photos plus "a weather bulletin from the nearest observatory certifying the
  intensity and time of the hail". Some insurers ask for a certificate "from an accredited meteorological body".
  The Cassazione (via LexCED) upheld a refusal because the insured had no reliable weather data proving the "violence" of a windstorm.
  [motori.quotidiano.net](https://motori.quotidiano.net/comefare/auto-danneggiata-grandine-quando-paga-assicurazione.htm),
  [datimeteo](https://www.datimeteo.it/bollettini-grandine-dati-meteo-grandinate/),
  [LexCED](https://www.lexced.com/?p=751335)
- Penetration: non-life penetration is 1.8% of GDP (OECD average 5.1%). Only about 6% of homes are covered for natural disasters (ANIA)
  or 2.4% (IVASS). Since 2025, nat-cat cover is mandatory for companies (earthquake, flood, landslide), not for homes and not for hail.
  [money.it](https://www.money.it/La-tua-casa-e-a-rischio),
  [sky tg24](https://tg24.sky.it/economia/2024/09/24/assicurazione-sulla-casa-eventi-atmosferici-italia),
  [MIMIT](https://www.mimit.gov.it/it/mercato-e-consumatori/tutela-del-consumatore/assicurazioni/polizze-per-rischi-catastrofali)
- Sellers: Datimeteo (e-mail order, certificate in 48 h, price "contained", not published) and Meteo2 (free quote in
  24 h, certificate in 48 h). [meteo2](https://www.meteo2.it/perizie-meteo/)
- The repo hunt said a **free state "Verbale Meteorologico" (Aeronautica Militare)** already serves claims.
  I could **not verify** that such a product exists. The Air Force site sends archive-data requests to CNMCA, and
  paid supplies are billed via Difesa Servizi S.p.A. [meteoam contacts](https://www.meteoam.it/it/come-contattarci)

### Data
- National stations (Aeronautica Militare): no open licence found for station observations. Archive data is by request, and paid supplies go through Difesa Servizi.
- Regions: about 20 regional services (ARPA etc.) each publish their own data. Emilia-Romagna (ARPAE) adopted CC BY 4.0
  for observation data (2020). Lombardia has data from 1989 on its open portal, licence not verified. Veneto not verified.
  [ARPAE DET-2020-412](https://apps.arpae.it/documento/DET2020412),
  [ARPALData](https://search.r-project.org/CRAN/packages/ARPALData/index.html)
- MISTRAL / Meteo-Hub: a national open portal, but the licence for observations is not verified.
- Radar: the Civil Protection national mosaic (Radar-DPC) is open. A 2010–2025 rainfall archive exists (derived copy under CC BY-SA 4.0).
  [DPC press](https://www.protezionecivile.gov.it/en/comunicato-stampa/civil-protection--the-service-radar-dpc-is-online/),
  [IT-DPC-SRI](https://arxiv.org/html/2602.15088v1)
- Lightning and hail: no open government source found.
- **Score: Weak.** A national product needs many regional integrations with mixed licences.

### Can we sell
- ItaliaMeteo (Law 205/2017) coordinates national meteorology and sets quality standards for networks, "including private ones".
  No register or licence for private weather reports was found (not verified).
  [DPR 2021](https://www.normattiva.it/eli/id/2021/01/20/21G00004/ORIGINAL)
- Insurers ask for an "accredited body" in some cases. A private report may be refused. This needs checking with real claims.

**Proposed class: RED (for now).** The reason is data: the Air Force station data is not open, and the regions are a patchwork.
What would change it: the Air Force or ItaliaMeteo publishing national hourly station data openly (Italy is bound by the
EU High-Value Datasets rules, Regulation 2023/138; its compliance is not verified). Or a pilot in one or two CC BY regions,
e.g. Emilia-Romagna, if hail-certificate demand there is confirmed.

---

## Spain

**Verdict.** The need is real: policies set gust thresholds (often about 80 km/h), and the AEMET certificate is the reference.
AEMET open data allows commercial reuse, but the open history is **daily** (max gust and its time), not hourly.
Search demand is tiny.

### Need
- Perils: wind, hail and flash floods. Home policies usually cover "atmospheric phenomena" from gusts of about 80 km/h (range 75–96).
  Above 120 km/h ("tempestad ciclónica atípica") and for extraordinary floods, the state **Consorcio de Compensación de
  Seguros** pays. For those events AEMET reports define the affected zone, so individual proof matters less.
  [acierto](https://www.acierto.com/seguros-hogar/danos-viento/),
  [RD 1386/2011](https://www.boe.es/eli/es/rd/2011/10/14/1386)
- So our band is **75–120 km/h wind plus hail**, settled by private insurers who ask for evidence. The AEMET certificate is
  the document that "weighs most".
- AEMET certificate: requested through the e-office after registration. The nearest territorial office then prepares a quote
  (public price). One blog says about €25–35 (**not verified**). It is slow, but it may be cheap.
  [datos.gob.es AEMET answer](https://datos.gob.es/es/solicitud-de-datos/datos-de-la-medicion-de-la-velocidad-del-viento),
  [blog](https://www.elblogdemoisesyana.com/2026/02/certificado-aemet-seguro.html)
- Private sellers: Meteo Consult sells certificates "recognised by insurers" (1 place, 1 date, 1 parameter). Price not shown.
  [Meteo Consult](https://pro.meteoconsult.es/servicios-tiempo/configuracion/certificados-e-informes-de-inclemencias-meteorologicas)
- Search demand (repo report): `certificado meteorológico` 10/month, `informe meteorológico` 10. Hail terms 0.
- Home insurance is widespread (not verified with a figure).

### Data
- Licence: AEMET's legal note allows reuse "for commercial and non-commercial purposes", citing AEMET as author
  (Law 37/2007, RD 1495/2011). A free API key is needed.
  [AEMET nota legal](https://www.aemet.es/ca/nota_legal), [catalogue](https://www.aemet.es/es/datos_abiertos/catalogo)
- Stations: **daily** climatological values are historical and include max gust (`racha`) and its time (`horaracha`),
  plus precipitation. Each request is limited to 6 months. **Hourly data is only a rolling 12–24 h window**, with no archive in OpenData.
  [wetterdienst AEMET](https://wetterdienst.readthedocs.io/en/latest/_sources/data/provider/aemet/observation/index.md),
  [datos.gob.es hourly dataset](https://datos.gob.es/es/catalogo/e05068001-datos-de-observaciones-medidos-por-estaciones-meteorologicas),
  [climaemet](https://search.r-project.org/CRAN/packages/climaemet/readme/README.html)
- Warnings: an archive since 18 June 2018 (CAP), open. [datos.gob.es warnings](https://datos.gob.es/es/catalogo/e05068001-avisos-meteorologicos)
- Lightning and radar: in the API as current products. Historical archive not verified. Hail: no open product found.
- Regional networks (Meteocat, Euskalmet, MeteoGalicia) have denser half-hourly data, but under their own licences
  (Meteocat's is its own notice, not CC BY). [datos.gob.es XEMA](https://datos.gob.es/es/catalogo/a09002970-datos-meteorologicos-de-la-xema)
- Option: start archiving the hourly feed now to build our own hourly history going forward.
- **Score: Partial.** Daily max gust with its time answers the policy threshold question. There is no hourly history, no hail, and lightning history is not verified.

### Can we sell
- No law found restricting private weather reports (not verified in statute). EU consumer law applies. Spanish-language site and PDF.
- Never call it a "certificado oficial".

**Proposed class: YELLOW.** Constraints: only daily history in open data, the AEMET certificate may be cheap (price not verified),
and search demand is near zero. What would change it: confirm the AEMET certificate price and turnaround (if it is slow,
→ Green), and confirm whether AEMET publishes hourly history under the EU High-Value Datasets rules.

---

## Portugal

**Verdict.** The need is new and strong. The January–February 2026 storms produced 218,000 claims, and the press describes
insurers refusing claims because "the station did not record enough wind". But IPMA open data has no hourly history.
Its licence is unclear, and its hourly page warns the data must not be used for other purposes.

### Need
- 2026 storm series (Kristin and others): insurers paid or reserved €1.4 bn across 218,000 claims. Total losses were €5.3 bn,
  26% of them insured (ASF). Storm Martinho in 2025 caused 22,319 claims and €50 m.
  [Observador](https://observador.pt/2026/07/21/tempestades-causaram-53-mil-milhoes-em-perdas-e-seguradoras-pagaram-14-mil-milhoes-em-218-mil-sinistros/),
  [postal.pt](https://postal.pt/nacional/danos-da-depressao-martinho-sobem-para-50-milhoes-de-euros/)
- Threshold and proof: home multi-risk policies cover storms only above a set wind speed (often 80, 90 or 120 km/h; some 100 km/h
  "by a document from the nearest weather station"). Insurers refuse claims citing a station about 20 km away with lower wind.
  An arbitration centre (CIMPAS) refused a claim because generic news "did not replace the required meteorological document".
  [ECO](https://eco.sapo.pt/2026/07/15/o-perito-diz-que-nao-houve-vento-suficiente/),
  [CIMPAS 2025](https://www.cimpas.pt/files/files/2025/MR.2025.440.MRA.pdf),
  [policy clause](https://lawinsider.com/pt/contracts/jXsQkDkeHCO)
- No state nat-cat pool for storms found.
- Sellers: no IPMA certificate price list found. No private instant product found.
- Search demand: zero in the repo report (measured before the 2026 storms).

### Data
- Hourly station observations (api.ipma.pt) are public, need no key, and cover a **rolling ~24 h only**. IPMA asks users to read the
  conditions and e-mail webmaster@ipma.pt about their use. The hourly page says the data "should not be used for other purposes"
  because it is not validated.
  [wetterdienst IPMA](https://wetterdienst.readthedocs.io/en/latest/_sources/data/provider/ipma/observation/index.md),
  [IPMA hourly page](https://www.ipma.pt/opencms/pt/otempo/obs.superficie/index-map-hora-chart.jsp)
- Open history: only long daily/monthly series (temperature, precipitation, pressure) for a few stations. No wind or gust history found.
  [IPMA long series](https://www.ipma.pt/pt/oclima/series.longas)
- Lightning, hail, radar archive: none open found. A warnings archive was not verified.
- **Score: Weak.**

### Can we sell
- No law found restricting private reports. Portuguese-language site and PDF. EU consumer law.
- The data licence for commercial reuse is the open legal question. We would have to ask IPMA in writing.

**Proposed class: YELLOW.** The need is the clearest in this group, but the data blocks it today. What would change it: IPMA
confirms commercial reuse and gives wind/gust history (it is bound by the EU High-Value Datasets rules; compliance not verified).
Alternatively, start archiving the hourly feed now, with IPMA's written OK, to serve future storms.
If IPMA refuses: Red.

---

## Cross-cutting notes

- **EU High-Value Datasets (Regulation 2023/138)** has applied since June 2024. It requires EU met services to publish station
  observations, climate data, warnings and radar openly. It is a lever for Spain, Portugal and Italy, but I did not check
  compliance. [datos.gob.es explainer](https://datos.gob.es/es/blog/los-conjuntos-de-datos-meteorologicos-de-alto-valor)
- **Lightning is the common gap.** No country here publishes an open strike-level archive. Only Germany has a monthly grid.
  EUMETSAT's MTG lightning imager may be an open option. Its licence was not checked, and whether it fits the founder's
  "own national source" rule is a founder decision.
- **Hail:** only Switzerland has an open radar hail product, and only for 14 days.
- **Naming:** in every country, avoid "certificate", "official", "Gutachten" or "perizia". Those words imply an official
  or expert document and invite consumer-law trouble.

## Summary

| Country | Need | Data | Sell | Proposed class | One-line reason |
|---|---|---|---|---|---|
| Germany | Med | Partial | OK | **Green** | Policyholder must prove wind force 8. DWD data is CC BY 4.0 and strong. All sellers are quote-only or slow. No open lightning or hail. |
| Austria | Low–Med | Partial | Constraints | **Yellow** | 60 km/h threshold, but the terms make GeoSphere "decisive" and it serves insurers directly. Small market. Cheap add-on after Germany. |
| Switzerland | Low–Med | Full-minus | Constraints | **Yellow** | Best open data (incl. radar hail), but cantonal monopoly insurers and hail drive-ins cut the need. Hail archive only 14 days. Swiss VAT via creem.io not verified. |
| Italy | Med | Weak | Constraints | **Red** | Car-hail certificates are in demand, but Air Force station data is not open and 20 regional licences differ. |
| Spain | Med | Partial | OK | **Yellow** | Policy gust thresholds create a need. AEMET open data is commercial-OK but daily only (max gust and time). AEMET certificate may be cheap. |
| Portugal | High | Weak | Constraints | **Yellow** | 218,000 storm claims in 2026, with "not enough wind at the station" refusals. IPMA has no open hourly or gust history and an unclear licence. |
