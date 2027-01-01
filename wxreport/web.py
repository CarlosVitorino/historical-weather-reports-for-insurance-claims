"""The web app: each market's pages (markets/<code>/web.py), and what they share: visitor tracking, rate limits,
the creem webhook, report downloads, the sitemap, and /admin (visitors, funnel, sales and orders, behind
ADMIN_PASSWORD, HTTP Basic auth).
"""
import importlib
import json
import logging
import re
import secrets
from contextlib import asynccontextmanager
from pathlib import Path
from urllib.parse import urlparse

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, PlainTextResponse, RedirectResponse, Response
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.staticfiles import StaticFiles

from . import adclicks, archive, config, housekeeping, indexnow, payments, seo, site, wxwarnings
from .appctx import AppContext
from .fulfil import Fulfiller
from .markets import MARKETS, home_alternates
from .ratelimit import Limiter
from .store import Store, now

# never indexed: order and status pages, the free check's answers, the admin and the API
PRIVATE_PATHS = ("/admin", "/api/", "/webhooks/", *(p for m in MARKETS.values() for p in m.private_paths))
VISITOR_COOKIE = "vid"
# Crawlers and monitors, by their own name: not visitors. They keep full access to every page.
BOT = re.compile(r"bot\b|crawl|spider|slurp|headless|lighthouse|preview|facebookexternalhit|python-|curl|wget|okhttp|"
                 r"go-http|axios|scrapy|monitor|uptime", re.I)
NO_STATS_COOKIE = "nostats"   # set by the "Don't count this browser" switch in /admin

