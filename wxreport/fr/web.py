"""Routes for the French site (/fr), registered on the main app by web.create_app.

Public: /fr, /fr/commande, /fr/guides(/…), /fr/methodologie, /fr/tempetes(/…), /fr/rafales/…, legal pages.
Private (noindex): /fr/commande/<id>/<token> (confirm + pay), /fr/commandes/<id>/<token> (status).
API for the order form: /api/fr/suggest, /api/fr/geocode, /api/fr/reverse (French address service, proxied).
"""
import shutil
from datetime import date, datetime, timezone
from html import escape
from pathlib import Path
from urllib.parse import urlencode

from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from .. import site, store as store_mod
from ..fulfil import order_dir
from ..snapshot import Snapshot, SourceUnavailable
from . import MIN_DATE, PREFIX, TZ, content, geocode, kind_of, legal, price_label, releves, wind
from . import site as fr_site
from ..timewin import local_day

STATIC = Path(__file__).resolve().parent.parent / "static"


def seo_product(base: str, cents: int) -> dict:
    return {"@context": "https://schema.org", "@type": "Product", "@id": f"{base}{PREFIX}#releve",
            "name": "Relevé météo à l'adresse", "brand": {"@type": "Brand", "name": "Weather Evidence"},
            "description": "Le temps qu'il a fait à une adresse en France à une date : rafales, pluie à l'adresse "
                           "heure par heure, orage et grêle observés, gel, neige, verglas, brouillard et vigilances "
                           "Météo-France, avec la distance et la direction de chaque station. PDF.",
            "offers": {"@type": "Offer", "price": f"{cents / 100:.2f}", "priceCurrency": "EUR",
                       "availability": "https://schema.org/InStock", "url": f"{base}{PREFIX}/commande",
                       "areaServed": "FR", "seller": {"@id": f"{base}/#org"}}}


def crumbs_ld(base: str, trail: list[tuple[str, str]]) -> dict:
    return {"@context": "https://schema.org", "@type": "BreadcrumbList",
            "itemListElement": [{"@type": "ListItem", "position": i, "name": n, "item": f"{base}{p}"}
                                for i, (n, p) in enumerate(trail, 1)]}


def article_ld(base: str, p) -> list[dict]:
    trail = [("Accueil", PREFIX), *([p.parent] if p.parent else []), (p.h1, p.path)]
    return [{"@context": "https://schema.org", "@type": "Article", "headline": p.h1, "description": p.description,
             "url": f"{base}{p.path}", "dateModified": p.updated.isoformat(), "inLanguage": "fr-FR",
             "author": {"@type": "Organization", "name": "Weather Evidence", "url": f"{base}{PREFIX}"},
             "publisher": {"@type": "Organization", "name": "Weather Evidence", "url": f"{base}/"}},
            crumbs_ld(base, trail)]


def home_alternates(base: str) -> list[tuple[str, str]]:
    return [("en-US", f"{base}/"), ("fr-FR", f"{base}{PREFIX}"), ("x-default", f"{base}/")]


def crumbs_html(trail: list[tuple[str, str]]) -> str:
    links = " / ".join(f'<a href="{p}">{escape(n)}</a>' for n, p in trail[:-1])
    return f'<nav class="crumbs" aria-label="Fil d\'Ariane">{links} / {escape(trail[-1][0])}</nav>'


def has_sample() -> bool:
    return (STATIC / "fr" / "exemple-releve.pdf").exists()


def sitemap_entries(cfg, db: "wind.WindDB | None") -> list[tuple[str, date]]:
    guides, pages = content.pages(price_label(cfg.price_cents_fr))
    out = [(PREFIX, content.UPDATED), (f"{PREFIX}/commande", content.UPDATED), (f"{PREFIX}/guides", content.UPDATED),
           *((p.path, p.updated) for p in pages.values()), *((p, legal.UPDATED) for p in legal.PAGES),
           *((r.path, releves.UPDATED) for r in releves.RELEVES)]
    if has_sample():
        out.append((fr_site.SAMPLE_PDF, content.UPDATED))
    if db is not None:
        days = db.storm_days()
        if days:
            synced = db.get_meta("synced")
            today = date.fromisoformat(synced[:10]) if synced else date.today()
            out.append((f"{PREFIX}/tempetes", today))
            out += [(wind.day_path(d["day"]), today) for d in days]
            out += [(wind.dep_path(dep), today) for dep in db.deps_with_storms()]
    return out


