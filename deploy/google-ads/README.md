# Google Ads scripts

Two scripts, both reading our own server, neither needing a developer token:
- `fr-storm-surge.js`: the French storm-surge campaign's places (below).
- `purchase-conversions.js`: paid orders as the "Purchase" conversion (last section).

## French storm-surge campaign

`fr-storm-surge.js` is a Google Ads Script that runs every hour. It shows the "FR storm surge" campaign only where a
storm hit France in the last 42 days, and pauses the campaign when there has been no storm. Its data comes from our
own server (`/api/fr/ads-targets.json`). It uses no Google Ads API developer token and stores no click data.

## Where the places come from

`wxreport/markets/fr/adtargets.py`. Every source is already used for the reports:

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

## Purchase conversions (`purchase-conversions.js`)

Paid orders become Google Ads **offline click conversions**, with no Google tag and no ad cookie. How the server
gets the click id and what it sends: `wxreport/adclicks.py`. Only buyers who came from an ad and ticked "tell Google
Ads this purchase came from its ad" before paying are sent. Google needs granted *Ad User Data* consent to count an
EEA conversion, so that box is what makes the upload count.

Setup (once):
1. Google Ads: auto-tagging on, and an imported conversion action named **Purchase** (`docs/google-ads-setup-fr.md`,
   step 2b).
2. Server: `ADS_TARGETS_KEY` is already set for the storm script, and the same key opens
   `https://weatherevidence.com/api/ads-conversions.json?key=…` (and `.csv`). Optional: `ADS_CONVERSION_NAME` if the
   action has another name.
3. Tools → Bulk actions → Scripts → **+**. Paste `purchase-conversions.js` and put the key in `CONFIG.URL`.
   Authorise it and **Run** with `DRY_RUN: true`.
4. Tools → Bulk actions → **Uploads**: the preview lists the rows with no errors (with no sale yet it says "Nothing
   to upload" in the script log; that's fine).
5. Set `DRY_RUN: false`, save, and set the frequency to **Hourly**.

What to expect:
- Imported sales appear in Goals → Conversions about 3 hours after an upload, dated at the original ad click.
- The script re-sends the last 3 days each hour. Google counts a click id + conversion name + time once.
- Refunds after an upload are not taken back. At this volume, adjust by hand if needed.
- iPhone clicks that carry only `gbraid`/`wbraid` (no `gclid`) are kept but not sent: the file import has no column
  for them. The script logs how many there were.
- If Google rejects the *Ad User Data* or *Ad Personalization* column in the preview, the account's upload template
  has other column names: download it from Goals → Uploads and match the names in the script.
- Manual fallback: download `/api/ads-conversions.csv?key=…&days=90` and upload it in Goals → Conversions → Uploads.
