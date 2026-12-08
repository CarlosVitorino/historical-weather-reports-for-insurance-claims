# Denmark — demand, willingness to pay and site UX (2026-12-08)

Desk research, no code changed. Follows `International expansion and data sources - Nordics.md` and
`International SEO and UX plan.md` (both on branch `docs/nordics-expansion-research`, not yet merged),
which picked Denmark as the first market outside the US.

Two questions:
1. What do people in Denmark actually need, and what would they pay for?
2. How should the site serve them: `weatherevidence.com/dk/` or one mixed site?

---

## 1. Headline

**The Danish need is real but narrow. Danish insurers already give everyone a free address lookup,
so a Danish report sells only after the free lookup has said "no".**

- **The free incumbent:** forsikringsvejret.dk. It is run by Forsikring & Pension, the insurers'
  trade body, with DMI data. You enter an address and a date and it says whether there was a storm,
  a cloudburst or lightning. Insurers use it to decide claims, and they also use its printouts to
  reject them.
- **The paid incumbent:** DMI itself. Phone answers are free. Written documentation is paid, and a
  meteorologist's **radar analysis for a cloudburst claim costs about DKK 4,500** (≈ $650).
- **The gap is between those two:** a free screenshot from the insurers' own tool, or a DKK 4,500
  analysis that takes a meteorologist's time. Nothing in between was found: no private report and
  no instant paid product.
- **Cloudburst (skybrud) is where the gap is, not storm.**
  - Wind is spread out and well measured, so the free lookup is usually good enough for storm.
  - Cloudbursts are very local. DMI measures rain at only about 250 places. DMI itself says a
    cloudburst can be missed by its gauges.
  - Customers get rejected because "no cloudburst was measured", even when radar shows one. This
    has happened in Lolland and Nors.

So the Danish product is **not the US product translated**. The US report is about hail and wind.
The Danish one would be about **cloudburst first, then storm and lightning**. Its buyer is someone
whose claim was rejected, or is about to be.

## 2. What people need

### Claim rules that decide the case

- **Burden of proof:** the policyholder has to prove that a covered event happened *at the
  address and at the time of the damage*. Ankenævnet for Forsikring, the insurance complaints
  board, repeats this in case after case.
- **Storm:** gusts of at least **17.2 m/s** under insurance practice. DMI's own meteorological
  definition is a 24.5 m/s mean wind. A terrace-door claim failed because the policyholder could
  not show 17.2 m/s at the site.
- **Cloudburst:** at least **15 mm within 30 minutes**. DMI and insurers use the same definition.
  Some policies or older rulings use about 40 mm in 24 hours.
- **What has won cases:**
  - DMI data showing the rain amount: Alm. Brand had to reopen a claim after the customer showed
    39 mm.
  - Media reports of the cloudburst in the area: a Topdanmark case.
  - In the Codan case the customer **won using the same free lookup**: forsikringsvejret showed a
    storm on the day, after the insurer had said there was none.
- **What has lost cases:**
  - No measurement near the address.
  - Video of water on a patio, without data showing a qualifying cloudburst.
  - Insurer printouts from forsikringsvejret showing nothing on the claimed dates.
- **Disputes over radar:** in one court case the parties argued for months over a "correction
  factor" in a DMI radar analysis. Radar estimates of rain are evidence, but they can be argued
  with. The report has to label them as estimates.

### Volume

| Figure | Number | Source |
|---|---|---|
| Cloudburst claims reported | ~23,000 (2023, a peak); ~12,000 (2025) | Forsikring & Pension |
| Storm claims reported | 53,399 (2023); 16,214 in the first half of 2026 | Forsikring & Pension |
| All weather claims 2023–2025 | ~143,500 | Forsikring & Pension |
| Homes with cloudburst water damage | 8,806 (2024) | Forsikring & Pension via Bolius |
| Complaints to Ankenævnet, all insurance types | 2,193 (2025) | Ankenævnet annual report |

Weather claims are not among the board's top three complaint categories. Only a few hundred
weather disputes a year reach the board. The paying market is the **rejected or doubtful claim**,
not every claim.