def register(app: FastAPI, cfg, store, fulfiller, log_view, order_or_404, db: "wind.WindDB | None") -> None:
    base = cfg.base_url
    price = price_label(cfg.price_cents_fr)
    guides, pages = content.pages(price)
    nav = fr_site.nav(price)

    def page(title, body, url="", index=False, jsonld=None, description="", map_assets=False, refresh=None,
             alternates=None):
        return HTMLResponse(site.layout(title, body, refresh, description=description, map_assets=map_assets,
                                        url=url, index=index, jsonld=jsonld, lang="fr", nav=nav,
                                        footer=fr_site.FOOTER, home=PREFIX, alternates=alternates))

    def inner(title, heading, body, eyebrow="", refresh=None, map_assets=False):
        eb = f'<p class="eyebrow">{escape(eyebrow)}</p>' if eyebrow else ""
        return page(title, site.inner(f"{eb}<h1>{escape(heading)}</h1>{body}"), refresh=refresh,
                    map_assets=map_assets)

    # -- public pages ------------------------------------------------------------------------------------------
    @app.get(PREFIX, response_class=HTMLResponse)
    def fr_home(request: Request):
        log_view(request)
        return page(f"Relevé météo à votre adresse pour l'assurance : tempête, grêle, pluie, gel — {price}",
                    fr_site.landing(price, has_sample()), url=f"{base}{PREFIX}", index=True, map_assets=True,
                    alternates=home_alternates(base),
                    jsonld=[{"@context": "https://schema.org", "@type": "Organization", "@id": f"{base}/#org",
                             "name": "Weather Evidence", "url": f"{base}/"}, seo_product(base, cfg.price_cents_fr)],
                    description=f"Vent, pluie, grêle, gel, neige, brouillard et vigilances Météo-France à votre "
                                f"adresse le jour du sinistre, station par station. Alternative au certificat "
                                f"d'intempérie : {price}, PDF en une minute.")

    @app.get(f"{PREFIX}/commande", response_class=HTMLResponse)
    def fr_order_page(request: Request):
        log_view(request, "order_view")
        prefill = {k: request.query_params.get(k) for k in ("address", "loss_date", "email", "lat", "lon", "type")}
        return page(f"Commander un relevé météo à l'adresse — Weather Evidence",
                    fr_site.order_page(fr_site.order_form(prefill), price), url=f"{base}{PREFIX}/commande",
                    index=True, map_assets=True,
                    description=f"Indiquez l'adresse du bien et la date du sinistre. Vérifiez l'emplacement avant de "
                                f"payer {price} ; le PDF est prêt en une minute environ.")

    @app.get(f"{PREFIX}/guides", response_class=HTMLResponse)
    def fr_guides(request: Request):
        log_view(request)
        items = "".join(f'<li><a href="{p.path}"><b>{escape(p.h1)}</b><span>{escape(p.description)}</span></a></li>'
                        for p in guides)
        body = (f'<div class="article">{crumbs_html([("Accueil", PREFIX), ("Guides", "")])}<p class="eyebrow">Guides'
                f'</p><h1>Tempête, assurance et données météo</h1><p class="lede">Des guides pour retrouver et lire les '
                f'mesures météo d\'une date passée, et les utiliser après un sinistre. Pour une tempête précise, voir '
                f'les <a href="{PREFIX}/tempetes">jours de tempête</a>.</p><ul class="glist">{items}</ul></div>')
        return page("Guides : tempête, assurance et relevés météo — Weather Evidence", body, url=f"{base}{PREFIX}/guides",
                    index=True, jsonld=[crumbs_ld(base, [("Accueil", PREFIX), ("Guides", f"{PREFIX}/guides")])],
                    description="Certificat d'intempérie, seuil de 100 km/h, refus de l'assureur, station météo la "
                                "plus proche : guides pour votre sinistre tempête.")

    def content_page(request: Request):
        p = pages[request.url.path]
        log_view(request)
        rel = content.related(p.path, guides)
        more = ""
        if rel:
            li = "".join(f'<li><a href="{r.path}"><b>{escape(r.h1)}</b><span>{escape(r.description)}</span></a></li>'
                         for r in rel)
            more = f'<div class="more"><h2>À lire aussi</h2><ul class="glist">{li}</ul></div>'
        trail = [("Accueil", PREFIX), *([p.parent] if p.parent else []), (p.h1, p.path)]
        body = (f'<article class="article">{crumbs_html(trail)}<p class="eyebrow">{escape(p.eyebrow)}</p>'
                f'<h1>{escape(p.h1)}</h1><p class="updated">Mis à jour le {p.updated.day} '
                f'{wind.MOIS[p.updated.month - 1]} {p.updated.year}</p>{p.body}{more}</article>')
        return page(p.title, body, url=f"{base}{p.path}", index=True, jsonld=article_ld(base, p),
                    description=p.description)

    for path in pages:
        app.add_api_route(path, content_page, methods=["GET"], response_class=HTMLResponse)

    def releve_page(request: Request):
        r = releves.BY_PATH[request.url.path]
        log_view(request)
        body = releves.body(r, price, fr_site.other_cards(r.kind), fr_site._credits())
        return page(r.title, body, url=f"{base}{r.path}", index=True, description=r.description,
                    jsonld=[crumbs_ld(base, [("Accueil", PREFIX), (r.name, r.path)])])

    for path in releves.BY_PATH:
        app.add_api_route(path, releve_page, methods=["GET"], response_class=HTMLResponse)

    def legal_page(request: Request):
        lp = legal.PAGES[request.url.path](cfg)
        log_view(request)
        body = (f'<article class="article">{crumbs_html([("Accueil", PREFIX), (lp.h1, lp.path)])}'
                f'<p class="eyebrow">{escape(lp.eyebrow)}</p><h1>{escape(lp.h1)}</h1>{lp.body}</article>')
        return page(lp.title, body, url=f"{base}{lp.path}", index=True, description=lp.description)

    for path in legal.PAGES:
        app.add_api_route(path, legal_page, methods=["GET"], response_class=HTMLResponse)

    # -- storm history (data-driven) ----------------------------------------------------------------------------
    def wind_response(out: wind.PageOut, path: str):
        body = (f'<div class="article">{crumbs_html(out.crumbs)}<p class="eyebrow">Tempêtes</p>'
                f'<h1>{escape(out.h1)}</h1>{out.body}</div>')
        return page(out.title, body, url=f"{base}{path}", index=True, description=out.description,
                    jsonld=[crumbs_ld(base, out.crumbs)])

    def wind_cta() -> str:
        return content.cta(price)

    @app.get(f"{PREFIX}/tempetes", response_class=HTMLResponse)
    def fr_storms(request: Request):
        days = db.storm_days() if db else []
        if not days:
            raise HTTPException(404)
        log_view(request)
        return wind_response(wind.index_page(days, db.get_meta("synced"), wind_cta()), f"{PREFIX}/tempetes")

    @app.get(PREFIX + "/tempetes/{key}", response_class=HTMLResponse)
    def fr_storm_day(request: Request, key: str):
        if db is None:
            raise HTTPException(404)
        if key in wind.NAMED:     # /fr/tempetes/ciaran → the windiest day of that storm
            _, a, b = wind.NAMED[key]
            days = [d for d in db.storm_days(500) if a.isoformat() <= d["day"] <= b.isoformat()]
            if not days:
                raise HTTPException(404)
            return RedirectResponse(wind.day_path(max(days, key=lambda d: d["n"])["day"]), status_code=301)
        try:
            date.fromisoformat(key)
        except ValueError:
            raise HTTPException(404)
        rows = db.day(key)
        if sum(1 for r in rows if wind.kmh(r["fxi"]) >= wind.STORM_KMH) < wind.STORM_MIN_STATIONS:
            raise HTTPException(404)
        log_view(request)
        return wind_response(wind.day_page(key, rows, wind_cta()), wind.day_path(key))

    @app.get(PREFIX + "/rafales/{dep_slug}", response_class=HTMLResponse)
    def fr_dep(request: Request, dep_slug: str):
        dep = wind.DEP_BY_SLUG.get(dep_slug)
        rows = db.dep_days(dep) if (db and dep) else []
        if not rows:
            raise HTTPException(404)
        log_view(request)
        return wind_response(wind.dep_page(dep, rows, wind_cta()), wind.dep_path(dep))

    # -- order flow -------------------------------------------------------------------------------------------
    @app.post(f"{PREFIX}/commande", response_class=HTMLResponse)
    def fr_order(request: Request, address: str = Form(""), loss_date: str = Form(""), email: str = Form(""),
                 lat: str = Form(None), lon: str = Form(None), type: str = Form("")):
        kind = kind_of("fr-" + type)
        v = {"address": address.strip(), "loss_date": loss_date, "email": email.strip(), "lat": lat, "lon": lon,
             "type": kind}
        created: list[str] = []

        def fail(reason: str, msg: str, ask_coords: bool = False):
            for oid in created:
                store.delete(oid)
                shutil.rmtree(order_dir(cfg, oid), ignore_errors=True)
            store.log("form_error", request.state.vid, reason=reason, market="fr")
            return page("Vérifiez vos informations", fr_site.order_page(fr_site.order_form(v, msg, ask_coords), price),
                        map_assets=True)

        from ..web import EMAIL
        if not EMAIL.match(v["email"]):
            return fail("bad_email", "Indiquez une adresse e-mail valide : le relevé y est envoyé.")
        try:
            day = date.fromisoformat(loss_date)
        except ValueError:
            return fail("bad_date", "Indiquez la date du sinistre.")
        if day < MIN_DATE:
            return fail("date_too_old", f"Les relevés couvrent les dates à partir de {MIN_DATE.year}.")
        try:
            flat = float(lat) if lat not in (None, "") else None
            flon = float(lon) if lon not in (None, "") else None
        except ValueError:
            return fail("bad_coords", "La latitude et la longitude doivent être des nombres, ex. 48.39040 et -4.48610.",
                        True)
        if (flat is None) != (flon is None):
            return fail("bad_coords", "Indiquez la latitude et la longitude, ou aucune des deux.", True)
        if not v["address"]:
            if flat is None:
                return fail("no_address", "Indiquez l'adresse du bien, ou placez un point sur la carte.")
            v["address"] = f"Point sur la carte {flat:.5f}, {flon:.5f}"
        o = store.create_order(visitor=request.state.vid, email=v["email"], address=v["address"],
                               loss_date=day.isoformat(), lat=flat, lon=flon, report_type=f"fr-{kind}",
                               event_time=None)
        created.append(o["id"])
        req = {"address": v["address"], "date": day.isoformat(), "lat": flat, "lon": flon,
               "report_type": f"fr-{kind}", "event_time": None}
        snap = Snapshot.open(req, root=order_dir(cfg, o["id"]) / "snapshots")
        try:
            loc = geocode.locate(snap, v["address"], flat, flon)
        except geocode.AddressNotFound:
            return fail("address_not_found", "Adresse introuvable en France métropolitaine. Choisissez une suggestion, "
                        "ajoutez le code postal et la ville, ou placez un point sur la carte.", True)
        except SourceUnavailable:
            return fail("geocoder_down", "Le service d'adresses n'a pas répondu. Réessayez dans une minute, ou placez "
                        "un point sur la carte.", True)
        if local_day(day, TZ).end_utc > datetime.now(timezone.utc):
            return fail("date_not_over", "Cette date n'est pas encore terminée. Les relevés portent sur des jours "
                        "passés.")
        store.update(o["id"], lat=loc.lat if flat is not None else None, lon=loc.lon if flon is not None else None,
                     matched_address=loc.matched_address or v["address"], county=loc.commune or None,
                     site_lat=loc.lat, site_lon=loc.lon)
        store.log("form_submit", request.state.vid, o["id"], method=loc.method, market="fr")
        return RedirectResponse(f"{PREFIX}/commande/{o['id']}/{o['token']}", status_code=303)

    def back_link(o: dict) -> str:
        q = {k: o[k] for k in ("address", "loss_date", "email") if o[k]} | {"type": kind_of(o["report_type"])}
        if o["lat"] is not None:
            q |= {"lat": o["lat"], "lon": o["lon"]}
        return f"{PREFIX}/commande?" + urlencode(q)

    def confirm_page(o, oid, token, error=""):
        ready = cfg.payments_ready_fr or cfg.fake_payments
        return inner("Vérifiez votre commande", "Vérifiez votre commande",
                     fr_site.confirm(o, price, oid, token, back_link(o), ready, error), eyebrow="Étape 2 sur 3",
                     map_assets=True)

    @app.get(PREFIX + "/commande/{oid}/{token}", response_class=HTMLResponse)
    def fr_confirm(oid: str, token: str):
        o = order_or_404(oid, token)
        if o["status"] not in ("draft", "checkout"):
            return RedirectResponse(f"{PREFIX}/commandes/{oid}/{token}", status_code=303)
        return confirm_page(o, oid, token)

    @app.post(PREFIX + "/commande/{oid}/{token}/paiement")
    def fr_checkout(request: Request, oid: str, token: str, consent: str = Form("")):
        from .. import payments
        o = order_or_404(oid, token)
        if o["status"] not in ("draft", "checkout"):
            return RedirectResponse(f"{PREFIX}/commandes/{oid}/{token}", status_code=303)
        if consent != "1":
            return confirm_page(o, oid, token, "Pour recevoir le relevé immédiatement, cochez la case : la fourniture "
                                "immédiate met fin au droit de rétractation.")
        store.log("consent_fr", request.state.vid, oid, text="L221-28 13° waiver accepted")
        store.log("checkout_click", request.state.vid, oid, market="fr")
        if cfg.fake_payments:
            if store.transition(oid, ("draft", "checkout"), "paid", paid_at=store_mod.now(),
                                amount_cents=cfg.price_cents_fr, currency="EUR", creem_order_id="fake"):
                store.log("paid", o["visitor"], oid, amount_cents=cfg.price_cents_fr, fake=True)
                fulfiller.submit(oid)
            return RedirectResponse(f"{PREFIX}/commandes/{oid}/{token}", status_code=303)
        if not cfg.payments_ready_fr:
            raise HTTPException(503, "Paiement non configuré.")
        try:
            co = payments.create_checkout(cfg, o)
        except payments.PaymentError as e:
            store.log("checkout_error", request.state.vid, oid, error=str(e)[:300])
            return inner("Paiement indisponible", "Le paiement est momentanément indisponible",
                         f'<div class="panel"><p class="err">La page de paiement n\'a pas pu s\'ouvrir. Rien n\'a été '
                         f'débité. Réessayez dans une minute.</p><div class="actions"><a class="btn btn-navy" '
                         f'href="{PREFIX}/commande/{oid}/{token}">Réessayer</a></div></div>')
        store.update(oid, status="checkout", checkout_id=co.get("id"))
        return RedirectResponse(co["checkout_url"], status_code=303)

    @app.get(PREFIX + "/commandes/{oid}/{token}", response_class=HTMLResponse)
    def fr_status(oid: str, token: str):
        o = order_or_404(oid, token)
        s = o["status"]
        d = o["loss_date"]
        where = (f'<p class="lede" style="margin:-6px 0 22px">{escape(o["matched_address"] or o["address"])} · '
                 f'{d[8:10]}/{d[5:7]}/{d[:4]}</p>')

        def show(title, kind, head, text, refresh=None):
            return inner(title, "Votre relevé météo", where + f'<div class="panel">{site.status_block(kind, head, text)}'
                         f'</div>', refresh=refresh, eyebrow="Étape 3 sur 3")

        email = escape(o["email"])
        if s in ("draft", "checkout"):
            h, t = fr_site.STATUS_TEXT["wait_pay"]
            return show("En attente du paiement", "wait", h, t, refresh=5)
        if s in ("paid", "generating"):
            h, t = fr_site.STATUS_TEXT["building"]
            return show("Production du relevé", "wait", h, t.format(email=email), refresh=5)
        if s == "ready":
            sent = {"sent": f" Une copie a été envoyée à {email}.", None: f" Nous envoyons une copie à {email}."}.get(
                o["email_status"], "")
            return show("Votre relevé est prêt", "ok", "Votre relevé est prêt",
                        f'<p>Référence <span class="rid">{o["report_id"]}</span></p><div class="actions">'
                        f'<a class="btn btn-amber" href="/orders/{oid}/{token}/report.pdf">Télécharger le PDF</a></div>'
                        f'<p class="fine">Ajoutez cette page à vos favoris pour le retélécharger.{sent}</p>')
        h, t = fr_site.STATUS_TEXT["refunded" if s == "refunded" else "failed"]
        return show(h, "bad", h, t.format(email=email))

    # -- order form API -----------------------------------------------------------------------------------------
    @app.get("/api/fr/suggest")
    def api_fr_suggest(q: str = ""):
        results, ok = geocode.suggest(q)
        return {"results": results, "ok": ok}

    @app.get("/api/fr/geocode")
    def api_fr_geocode(q: str = ""):
        hit = geocode.find(q)
        return {"ok": hit is not None, **(hit or {})}

    @app.get("/api/fr/reverse")
    def api_fr_reverse(lat: float, lon: float):
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise HTTPException(400)
        r = geocode.reverse(lat, lon)
        area = f"{r['city']} ({r['dep']})" if r.get("city") and r.get("dep") else r.get("city")
        return {**r, "area": area}
