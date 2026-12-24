"""Order page → address confirmation → creem checkout → webhook → background report → download + email.

Plus /admin: visitors, funnel, sales and orders, behind ADMIN_PASSWORD (HTTP Basic auth).
"""
import json
import logging
from contextlib import asynccontextmanager
import re
import secrets
import shutil
from collections import Counter
from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
from html import escape
from pathlib import Path
from urllib.parse import urlencode, urlparse

from fastapi import Depends, FastAPI, Form, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, PlainTextResponse, RedirectResponse, Response
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.staticfiles import StaticFiles

from . import adclicks, check, warnings_page, wxwarnings, config, housekeeping, indexnow, payments, seo, site
from .markets.us import site as us_site
from .markets.us import legal as us_legal
from .markets.us import content as us_content
from .markets.us import check as us_check
from .markets.us import storm_pages
from .markets.us import checkdata, storms, report_pages, reporttypes
from .fulfil import Fulfiller, order_dir
from .geo import distance_mi
from .markets.us.geocode import AddressNotFound, find, locate, where
from .ratelimit import Limiter
from .markets.us.suggest import reverse, suggest
from .markets.us.report import MIN_DATE
from .snapshot import Snapshot, SourceUnavailable
from .store import Store, now
from .timewin import local_day, timezone_for
from .markets.fr import storms as fr_storms, web as fr_web, wind as fr_wind
from .markets import MARKETS, US, of as market_of
import os

PRIVATE_PATHS = ("/order/", "/orders/", "/admin", "/api/", "/webhooks/", "/fr/commande/",
                 "/fr/commandes/", "/check", "/fr/verifier", "/fr/en/check")   # never indexed
EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
VISITOR_COOKIE = "vid"
NO_STATS_COOKIE = "nostats"   # set by the "Don't count this browser" switch in /admin

def page(title: str, body: str, refresh: int | None = None, map_assets: bool = False, url: str = "",
         index: bool = False, jsonld: list | None = None, description: str = "") -> HTMLResponse:
    return HTMLResponse(us_site.layout(title, body, refresh, description=description, map_assets=map_assets, url=url,
                                    index=index, jsonld=jsonld))


def inner_page(title: str, heading: str, body: str, refresh: int | None = None, eyebrow: str = "",
               map_assets: bool = False) -> HTMLResponse:
    eb = f'<p class="eyebrow">{escape(eyebrow)}</p>' if eyebrow else ""
    return page(title, site.inner(f"{eb}<h1>{escape(heading)}</h1>{body}"), refresh, map_assets)


def _day_or_none(s: str) -> date | None:
    try:
        return date.fromisoformat(s)
    except ValueError:
        return None


def _float(s: str | None) -> float | None:
    try:
        return float(s) if s not in (None, "") else None
    except ValueError:
        raise ValueError("Latitude and longitude must be numbers, e.g. 39.16955 and -86.53493.")


