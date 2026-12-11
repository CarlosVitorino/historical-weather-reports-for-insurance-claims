"""Paid orders back to Google Ads, without a Google tag or ad cookies (offline click conversions).

1. A visitor lands from an ad with auto-tagging on: the URL carries `gclid` (and, on some iPhone traffic, `gbraid` or
   `wbraid`). The server logs it as an `ad_click` event under the existing first-party visitor id. Nothing is set or
   read in the browser for this, and Umami never sees the click id (static/analytics.js strips it).
2. When an order is created, the visitor's latest click from the last 90 days is copied onto it.
3. On the confirm page, a buyer who came from an ad sees one unticked box: "tell Google Ads this purchase came from
   its ad". Only orders where it was ticked are reported. Google drops EEA conversions without granted
   "ad user data" consent anyway, so the box is both the legal basis and what makes the upload count.
4. `GET /api/ads-conversions.json|.csv?key=ADS_TARGETS_KEY` lists those paid orders. The Google Ads Script
   deploy/google-ads/purchase-conversions.js reads it hourly and imports them as the "Purchase" conversion.
5. Housekeeping forgets click ids after 90 days, when Google no longer accepts them.

Google receives the click id, the time, the amount and the currency. Never the email, address or order.
"""
import csv
import io
import re
from datetime import datetime, timezone

from .store import Store

KEYS = ("gclid", "gbraid", "wbraid")
WINDOW_DAYS = 90          # Google Ads accepts click conversions up to 90 days after the click
CONVERSION_NAME = "Purchase"
_VALID = re.compile(r"^[A-Za-z0-9_\-]{10,200}$")

CONSENT_TEXT = {
    "en": "Tell Google Ads that this purchase came from its ad. Google receives the ad-click code, the time and the "
          "amount, never your email or address. Optional; the report is the same either way.",
    "fr": "Indiquer à Google Ads que cet achat vient de son annonce. Google reçoit le code du clic, l'heure et le "
          "montant, jamais votre e-mail ni votre adresse. Facultatif ; le relevé est le même dans les deux cas.",
}


def from_query(params) -> dict:
    """The click ids in a landing URL's query string, if they look like click ids."""
    return {k: params[k] for k in KEYS if params.get(k) and _VALID.match(params[k])}


def consent_box(lang: str) -> str:
    return (f'<label class="consent"><input type="checkbox" name="ads_ok" value="1"> '
            f'{CONSENT_TEXT["fr" if lang == "fr" else "en"]}</label>')


def record_consent(store: Store, o: dict, ticked: bool, visitor: str | None) -> None:
    """Called on the way to payment. Only orders that carry a click id were asked."""
    if not any(o.get(k) for k in KEYS):
        return
    store.update(o["id"], ads_consent=1 if ticked else 0)
    store.log("ads_consent", visitor, o["id"], granted=ticked)


def _utc(iso: str) -> str:
    return datetime.fromisoformat(iso).astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def conversions(store: Store, days: int = 7, name: str = CONVERSION_NAME) -> list[dict]:
    """One row per reportable order, times in UTC. `days` is how far back to look (Google ignores repeats)."""
    return [{"order": o["id"], "gclid": o["gclid"], "gbraid": o["gbraid"], "wbraid": o["wbraid"],
             "conversion_name": name, "conversion_time_utc": _utc(o["paid_at"]),
             "value": round((o["amount_cents"] or 0) / 100, 2), "currency": o["currency"] or "EUR",
             "ad_user_data": "Granted", "ad_personalization": "Denied"}
            for o in store.ads_conversions(min(days, WINDOW_DAYS))]


def to_csv(rows: list[dict]) -> str:
    """Google Ads' click-conversion file (Goals → Conversions → Uploads), for a manual upload if the script fails.
    Only rows with a gclid: the file format has no column for gbraid or wbraid."""
    out = io.StringIO()
    out.write("Parameters:TimeZone=+0000\n")
    w = csv.writer(out, lineterminator="\n")
    w.writerow(["Google Click ID", "Conversion Name", "Conversion Time", "Conversion Value", "Conversion Currency",
                "Ad User Data", "Ad Personalization"])
    for r in rows:
        if r["gclid"]:
            w.writerow([r["gclid"], r["conversion_name"], r["conversion_time_utc"], f'{r["value"]:.2f}',
                        r["currency"], r["ad_user_data"], r["ad_personalization"]])
    return out.getvalue()
