import argparse
import sys
from pathlib import Path

from . import config, mailer, payments
from .markets.us import reporttypes
from .markets import MARKETS
from .markets.fr import KINDS as FR_KINDS
from .markets.us.geocode import AddressNotFound
from .markets.us.report import InvalidRequest, generate
from .snapshot import SourceUnavailable


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="wxreport", description="Historical loss-site weather report (PDF).")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("report", help="Generate a report for one address and loss date.")
    r.add_argument("--address", required=True)
    r.add_argument("--date", required=True, help="Local loss date, YYYY-MM-DD")
    r.add_argument("--lat", type=float)
    r.add_argument("--lon", type=float)
    r.add_argument("--out", type=Path, default=Path("reports"))
    r.add_argument("--type", default="property", choices=list(reporttypes.TYPES), help="Kind of report.")
    r.add_argument("--time", help="Local time HH:MM, for kinds that take one.")
    r.add_argument("--offline", action="store_true", help="Use only the stored snapshot; never fetch.")
    r.add_argument("--refresh", action="store_true", help="Discard the stored snapshot and re-retrieve all sources.")
    c = sub.add_parser("check", help="Check the production settings: creem key and product, Resend, legal pages.")
    c.add_argument("--email-to", help="Also send a test email to this address through Resend.")
    sub.add_parser("backup", help="Copy the database to DATA_DIR/backups now (also runs daily inside the server).")
    s = sub.add_parser("storms", help="Storm Reports data: first load, or refresh the last days now.")
    s.add_argument("action", choices=["backfill", "refresh", "relink", "status"])
    f = sub.add_parser("fr-report", help="Generate a French report (Météo-France) for one address and loss date.")
    f.add_argument("--address", required=True)
    f.add_argument("--date", required=True, help="Local loss date, YYYY-MM-DD")
    f.add_argument("--lat", type=float)
    f.add_argument("--lon", type=float)
    f.add_argument("--out", type=Path, default=Path("reports"))
    f.add_argument("--type", default="autre", choices=sorted(FR_KINDS),
                   help="Claim type: decides what page 1 puts first (every report holds all the data).")
    f.add_argument("--offline", action="store_true", help="Use only the stored snapshot; never fetch.")
    f.add_argument("--refresh", action="store_true", help="Discard the stored snapshot and re-retrieve all sources.")
    w = sub.add_parser("fr-wind", help="French storm pages data (/fr/tempetes): load gusts from Météo-France files.")
    w.add_argument("action", choices=["sync", "latest", "status"])
    w.add_argument("--dep", action="append", help="Only this département (repeatable), e.g. --dep 29")
    b = sub.add_parser("be-storms", help="Belgian storm pages data (/be/tempetes): the RMI's storm days (also runs "
                                         "daily inside the server unless BE_STORM_SYNC=0).")
    b.add_argument("action", choices=["sync", "status"])
    t = sub.add_parser("fr-ads-targets", help="Where a storm hit France recently: the places for the paid storm-surge "
                                              "campaign (towns with 100 km/h gusts or hail, départements under "
                                              "orange/red vigilance).")
    t.add_argument("--days", type=int, default=42, help="Window: storms of the last N days (default 42).")
    t.add_argument("--csv", action="store_true", help="CSV for Google Ads Editor instead of JSON.")
    t.add_argument("--no-refresh", action="store_true", help="Don't read the latest vigilance bulletins first.")
    n = sub.add_parser("indexnow", help="Submit the live sitemap's new and changed URLs to IndexNow (Bing) now "
                                        "(also runs daily inside the server).")
    n.add_argument("--all", action="store_true", help="Submit every URL, not only new and changed ones.")
    v = sub.add_parser("archive", help="Spain, Switzerland, UK, Portugal: save the official observations their weather "
                                       "services delete after hours or days (also runs inside the server when "
                                       "ARCHIVE_COUNTRIES is set).")
    v.add_argument("action", choices=["run", "status"])
    v.add_argument("--country", action="append", help="Only this country (repeatable): es, ch, uk, pt. "
                                                      "Default for run: ARCHIVE_COUNTRIES.")
    a = ap.parse_args(argv)
    if a.cmd == "archive":
        return archive_cmd(a.action, a.country)
    if a.cmd == "indexnow":
        return indexnow_cmd(a.all)
    if a.cmd == "fr-ads-targets":
        return fr_ads_targets_cmd(a.days, a.csv, not a.no_refresh)
    if a.cmd == "fr-wind":
        return fr_wind_cmd(a.action, a.dep)
    if a.cmd == "be-storms":
        from .markets.be import storms as be_storms
        store = be_storms.StormStore(config.load().data_dir)
        if a.action == "sync":
            be_storms.sync(store)
        days = store.storm_days()
        print(f"synced {store.synced or 'never'}: {len(days)} storm days"
              + (f", latest {days[0].day} ({days[0].top['kmh']:.0f} km/h at {days[0].top['name']})" if days else ""))
        return 0
    if a.cmd == "fr-report":
        from .markets.fr import geocode as fr_geocode, report as fr_report
        try:
            path, rid = fr_report.generate(a.address, a.date, out_dir=a.out, lat=a.lat, lon=a.lon,
                                           offline=a.offline, refresh=a.refresh, report_type=f"fr-{a.type}")
        except (fr_report.InvalidRequest, fr_geocode.AddressNotFound, SourceUnavailable) as e:
            print(f"error: {e}", file=sys.stderr)
            return 2
        print(f"{rid}\n{path}")
        return 0
    if a.cmd == "check":
        return check(a.email_to)
    if a.cmd == "storms":
        return storms_cmd(a.action)
    if a.cmd == "backup":
        from .housekeeping import backup_db
        from .store import Store
        cfg = config.load()
        print(backup_db(cfg, Store(cfg.data_dir / "app.db")))
        return 0
    try:
        path, rid = generate(a.address, a.date, out_dir=a.out, lat=a.lat, lon=a.lon, offline=a.offline,
                             refresh=a.refresh, report_type=a.type, event_time=a.time)
    except (InvalidRequest, AddressNotFound, SourceUnavailable) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print(f"{rid}\n{path}")
    return 0