**Rough estimate, my judgement and not data:** if 5–10% of cloudburst and storm claims are
doubted or rejected, that is **about 2,000–7,000 people a year** who could need evidence. At
DKK 300–500 a report, a fully captured market is worth **DKK 1–3 million a year**. That is enough
to test, but small. Professionals buying many reports is what would make it bigger.

### Who would pay, in likely order

1. **Homeowners after a rejection or a doubtful answer.** Mostly flooded basements after a
   cloudburst. They cannot argue with a free lookup that says no, and the next step costs
   DKK 4,500 at DMI or more for an independent consultant. They need something to attach to a
   complaint to the insurer, then to Ankenævnet. The complaint fee is around DKK 300, but this is
   from a private consultant's site and is not verified.
2. **People who fight claims for a living:**
   - Independent damage consultants and assessors (skadekonsulenter, e.g. Vulcanus). They quote
     fees of DKK 3,000–45,000 per case.
   - Insurance lawyers (forsikringsadvokater).
   - Roofers and water-damage firms helping their customers.

   They would buy several reports a year and are reached directly, not through SEO.
3. **Property managers, housing associations and farms.** They have many buildings, so they have
   repeated claims.
4. **Insurers.** Out of scope: they already have forsikringsvejret, and the brief excludes
   insurance-company integrations.

### What they would pay for (and what they would not)

They will **not** pay to learn whether wind reached 17.2 m/s. The free lookup already answers
that. They would pay for what the free lookup does not give:

- **The nearest measurements, named, with distance and bearing.** For example: "DMI station
  Sakskøbing is 7.4 km WSW; it measured 6 mm in 30 min." That shows *why* the free answer may be
  wrong for this address. This is our core promise, and it fits Danish claims well.
- **Radar rainfall over the address**, in its own section and labelled as an estimate. It answers
  the question the gauges cannot. This is what the DKK 4,500 DMI analysis sells.
- **A direct check against the policy thresholds:** 15 mm / 30 min, 40 mm / 24 h, 17.2 m/s and
  24.5 m/s. Each says met, not met, or "not measurable at this address".
- **Lightning strikes near the address**, for electrical damage claims. DMI locates strikes to
  within 500–2,000 m.
- **A paragraph ready for the complaint**, in Danish, that cites the rules above. This is a
  hypothesis to test, and it must stay clear of legal advice.

**Price anchors:**
- Free: forsikringsvejret, or DMI by phone.
- About DKK 4,500: a DMI radar analysis.
- DKK 3,000 and up: a damage consultant.
- DKK 2,500–10,000: the policy deductible.
- The claim itself: tens of thousands of kroner for a basement.

A **DKK 299–499 instant PDF** sits well below every paid option. Proposal: test **DKK 399**, which
is about $57.

## 3. Problems this research found

- **DMI's radar API only keeps the last 180 days.** A cloudburst report needs radar, so:
  - Start saving the DMI radar composites **now**, before launch, so older events are covered
    later.
  - Events older than the saved archive get stations and lightning only, and the report says so.
  - Check with DMI whether older radar data exists as bulk files.
- **DMI data is not quality-controlled**, which DMI states itself. The report needs plausibility
  checks and a clear statement of what the data does not establish, as in the US report.
- **We would argue against the insurers' own tool.** Every claim the report makes must be
  sourced. It must not look like an official DMI or Forsikring & Pension document. Use DMI's name
  only for attribution, never as branding.
- **Station data alone repeats the incumbent's weakness.** A Danish report without radar would add
  little over forsikringsvejret for cloudbursts.
- **How forsikringsvejret works is not public in what I could read.** DMI's older climate grids
  were built by spreading station readings over 10×10 km squares. If forsikringsvejret works the
  same way, that would explain why answers differ between neighbours. Not verified: the site
  could not be opened from this session.
- **Payment:** Danes expect MobilePay and Dankort. Check whether creem supports them. If it does
  not, card-only checkout may lose buyers.
