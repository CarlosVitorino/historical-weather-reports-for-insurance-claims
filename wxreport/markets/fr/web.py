"""Routes for the French site (/fr), registered on the main app by web.create_app.

Public: /fr, /fr/commande, /fr/guides(/…), /fr/methodologie, /fr/releves(/…), /fr/tempetes(/…), legal pages.
Private (noindex): /fr/commande/<id>/<token> (confirm + pay), /fr/commandes/<id>/<token> (status).
API for the order form: /api/fr/suggest, /api/fr/geocode, /api/fr/reverse (French address service, proxied).
"""
import os
import shutil
from datetime import date, datetime, timedelta, timezone
from html import escape
from urllib.parse import urlencode

from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, PlainTextResponse, RedirectResponse

from ... import adclicks, check, indexnow, seo, site, warnings_page
from ...fulfil import order_dir
from ...snapshot import ORDER_TIMEOUT, Snapshot, SourceUnavailable
from . import (EN_PATHS, EN_PREFIX, KINDS, MIN_DATE, PREFIX, TZ, content, content_en, geocode, home, kind_of, lang_of,
               legal, link, order_path, pair, price_label, price_text, releves, storm_pages, storms, tr, wind)
from . import check as fr_check, checkdata, live, notify, places, site as fr_site
from .departements import DEPARTEMENTS
from ...timewin import local_day
from ...assets import STATIC
from ...markets import home_alternates
from ... import orders
from ...geo import distance_km
from ...orders import EMAIL
from .market import MARKET

EMPTY = {"towns": [], "national": []}


def released(db: "wind.WindDB | None") -> set[str]:
    """The storm pages search engines may index (storms.release: a few new ones a day)."""
    if db is None:
        return set()
    return storms.release(db, storm_data(db), date.today())


def storm_data(db: "wind.WindDB | None") -> dict:
    """Towns, their storm days and the national storm days (storms.CACHE): never blocks a page for long."""
    if db is None:
        return EMPTY
    return storms.CACHE.get(db) or EMPTY


# Pages that give no description of their own (order and status pages, mostly) fall back to these.
DESCRIPTION = {
    "fr": ("Relevé météo à une adresse en France à une date : rafales, pluie, orage et grêle, gel, neige et vigilances "
           "Météo-France, avec la distance et la direction de chaque station. PDF."),
    "en": ("Weather report for one address in France on one date: gusts, rain, thunderstorms and hail, frost, snow and "
           "Météo-France warnings, with each station's distance and direction. PDF."),
}


def seo_product(base: str, cents: int) -> dict:
    return {"@context": "https://schema.org", "@type": "Product", "@id": f"{base}{PREFIX}#releve",
            "name": "Relevé météo à l'adresse", "brand": {"@type": "Brand", "name": "Weather Evidence"},
            "image": f"{base}/static/fr/exemple-p1.webp",
            "description": "Le temps qu'il a fait à une adresse en France à une date : rafales, pluie à l'adresse "
                           "heure par heure, orage et grêle observés, gel, neige, verglas, brouillard et vigilances "
                           "Météo-France, avec la distance et la direction de chaque station. PDF.",
            "offers": {"@type": "Offer", "price": f"{cents / 100:.2f}", "priceCurrency": "EUR",
                       "availability": "https://schema.org/InStock", "url": f"{base}{PREFIX}/commande",
                       "areaServed": "FR", "seller": {"@id": f"{base}/#org"},
                       **seo.delivery_and_returns(base, "FR", "EUR", f"{PREFIX}/cgv")}}


def crumbs_ld(base: str, trail: list[tuple[str, str]]) -> dict:
    return {"@context": "https://schema.org", "@type": "BreadcrumbList",
            "itemListElement": [{"@type": "ListItem", "position": i, "name": n, "item": f"{base}{p}"}
                                for i, (n, p) in enumerate(trail, 1)]}


def article_ld(base: str, p, lang: str = "fr") -> list[dict]:
    trail = [(tr(lang)("Accueil", "Home"), home(lang)), *([p.parent] if p.parent else []), (p.h1, p.path)]
    return [{"@context": "https://schema.org", "@type": "Article", "headline": p.h1, "description": p.description,
             "url": f"{base}{p.path}", "dateModified": p.updated.isoformat(),
             "inLanguage": "en" if lang == "en" else "fr-FR",
             "author": {"@type": "Organization", "name": "Weather Evidence", "url": f"{base}{home(lang)}"},
             "publisher": {"@type": "Organization", "name": "Weather Evidence", "url": f"{base}/"}},
            crumbs_ld(base, trail)]


def pair_alternates(base: str, fr_path: str, en_path: str) -> list[tuple[str, str]]:
    """hreflang between a France page and its English version."""
    return [("fr-FR", f"{base}{fr_path}"), ("en-FR", f"{base}{en_path}")]


def sitemap_alternates(base: str, paths=()) -> dict:
    """path → hreflang set, for every France page that has an English version (the same sets the pages carry).
    paths: the sitemap's other entries; the storm pages among them are paired with their twin."""
    out = {PREFIX: home_alternates(base), EN_PREFIX: home_alternates(base)}
    for path in paths:
        if path.startswith((storms.SECTION, link(storms.SECTION, "en"))):
            alt = pair(path)
            out[path] = pair_alternates(base, alt["fr"], alt["en"])
    for fr_path, en_path in [(order_path("fr"), order_path("en")), (releves.INDEX["fr"], releves.INDEX["en"]),
                             *((releves.alternates(r)["fr"], releves.alternates(r)["en"]) for r in releves.RELEVES),
                             *EN_PATHS.items()]:
        out[fr_path] = out[en_path] = pair_alternates(base, fr_path, en_path)
    return out


def crumbs_html(trail: list[tuple[str, str]], lang: str = "fr") -> str:
    links = " / ".join(f'<a href="{p}">{escape(n)}</a>' for n, p in trail[:-1])
    label = "Breadcrumb" if lang == "en" else "Fil d\'Ariane"
    return f'<nav class="crumbs" aria-label="{label}">{links} / {escape(trail[-1][0])}</nav>'


def has_sample() -> bool:
    return (STATIC / "fr" / "exemple-releve.pdf").exists()


def sitemap_entries(cfg, db: "wind.WindDB | None") -> list[tuple[str, date]]:
    guides, pages = content.pages(price_label(cfg.price_cents("fr")))
    out = [(PREFIX, content.UPDATED), (f"{PREFIX}/commande", content.UPDATED), (f"{PREFIX}/guides", content.UPDATED),
           *((p.path, p.updated) for p in pages.values()), *((p, legal.UPDATED) for p in legal.PAGES),
           *((r.path, releves.UPDATED) for r in releves.RELEVES),
           (EN_PREFIX, content.UPDATED), (f"{EN_PREFIX}/order", content.UPDATED),
           *((p, releves.UPDATED) for p in releves.BY_PATH_EN), *((p, releves.UPDATED) for p in releves.INDEX.values()),
           *((link(p, "en"), d) for p, d in [(f"{PREFIX}/guides", content.UPDATED),
                                             *((p.path, p.updated) for p in pages.values()),
                                             *((p, legal.UPDATED) for p in legal.PAGES)])]
    if has_sample():
        out.append((fr_site.SAMPLE_PDF, content.UPDATED))
    if db is not None:
        data = storm_data(db)
        if data["towns"]:
            today = storm_pages.synced_day(db.get_meta("synced"))
            out.append((storms.SECTION, today))
        ok = released(db)
        towns = [(c, days) for c, days in data["towns"] if c.path in ok]
        st = [(f"{storms.SECTION}/{d}", today) for d in sorted({c.dep_slug for c, _ in towns})]
        st += [(c.path, days[0]["day"]) for c, days in towns]
        st += [(wind.day_path(d["day"]), date.fromisoformat(d["day"])) for d in data["national"]
               if wind.day_path(d["day"]) in ok]
        out += st + [(link(p, "en"), d) for p, d in st]     # each storm page in English too
        if data["towns"]:
            out.append((link(storms.SECTION, "en"), today))
    return out