def create_app(cfg: config.Settings | None = None, store: Store | None = None,
               limiter: Limiter | None = None, storm_db: "storms.StormDB | None" = None,
               wind_db: "fr_wind.WindDB | None" = None, warnings: "wxwarnings.Warnings | None" = None) -> FastAPI:
    cfg = cfg or config.load()
    store = store or Store(cfg.data_dir / "app.db")
    fulfiller = Fulfiller(cfg, store)
    limiter = limiter or Limiter()
    storm_db = storm_db or storms.StormDB(cfg.data_dir / "storms.db")
    wind_db = wind_db or fr_wind.WindDB(cfg.data_dir / "fr_wind.db")
    warnings = warnings or wxwarnings.Warnings(cfg.data_dir)
    site.configure_analytics(cfg.umami_website_id, cfg.base_url)

    @asynccontextmanager
    async def lifespan(_app):
        fulfiller.resume()   # orders interrupted by a restart
        housekeeping.start(cfg, store)   # stale drafts and the nightly database copy
        if cfg.storm_sync:
            storms.start(storm_db)   # Storm Reports: first load, then hourly Local Storm Reports, daily NCEI
        if os.environ.get("FR_WIND_SYNC", "0").strip() in ("1", "true", "yes"):
            fr_wind.start(wind_db)   # French storm pages: daily maximum gusts from Météo-France
        if cfg.warnings_sync:
            warnings.start()   # /warnings: NWS and MeteoAlarm every 15 minutes
        fr_storms.CACHE.get(wind_db, wait=0)   # French storm pages: start working them out in the background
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
        resp = inner_page("Too many requests", "Too many requests", '<div class="panel"><p class="err">That was a '
                          'lot of requests in a short time. Please wait a few minutes and try again.</p></div>')
        resp.status_code, resp.headers["Retry-After"] = 429, "600"
        return resp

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

    # -- public pages -----------------------------------------------------------------------
    @app.get("/", response_class=HTMLResponse)
    def index(request: Request):
        log_view(request)
        return HTMLResponse(us_site.layout(
                    f"Weather report by address and date of loss — {site.BRAND}", us_site.landing(), map_assets=True,
                    url=f"{base}/", index=True, alternates=fr_web.home_alternates(base),
                    jsonld=[seo.organization(base), seo.website(base), seo.product(base, cfg.price_cents("us"))],
                    description="Hail, wind and storm records for one US address and date of loss: measured gusts "
                                "at named stations, NWS warnings, storm reports, radar hail and lightning, each with "
                                f"its distance from the property. {us_site.PRICE} PDF in about a minute."))

    @app.get("/order", response_class=HTMLResponse)
    def order_page(request: Request):
        log_view(request, "order_view")
        prefill = {k: request.query_params.get(k)
                   for k in ("address", "loss_date", "email", "lat", "lon", "type", "event_time")}
        return page(f"Order a weather report for an address — {site.BRAND}",
                    us_site.order_page(us_site.order_form(prefill), prefill.get("type")), map_assets=True,
                    url=f"{base}/order", index=True,
                    description=f"Enter the property address and date of loss. See the exact location before paying "
                                f"{us_site.PRICE}; the PDF is ready in about a minute.")

    @app.get("/guides", response_class=HTMLResponse)
    def guides(request: Request):
        log_view(request)
        return page(f"Guides: weather records for insurance claims — {site.BRAND}",
                    us_site.guides_index(us_content.GUIDES), url=f"{base}/guides", index=True,
                    jsonld=[seo.breadcrumbs(base, [("Home", "/"), ("Guides", "/guides")])],
                    description="How to find and read public weather records for a property and a date of loss: "
                                "NOAA data, wind speed, warnings and the date of loss.")

    @app.get("/reports", response_class=HTMLResponse)
    def reports_index(request: Request):
        log_view(request)
        return page(f"Weather reports by situation — {site.BRAND}", us_site.reports_index(),
                    url=f"{base}/reports", index=True,
                    jsonld=[seo.breadcrumbs(base, [("Home", "/"), ("Reports", "/reports")])],
                    description="Weather reports for a property, a damaged car, a car accident, a fall on ice or a "
                                f"frozen pipe, from public NOAA and NWS records. {us_site.PRICE} PDF.")

    def report_page(request: Request):
        rp = report_pages.PAGES[request.url.path]
        log_view(request)
        return page(rp.title, rp.body, url=f"{base}{rp.path}", index=True,
                    jsonld=seo.article(base, rp), description=rp.description)

    for path in report_pages.PAGES:
        app.add_api_route(path, report_page, methods=["GET"], response_class=HTMLResponse)

    def content_page(request: Request):
        cp = us_content.PAGES[request.url.path]
        log_view(request)
        storms_block = storm_pages.recent_storms(live_cities()) if cp.recent_storms else ""
        return page(cp.title, us_site.article(cp, us_content.RELATED[cp.path], storms_block), url=f"{base}{cp.path}", index=True,
                    jsonld=seo.article(base, cp), description=cp.description)

    for path in us_content.PAGES:
        app.add_api_route(path, content_page, methods=["GET"], response_class=HTMLResponse)

    def legal_page(request: Request):
        lp = us_legal.PAGES[request.url.path](cfg)
        log_view(request)
        return page(lp.title, us_site.article(lp, []), url=f"{base}{lp.path}", index=True, description=lp.description)

    for path in us_legal.PAGES:
        app.add_api_route(path, legal_page, methods=["GET"], response_class=HTMLResponse)

    # -- Storm Reports (docs/storm-reports-plan.md): index → state → city -----------------------
    sr = storm_pages.SECTION
    memo: dict = {}

    def cached(key: str, build):
        """Storm data changes only when the sync runs, so pages are worked out once per sync."""
        stamp = storm_db.get_meta("synced")
        hit = memo.get(key)
        if hit is None or hit[0] != stamp:
            hit = memo[key] = (stamp, build())
        return hit[1]

    def city_days(city: storms.City) -> list[dict]:
        return cached(f"city:{city.geoid}", lambda: storms.storm_days(storm_db.city_reports(city.geoid), city.tz))

    def live_cities() -> list[tuple[storms.City, list[dict]]]:
        """Cities with a page and their storm days, most recently hit first."""
        def build():
            out = [(storms.CITIES[g], city_days(storms.CITIES[g])) for g in storms.live_cities(storm_db)]
            return sorted(((c, d) for c, d in out if d), key=lambda x: (x[1][0]["day"], x[0].population),
                          reverse=True)
        return cached("live", build)

    def storm_page_response(title, body, path, trail, description, index=True, map_assets=False):
        return page(f"{title} — Storm Reports", body, url=f"{base}{path}", index=index, map_assets=map_assets,
                    description=description, jsonld=[seo.breadcrumbs(base, trail)])

    def storm_list(request: Request, state: str = ""):
        """The index and the state pages: one filterable table. Only the unfiltered view is indexed."""
        tq = storm_pages.TableQuery.parse(request.query_params)
        cities = live_cities()
        in_state = [(c, d) for c, d in cities if not state or c.state.lower() == state]
        if state and not in_state:
            raise HTTPException(404)
        log_view(request)
        synced = storm_db.get_meta("synced")
        today = date.fromisoformat(synced[:10]) if synced else date.today()
        states = sorted((st, name, n) for (st, name), n in Counter((c.state, c.state_name) for c, _ in cities).items())
        path = f"{sr}/{state}" if state else sr
        rows = storm_pages.table_rows(in_state, tq, today)
        latest = {c.geoid: d[0]["day"] for c, d in in_state}
        table = storm_pages.storm_table(path, tq, rows, [c for c, _ in in_state], latest, states, state)
        trail = [("Home", "/"), ("Storm Reports", sr if state else None)]
        if state:
            name = in_state[0][0].state_name
            trail.append((name, None))
            heading, title = f"{name} hail storms by city", f"{name} hail storm history by city"
            lede = (f"Every day with large hail, damaging wind or a tornado near "
                    f"{storm_pages.join([c.name for c, _ in in_state])} since {storms.HISTORY_FROM}. Pick a row to "
                    f"see the reports on a map.")
            description = (f"Hail, wind and tornado reports near {storm_pages.join([c.name for c, _ in in_state])}, "
                           f"{name}, since {storms.HISTORY_FROM}: dates, sizes and places.")
        else:
            heading, title = "Hail storms by city and date", "Hail storm history by city"
            lede = ("When did hail or a tornado hit your city? Every storm day near the cities below, back to "
                    f"{storms.HISTORY_FROM}, with hail sizes, wind speeds and the reports on a map.")
            description = ("When did hail or a tornado hit your city? Dates, hail sizes and places of storm reports "
                           f"near US cities since {storms.HISTORY_FROM}, from NWS and NOAA records.")
        body = storm_pages.storm_index(path, heading, lede, [(n, p) for n, p in trail], table,
                                       in_state[0][0].state_name if state else "")
        crumbs = [(n, p or path) for n, p in trail]
        return storm_page_response(title, body, path, crumbs, description, index=not tq.filtered)

    @app.get(sr, response_class=HTMLResponse)
    def storm_index(request: Request, state: str = ""):
        if state:   # the filter form's state choice: the state page is the real URL
            rest = {k: v for k, v in request.query_params.items() if k != "state" and v}
            target = f"{sr}/{state.lower()}" + (f"?{urlencode(rest)}" if rest else "")
            return RedirectResponse(target, status_code=303)
        return storm_list(request)

    @app.get(sr + "/{state}", response_class=HTMLResponse)
    def storm_state(request: Request, state: str):
        return storm_list(request, state)

    @app.get(sr + "/{state}/{slug}", response_class=HTMLResponse)
    def storm_city(request: Request, state: str, slug: str, day: str = ""):
        live = dict((c.geoid, (c, d)) for c, d in live_cities())
        city, days = next(((c, d) for c, d in live.values() if c.state.lower() == state and c.slug == slug),
                          (None, None))
        if city is None:   # not a city of 50,000+, or no qualifying storm yet: no page
            raise HTTPException(404)
        log_view(request)
        others = [c for c, _ in live.values() if c.geoid != city.geoid]
        nearby = sorted(others, key=lambda c: distance_mi(city.lat, city.lon, c.lat, c.lon))[:6]
        # Other cities with a page that had a storm the same day within 60 miles: "Also hit that day".
        also = {}
        for c in nearby_within(city, others, 60):
            for d in live[c.geoid][1]:
                also.setdefault(d["day"], []).append(c)
        # ?day= shows another storm day in the big view; same page, so it is canonical to the city and not indexed.
        selected = next((d for d in days if d["day"].isoformat() == day), None) if day else days[0]
        if selected is None:
            return RedirectResponse(city.path, status_code=303)
        body = storm_pages.city_page(city, days, selected, also, nearby, storm_db.get_meta("synced"))
        return storm_page_response(
            storm_pages.city_title(city, days), body, city.path,
            [("Home", "/"), ("Storm Reports", sr), (city.state_name, f"{sr}/{state}"), (city.name, city.path)],
            storm_pages.city_description(city, days),
            index=storm_pages.city_indexable(len(days)) and not day, map_assets=True)

    def nearby_within(city: storms.City, others: list[storms.City], miles: float) -> list[storms.City]:
        return [c for c in others if distance_mi(city.lat, city.lon, c.lat, c.lon) <= miles]

    def storm_sitemap() -> list[tuple[str, date]]:
        cities = live_cities()
        if not cities:
            return []
        synced = storm_db.get_meta("synced")
        today = date.fromisoformat(synced[:10]) if synced else date.today()
        return ([(sr, today)] + [(f"{sr}/{st.lower()}", today) for st in sorted({c.state for c, _ in cities})] +
                [(c.path, d[0]["day"]) for c, d in cities if storm_pages.city_indexable(len(d))])

    # -- Weather warnings (wxwarnings): side information next to the reports --------------------------------------
    @app.get(warnings_page.US_PATH, response_class=HTMLResponse)
    def warnings_view(request: Request):
        log_view(request)
        return HTMLResponse(us_site.layout(
                    f"Weather warnings now: US and Europe map — {site.BRAND}", warnings_page.page(warnings.state, "en"),
                    url=f"{base}{warnings_page.US_PATH}", index=True,
                    alternates=[("en", f"{base}{warnings_page.US_PATH}"), ("fr", f"{base}{warnings_page.FR_PATH}")],
                    jsonld=[seo.breadcrumbs(base, [("Home", "/"), ("Weather warnings", warnings_page.US_PATH)])],
                    description="Official weather warnings in force and coming up across the US (NWS) and Europe "
                                "(MeteoAlarm) on one map: wind, rain, thunderstorms and hail, snow and ice, extreme cold."))

    @app.get(warnings_page.US_PATH + "/{seg}/{slug}", response_class=HTMLResponse)
    def warnings_region(request: Request, seg: str, slug: str):
        region = warnings_page.region_from_path("en", seg, slug)
        if not region:
            raise HTTPException(404)
        log_view(request)
        tab, code = region
        name = warnings_page.region_name(tab, code, "en")
        path, fr_path = warnings_page.region_path("en", tab, code), warnings_page.region_path("fr", tab, code)
        src = "the National Weather Service" if tab == "us" else "MeteoAlarm and the national weather service"
        return HTMLResponse(us_site.layout(
                    f"Weather warnings in {name} now — {site.BRAND}", warnings_page.page(warnings.state, "en", region),
                    url=f"{base}{path}", index=True,
                    alternates=[("en", f"{base}{path}"), ("fr", f"{base}{fr_path}")],
                    jsonld=[seo.breadcrumbs(base, [("Home", "/"), ("Weather warnings", warnings_page.US_PATH),
                                                   (name, path)])],
                    description=f"Official weather warnings in force and coming up in {name}, from {src}: wind, "
                                f"rain, thunderstorms and hail, snow and ice, extreme cold, flood."))

    @app.get(warnings_page.API_PATH)
    def warnings_json(request: Request):
        headers = {"Cache-Control": "public, max-age=300", "Vary": "Accept-Encoding"}
        if "gzip" in request.headers.get("accept-encoding", ""):
            return Response(warnings.payload_gz(), media_type="application/json",
                            headers={**headers, "Content-Encoding": "gzip"})
        return Response(warnings.payload(), media_type="application/json", headers=headers)

    app.state.warnings = warnings

    @app.get("/robots.txt", response_class=PlainTextResponse)
    def robots():
        return seo.robots(base)

    def sitemap_xml() -> str:
        pairs = [(warnings_page.US_PATH, warnings_page.FR_PATH)] + list(zip(warnings_page.all_region_paths("en"),
                                                                             warnings_page.all_region_paths("fr")))
        warn_alt = {p: [("en", f"{base}{en}"), ("fr", f"{base}{fr}")] for en, fr in pairs for p in (en, fr)}
        today_ = datetime.now(timezone.utc).date()
        fr_entries = fr_web.sitemap_entries(cfg, wind_db)
        return seo.sitemap(base, storm_sitemap() + fr_entries + [(p, today_) for pair in pairs for p in pair],
                           alternates={"/": fr_web.home_alternates(base),
                                       **fr_web.sitemap_alternates(base, [p for p, _ in fr_entries]), **warn_alt})

    @app.get("/sitemap.xml")
    def sitemap():
        return Response(sitemap_xml(), media_type="application/xml")

    if indexnow.valid_key(cfg.indexnow_key):
        @app.get(f"/{cfg.indexnow_key}.txt", response_class=PlainTextResponse)
        def indexnow_key():   # proves to IndexNow that the key belongs to this site
            return cfg.indexnow_key

    def check_view(request: Request, partial: bool = False):
        """The free check: address + date → the day's weather at the nearest stations and the storm reports near
        it, then the report (prefilled). The station data is read on demand (checkdata): when it isn't on disk yet,
        the page shows a progress state and static/check.js loads the answer from /check/result."""
        if not partial:
            log_view(request, "check_view")
        here = f"{base}{us_check.US_PATH}"   # gives the page its tracker (funnel: check_result, check_order)
        q = request.query_params
        address = " ".join((q.get("address") or "").split())[:200]
        date_, lat, lon = q.get("date") or "", q.get("lat"), q.get("lon")
        kind = reporttypes.get(q.get("type")).slug if q.get("type") else ""
        yesterday = date.today() - timedelta(days=1)
        f = lambda **k: check.form(us_check.US_PATH, us_check.US_WORDS, "/api", kind=kind, variant="plain",  # noqa: E731
                                   max_day=yesterday, **k)
        title = f"Free weather check for an address — {site.BRAND}"

        def ask(error: str = "", reason: str = ""):
            if reason:
                store.log("check_error", request.state.vid, reason=reason, market="us")
            return page(title, url=here, body=check.ask_page(
                "What was the weather at your address that day?", "Enter the address and the date. We tell you for "
                "free what the nearest weather stations measured and which storm reports were made near it. The full "
                "report is " + us_site.PRICE + ".", f(address=address, day=_day_or_none(date_)), error, "Free check"))

        if not address and not date_:
            return ask()
        try:
            day = date.fromisoformat(date_)
        except ValueError:
            return ask("Enter the date of loss.", "bad_date")
        if day > yesterday:
            return ask("Pick a date that is over: the check covers past days only.", "future_date")
        try:
            flat, flon = _float(lat), _float(lon)
        except ValueError:
            flat = flon = None
        label = address
        if flat is None or flon is None:
            hit = find(address)
            if hit is None:
                results, _ = suggest(address)
                exact = [r for r in results if r.get("exact")]
                hit = exact[0] if exact else None
            if hit is None:
                return ask("We couldn't find that address. Pick it from the suggestions, or add the city, state "
                           "and ZIP code.", "address_not_found")
            flat, flon, label = hit["lat"], hit["lon"], hit.get("label") or address
        try:
            tz = timezone_for(flat, flon)
        except ValueError:
            return ask("That place isn't in the US. The check covers US addresses.", "outside_us")
        p = replace(us_check.US_PAGE, scope=f"{day:%A}, {storm_pages.long_date(day)} · the nearest weather stations",
                    buy_button=f"Get the full report · {us_site.PRICE}", bar_button=f"Get it · {us_site.PRICE}")

        def answer(address_or_none):
            r = us_check.us_result(storm_db, flat, flon, tz, day, label, kind)
            store.log("check", request.state.vid, market="us", level=r.level)
            oq = {"address": label, "loss_date": day.isoformat(), "lat": f"{flat:.6f}", "lon": f"{flon:.6f}",
                  "from": "check"}
            if kind:
                oq["type"] = kind
            return check.result_page(address_or_none, r, p, "/order?" + urlencode(oq), f(address=label, day=day),
                                     label=label)

        if partial:
            return HTMLResponse(answer(None), headers={"X-Robots-Tag": "noindex, nofollow"})
        if day < checkdata.FREE_FROM or checkdata.ready(flat, flon, tz, day):
            return page(title, answer(label), url=here)
        pq = {"address": label, "date": day.isoformat(), "lat": f"{flat:.6f}", "lon": f"{flon:.6f}", "type": kind}
        part = us_check.US_PART_PATH + "?" + urlencode({k: v for k, v in pq.items() if v})
        return page(title, url=here, body=check.loading_page(
            label, p, part, "Reading the station measurements…",
            ["Finding the weather stations around the address", "Downloading NOAA's hourly station records",
             "Reading the day before, the day and the day after"],
            "Reading the measurements failed. Please try again in a few minutes."))

    @app.get(us_check.US_PATH, response_class=HTMLResponse)
    def check_page(request: Request):
        return check_view(request)

    @app.get(us_check.US_PART_PATH, response_class=HTMLResponse)
    def check_part(request: Request):
        return check_view(request, partial=True)

    @app.post("/order", response_class=HTMLResponse)
    def order(request: Request, address: str = Form(""), loss_date: str = Form(""), email: str = Form(""),
              lat: str = Form(None), lon: str = Form(None), type: str = Form(reporttypes.DEFAULT),
              event_time: str = Form("")):
        kind = reporttypes.get(type)
        v = {"address": address.strip(), "loss_date": loss_date, "email": email.strip(), "lat": lat, "lon": lon,
             "type": kind.slug, "event_time": event_time}

        created: list[str] = []

        def fail(reason: str, msg: str, ask_coords: bool = False):
            for oid in created:   # an order only exists once its location checks out
                store.delete(oid)
                shutil.rmtree(order_dir(cfg, oid), ignore_errors=True)
            store.log("form_error", request.state.vid, reason=reason)
            return page("Check your details", us_site.order_page(us_site.order_form(v, msg, ask_coords), kind.slug),
                        map_assets=True)

        if not EMAIL.match(v["email"]):
            return fail("bad_email", "Enter a valid email address — the report is delivered there.")
        try:
            day = date.fromisoformat(loss_date)
        except ValueError:
            return fail("bad_date", f"Enter the {kind.date_label.lower()}.")
        if day < MIN_DATE:
            return fail("date_too_old", f"Reports cover loss dates from {MIN_DATE:%B %-d, %Y} onward.")
        if kind.time_label and not reporttypes.valid_time(event_time):
            return fail("bad_time", f"Enter the {kind.time_label.lower()}.")
        try:
            flat, flon = _float(lat), _float(lon)
        except ValueError as e:
            return fail("bad_coords", str(e), True)
        if (flat is None) != (flon is None):
            return fail("bad_coords", "Enter both latitude and longitude, or neither.", True)
        if not v["address"]:
            if flat is None:
                return fail("no_address", "Enter the address of the loss, or drop a pin on the map.")
            v["address"] = f"Map pin at {flat:.5f}, {flon:.5f}"

        o = store.create_order(market="us", visitor=request.state.vid, email=v["email"], address=v["address"],
                               loss_date=day.isoformat(), lat=flat, lon=flon, report_type=kind.slug,
                               event_time=event_time if kind.time_label else None,
                               **store.latest_click(request.state.vid, adclicks.WINDOW_DAYS))
        created.append(o["id"])
        request_ = {"address": v["address"], "date": day.isoformat(), "lat": flat, "lon": flon}
        snap = Snapshot.open(request_, root=order_dir(cfg, o["id"]) / "snapshots")
        try:
            loc = locate(snap, v["address"], flat, flon)
        except AddressNotFound:
            return fail("address_not_found", "We couldn't match that address in the US Census address file. Pick "
                        "it from the suggestions, add the city, state and ZIP code, or place a pin on the map.", True)
        except SourceUnavailable:
            return fail("geocoder_down", "The US Census address service didn't respond. Please try again in a "
                        "minute, or enter the property's coordinates below.", True)
        if loc.county is None:
            return fail("outside_us", "Those coordinates aren't inside a US county. Reports cover US locations only.",
                        True)
        if local_day(day, loc.tz).end_utc > datetime.now(timezone.utc):
            return fail("date_not_over", "That date hasn't ended yet at that address. Reports cover completed "
                        "past days only.")
        store.update(o["id"], lat=loc.lat if flat is not None else None, lon=loc.lon if flon is not None else None,
                     matched_address=loc.matched_address or v["address"],
                     county=f"{loc.county}, {loc.state}", site_lat=loc.lat, site_lon=loc.lon)
        store.log("form_submit", request.state.vid, o["id"], method=loc.method)
        return RedirectResponse(f"/order/{o['id']}/{o['token']}", status_code=303)

    @app.get("/order/{oid}/{token}", response_class=HTMLResponse)
    def confirm(oid: str, token: str):
        o = order_or_404(oid, token)
        if market_of(o) is not US:
            return RedirectResponse(market_of(o).confirm_path(oid, token), status_code=303)
        if o["status"] not in ("draft", "checkout"):
            return RedirectResponse(f"/orders/{oid}/{token}", status_code=303)
        d = date.fromisoformat(o["loss_date"])
        kind = reporttypes.get(o["report_type"])
        back = "/order?" + urlencode({k: o[k] for k in ("address", "loss_date", "email") if o[k]} |
                                ({"lat": o["lat"], "lon": o["lon"]} if o["lat"] is not None else {}) |
                                {"type": kind.slug} | ({"event_time": o["event_time"]} if o["event_time"] else {}))
        at = f", {o['event_time']}" if o["event_time"] else ""
        how = (f"map pin at {o['lat']:.5f}, {o['lon']:.5f}" if o["lat"] is not None
               else "US Census Geocoder address match")
        unavailable = "" if (cfg.checkout_ready("us") or cfg.fake_payments) else \
            '<p class="err">Payments are not configured on this server yet.</p>'
        price = f"${cfg.price_cents('us') / 100:.2f}"
        ads_box = adclicks.consent_box("en") if any(o.get(k) for k in adclicks.KEYS) else ""
        lat, lon = o.get("site_lat"), o.get("site_lon")
        cmap = (f'<div id="confirm-map" data-lat="{lat}" data-lon="{lon}" role="img" '
                f'aria-label="Map of the report location"></div>') if lat is not None else ""
        return inner_page("Confirm your report", "Confirm your report", f"""<div class="panel">{cmap}<dl>
<dt>Location</dt><dd><b>{escape(o['matched_address'])}</b><br><span class="fine">{escape(o['county'] or '')} · {how}</span></dd>
<dt>Report</dt><dd>{escape(kind.name)}</dd>
<dt>{escape(kind.date_label)}</dt><dd>{d:%B} {d.day}, {d.year}{at}</dd><dt>Deliver to</dt><dd>{escape(o['email'])}</dd>
<dt>Price</dt><dd><b>{price}</b> · one report, no subscription</dd></dl>{unavailable}
<form method="post" action="/order/{oid}/{token}/checkout">{ads_box}<div class="actions">
<button class="btn btn-amber" type="submit">Pay {price} securely</button>
<a class="btn btn-ghost" href="{escape(back, quote=True)}">Change details</a></div></form>
<p class="fine">The report is centred on the location shown. If it isn't the property, choose Change details and
place a pin on the building.</p>
<p class="fine">Payment is processed by Creem (creem.io), our reseller and merchant of record, which also issues your
receipt. By paying you agree to our <a href="/terms">Terms</a> and <a href="/refunds">Refund policy</a>. The report
is built and delivered straight away.</p></div>{site.checkout_beacon(oid, "us")}""", eyebrow="Step 2 of 3",
                          map_assets=True)

    @app.post("/order/{oid}/{token}/checkout")
    def checkout(request: Request, oid: str, token: str, ads_ok: str = Form("")):
        o = order_or_404(oid, token)
        if o["status"] not in ("draft", "checkout"):
            return RedirectResponse(f"/orders/{oid}/{token}", status_code=303)
        adclicks.record_consent(store, o, ads_ok == "1", request.state.vid)
        store.log("checkout_click", request.state.vid, oid)
        if cfg.fake_payments:
            if store.transition(oid, ("draft", "checkout"), "paid", paid_at=now(), amount_cents=cfg.price_cents("us"),
                                currency="USD", creem_order_id="fake"):
                store.log("paid", o["visitor"], oid, amount_cents=cfg.price_cents("us"), fake=True)
                fulfiller.submit(oid)
            return RedirectResponse(f"/orders/{oid}/{token}", status_code=303)
        if not cfg.checkout_ready("us"):
            raise HTTPException(503, "Payments are not configured.")
        try:
            co = payments.create_checkout(cfg, o)
        except payments.PaymentError as e:
            store.log("checkout_error", request.state.vid, oid, error=str(e)[:300])
            return inner_page("Payment unavailable", "Payment is temporarily unavailable", f"""<div class="panel">
<p class="err">We couldn't open the payment page. Nothing was charged. Please try again in a minute.</p>
<div class="actions"><a class="btn btn-navy" href="/order/{oid}/{token}">Try again</a></div></div>""")
        store.update(oid, status="checkout", checkout_id=co.get("id"))
        return RedirectResponse(co["checkout_url"], status_code=303)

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

    @app.get("/orders/{oid}/{token}", response_class=HTMLResponse)
    def status(oid: str, token: str):
        o = order_or_404(oid, token)
        if market_of(o) is not US:
            return RedirectResponse(market_of(o).status_path(oid, token), status_code=303)
        s = o["status"]
        where = f'<p class="lede" style="margin:-6px 0 22px">{escape(o["matched_address"] or o["address"])} · {o["loss_date"]}</p>'

        paid = site.purchase_beacon(oid, o["amount_cents"] or cfg.price_cents("us"), o["currency"], "us") \
            if s in ("paid", "generating", "ready", "failed") else ""

        def show(title, kind, head, text, refresh=None):
            return inner_page(title, "Your weather report", where + f'<div class="panel">'
                              f'{site.status_block(kind, head, text)}</div>{paid}', refresh, eyebrow="Step 3 of 3")

        if s in ("draft", "checkout"):
            return show("Waiting for payment", "wait", "Waiting for payment confirmation…",
                        '<p class="fine">This page refreshes by itself. If you closed the payment page before paying, '
                        'nothing was charged.</p>', refresh=5)
        if s in ("paid", "generating"):
            return show("Building your report", "wait", "Payment received — building your report",
                        f"<p>Pulling station records, warnings, storm reports, radar hail and lightning from the "
                        f"government archives. Usually under a minute.</p><p class=\"fine\">This page refreshes by "
                        f"itself, and we'll email the report to {escape(o['email'])}.</p>", refresh=5)
        if s == "ready":
            sent = {"sent": f" A copy was emailed to {escape(o['email'])}.", None: " We're emailing a copy to "
                    f"{escape(o['email'])}."}.get(o["email_status"], "")
            return show("Your report is ready", "ok", "Your report is ready",
                        f'<p>Report ID <span class="rid">{o["report_id"]}</span></p>'
                        f'<div class="actions"><a class="btn btn-amber" href="/orders/{oid}/{token}/report.pdf">'
                        f'Download PDF</a></div><p class="fine">Bookmark this page to download again.{sent}</p>')
        if s == "refunded":
            return show("Refunded", "bad", "This order was refunded", "")
        return show("We're on it", "bad", "Your payment is safe, but the report hit a problem",
                    f"<p>We've been notified and will email {escape(o['email'])} with the report or a refund.</p>")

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
            if product and product not in cfg.products.values():   # another creem product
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

    @app.get("/api/suggest")
    def api_suggest(q: str = ""):
        results, ok = suggest(q)
        return {"results": results, "ok": ok}

    @app.get("/api/geocode")
    def api_geocode(q: str = ""):
        """Typed address → point (US Census first, then the suggestion provider's best exact match)."""
        hit = find(q)
        if hit is None:
            results, _ = suggest(q)
            exact = [r for r in results if r["exact"]]
            if exact:
                hit = {**exact[0], "source": "suggest"}
        return {"ok": hit is not None, **(hit or {})}

    @app.get("/api/reverse")
    def api_reverse(lat: float, lon: float):
        """Map pin → address text for the form, plus the county so the buyer sees where the pin is."""
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise HTTPException(400)
        w = where(lat, lon)
        label = reverse(lat, lon)
        if not label and w.get("county"):
            label = f"Map pin in {w['county']}, {w['state']} ({lat:.5f}, {lon:.5f})"
        return {**w, "label": label or f"Map pin at {lat:.5f}, {lon:.5f}"}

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

    fr_web.register(app, cfg, store, fulfiller, log_view, order_or_404, wind_db, warnings)

    @app.get("/admin", response_class=HTMLResponse, dependencies=[Depends(admin_auth)])
    def admin(days: int = 30):
        from .admin import render_admin
        return HTMLResponse(render_admin(cfg, store, days if days in (1, 7, 30, 90) else 0))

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