def create_app(cfg: config.Settings | None = None, store: Store | None = None,
               limiter: Limiter | None = None, warnings: "wxwarnings.Warnings | None" = None,
               **resources) -> FastAPI:
    """resources: a market's own databases, for tests (storm_db for the US, wind_db for France)."""
    cfg = cfg or config.load()
    store = store or Store(cfg.data_dir / "app.db")
    fulfiller = Fulfiller(cfg, store)
    limiter = limiter or Limiter()
    warnings = warnings or wxwarnings.Warnings(cfg.data_dir)
    site.configure_analytics(cfg.umami_website_id, cfg.base_url)
    on_startup = []

    @asynccontextmanager
    async def lifespan(_app):
        fulfiller.resume()   # orders interrupted by a restart
        housekeeping.start(cfg, store)   # stale drafts and the nightly database copy
        if cfg.warnings_sync:
            warnings.start()   # /warnings: NWS and MeteoAlarm every 15 minutes
        for start in on_startup:   # each market's own background work (storm data syncs)
            start()
        archive.start(cfg.data_dir)   # ARCHIVE_COUNTRIES: save ES/CH/UK/PT observations before they expire
        indexnow.start(cfg, sitemap_xml)   # Bing: daily, the sitemap's new and changed URLs (needs INDEXNOW_KEY)
        yield

    app = FastAPI(title=site.BRAND, docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)
    app.state.cfg, app.state.store, app.state.fulfiller, app.state.limiter = cfg, store, fulfiller, limiter
    security = HTTPBasic(realm="admin")
    app.mount("/static", StaticFiles(directory=Path(__file__).parent / "static"), name="static")

    @app.middleware("http")
    async def rate_limit(request: Request, call_next):
        client = request.client.host if request.client else "unknown"
        if limiter.allow(request.method, request.url.path, client):
            return await call_next(request)
        store.log("rate_limited", path=request.url.path, method=request.method)
        if request.url.path.startswith("/api/"):
            return Response('{"ok": false, "error": "rate_limited"}', status_code=429, media_type="application/json",
                            headers={"Retry-After": "600"})
        body = site.inner('<h1>Too many requests</h1><div class="panel"><p class="err">That was a lot of requests in a '
                          'short time. Please wait a few minutes and try again.</p></div>')
        return HTMLResponse(site.layout("Too many requests", body, description="", nav="", footer=""),
                            status_code=429, headers={"Retry-After": "600"})

    @app.middleware("http")
    async def seo_headers(request: Request, call_next):
        path = request.url.path
        if path != "/" and path.endswith("/") and not path.startswith(("/static", "/api", "/webhooks")):
            q = f"?{request.url.query}" if request.url.query else ""
            return RedirectResponse(path.rstrip("/") + q, status_code=301)   # one URL per page
        resp = await call_next(request)
        if path.startswith(PRIVATE_PATHS):
            resp.headers["X-Robots-Tag"] = "noindex, nofollow"
        return resp

    @app.middleware("http")
    async def visitor(request: Request, call_next):
        vid = request.cookies.get(VISITOR_COOKIE)
        request.state.new_visitor = vid is None
        request.state.vid = vid or secrets.token_hex(8)
        resp = await call_next(request)
        if request.state.new_visitor and not request.url.path.startswith(("/webhooks", "/admin", "/healthz")):
            resp.set_cookie(VISITOR_COOKIE, request.state.vid, max_age=365 * 86400, httponly=True, samesite="lax")
        return resp

    def order_or_404(oid: str, token: str) -> dict:
        o = store.get(oid)
        if not o or not secrets.compare_digest(o["token"], token):
            raise HTTPException(404)
        return o

    def log_view(request: Request, kind: str = "page_view") -> None:
        """A visit, with where it came from: referrer host, utm_* tags, and the landing path for content pages.
        Browsers the owner excluded in /admin (cookie nostats=1) are not counted, here or in Umami."""
        if request.cookies.get(NO_STATS_COOKIE) == "1":
            return
        if BOT.search(request.headers.get("user-agent") or "bot"):
            return
        # Same rule as static/analytics.js: a Chinese browser's first page is not counted, its second is (the site has
        # no Chinese pages, and these visits are almost all one-page robots).
        if request.state.new_visitor and (request.headers.get("accept-language") or "").lower().startswith("zh"):
            return
        ref = request.headers.get("referer") or ""
        host = urlparse(ref).hostname or ""
        detail = {}
        if host and host != request.url.hostname:
            detail["referrer"] = host
        for k in ("utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content"):
            if request.query_params.get(k):
                detail[k] = request.query_params[k][:100]
        if request.url.path != "/":
            detail["path"] = request.url.path
        if request.query_params.get("from") == "check":
            detail["from"] = "check"   # the order page, opened from a free check result
        store.log(kind, request.state.vid, **detail)
        if clicks := adclicks.from_query(request.query_params):   # Google Ads auto-tagging; kept apart, see adclicks
            store.log("ad_click", request.state.vid, **clicks)

    base = cfg.base_url
    ctx = AppContext(cfg, store, fulfiller, limiter, warnings, log_view, order_or_404, resources, on_startup)
    from .multiday.web import register_all as multiday_pages
    multiday_pages(app, ctx)          # the multi-day report's page in each market, before any market's catch-all route
    for market in MARKETS.values():   # each market's pages, under its prefix
        importlib.import_module(f"{market.package}.web").register(app, ctx)

    app.state.warnings = warnings

    @app.get("/robots.txt", response_class=PlainTextResponse)
    def robots():
        return seo.robots(base)

    def sitemap_xml() -> str:
        entries, alternates = [], {path: home_alternates(base) for m in MARKETS.values() for _, path in m.homes}
        for part in ctx.sitemap:   # each market's pages
            e, a = part()
            entries += e
            alternates |= a
        return seo.sitemap(base, entries, alternates)

    @app.get("/sitemap.xml")
    def sitemap():
        return Response(sitemap_xml(), media_type="application/xml")

    if indexnow.valid_key(cfg.indexnow_key):
        @app.get(f"/{cfg.indexnow_key}.txt", response_class=PlainTextResponse)
        def indexnow_key():   # proves to IndexNow that the key belongs to this site
            return cfg.indexnow_key

    @app.get("/api/ads-conversions.json")
    @app.get("/api/ads-conversions.csv")
    def ads_conversions(request: Request, key: str = "", days: int = 7):
        """Paid orders the buyer agreed to report, for the Google Ads Script (wxreport/adclicks.py).
        Same secret as the storm targets (ADS_TARGETS_KEY); without it the endpoint doesn't exist."""
        if not cfg.ads_targets_key or not secrets.compare_digest(key.encode(), cfg.ads_targets_key.encode()):
            raise HTTPException(404)
        rows = adclicks.conversions(store, max(1, days), cfg.ads_conversion_name)
        headers = {"Cache-Control": "no-store", "X-Robots-Tag": "noindex"}
        if request.url.path.endswith(".csv"):
            return PlainTextResponse(adclicks.to_csv(rows), media_type="text/csv; charset=utf-8", headers=headers)
        return Response(json.dumps({"conversions": rows}), media_type="application/json", headers=headers)

    @app.get("/orders/{oid}/{token}/report.pdf")
    def download(request: Request, oid: str, token: str):
        o = order_or_404(oid, token)
        if o["status"] != "ready" or not o["pdf_path"] or not Path(o["pdf_path"]).exists():
            raise HTTPException(404)
        store.log("download", request.state.vid, oid)
        return FileResponse(o["pdf_path"], media_type="application/pdf", filename=f"{o['report_id']}.pdf")

    # -- creem webhook ----------------------------------------------------------------------
    @app.post("/webhooks/creem")
    async def creem_webhook(request: Request):
        raw = await request.body()
        if not cfg.creem_webhook_secret:
            raise HTTPException(503, "webhook secret not configured")
        if not payments.verify_signature(raw, request.headers.get("creem-signature"), cfg.creem_webhook_secret):
            raise HTTPException(401, "bad signature")
        try:
            ev = json.loads(raw)
            etype, obj = ev["eventType"], ev.get("object") or {}
        except (ValueError, KeyError):
            raise HTTPException(400, "malformed event")
        if ev.get("id") and store.seen_webhook(ev["id"]):
            return {"ok": True, "duplicate": True}
        oid = payments.order_id_for(etype, obj, store)
        store.log("webhook", order_id=oid, event=etype)
        if etype == "checkout.completed" and oid and store.get(oid):
            order = obj.get("order") or {}
            product = order.get("product") or (obj.get("product") or {}).get("id")
            if product and product not in {*cfg.products.values(), *cfg.multiday_products.values()}:  # not ours
                store.log("webhook_ignored", order_id=oid, event=etype, product=product)
                return {"ok": True, "ignored": "other product"}
            amount = order.get("amount_paid", order.get("amount"))
            if store.transition(oid, ("draft", "checkout"), "paid", paid_at=now(), amount_cents=amount,
                                currency=order.get("currency"), creem_order_id=order.get("id"),
                                checkout_id=obj.get("id")):
                store.log("paid", store.get(oid)["visitor"], oid, amount_cents=amount)
                fulfiller.submit(oid)
                fulfiller.alert_later(oid, "New order", f"Paid {payments.money(amount, order.get('currency'))}.")
        elif etype == "refund.created" and oid and store.get(oid):
            store.update(oid, status="refunded")
            store.log("refund", order_id=oid, amount_cents=obj.get("refund_amount"), reason=obj.get("reason"))
            fulfiller.alert_later(oid, "Refund", f"creem refunded "
                                  f"{payments.money(obj.get('refund_amount'), obj.get('refund_currency'))} "
                                  f"({obj.get('reason') or 'no reason given'}).")
        elif etype == "dispute.created":
            store.log("dispute", order_id=oid, amount_cents=obj.get("amount"))
            fulfiller.alert_later(oid, "Dispute (chargeback)", f"A buyer disputed a payment of "
                                  f"{payments.money(obj.get('amount'), obj.get('currency'))}. "
                                  "Answer it in the creem dashboard.")
        return {"ok": True}

    @app.get("/healthz")
    def healthz():
        return {"ok": True, "payments": {code: cfg.checkout_ready(code) for code in MARKETS}, "email": cfg.email_ready}

    # -- admin ------------------------------------------------------------------------------
    def admin_auth(request: Request, creds: HTTPBasicCredentials = Depends(security)):
        if not cfg.admin_password:
            raise HTTPException(503, "Set ADMIN_PASSWORD to enable the admin page.")
        if not secrets.compare_digest(creds.password.encode(), cfg.admin_password.encode()):
            raise HTTPException(401, headers={"WWW-Authenticate": 'Basic realm="admin"'})
        if request.method == "POST" and not same_origin(request):
            # The browser resends Basic credentials on any request to this host, so a page elsewhere could post
            # to these buttons. Browsers always send Origin on a cross-site POST; it has to be ours.
            raise HTTPException(403, "cross-site request refused")

    def same_origin(request: Request) -> bool:
        origin = request.headers.get("origin") or request.headers.get("referer")
        if not origin:
            return False
        host = urlparse(origin).netloc
        return host in (request.headers.get("host"), urlparse(cfg.base_url).netloc)

    @app.get("/admin", response_class=HTMLResponse, dependencies=[Depends(admin_auth)])
    def admin(days: int = 30):
        from .admin import render_admin
        return HTMLResponse(render_admin(cfg, store, days if days in (1, 7, 30, 90) else 0))

    @app.post("/admin/alerts/{aid}/retry", dependencies=[Depends(admin_auth)])
    def admin_alert_retry(aid: int):
        store.retry_alert(aid)     # sent with the next round, within 20 minutes
        return RedirectResponse("/admin#alerts", status_code=303)

    @app.post("/admin/alerts/{aid}/delete", dependencies=[Depends(admin_auth)])
    def admin_alert_delete(aid: int):
        store.cancel_alert(aid)
        return RedirectResponse("/admin#alerts", status_code=303)

    @app.post("/admin/orders/{oid}/retry", dependencies=[Depends(admin_auth)])
    def admin_retry(oid: str):
        if store.transition(oid, ("failed",), "paid", error=None):
            fulfiller.submit(oid)
        return RedirectResponse("/admin#orders", status_code=303)

    @app.post("/admin/orders/{oid}/resend", dependencies=[Depends(admin_auth)])
    def admin_resend(oid: str):
        o = store.get(oid)
        if o and o["status"] == "ready":
            fulfiller.pool.submit(fulfiller.email, oid)
        return RedirectResponse("/admin#orders", status_code=303)

    @app.get("/admin/orders/{oid}/report.pdf", dependencies=[Depends(admin_auth)])
    def admin_download(oid: str):
        o = store.get(oid)
        if not o or not o["pdf_path"] or not Path(o["pdf_path"]).exists():
            raise HTTPException(404)
        return FileResponse(o["pdf_path"], media_type="application/pdf", filename=f"{o['report_id']}.pdf")

    return app


def __getattr__(name: str):
    # `uvicorn wxreport.web:app` — build the app lazily so importing this module (e.g. in tests) has no side effects.
    if name == "app":
        logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
        globals()["app"] = create_app()
        return globals()["app"]
    raise AttributeError(name)

