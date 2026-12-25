"""Settings from the environment (or a local .env file). Nothing secret is ever committed."""
import os
import re
from dataclasses import dataclass, field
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


DEFAULT_PRICE_CENTS = 999
# A market whose price differs when PRICE_CENTS_<CODE> is unset. Belgium: 14,99 € (no one sells this report for less
# there; the private certificates start at 29 €, the RMI attestation is 62 € excl. VAT).
MARKET_PRICE_CENTS = {"be": 1499}
# The multi-day report (wxreport/multiday): one address, 1 to 31 days, the same price in every market and whatever the
# number of days (29.99 in the market's currency). Each market charges it through its own creem product.
MULTIDAY = "multiday"
MULTIDAY_PRICE_CENTS = 2999
DEFAULT_FROM = "Weather Evidence <report@weatherevidence.com>"   # a sender on the domain verified in Resend


@dataclass(frozen=True)
class Settings:
    base_url: str
    data_dir: Path
    creem_api_key: str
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
    # Per market (wxreport/markets), by market code: the creem product that charges its report, and the price its pages
    # show, in cents of the market's currency (EU markets: VAT included). Env: CREEM_PRODUCT_ID and PRICE_CENTS for the
    # US, CREEM_PRODUCT_ID_<CODE> and PRICE_CENTS_<CODE> for the others (CREEM_PRODUCT_ID_FR, PRICE_CENTS_FR).
    products: dict = field(default_factory=dict)
    prices: dict = field(default_factory=dict)
    # The multi-day report, per market: CREEM_MULTIDAY_PRODUCT_ID (US), CREEM_MULTIDAY_PRODUCT_ID_<CODE> (others), and
    # MULTIDAY_PRICE_CENTS(_<CODE>) when its price ever differs from MULTIDAY_PRICE_CENTS.
    multiday_products: dict = field(default_factory=dict)
    multiday_prices: dict = field(default_factory=dict)
    indexnow_key: str = ""          # IndexNow (Bing): served at /<key>.txt; empty: no IndexNow submissions
    ads_targets_key: str = ""       # secret for /api/fr/ads-targets.json (Google Ads Script); empty: endpoint off
    ads_conversion_name: str = "Purchase"   # the Google Ads conversion action that paid orders are imported into

    def product_id(self, market: str, product: str = "") -> str:
        """The creem product that charges a market's report ("") or its multi-day report (MULTIDAY)."""
        return (self.multiday_products if product == MULTIDAY else self.products).get(market, "")

    def price_cents(self, market: str, product: str = "") -> int:
        if product == MULTIDAY:
            return self.multiday_prices.get(market, MULTIDAY_PRICE_CENTS)
        return self.prices.get(market, MARKET_PRICE_CENTS.get(market, DEFAULT_PRICE_CENTS))

    def checkout_ready(self, market: str, product: str = "") -> bool:
        """creem can charge this market's report: the key, its product and the webhook secret are all set."""
        return bool(self.creem_api_key and self.product_id(market, product) and self.creem_webhook_secret)

    @property
    def email_ready(self) -> bool:
        return bool(self.resend_api_key and self.resend_from)


def per_market(name: str) -> dict[str, str]:
    """NAME (the US) and NAME_<CODE> (another market) from the environment → {market code: value}, empty ones left out."""
    out = {}
    for k, v in os.environ.items():
        code = "us" if k == name else k[len(name) + 1:].lower() if k.startswith(name + "_") else ""
        if len(code) == 2 and code.isalpha() and v.strip():
            out[code] = v.strip()
    return out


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
        creem_api_key=key,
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
        products=per_market("CREEM_PRODUCT_ID"),
        prices={k: int(v) for k, v in per_market("PRICE_CENTS").items()},
        multiday_products=per_market("CREEM_MULTIDAY_PRODUCT_ID"),
        multiday_prices={k: int(v) for k, v in per_market("MULTIDAY_PRICE_CENTS").items()},
        indexnow_key=os.environ.get("INDEXNOW_KEY", "").strip(),
        ads_targets_key=os.environ.get("ADS_TARGETS_KEY", "").strip(),
        ads_conversion_name=os.environ.get("ADS_CONVERSION_NAME", "Purchase").strip() or "Purchase",
    )
