# Backlinks: why outreach got no replies, and what to do next (2026-12-11)

Current state: one quality backlink (vendorrack.com). The outreach tool (`tools/outreach`) sent 16 emails and 3
contact forms between 5 and 19 November. Nobody has replied and no links have been earned (all 18 tracked pages still
"pending").

## 1. Why there were no replies

Read from `tools/outreach/outreach.db`:

| Finding | Detail | Weight |
|---|---|---|
| Too few sends to tell anything | 16 emails. Cold link requests usually get 1–5% replies, and requests to link to a paid product get fewer. 0 out of 16 is the expected result, not proof the approach failed. | High |
| No follow-ups went out | `followup_days: 6` is set, but no second message reached any real prospect (only the control test got one). A follow-up usually brings in a large share of the replies. | High |
| The ask gives them nothing | "List you on our site" or "link to our $9.99 report". A law firm or public adjuster has no reason to link to someone else's paid product on a client-facing page. | High |
| Shared inboxes | 13 of the 16 went to info@, help@, office@ or intake@ addresses, which a receptionist or intake team reads. intake@raiznerlaw.com is a client-intake queue. | Medium |
| Pages with no place for a link | Several pitches pointed at home pages or blog indexes (vectorclaimsolutions.com/, raiznerlaw.com/, tigeradjusters.com/blog), so there was no article where a link would fit. | Medium |
| Replies aren't tracked | The project has no IMAP setting and the `inbound` table is empty, so replies and bounces only show up if you check the mailbox by hand. Mail to carlos@ goes through Cloudflare Email Routing: check that a reply sent to carlos@ actually reaches you. | Check |
| Authentication is fine | Resend DKIM is set up (`resend._domainkey`), SPF covers the `send.` subdomain, and DMARC is `p=none`. This is unlikely to be why. | Low |
| Unused prospects | 8 drafts were never sent and 13 prospects were never contacted. | — |

**Conclusion:** sending more emails that ask for a product link won't fix this. Sites link to **data they can
cite**, and we already have that: the US storm pages and the French `/fr/tempetes` pages hold measured figures by
town and date that nobody else publishes free. The plan below is built around that.

## 2. France (start here: the storm season is on and fewer people compete for these links)

Ranked by value for the effort:

1. **List the site as a reuse on data.gouv.fr.** Add `/fr/tempetes` (and the methodology page) as a reuse of the
   Météo-France datasets we use: hourly base, COMEPHORE and the vigilance archive. data.gouv.fr invites reuses to
   be published and lists them on each dataset and on Météo-France's organisation page. It is the most
   authoritative French domain we can get on, it takes about an hour, and it is legitimate. Present the free storm
   pages, not the paid report. Check after publishing whether the link is followed. Even if it isn't, it brings
   discovery and trust.
2. **Send local press the figures the morning after a storm.** Ouest-France, Le Télégramme, La Dépêche, France 3
   Régions and the local actu.fr editions all run "how strong were the gusts near you" pieces. The morning after a
   storm, email the local desks the gust table by commune (station, time, distance) with a link to the town's page.
   A press link like this is worth more than any of the 16 links we asked for. What it needs:
   - a short "Chiffres de la tempête" block and a "Journalistes : reprise libre avec lien" line on storm day pages;
   - a list of local desk addresses for the storm-prone départements (Finistère, Morbihan, Manche, Charente-Maritime,
     Gironde, the Mediterranean coast);
   - a storm trigger: the storm pages already know when a town gets a storm day.
3. **Pitch the pages that already rank for "attestation météo tempête / 100 km/h".** These French pages explain the
   100 km/h rule and send readers to the 62.50 € Météo-France certificate: catnat.net ("le vent a-t-il atteint les
   100 km/h ?"), jechange.fr, anil.org, quechoisir.org, luko, mapa-assurances, kohenavocats.fr. Offer them something
   useful to their readers: "you can check the gusts recorded near your commune for free here (town storm page). If
   your insurer asks for proof, our relevé costs 9.99 €". catnat.net is the most natural fit.
4. **English-language media for people living in France.** connexionfrance.com already ranks with "Storm damage
   in France: how to manage an insurance claim". The Local France, FrenchEntrée and AngloInfo write the same guides.
   Our `/fr/en` edition fits these readers, and these sites take English pitches.
5. **Forums: answer questions, don't post links.** forum.quechoisir.org, forumconstruire.com, the Infoclimat forum and
   Comment Ça Marche, in threads about a refused storm claim. These links are nofollow, but they bring buyers and give
   AI answers something to cite.
6. **Experts d'assurés and insurance lawyers.** Same as the US list, but offer free reports for their files rather
   than asking for a link. Do this last.

## 3. US

1. **Finish the current campaign properly.** Send the follow-up to the 16, send the 8 drafts, contact the 13
   prospects not yet reached, add IMAP so replies show up in the tool, and find a named author or partner for each
   prospect instead of using info@ addresses. The cost is small, and it gives a fair test of the campaign.
2. **Answer journalists' source requests.** Qwoted, Featured.com and SourceBottle carry requests from journalists
   writing about storm claims, insurance and home damage. Answer with figures from our data. These are
   high-authority links, and each answer takes about 15 minutes.
3. **Reactive press after big hail and wind events.** Same play as France: local TV and newspaper sites in the
   cities where we have storm pages, the morning after.
4. **Product listings.** Do what got the vendorrack.com link again: AlternativeTo (as an alternative to HailTrace
   and HailScore), SaaSHub, Product Hunt, and the free tiers of Capterra and G2. These links are low authority but
   relevant, and about ten fit in an afternoon. The "best hail tools" lists (zipdo, wifitalents, statpit, gaugius)
   still haven't been contacted.
5. **Roofer embed (optional, later).** A "recent storms in [city]" widget for roofers' sites, with a branded credit
   link. Google treats keyword-anchored widget links as unnatural, so use a branded or nofollow link. It is worth
   doing mainly for referral traffic.

## 4. Don't

- Buy links, use private blog networks (PBNs) or swap links at scale. On a young domain, a penalty would undo the
  storm-page SEO.
- Send more emails that only ask for a link to the product.

## 5. Suggested order for the next two weeks

1. data.gouv.fr reuse (1 h).
2. US follow-ups, remaining drafts, IMAP (half a day).
3. Five or more product listings (an afternoon).
4. French outreach templates for items 3–4 in section 2, and a "storm press" campaign in the outreach tool with a
   local-desk list.
5. Sign up as a source on Qwoted and Featured.com.
6. At the next storm in France or the US: send the figures to the press the next morning.
