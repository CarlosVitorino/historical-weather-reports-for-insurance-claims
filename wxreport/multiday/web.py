"""Routes of the multi-day report, in every market that has a Spec (markets/<code>/multiday.py).

Public: the page with its order form, one per language (Spec.paths). Private: the market's own confirm and status
addresses, which show the multi-day steps for a multi-day order (orders.add_variant). The payment, the webhook, the
download and the fulfilment are the market's, with the multi-day product's creem product and price.
"""
import importlib
import shutil
from datetime import date, datetime, timezone
from html import escape
from urllib.parse import urlencode

from fastapi import FastAPI, Form, Request
from fastapi.responses import RedirectResponse

from .. import BRAND, adclicks, orders, site
from ..config import MULTIDAY
from ..fulfil import order_dir
from ..markets import MARKETS
from ..orders import EMAIL
from ..timewin import local_day
from . import MAX_DAYS, days_between, is_multiday, report_type
from .pages import _t, confirm, form, landing, status
from .spec import AddressNotFound, AddressServiceDown, OutsideMarket, Spec

UPDATED = date(2026, 12, 25)


def spec_for(code: str) -> Spec | None:
    """The market's Spec, or None when the market does not sell the multi-day report."""
    m = MARKETS[code]
    try:
        return importlib.import_module(f"{m.package}.multiday").SPEC
    except ModuleNotFoundError:
        return None


def specs() -> list[Spec]:
    return [s for s in (spec_for(c) for c in MARKETS) if s is not None]


def menu_entry(code: str, lang: str) -> tuple[str, str, str] | None:
    """(name, path, a few words) for a market's report menu, in the page's language."""
    spec = spec_for(code)
    if spec is None:
        return None
    lang = spec.lang_of(lang)
    t = _t(lang)
    return t("name"), spec.paths[lang], t("menu")