def archive_cmd(action: str, countries: list[str] | None) -> int:
    from . import archive
    cfg = config.load()
    if action == "status":
        for row in archive.status(cfg.data_dir):
            print(f"{row['country']}  {row['bytes'] / 1e6:9.1f} MB  {row['files']:7d} files  "
                  f"last ok: {row['last_ok'] or '-'}  {row['source']}")
            if row["missing_key"]:
                print(f"    needs {row['missing_key']}")
            if row["last_error"]:
                print(f"    last error: {row['last_error']}")
        print(f"switched on in the server: {', '.join(archive.enabled_countries()) or 'none'} (ARCHIVE_COUNTRIES)")
        return 0
    todo = archive.enabled_countries(",".join(countries)) if countries else archive.enabled_countries()
    if not todo:
        print("error: no country: pass --country or set ARCHIVE_COUNTRIES", file=sys.stderr)
        return 2
    failed = 0
    for c in todo:
        try:
            print(f"{c}: {archive.run_once(cfg.data_dir, c)} new files")
        except Exception as e:  # noqa: BLE001 — report every country, then fail
            print(f"{c}: error: {e}", file=sys.stderr)
            failed += 1
    return 1 if failed else 0


def indexnow_cmd(everything: bool) -> int:
    import requests
    from . import indexnow
    cfg = config.load()
    if not indexnow.enabled(cfg):
        print("error: set INDEXNOW_KEY (8-128 letters, digits or dashes) and an https BASE_URL", file=sys.stderr)
        return 2
    key = requests.get(f"{cfg.base_url}/{cfg.indexnow_key}.txt", timeout=30)
    if key.status_code != 200 or key.text.strip() != cfg.indexnow_key:
        print(f"error: {cfg.base_url}/{cfg.indexnow_key}.txt does not serve the key; restart the server with "
              "INDEXNOW_KEY set first", file=sys.stderr)
        return 2
    sitemap = requests.get(f"{cfg.base_url}/sitemap.xml", timeout=60)
    sitemap.raise_for_status()
    print(indexnow.run_once(cfg, sitemap.text, force=everything), "URLs submitted")
    return 0


def storms_cmd(action: str) -> int:
    from .markets.us import storms
    db = storms.StormDB(config.load().data_dir / "storms.db")
    if action == "backfill":
        print(storms.backfill(db))
    elif action == "refresh":
        print(storms.refresh(db), "reports in the last 3 days")
    elif action == "relink":
        print(db.relink(), "report-city links")
    live = storms.live_cities(db)
    print(f"{db.count()} reports, NCEI through {db.get_meta('ncei_through')}, last sync {db.get_meta('synced')}")
    print(f"{len(live)} city pages since {storms.PAGES_SINCE}: " +
          ", ".join(sorted(storms.CITIES[g].label for g in live)))
    return 0


def fr_ads_targets_cmd(days: int, as_csv: bool, refresh: bool) -> int:
    import json
    from .markets.fr import adtargets, storms, wind
    db = wind.WindDB(config.load().data_dir / "fr_wind.db")
    if refresh:
        print(adtargets.refresh_vigilance(db), "vigilance days read", file=sys.stderr)
    by_town = storms.all_storm_days(db)
    towns = [(storms.COMMUNES[i], d) for i, d in by_town.items()]
    data = adtargets.build(db, towns, window_days=days)
    print(adtargets.to_csv(data) if as_csv else json.dumps(data, ensure_ascii=False, indent=1))
    return 0


