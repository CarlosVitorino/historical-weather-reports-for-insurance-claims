# Other markets — social demand hunt (2026-12-08)

Output of an external research tool (a Reddit and social-platform hunt), pasted by the founder.
Kept as received below, with corrections first.

## Corrections and caveats (added after review)

- **weatherevidence.com is us.** The hunt lists it as a competitor, and separately lists "$10:
  us". Our real US competitors are StormRecord ($9.99) and WeatherGuidance ($29.95).
- **France is not open.** The hunt missed CertiMétéo, an instant PDF at about €32, plus Ubyrisk,
  Keraunos and Météo-Villes at €34–50. See `France check - demand, competitors and data.md`.
- **There is little demand evidence.** The hunt mostly lists products and prices. It has almost
  no forum quotes, post counts or dates, so "demand" here means "someone sells it".
- **Two recommendations are close to the brief's exclusions.** Treat "multi-address
  subscription" with care (the brief excludes bulk claim-pipeline tooling). A referral to expert
  firms is fine, because we would not do the expert work ourselves.

---

## Report as received

The job: an address-plus-date proof of past weather, sold as a PDF, that a claimant, contractor
or lawyer can attach to a claim. All underlying data is public government weather data in every
country studied, so nothing here is protected by a data moat. The money is in the packaging, the
legal wording, and the speed of delivery.

### 1. How the market is structured

Four layers, seen in every country with payable demand:

- **Free government data portals** (NOAA/NCEI in the US, KNMI, DWD, BoM): raw station data, free,
  no claim-shaped report, no events-near-address view. They set the floor: nobody pays for raw
  data alone.
- **Government fee certificates:** the state itself sells the official document. France's
  Météo-France, Japan's 気象業務支援センター, Australia's BoM, Canada's Environment Canada. These
  define the acceptance bar and the price ceiling, and they are usually slow and manual.
- **Private expert firms** (Gutachten in Germany, forensic meteorologists in the US): a named
  meteorologist writes an opinion. Roughly $500–1,000 per case, days to weeks of turnaround,
  ordered by email or phone with no public price list.
- **Instant self-serve PDF products:** the layer we sell in. It exists only in the US and France
  today.

### 2. The market map

| Product | Price | Platform | Who it is for | Weaknesses |
|---|---|---|---|---|
| Weather Underground | Free | Web | Anyone wanting raw US history | No certification, no warnings or storm reports, no address-level precision, US only |
| NCEI Climate Data Online (US gov) | Free | Web | Researchers, adjusters | Hard to search, no report suitable for a claim, no events near an address |
| StormRecord (US) | $9.99 per PDF, free preview | Web | US consumers with a property or car claim | US only; its own guide states it "is an automated compilation, not a certified government copy or expert opinion", and points buyers on to NCEI certification and expert analysis as paid upsells |
| weatherevidence.com (US) **[= us]** | $9.99 per report, custom work higher | Web | Consumers, adjusters, attorneys | US only; dates of loss 2005 to yesterday, PDF in about a minute |
| WeatherGuidance (US) | $29.95 per forensic report | Web | Consumers, small firms | Small catalog, US only |
| CompuWeather (US) | about $500–1,000 per forensic report | Email/phone | Attorneys, insurers | Expert-priced, days of turnaround |
| StormAuditor (US) | Subscription | Web | Adjusters, restoration contractors | Pro-facing tool, not a claimant's one-off purchase |
| HailScore / Rooftops AI (US) | Roofer/pro subscription | Web | Roofers finding hail events | Serves the seller of the repair, not the claimant |
| Meteomatics MetX Claims, Drodat | Enterprise pricing | API/Web | Insurers at scale | Not sold to claimants |
| Météo-France certificat d'intempéries (FR) | €73.20 per certificate | Web order, postal/email delivery | Insured households, insurers | Slow delivery, one certificate per request |
| Timpesta (FR) | Published tariffs | Web | Builders, claimants | France only, construction-oriented |
| Kitempu / Imensi (FR) | €24 excl. VAT per construction certificate | Web | Contractors | Construction only, 48-hour turnaround |
| WeatherNet Ltd (UK) | CPR-compliant report, fee on inquiry | Email/phone | Lawyers, loss adjusters | Manual order, no public price |
| Met Office downtime reports (UK) | Fee per report, quoted | Email/phone | Contractors, claims consultants | Manual, quoted per case |
| WetterWelt (DE) | Gutachten on inquiry | Phone/email | Businesses, insurers | Meteorologist work: slow, quoted, hundreds of euros minimum |
| wettergutachten.com (DE) | On inquiry | Web form | Property owners, insurers | Says insurers pay wind claims mostly from Windstärke 8 |
| MeteoNews (CH) | Gutachten on inquiry | Email | Insurers, businesses | No self-serve product |
| Environment Canada Climate Services (CA) | Certified reports, fees apply | Email | Lawyers, insurers | Manual email order |
| BoM certified extracts (AU) | Fee via contact | Email/phone | Lawyers, insurers | Manual, official channel only |
| NIWA (NZ) | Paid data via inquiry | Email | Professionals | No instant product |
| 気象業務支援センター (JP) | Official certificate, fee per document | Postal | Insured households | Formal document request, not instant |
| Verbale Meteorologico, Aeronautica Militare (IT) | Free | Government portal | Anyone | Free state document already used for claims |

Missed by the hunt (France): CertiMétéo (about €32, instant), Ubyrisk (€36), Keraunos (€34–49),
Météo-Villes (€49.99).

### 3. Country by country (summary)

- **United States:** served and crowded on price. Self-serve at $9.99 (StormRecord and us) and
  $29.95; experts at $500–1,000; pro subscriptions on the roofer side; enterprise APIs.
- **France:** consumers demonstrably pay. Called "open" by the hunt; it is crowded, see the
  corrections above.
- **Germany, Austria, Switzerland:** only manual Gutachten firms, no prices, no order flow.
  Insurers pay wind claims mostly from Windstärke 8. No instant product.
- **United Kingdom:** shaped around lawyers. WeatherNet (manual, unpriced) and Met Office
  downtime reports for construction delay claims. No instant consumer product.
- **Canada, Australia, New Zealand:** sold only through government channels, by manual email
  order. No instant product.
- **Netherlands:** roofers fetch KNMI data for their customers (windkracht 7+). The buyer is the
  contractor, not the claimant.
- **Japan:** served by the state's official certificate, which is slow. A niche for speed, but
  it would need Japanese-language trust-building.
- **Italy:** closed. The free state Verbale Meteorologico is already accepted.
- **Denmark:** closed. Insurers run a free address lookup.

### 4. Recommended next steps (as received)

1. Validate France with landing pages and ads ("certificat d'intempéries", "sinistre tempête").
2. Localized free storm-history city pages in new markets.
3. US: referral upsell to certified expert work instead of cutting price.
4. Multi-address subscription for property managers, HOAs and contractors.
5. Skip Italy and Denmark. Do Germany after France.

### 5. Caveats (as received)

- Manual firms' prices are not published.
- French insurer acceptance of a private instant report was untested. The France check answers
  it: insurers accept paid certificates.
- Italy's finding rests on finding no commercial product.
- Japan was checked only in certificate vocabulary.
- The extra angles (landlord disputes, haulage, refunds, crops, solar, house history, small
  claims) have no instant product anywhere, but no direct demand evidence was gathered.
- StormRecord's data comes from a Visual Crossing compilation, not station measurements. Our
  approach of naming the station that measured each value is a difference worth stating.