- **EU consumer law:** before payment, buyers must consent to immediate delivery and accept the
  loss of the 14-day withdrawal right. This is not built yet.

## 4. UX: `/dk/` or one site?

**Recommendation: a separate `weatherevidence.com/dk/`, as the existing SEO/UX plan says, but
start with one page, not a market build-out.**

Why a separate folder and not one mixed site:
- **A different buyer, peril, language, currency, address register and legal text.** One mixed
  page would serve both badly. A Dane landing on "hail report by address, $9.99, NOAA" leaves.
- **Search engines and AI answers rank pages by language and market.** A `/dk/` folder gives
  Danish pages their own place without risking the US pages that already rank at `/`.
- **The folder still uses the domain's existing authority**, unlike a new `weatherevidence.dk`.
  Buy the `.dk` domain and point it at `/dk/`.
- What stays shared: the brand, the report engine, the promise ("every value names the station
  that measured it") and checkout.

### First version (to test demand before building the market)

1. **One Danish landing page at `/dk/`.** The entry point is the rejection itself:
   *"Har forsikringsselskabet afvist din skybrudsskade?"* ("Did your insurer reject your
   cloudburst claim?"). Explain the 250-gauge problem in two sentences. Show a sample report.
2. **The address form uses the Danish address register** (Dataforsyningen; DAWA is being retired)
   and the loss date. Show a **free preview** before payment:
   - The nearest DMI rain and wind stations, with distance.
   - Whether any of them crossed 15 mm / 30 min or 17.2 m/s.
   - The honest line: "The nearest rain gauge is 9 km away. This is why the free lookup may have
     missed your cloudburst."

   This preview is also what convinces people to pay.
3. **Pay DKK 399 including VAT**, with withdrawal-right consent. Deliver a Danish PDF.
4. **Allowed at first: fulfil by hand.** The first few reports can be put together semi-manually
   from DMI stations, saved radar and lightning, while the pipeline is built. This tests willingness
   to pay before the full `Market` refactor.
5. **Outreach to professionals in parallel:** skadekonsulenter, forsikringsadvokater and
   water-damage firms. Send a sample report, the price and a bulk offer. This tests the bigger
   buyers without SEO.

### Later (only if people pay)

Follow the existing plan:
- The `Market` abstraction.
- Danish guides, for example "Skybrud afvist — hvad nu?" (cloudburst rejected, what now?) and
  "17,2 m/s eller 24,5 m/s?".
- Cloudburst days by municipality.
- A language suggestion banner instead of automatic redirects.
- hreflang links between the language versions.

## 5. Suggested next steps

1. **Decide whether to merge `docs/nordics-expansion-research`.** Until it is merged, `CLAUDE.md`
   still says "US government sources only".
2. **Start saving DMI radar composites now.** It costs almost nothing, and the 180-day window is
   already running.
3. **Danish keyword check:** DataForSEO, one bulk call. Test terms like `skybrud afvist`,
   `skybrud forsikring`, `forsikringsvejret`, `dokumentation skybrud`,
   `hvor meget regnede det [by]`, `vindstød [by]` and `stormskade afvist`. The result decides
   whether to lead with SEO or with outreach to professionals.
4. **Check in person:**
   - How forsikringsvejret computes its answers.
   - DMI's current price list and turnaround time for written documentation and radar analyses.
   - The Ankenævnet complaint fee.
   - Whether creem supports MobilePay.
5. **Build `/dk/` (one page) and the preview**, then sell a handful. This is the same test as the
   US brief.

---

## Sources

**Incumbents:** [Forsikringsvejret](https://forsikringsvejret.dk/) ·
[Forsikringsvejret FAQ](https://forsikringsvejret.dk/Oftestilledespoergsmaal) ·
[DMI: Skybrud, lyn og torden (radar analysis ~DKK 4,500)](https://www.dmi.dk/kontakt/spoergsmaal-og-svar/skybrud-lyn-og-torden) ·
[DMI: Borger](https://www.dmi.dk/kontakt/borger) ·
[Brug DMI's data](https://www.dmi.dk/brug-dmis-data/)

**Claim practice:** [Lovguiden practice overview](https://www.lovguiden.dk/praksisoversigt/stormskade-skybrud-piskeregn) ·
[Ankenævnet 94067 (2019)](https://ankeforsikring.dk/adm-ankenaevnet/Sider/viewdoc.aspx?CN=94067) ·
[Ankenævnet 95763 (2021)](https://ankeforsikring.dk/adm-ankenaevnet/Sider/viewdoc.aspx?CN=95763) ·
[Ankenævnet 98508 (2022)](https://ankeforsikring.dk/adm-ankenaevnet/Sider/viewdoc.aspx?CN=98508) ·
[Ankenævnet 100376 (2024)](https://ankeforsikring.dk/adm-ankenaevnet/Sider/viewdoc.aspx?CN=100376) ·
[Alm. Brand cloudburst ruling](https://www.lovguiden.dk/afgorelse/81437-alm-brand-forsikring-a-s-afvisning-af-d%C3%A6kning-for-vandskader-efter-skybrud) ·
[2023 ruling: no proof of cloudburst](https://www.lovguiden.dk/dokument/ankenaevnet-forsikring/27-09-2023-afslag-paa-erstatning-for-vandskade-efter-paastaaet-skybrud-manglende-bevis-for-ekstremregn) ·
[Østre Landsret 2018 (radar correction factor)](https://arklaw.dk/wp-content/uploads/2022/01/3b4737_b1f5a38d9be44f12b79119b62aeb631d.pdf) ·
[Ankenævnet annual report 2025](https://ankeforsikring.dk/om-ankeforsikring/Aarsberetning/Aarsberetning-2025.pdf) ·
[Taenk: storm, skybrud, stormflod](https://taenk.dk/raadgivning-og-rettigheder/storm-og-skybrud-dine-rettigheder) ·
[Bolius: storm](https://www.bolius.dk/storm-saadan-daekker-forsikringen-skader-20442)

**Rejections in the news:** [TV2 Øst: rejected after triple cloudburst](https://www.tv2east.dk/guldborgsund/fik-afslag-fra-forsikring-efter-tredobbelt-skybrud) ·
[TV Midtvest: citizens collect their own evidence](https://www.tvmidtvest.dk/thisted/vandvittige-billeder-borgere-samler-selv-beviser-for-skybrud) ·
[Folketidende: insurance chaos after cloudburst](https://www.folketidende.dk/lokal-nyt/forsikrings-kaos-efter-skybrud-ville-ikke-betale/3594385)

**Volumes:** [F&P: cloudburst claims still historically high (2026)](https://via.ritzau.dk/pressemeddelelse/14963098/ny-opgorelse-antallet-af-skybrudsskader-er-fortsat-historisk-hojt?lang=da) ·
[F&P: 2023 cloudburst claims](https://via.ritzau.dk/pressemeddelelse/13800843/2023-blev-et-raedselsar-for-skybrudsskader?publisherId=4901971) ·
[F&P: Nordjylland storm claims 2026](https://via.ritzau.dk/pressemeddelelse/15177215/nordjylland-hardt-ramt-af-stormskader?publisherId=4901971) ·
[Bolius 2024 cloudburst figures](https://www.bolius.dk/din-husforsikring-kan-stige-paa-grund-af-mange-skybrud-99831)

**Consultants:** [Vulcanus: disagreeing with the assessor](https://vulcanus.dk/uenig-med-taksator/) ·
[Sagførerne: stormskade](https://sagfoererne.com/forsikringsadvokat/stormskade/)

**Data:** [DMI Radar Data (180-day window)](https://opendatadocs.dmi.govcloud.dk/Data/Radar_Data) ·
[DMI Lightning Data](https://www.dmi.dk/friedata/dokumentation/lightning-data) ·
[DMI Klimagrid 10×10 km method (TR 99-15)](https://www.dmi.dk/fileadmin/user_upload/Rapporter/TR/1999/tr99-15.pdf)