def fr_wind_cmd(action: str, deps: list[str] | None) -> int:
    from .markets.fr import wind
    db = wind.WindDB(config.load().data_dir / "fr_wind.db")
    if action in ("sync", "latest"):
        print(wind.sync(db, deps, latest_only=action == "latest"), "station-days stored")
    if action in ("sync", "latest"):
        from .markets.fr import storms
        print(wind.sync_vigilance(db, storms.vigilance_days_needed(db)), "vigilance days read")
        from datetime import datetime, timezone
        db.set_meta("synced", datetime.now(timezone.utc).replace(microsecond=0).isoformat())
    from .markets.fr import storms
    by_town = storms.all_storm_days(db)
    live = storms.live(by_town)
    print(f"last sync {db.get_meta('synced')}; {len(db.storm_days(500))} national storm days since {wind.HISTORY_FROM}; "
          f"{len(live)} town pages since {storms.PAGES_SINCE}: "
          + ", ".join(sorted(storms.COMMUNES[i].label for i in live)))
    import json
    from datetime import date
    data = {"towns": [(storms.COMMUNES[i], by_town[i]) for i in live], "national": db.storm_days(500)}
    wanted = storms.candidates(data, date.today())
    done = set(json.loads(db.get_meta("released") or "{}")) & set(wanted)
    print(f"search engines: {len(done)} of {len(wanted)} indexable storm pages released, "
          f"{storms.DAILY_RELEASE} more a day (the server releases them as it builds the sitemap)")
    return 0


def _check_market(cfg, m, mode: str, product: str = "") -> tuple[list[str], list[str]]:
    """The creem product that charges a market's report (or its multi-day report): set, one-time, in the market's
    currency, at the shown price."""
    md = product == config.MULTIDAY
    env = f"CREEM_{'MULTIDAY_' if md else ''}PRODUCT_ID{m.env_suffix}"
    price_env = f"{'MULTIDAY_' if md else ''}PRICE_CENTS{m.env_suffix}"
    what = f"{m.name} multi-day" if md else m.name
    if not cfg.product_id(m.code, product):
        if m.primary and not md:
            return [f"{env} must be set"], []
        return [], [f"{what}{f' ({m.prefix})' if m.prefix else ''}: {env} not set, its orders cannot be paid"]
    if not (cfg.creem_api_key and cfg.creem_webhook_secret):
        return [], []
    problems = []
    try:
        prod = payments.get_product(cfg, cfg.product_id(m.code, product))
    except payments.PaymentError as e:
        return [f"creem {mode} {what}: {e}"], []
    note = (f"creem {mode} {what}: product {prod.get('name')!r} {prod.get('price')} {prod.get('currency')} "
            f"({prod.get('billing_type')}, tax {prod.get('tax_mode')}, {prod.get('status')})")
    if str(prod.get("currency") or m.currency).upper() != m.currency:
        problems.append(f"the {what} creem product is in {prod.get('currency')}, not {m.currency}")
    if prod.get("price") != cfg.price_cents(m.code, product):
        problems.append(f"the {what} creem product costs {prod.get('price')} but the site shows "
                        f"{price_env}={cfg.price_cents(m.code, product)}")
    if prod.get("billing_type") not in (None, "onetime"):
        problems.append(f"the {what} creem product is {prod.get('billing_type')}, not a one-time payment")
    if m.prices_include_tax and prod.get("tax_mode") not in (None, "inclusive"):
        problems.append(f"the {what} creem product adds tax on top of the price the pages show: set its tax to "
                        "included in the price")
    return problems, [note]


def check(email_to: str | None) -> int:
    """Every setting a live sale depends on, with what is wrong. Exit 1 if anything would break a sale."""
    cfg = config.load()
    problems, notes, warns = [], [], []
    if cfg.fake_payments:
        problems.append("ENVIRONMENT=development: every order is marked paid without charging")
    if not cfg.base_url.startswith("https://"):
        problems.append(f"BASE_URL is {cfg.base_url}; creem's redirect and webhook need the public https origin")
    mode = "TEST mode" if "test-api" in cfg.creem_api_base else "LIVE"
    if not (cfg.creem_api_key and cfg.creem_webhook_secret):
        problems.append("CREEM_API_KEY and CREEM_WEBHOOK_SECRET must both be set")
    for m in MARKETS.values():
        for product in ("", config.MULTIDAY):
            p, n = _check_market(cfg, m, mode, product)
            problems += p
            notes += n
    if not cfg.email_ready:
        problems.append("RESEND_API_KEY is not set: reports and alerts are not emailed")
    else:
        notes.append(f"email from {cfg.resend_from}, replies to {mailer.SUPPORT_EMAIL}, alerts to "
                     f"{cfg.alert_email or mailer.SUPPORT_EMAIL}")
        if email_to:
            ok, info = mailer._send(cfg, {"to": [email_to], "subject": "Weather Evidence test email",
                                          "text": "If you can read this, Resend accepts the key and the sender."})
            (notes if ok else problems).append(f"test email to {email_to}: {'sent, id ' + info if ok else info}")
    if not (cfg.legal_owner and cfg.legal_address):
        problems.append("LEGAL_OWNER and LEGAL_ADDRESS must be set, or the legal pages and imprint say Draft")
    for m in MARKETS.values():
        if cfg.product_id(m.code) and m.setup_check:   # on sale: the market's own settings (legal pages, data syncs)
            p, w = m.setup_check(cfg)
            problems += p
            warns += w
    if cfg.admin_password in ("", "change-me"):
        problems.append("ADMIN_PASSWORD is empty or still the example value")
    for n in notes:
        print(f"ok    {n}")
    for w in warns:
        print(f"WARN  {w}")
    for p in problems:
        print(f"FAIL  {p}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
