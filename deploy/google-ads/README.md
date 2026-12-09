# Google Ads: French storm-surge campaign

`fr-storm-surge.js` is a Google Ads Script that runs every hour. It shows the "FR storm surge" campaign only where a
storm hit France in the last 42 days, and pauses the campaign when there has been no storm. Its data comes from our
own server (`/api/fr/ads-targets.json`). It uses no Google Ads API developer token and stores no click data.

## Where the places come from

`wxreport/fr/adtargets.py`. Every source is already used for the reports:

| Place | When | Data |
|---|---|---|
| Département | Orange or red Météo-France vigilance for *vent violent* or *orages*, on a day in the window | Vigilance bulletins, re-read every 30 min (they are issued through the day) |
| Town of 20,000+ (a circle of its radius, 15–22 km) | A lowland station within its radius measured ≥ 100 km/h, or hail was observed | Météo-France daily station files (the next day), the same storm days as `/fr/tempetes` |

Check it by hand at any time: `wxreport fr-ads-targets` (JSON) or `wxreport fr-ads-targets --csv` (one row per
place, ready for Google Ads Editor's location import).

## Setup (once)

1. **Server.** Set `ADS_TARGETS_KEY` to a long random string, for example from `openssl rand -hex 24`, then restart.
   Without it the endpoint returns 404. Check:
   `curl "https://weatherevidence.com/api/fr/ads-targets.json?key=…"`.
2. **Campaign.** In Google Ads, create a Search campaign named exactly **FR storm surge**. Set the location option to
   **Presence: people in or regularly in your targeted locations**. Use a daily budget of 10 €, manual CPC with a
   cap, the storm keywords (`docs/ads-trial-plan.md`), and the tracking suffix
   `utm_source=google&utm_medium=cpc&utm_campaign={campaignid}&utm_content={adgroupid}&utm_term={keyword}`.
   Give it one temporary location (for example Finistère) so Google accepts it, and **leave it paused**. The script
   replaces the location when a storm comes.
3. **Script.** Go to Tools → Bulk actions → Scripts → +.
   - Paste `fr-storm-surge.js` and put the key in `CONFIG.URL`.
   - Set `NOTIFY` to the email address that should get "switched on" and "switched off" messages.
   - Authorise it, then **Preview** with `DRY_RUN: true` and read the log.
4. When the log looks right, set `DRY_RUN: false`, save, and set the frequency to **Hourly**.

## What it does, and what it never does

- With storms in the window, it adds the new places first and only then removes the old ones, so an enabled campaign
  is never left without a location, which would mean the whole world. Then it enables the campaign.
- With no storm in the window, it pauses the campaign. It leaves the locations as they are.
- If our server can't be reached, it changes nothing.
- It never touches budgets, bids, keywords, ads or any other campaign. The always-on "FR evergreen" campaign keeps
  its France target and is not managed by the script.
- Départements are targeted by Google's own location id, matched by name with accents ignored. If a name doesn't
  match, the script logs it and uses a 45 km circle around the préfecture.