def register(app: FastAPI, ctx, spec: Spec) -> None:
    cfg, store, log_view = ctx.cfg, ctx.store, ctx.log_view
    market = MARKETS[spec.market]
    base = cfg.base_url

    def price(lang: str) -> str:
        return spec.price_text(cfg.price_cents(spec.market, MULTIDAY), lang)

    def single(lang: str) -> str:
        return spec.single_price(cfg, lang) if spec.single_price else ""

    def page(request: Request, lang: str, v: dict, error: str = "", ask_coords: bool = False, public: bool = True):
        t = _t(lang)
        body = landing(spec, lang, price(lang), single(lang), form(spec, v, lang, price(lang), error, ask_coords))
        product = {"@context": "https://schema.org", "@type": "Product", "name": t("page.eyebrow"),
                   "description": t("page.description", price=price(lang)), "brand": {"@type": "Brand", "name": BRAND},
                   "offers": {"@type": "Offer", "price": f"{cfg.price_cents(spec.market, MULTIDAY) / 100:.2f}",
                              "priceCurrency": market.currency, "availability": "https://schema.org/InStock",
                              "url": f"{base}{spec.paths[lang]}"}}
        title = t("page.title", price=price(lang)) + f" — {BRAND}" if public else t("err.title")
        return spec.shell(cfg, lang, title, body, url=f"{base}{spec.paths[lang]}" if public else "", index=public,
                          description=t("page.description", price=price(lang)), map_assets=True,
                          alt=dict(spec.paths), jsonld=[product] if public else None)

    def view(lang: str):
        def handler(request: Request):
            log_view(request, "order_view")
            v = {k: request.query_params.get(k) for k in ("address", "loss_date", "end_date", "email", "lat", "lon",
                                                          "report_lang")}
            return page(request, lang, v)
        return handler

    def post(lang: str):
        def handler(request: Request, address: str = Form(""), loss_date: str = Form(""), end_date: str = Form(""),
                    email: str = Form(""), lat: str = Form(None), lon: str = Form(None), report_lang: str = Form("")):
            return place_order(request, lang, address, loss_date, end_date, email, lat, lon, report_lang)
        return handler

    for lang in spec.langs:
        app.add_api_route(spec.paths[lang], view(lang), methods=["GET"])
        app.add_api_route(spec.paths[lang], post(lang), methods=["POST"])

    def place_order(request, lang, address, loss_date, end_date, email, lat, lon, report_lang):
        t = _t(lang)
        rl = report_lang if report_lang in spec.report_langs else (lang if lang in spec.report_langs
                                                                    else spec.report_langs[0])
        v = {"address": address.strip(), "loss_date": loss_date, "end_date": end_date, "email": email.strip(),
             "lat": lat, "lon": lon, "report_lang": rl}
        created: list[str] = []

        def fail(reason: str, msg: str, ask_coords: bool = False):
            for oid in created:
                store.delete(oid)
                shutil.rmtree(order_dir(cfg, oid), ignore_errors=True)
            store.log("form_error", request.state.vid, reason=reason, market=spec.market, product=MULTIDAY)
            return page(request, lang, v, msg, ask_coords, public=False)

        if not EMAIL.match(v["email"]):
            return fail("bad_email", t("err.email"))
        try:
            start = date.fromisoformat(loss_date)
        except ValueError:
            return fail("bad_date", t("err.start"))
        try:
            end = date.fromisoformat(end_date)
        except ValueError:
            return fail("bad_end_date", t("err.end"))
        if end < start:
            return fail("dates_reversed", t("err.order"))
        if days_between(start, end) > MAX_DAYS:
            return fail("too_many_days", t("err.too_long", n=days_between(start, end)))
        if start < spec.min_date:
            from .pdf import Format
            return fail("date_too_old", t("err.too_old", min=Format(lang, spec.units, "UTC").date(spec.min_date)))
        try:
            flat = float(lat) if lat not in (None, "") else None
            flon = float(lon) if lon not in (None, "") else None
        except ValueError:
            return fail("bad_coords", t("err.coords"), True)
        if (flat is None) != (flon is None):
            return fail("bad_coords", t("err.both"), True)
        if not v["address"]:
            if flat is None:
                return fail("no_address", t("err.no_address"))
            v["address"] = f"{flat:.5f}, {flon:.5f}"
        o = store.create_order(market=spec.market, visitor=request.state.vid, email=v["email"], address=v["address"],
                               loss_date=start.isoformat(), end_date=end.isoformat(), lat=flat, lon=flon,
                               report_type=report_type(rl), event_time=None, lang=lang,
                               **store.latest_click(request.state.vid, adclicks.WINDOW_DAYS))
        created.append(o["id"])
        try:
            loc = spec.locate(order_dir(cfg, o["id"]) / "snapshots", v["address"], flat, flon)
        except AddressNotFound:
            return fail("address_not_found", t("err.not_found"), True)
        except AddressServiceDown:
            return fail("geocoder_down", t("err.down"), True)
        except OutsideMarket:
            return fail("outside", t("err.outside"), True)
        if local_day(end, loc.tz).end_utc > datetime.now(timezone.utc):
            return fail("date_not_over", t("err.not_over"))
        store.update(o["id"], lat=loc.lat if flat is not None else None, lon=loc.lon if flon is not None else None,
                     matched_address=loc.matched or v["address"], county=loc.area or None, site_lat=loc.lat,
                     site_lon=loc.lon)
        store.log("form_submit", request.state.vid, o["id"], method=loc.method, market=spec.market, product=MULTIDAY,
                  days=days_between(start, end))
        return RedirectResponse(market.confirm_path(o["id"], o["token"]), status_code=303)

    # -- confirm and status: the market's own addresses, multi-day pages ------------------------------------------
    def order_lang(o: dict, request: Request | None) -> str:
        """The order's page language; ?lang= on its private pages switches it (and the email that follows)."""
        asked = request.query_params.get("lang") if request else None
        if asked in spec.langs and asked != o.get("lang"):
            store.update(o["id"], lang=asked)
            o["lang"] = asked
        return spec.lang_of(o.get("lang"))

    def private_alt(path: str) -> dict:
        return {x: f"{path}?lang={x}" for x in spec.langs}

    def back_link(o: dict) -> str:
        q = {k: o[k] for k in ("address", "loss_date", "end_date", "email") if o.get(k)}
        q["report_lang"] = o["report_type"].removeprefix("multi-day-")
        if o["lat"] is not None:
            q |= {"lat": o["lat"], "lon": o["lon"]}
        return f"{spec.paths[spec.lang_of(o.get('lang'))]}?" + urlencode(q)

    def inner(lang, title, heading, body, eyebrow="", refresh=None, alt=None, map_assets=False):
        eb = f'<p class="eyebrow">{escape(eyebrow)}</p>' if eyebrow else ""
        return spec.shell(cfg, lang, title, site.inner(f"{eb}<h1>{escape(heading)}</h1>{body}"), refresh=refresh,
                          alt=alt, map_assets=map_assets)

    def confirm_page(request: Request, o: dict, error: str = ""):
        lang = order_lang(o, request)
        t = _t(lang)
        oid, token = o["id"], o["token"]
        ready = cfg.checkout_ready(spec.market, MULTIDAY) or cfg.fake_payments
        action = f"{market.confirm_path(oid, token)}/{spec.checkout_path}"
        body = confirm(spec, o, lang, price(lang), back_link(o), action, ready, error)
        return inner(lang, t("confirm.title"), t("confirm.title"), body + site.checkout_beacon(oid, spec.market),
                     eyebrow=t("confirm.step"), alt=private_alt(market.confirm_path(oid, token)), map_assets=True)

    def status_page(request: Request, o: dict, state: str, paid: str):
        lang = order_lang(o, request)
        t = _t(lang)
        title, _, block, refresh = status(spec, o, lang, state)
        from .pages import period_text
        where = (f'<p class="lede" style="margin:-6px 0 22px">{escape(o["matched_address"] or o["address"])} · '
                 f'{escape(period_text(spec, lang, date.fromisoformat(o["loss_date"]), date.fromisoformat(o["end_date"])))}</p>')
        return inner(lang, title, t("status.heading"), where + f'<div class="panel">{block}</div>{paid}',
                     eyebrow=t("status.step"), refresh=refresh, alt=private_alt(market.status_path(o["id"], o["token"])))

    def unavailable(request: Request, o: dict):
        lang = spec.lang_of(o.get("lang"))
        t = _t(lang)
        return inner(lang, t("status.unavailable.title"), t("status.unavailable.title"),
                     f'<div class="panel"><p class="err">{t("status.unavailable.text")}</p><div class="actions">'
                     f'<a class="btn btn-navy" href="{market.confirm_path(o["id"], o["token"])}">'
                     f'{t("status.unavailable.retry")}</a></div></div>')

    def consent_error(o: dict) -> str:
        return spec.consent_error.get(spec.lang_of(o.get("lang")), "")

    pages = orders.OrderPages(confirm=confirm_page, status=status_page, unavailable=unavailable,
                              checkout_path=spec.checkout_path, consent_error=consent_error if spec.eu else None,
                              consent_event=spec.consent_event)
    orders.add_variant(spec.market, lambda o: pages if is_multiday(o) else None)

    def sitemap_part():
        entries = [(spec.paths[lang], UPDATED) for lang in spec.langs]
        hreflang = {"us": {"en": "en-US"}, "fr": {"fr": "fr-FR", "en": "en-FR"},
                    "be": {"fr": "fr-BE", "nl": "nl-BE", "en": "en-BE"}}.get(spec.market, {})
        alts = {spec.paths[lang]: [(hreflang.get(x, x), f"{base}{spec.paths[x]}") for x in spec.langs]
                for lang in spec.langs} if len(spec.langs) > 1 else {}
        return entries, alts
    ctx.sitemap.append(sitemap_part)


def register_all(app: FastAPI, ctx) -> None:
    for spec in specs():
        register(app, ctx, spec)
