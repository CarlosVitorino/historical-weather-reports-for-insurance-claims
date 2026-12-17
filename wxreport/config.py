"""Settings from the environment (or a local .env file). Nothing secret is ever committed."""
import os
import re
from dataclasses import dataclass
from pathlib import Path


def _load_dotenv(path: Path = Path(".env")) -> None:
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            v = v.strip()
            if v and v[0] in "\"'" and v.find(v[0], 1) > 0:
                v = v[1:v.find(v[0], 1)]  # quoted: keep what's inside, drop any trailing comment
            elif v.startswith("#"):
                v = ""  # "KEY=   # comment": empty
            else:
                v = re.split(r"\s+#", v, maxsplit=1)[0]  # unquoted: " # ..." is a comment
            os.environ.setdefault(k.strip(), v)


DEFAULT_FROM = "Weather Evidence <report@weatherevidence.com>"   # a sender on the domain verified in Resend


@dataclass(frozen=True)
class Settings:
    base_url: str
    data_dir: Path
    price_cents: int
    creem_api_key: str
    creem_product_id: str
    creem_webhook_secret: str
    creem_api_base: str
    resend_api_key: str
    resend_from: str
    admin_password: str
    fake_payments: bool
    legal_owner: str = ""        # legal name on /terms and /privacy; empty marks them as drafts
    legal_law: str = "Germany"
    legal_address: str = ""      # postal address for the imprint (Impressum) and privacy policy
    legal_vat_id: str = ""       # USt-IdNr., if one has been issued
    legal_phone: str = ""        # a second quick way to reach the operator, shown in the imprint
    legal_host: str = ""         # the web host for /fr/mentions-legales (LCEN): name | address | phone
    legal_mediator: str = ""     # consumer mediator for French buyers: name | website; empty = no mediation offered
    alert_email: str = ""        # where failures and new orders are reported; empty: SUPPORT_EMAIL
    backup_keep: int = 14        # nightly database copies kept in DATA_DIR/backups
    draft_ttl_hours: int = 24    # unpaid drafts older than this are deleted with their snapshots
    storm_sync: bool = True      # keep Storm Reports current from inside the server (STORM_SYNC=0 to turn off)
    warnings_sync: bool = True   # refresh /warnings every 15 min from NWS and MeteoAlarm (WARNINGS_SYNC=0 to turn off)
    umami_website_id: str = ""  # Umami (stats.huntingapps.io) website id; empty: no tracker, e.g. in development
    creem_product_id_fr: str = ""   # the French report: a creem product priced in EUR
    price_cents_fr: int = 999       # shown on the French pages, in euro cents incl. VAT (creem charges the product)
    indexnow_key: str = ""          # IndexNow (Bing): served at /<key>.txt; empty: no IndexNow submissions
    ads_targets_key: str = ""       # secret for /api/fr/ads-targets.json (Google Ads Script); empty: endpoint off
    ads_conversion_name: str = "Purchase"   # the Google Ads conversion action that paid orders are imported into

    @property
    def payments_ready(self) -> bool:
        return bool(self.creem_api_key and self.creem_product_id and self.creem_webhook_secret)

    @property
    def payments_ready_fr(self) -> bool:
        return bool(self.creem_api_key and self.creem_product_id_fr and self.creem_webhook_secret)

    def product_for(self, report_type: str | None) -> str:
        return self.creem_product_id_fr if (report_type or "").startswith("fr-") else self.creem_product_id

    @property
    def email_ready(self) -> bool:
        return bool(self.resend_api_key and self.resend_from)


def load() -> Settings:
    _load_dotenv()
    environment = os.environ.get("ENVIRONMENT", "production").strip().lower()
    if environment not in ("production", "development"):
        raise ValueError(f"ENVIRONMENT must be 'production' or 'development', not {environment!r}")
    key = os.environ.get("CREEM_API_KEY", "")
    default_base = "https://test-api.creem.io" if key.startswith("creem_test_") else "https://api.creem.io"
    return Settings(
        base_url=os.environ.get("BASE_URL", "http://localhost:8000").rstrip("/"),
        data_dir=Path(os.environ.get("DATA_DIR", "data")),
        price_cents=int(os.environ.get("PRICE_CENTS", "999")),
        creem_api_key=key,
        creem_product_id=os.environ.get("CREEM_PRODUCT_ID", ""),
        creem_webhook_secret=os.environ.get("CREEM_WEBHOOK_SECRET", ""),
        creem_api_base=os.environ.get("CREEM_API_BASE", default_base).rstrip("/"),
        resend_api_key=os.environ.get("RESEND_API_KEY", ""),
        resend_from=os.environ.get("RESEND_FROM", "") or DEFAULT_FROM,
        admin_password=os.environ.get("ADMIN_PASSWORD", ""),
        fake_payments=environment == "development",
        legal_owner=os.environ.get("LEGAL_OWNER", "").strip(),
        legal_law=os.environ.get("LEGAL_LAW", "").strip() or "Germany",
        legal_address=os.environ.get("LEGAL_ADDRESS", "").strip(),
        legal_vat_id=os.environ.get("LEGAL_VAT_ID", "").strip(),
        legal_phone=os.environ.get("LEGAL_PHONE", "").strip(),
        legal_host=os.environ.get("LEGAL_HOST", "").strip(),
        legal_mediator=os.environ.get("LEGAL_MEDIATOR", "").strip(),
        alert_email=os.environ.get("ALERT_EMAIL", "").strip(),
        backup_keep=int(os.environ.get("BACKUP_KEEP", "14")),
        draft_ttl_hours=int(os.environ.get("DRAFT_TTL_HOURS", "24")),
        storm_sync=os.environ.get("STORM_SYNC", "1").strip() not in ("0", "false", "no", ""),
        warnings_sync=os.environ.get("WARNINGS_SYNC", "1").strip() not in ("0", "false", "no", ""),
        umami_website_id=os.environ.get("UMAMI_WEBSITE_ID", "").strip(),
        creem_product_id_fr=os.environ.get("CREEM_PRODUCT_ID_FR", "").strip(),
        price_cents_fr=int(os.environ.get("PRICE_CENTS_FR", "999")),
        indexnow_key=os.environ.get("INDEXNOW_KEY", "").strip(),
        ads_targets_key=os.environ.get("ADS_TARGETS_KEY", "").strip(),
        ads_conversion_name=os.environ.get("ADS_CONVERSION_NAME", "Purchase").strip() or "Purchase",
    )
