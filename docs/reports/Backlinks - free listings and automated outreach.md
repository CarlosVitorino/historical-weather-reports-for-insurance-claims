# Backlinks: free listings and automated outreach (2026-12-11)

This follows `Backlinks - why outreach got no replies and what to do next.md`. The founder wants two things:
(A) sites in France or the US where the product can be listed for free or for very little, and (B) outreach that
runs on its own, either deterministically or through AI, instead of hand-written emails.

Umami and OpenSEO were not connected in this session. Once they are, pull two things: Umami referrers (which sites
already send visits, vendorrack.com included) and the backlinks of the French competitors (certi-meteo.fr,
keraunos.org, Météo-France's certificate page), to find every listing they have that we don't.

## A0. Where competitors got their links (OpenSEO, 2026-12-11)

These figures come from the backlink data OpenSEO pulls from DataForSEO, with links it flags as spam hidden.

| Site | Linking domains | Notes |
|---|---|---|
| weatherevidence.com | 5 | Only vendorrack.com (rank 8, spam 0) is clean. rankvance.com has spam score 37: ignore it. |
| stormauditor.com | 125 | 1 in July, 125 now. Most are startup and tool directories, plus two links from weather institutions. |
| myhailscore.com | 84 | "Best hail tools" lists (statpit, gaugius, zipdo, rooftake), roofer blogs, insuranceroster.com. |
| stormrecord.com | 86 | Mostly links the filter hid as spam. vectorclaimsolutions.com is the one clean link. |
| certi-meteo.fr | no data | Too small to appear in the data. The French competitors give us nothing to copy. |

### StormAuditor's links that we can get too (all free or nearly)

**Weather institutions (best value):**
- `mesonet.agron.iastate.edu/info/links.php`: Iowa Environmental Mesonet links page. Domain rank 86, dofollow.
  Ask IEM to be added: we use NWS/NOAA data and cite IEM's archive.
- `weather.gov/enterprise/...`: the National Weather Service's "Weather Enterprise" pages, which list private
  companies that build on NWS data. Domain rank 84, dofollow, appeared on 2026-12-09. Find how to submit and apply.
- `catadjuster.org`: an article about the tool on a catastrophe-adjuster site (rank 48, dofollow). Find out whether
  they take submitted articles or tool write-ups.

**Startup and tool directories (dofollow at the time of the check):**
launchigniter.com (78), findly.tools (76), startuptrusted.com (72), saasgrow.app (67), submitforbacklinks.com (64),
viberank.dev (63), launchpad.ms (49), thesaasdirectory.com, aimarketly.com, one9founders.com, creenai.app,
madetobuildusa.com (US businesses only: check that we qualify).
Nofollow (only traffic): aiagentsdirectory.com, techbasedirectory.com, tablif.com, firstsited.com, stackscope.dev,
pinakeshub.com.

**Roofer blogs linking a town's storm data:** elyriaroofingcompany.com links StormAuditor's `/storm-data/oh/elyria`
with a statistic as the anchor ("42 wind and hail events in the past 12 months"). This is the roofer play in B1
working at a competitor, and it shows a statistic per town is what gets cited.

**Skip:** cheap press-release wires (floridant, etradewire, rezul, amzeal): nofollow, with spam scores of 20–35.

### Registration checklist (links checked 2026-12-11, status checked 2026-12-17)

Tick each one off as you submit it. "Login" means the site asks you to sign up first.

**Status on 2026-12-17** (checked on the live sites):

| Site | Status |
|---|---|
| Iowa Environmental Mesonet | **Live**: links.php links to https://weatherevidence.com/ (Daryl Herzmann confirmed by email) |
| data.gouv.fr | **Live**: https://www.data.gouv.fr/reuses/weather-evidence, public, 8 datasets linked |
| Findly.tools | **Live**: https://findly.tools/weather-evidence, followed link. Badge verified |
| StartupTrusted | **Verified** 2026-12-17 |
| SaaSGrow | **Verified** 2026-12-17 |
| NWS Weather Enterprise | **Submitted** (form sent, confirmed 2026-12-17). Not listed yet: the NWS updates its lists by hand, so check again in January |
| LaunchIgniter | **Submitted** 2026-12-17, pending their approval |
| SaaSHub | **Submitted** 2026-12-17; next, suggest as alternative on competitor pages |

The badges for the three directories that ask for one are on the footers of `/` and `/fr`
(`LISTED_ON` in `wxreport/site.py`). All three verified on 2026-12-17, so they can come off.

**Institutions**
- [x] NWS Weather Enterprise (submitted, waiting for listing): [Google form](https://docs.google.com/forms/d/e/1FAIpQLSdnZAehEJKtQuW6QLSNbTfptBsAR6fzAWEenJoD9XtZ3Eg_Gg/viewform) or wrn.feedback@noaa.gov. Ask for "Financial/Insurance → Desktop Browser" and "Hail".
- [x] Iowa Environmental Mesonet links page: email akrherz@iastate.edu
- [x] data.gouv.fr reuse: https://www.data.gouv.fr/admin/reuses/new/ (login)

**Directories where StormAuditor has a followed link**
- [x] https://launchigniter.com/submit: submitted, pending approval
- [x] https://findly.tools/submit (login): live
- [x] https://startuptrusted.com/submit (login): verified
- [x] https://saasgrow.app/submit (login): verified
- [ ] https://submitforbacklinks.com/submit (login)
- [ ] https://viberank.dev/submit
- [ ] https://launchpad.ms/projects/submit
- [ ] https://www.aimarketly.com/submit
- [ ] https://www.one9founders.com/submit
- [ ] https://creenai.app/submit
- [ ] https://madetobuildusa.com/add-business/ (US businesses only)
- [ ] thesaasdirectory.com: no public form found. Write to them through the contact page.

**General directories**
- [x] https://www.saashub.com/services/submit
- [ ] https://alternativeto.net/manage-item/ (login; list it as an alternative to HailTrace, HailScore and StormRecord)
- [ ] https://www.producthunt.com/launch
- [ ] https://www.uneed.best/submit-a-tool
- [ ] https://fazier.com/submit
- [ ] https://betalist.com/submissions/new
- [ ] https://www.indiehackers.com/products/new (login)
- [ ] https://www.crunchbase.com/add-new
- [ ] https://business.trustpilot.com/signup
- [ ] Les Pépites Tech (FR): https://lespepitestech.com/node/add/pepite-tech (login)

**"Best hail tools" lists (contact forms)**
- [ ] https://statpit.com/contact-us/
- [ ] https://gaugius.com/contact-us/
- [ ] zipdo.co: info@zipdo.co

**Adjusters**
- [ ] catadjuster.org: https://catadjuster.org/About/ContactUs.aspx (ask how StormAuditor's tool article got published)

## A. Free or cheap listings

Directory links are worth little on their own, and Google has ignored bulk directories for years. Only use listings
that are reviewed by an editor, that real people browse, or that fit the topic. The list below fits in about two
afternoons. Before submitting, check that each one is still free and whether its link is followed: these things
change.

### Do first (high trust or a close fit)

| Site | Market | Cost | Why |
|---|---|---|---|
| data.gouv.fr: reuse ("réutilisation") of the Météo-France datasets | FR | Free | The most trusted French domain we can get on. Reuses can be created through the data.gouv.fr API with an API key. Show `/fr/tempetes`. |
| AlternativeTo: "alternative to HailTrace / HailScore / StormRecord" | US | Free | High authority, and people browse it to compare tools. A French entry against the Météo-France certificate is worth trying. |
| SaaSHub | US/global | Free | Followed link, lists alternatives to competitors |
| SourceForge (software directory) | US/global | Free | High authority |
| Product Hunt | Global | Free | One launch day. Pitch the storm pages and the deterministic report |
| Show HN (Hacker News) | Global | Free | "A weather report built only from NOAA station data, every number traceable". Technical readers like this angle and it often brings links from blogs |
| Crunchbase, LinkedIn company page, Wellfound, F6S | Global | Free | Company profiles. Weak links, but they help Google and AI tools recognise the brand |
| Trustpilot business profile (FR + US) | Both | Free | Reviews from buyers. In France people check Trustpilot before buying |
| Capterra / GetApp / G2 free profile | US | Free | Might be refused because we sell reports, not software. Try once |

### Second wave

| Site | Market | Cost | Note |
|---|---|---|---|
| Les Pépites Tech | FR | Free, with a waiting list | The link is only followed on the paid tier (499 € and up). Take the free listing and don't pay |
| Indie Hackers product page, Uneed, Fazier, Peerlist, TinyLaunch, Microlaunch | Global | Free | Launch directories. Small but genuine |
| BetaList | Global | Free with a wait, paid to skip it | Free only |
| "Best hail tools" lists: zipdo, wifitalents, statpit, gaugius | US | Free, sometimes paid | Already in the outreach database and never contacted. Their links are nofollow |
| Directories for English speakers in France (AngloInfo, The Connexion) | FR (English) | Check | Fits the `/fr/en` edition |
| PagesJaunes free listing | FR | Free | Needs a SIRET. Skip if the company isn't registered in France |

### Skip

- Paid bulk-submission services (ListingBot, StartupSubmit, 250 or more directories for $250–400): low-quality
  links, not worth the risk.
- Generic French link directories ("annuaires SEO") and AI-tool directories: off-topic.

## B. Outreach that runs on its own

`tools/outreach` already finds prospects (Google search, and Google Maps for local businesses), reads each site's
contact email, and writes a draft. Three things are still manual: sending, follow-ups, and noticing replies. The plan
automates those and adds two new triggers. Each item says whether the code is deterministic or uses AI.

### B1. Emails triggered by storms (deterministic, top priority)

This is where automatic sending is justified, because each email carries fresh, local facts the recipient doesn't
have yet.

- **Trigger:** a town gets a new storm day. In France that comes from `/fr/tempetes` (≥ 100 km/h or hail). In the US
  it comes from the storm-report pages.
- **Recipients, chosen by the town's location:**
  1. *Local newsrooms*: build the list once (regional dailies, France 3 / local TV, local actu.fr editions; in the
     US, local TV and newspapers in the storm-page cities).
  2. *Local roofers / couvreurs and dent-repair (PDR) shops*: the app's existing Google Maps search, run
     automatically on that town.
- **Message:** a template filled from the stored measurements: the strongest gust, its station, the time, the
  distance from the town hall, the vigilance colour, and a link to the town page. No AI, so no invented figures.
- **Cap:** one email per recipient per storm, and at most one every 30 days per recipient.

### B2. AI qualifies prospects and writes the opening line (AI, auto-send when confident)

For prospects found by search (articles about refused storm claims, the 100 km/h rule, hail claims, in English and
French), Claude reads the page and returns structured fields:
- whether it fits (an article where a link would make sense, and not a competitor);
- which template to use;
- a named author or editor, if the page shows one;
- one sentence that refers to their article;
- which of our pages fits best (a guide, a storm page, the methodology page).

When confidence is high, the email goes out on its own, up to the daily cap. Anything uncertain waits in the
existing Review page. French pages get French templates. Claude can also pick out the English-language sites about
France.

### B3. Automatic follow-up and reply detection (deterministic)

- One follow-up after 6 days if nobody has replied, then stop.
- Turn on IMAP. A reply, a bounce or an "unsubscribe" stops the sequence and adds the address to the suppression
  list.
- Run the existing check for earned links every day. It already exists.

### B4. Journalist source requests (AI drafts, you approve)

Feed the daily request emails from Qwoted (free plan: 2 pitches a month), Featured/HARO and SourceBottle through the
same IMAP inbox. Claude keeps only the requests about storms, insurance claims and home damage, and drafts an answer
with our data. You approve each one with a click, because quotes in the press should not go out unchecked.

### B5. data.gouv.fr reuse via the API (deterministic, one-off)

A script that creates the reuse and links it to the datasets we use. It can add a reuse for each new feature later
(storm pages, CatNat).

## Rules the automation must follow

- **Use a separate sending domain**, e.g. `mail.weatherevidence.com` or a sister domain, with its own Resend
  sender. If cold email gets marked as spam, order and report emails sent from the main domain would start landing
  in spam too. Warm the new domain up: about 10 a day in the first week, then 30–50 a day.
- **US (CAN-SPAM):** a real postal address and an unsubscribe line in every email. `postal_address` is empty today
  (founder decision, 2026-11-05). Automatic sending needs one, for example a virtual mailbox at about $10 a month.
- **France (CNIL):** cold email is allowed to business addresses when it relates to the recipient's work, as long
  as it says who sends it and gives an easy way to opt out. Never email private individuals.
- Keep a daily cap. Every email goes to one recipient with their own page or their own storm figures, never a mass
  blast.

## What to expect

Automated cold email still gets about 2–5% replies. At 30 emails a day that is around 600 a month, 12–30 replies,
and perhaps 3–8 links. The storm-triggered emails to the press should do better than that, because they offer news.
The listings in section A add 15–25 links of mixed quality in the first two weeks.

## Order to build

1. Separate sending domain, postal address, IMAP (B3): this is required before anything sends on its own.
2. Automatic follow-ups (B3).
3. Storm-triggered emails, France first while the storm season runs (B1).
4. data.gouv.fr reuse script (B5) and the listings in section A.
5. AI qualification of prospects (B2), then journalist requests (B4).
