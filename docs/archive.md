# Saving observations that expire (Spain, Switzerland, UK, Portugal)

The US and France keep years of station history online, so their reports fetch the data when an order arrives.
Four countries we looked at publish only a short rolling window of the data a claim needs. Unless we save it at the
time, a report for last month's storm can't be made. `wxreport/archive/` saves it from the day it is switched on.
After about three months of saving, those countries could sell reports for loss dates since saving began, and only
for those dates. The site must say so.

| Country | What is saved | Online for | How often we save | Key | Licence (checked 2026-12-24) |
|---|---|---|---|---|---|
| Spain (`es`) | AEMET hourly readings, every station (gust `vmax` included) | 12–24 h | every 6 h | `AEMET_API_KEY` (free) | Commercial reuse allowed, credit "© AEMET" ([nota legal](https://www.aemet.es/es/nota_legal)) |
| Switzerland (`ch`) | MeteoSwiss hail radar: POH and MESHS, 5-minute and daily-max HDF5 | 14 days | every 6 h, 1 Apr–30 Sep only | none | CC BY 4.0, credit "Source: MeteoSwiss" (STAC collection licence) |
| UK (`uk`) | Met Office DataHub Land Observations, ~150 sites, hourly incl. gusts | 48 h | daily (free plan: 360 calls/day) | `METOFFICE_API_KEY` (free) | Saving allowed; resale "in original form" forbidden (terms of 15 Aug 2024, clause 3.2.2). **Ask before selling.** |
| Portugal (`pt`) | IPMA hourly readings, ~230 stations (mean wind only, **no gust**) | 24 h | every 6 h | none | Copying allowed only without profit purpose ([api.ipma.pt](https://api.ipma.pt/) terms). **Ask before selling.** |

Not saved, because it stays online: AEMET daily values (day's max gust and its time), MeteoSwiss station data,
the UK's MIDAS Open (yearly, OGL).

## Switching it on

In `deploy/.env`:

```
ARCHIVE_COUNTRIES=es,ch,uk,pt
AEMET_API_KEY=...        # https://opendata.aemet.es/centrodedescargas/altaUsuario (key arrives by email)
METOFFICE_API_KEY=...    # https://datahub.metoffice.gov.uk/ → subscribe to "Land Observations" (free plan)
```

Restart the container. Each country runs in its own background thread inside the server. A country whose key is
missing records the error and the others carry on. Check with `wxreport archive status` (disk use, last good run,
last error). Run once by hand with `wxreport archive run --country pt`.

The UK has no "list all sites" call, so the first week also spends spare calls finding sites (asking for the nearest
site to about 1,170 points on a 25 km grid). The full site list is saved from about day 7. Switzerland saves nothing
until 1 April 2027, because MeteoSwiss only computes hail from April to September.

## Where it goes

`DATA_DIR/archive/<country>/<source>/YYYY/MM/DD/`: each response exactly as the service sent it (gzipped, except the
HDF5 hail files, which are already compressed). `manifest.jsonl` (one per month) records the URL, retrieval time,
SHA-256 and size of each one, so a report built later can show where every reading came from. A response identical to
the previous one is not saved again. `deploy/backup-offsite.sh` already copies all of `DATA_DIR` to the Storage Box,
so the archive is backed up with no change.

## Storage and cost

Measured on 2026-12-24 where possible, estimated otherwise:

| Country | Per save | Per day | Per month | Basis |
|---|---|---|---|---|
| Spain | ~0.6–1 MB | ~2.5–4 MB | **~75–120 MB** | estimate (needs a key to measure): ~850 stations × up to 24 h of JSON, gzipped |
| Switzerland | 580 files a day, ~24 KB each in winter | ~14 MB (empty winter files) to ~30 MB (summer, est.) | **0 Oct–Mar, ~0.4–0.9 GB Apr–Sep** | measured winter file size; summer files hold hail areas, assumed up to ~2× |
| UK | ~3 KB per site | ~0.5 MB | **~15 MB** | estimate: 150 sites × 48 h of JSON, gzipped |
| Portugal | 78 KB | 0.3 MB | **~10 MB** | measured |
| **Total** | | | **~0.1–0.15 GB/month Oct–Mar, ~0.5–1 GB/month Apr–Sep** | |

It accumulates: about **6 GB after the first year** (worst case ~7.5 GB), and about 6 GB more each year after.

Cost on the current hosting (shared Hetzner host plus a Storage Box for the off-site copy):

- The server's own disk and the 1 TB Storage Box (BX11, €3.20/month + VAT, flat) are already paid for, so the
  extra cost is **€0 until the archive fills them**, which at this rate takes decades.
- If it had to be paid per GB (a Hetzner volume, about €0.044–0.05/GB/month): about €0.05/month after 3 months,
  €0.30/month after a year, €1/month after three years, doubled for the off-site copy.
- Downloads are inbound traffic, free at Hetzner. CPU is negligible. The first Swiss run of a season downloads 14
  days of files (~8,000), about an hour in the background.

The Swiss hail files are 85% of the total. Keeping only the daily-maximum files (4 a day instead of 580) would cut
them to ~3 MB a month, but would lose the time of the hail. That is worth keeping at this price.

## Before a country goes on sale

1. Licence: Spain and Switzerland allow commercial reuse with credit. The UK and Portugal need written permission
   (emails to the Met Office licensing team and IPMA).
2. Portugal's hourly file has no gusts, and insurers' thresholds are gusts. A Portuguese report would show mean wind
   only, unless IPMA supplies gusts.
3. The report and the order page must say that dates before saving began can't be covered.
4. Price: 14,99 € incl. VAT, as in France and Belgium, unless another provider in that country sells a comparable
   report for about 9,99 € (founder's decision, 2026-12-24).