def register(app: FastAPI, ctx) -> None:
    cfg, store, log_view = ctx.cfg, ctx.store, ctx.log_view
    warnings = ctx.warnings
    db = ctx.resources.get("wind_db") or wind.WindDB(cfg.data_dir / "fr_wind.db")
    if os.environ.get("FR_WIND_SYNC", "0").strip() in ("1", "true", "yes"):
        store.reset_alerts()
        # French storm pages: daily maximum gusts from Météo-France, as soon as a day is published;
        # after each round: the emails to people waiting for a day, and Bing told about a storm day just published
        ctx.on_startup.append(lambda: wind.start(db, [lambda new: notify.send_due(cfg, store, db),
                                                      lambda new: indexnow.wake() if new else None]))
    wind.use_names(db.names())        # this season's storm names, read before the last restart (names.py)
    ctx.on_startup.append(lambda: storms.CACHE.get(db, wait=0))   # storm pages: work them out in the background
    base = cfg.base_url

    def sitemap_part() -> tuple[list[tuple[str, date]], dict]:
        entries = sitemap_entries(cfg, db)
        warn, warn_alt = warnings_page.sitemap_part(base, "fr", warnings.state)
        return entries + warn, sitemap_alternates(base, [p for p, _ in entries]) | warn_alt
    ctx.sitemap.append(sitemap_part)
    price = price_label(cfg.price_cents("fr"))
    prices = {lang: price_text(cfg.price_cents("fr"), lang) for lang in ("fr", "en")}
    guides, pages = content.pages(price)

    def page(title, body, url="", index=False, jsonld=None, description="", map_assets=False, refresh=None,
             alternates=None, lang="fr", alt=None, storm=False):
        """storm: a storm page, with its line under the name and a quieter order button. alt: this page's French and English addresses, for the header's language switch."""
        return HTMLResponse(site.layout(title, body, refresh, description=description or DESCRIPTION[lang],
                                        map_assets=map_assets, url=url, index=index, jsonld=jsonld, lang=lang,
                                        nav=fr_site.nav(prices[lang], lang, alt, quiet=storm),
                                        tagline=tr(lang)("La mémoire des tempêtes", "The memory of storms") if storm else "",
                                        footer=fr_site.footer(lang),
                                        home=home(lang), alternates=alternates))

    def inner(title, heading, body, eyebrow="", refresh=None, map_assets=False, lang="fr", alt=None):
        eb = f'<p class="eyebrow">{escape(eyebrow)}</p>' if eyebrow else ""
        return page(title, site.inner(f"{eb}<h1>{escape(heading)}</h1>{body}"), refresh=refresh,
                    map_assets=map_assets, lang=lang, alt=alt)

    # -- public pages ------------------------------------------------------------------------------------------
    @app.get(PREFIX, response_class=HTMLResponse)
    def fr_home(request: Request):
        log_view(request)
        return page(f"Relevé météo à l'adresse pour l'assurance, moins cher qu'un certificat d'intempérie — {price}",
                    fr_site.landing(price, has_sample()), url=f"{base}{PREFIX}", index=True, map_assets=True,
                    alternates=home_alternates(base),
                    jsonld=[{"@context": "https://schema.org", "@type": "Organization", "@id": f"{base}/#org",
                             "name": "Weather Evidence", "url": f"{base}/"}, seo_product(base, cfg.price_cents("fr"))],
                    description=f"Vent, pluie, grêle, gel, neige, brouillard et vigilances Météo-France à votre "
                                f"adresse le jour du sinistre, station par station. Alternative au certificat "
                                f"d'intempérie : {price}, PDF en une minute.")

    @app.get(EN_PREFIX, response_class=HTMLResponse)
    def fr_home_en(request: Request):
        log_view(request)
        p = prices["en"]
        return page(f"Weather report for an address in France, for your insurance claim — {p}",
                    fr_site.landing(p, has_sample(), "en"), url=f"{base}{EN_PREFIX}", index=True, map_assets=True,
                    alternates=home_alternates(base), lang="en",
                    description=f"Wind, rain, hail, frost, snow, fog and Météo-France warnings at your address in "
                                f"France on the day of the loss, station by station. {p}, PDF in about a minute.")

    def order_alt(request: Request) -> dict:
        q = f"?{request.url.query}" if request.url.query else ""
        return {"fr": order_path("fr") + q, "en": order_path("en") + q}

    if warnings is not None:
        fr_warn, warn_kinds = warnings_page.FR_PATH, "vent, pluie, orages et grêle, neige et verglas, grand froid, inondation"

        @app.get(fr_warn, response_class=HTMLResponse)
        def fr_warnings(request: Request):
            if to := warnings_page.old_tab_url("fr", request.url.query):
                return RedirectResponse(to, status_code=301)
            log_view(request)
            return page("Alertes météo en France en cours : carte par département — Weather Evidence",
                        warnings_page.page(warnings.state, "fr"), url=f"{base}{fr_warn}", index=True,
                        description="Les alertes météo officielles en cours et à venir en France, département par "
                                    f"département, d'après les vigilances Météo-France (MeteoAlarm) : {warn_kinds}.")

        @app.get(fr_warn + "/{seg}", response_class=HTMLResponse)
        def fr_warnings_hub(request: Request, seg: str):
            tab = warnings_page.tab_from_path("fr", seg)
            if not tab:
                raise HTTPException(404)
            log_view(request)
            where, src = (("en Europe", "MeteoAlarm") if tab == "eu" else ("aux États-Unis", "NWS"))
            path, en_path = warnings_page.hub_path("fr", tab), warnings_page.hub_path("en", tab)
            return page(f"Alertes météo {where} en cours : carte — Weather Evidence",
                        warnings_page.page(warnings.state, "fr", tab=tab), url=f"{base}{path}", index=False,
                        alternates=[("fr", f"{base}{path}"), ("en", f"{base}{en_path}")],
                        description=f"Les alertes météo officielles en cours et à venir {where} ({src}) sur une carte : "
                                    f"{warn_kinds}.")

        @app.get(fr_warn + "/{seg}/{slug}", response_class=HTMLResponse)
        def fr_warnings_region(request: Request, seg: str, slug: str):
            region = warnings_page.region_from_path("fr", seg, slug)
            if not region:
                raise HTTPException(404)
            tab, code = region
            path, en_path = warnings_page.region_path("fr", tab, code), warnings_page.region_path("en", tab, code)
            if path == fr_warn:      # France has the site's own warnings page
                return RedirectResponse(path, status_code=301)
            log_view(request)
            name = warnings_page.region_name(tab, code, "fr")
            src = "du National Weather Service" if tab == "us" else "de MeteoAlarm et du service météo national"
            return page(f"Alertes météo en cours : {name} — Weather Evidence",
                        warnings_page.page(warnings.state, "fr", region), url=f"{base}{path}", index=False,
                        alternates=[("fr", f"{base}{path}"), ("en", f"{base}{en_path}")],
                        description=f"Les alertes météo officielles en cours et à venir : {name}, d'après les données "
                                    f"{src} : {warn_kinds}.")

    @app.get(f"{PREFIX}/commande", response_class=HTMLResponse)
    def fr_order_page(request: Request):
        log_view(request, "order_view")
        prefill = {k: request.query_params.get(k) for k in ("address", "loss_date", "email", "lat", "lon", "type")}
        return page(f"Commander un relevé météo à l'adresse — Weather Evidence",
                    fr_site.order_page(fr_site.order_form(prefill), price), url=f"{base}{PREFIX}/commande",
                    index=True, map_assets=True, alt=order_alt(request),
                    alternates=pair_alternates(base, order_path("fr"), order_path("en")),
                    description=f"Indiquez l'adresse du bien et la date du sinistre. Vérifiez l'emplacement avant de "
                                f"payer {price} ; le PDF est prêt en une minute environ.")

    @app.get(f"{EN_PREFIX}/order", response_class=HTMLResponse)
    def fr_order_page_en(request: Request):
        log_view(request, "order_view")
        prefill = {k: request.query_params.get(k) for k in ("address", "loss_date", "email", "lat", "lon", "type")}
        p = prices["en"]
        return page("Order a weather report for an address in France — Weather Evidence",
                    fr_site.order_page(fr_site.order_form(prefill, lang="en"), p, "en"),
                    url=f"{base}{EN_PREFIX}/order", index=True, map_assets=True, lang="en", alt=order_alt(request),
                    alternates=pair_alternates(base, order_path("fr"), order_path("en")),
                    description=f"Enter the property's address in France and the date of loss. Check the location "
                                f"before paying {p}; the PDF is ready in about a minute.")

    def check_view(request: Request, lang: str, partial: bool = False):
        """La vérification gratuite: adresse + date → une réponse courte tirée de fr_wind.db, puis le relevé."""
        t = tr(lang)
        if not partial:
            log_view(request, "check_view")
        q = request.query_params
        address = " ".join((q.get("address") or "").split())[:200]
        date_ = q.get("date") or ""
        kind = q.get("type") if q.get("type") in KINDS else ""
        today = notify.today()
        w = fr_check.words(lang)
        f = lambda **k: check.form(fr_check.path(lang), w, fr_check.api(lang), kind=kind, variant="plain",  # noqa: E731
                                   max_day=today, min_day=MIN_DATE, today_ok=True, **k)
        title = t("Vérification gratuite d'une adresse — Weather Evidence", "Free check for an address in France — "
                  "Weather Evidence")
        alt = {"fr": fr_check.path("fr") + (f"?{request.url.query}" if request.url.query else ""),
               "en": fr_check.path("en") + (f"?{request.url.query}" if request.url.query else "")}

        def ask(error: str = "", reason: str = ""):
            if reason:
                store.log("check_error", request.state.vid, reason=reason, market="fr")
            try:
                d0 = date.fromisoformat(date_)
            except ValueError:
                d0 = None
            body = check.ask_page(
                t("Que s'est-il passé chez vous ce jour-là ?", "What happened at your address that day?"),
                t(f"Entrez l'adresse et la date : on vous dit gratuitement s'il y a eu tempête, coup de vent, grêle ou "
                  f"fortes pluies près de chez vous. Les mesures, station par station, sont dans le relevé à "
                  f"{prices[lang]}.",
                  f"Enter the address and the date: we tell you for free whether there was a storm, strong wind, hail "
                  f"or heavy rain near your address. The measurements, station by station, are in the "
                  f"{prices[lang]} report."),
                f(address=address, day=d0), error, t("Vérification gratuite", "Free check"))
            return page(title, body, lang=lang, alt=alt, url=f"{base}{fr_check.path(lang)}")

        if not address:      # also a link that only carries the day (the storm banner)
            return ask()
        try:
            day = date.fromisoformat(date_)
        except ValueError:
            return ask(t("Indiquez la date du sinistre.", "Enter the date of the loss."), "bad_date")
        if day > today:
            return ask(t("Cette date est dans le futur. Choisissez la date du sinistre.",
                         "That date is in the future. Pick the date of the loss."), "future_date")
        if day < MIN_DATE:
            return ask(t(f"Les relevés couvrent les dates depuis {MIN_DATE.year}.",
                         f"Reports cover dates from {MIN_DATE.year}."), "date_too_old")
        try:
            lat, lon = float(q.get("lat") or ""), float(q.get("lon") or "")
        except ValueError:
            lat = lon = None
        label, dep = address, (q.get("dep") if q.get("dep") in DEPARTEMENTS else None)
        if lat is not None and lon is not None and geocode.in_metropole(lat, lon):
            if dep is None:
                dep = geocode.reverse(lat, lon).get("dep")
        else:
            hit = geocode.find(address)
            if hit is None:
                return ask(t("Adresse introuvable. Choisissez-la dans les suggestions, ou ajoutez le code postal et la "
                             "ville.", "We couldn't find that address. Pick it from the suggestions, or add the "
                             "postcode and town."), "address_not_found")
            lat, lon, label, dep = hit["lat"], hit["lon"], hit["label"] or address, hit.get("dep")
        P = fr_check.page(lang, prices[lang], day)

        def answer(address_or_none):
            r = (fr_check._none(lang, "pending") if day == today
                 else fr_check.result(db, lat, lon, day, label, dep, kind, lang))
            place = {"address": label, "date": day.isoformat(), "lat": f"{lat:.6f}", "lon": f"{lon:.6f}",
                     "dep": dep or "", "type": kind}
            if r.pending:    # nothing to sell yet: the answer, and the report after it, come by email
                store.log("check", request.state.vid, market="fr", level="pending")
                head = (f'<div class="vr-verdict vr-none"><i class="dot"></i><div><b>{escape(r.title)}</b>'
                        f'<span>{escape(r.text)}</span></div></div>')
                body = (head + notify.form(lang, place) + f'<details class="vr-again"><summary>{escape(P.again)}'
                        f'</summary>{f(address=label)}</details>')
                return body if address_or_none is None else check._head(address_or_none, P) + f'<div class="vr-body">{body}</div></div>'
            store.log("check", request.state.vid, market="fr", level=r.level)
            oq = {"address": label, "loss_date": day.isoformat(), "lat": f"{lat:.6f}", "lon": f"{lon:.6f}",
                  "type": kind or r.kind, "from": "check"}
            oq = {k: v for k, v in oq.items() if v}
            return check.result_page(address_or_none, r, P, f"{order_path(lang)}?{urlencode(oq)}",
                                     f(address=label, day=day), label=label)

        if partial:      # the answer alone, loaded into the page by static/check.js
            return HTMLResponse(answer(None), headers={"X-Robots-Tag": "noindex, nofollow"})
        if day == today or day < checkdata.FREE_FROM or checkdata.ready(lat, lon, dep, day):
            return page(title, answer(label), lang=lang, alt=alt, url=f"{base}{fr_check.path(lang)}")
        pq = {"address": label, "date": day.isoformat(), "lat": f"{lat:.6f}", "lon": f"{lon:.6f}", "dep": dep or "",
              "type": kind}
        part = fr_check.part_path(lang) + "?" + urlencode({k: v for k, v in pq.items() if v})
        body = check.loading_page(label, P, part, t("Lecture des mesures Météo-France…", "Reading Météo-France's "
                                                    "measurements…"),
                                  [t("Recherche des stations autour de votre adresse", "Finding the stations around "
                                     "your address"),
                                   t("Téléchargement des mesures horaires de Météo-France", "Downloading Météo-France's "
                                     "hourly measurements"),
                                   t("Lecture de la veille, du jour et du lendemain", "Reading the day before, the day "
                                     "and the day after")],
                                  t("La lecture des mesures a échoué. Réessayez dans quelques minutes.",
                                    "Reading the measurements failed. Please try again in a few minutes."))
        return page(title, body, lang=lang, alt=alt, url=f"{base}{fr_check.path(lang)}")

    # -- "email me when it is published" (notify.py) ---------------------------------------------------------------
    def alert_signup(request: Request, lang: str, address: str, day_: str, lat: str, lon: str, dep: str, kind: str,
                     email: str, website: str):
        t = tr(lang)
        heading = t("C'est noté", "You're on the list")
        address, email = " ".join(address.split())[:200], email.strip()[:200]
        try:
            day, flat, flon = date.fromisoformat(day_), float(lat), float(lon)
        except ValueError:
            return RedirectResponse(fr_check.path(lang), status_code=303)
        if not address or not notify.offered(day) or not geocode.in_metropole(flat, flon):
            return RedirectResponse(fr_check.path(lang), status_code=303)
        place = {"address": address, "date": day.isoformat(), "lat": f"{flat:.6f}", "lon": f"{flon:.6f}",
                 "dep": dep if dep in DEPARTEMENTS else "", "type": kind if kind in KINDS else ""}

        def again(error: str, reason: str):
            store.log("alert_error", request.state.vid, reason=reason, market="fr")
            return inner(t("Recevoir la réponse par e-mail", "Get the answer by email"), address,
                         notify.form(lang, place, error, email), lang=lang)
        if website:          # a field people don't see: a robot filled it in
            return inner(heading, heading, "", lang=lang)
        if not orders.EMAIL.match(email):
            return again(t("Indiquez une adresse e-mail valide.", "Enter a valid email address."), "bad_email")
        a = store.add_alert(notify.MAX_WAITING, visitor=request.state.vid, market="fr", lang=lang, email=email,
                            address=address, lat=flat, lon=flon, dep=place["dep"] or None, day=day.isoformat(),
                            kind=place["type"] or None)
        if a is None:
            return again(t("Cette adresse e-mail a déjà plusieurs demandes en attente.",
                           "This email already has several requests waiting."), "too_many")
        store.log("alert_signup", request.state.vid, market="fr", day=day.isoformat())
        return inner(heading, heading, notify.done_page(lang, a), eyebrow=t("Vérification gratuite", "Free check"),
                     lang=lang)

    @app.post(notify.SIGNUP["fr"], response_class=HTMLResponse)
    def fr_alert(request: Request, address: str = Form(""), date: str = Form(""), lat: str = Form(""),
                 lon: str = Form(""), dep: str = Form(""), type: str = Form(""), email: str = Form(""),
                 website: str = Form("")):
        return alert_signup(request, "fr", address, date, lat, lon, dep, type, email, website)

    @app.post(notify.SIGNUP["en"], response_class=HTMLResponse)
    def fr_alert_en(request: Request, address: str = Form(""), date: str = Form(""), lat: str = Form(""),
                    lon: str = Form(""), dep: str = Form(""), type: str = Form(""), email: str = Form(""),
                    website: str = Form("")):
        return alert_signup(request, "en", address, date, lat, lon, dep, type, email, website)

    def alert_or_404(token: str) -> dict:
        a = store.alert(token)
        if not a or a["market"] != "fr":
            raise HTTPException(404)
        return a

    @app.get(notify.LINK + "/{token}")
    def fr_alert_open(token: str):
        """The button in the email: note the click, then the free check with everything filled in."""
        a = alert_or_404(token)
        if a["status"] == "cancelled":
            return RedirectResponse(fr_check.path(a["lang"]), status_code=303)
        if a["status"] in ("sent", "nodata"):
            store.open_alert(a["id"])
        return RedirectResponse(notify.target(a), status_code=303)

    @app.get(notify.LINK + "/{token}/stop", response_class=HTMLResponse)
    def fr_alert_stop(token: str):
        """Asks first: mail filters open links on their own, and must not delete anything."""
        a = alert_or_404(token)
        t = tr(a["lang"])
        if a["status"] == "cancelled":
            return alert_gone(a["lang"])
        h = t("Supprimer votre e-mail", "Delete your email")
        return inner(h, h, f'<div class="panel"><p>{escape(a["email"])}<br>{escape(a["address"])}</p>'
                     f'<form method="post" action="{notify.LINK}/{a["token"]}/stop"><div class="actions">'
                     f'<button class="btn btn-navy" type="submit">{t("Supprimer", "Delete")}</button></div></form></div>',
                     lang=a["lang"])

    def alert_gone(lang: str):
        h = tr(lang)("E-mail supprimé", "Email deleted")
        return inner(h, h, f'<div class="panel"><p>{tr(lang)("Votre e-mail et votre adresse sont effacés. Vous ne recevrez rien.", "Your email and address are erased. You will not receive anything.")}</p></div>', lang=lang)

    @app.post(notify.LINK + "/{token}/stop", response_class=HTMLResponse)
    def fr_alert_stopped(token: str):
        a = alert_or_404(token)
        if a["status"] != "cancelled":
            store.cancel_alert(a["id"])
            store.log("alert_cancelled", market="fr")
        return alert_gone(a["lang"])

    @app.get(fr_check.PATHS["fr"], response_class=HTMLResponse)
    def fr_check_page(request: Request):
        return check_view(request, "fr")

    @app.get(fr_check.PATHS["en"], response_class=HTMLResponse)
    def fr_check_page_en(request: Request):
        return check_view(request, "en")

    @app.get(fr_check.part_path("fr"), response_class=HTMLResponse)
    def fr_check_part(request: Request):
        return check_view(request, "fr", partial=True)

    @app.get(fr_check.part_path("en"), response_class=HTMLResponse)
    def fr_check_part_en(request: Request):
        return check_view(request, "en", partial=True)

    guides_en, pages_en = content_en.pages(prices["en"])

    def guides_index(request: Request, lang: str):
        log_view(request)
        t = tr(lang)
        items = "".join(f'<li><a href="{p.path}"><b>{escape(p.h1)}</b><span>{escape(p.description)}</span></a></li>'
                        for p in (guides_en if lang == "en" else guides))
        path = link(f"{PREFIX}/guides", lang)
        storms_link = link(storms.SECTION, lang)
        body = (f'<div class="page page-text article">{crumbs_html([(t("Accueil", "Home"), home(lang)), ("Guides", "")], lang)}'
                f'<p class="eyebrow">Guides</p><h1>{t("Tempête, assurance et données météo", "Storms, insurance and weather data in France")}</h1>'
                + t(f'<p class="lede">Des guides pour retrouver et lire les mesures météo d\'une date passée, et les '
                    f'utiliser après un sinistre. Pour une tempête précise, voir les <a href="{storms_link}">jours de '
                    f'tempête</a>.</p>',
                    f'<p class="lede">Guides to finding and reading the weather measurements of a past date in France, '
                    f'and using them after a loss. For a particular storm, see the <a href="{storms_link}">storm '
                    f'days</a>.</p>') + f'<ul class="glist">{items}</ul></div>')
        alt = pair(path)
        return page(t("Guides : tempête, assurance et relevés météo — Weather Evidence",
                      "Guides: storms, insurance and weather records in France — Weather Evidence"), body,
                    url=f"{base}{path}", index=True, lang=lang, alt=alt, alternates=pair_alternates(base, alt["fr"], alt["en"]),
                    jsonld=[crumbs_ld(base, [(t("Accueil", "Home"), home(lang)), ("Guides", path)])],
                    description=t("Certificat d'intempérie, seuil de 100 km/h, refus de l'assureur, station météo la "
                                  "plus proche : guides pour votre sinistre tempête.",
                                  "Weather certificate, the 100 km/h threshold, a refused claim, the nearest weather "
                                  "station: guides for a storm claim in France."))

    @app.get(f"{PREFIX}/guides", response_class=HTMLResponse)
    def fr_guides(request: Request):
        return guides_index(request, "fr")

    @app.get(link(f"{PREFIX}/guides", "en"), response_class=HTMLResponse)
    def fr_guides_en(request: Request):
        return guides_index(request, "en")

    def content_page(request: Request):
        path = request.url.path
        lang = "en" if path in pages_en else "fr"
        t = tr(lang)
        p = (pages_en if lang == "en" else pages)[path]
        log_view(request)
        rel = content.related(p.path, guides_en if lang == "en" else guides)
        more = ""
        if rel:
            li = "".join(f'<li><a href="{r.path}"><b>{escape(r.h1)}</b><span>{escape(r.description)}</span></a></li>'
                         for r in rel)
            more = f'<div class="more"><h2>{t("À lire aussi", "Read next")}</h2><ul class="glist">{li}</ul></div>'
        trail = [(t("Accueil", "Home"), home(lang)), *([p.parent] if p.parent else []), (p.h1, p.path)]
        updated = (f"Mis à jour le {wind.day_fr(p.updated)}" if lang == "fr"
                   else f"Updated {p.updated.day} {p.updated:%B %Y}")
        body = (f'<article class="page page-text article">{crumbs_html(trail, lang)}<p class="eyebrow">{escape(p.eyebrow)}</p>'
                f'<h1>{escape(p.h1)}</h1><p class="updated">{updated}</p>{p.body}{more}</article>')
        alt = pair(path)
        return page(p.title, body, url=f"{base}{p.path}", index=True, jsonld=article_ld(base, p, lang),
                    description=p.description, lang=lang, alt=alt,
                    alternates=pair_alternates(base, alt["fr"], alt["en"]))

    for path in [*pages, *pages_en]:
        app.add_api_route(path, content_page, methods=["GET"], response_class=HTMLResponse)

    def releve_page(request: Request):
        path = request.url.path
        lang = "en" if path in releves.BY_PATH_EN else "fr"
        r = (releves.BY_PATH_EN if lang == "en" else releves.BY_PATH)[path]
        log_view(request)
        en = releves.EN[r.kind]
        body = releves.body(r, prices[lang], fr_site.other_cards(r.kind, lang), fr_site.credits(lang), lang)
        title, desc, name = (en["title"], en["description"], en["name"]) if lang == "en" else (r.title, r.description,
                                                                                                r.name)
        alt = releves.alternates(r)
        return page(title, body, url=f"{base}{path}", index=True, description=desc, lang=lang, alt=alt,
                    alternates=pair_alternates(base, alt["fr"], alt["en"]),
                    jsonld=[crumbs_ld(base, [(tr(lang)("Accueil", "Home"), home(lang)), (name, path)])])

    for path in [*releves.BY_PATH, *releves.BY_PATH_EN]:
        app.add_api_route(path, releve_page, methods=["GET"], response_class=HTMLResponse)

    def legal_page(request: Request):
        path = request.url.path
        lang = "en" if path in legal.PAGES_EN else "fr"
        lp = (legal.PAGES_EN if lang == "en" else legal.PAGES)[path](cfg)
        log_view(request)
        body = (f'<article class="page page-text article">'
                f'{crumbs_html([(tr(lang)("Accueil", "Home"), home(lang)), (lp.h1, lp.path)], lang)}'
                f'<p class="eyebrow">{escape(lp.eyebrow)}</p><h1>{escape(lp.h1)}</h1>{lp.body}</article>')
        alt = pair(path)
        return page(lp.title, body, url=f"{base}{lp.path}", index=True, description=lp.description, lang=lang,
                    alt=alt, alternates=pair_alternates(base, alt["fr"], alt["en"]))

    for path in [*legal.PAGES, *legal.PAGES_EN]:
        app.add_api_route(path, legal_page, methods=["GET"], response_class=HTMLResponse)

    def releves_index(request: Request, lang: str):
        log_view(request)
        t = tr(lang)
        idx = releves.INDEX
        return page(t("Relevés météo par type de sinistre — Weather Evidence",
                      "Weather reports for France by type of claim — Weather Evidence"),
                    fr_site.releves_index(prices[lang], lang), url=f"{base}{idx[lang]}", index=True, lang=lang,
                    alt=idx, alternates=pair_alternates(base, idx["fr"], idx["en"]),
                    jsonld=[crumbs_ld(base, [(t("Accueil", "Home"), home(lang)), (t("Relevés", "Reports"), idx[lang])])],
                    description=t("Relevé tempête, grêle, pluie et inondation, gel, accident de la route ou relevé "
                                  f"complet : le temps à votre adresse à une date, d'après Météo-France. {prices['fr']} "
                                  "le PDF.",
                                  "Storm, hail, rain and flooding, frost, road accident or full report: the weather at "
                                  f"an address in France on a date, from Météo-France data. {prices['en']} PDF."))

    @app.get(releves.INDEX["fr"], response_class=HTMLResponse)
    def fr_releves(request: Request):
        return releves_index(request, "fr")

    @app.get(releves.INDEX["en"], response_class=HTMLResponse)
    def fr_releves_en(request: Request):
        return releves_index(request, "en")

    # -- storm pages (data-driven), the US Storm Reports tree: index → département → town ------------------------
    # The same tree in English under /fr/en/storms (storm_pages takes the language; slugs are the French ones).
    sec = storms.SECTION

    def storm_response(title, body, path, trail, description, index=True, lang="fr"):
        alt = pair(path)
        return page(title, body, url=f"{base}{path}", index=index, map_assets=True, description=description,
                    jsonld=[crumbs_ld(base, trail)], lang=lang, alt=alt, storm=True,
                    alternates=pair_alternates(base, alt["fr"], alt["en"]))

    def live_blocks(data: dict, dep: str, dep_name: str, lang: str, town=None, days=()) -> tuple[str, str]:
        """(right now, the strongest storms) for a town, or for a département."""
        now = datetime.now(wind.PARIS)
        top = live.strongest(db, town, "" if town else dep)
        storm = live.passing(db, dep, notify.today(), top)
        if town:
            own = {d["day"].isoformat() for d in days}
            href = lambda day: f"{link(town.path, lang)}?jour={day}#storm" if day in own else ""  # noqa: E731
        else:
            href = live.national_href({d["day"] for d in data["national"]}, lang)
        return (live.now_card(live.warnings_now(db, dep, now), storm, now, dep_name, lang, town),
                live.ranking(top, storm, town.name if town else dep_name, lang, href))

    def storm_list(request: Request, dep_slug: str = "", lang: str = "fr"):
        t = tr(lang)
        data = storm_data(db)
        towns = data["towns"]
        log_view(request)
        lsec = link(sec, lang)
        if not towns and not data["national"] and not dep_slug:   # the menu links here: until the first sync has run, a short page
            syncing = os.environ.get("FR_WIND_SYNC", "0").strip() in ("1", "true", "yes")
            if syncing:
                lede = t("Les données Météo-France des tempêtes sont en cours de chargement. Revenez dans quelques "
                         "minutes.", "The Météo-France storm data are loading. Come back in a few minutes.")
            else:   # a local server that never synced: say so, not "come back in a few minutes"
                lede = t("Les données Météo-France des tempêtes n'ont pas encore été chargées sur ce serveur.",
                         "The Météo-France storm data have not been loaded on this server yet.")
            hint = "" if syncing else "<!-- load them: wxreport fr-wind sync --dep 13 (or FR_WIND_SYNC=1) -->"
            body = (f'<div class="page page-text article"><p class="eyebrow">{t("Tempêtes", "Storms")}</p>'
                    f'<h1>{t("Tempêtes et coups de vent en France", "Storms and gales in France")}</h1>'
                    f'<p class="lede">{lede}</p>{hint}' + storm_pages.cta(prices[lang], lang=lang) + '</div>')
            return page(t("Tempêtes en France — Weather Evidence", "Storms in France — Weather Evidence"), body,
                        url=f"{base}{lsec}", index=False, refresh=60 if syncing else None, lang=lang, alt=pair(lsec))
        tq = storm_pages.TableQuery.parse(request.query_params)
        mine = [(c, d) for c, d in towns if not dep_slug or c.dep_slug == dep_slug]
        if dep_slug and not mine and not db.get_meta("synced"):
            raise HTTPException(404)
        code = wind.DEP_BY_SLUG[dep_slug] if dep_slug else ""      # a département without a town page yet has its page too
        today = storm_pages.synced_day(db.get_meta("synced"))
        counts: dict = {}
        for c, _ in towns:
            counts[(c.dep_slug, c.dep_name)] = counts.get((c.dep_slug, c.dep_name), 0) + 1
        deps = sorted(((sl, name, n) for (sl, name), n in counts.items()), key=lambda x: x[1])
        path = f"{lsec}/{dep_slug}" if dep_slug else lsec
        rows = storm_pages.table_rows(mine, tq, today)
        latest = {c.insee: d[0]["day"] for c, d in mine}
        table = storm_pages.storm_table(path, tq, rows, [c for c, _ in mine], latest, deps, dep_slug, lang)
        names = storm_pages.join([c.name for c, _ in mine][:12] + ([t("d'autres", "others")] if len(mine) > 12 else []),
                                 lang)
        y = wind.HISTORY_FROM.year
        if dep_slug:
            dep = DEPARTEMENTS[code][0]
            now = wind.storm_window(notify.today())      # a named storm measured here in the last days leads the title
            hit = now and any(now[2] <= x["day"] <= now[3] and x["n_storm"] for _, d in mine for x in d)
            storm_word = t("Tempête", "Storm") + (f" {now[1]}," if hit else "")
            trail = [*storm_pages.trail_home(lang), (dep, None)]
            if lang == "en":
                heading = f"{dep}: storms, gusts and hail by town"
                title = f"{storm_word} {dep} ({code}), France: gusts measured and latest storm"
                lede = (f"{storm_pages.latest_storm(mine, lang)} Every day of {storms.STORM_KMH} km/h gusts or hail near {escape(names)} since {y}, from "
                        f"Météo-France stations. Pick a row to see the stations on a map.")
                description = (f"{storm_pages.latest_storm(mine, lang)} Gusts and hail measured by Météo-France in "
                               f"{len(mine)} towns since {y}, with a free check of your address.")
            else:
                heading = f"{dep} : tempêtes, rafales et grêle par commune"
                title = f"{storm_word} {dep} ({code}) : rafales mesurées et dernière tempête"
                lede = (f"{storm_pages.latest_storm(mine, lang)} Chaque jour de rafales à {storms.STORM_KMH} km/h ou de grêle près de {escape(names)} depuis "
                        f"{y}, d'après les stations Météo-France. Choisissez une ligne pour voir les "
                        f"stations sur une carte.")
                description = (f"{storm_pages.latest_storm(mine, lang)} Rafales et grêle mesurées par Météo-France "
                               f"près de {storm_pages.plural(len(mine), 'commune')} depuis {y}. Vérifiez votre "
                               f"adresse gratuitement.")
            extra = ""
        else:
            trail = [storm_pages.trail_home(lang)[0], (t("Tempêtes", "Storms"), None)]
            if lang == "en":
                heading = "Storms and hail in France by town and date"
                title = "Storm and hail history by town in France — Weather Evidence"
                lede = ("When did a storm or hail hit your town? Every day of "
                        f"{storms.STORM_KMH} km/h gusts or hail near the towns below, since {y}, with the gusts "
                        "measured and the stations on a map. New towns are added with each new storm.")
                description = ("When did a storm or hail hit your town? Dates, gusts and hail measured by "
                               f"Météo-France near French towns since {y}.")
            else:
                heading = "Tempêtes et grêle par commune et par date"
                title = "Historique des tempêtes et de la grêle par commune — Weather Evidence"
                lede = ("Quand une tempête ou la grêle a-t-elle touché votre commune ? Chaque jour de rafales à "
                        f"{storms.STORM_KMH} km/h ou de grêle près des communes ci-dessous, depuis "
                        f"{y}, avec les rafales mesurées et les stations sur une carte. De nouvelles "
                        "communes s'ajoutent à chaque nouvelle tempête.")
                description = ("Quand une tempête ou la grêle a-t-elle touché votre commune ? Dates, rafales et grêle "
                               f"mesurées par Météo-France près des communes françaises depuis {y}.")
            extra = storm_pages.great_storms(data["national"], lang=lang)
        if dep_slug and not tq.q:
            now, rank = live_blocks(data, code, dep, lang)
            strong = [r for r in live.dep_days(db, code) if round(r["kmh"]) >= wind.STORM_KMH]
            last = max(strong, key=lambda r: r["day"], default=None)
            since = storm_pages.period_start(tq.period, today).isoformat()
            tops = {date.fromisoformat(r["day"]): r for r in strong if r["day"] >= since} if tq.kind in ("all", "vent") else {}
            ours = live.dep_stations(db, code)
            stations = [r | {"gust": r["fxi"] * 3.6} for r in (db.day(last["day"]) if last else []) if r["num"] in ours]
            body = storm_pages.dep_page(path, dep, code, trail, tq, rows, [c for c, _ in mine], latest, prices[lang], lang,
                                        now, rank, stations, tops, last,
                                        {d["day"] for d in data["national"]})
        else:
            banner = storm_pages.banner(db, data["national"], notify.today(), code, dep if dep_slug else "", lang)
            body = storm_pages.storm_index(path, heading, lede, trail, table, prices[lang], "", extra, lang, banner)
        # The index is always indexed; a département page once one of its towns is (storms.release).
        ok = released(db) if dep_slug else set()
        listed = not dep_slug or any(c.path in ok for c, _ in mine)
        return storm_response(title, body, path, [(n, p or path) for n, p in trail], description,
                              index=listed and not tq.filtered, lang=lang)

    def storms_root(request: Request, state: str, lang: str):
        if state:   # the filter form's département choice: the département page is the real URL
            rest = {k: v for k, v in request.query_params.items() if k != "state" and v}
            return RedirectResponse(f"{link(sec, lang)}/{state}" + (f"?{urlencode(rest)}" if rest else ""),
                                    status_code=303)
        return storm_list(request, lang=lang)

    @app.get(sec, response_class=HTMLResponse)
    def fr_storms(request: Request, state: str = ""):
        return storms_root(request, state, "fr")

    @app.get(link(sec, "en"), response_class=HTMLResponse)
    def fr_storms_en(request: Request, state: str = ""):
        return storms_root(request, state, "en")

    def national_day(request: Request, key: str, lang: str = "fr"):
        if key in wind.NAMED:     # /fr/tempetes/ciaran → the windiest day of that storm
            _, a, b = wind.NAMED[key]
            days = [d for d in db.storm_days(500) if a.isoformat() <= d["day"] <= b.isoformat()]
            if not days:
                raise HTTPException(404)
            return RedirectResponse(link(wind.day_path(max(days, key=lambda d: d["n"])["day"]), lang), status_code=301)
        rows = db.day(key)
        low = [r for r in rows if wind.lowland(r["num"], r["alt"]) and r["fxi"] * 3.6 >= wind.STORM_KMH]
        if len(low) < wind.STORM_MIN_STATIONS:
            raise HTTPException(404)
        log_view(request)
        day = date.fromisoformat(key)
        hit = [(c, x) for c, days in storm_data(db)["towns"] for x in days if x["day"] == day]
        title, h1, description, body = storm_pages.day_page(key, rows, hit, prices[lang], lang)
        path = link(wind.day_path(key), lang)
        return storm_response(title, body, path,
                              [*storm_pages.trail_home(lang), (storm_pages.day_txt(day, lang), path)],
                              description, index=wind.day_path(key) in released(db), lang=lang)

    def storm_key(request: Request, key: str, lang: str):
        """A date or a named storm (the national day page), or a département (its towns)."""
        if db is None:
            raise HTTPException(404)
        if key in wind.NAMED:
            return national_day(request, key, lang)
        try:
            date.fromisoformat(key)
        except ValueError:
            if key not in wind.DEP_BY_SLUG:
                raise HTTPException(404)
            return storm_list(request, key, lang)
        return national_day(request, key, lang)

    @app.get(sec + "/{key}", response_class=HTMLResponse)
    def fr_storm_key(request: Request, key: str):
        return storm_key(request, key, "fr")

    @app.get(link(sec, "en") + "/{key}", response_class=HTMLResponse)
    def fr_storm_key_en(request: Request, key: str):
        return storm_key(request, key, "en")

    def storm_town(request: Request, dep_slug: str, town_slug: str, jour: str, lang: str):
        data = storm_data(db)
        towns = data["towns"]
        town, days = next(((c, d) for c, d in towns if c.dep_slug == dep_slug and c.slug == town_slug), (None, None))
        if town is None:   # any other commune: the same page, built on request and never indexed
            town = places.at_path(dep_slug, town_slug) if db is not None and db.get_meta("synced") else None
            if town is None:
                raise HTTPException(404)
            town, days = places.town_data(db, town)
        path = link(town.path, lang)
        selected = next((d for d in days if d["day"].isoformat() == jour), None) if jour else next(iter(days), None)
        if selected is None and not days and not jour:
            pass                     # no storm day since 2020: the page is the ranking of its strongest gusts
        elif selected is None:
            return RedirectResponse(path, status_code=303)
        log_view(request)
        others = [c for c, _ in towns if c.insee != town.insee]
        nearby = sorted(others, key=lambda c: distance_km(town.lat, town.lon, c.lat, c.lon))[:6]
        national = {d["day"] for d in data["national"]}
        now, rank = live_blocks(data, town.dep, town.dep_name, lang, town, days)
        body = storm_pages.town_page(town, days, selected, nearby, national, prices[lang], lang, now, rank)
        # ?jour= shows another storm day; same page, so it is canonical to the town and not indexed.
        return storm_response(
            storm_pages.town_title(town, days, lang) + " — Weather Evidence", body, path,
            [*storm_pages.trail_home(lang), (town.dep_name, f"{link(sec, lang)}/{town.dep_slug}"), (town.name, path)],
            storm_pages.town_description(town, days, lang), index=town.path in released(db) and not jour, lang=lang)

    @app.get(sec + "/{dep_slug}/{town_slug}", response_class=HTMLResponse)
    def fr_storm_town(request: Request, dep_slug: str, town_slug: str, jour: str = ""):
        return storm_town(request, dep_slug, town_slug, jour, "fr")

    @app.get(link(sec, "en") + "/{dep_slug}/{town_slug}", response_class=HTMLResponse)
    def fr_storm_town_en(request: Request, dep_slug: str, town_slug: str, jour: str = ""):
        return storm_town(request, dep_slug, town_slug, jour, "en")

    @app.get(PREFIX + "/rafales/{dep_slug}")
    def fr_dep_old(dep_slug: str):
        """The first version's département pages: now the département's towns, or the index."""
        towns = storm_data(db)["towns"]
        has = any(c.dep_slug == dep_slug for c, _ in towns)
        return RedirectResponse(f"{sec}/{dep_slug}" if has else sec, status_code=301)

    # -- order flow -------------------------------------------------------------------------------------------
    @app.post(f"{EN_PREFIX}/order", response_class=HTMLResponse)
    def fr_order_en(request: Request, address: str = Form(""), loss_date: str = Form(""), email: str = Form(""),
                    lat: str = Form(None), lon: str = Form(None), type: str = Form("")):
        return place_order(request, address, loss_date, email, lat, lon, type, "en")

    @app.post(f"{PREFIX}/commande", response_class=HTMLResponse)
    def fr_order(request: Request, address: str = Form(""), loss_date: str = Form(""), email: str = Form(""),
                 lat: str = Form(None), lon: str = Form(None), type: str = Form("")):
        return place_order(request, address, loss_date, email, lat, lon, type, "fr")

    def place_order(request, address, loss_date, email, lat, lon, type, lang):
        t = tr(lang)
        kind = kind_of("fr-" + type)
        v = {"address": address.strip(), "loss_date": loss_date, "email": email.strip(), "lat": lat, "lon": lon,
             "type": kind}
        created: list[str] = []

        def fail(reason: str, msg: str, ask_coords: bool = False):
            for oid in created:
                store.delete(oid)
                shutil.rmtree(order_dir(cfg, oid), ignore_errors=True)
            store.log("form_error", request.state.vid, reason=reason, market="fr")
            return page(t("Vérifiez vos informations", "Check your details"),
                        fr_site.order_page(fr_site.order_form(v, msg, ask_coords, lang), prices[lang], lang),
                        map_assets=True, lang=lang)

        if not EMAIL.match(v["email"]):
            return fail("bad_email", t("Indiquez une adresse e-mail valide : le relevé y est envoyé.",
                                       "Enter a valid email address: the report is sent there."))
        try:
            day = date.fromisoformat(loss_date)
        except ValueError:
            return fail("bad_date", t("Indiquez la date du sinistre.", "Enter the date of loss."))
        if day < MIN_DATE:
            return fail("date_too_old", t(f"Les relevés couvrent les dates à partir de {MIN_DATE.year}.",
                                          f"Reports cover dates from {MIN_DATE.year}."))
        try:
            flat = float(lat) if lat not in (None, "") else None
            flon = float(lon) if lon not in (None, "") else None
        except ValueError:
            return fail("bad_coords", t("La latitude et la longitude doivent être des nombres, ex. 48.39040 et -4.48610.",
                                        "Latitude and longitude must be numbers, e.g. 48.39040 and -4.48610."), True)
        if (flat is None) != (flon is None):
            return fail("bad_coords", t("Indiquez la latitude et la longitude, ou aucune des deux.",
                                        "Enter both latitude and longitude, or neither."), True)
        if not v["address"]:
            if flat is None:
                return fail("no_address", t("Indiquez l'adresse du bien, ou placez un point sur la carte.",
                                            "Enter the property address, or place a pin on the map."))
            v["address"] = f"Point sur la carte {flat:.5f}, {flon:.5f}"
        o = store.create_order(market="fr", visitor=request.state.vid, email=v["email"], address=v["address"],
                               loss_date=day.isoformat(), lat=flat, lon=flon, report_type=f"fr-{kind}",
                               event_time=None, lang=lang,
                               **store.latest_click(request.state.vid, adclicks.WINDOW_DAYS))
        created.append(o["id"])
        req = {"address": v["address"], "date": day.isoformat(), "lat": flat, "lon": flon,
               "report_type": f"fr-{kind}", "event_time": None}
        snap = Snapshot.open(req, root=order_dir(cfg, o["id"]) / "snapshots")
        try:
            loc = geocode.locate(snap, v["address"], flat, flon, timeout=ORDER_TIMEOUT)
        except geocode.AddressNotFound:
            return fail("address_not_found", t(
                "Adresse introuvable en France métropolitaine. Choisissez une suggestion, ajoutez le code postal et la "
                "ville, ou placez un point sur la carte.",
                "Address not found in mainland France. Pick a suggestion, add the postcode and town, or place a pin on "
                "the map."), True)
        except SourceUnavailable:
            return fail("geocoder_down", t(
                "Le service d'adresses n'a pas répondu. Réessayez dans une minute, ou placez un point sur la carte.",
                "The address service didn't answer. Try again in a minute, or place a pin on the map."), True)
        if local_day(day, TZ).end_utc > datetime.now(timezone.utc):
            return fail("date_not_over", t("Cette date n'est pas encore terminée. Les relevés portent sur des jours "
                                           "passés.", "That day isn't over yet. Reports cover past days."))
        if not checkdata.published(loc.lat, loc.lon, None, day):     # never sell a report on a few hours of the day
            return fail("not_published", t(
                "Météo-France n'a pas encore publié toute cette journée : les mesures arrivent le lendemain matin, en "
                "général vers 8 ou 9 h. La vérification gratuite peut vous prévenir par e-mail.",
                "Météo-France hasn't published the whole of that day yet: the measurements come out the next morning, "
                "usually around 8 or 9 am. The free check can email you when they do."))
        store.update(o["id"], lat=loc.lat if flat is not None else None, lon=loc.lon if flon is not None else None,
                     matched_address=loc.matched_address or v["address"], county=loc.commune or None,
                     site_lat=loc.lat, site_lon=loc.lon)
        store.log("form_submit", request.state.vid, o["id"], method=loc.method, market="fr")
        return RedirectResponse(MARKET.confirm_path(o["id"], o["token"]), status_code=303)

    def back_link(o: dict) -> str:
        q = {k: o[k] for k in ("address", "loss_date", "email") if o[k]} | {"type": kind_of(o["report_type"])}
        if o["lat"] is not None:
            q |= {"lat": o["lat"], "lon": o["lon"]}
        return f"{order_path(o.get('lang') or 'fr')}?" + urlencode(q)

    def order_lang(o: dict, request: Request | None = None) -> str:
        """The order's language; ?lang= on its private pages switches it (and the email that follows)."""
        asked = request.query_params.get("lang") if request else None
        if asked in ("fr", "en") and asked != (o.get("lang") or "fr"):
            store.update(o["id"], lang=asked)
            o["lang"] = asked
        return lang_of(o.get("lang"))

    def private_alt(path: str) -> dict:
        return {"fr": f"{path}?lang=fr", "en": f"{path}?lang=en"}

    def confirm_page(request: Request, o: dict, error: str = "") -> HTMLResponse:
        oid, token = o["id"], o["token"]
        ready = cfg.checkout_ready("fr") or cfg.fake_payments
        lang = order_lang(o, request)
        t = tr(lang)
        return inner(t("Vérifiez votre commande", "Check your order"), t("Vérifiez votre commande", "Check your order"),
                     fr_site.confirm(o, prices[lang], oid, token, back_link(o), ready, error, lang)
                     + site.checkout_beacon(oid, "fr"),
                     eyebrow=t("Étape 2 sur 3", "Step 2 of 3"), map_assets=True, lang=lang,
                     alt=private_alt(MARKET.confirm_path(oid, token)))

    def consent_error(o: dict) -> str:
        return tr(lang_of(o.get("lang")))(
            "Pour recevoir le relevé immédiatement, cochez la case : la fourniture immédiate met fin au droit de "
            "rétractation.", "To receive the report now, tick the box: immediate delivery ends the right of "
            "withdrawal.")

    def payment_unavailable(request: Request, o: dict) -> HTMLResponse:
        lang = lang_of(o.get("lang"))
        t = tr(lang)
        return inner(t("Paiement indisponible", "Payment unavailable"),
                     t("Le paiement est momentanément indisponible", "Payment is unavailable right now"),
                     '<div class="panel"><p class="err">'
                     + t("La page de paiement n'a pas pu s'ouvrir. Rien n'a été débité. Réessayez dans une minute.",
                         "The payment page couldn't open. Nothing was charged. Try again in a minute.")
                     + f'</p><div class="actions"><a class="btn btn-navy" href="{MARKET.confirm_path(o["id"], o["token"])}">'
                     + t("Réessayer", "Try again") + '</a></div></div>', lang=lang)

    def status_page(request: Request, o: dict, state: str, paid: str) -> HTMLResponse:
        oid, token = o["id"], o["token"]
        lang = order_lang(o, request)
        t = tr(lang)
        d = o["loss_date"]
        where = (f'<p class="lede" style="margin:-6px 0 22px">{escape(o["matched_address"] or o["address"])} · '
                 f'{d[8:10]}/{d[5:7]}/{d[:4]}</p>')

        def show(title, kind, head, text, refresh=None):
            return inner(title, t("Votre relevé météo", "Your weather report"),
                         where + f'<div class="panel">{site.status_block(kind, head, text)}</div>{paid}',
                         refresh=refresh,
                         eyebrow=t("Étape 3 sur 3", "Step 3 of 3"), lang=lang,
                         alt=private_alt(MARKET.status_path(oid, token)))

        email = escape(o["email"])
        if state == "wait_pay":
            h, x = fr_site.status_text("wait_pay", lang)
            return show(t("En attente du paiement", "Waiting for payment"), "wait", h, x, refresh=5)
        if state == "building":
            h, x = fr_site.status_text("building", lang)
            return show(t("Production du relevé", "Building your report"), "wait", h, x.format(email=email), refresh=5)
        if state == "ready":
            sent = {"sent": t(f" Une copie a été envoyée à {email}.", f" A copy was sent to {email}."),
                    None: t(f" Nous envoyons une copie à {email}.", f" We are sending a copy to {email}.")}.get(
                o["email_status"], "")
            ready = t("Votre relevé est prêt", "Your report is ready")
            return show(ready, "ok", ready,
                        f'<p>{t("Référence", "Reference")} <span class="rid">{o["report_id"]}</span></p><div class="actions">'
                        f'<a class="btn btn-amber" href="/orders/{oid}/{token}/report.pdf">{t("Télécharger le PDF", "Download the PDF")}</a></div>'
                        f'<p class="fine">{t("Ajoutez cette page à vos favoris pour le retélécharger.", "Bookmark this page to download it again. The report is in French, for your insurer.")}{sent}</p>')
        h, x = fr_site.status_text(state, lang)
        return show(h, "bad", h, x.format(email=email))

    orders.register(app, ctx, MARKET, orders.OrderPages(
        confirm=confirm_page, status=status_page, unavailable=payment_unavailable, checkout_path="paiement",
        consent_error=consent_error, consent_event=("consent_fr", "L221-28 13° waiver accepted")))

    # -- paid-ads storm targets (docs/ads-trial-plan.md) ---------------------------------------------------------
    @app.get("/api/fr/ads-targets.json")
    @app.get("/api/fr/ads-targets.csv")
    def fr_ads_targets(request: Request, key: str = ""):
        """Where a storm hit in the last weeks, for the Google Ads Script that steers the storm-surge campaign.
        Secret key (ADS_TARGETS_KEY) in the query; without one set, the endpoint doesn't exist."""
        import secrets as _secrets
        from . import adtargets
        if not cfg.ads_targets_key or not _secrets.compare_digest(key.encode(), cfg.ads_targets_key.encode()) \
                or db is None:
            raise HTTPException(404)
        adtargets.refresh_in_background(db)
        cached = storms.CACHE.get(db, wait=5)
        data = adtargets.build(db, cached["towns"] if cached else None)
        headers = {"Cache-Control": "no-store", "X-Robots-Tag": "noindex"}
        if request.url.path.endswith(".csv"):
            return PlainTextResponse(adtargets.to_csv(data), media_type="text/csv; charset=utf-8", headers=headers)
        return JSONResponse(data, headers=headers)

    # -- order form API -----------------------------------------------------------------------------------------
    @app.get("/api/fr/suggest")
    def api_fr_suggest(q: str = ""):
        results, ok = geocode.suggest(q)
        return {"results": results, "ok": ok}

    @app.get("/api/fr/communes")
    def api_fr_communes(q: str = "", lat: float | None = None, lon: float | None = None, dep: str = "", lang: str = "fr"):
        """The storm pages' town search: by name or postcode, or the town at a position (rounded by the browser to
        about 1 km, and not kept)."""
        if lat is not None and lon is not None:
            near = places.nearest(lat, lon)
            found = [near] if near else []
        else:
            found = places.search(q, dep=dep)
        return {"results": [{"label": c.label, "url": link(c.path, "en" if lang == "en" else "fr")} for c in found]}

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
